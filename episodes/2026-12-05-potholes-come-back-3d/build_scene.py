# Why potholes come back (3d-64): "Potholes keep coming back in the same spot, because the real damage is under the road, and the patch never
# touches it." Layers (asphalt, crushed-stone base, soil) -> rain into cracks soaks the base -> freezes, expands ~9 %, lifts the pavement -> thaw
# leaves a gap -> every car pushes the surface into the gap -> water squirts up with fines (pumping, heavy trucks hardest) -> base washes away ->
# hole -> winter cold patch shovelled in and rolled with the truck -> doesn't stick to cold wet pavement, base still soaked -> water at the edge
# freezes and pushes it out -> lasting fix: square cut edges, sealed seams, water kept out of the base.
# Illustrative, 1 unit = 1 cm (layer thicknesses exaggerated). ONE set: a street running along X, cut lengthwise at y = 0 (camera at -y).
# The pothole spot is x 0..120, y 0..120, right on the cut plane. Generic parts, no brand, no text, no people, no animals.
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
CUES = [("potholes","Potholes"),("keep","keep"),("same","same"),("spot","spot,"),("because","because"),("real","real"),("damage","damage"),("under","under"),
  ("road","road,"),("patch","patch"),("never","never"),("touches","touches"),("a","A"),("road2","road"),("built","built"),("layers","layers:"),
  ("asphalt","asphalt"),("top","top,"),("thick","thick"),("base","base"),("crushed","crushed"),("stone","stone,"),("soil","soil."),
  ("rain","Rain"),("tiny","tiny"),("cracks","cracks"),("soaks","soaks"),("below","below."),("when","When"),("freezes","freezes,"),("expands","expands"),
  ("nine","nine"),("percent","percent"),("lifts","lifts"),("up","up."),("when2","When"),("thaws","thaws,"),("melts","melts,"),("stays","stays"),
  ("raised","raised,"),("empty","empty"),("gap","gap"),("now","Now"),("every","every"),("car","car"),("pushes","pushes"),("down","down"),("gap2","gap."),
  ("water","Water"),("squirts","squirts"),("cracks2","cracks"),("fine","fine"),("dirt","dirt"),("pumping","pumping,"),("heavy","heavy"),("trucks","trucks"),
  ("hardest","hardest."),("day","Day"),("washes","washes"),("nothing","nothing"),("breaks","breaks"),("hole","hole."),("then","Then"),("tire","tire"),
  ("drops","drops"),("winter","winter,"),("crews","crews"),("shovel","shovel"),("cold","cold"),("roll","roll"),("flat","flat"),("truck","truck."),
  ("but","But"),("cold2","cold"),("stick","stick"),("wet","wet"),("stone2","stone"),("soaked","soaked."),("water2","Water"),("edge","edge"),
  ("freezes2","freezes"),("pushes2","pushes"),("out","out."),("lasting","lasting"),("cuts","cuts"),("square","square"),("seals","seals"),
  ("keeps","keeps"),("water3","water"),("base2","base."),("is","Is"),("pothole","pothole"),("near","near"),("coming","coming"),("tell","Tell"),
  ("comments","comments.")]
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
CL = coll("Road")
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
def soil_mat(name):
    """Brown soil; below the keyed water-table height (world Z) it turns dark, wet and slightly cyan."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.05; nz.inputs["Detail"].default_value = 8.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    dry = mix_rgb(nt, nz.outputs["Fac"], (0.30, 0.19, 0.10), (0.50, 0.33, 0.17))
    wet = mix_rgb(nt, nz.outputs["Fac"], (0.12, 0.11, 0.10), (0.22, 0.19, 0.16))
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    wt = VALUE(nt, "WaterTable", [(0, -400.0)])
    d = MATH(nt, "SUBTRACT", wt, sep.outputs["Z"])                  # > 0 below the water table
    fac = MATH(nt, "MULTIPLY", d, 0.25, clamp=True)
    col = mix_rgb(nt, fac, dry, wet); L.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Emission Color"].default_value = (*CYAN, 1)
    L.new(MATH(nt, "MULTIPLY", fac, 0.008), b.inputs["Emission Strength"])
    L.new(MATH(nt, "SUBTRACT", 0.85, MATH(nt, "MULTIPLY", fac, 0.5)), b.inputs["Roughness"])
    return m, wt
def concrete_mat(name, rgb, scale=0.08):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 10.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(mix_rgb(nt, nz.outputs["Fac"], tuple(c * 0.8 for c in rgb), rgb), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7; b.inputs["Emission Color"].default_value = (*GOLD, 1)
    return m, b
def gravel_mat(name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 0.45
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    L.new(mix_rgb(nt, vo.outputs["Distance"], (0.62, 0.60, 0.56), (0.28, 0.27, 0.26)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8; b.inputs["Emission Color"].default_value = (*GOLD, 1)
    return m, b
def drain_mat(name):
    """Black perforated drain pipe: dark holes (voronoi dots), a bit see-through so the water beads inside show."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 0.16
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    holes = MATH(nt, "LESS_THAN", vo.outputs["Distance"], 0.18)
    L.new(mix_rgb(nt, holes, (0.07, 0.07, 0.08), (0.0, 0.0, 0.0)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.4
    L.new(MATH(nt, "SUBTRACT", 0.62, MATH(nt, "MULTIPLY", holes, 0.45)), b.inputs["Alpha"])
    b.inputs["Emission Color"].default_value = (*CYAN, 1)
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m, b
WHITE = (1.0, 1.0, 1.0)
SPX, SPY = 60.0, 60.0                      # pothole spot centre (spot = x 0..120, y 0..120)
def base_mat(name):
    """Crushed-stone base; inside the keyed wet radius around the spot it turns dark and wet."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 0.5
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    dry = mix_rgb(nt, vo.outputs["Distance"], (0.66, 0.63, 0.58), (0.36, 0.34, 0.31))
    wet = mix_rgb(nt, vo.outputs["Distance"], (0.24, 0.24, 0.24), (0.10, 0.10, 0.11))
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    dx = MATH(nt, "SUBTRACT", sep.outputs["X"], SPX); dy = MATH(nt, "SUBTRACT", sep.outputs["Y"], SPY)
    r = MATH(nt, "SQRT", MATH(nt, "ADD", MATH(nt, "MULTIPLY", dx, dx), MATH(nt, "MULTIPLY", dy, dy)))
    wr = VALUE(nt, "WetRadius", [(0, 0.0)])
    fac = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", wr, r), 0.1, clamp=True)
    L.new(mix_rgb(nt, fac, dry, wet), b.inputs["Base Color"])
    L.new(MATH(nt, "SUBTRACT", 0.85, MATH(nt, "MULTIPLY", fac, 0.6)), b.inputs["Roughness"])
    b.inputs["Emission Color"].default_value = (*CYAN, 1)
    L.new(MATH(nt, "MULTIPLY", fac, 0.035), b.inputs["Emission Strength"])
    return m, b, wr
M_SOIL, WT_SOCK = soil_mat("Soil")
M_BASE, B_BASE, WR_SOCK = base_mat("Base")
M_ASPH, B_ASPH = concrete_mat("Asphalt", (0.11, 0.11, 0.12), 0.6)
M_PATCH, B_PATCH = concrete_mat("ColdPatch", (0.05, 0.05, 0.055), 1.2)
M_NEW, B_NEW = concrete_mat("NewAsphalt", (0.07, 0.07, 0.075), 0.6)
M_CURB, _ = concrete_mat("Curb", (0.62, 0.62, 0.60))
M_YEL, _ = emit_mat("YellowLine", (0.95, 0.72, 0.10), 0.6)
M_WLINE, _ = emit_mat("WhiteLine", (0.95, 0.95, 0.95), 0.5)
M_GRASS, B_GRASS = mat("Grass", (0.20, 0.26, 0.10), rough=0.8)
M_CAR, _ = mat("CarPaint", (0.55, 0.05, 0.04), rough=0.25, metallic=0.6)
M_TRUCK, _ = mat("TruckPaint", (0.85, 0.86, 0.88), rough=0.3, metallic=0.3)
M_GLASS, _ = mat("CarGlass", (0.02, 0.03, 0.04), rough=0.05, metallic=0.2)
M_TIRE, _ = mat("Tire", (0.02, 0.02, 0.02), rough=0.7)
M_RIM, _ = mat("Rim", (0.7, 0.7, 0.72), rough=0.25, metallic=1.0)
M_TRUNK, _ = mat("Trunk", (0.25, 0.17, 0.10), rough=0.8)
M_LEAF, _ = mat("Leaves", (0.12, 0.22, 0.08), rough=0.7)
M_ICE, B_ICE = emit_mat("Ice", (0.75, 0.95, 1.0), 2.5)
M_BEAD, _ = emit_mat("WaterBead", CYAN, 6.0)
M_MUD, _ = emit_mat("MudBead", (0.55, 0.36, 0.18), 2.0)
M_CRACK, B_CRACK = emit_mat("CrackGlow", RED, 0.0)
M_SEAL, B_SEAL = emit_mat("SealGlow", GOLD, 0.0)
M_CUTL, B_CUTL = emit_mat("CutLine", CYAN, 0.0)
M_RAIN, _ = emit_mat("RainDrop", (0.6, 0.8, 1.0), 1.5)
M_LAMP, _ = emit_mat("LampHead", (1.0, 0.8, 0.5), 8.0)
M_POLE, _ = mat("Pole", (0.25, 0.26, 0.28), rough=0.4, metallic=0.8)

# ================= the set =================
AZ, BZ, SZ = -12.0, -45.0, -1400.0           # asphalt bottom, base bottom, soil bottom (exaggerated layers)
RW = 700.0                                   # road width (y 0..700), road runs along x
XA, XB = -2600.0, 2600.0
SOIL = box("Soil", XA, XB, 0, 2600, SZ, BZ, M_SOIL)
SOIL2 = box("SoilVerge", XA, XB, RW, 2600, BZ, 0.0, M_SOIL)
# base (crushed stone): split around the spot
BASES = [box("BaseW", XA, 0, 0, RW, BZ, AZ, M_BASE), box("BaseE", 120, XB, 0, RW, BZ, AZ, M_BASE), box("BaseN", 0, 120, 120, RW, BZ, AZ, M_BASE)]
BSPOT = box("BaseSpot", 0, 120, 0, 120, 0, 1, M_BASE)                 # unit height, origin at its bottom: baked scale z = thickness
# asphalt: split around the spot
ASPHS = [box("AsphW", XA, 0, 0, RW, AZ, 0, M_ASPH), box("AsphE", 120, XB, 0, RW, AZ, 0, M_ASPH), box("AsphN", 0, 120, 120, RW, AZ, 0, M_ASPH)]
SPOT = box("AsphSpot", 0, 120, 0, 120, AZ, 0, M_ASPH)
for k in range(-26, 26): box(f"Yellow{k}", k * 100, k * 100 + 96, 342, 347, 0, 0.4, M_YEL); box(f"Yellow2{k}", k * 100, k * 100 + 96, 353, 358, 0, 0.4, M_YEL)
box("EdgeLine", XA, XB, 680, 688, 0, 0.4, M_WLINE)
box("Curb", XA, XB, RW, RW + 15, 0, 15, M_CURB); box("Sidewalk", XA, XB, RW + 15, RW + 200, 0, 12, M_CURB)
GRASS = box("GrassVerge", XA, XB, RW + 200, 2600, 0, 3, M_GRASS)
for k, x in enumerate((-900, -100, 700, 1500)):
    full_cyl(f"LampPole{k}", 5, x, RW + 60, 0, 520, M_POLE, seg=16); box(f"LampArm{k}", x - 4, x + 4, RW - 60, RW + 60, 510, 518, M_POLE)
    box(f"LampHead{k}", x - 15, x + 15, RW - 80, RW - 40, 500, 510, M_LAMP)
# tree instance for the geometry-nodes scatter on the verge
bm = bmesh.new(); add_cyl(bm, 8, 200, "Z", (0, 0, 100), 10, 0); res = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=90, radius2=0, depth=300)
bmesh.ops.translate(bm, verts=res["verts"], vec=(0, 0, 330))
for f in {f for v in res["verts"] for f in v.link_faces}: f.material_index = 1
TREE = mesh_obj("TreeInst", bm, [M_TRUNK, M_LEAF])
TREEBED = box("TreeBed", XA, XB, 1100, 2400, 3, 3.2, M_GRASS)
fx.scatter(TREEBED, TREE, density=0.0000045, scale_min=0.7, scale_max=1.3, seed=11)
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=1.6, radius2=0.0, depth=10); bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 5))
GRASSI = mesh_obj("GrassBlade", bm, M_GRASS)
fx.scatter(GRASS, GRASSI, density=0.008, scale_min=0.5, scale_max=1.4, seed=5)

# ---------- vehicles: passes over the spot (front near-side wheel hits the spot centre at tc) ----------
def car_obj(name, L_, Wd, H, wb, m_body, cab):
    root = empty(name)
    par(rbox(name + "Body", -L_ / 2, L_ / 2, 0, Wd, 18, H, 12, m_body), root)
    par(rbox(name + "Cab", cab[0], cab[1], 10, Wd - 10, H - 2, cab[2], 10, M_GLASS), root)
    for k, (wx, wy) in enumerate(((wb / 2, -2), (-wb / 2, -2), (wb / 2, Wd + 2), (-wb / 2, Wd + 2))):
        par(cyl(f"{name}Tire{k}", 31, 22, "Y", (wx, wy, 31), M_TIRE, seg=28), root)
        par(cyl(f"{name}Rim{k}", 17, 23, "Y", (wx, wy, 31), M_RIM, seg=20), root)
    return root
CAR = car_obj("Car", 430, 180, 78, 260, M_CAR, (-120, 90, 122))
TRUCK = car_obj("Truck", 640, 230, 240, 420, M_TRUCK, (210, 310, 260))
V = 620.0
PASSES = {  # name: (vehicle, tc, wheelbase, deflection into the gap)
    "p0": (CAR, 1.55, 260, 0.0), "p1": (CAR, C["pushes"], 260, 5.0), "p2": (CAR, C["squirts"] + 0.1, 260, 5.0),
    "p3": (TRUCK, C["trucks"] + 0.15, 420, 7.0), "p4": (CAR, C["drops"] + 0.1, 260, 0.0), "p5": (TRUCK, C["roll"] + 0.15, 420, 0.0)}
WIN = 1.35
def wheels_x(p, t):
    veh, tc, wb, _ = PASSES[p]; f = SPX + V * (t - tc); return f, f - wb
def bump(u): return 0.5 * (1 + math.cos(math.pi * max(-1.0, min(1.0, u))))
def deflect(t):
    d = 0.0
    for p, (veh, tc, wb, dep) in PASSES.items():
        if dep and abs(t - tc) < WIN + 1.0:
            for wx in wheels_x(p, t): d = max(d, dep * bump((wx - SPX) / 75.0))
    return d
T_BREAK = C["breaks"]
HOLE_ON = [(0.0, C["a"]), (T_BREAK, C["flat"])]                       # times the spot is a hole
def in_hole(t): return any(a <= t < b for a, b in HOLE_ON)
def veh_loc(veh, t):
    for p, (v_, tc, wb, dep) in PASSES.items():
        if v_ is veh and abs(t - tc) < WIN + wb / V:
            f, r_ = wheels_x(p, t); dip = 0.0
            if in_hole(t) or (p == "p0"): dip = -7.0 * max(bump((f - SPX) / 70.0), bump((r_ - SPX) / 70.0))
            return (f - wb / 2, 6.0, dip)
    return (0, 6.0, -900.0)
for veh in (CAR, TRUCK):
    bake_loc(veh, lambda t, veh=veh: veh_loc(veh, t))
    windows(veh, [(PASSES[p][1] - WIN, PASSES[p][1] + WIN + PASSES[p][2] / V) for p in PASSES if PASSES[p][0] is veh])

# ---------- the spot: lift (freeze), gap, deflection (cars), break ----------
def spot_z(t):
    if t < C["freezes"]: return 0.0
    lift = 5.0 * ease((t - C["freezes"]) / (C["up"] - C["freezes"]))
    if t > C["day"]: lift *= 1 - 0.5 * ease((t - C["day"]) / (T_BREAK - C["day"]))
    return lift - deflect(t)
bake_loc(SPOT, lambda t: (0, 0, spot_z(t)))
windows(SPOT, [(C["a"], T_BREAK)])
def base_h(t):                       # thickness of the base under the spot (cm)
    full = BZ * -1 + AZ              # 33
    if t < C["a"]: return 14.0       # the hook: already washed out under the patch
    if t < C["day"]: return full
    if t < T_BREAK: return full - 25.0 * ease((t - C["day"]) / (T_BREAK - C["day"]))
    if t < C["square"]: return full - 25.0
    return full - (full - 25.0 - 0) * 0 if t >= C["square"] + 0.4 else (full - 25.0) + 25.0 * ease((t - C["square"]) / 0.4)
bake_loc(BSPOT, lambda t: (0, 0, BZ)); bake_scale(BSPOT, lambda t: (1, 1, max(0.5, base_h(t))))
WR_KEYS = [(0, 110.0), (C["a"] - 0.05, 110.0), (C["a"], 0.0), (C["soaks"], 0.0), (C["below"] + 0.3, 95.0), (C["day"], 95.0), (T_BREAK, 140.0),
           (C["keeps"] - 0.05, 140.0), (C["keeps"] + 0.5, 0.0)]
for t_, v_ in WR_KEYS: keyval(WR_SOCK, [(t_, v_)])
keyval(WT_SOCK, [(0, -3000.0)])
# cracks (surface + section), glowing on the words
bm = bmesh.new()
for (x0, x1) in ((28, 34), (68, 73), (96, 100)):
    add_box(bm, x0, x1, -0.6, 118, -0.2, 0.25)                # surface grooves along y
    add_box(bm, x0 + 1, x1 - 1, -0.6, 0.0, AZ, 0.0)           # through the section face
CRACKS = mesh_obj("Cracks", bm, M_CRACK); par(CRACKS, SPOT)
glow(B_CRACK, [(0, 0.0), (C["tiny"] - 0.05, 0.0), (C["cracks"] + 0.1, 6.0), (C["below"] + 0.4, 1.0), (C["water"], 1.0), (C["cracks2"], 5.0),
               (C["pumping"], 1.0), (C["breaks"] - 0.4, 6.0), (T_BREAK, 0.0)])
# ice lenses
ICE = obj_from("IceLens", sphere_mesh("IceMesh", 1.0, 3), M_ICE, (SPX, 40, AZ - 4))
def ice_s(t):
    if t < C["freezes"]: return 0.0
    if t < C["melts"]: return ease((t - C["freezes"]) / 1.0)
    return 1 - ease((t - C["melts"]) / 1.2)
bake_scale(ICE, lambda t: (52 * ice_s(t) + 0.01, 45 * ice_s(t) + 0.01, 4.5 * ice_s(t) + 0.01))
bake_loc(ICE, lambda t: (SPX, 40, AZ - 4 + 0.6 * spot_z(t)))
windows(ICE, [(C["freezes"] - 0.05, C["stays"] + 0.5)])
ICE2 = obj_from("IceLens2", sphere_mesh("IceMesh2", 1.0, 3), M_ICE, (14, 30, AZ - 5))
def ice2_s(t): return 0.0 if t < C["freezes2"] else ease((t - C["freezes2"]) / 0.6)
bake_scale(ICE2, lambda t: (22 * ice2_s(t) + 0.01, 30 * ice2_s(t) + 0.01, 5 * ice2_s(t) + 0.01)); windows(ICE2, [(C["freezes2"] - 0.05, C["lasting"])])
glow(B_ICE, [(0, 2.5), (C["melts"], 2.5), (C["melts"] + 1.0, 0.5), (C["freezes2"], 3.0)])

# ---------- water: rain into the cracks, melt water, squirts with fines (pumping) ----------
RAININ = []
for k, x in enumerate((31, 70, 98)):
    RAININ += beads2(f"RainIn{k}", [(x, -1.0, 30), (x, -1.0, 0), (x, -1.0, AZ), (x + 6, -1.0, -25), (x + 10, -1.0, -38)], 4, 1.8, M_BEAD,
                     [(C["rain"] + 0.2, C["when"])], integ(lambda t: 45.0))
MELT = beads2("MeltWater", [(20, -1.0, AZ - 3), (60, -1.0, AZ - 5), (100, -1.0, AZ - 3)], 6, 1.8, M_BEAD, [(C["melts"], C["now"])], integ(lambda t: 18.0))
SQ_PTS = [(55, -1.0, -38), (66, -1.0, -20), (70, -1.0, AZ), (71, -1.0, 2), (76, -1.0, 22), (88, -1.0, 34), (100, -1.0, 20)]
SQUIRT = beads2("Squirt", SQ_PTS, 8, 2.0, M_BEAD, [(C["water"] - 0.1, C["day"] + 0.5)], integ(lambda t: 150.0 if deflect(t) > 0.5 or C["water"] < t < C["fine"] else 20.0))
FINES = beads2("Fines", SQ_PTS, 6, 1.8, M_MUD, [(C["fine"] - 0.1, C["day"] + 0.5)], integ(lambda t: 140.0 if deflect(t) > 0.5 or C["fine"] < t < C["pumping"] else 15.0))
EDGEIN = beads2("EdgeIn", [(-25, -1.0, 6), (0, -1.0, 1), (1.5, -1.0, -6), (4, -1.0, AZ - 3), (25, -1.0, AZ - 6)], 6, 1.8, M_BEAD, [(C["water2"] - 0.1, C["pushes2"])],
                integ(lambda t: 35.0))
RUNOFF = beads2("Runoff", [(40, 30, 1.2), (130, 30, 0.8), (260, 30, 0.6)], 8, 1.8, M_BEAD, [(C["water3"] - 0.1, C["is"])], integ(lambda t: 90.0))

# ---------- break: chunks of the spot fall into the washed-out hole (rigid body) ----------
random.seed(3)
CHUNKS = []
for i in range(3):
    for j in range(2):
        x0, x1, y0, y1 = 2 + i * 39, 38 + i * 39, 2 + j * 59, 56 + j * 59
        CHUNKS.append(prism(f"Chunk{i}{j}", [(x0, AZ + 0.5), (x1, AZ + 0.5), (x1 - 2, -0.5), (x0 + 3, -0.5)], y0, y1, M_ASPH))
for o in CHUNKS: windows_r(o, [(T_BREAK, C["shovel"] + 0.9)])
LUMPS = []
for k in range(40):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * random.uniform(4, 7), v.co.y * random.uniform(4, 7), v.co.z * random.uniform(3, 5)))
    o = mesh_obj(f"Lump{k}", bm, M_PATCH); o.location = (random.uniform(12, 108), random.uniform(10, 110), random.uniform(25, 90)); LUMPS.append(o)
T_SHOV = C["shovel"]
for o in LUMPS: windows_r(o, [(T_SHOV, C["flat"] + 0.1)])
fx.rigid(CHUNKS + LUMPS, passive=[BSPOT] + BASES + ASPHS, mass=0.2, friction=0.9, bounce=0.05)
# cold patch (one piece once it's rolled flat; also the hook's patch)
PATCH = box("ColdPatch", 0.5, 119.5, 0.0, 119.5, AZ - 8, 1.5, M_PATCH)
def patch_loc(t):
    if t < C["a"]: return (0, 0, 40.0 * (1 - ease((t - C["because"]) / 0.45)) if t >= C["because"] else 40.0)
    if t < C["pushes2"]: return (0, 0, 0.0)
    return (0, 0, 18.0 * ease((t - C["pushes2"]) / (C["out"] + 0.3 - C["pushes2"])))
def patch_rot(t):
    if C["pushes2"] <= t < C["lasting"]: return (0, -math.radians(14) * ease((t - C["pushes2"]) / (C["out"] + 0.3 - C["pushes2"])), 0)
    return (0, 0, 0)
bake_loc(PATCH, patch_loc); bake_rot(PATCH, patch_rot)
windows(PATCH, [(C["because"], C["a"]), (C["flat"], C["lasting"])])
glowc(B_PATCH, [(0, 0.0, RED), (C["stick"] - 0.05, 0.0, RED), (C["stick"] + 0.2, 0.22, RED), (C["lasting"], 0.0, RED)])
EDGE = empty("PatchEdgeGlow")
for nm, a in (("W", (0, 1.5, 0, 120)), ("E", (118.5, 120, 0, 120)), ("N", (0, 120, 118.5, 120))): par(box(f"EdgeGlow{nm}", a[0], a[1], a[2] - 0.5, a[3], -0.4, 1.8, M_CRACK), EDGE)
windows(EDGE, [(C["edge"] - 0.1, C["lasting"])])
# the lasting fix: square cut outline, fresh base (base_h), new asphalt, sealed seams
CUT = empty("CutOutline")
for nm, a in (("W", (-1.5, 1.5, -0.5, 121.5)), ("E", (118.5, 121.5, -0.5, 121.5)), ("N", (-1.5, 121.5, 118.5, 121.5))): par(box(f"Cut{nm}", a[0], a[1], a[2], a[3], 0.2, 1.0, M_CUTL), CUT)
windows(CUT, [(C["cuts"] - 0.1, C["seals"])]); glow(B_CUTL, [(C["cuts"] - 0.1, 0.0), (C["cuts"] + 0.2, 6.0)])
NEWA = box("NewAsphalt", 0, 120, 0, 120, AZ, 0, M_NEW)
bake_loc(NEWA, lambda t: (0, 0, 30.0 * (1 - ease((t - (C["seals"] - 0.45)) / 0.4))))
windows(NEWA, [(C["seals"] - 0.45, DUR + 1)])
SEAL = empty("SealGlow")
for nm, a in (("W", (-1, 1, -0.5, 121)), ("E", (119, 121, -0.5, 121)), ("N", (-1, 121, 119, 121))): par(box(f"Seal{nm}", a[0], a[1], a[2], a[3], -0.3, 0.6, M_SEAL), SEAL)
windows(SEAL, [(C["seals"], DUR + 1)]); glow(B_SEAL, [(C["seals"] - 0.05, 0.0), (C["seals"] + 0.2, 6.0), (C["is"], 2.0)])
glowc(B_BASE, [(0, 0.0, GOLD)]) if False else None
glowc(B_ASPH, [(0, 0.0, GOLD), (C["asphalt"] - 0.05, 0.0, GOLD), (C["asphalt"] + 0.15, 0.8, GOLD), (C["then"] if False else C["thick"], 0.0, GOLD)])
glow(B_NEW, [(0, 0.0)])
# fresh base pops in dry on "square" (wet radius drops on "keeps"); the hook's base under the patch is washed out
# ---------- rain + mud particles ----------
EMITTERS = []
RAINE = box("RainEmitter", -600, 900, -200, 900, 700, 701, None)
pm = fx.particles(RAINE, "rain", F(C["rain"] - 0.3), F(C["when"]), count=2200); particle_mat(pm, M_RAIN, 0.6, -420.0, 30, 1.0) if pm else None; EMITTERS.append(RAINE)
RAINE2 = box("RainEmitter2", -600, 900, -200, 900, 700, 701, None)
pm = fx.particles(RAINE2, "rain", F(C["water3"] - 0.6), F(C["is"]), count=1500); particle_mat(pm, M_RAIN, 0.6, -420.0, 30, 1.0) if pm else None; EMITTERS.append(RAINE2)
MUDE = obj_from("MudEmitter", sphere_mesh("MudEmMesh", 3.0, 1), None, (72, 10, 1.0))
pm = fx.particles(MUDE, "mud", F(C["squirts"]), F(C["day"]), count=220); particle_mat(pm, M_MUD, 0.9, 90.0, 18, 1.0) if pm else None; EMITTERS.append(MUDE)
# Mantaflow: the squirt out of the crack under the wheel (one short shot, laptop bake only)
FL_DOM = box("SquirtDomain", 20, 140, -20, 80, -2, 50, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("SquirtInflow", sphere_mesh("SqInMesh", 2.5), None, (71, 10, 1.0)); FL_IN.display_type = "WIRE"
fx.fluid_domain(FL_DOM, FL_IN, eff=[SPOT], res=48, start=F(C["squirts"] - 0.2), end=F(C["squirts"] + 3.0), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try:
        mw, _, _ = water_sec("SquirtWater"); FL_DOM.data.materials.append(mw); windows(FL_DOM, [(C["squirts"] - 0.2, C["squirts"] + 3.0)])
    except Exception as e: print("fluid material skipped", e)
try:
    for grp, trel in ((CHUNKS, T_BREAK), (LUMPS, T_SHOV)):
        for o in grp:
            o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(trel))
            o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(trel) + 1)
    scene.rigidbody_world.substeps_per_frame = 20
except Exception as e: print("kinematic keys skipped", e)

# ================= lights + world =================
fx.hdri("sunset", strength=0.7, rotation_deg=200.0, show_background=True)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "1.0"))
area("Key", (-400, -700, 600), 500, 2.2e5 * LS, (1.0, 0.92, 0.82), (60, 100, -30))
area("SectionFill", (60, -500, -100), 500, 1.6e5 * LS, (0.95, 0.96, 1.0), (60, 0, -80))
area("SpotFill", (60, -160, 40), 80, 6000 * LS, (0.95, 0.97, 1.0), (60, 0, -15))
area("Rim", (300, 1200, 500), 500, 1.0e5 * LS, (0.7, 0.8, 1.0), (60, 300, 0))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 20000
SEC = ((SPX, -215, -14), (SPX, 0, -17), 34)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (480, -470, 240), (SPX, 140, -5), 30),                                  # hook: the hole, a car dips, the patch drops in
    (C["never"] - 0.3, (420, -420, 190), (SPX, 120, -8), 30),
    (C["touches"], (SPX + 10, -240, -14), (SPX, 0, -20), 32),                     # down into the section: washed-out wet base under the patch
    (C["a"], (SPX - 40, -300, -20), (SPX - 40, 0, -45), 32, "cut"),              # the layers
    (C["soil"] + 0.3, (SPX - 20, -270, -25), (SPX - 20, 0, -45), 32),
    (C["rain"], (300, -320, 150), (SPX, 60, -8), 32, "cut"),                      # rain into the cracks
    (C["soaks"], (SPX + 30, -250, -10), (SPX, 0, -18), 34),
    (C["when"], *SEC, "cut"),                                                     # freeze, lift, thaw, gap (section close)
    (C["now"], (-420, -300, 60), (SPX, 150, 15), 30, "cut"),                      # a car comes
    (C["pushes"] - 0.1, *SEC, "cut"),                                             # the wheel pushes the surface into the gap
    (C["water"], (SPX + 5, -205, -10), (SPX + 5, 0, -12), 35),                    # pumping
    (C["heavy"], (SPX, -760, 110), (SPX, 160, 60), 30, "cut"),                    # a heavy truck
    (C["day"], *SEC, "cut"),                                                      # the base washes away, it breaks
    (C["then"], (330, -270, 70), (SPX, 90, 0), 30, "cut"),                        # the next tire drops in
    (C["winter"], (230, -260, 170), (SPX, 60, -10), 32, "cut"),                   # cold patch shovelled in
    (C["roll"] - 0.2, (SPX, -700, 140), (SPX, 160, 60), 30, "cut"),              # rolled flat with the truck
    (C["but"], *SEC, "cut"),                                                      # it doesn't stick, base still soaked, pushed out
    (C["lasting"], (240, -280, 190), (SPX, 60, -6), 32, "cut"),                  # the lasting fix
    (C["seals"] - 0.1, (SPX + 20, -230, 30), (SPX, 40, -12), 34),
    (C["is"], (650, -900, 320), (0, 300, 0), 30, "cut"),                         # CTA: the street at dusk
    (DUR, (760, -1050, 360), (0, 300, 10), 30),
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
    a = 0.6 * deflect(t)                                                           # small jolt when a wheel hits the spot
    if a > 0.05: l0 = l0 + Vector((0, 0, a * math.sin(t * 57.0)))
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
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("WaterBead", "MudBead", "CrackGlow", "SealGlow", "CutLine", "RainDrop", "Ice"):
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
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred: cloud stills step the sim frame by frame (no GPU context for the bake operator)")
else: fx.bake_rigid(max(1, F(T_BREAK) - 10), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
def W(o, p=(0, 0, 0)): return ("obj", o, p)
AP = {"asphalt": (-110, 0, -6), "base": (-110, 0, -28), "soil": (-110, 0, -150), "crack": (70, 0, -4), "ice": W(ICE), "gap": (SPX, 0, AZ + 1),
      "spot": (SPX, SPY, 0), "spotSec": (SPX, 0, -6), "baseSpot": (SPX, 0, -38), "patch": (SPX, 0, 0), "edge": (1, 0, -4), "seal": (120, 0, 0), "hole": (SPX, SPY, -10)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p_v = p_[1].matrix_world @ Vector(p_[2]) if isinstance(p_[0], str) else Vector(p_)
        p = world_to_camera_view(scene, cam, p_v)
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
wheel_hits = sorted(round(PASSES[p][1] + dt, 3) for p in PASSES for dt in (0.0, PASSES[p][2] / V))
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "passes": {p: RR(PASSES[p][1] - WIN, PASSES[p][1] + WIN + PASSES[p][2] / V) for p in PASSES},
          "wheel_hits": wheel_hits, "patch_drop": round(C["because"] + 0.45, 3), "rain1": RR(C["rain"] - 0.3, C["when"]), "rain2": RR(C["water3"] - 0.6, C["is"]),
          "cracks": round(C["cracks"], 3), "freeze": RR(C["freezes"], C["up"]), "melt": RR(C["melts"], C["stays"] + 0.5), "squirts": RR(C["water"], C["day"]),
          "break": round(T_BREAK, 3), "break_land": round(T_BREAK + 0.45, 3), "shovel": round(T_SHOV, 3), "shovel_land": round(T_SHOV + 0.5, 3),
          "edge_water": RR(C["water2"], C["pushes2"]), "freeze2": round(C["freezes2"], 3), "pushed_out": RR(C["pushes2"], C["out"] + 0.3),
          "cut": round(C["cuts"], 3), "new_base": round(C["square"], 3), "new_asphalt": round(C["seals"] - 0.05, 3), "seal": round(C["seals"], 3)}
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
