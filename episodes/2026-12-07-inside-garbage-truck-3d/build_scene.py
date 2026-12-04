# What happens to your trash inside a garbage truck (3d-68): "Inside a garbage truck, your trash gets squeezed against a steel wall that
# slowly backs out of the way." Generic rear loader on a street at dawn, cut open at y = 0 (camera at -y): lift flips the can -> bags fall
# into the hopper (rigid) -> packer blade unsweep / sweep cycles -> ejector panel starts behind the hopper and backs toward the cab under
# the strokes, packed trash grows -> full -> landfill: tailgate up, panel pushes the load out -> a lithium battery in a bag is crushed,
# sparks + fire glow in the packed trash. Illustrative, 1 unit = 1 cm. Generic truck, no brand, no text, no people, no animals.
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
CUES = [("inside","Inside"),("garbage","garbage"),("truck","truck,"),("squeezed","squeezed"),("steel","steel"),("wall","wall"),("backs","backs"),("way","way."),
  ("and","And"),("small","small"),("bin","bin"),("fire","fire."),("heres","Here's"),("lift","lift"),("grabs","grabs"),("flips","flips"),("back","back,"),("falls","falls"),
  ("trough","trough"),("hopper","hopper."),("then","Then"),("packer","packer"),("blade","blade"),("swings","swings"),("pile","pile,"),("comes","comes"),("sweeps","sweeps"),
  ("body","body."),("its","Its"),("pointed","pointed"),("breaks","breaks"),("pushes","pushes."),("now","Now"),("trick","trick."),("inside2","Inside"),("hydraulic","hydraulic"),
  ("ejector","ejector"),("panel","panel."),("start","start"),("route","route,"),("behind","behind"),("hopper2","hopper."),("every","Every"),("stroke","stroke"),("shoves","shoves"),
  ("wall2","wall"),("pushes2","pushes"),("sliding","sliding"),("cab","cab"),("harder","harder."),("so","So"),("packed","packed"),("tighter","tighter"),("front","front"),("full","full."),
  ("landfill","landfill,"),("tailgate","tailgate"),("lifts","lifts,"),("slides","slides"),("pushing","pushing"),("out","out."),("now2","Now"),("danger","danger."),("lithium","lithium"),
  ("vape","vape,"),("phone","phone"),("tool","tool"),("blade2","blade"),("crush","crush"),("damaged","damaged"),("fire2","fire"),("trash","trash."),("thats","That's"),
  ("batteries","batteries"),("dropoff","drop-off,"),("bin2","bin."),("whats","What's"),("strangest","strangest"),("truck2","truck?"),("tell","Tell"),("comments","comments.")]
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

# ================= materials (this episode) =================
def trash_mat(name):
    """packed trash block: voronoi cells in mixed bag / paper / plastic colours."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeNewGeometry"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 0.09
    L.new(tc.outputs["Position"], vo.inputs["Vector"])      # world space: the block is scaled in x every frame
    ramp = N.new("ShaderNodeValToRGB"); L.new(vo.outputs["Color"], ramp.inputs[0]) if False else None
    sep = N.new("ShaderNodeSeparateColor"); L.new(vo.outputs["Color"], sep.inputs[0]); L.new(sep.outputs[0], ramp.inputs[0])
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements; els[0].color = (0.04, 0.05, 0.04, 1); els[1].position = 0.85; els[1].color = (0.75, 0.70, 0.55, 1)
    for p, c in ((0.2, (0.10, 0.22, 0.10, 1)), (0.35, (0.85, 0.85, 0.82, 1)), (0.5, (0.06, 0.06, 0.07, 1)), (0.62, (0.55, 0.40, 0.22, 1)), (0.75, (0.20, 0.30, 0.55, 1))):
        e = els.new(p); e.color = c
    L.new(ramp.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.6
    return m
M_BODY, _ = mat("TruckBody", (0.92, 0.93, 0.94), rough=0.35, metallic=0.2)
M_BODYIN, _ = mat("BodyInside", (0.30, 0.32, 0.34), rough=0.5, metallic=0.6)
M_GREEN, _ = mat("TruckGreen", (0.10, 0.42, 0.22), rough=0.3, metallic=0.3)
M_CHASSIS, _ = mat("Chassis", (0.06, 0.06, 0.07), rough=0.5, metallic=0.5)
M_TIRE, _ = mat("Tire", (0.02, 0.02, 0.02), rough=0.7)
M_RIM, _ = mat("Rim", (0.7, 0.7, 0.72), rough=0.25, metallic=1.0)
M_GLASS, _ = mat("CabGlass", (0.05, 0.08, 0.10), rough=0.05, metallic=0.3)
M_STEEL, _ = mat("Steel", (0.62, 0.64, 0.66), rough=0.3, metallic=1.0)
M_EJECT, B_EJECT = mat("EjectorPanel", (0.85, 0.55, 0.10), rough=0.35, metallic=0.5, emit_rgb=GOLD)
M_BLADE, B_BLADE = mat("PackerBlade", (0.75, 0.15, 0.10), rough=0.35, metallic=0.5, emit_rgb=RED)
M_CYL, _ = mat("HydraulicCyl", (0.80, 0.82, 0.85), rough=0.15, metallic=1.0)
M_TRASH = trash_mat("PackedTrash")
M_BAGB, _ = mat("BagBlack", (0.03, 0.03, 0.035), rough=0.35)
M_BAGW, _ = mat("BagWhite", (0.82, 0.82, 0.80), rough=0.4)
M_BAGG, _ = mat("BagGreen", (0.12, 0.25, 0.12), rough=0.4)
M_CAN, _ = mat("TrashCan", (0.12, 0.30, 0.16), rough=0.5)
M_ASPH, _ = concrete_mat("Asphalt", (0.10, 0.10, 0.11), 0.3)
M_WALK, _ = concrete_mat("Sidewalk", (0.55, 0.55, 0.53), 0.05)
M_GRASS, _ = mat("Grass", (0.16, 0.30, 0.10), rough=0.8)
M_TREE, _ = mat("TreeLeaves", (0.12, 0.25, 0.10), rough=0.8)
M_TRUNK, _ = mat("Trunk", (0.22, 0.14, 0.08), rough=0.8)
M_HOUSE, _ = mat("HouseWall", (0.70, 0.66, 0.58), rough=0.6)
M_ROOFH, _ = mat("HouseRoof", (0.25, 0.20, 0.18), rough=0.6)
M_DIRT, _ = concrete_mat("LandfillDirt", (0.30, 0.22, 0.14), 0.01)
M_BATT, B_BATT = mat("Battery", (0.10, 0.12, 0.14), rough=0.4, emit_rgb=ORANGE)
M_FIRE, B_FIRE = emit_mat("FireGlow", (1.0, 0.45, 0.10), 0.0)
M_LAMP, _ = emit_mat("HeadLamp", (1.0, 0.95, 0.8), 6.0)

# ================= the set =================
# street (truck along x, cab at +x, rear/hopper at -x), cut plane y = 0: near half of body + hopper removed
box("Street", -4000, 4000, -1200, 400, -2, 0, M_ASPH)
box("Curb", -4000, 4000, 400, 430, 0, 15, M_WALK); box("Sidewalk", -4000, 4000, 430, 600, 0, 14, M_WALK)
LAWN = box("Lawn", -4000, 4000, 600, 2600, 0, 12, M_GRASS)
bm = bmesh.new()
for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=150)["verts"]: v.co.z += 420
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=16, radius2=12, depth=300)["verts"]: v.co.z += 150
for f in bm.faces: f.material_index = 0 if f.calc_center_median().z > 280 else 1
TREE = mesh_obj("TreeInst", bm, [M_TREE, M_TRUNK])
TREEBED = box("TreeBed", -4000, 4000, 1300, 2600, 12, 12.2, M_GRASS)
fx.scatter(TREEBED, TREE, density=0.0000012, scale_min=0.7, scale_max=1.3, seed=12)
for k, x in enumerate((-2600, -900, 900, 2600)):
    box(f"House{k}", x - 450, x + 450, 1500, 2300, 12, 520, M_HOUSE); prism(f"HouseRoof{k}", [(x - 500, 520), (x + 500, 520), (x, 760)], 1480, 2320, M_ROOFH)
# chassis, wheels, cab
box("Frame", -470, 400, -80, 80, 55, 95, M_CHASSIS)
for k, x in enumerate((300, -150, -260)):
    for y in (-105, 105):
        cyl(f"Tire{k}{'a' if y < 0 else 'b'}", 52, 34, "Y", (x, y, 52), M_TIRE, seg=32)
        cyl(f"Rim{k}{'a' if y < 0 else 'b'}", 30, 36, "Y", (x, y, 52), M_RIM, seg=24)
rbox("Cab", 250, 430, -122, 122, 95, 340, 12, M_BODY, seg=2)
box("CabGlassFront", 428, 432, -110, 110, 230, 325, M_GLASS); box("CabGlassSide", 290, 400, -124, -121, 230, 320, M_GLASS)
box("CabStripe", 250, 432, -123, 123, 140, 170, M_GREEN)
for y in (-90, 90): full_cyl(f"HeadLamp{y}", 9, 433, y, 120, 130, M_LAMP) if False else box(f"HeadLamp{y}", 430, 434, y - 15, y + 15, 118, 135, M_LAMP)
# body (far half only, y >= 0): floor, far wall, roof, front wall; green stripe on the far wall's outside
box("BodyFloor", -330, 240, 0, 122, 95, 110, M_BODYIN); box("BodyFarWall", -330, 240, 112, 122, 95, 372, M_BODY)
box("BodyRoof", -330, 240, 0, 122, 362, 372, M_BODY); box("BodyFront", 230, 240, 0, 122, 95, 372, M_BODY)
box("BodyFarStripe", -330, 240, 122, 124, 140, 175, M_GREEN)
box("BodyEdgeTop", -330, 240, -1, 2, 362, 372, M_STEEL); box("BodyEdgeBot", -330, 240, -1, 2, 95, 110, M_STEEL)
# tailgate (hopper + blade housing), hinged at the top front of the tailgate
TG = empty("Tailgate"); TG.location = (-330, 0, 372)
def tg_box(name, x0, x1, y0, y1, z0, z1, m_):
    o = box(name, x0 + 330, x1 + 330, y0, y1, z0 - 372, z1 - 372, m_); par(o, TG); return o
tg_box("HopperFloor", -480, -330, 0, 122, 100, 118, M_BODYIN); tg_box("HopperLip", -492, -480, 0, 122, 100, 220, M_BODY)
tg_box("TailFarWall", -492, -330, 112, 122, 100, 372, M_BODY); tg_box("TailRoof", -492, -330, 0, 122, 360, 372, M_BODY)
tg_box("TailBack", -492, -482, 0, 122, 280, 372, M_BODY); tg_box("TailStripe", -492, -330, 122, 124, 140, 175, M_GREEN)
tg_box("TailEdge", -492, -330, -1, 2, 100, 118, M_STEEL)
def tg_rot(t):
    if C["landfill"] <= t < C["now2"]: return (0, math.radians(55) * ease((t - C["tailgate"]) / 1.2), 0)
    return (0, 0, 0)
bake_rot(TG, tg_rot)
# packer blade on a slide inside the tailgate: unsweep (up + back over the pile), down, sweep forward into the body
BPIV = empty("BladePivot"); par(BPIV, TG)
par(box("BladePlate", -10, 10, 2, 112, -190, 0, M_BLADE), BPIV)
par(prism("BladeEdge", [(-10, -190), (10, -190), (0, -210)], 2, 112, M_BLADE), BPIV)
par(cyl("BladeHinge", 8, 112, "Y", (0, 57, 0), M_STEEL), BPIV)
def cycling(t):
    """(phase 0..1, period) while the packer runs, else None."""
    wins = [(0.0, C["heres"], 3.0), (C["then"], C["every"], 3.2), (C["every"], C["full"], 1.6), (C["now2"], DUR + 1, 3.0)]
    for a, b, P in wins:
        if a <= t < b: return ((t - a) % P) / P, P
    return None
def blade_state(t):
    c = cycling(t)
    if c is None: return -45.0, 0.0
    p, _ = c
    if p < 0.3: return -45 + 115 * ease(p / 0.3), -30.0 * ease(p / 0.3)            # unsweep: swing up + back, slide back
    if p < 0.5: return 70 - 50 * ease((p - 0.3) / 0.2), -30.0                       # down into the hopper
    return 20 - 65 * ease((p - 0.5) / 0.5), -30.0 + 30.0 * ease((p - 0.5) / 0.5)   # sweep forward up into the body
bake_loc(BPIV, lambda t: (-70 + blade_state(t)[1], 0, -42))
bake_rot(BPIV, lambda t: (0, math.radians(blade_state(t)[0]), 0))
glow(B_BLADE, [(0, 0.0), (C["packer"] - 0.05, 0.0), (C["blade"] + 0.2, 1.5), (C["breaks"] + 0.6, 1.5), (C["its"] + 3.0, 0.0), (C["blade2"], 0.0), (C["crush"] + 0.1, 1.5), (C["fire2"], 0.0)])
# ejector panel + telescoping cylinder; packed trash between the body rear and the panel
def eject_x(t):
    if t < C["heres"]: return -40.0
    if t < C["every"]: return -300.0
    if t < C["full"]:
        c = cycling(t); n = int((t - C["every"]) / 1.6); frac = (n + (ease(max(0, (c[0] - 0.6) / 0.4)) if c else 0)) / max(1, (C["full"] - C["every"]) / 1.6)
        return -300.0 + 520.0 * min(1.0, frac)
    if t < C["slides"]: return 220.0
    if t < C["now2"]: return 220.0 - 600.0 * ease((t - C["slides"]) / (C["out"] + 0.4 - C["slides"]))
    return -40.0
EJ = empty("Ejector")
par(box("EjectorPlate", -8, 0, 2, 110, 112, 360, M_EJECT), EJ)
par(box("EjectorRib", 0, 14, 40, 70, 112, 360, M_STEEL), EJ)
bake_loc(EJ, lambda t: (eject_x(t), 0, 0))
glow(B_EJECT, [(0, 0.0), (C["ejector"] - 0.05, 0.0), (C["panel"] + 0.2, 1.8), (C["harder"] + 0.5, 1.8), (C["so"] + 1.0, 0.4), (C["slides"], 1.5), (C["out"] + 0.6, 0.0)])
CYL1 = box("CylOuter", 0, 1, 45, 65, 225, 245, M_CYL); CYL2 = box("CylRod", 0, 1, 50, 60, 230, 240, M_STEEL)
bake_loc(CYL1, lambda t: (100.0, 0, 0)); bake_scale(CYL1, lambda t: (130.0, 1, 1))
bake_loc(CYL2, lambda t: (min(eject_x(t) + 14, 100.0), 0, 0)); bake_scale(CYL2, lambda t: (max(1.0, 100.0 - min(eject_x(t) + 14, 100.0) + 2), 1, 1))
BLOCK = box("PackedTrash", 0, 1, 4, 108, 112, 355, M_TRASH)
def block_span(t):
    e = eject_x(t)
    if C["landfill"] <= t < C["now2"] and t >= C["slides"]: return e - 8 - 550.0, 550.0
    return -330.0, max(0.5, e - 8 + 330.0)
bake_loc(BLOCK, lambda t: (block_span(t)[0], 0, 0)); bake_scale(BLOCK, lambda t: (block_span(t)[1], 1, 1))
windows(BLOCK, [(0, C["heres"]), (C["every"], DUR + 1)])
# landfill ground (only during the eject)
LF = box("LandfillGround", -3000, 1500, -1500, 1500, -1, 0.5, M_DIRT); windows(LF, [(C["landfill"], C["now2"])])
# hopper trash: a cluster that is swept forward into the body each cycle
random.seed(31)
CL_ = empty("HopperTrash")
for k in range(6):
    o = obj_from(f"HopperBag{k}", sphere_mesh(f"HBagMesh{k}", 1.0, 2), [M_BAGB, M_BAGW, M_BAGG][k % 3])
    o.scale = (random.uniform(18, 26), random.uniform(16, 24), random.uniform(14, 20)); o.location = (random.uniform(-40, 40), random.uniform(20, 90), random.uniform(0, 30)); par(o, CL_)
def hop_loc(t):
    c = cycling(t)
    if c is None or c[0] < 0.55: return (-420, 0, 140)
    u = ease((c[0] - 0.55) / 0.45); return (-420 + 110 * u, 0, 140 + 30 * u)
bake_loc(CL_, hop_loc)
windows(CL_, [(0, C["heres"]), (C["then"], C["landfill"]), (C["now2"], DUR + 1)])
# the can on the lift: rises and flips over the back; bags fall into the hopper (rigid body)
LIFT = empty("LiftPivot"); LIFT.location = (-470, -60, 300)
par(full_cyl("Can", 36, -90, 0, -250, -150, M_CAN), LIFT)
for s_ in (-25, 25): par(box(f"LiftArm{s_}", -60, -50, s_ - 3, s_ + 3, -200, 0, M_STEEL), LIFT)
def lift_rot(t):
    a, b = C["lift"], C["hopper"] + 0.6
    if t < a or t > b + 1.0: return 0.0
    if t < C["back"]: return math.radians(150) * ease((t - a) / (C["back"] - a))
    if t < b: return math.radians(150)
    return math.radians(150) * (1 - ease((t - b) / 1.0))
bake_rot(LIFT, lambda t: (0, lift_rot(t), 0))
windows(LIFT, [(C["heres"], C["then"])])
BAGS = []
for k in range(6):
    o = obj_from(f"FallBag{k}", sphere_mesh(f"FBagMesh{k}", 1.0, 2), [M_BAGB, M_BAGW, M_BAGG][k % 3])
    o.scale = (random.uniform(15, 22), random.uniform(14, 20), random.uniform(12, 18)); o.location = (random.uniform(-470, -420), random.uniform(10, 90), 300 + k * 25); BAGS.append(o)
for o in BAGS: windows_r(o, [(C["falls"], C["then"])])
HOPF = box("HopperCatch", -480, -330, 0, 122, 100, 118, None); HOPF.hide_render = True
HOPW = box("HopperCatchWall", -495, -480, 0, 122, 100, 260, None); HOPW.hide_render = True
fx.rigid(BAGS, passive=[HOPF, HOPW], mass=1.0, friction=0.7, bounce=0.1)
try:
    for o in BAGS:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(C["falls"]))
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(C["falls"]) + 1)
    scene.rigidbody_world.substeps_per_frame = 10
except Exception as e: print("kinematic keys skipped", e)
# the battery: glowing in a bag in the hopper, crushed by the blade, fire in the packed trash
BATT = box("Battery", -4, 4, -2, 2, -9, 9, M_BATT)
def batt_loc(t):
    if t < C["crush"]: return (-430, 30, 150)
    return (-300, 30, 190)
bake_loc(BATT, batt_loc); bake_rot(BATT, lambda t: (0, math.radians(35), 0))
windows(BATT, [(0, C["heres"]), (C["lithium"] - 0.2, C["thats"])])
glow(B_BATT, [(0, 1.5), (C["lithium"], 1.5), (C["phone"], 3.0), (C["crush"], 6.0), (C["damaged"], 3.0)])
FIREB = box("FireGlow", -330, -270, 6, 60, 150, 240, M_FIRE); windows(FIREB, [(0, C["heres"]), (C["crush"], C["thats"])])
glow(B_FIRE, [(0, 1.0), (C["heres"], 1.0), (C["crush"], 0.0), (C["fire2"], 2.5), (C["trash"] + 0.6, 4.0)])
_, FIREL = point("FireLight", (-300, -30, 200), 0.0, (1.0, 0.5, 0.15), radius=10.0)
light_keys(FIREL, [(0, 3.0e4), (C["heres"] - 0.05, 3.0e4), (C["heres"], 0.0), (C["fire2"] - 0.05, 0.0), (C["fire2"] + 0.3, 5.0e4), (C["thats"] - 0.05, 5.0e4), (C["thats"], 0.0)])
# ---------- particles: sparks from the crushed battery, dust when the can dumps ----------
EMITTERS = []
SPE = obj_from("SparkEmitter", sphere_mesh("SparkMesh", 6.0, 1), None, (-300, 25, 200))
pm = fx.particles(SPE, "sparks", F(C["crush"]), F(C["thats"]), count=400)
if pm: pm.particle_system.settings.normal_factor = 120.0
EMITTERS.append(SPE)
SPE0 = obj_from("SparkEmitterHook", sphere_mesh("SparkMesh0", 6.0, 1), None, (-300, 25, 200))
pm = fx.particles(SPE0, "sparks", 1, F(C["heres"]), count=150)
if pm: pm.particle_system.settings.normal_factor = 120.0
EMITTERS.append(SPE0)
DUE = obj_from("DumpDust", sphere_mesh("DustMesh", 20.0, 1), None, (-430, 50, 300))
pm = fx.particles(DUE, "dust", F(C["falls"]), F(C["hopper"] + 1.0), count=300)
if pm: pm.particle_system.settings.normal_factor = 40.0
EMITTERS.append(DUE)
# Mantaflow: liquid squeezed out of the trash at the first sweep (one short shot, laptop bake only)
FL_DOM = box("SqueezeDomain", -490, -330, 0, 120, 100, 220, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("SqueezeInflow", sphere_mesh("SqInMesh", 5.0), None, (-410, 50, 150)); FL_IN.display_type = "WIRE"
fx.fluid_domain(FL_DOM, FL_IN, eff=[HOPF], res=48, start=F(C["sweeps"] - 0.2), end=F(C["sweeps"] + 2.8), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try:
        mw, _, _ = water_sec("SqueezeLiquid", glow_rgb=(0.6, 0.5, 0.2), vol_rgb=(0.45, 0.35, 0.15)); FL_DOM.data.materials.append(mw); windows(FL_DOM, [(C["sweeps"] - 0.2, C["sweeps"] + 2.8)])
    except Exception as e: print("fluid material skipped", e)

# ================= lights + world =================
fx.hdri("sunrise", strength=0.5, rotation_deg=120.0, show_background=False)       # light only: no real-world plate on screen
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
area("Key", (-1200, -1800, 1500), 1500, 6.0e6 * LS, (1.0, 0.85, 0.70), (0, 0, 200))
area("SectionFill", (-100, -900, 300), 900, 1.2e6 * LS, (0.95, 0.96, 1.0), (-100, 0, 230))
area("HopperFill", (-430, -350, 300), 250, 6.0e4 * LS, (1.0, 0.95, 0.9), (-420, 40, 180))
area("BodyFill", (-50, -250, 300), 500, 1.2e5 * LS, (0.95, 0.96, 1.0), (-50, 60, 230))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 40000
WIDE = ((-560, -880, 420), (-80, 0, 250), 26)
HOP = ((-470, -360, 330), (-410, 40, 225), 28)
BODY = ((-40, -760, 300), (-40, 40, 235), 26)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, *WIDE),                                                                    # hook: whole truck cut open, wall + packed trash, sparks
    (C["and"] - 0.2, (-560, -1150, 480), (-60, 0, 220), 26),
    (C["and"], (-420, -330, 260), (-320, 40, 200), 28, "cut"),                       # one small thing can start a fire
    (C["heres"], (-900, -650, 260), (-500, 0, 210), 26, "cut"),                     # the lift grabs the can, flips it
    (C["falls"], *HOP, "cut"),                                                       # falls into the hopper
    (C["then"], (-480, -420, 290), (-400, 40, 220), 28, "cut"),                     # packer blade cycle
    (C["its"], (-400, -260, 220), (-380, 40, 190), 30, "cut"),                      # the pointed edge
    (C["inside2"], *BODY, "cut"),                                                    # the ejector panel
    (C["start"], (-300, -560, 280), (-300, 40, 230), 26, "cut"),                   # right behind the hopper
    (C["every"], (-200, -620, 290), (-200, 40, 230), 26, "cut"),                    # strokes push it back
    (C["so"], (-500, -860, 420), (-60, 0, 250), 26, "cut"),                        # packed tighter until full
    (C["landfill"], (-1000, -650, 400), (-480, 0, 220), 26, "cut"),                 # landfill: tailgate up, eject
    (C["out"] + 0.3, (-1080, -700, 400), (-600, 0, 200), 26),
    (C["now2"], HOP[0], HOP[1], 28, "cut"),                                          # the battery in the hopper
    (C["crush"] - 0.2, (-360, -330, 260), (-320, 40, 205), 28, "cut"),             # crushed, fire in the packed trash
    (C["thats"], *WIDE, "cut"),                                                      # batteries go to a drop-off
    (C["whats"], (-600, -950, 440), (-80, 0, 250), 26, "cut"),                     # CTA
    (DUR, (-700, -1100, 480), (-80, 0, 255), 26),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0, min(22.0, 0.025 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("FireGlow", "HeadLamp"):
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
else: fx.bake_rigid(max(1, F(C["falls"]) - 10), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)


# ================= export cues, events and projected anchors for the typography =================
AP = {"hopper": (-420, 0, 150), "blade": (-430, 0, 260), "ejector": (-300, 0, 300), "ejmid": (-40, 0, 300), "trash": (-200, 0, 230), "can": (-560, -60, 120),
      "tailgate": (-420, 0, 360), "cab": (340, 0, 300), "battery": (-430, 0, 150), "fire": (-300, 0, 200), "front": (220, 0, 300), "truck": (-60, 0, 380)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
strokes = []
for a, b, P in [(0.0, C["heres"], 3.0), (C["then"], C["every"], 3.2), (C["every"], C["full"], 1.6), (C["now2"], DUR, 3.0)]:
    t = a + 0.55 * P
    while t < b - 0.2: strokes.append(round(t, 3)); t += P
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "lift": RR(C["lift"], C["back"]), "falls": round(C["falls"], 3), "strokes": strokes,
          "eject_back": RR(C["every"], C["full"]), "tailgate": RR(C["tailgate"], C["tailgate"] + 1.2), "eject_out": RR(C["slides"], C["out"] + 0.4),
          "crush": round(C["crush"], 3), "fire": RR(C["fire2"], C["thats"]), "hook_fire": RR(0.0, C["heres"])}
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
