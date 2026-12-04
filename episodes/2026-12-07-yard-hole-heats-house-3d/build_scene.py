# How a hole in your yard can heat your house (3d-67): "A hole in your yard can heat your whole house, without burning a thing."
# Backyard + house cut open at y = 0 (camera at -y), winter dusk. Ten feet down the ground stays ~50-60 F (warm band, frosty surface) ->
# dig long trenches (>= 4 ft) or a few narrow holes 100-400 ft down -> HDPE loop laid in, filled with water + antifreeze, buried ->
# pump circulates: cold out, soaks up ground heat, back warmer -> heat pump in the basement: refrigerant, compressor, fan, ducts, warm room
# -> no flame, it moves heat -> 3-6 units of heat per unit of electricity -> summer: reversed, heat dumped into the ground -> loop 50+ years.
# Illustrative, 1 unit = 1 cm (pipes exaggerated; bore depth stylised). Generic parts, no brand, no text, no people, no animals.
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
CUES = [("a","A"),("hole","hole"),("yard","yard"),("heat","heat"),("whole","whole"),("house","house,"),("without","without"),("burning","burning"),("thing","thing."),
  ("ten","Ten"),("down","down,"),("ground","ground"),("stays","stays"),("fifty","fifty"),("sixty","sixty"),("year","year,"),("air","air"),("freezing","freezing."),
  ("so","So"),("dig","dig."),("trenches","trenches,"),("four","four"),("deep","deep,"),("narrow","narrow"),("holes","holes,"),("hundred","hundred"),("hundred2","hundred"),
  ("straight","straight"),("down2","down."),
  ("into","Into"),("loop","loop"),("plastic","plastic"),("pipe","pipe,"),("filled","filled"),("water","water"),("antifreeze","antifreeze,"),("buried","buried"),("again","again."),
  ("never","never"),("there","there."),
  ("now","Now"),("pump","pump"),("pushes","pushes"),("fluid","fluid"),("loop2","loop,"),("day","day"),("night","night."),
  ("downthere","Down"),("cold","cold"),("soaks","soaks"),("heat2","heat"),("comes","comes"),("warmer","warmer."),
  ("inside","Inside"),("house2","house,"),("meets","meets"),("heatpump","heat"),("pump2","pump."),("refrigerant","refrigerant"),("grabs","grabs"),("compressor","compressor"),
  ("squeezes","squeezes"),("hot","hot"),("air2","air."),
  ("fan","fan"),("blows","blows"),("ducts","ducts,"),("cooled","cooled"),("back","back"),("more","more."),
  ("theres","There's"),("flame","flame"),("moves","moves"),("already","already"),("trick","trick."),
  ("coldest","coldest"),("three","three"),("six","six"),("units","units"),("electricity","electricity"),
  ("summer","summer,"),("backwards","backwards"),("dumps","dumps"),("cool","cool"),("ground2","ground."),
  ("pipes","pipes"),("last","last"),("fifty2","fifty"),("years","years."),("would","Would"),("dig2","dig"),("tell","Tell"),("comments","comments.")]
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
def soil_mat(name):
    """brown soil; keyed 'Warm' = orange glow growing with depth (stable ground heat), 'Frost' = blue tint near the surface."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.012; nz.inputs["Detail"].default_value = 8.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    deep = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", MATH(nt, "MULTIPLY", sep.outputs["Z"], -1.0), 150.0), 1.0 / 350.0, clamp=True)
    top = MATH(nt, "MULTIPLY", MATH(nt, "ADD", sep.outputs["Z"], 130.0), 1.0 / 130.0, clamp=True)
    c1 = mix_rgb(nt, nz.outputs["Fac"], (0.30, 0.19, 0.10), (0.46, 0.31, 0.17))
    c2 = mix_rgb(nt, nz.outputs["Fac"], (0.22, 0.15, 0.09), (0.33, 0.23, 0.14))
    col = mix_rgb(nt, deep, c1, c2)
    fr = VALUE(nt, "Frost", [(0, 0.0)]); wm = VALUE(nt, "Warm", [(0, 0.0)])
    col = mix_rgb(nt, MATH(nt, "MULTIPLY", top, MATH(nt, "MULTIPLY", fr, 0.55), clamp=True), col, (0.55, 0.70, 0.85))
    L.new(col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
    b.inputs["Emission Color"].default_value = (1.0, 0.50, 0.15, 1)
    band = MATH(nt, "SUBTRACT", deep, MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", MATH(nt, "MULTIPLY", sep.outputs["Z"], -1.0), 700.0), 1.0 / 400.0, clamp=True), clamp=True)
    L.new(MATH(nt, "MULTIPLY", band, MATH(nt, "MULTIPLY", wm, 0.6)), b.inputs["Emission Strength"])
    return m, fr, wm
M_SOIL, FROST, WARMV = soil_mat("Soil")
M_CONC, _ = concrete_mat("Concrete", (0.55, 0.55, 0.54), 0.05)
M_WALL, _ = mat("HouseWall", (0.86, 0.84, 0.80), rough=0.6)
M_SIDING, _ = mat("Siding", (0.42, 0.52, 0.62), rough=0.5)
M_ROOF, _ = mat("Roof", (0.22, 0.20, 0.20), rough=0.6)
M_WOOD, _ = concrete_mat("WoodFloor", (0.50, 0.33, 0.18), 0.02)
M_SOFA, _ = mat("Sofa", (0.25, 0.36, 0.42), rough=0.8)
M_SNOW, _ = mat("Snow", (0.90, 0.93, 1.0), rough=0.55)
M_GRASS, _ = mat("Grass", (0.20, 0.40, 0.12), rough=0.8)
M_PINE, _ = mat("Pine", (0.05, 0.16, 0.08), rough=0.8)
M_TRUNK, _ = mat("Trunk", (0.22, 0.14, 0.08), rough=0.8)
M_HDPE, B_HDPE = mat("HDPE", (0.03, 0.03, 0.035), rough=0.35, emit_rgb=GOLD)
M_UNIT, _ = mat("UnitCase", (0.78, 0.80, 0.82), rough=0.35, metallic=0.3)
M_UNITIN, _ = mat("UnitInside", (0.15, 0.16, 0.18), rough=0.6)
M_COMP, B_COMP = mat("Compressor", (0.08, 0.09, 0.10), rough=0.4, metallic=0.6, emit_rgb=RED)
M_COIL, _ = mat("Coil", (0.72, 0.40, 0.22), rough=0.3, metallic=1.0)
M_DUCT, _ = mat("Duct", (0.62, 0.64, 0.66), rough=0.3, metallic=0.9)
M_STEEL, _ = mat("Steel", (0.75, 0.76, 0.78), rough=0.25, metallic=1.0)
M_HOLE, _ = mat("BoreHole", (0.03, 0.025, 0.02), rough=0.9)
M_COLD, _ = emit_mat("ColdBead", CYAN, 2.5)
M_HOT, _ = emit_mat("HotBead", ORANGE, 3.0)
M_HEATB, _ = emit_mat("GroundHeat", (1.0, 0.55, 0.2), 2.0)
M_POWER, _ = emit_mat("PowerBead", GOLD, 4.0)
M_WINDOWL, _ = emit_mat("WindowLight", (1.0, 0.78, 0.45), 2.5)
M_GLASS, _ = mat("Glass", (0.6, 0.7, 0.8), rough=0.05)
M_SNOWP, _ = emit_mat("SnowFlake", (0.9, 0.95, 1.0), 1.0)
M_DIRT, _ = mat("Dirt", (0.35, 0.23, 0.12), rough=0.9)

# ================= the set =================
def elbow_pts(corners, rad=4.0):
    P = [Vector(c) for c in corners]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        out += [b + (a - b).normalized() * rad, b + (c - b).normalized() * rad]
    out.append(P[-1]); return chaikin(out, 3)
XH0, XH1, ZB = -500.0, 500.0, -300.0         # house walls, basement floor
TX0, TX1, TZ, TY = 500.0, 2300.0, -170.0, 60.0  # trench (x range, floor, width from the cut plane)
YP = 30.0                                     # pipe line (in the trench, behind the cut plane y = 0)
# soil (cut face at y = 0)
box("SoilDeep", -6000, 8000, 0, 2500, -7000, ZB, M_SOIL)
box("SoilL", -6000, XH0, 0, 2500, ZB, 0, M_SOIL)
box("SoilUnderTrench", TX0, TX1, 0, 2500, ZB, TZ, M_SOIL)
box("SoilR", TX1, 8000, 0, 2500, ZB, 0, M_SOIL)
M_TWALL, _ = concrete_mat("TrenchWall", (0.16, 0.10, 0.06), 0.02)
box("SoilBehindTrench", TX0, TX1, TY, 2500, TZ, 0, M_TWALL)          # darker: reads as the far wall of the open trench
box("SoilUnderHouse", XH0, XH1, 600, 2500, ZB, 0, M_SOIL)
# backfill of the trench: front (y 0..32, cut away after "now" so the loop shows) and back (y 32..60); unit height, scaled in z
BACKF = box("BackfillFront", TX0, TX1, 0.0, 32.0, 0, 1, M_SOIL); BACKB = box("BackfillBack", TX0, TX1, 32.0, TY, 0, 1, M_SOIL)
def dig_frac(t):
    if t < C["dig"]: return 1.0
    if t < C["buried"]: return 1.0 - ease((t - C["dig"]) / (C["deep"] + 0.3 - C["dig"]))
    return ease((t - C["buried"]) / (C["again"] + 0.5 - C["buried"]))
def front_frac(t):
    if t < C["ten"]: return 0.0                       # hook: final state, section open
    if t < C["now"]: return dig_frac(t)
    return 0.0
def back_frac(t):
    if t < C["ten"]: return 1.0
    return dig_frac(t)
for o, fn in ((BACKF, front_frac), (BACKB, back_frac)):
    bake_loc(o, lambda t: (0, 0, TZ)); bake_scale(o, lambda t, fn=fn: (1, 1, max(0.01, -TZ * fn(t))))
# basement: walls, floor slab, room above
box("BaseFloor", XH0, XH1, 0, 600, ZB - 20, ZB, M_CONC)
box("BaseWallL", XH0 - 25, XH0, 0, 600, ZB - 20, 0, M_CONC)
bm = bmesh.new()
add_box(bm, XH1, XH1 + 25, 0, 600, ZB - 20, -165); add_box(bm, XH1, XH1 + 25, 0, 600, -100, 0)
add_box(bm, XH1, XH1 + 25, 45, 600, -165, -100)                    # the loop pipes pass through at y 30
mesh_obj("BaseWallR", bm, M_CONC)
box("BaseWallBack", XH0, XH1, 600, 625, ZB - 20, 0, M_CONC)
bm = bmesh.new()
add_box(bm, XH0, 220, 0, 600, -12, 0); add_box(bm, 280, XH1, 0, 600, -12, 0); add_box(bm, 220, 280, 100, 600, -12, 0)
mesh_obj("GroundFloor", bm, M_WOOD)
box("Register", 220, 280, 40, 100, -1.5, 0, M_STEEL)
box("WallBack", XH0, XH1, 600, 620, 0, 300, M_WALL)
box("WallL", XH0 - 20, XH0, 0, 620, 0, 300, M_SIDING); box("WallR", XH1, XH1 + 20, 0, 620, 0, 300, M_SIDING)
box("Ceiling", XH0 - 20, XH1 + 20, 0, 620, 300, 312, M_WALL)
prism("Roof", [(XH0 - 60, 300), (XH1 + 60, 300), (0, 560)], 0, 660, M_ROOF)
box("WinLight", -200, -40, 598, 599, 110, 230, M_WINDOWL)
rbox("Sofa", -380, -120, 380, 520, 0, 85, 12, M_SOFA, seg=2)
rbox("SofaBack", -380, -120, 500, 560, 0, 140, 10, M_SOFA, seg=2)
# yard surface: grass (summer) + snow (winter)
GR = [box("GrassL", -6000, XH0, 0, 2500, -1, 1, M_GRASS), box("GrassR", TX0 + 25, 8000, 0, 2500, -1, 1, M_GRASS)]
SN = [box("SnowL", -6000, XH0, 0, 2500, 0, 7, M_SNOW), box("SnowR", TX0 + 25, 8000, TY, 2500, 0, 7, M_SNOW),
      box("SnowR2", TX1, 8000, 0, TY, 0, 7, M_SNOW), box("SnowRoofA", XH0 - 60, 0, 0, 660, 300, 304, M_SNOW)]
SNT = box("SnowTrench", TX0 + 25, TX1, 0, TY, 0, 7, M_SNOW)
SUMMER = (C["summer"], C["would"])
for o in SN: windows(o, [(0, SUMMER[0]), (SUMMER[1], DUR + 1)])
windows(SNT, [(0, C["ten"]), (C["ten"], C["dig"]), (C["again"] + 0.6, SUMMER[0]), (SUMMER[1], DUR + 1)])
SN[3].rotation_euler = (0, math.atan2(260, 560), 0); SN[3].location = (XH0 - 60 - (XH0 - 60) * 0, 0, 0)
SN[3].hide_render = True; SN[3].hide_viewport = True                    # (roof snow handled by the roof colour; flat box would float)
for o in GR: windows(o, [SUMMER])
bm = bmesh.new()
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=110, radius2=0, depth=480)["verts"]: v.co.z += 290
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=14, radius2=14, depth=60)["verts"]: v.co.z += 30
for f in bm.faces: f.material_index = 0 if f.calc_center_median().z > 55 else 1
PINE = mesh_obj("PineInst", bm, [M_PINE, M_TRUNK])
TREEBED = box("TreeBed", -6000, 8000, 1100, 2500, 7, 7.2, M_SNOW)
fx.scatter(TREEBED, PINE, density=0.0000012, scale_min=0.7, scale_max=1.5, seed=4)
LUMPI = obj_from("SnowLumpInst", sphere_mesh("SnowLumpMesh", 14.0, 1), M_SNOW)
fx.scatter(SN[1], LUMPI, density=0.000006, scale_min=0.4, scale_max=1.6, seed=9)
# vertical bore holes (the alternative: a few narrow holes 100-400 ft down; stylised depth)
BORES, DRILLS = [], []
for k, x in enumerate((1000, 1500, 2000)):
    t0 = C["narrow"] + 0.25 * k
    h = box(f"Bore{k}", x - 22, x + 22, -0.5, YP + 12, -3600, 0, M_HOLE)
    bake_loc(h, lambda t: (0, 0, 0)); bake_scale(h, lambda t, t0=t0: (1, 1, max(0.002, ease((t - t0) / (C["down2"] + 0.2 - t0)))))
    windows(h, [(t0, C["into"])]); BORES.append(h)
    d = cyl(f"Drill{k}", 18, 160, "Z", (x, YP - 22, 80), M_STEEL, seg=16)
    bake_loc(d, lambda t, t0=t0: (0, 0, -3600 * ease((t - t0) / (C["down2"] + 0.2 - t0))))
    windows(d, [(t0, C["into"])]); DRILLS.append(d)
# the ground loop: out along the bottom (z -150), U-turn at the far end, back on top (z -115), into the heat pump
OUTP = elbow_pts([(330, YP, -150), (TX1 - 50, YP, -150)], 1)
LOOP_PTS = [(330, YP, -150), (TX1 - 50, YP, -150), (TX1 - 30, YP, -132), (TX1 - 50, YP, -115), (330, YP, -115)]
LOOP, LOOPP = tube("GroundLoop", elbow_pts(LOOP_PTS, 14), 7.0, M_HDPE, seg=16)
def loop_vis(t): return t < C["ten"] or t >= C["into"]
windows(LOOP, [(0, C["ten"]), (C["into"], DUR + 1)])
def loop_in(t):     # the pipe is laid in the trench on "loop" (drops in from above)
    if t < C["ten"]: return 0.0
    return 160.0 * (1 - ease((t - C["loop"]) / 0.8))
bake_loc(LOOP, lambda t: (0, 0, loop_in(t)))
glow(B_HDPE, [(0, 0.0), (C["pipes"] - 0.05, 0.0), (C["pipes"] + 0.25, 1.2), (C["years"] + 0.5, 1.2), (C["would"], 0.0)])
# flow beads along the loop: winter = cold out (cyan), warm back (orange); summer = reversed colours
OUT_PATH = [(330, YP - 7.5, -150), (TX1 - 50, YP - 7.5, -150), (TX1 - 32, YP - 7.5, -132)]
RET_PATH = [(TX1 - 32, YP - 7.5, -132), (TX1 - 50, YP - 7.5, -115), (330, YP - 7.5, -115)]
WIN_FLOW = [(0, C["ten"]), (C["pump"] - 0.2, C["summer"]), (C["would"], DUR + 1)]
FLOW_SP = lambda t: 260.0
beads2("OutCold", OUT_PATH, 40, 3.2, M_COLD, WIN_FLOW, integ(FLOW_SP))
beads2("RetWarm", RET_PATH, 40, 3.2, M_HOT, WIN_FLOW, integ(FLOW_SP))
beads2("OutHot", OUT_PATH, 40, 3.2, M_HOT, [SUMMER], integ(FLOW_SP))
beads2("RetCool", RET_PATH, 40, 3.2, M_COLD, [SUMMER], integ(FLOW_SP))
# ground heat into the loop (winter, "soaks up heat") and house heat out into the ground (summer)
random.seed(8)
HEATIN = []
for k in range(16):
    x = random.uniform(TX0 + 150, TX1 - 80); z0 = random.choice((-260.0, -40.0, -280.0)); zt = -150 if z0 < -150 else -115
    HEATIN += beads2(f"HeatIn{k}", [(x + random.uniform(-40, 40), -1.0, z0), (x, -1.0, (z0 + zt) / 2), (x, YP - 6, zt)], 2, 2.6, M_HEATB,
                     [(C["downthere"] - 0.1, C["inside"]), (0, C["ten"])], integ(lambda t: 55.0), smooth=False)
for k in range(12):
    x = random.uniform(TX0 + 150, TX1 - 80); zt = random.choice((-280.0, -40.0))
    beads2(f"HeatOut{k}", [(x, YP - 6, -132), (x + random.uniform(-40, 40), -1.0, (zt - 132) / 2), (x, -1.0, zt)], 2, 2.6, M_HOT, [SUMMER], integ(lambda t: 55.0), smooth=False)
# heat pump in the basement (front panel off): compressor, coil, fan; refrigerant loop; duct up to the floor register
open_box("HeatPump", 150, 330, 20, 150, ZB, -120, 3.0, M_UNIT, open_=("front",))
box("HPBack", 153, 327, 146, 147, ZB + 3, -123, M_UNITIN)
COMP = full_cyl("Compressor", 24, 205, 85, ZB + 5, ZB + 75, M_COMP)
glow(B_COMP, [(0, 0.0), (C["compressor"] - 0.05, 0.0), (C["squeezes"] + 0.1, 3.5), (C["air2"] + 0.4, 1.0), (C["three"], 3.0), (C["units"] + 0.6, 1.0)])
bm = bmesh.new()
for k in range(7): add_box(bm, 270, 300, 60, 66, ZB + 20 + k * 18, ZB + 28 + k * 18)
mesh_obj("Coil", bm, M_COIL)
FAN = cyl("Fan", 34, 4, "Z", (240, 85, -140), M_STEEL, seg=24)
for k in range(4):
    blade = box(f"FanBlade{k}", 0, 32, -5, 5, -1, 1, M_DUCT); par(blade, FAN); blade.location = (-240, -85, 140 - 140); blade.rotation_euler = (0, 0, k * math.pi / 2)
bake_rot(FAN, lambda t: (0, 0, t * 9.0 if (t < C["ten"] or t >= C["fan"]) else 0.0))
REF_C = [(300, 70, ZB + 30), (300, 70, ZB + 140), (230, 70, ZB + 150)]
REF_H = [(230, 70, ZB + 150), (205, 70, ZB + 90), (205, 70, ZB + 40), (300, 70, ZB + 30)]
beads2("RefCold", REF_C, 6, 3.0, M_COLD, [(C["refrigerant"] - 0.2, C["theres"] + 1.5), (0, C["ten"])], integ(lambda t: 90.0), smooth=False)
beads2("RefHot", REF_H, 7, 3.4, M_HOT, [(C["compressor"] - 0.1, C["theres"] + 1.5), (0, C["ten"])], integ(lambda t: 90.0), smooth=False)
open_box("Duct", 220, 280, 40, 100, -120, 0, 2.0, M_DUCT, open_=("front", "top", "bottom"))
WARMAIR = []
for k in range(5):
    WARMAIR += beads2(f"WarmAir{k}", [(250, 70, -110), (250, 70, -5), (250 + (k - 2) * 50, 70 + k * 40, 90), (250 + (k - 2) * 120, 200 + k * 60, 220)], 4, 3.6, M_HOT,
                      [(0, C["ten"]), (C["fan"] - 0.1, C["summer"]), (C["would"], DUR + 1)], integ(lambda t: 120.0))
COOLAIR = []
for k in range(5):
    COOLAIR += beads2(f"CoolAir{k}", [(250, 70, -110), (250, 70, -5), (250 + (k - 2) * 50, 70 + k * 40, 90), (250 + (k - 2) * 120, 200 + k * 60, 220)], 4, 3.6, M_COLD,
                      [SUMMER], integ(lambda t: 120.0))
# power in: gold beads along the cable from the wall to the unit ("unit of electricity")
box("Cable", 110, 114, 40, 44, -260, -20, M_DUCT)
beads2("Power", [(112, 38, -20), (112, 38, -260), (150, 38, -262)], 3, 3.0, M_POWER, [(C["units"] - 0.3, C["summer"])], integ(lambda t: 160.0), smooth=False)
# ---------- rigid body: dirt clods fall back into the trench on "buried" ----------
random.seed(13)
CLODS = []
for k in range(22):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * random.uniform(10, 18), v.co.y * random.uniform(8, 12), v.co.z * random.uniform(7, 12)))
    o = mesh_obj(f"Clod{k}", bm, M_DIRT); o.location = (random.uniform(TX0 + 400, TX1 - 600), random.uniform(8, 26), random.uniform(40, 160)); CLODS.append(o)
for o in CLODS: windows_r(o, [(C["buried"], C["never"])])
FLOORT = box("TrenchFloorCatch", TX0, TX1, -5, TY, TZ - 5, TZ, None); FLOORT.hide_render = True
fx.rigid(CLODS, passive=[FLOORT, LOOP], mass=0.5, friction=0.9, bounce=0.05)
try:
    for o in CLODS:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(C["buried"]))
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(C["buried"]) + 1)
    scene.rigidbody_world.substeps_per_frame = 10
except Exception as e: print("kinematic keys skipped", e)
# ---------- particles: snow (winter), dirt spray while digging ----------
EMITTERS = []
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
for v in bm.verts: v.co = Vector((v.co.x * 2200 + 800, v.co.y * 900 + 700, 1400))
SNOWE = mesh_obj("SnowEmitter", bm, None)
pm = fx.particles(SNOWE, "rain", 1, F(C["summer"]), count=5000)
if pm:
    particle_mat(pm, M_SNOWP, 3.0, -120.0, 300, 0.04)
    try: pm.particle_system.settings.frame_start = -300
    except Exception: pass
EMITTERS.append(SNOWE)
DIRTE = box("DirtEmitter", TX0 + 100, TX1 - 100, 10, 50, -2, 0, None)
pm = fx.particles(DIRTE, "mud", F(C["dig"]), F(C["deep"] + 0.3), count=600)
if pm: particle_mat(pm, M_DIRT, 4.0, 220.0, 22, 1.0)
EMITTERS.append(DIRTE)
# Mantaflow: water + antifreeze poured into the open loop end in the basement (one short shot, laptop bake only)
FL_DOM = box("FillDomain", 320, 430, 0, 70, -175, -90, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("FillInflow", sphere_mesh("FillInMesh", 5.0), None, (345, YP, -100)); FL_IN.display_type = "WIRE"
fx.fluid_domain(FL_DOM, FL_IN, eff=[LOOP], res=48, start=F(C["filled"] - 0.1), end=F(C["filled"] + 2.6), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try:
        mw, _, _ = water_sec("FillWater"); FL_DOM.data.materials.append(mw); windows(FL_DOM, [(C["filled"] - 0.1, C["filled"] + 2.6)])
    except Exception as e: print("fluid material skipped", e)
# soil glows: frost near the surface while it's freezing, warm band deeper on "stays ... fifty to sixty"
keyval(FROST, hard([(0, 0.6), (C["ten"], 0.6), (C["freezing"], 1.0), (C["summer"] - 0.05, 1.0)] + step(C["summer"], 1.0, 0.0) + [(C["would"] - 0.05, 0.0)] + step(C["would"], 0.0, 0.8)))
keyval(WARMV, hard([(0, 0.3), (C["ten"], 0.3), (C["stays"], 1.2), (C["freezing"] + 0.6, 1.2), (C["dig"], 0.3), (C["soaks"], 1.0), (C["inside"], 0.3)]))

# ================= lights + world =================
fx.hdri("sunset", strength=0.55, rotation_deg=160.0, show_background=False)   # light only: the bundled sunset plate shows a plaza with people
def sky_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    u = MATH(nt, "MULTIPLY", MATH(nt, "ADD", sep.outputs["Z"], 300.0), 1.0 / 5000.0, clamp=True)
    ramp = N.new("ShaderNodeValToRGB"); L.new(u, ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (1.0, 0.55, 0.32, 1); ramp.color_ramp.elements[1].color = (0.07, 0.13, 0.32, 1)
    e = ramp.color_ramp.elements.new(0.22); e.color = (0.55, 0.45, 0.60, 1)
    em = N.new("ShaderNodeEmission"); L.new(ramp.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    L.new(em.outputs[0], out.inputs["Surface"]); return m
SKY = box("SkyBackdrop", -14000, 16000, 9000, 9010, -6000, 9000, sky_mat("DuskSky"))
try: SKY.visible_shadow = False; SKY.visible_diffuse = False
except Exception: pass
fx.glare(threshold=1.3, strength=0.3, size=6)
LS = float(arg("--light", "1.0"))
_, SUN = area("SkyKey", (-1500, -2500, 2500), 1500, 1.4e7 * LS, (1.0, 0.85, 0.70), (800, 0, -200))
light_keys(SUN, [(0, 1.4e7 * LS), (C["summer"] - 0.05, 1.4e7 * LS), (C["summer"], 3.2e7 * LS), (C["would"] - 0.05, 3.2e7 * LS), (C["would"], 1.4e7 * LS)])
area("SectionFill", (900, -1500, -400), 1600, 2.2e6 * LS, (0.95, 0.96, 1.0), (900, 0, -500))
area("RoomWarm", (0, 300, 280), 500, 8.0e5 * LS, (1.0, 0.75, 0.45), (0, 300, 0))
area("BasementLight", (240, -100, -60), 300, 2.0e5 * LS, (1.0, 0.95, 0.88), (240, 80, -220))
area("TrenchFill", (1400, -500, 0), 900, 1.2e6 * LS, (1.0, 0.96, 0.9), (1400, 30, -140))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 2.0; cam_d.clip_end = 40000
WIDE = ((-700, -1350, 520), (420, 0, 40), 26)
UNIT = ((240, -430, -150), (240, 80, -205), 30)
TRENCH = ((1400, -320, -95), (1400, YP, -132), 30)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, *WIDE),                                                                    # hook: the house + yard in snow, the loop working underneath
    (C["ten"] - 0.3, (-650, -1300, 480), (450, 0, 30), 26),
    (C["ten"], (1500, -1000, -120), (1500, 0, -260), 28, "cut"),                     # ten feet down: warm band, frosty surface
    (C["freezing"] + 0.5, (1500, -1050, -100), (1500, 0, -240), 28),
    (C["so"], (1250, -760, -20), (1300, 30, -95), 26, "cut"),                       # dig: long trenches
    (C["deep"] + 0.3, (1350, -700, -40), (1350, 30, -100), 26),
    (C["narrow"], (1500, -2500, -900), (1500, 0, -1300), 24, "cut"),                # or narrow holes, straight down
    (C["down2"] + 0.3, (1500, -2600, -1500), (1500, 0, -1750), 24),
    (C["into"], (1100, -430, -30), (1100, YP, -130), 28, "cut"),                    # the loop goes in
    (C["filled"], (440, -300, -110), (390, YP, -132), 30, "cut"),                   # filled with water + antifreeze
    (C["buried"], (1300, -720, 120), (1300, YP, -100), 28, "cut"),                  # buried again
    (C["never"], (-500, -1250, 450), (500, 0, 40), 26, "cut"),                      # you'd never know
    (C["now"], *TRENCH, "cut"),                                                      # the pump pushes the fluid around
    (C["night"], (1250, -500, -60), (1250, YP, -132), 30),
    (C["downthere"], (1750, -520, -120), (1750, YP, -150), 30, "cut"),              # soaks up heat
    (C["inside"], *UNIT, "cut"),                                                     # the heat pump
    (C["compressor"], (205, -260, -200), (215, 80, -235), 32, "cut"),              # compressor
    (C["fan"], (300, -760, 60), (260, 60, -40), 28, "cut"),                          # fan, duct, warm room
    (C["cooled"], (800, -620, -70), (800, YP, -132), 30, "cut"),                    # cooled fluid heads back down
    (C["theres"], (-100, -1150, 250), (40, 0, 80), 26, "cut"),                          # no flame anywhere
    (C["coldest"], (-750, -1400, 560), (400, 0, 40), 26, "cut"),                    # the coldest nights
    (C["three"], *UNIT, "cut"),                                                      # 3-6 units of heat per unit of electricity
    (C["summer"], (-650, -1350, 500), (450, 0, 30), 26, "cut"),                     # summer: runs backwards
    (C["dumps"], (1500, -900, -60), (1500, YP, -140), 28, "cut"),
    (C["pipes"], (1600, -820, -20), (1600, YP, -130), 28, "cut"),                   # 50+ years
    (C["would"], (-700, -1350, 520), (420, 0, 40), 26, "cut"),                      # CTA
    (DUR, (-850, -1600, 600), (420, 0, 50), 26),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0, min(22.0, 0.02 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in (
            "ColdBead", "HotBead", "GroundHeat", "PowerBead", "SnowFlake"):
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
else: fx.bake_rigid(max(1, F(C["buried"]) - 10), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
AP = {"deep": (1500, 0, -420), "surface": (1500, 0, 8), "trench": (1300, 0, -60), "bore": (1500, 0, -1800), "loop": (1100, 0, -132), "pipe": (1700, 0, -150),
      "ret": (1800, 0, -115), "fill": (360, 0, -115), "heatpump": (240, 0, -150), "comp": (205, 0, -260), "coil": (285, 0, -200), "duct": (250, 0, -60),
      "register": (250, 0, 0), "room": (0, 300, 150), "yard": (1300, 0, 10), "house": (0, 0, 420)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "dig": RR(C["dig"], C["deep"] + 0.3), "drill": RR(C["narrow"], C["down2"] + 0.2),
          "loop_in": RR(C["loop"], C["loop"] + 0.8), "fill": RR(C["filled"] - 0.1, C["filled"] + 2.6), "bury": RR(C["buried"], C["again"] + 0.5),
          "flow": RR(C["pump"] - 0.2, C["summer"]), "heat_in": RR(C["downthere"] - 0.1, C["inside"]), "compress": round(C["squeezes"], 3),
          "fan": RR(C["fan"], C["summer"]), "power": RR(C["units"] - 0.3, C["summer"]), "summer": RR(C["summer"], C["would"]), "snow": RR(0.0, C["summer"])}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
if "--hide" in ARGS:                            # debug: hide objects by name prefix
    for o_ in scene.objects:
        if any(o_.name.startswith(p) for p in arg("--hide").split(",")):
            o_.animation_data_clear() if False else None; o_.hide_render = True
            try:
                for fc in o_.animation_data.action.fcurves:
                    if fc.data_path == "hide_render": o_.animation_data.action.fcurves.remove(fc)
            except Exception: pass
fx.upgrade(os.path.join(os.path.dirname(os.path.abspath(__file__)), "upgrade.json"))   # Rizky 5 Dec 2026 retrofit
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
