# Bottle cap teeth (3d-42): "Those twenty-one teeth on a bottle cap are the only thing keeping your drink from going flat."
# A crown cap = a thin tin- or chrome-plated steel shell with a pleated skirt (21 teeth today; Painter's 1892 crown had 24) and a soft plastic liner.
# On the line a crowning head holds the cap down with a plunger while a narrow throat descends and bends every tooth under the glass bead.
# Cut in half: the teeth hook under the lip, the grip pulls the cap down and squashes the liner on the rounded rim = the real seal (gas in, air out).
# Opener (Painter, 1894): hooks under the teeth, levers them up, the cap pops off.
# Illustrative, 1 unit = 1 mm. Six studio sets along X (0 hero bottle, 300 loose cap, 600 crowning head, 900 half cut, 1200 24 vs 21, 1500 opener).
# Generic parts, no brand, no text, no people. Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--bake-fluid]
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view


ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d
HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, "assets", "vo", "audio_meta.json"), encoding="utf-8"))["scenes"][0]["words"]
FPS, VO = 30, 0.30
DUR = round(WORDS[-1]["end"] + VO + 1.0, 2)   # CTA ending (19-20 Nov): complete question + "Tell me in the comments.", then ~1 s fade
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
CUES = [("those","Those"),("twentyone","twenty-one"),("teeth","teeth"),("bottle","bottle"),("cap","cap"),("only","only"),("drink","drink"),("flat","flat."),
  ("gas","gas"),("inside","inside"),("pushing","pushing"),("up","up"),("lid","lid"),("time","time,"),("one","one"),("weak","weak"),("spot","spot"),
  ("fizz","fizz"),("hiss","hiss"),("out","out."),("its","It's"),("disc","disc"),("steel","steel,"),("plated","plated"),("tin","tin"),("chrome","chrome."),
  ("around","Around"),("edge","edge,"),("pleated","pleated"),("teeth2","teeth,"),("inside2","inside"),("sits","sits"),("soft","soft"),("liner","liner."),
  ("at","At"),("factory","factory,"),("filled","filled"),("slides","slides"),("under","under"),("crowning","crowning"),("head","head."),("plunger","plunger"),
  ("holds","holds"),("flat2","flat"),("glass","glass,"),("narrow","narrow"),("throat","throat"),("comes","comes"),("squeezes","squeezes"),("tooth","tooth"),
  ("inward","inward"),("bends","bends"),("lip","lip"),("neck","neck."),("now","Now"),("cut","cut"),("half","half."),("teeth3","teeth"),("hook","hook"),
  ("glass2","glass"),("claws","claws."),("grip","grip"),("pulls","pulls"),("down","down,"),("liner2","liner"),("squashed","squashed"),("rim","rim"),
  ("glass3","glass."),("squashed2","squashed"),("ring","ring"),("seal","seal."),("keeps","keeps"),("gas2","gas"),("air","air"),("oxygen","oxygen"),
  ("beer","beer"),("stale","stale."),("first","first"),("crown","crown"),("patented","patented"),("eighteen","eighteen"),("painter","Painter,"),
  ("tf","twenty-four"),("teeth4","teeth."),("todays","Today's"),("standard","standard"),("to2","twenty-one."),("why","Why"),("to3","twenty-one?"),
  ("nobody","Nobody"),("answer","answer."),("two","Two"),("later","later,"),("painter2","Painter"),("opener","opener."),("hooks","hooks"),
  ("teeth5","teeth,"),("levers","levers"),("up2","up,"),("pops","pops"),("off","off."),("do","Do"),("open","open"),("opener2","opener,"),
  ("weirder","weirder?"),("tell","Tell"),("comments","comments.")]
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
CL = coll("BottleCap")
scene.gravity = (0.0, 0.0, -9810.0)               # 1 unit = 1 mm: real gravity in mm/s^2 (rigid body + particles)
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
N_TEETH = 21
RT = 13.4          # cap top radius (mm); glass finish (bead) radius 13.0 -> a 26 mm crown finish
SK_H = 5.8         # skirt height
T_GLOW_OFF = 0.0
def glowc(bsdf, keys):
    s_in, c_in = bsdf.inputs["Emission Strength"], bsdf.inputs["Emission Color"]
    for t, s, rgb in keys:
        s_in.default_value = s; s_in.keyframe_insert("default_value", frame=F(t))
        c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))

# ---------- materials ----------
M_SECG, B_SECG = mat("GlassCut", (0.80, 0.50, 0.20), rough=0.35, emit_rgb=(1.0, 0.55, 0.15)); B_SECG.inputs["Emission Strength"].default_value = 0.08
M_CAPSEC, _ = mat("CapCut", (0.95, 0.95, 0.97), rough=0.3, emit_rgb=(1.0, 1.0, 1.0)); _.inputs["Emission Strength"].default_value = 0.6
M_SEC, B_SEC = mat("CutFace", (0.90, 0.38, 0.06), rough=0.5, emit_rgb=(1.0, 0.40, 0.08)); B_SEC.inputs["Emission Strength"].default_value = 0.12
M_CAP, B_CAP = mat("CapSteel", (0.86, 0.68, 0.34), rough=0.22, metallic=1.0, emit_rgb=GOLD)          # generic gold-lacquered crown, no print
M_CAPS, B_CAPS = mat("CapSilver", (0.80, 0.81, 0.84), rough=0.2, metallic=1.0, emit_rgb=GOLD)       # the loose anatomy cap (bare tinplate look)
M_OLD, B_OLD = mat("OldCap", (0.62, 0.46, 0.26), rough=0.45, metallic=1.0, emit_rgb=GOLD, noise=25)  # the 24-tooth 1892-style cap, aged
M_LINER, B_LINER = mat("Liner", (0.80, 0.82, 0.84), rough=0.65, emit_rgb=GOLD)
M_CORK, _ = mat("CorkDisc", (0.55, 0.38, 0.22), rough=0.85, noise=60)
def glass_mat(name, rgb=(0.62, 0.30, 0.06)):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = 0.04
    b.inputs["IOR"].default_value = 1.5; b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*GOLD, 1)
    return m, b
M_GLASS, B_GLASS = glass_mat("AmberGlass")
M_BEER, B_BEER = glass_mat("Beer", (0.85, 0.50, 0.10)); B_BEER.inputs["IOR"].default_value = 1.33
M_FOAM, _ = mat("Foam", (0.92, 0.88, 0.78), rough=0.7)
M_STEEL, B_STEEL = mat("Steel", (0.62, 0.63, 0.66), rough=0.3, metallic=1.0, emit_rgb=GOLD)
M_DARK, _ = mat("MachineDark", (0.05, 0.055, 0.065), rough=0.4, metallic=0.6)
M_BELT, _ = mat("Belt", (0.03, 0.03, 0.035), rough=0.7, noise=30)
M_THROAT, B_THROAT = mat("Throat", (0.55, 0.85, 0.95), rough=0.1, metallic=0.0, emit_rgb=CYAN, alpha=0.18)
B_THROAT.inputs["Emission Strength"].default_value = 0.3
M_TABLE, _ = mat("Table", (0.035, 0.038, 0.045), rough=0.25)
M_BACK, _ = mat("Backdrop", (0.04, 0.05, 0.07), rough=0.8)
M_GAS, B_GAS = emit_mat("GasArrow", CYAN, 2.5)
M_O2, B_O2 = emit_mat("Oxygen", RED, 3.0)
M_RINGG, B_RINGG = emit_mat("SealRing", GOLD, 0.0)
M_DOT, B_DOT = emit_mat("ToothDot", GOLD, 6.0)
M_HISS, _ = emit_mat("Hiss", CYAN, 1.5)

# ---------- revolve without the seam face (full 360) ----------
def revolve(name, prof, m_, ang=2 * math.pi, seg=72, loc=(0, 0, 0), closed=True, sec_mat=None):
    """Spin a closed (r, z) polygon. Full turn = closed tube surface; half turn (y >= 0) adds the two section faces (material 1)."""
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

# ---------- glass bottle (mouth rim top at z = 0) ----------
OUT = [(9.0, 0.0), (10.4, 0.95), (12.0, 0.75), (12.9, -0.4), (13.1, -1.8), (12.8, -3.0), (12.0, -3.8), (11.3, -4.6), (11.2, -6.5), (11.8, -8.0),
       (11.9, -9.5), (11.6, -11.0), (11.8, -40.0), (12.6, -60.0), (16.0, -80.0), (24.0, -100.0), (29.0, -118.0), (30.0, -135.0), (30.0, -222.0),
       (28.6, -229.0), (26.0, -230.5)]
INN = [(24.0, -228.4), (27.8, -226.0), (27.8, -135.0), (26.8, -118.5), (21.8, -100.5), (13.8, -80.5), (10.4, -60.5), (9.6, -40.0), (9.2, -11.0),
       (8.9, -3.0), (8.7, -0.8)]
GLASS_PROF = OUT + INN
BEER_TOP = -24.0
BEER_PROF = [(0.05, -228.0), (27.5, -226.0), (27.5, -135.0), (26.5, -118.5), (21.5, -100.5), (13.5, -80.5), (10.1, -60.5), (9.3, -40.0),
             (9.1, BEER_TOP), (0.05, BEER_TOP)]
def bottle(name, loc, half=False, with_beer=True):
    ang = math.pi if half else 2 * math.pi
    g = revolve(name, GLASS_PROF, M_GLASS, ang=ang, loc=loc, sec_mat=M_SECG)
    bot = revolve(name + "Base", [(0.05, -228.4), (24.0, -228.4), (26.0, -230.5), (0.05, -230.5)], M_GLASS, ang=ang, loc=loc, sec_mat=M_SECG)
    parts = [g, bot]
    if with_beer: parts.append(revolve(name + "Beer", BEER_PROF, M_BEER, ang=ang, loc=loc))
    return parts

# ---------- crown cap: one grid, shape keys for the states ----------
def _gauss(d, w): return math.exp(-(d / w) ** 2)
def _adiff(a, b): return (a - b + math.pi) % (2 * math.pi) - math.pi
def cap_point(u, th, state, n):
    """u 0..1 from the top centre to the skirt edge. state: flare | crimp | weak | pried."""
    if u <= 0.55:
        r = RT * (u / 0.55); z = 0.45 * (1 - (r / RT) ** 2) + 1.0
        return r, z
    if u <= 0.66:
        a = (u - 0.55) / 0.11 * (math.pi / 2)
        return RT + 0.7 * math.sin(a), 1.0 - 0.9 * (1 - math.cos(a))
    s = (u - 0.66) / 0.34
    def flare(s): return RT + 0.7 + 2.3 * s ** 1.3 + (0.25 + 0.85 * s) * math.cos(n * th), 0.1 - s * SK_H
    def crimp(s):
        tuck = 2.55 * ease((s - 0.30) / 0.70)
        return RT + 0.7 - tuck + (0.30 + 0.45 * s) * math.cos(n * th), 0.1 - s * SK_H + 0.9 * ease((s - 0.6) / 0.4)
    rf, zf = flare(s); rc, zc = crimp(s)
    if state == "flare": return rf, zf
    if state == "crimp": return rc, zc
    if state == "weak":
        th0 = -math.pi / 2 + math.pi / n                       # the tooth that faces the camera (-Y)
        w = _gauss(_adiff(th, th0), 1.2 * math.pi / n) * ease(s / 0.5)
        return rc + (rf + 1.2 * s - rc) * w, zc + (zf + 1.0 * s - zc) * w
    if state == "pried":
        w = _gauss(_adiff(th, 0.0), math.radians(55)) * ease(s / 0.4)
        return rc + (rf + 2.5 * s - rc) * w, zc + (zf + 2.2 * s - zc) * w + 0.0
def cap_obj(name, n, states, half=False, m_=None, loc=(0, 0, 0), NU=30, per_tooth=10):
    NT = n * per_tooth
    ths = [math.pi * k / (NT // 2) for k in range(NT // 2 + 1)] if half else [2 * math.pi * k / NT for k in range(NT)]
    us = [0.002 + 0.998 * j / (NU - 1) for j in range(NU)]
    bm = bmesh.new()
    grid = [[bm.verts.new((0, 0, 0)) for _ in ths] for _ in us]
    for j in range(NU - 1):
        for i in range(len(ths) - (1 if half else 0)):
            i2 = (i + 1) % len(ths)
            bm.faces.new([grid[j][i], grid[j][i2], grid[j + 1][i2], grid[j + 1][i]])
    def coords(state):
        out = []
        for j, u in enumerate(us):
            for i, th in enumerate(ths):
                r, z = cap_point(u, th, state, n); out.append((r * math.cos(th), r * math.sin(th), z))
        return out
    base = coords(states[0])
    for v, c in zip([v for row in grid for v in row], base): v.co = c
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, [m_ or M_CAP, M_CAPSEC]); o.location = loc
    try: o.data.shade_smooth()
    except Exception: pass
    if len(states) > 1:
        o.shape_key_add(name="Basis", from_mix=False)
        for st in states[1:]:
            kb = o.shape_key_add(name=st, from_mix=False)
            for v, c in zip(kb.data, coords(st)): v.co = c
    md = o.modifiers.new("Solid", "SOLIDIFY"); md.thickness = 0.45 if half else 0.28; md.offset = -1.0; md.use_even_offset = True
    md.use_rim = True; md.material_offset_rim = 1
    return o
def shape_bake(o, key, fn):
    bake_scalar(o.data.shape_keys, f'key_blocks["{key}"].value', [fn(t) for t in TS])
def liner_obj(name, half=False, loc=(0, 0, 0), m_=None):
    prof = [(0.05, 0.0), (11.4, 0.0), (12.3, -0.25), (12.4, -0.75), (11.0, -0.85), (0.05, -0.55)]
    return revolve(name, prof, m_ or M_LINER, ang=math.pi if half else 2 * math.pi, seg=96, loc=loc)
def tooth_dots(name, n, loc, r=RT + 2.4, z=-3.6, size=0.9):
    dots = []
    for k in range(n):
        th = -math.pi / 2 + 2 * math.pi * k / n          # start with the tooth that faces the camera
        o = obj_from(f"{name}{k:02d}", sphere_mesh(f"{name}Me{k}", size, 2), M_DOT, (loc[0] + r * math.cos(th), loc[1] + r * math.sin(th), loc[2] + z))
        dots.append(o)
    return dots

# ---------- studio floor + backdrop per set ----------
def studio(name, x, ztab, w=420, glossy=True):
    box(name + "Table", x - w / 2, x + w / 2, -w / 2, w / 2, ztab - 6, ztab, M_TABLE)
    box(name + "Back", x - w, x + w, 260, 266, ztab - 6, ztab + 520, M_BACK)

# =====================================================================
# SET A (x = 0): hero bottle, cap crimped; "one weak spot" lifts one tooth
# =====================================================================
XA = 0.0
studio("SA", XA, -230.5)
bottle("BottleA", (XA, 0, 0))
CAPA = cap_obj("CapA", N_TEETH, ["crimp", "weak"], loc=(XA, 0, 0))
shape_bake(CAPA, "weak", PW([(0, 0), (C["weak"] - 0.1, 0), (C["spot"] + 0.2, 1), (C["its"], 1)]))
glowc(B_CAP, [(0.0, 0.0, GOLD), (C["twentyone"] - 0.05, 0.0, GOLD), (C["teeth"] + 0.1, 0.35, GOLD), (C["cap"] + 0.4, 0.1, GOLD), (C["gas"], 0.0, GOLD),
              (C["do"], 0.0, GOLD), (C["tell"], 0.8, GOLD), (C["end"], 0.8, GOLD)])
DOTSA = tooth_dots("DotA", N_TEETH, (XA, 0, 0), r=RT + 1.5, z=-2.8, size=0.75)
M_WEAK, B_WEAK = emit_mat("WeakGlow", RED, 0.0)
WEAKG = obj_from("WeakGlow", sphere_mesh("WeakGlowMe", 1.3, 2), M_WEAK, (XA + 1.6, -RT - 1.2, -3.6))
keyval(B_WEAK.inputs["Emission Strength"], [(0, 0.0), (C["weak"], 0.0), (C["spot"] + 0.2, 8.0), (C["its"] - 0.1, 8.0)])
windows(WEAKG, [(C["weak"], C["its"])])
M_GASW, _ = emit_mat("GasArrowWhite", (0.85, 1.0, 1.0), 9.0)
for k, o in enumerate(DOTSA):   # the 21 teeth light up one after another on "twenty-one teeth"
    t0 = C["twentyone"] + 0.03 * k
    windows(o, [(t0, C["flat"] + 0.3)])
# gas pushing up inside the neck (seen through the amber glass)
GASA = []
for k, (gx, gz) in enumerate([(-4.5, -16), (0, -14), (4.5, -16)]):
    bm = bmesh.new(); add_arrow(bm, (gx, gz), (0, 1), 9.0, 3.2, y=-0.0); o = mesh_obj(f"GasA{k}", bm, M_GASW); o.location = (XA, 0, 0)
    bake_scale(o, lambda t, k=k: (1, 1, 0.85 + 0.25 * math.sin(2 * math.pi * (t * 2.2 + k / 3))))
    windows(o, [(C["gas"], C["its"])]); GASA.append(o)
# the hiss: particles out of the lifted tooth
HISS = obj_from("HissEmitter", sphere_mesh("HissMe", 0.8, 1), None, (XA + 1.6, -RT - 1.4, -3.4)); HISS.hide_render = False
pm_h = fx.particles(HISS, "dust", F(C["fizz"] - 0.1), F(C["its"] - 0.3), count=320)
if pm_h:
    ps = pm_h.particle_system.settings; ps.particle_size = 0.35; ps.normal_factor = 14.0; ps.lifetime = 22; ps.effector_weights.gravity = 0.0
    ps.instance_object.data.materials[0] = M_HISS
# bubbles rising in the beer
BUBA = obj_from("BubbleEmitA", sphere_mesh("BubAMe", 6.0, 2), None, (XA, 0, -150)); BUBA.hide_render = False
pm_b = fx.particles(BUBA, "dust", 1, F(C["its"]), count=500)
if pm_b:
    ps = pm_b.particle_system.settings; ps.particle_size = 0.35; ps.normal_factor = 2.0; ps.lifetime = 120; ps.effector_weights.gravity = -0.002
    bm_ = bpy.data.materials.new("BubbleMat"); bm_.use_nodes = True; bb = bm_.node_tree.nodes.get("Principled BSDF")
    bb.inputs["Base Color"].default_value = (1, 0.95, 0.8, 1); bb.inputs["Transmission Weight"].default_value = 0.6; bb.inputs["Roughness"].default_value = 0.1
    ps.instance_object.data.materials[0] = bm_

# =====================================================================
# SET B (x = 300): the loose cap, before it goes on (flared skirt), liner drops out of it
# =====================================================================
XB, ZB = 300.0, 0.0
studio("SB", XB, -80.0)
CAPB_ROOT = empty("CapBRoot", (XB, 0, ZB))
CAPB = par(cap_obj("CapB", N_TEETH, ["flare"], m_=M_CAPS), CAPB_ROOT)
LINB = par(liner_obj("LinerB", m_=M_LINER), CAPB_ROOT); LINB.location = (0, 0, 0.7)
def capb_rot(t):
    tilt = PW([(C["its"], math.radians(-62)), (C["around"], math.radians(-62)), (C["edge"] + 0.4, math.radians(-25)), (C["inside2"], math.radians(-25)),
               (C["soft"] + 0.3, math.radians(150)), (C["at"], math.radians(150))])(t)
    return (tilt, 0.0, 0.35 * (t - C["its"]))
bake_rot(CAPB_ROOT, capb_rot)
bake_loc(LINB, lambda t: (0, 0, 0.7 - 9.0 * ease((t - C["sits"]) / 0.7)))
glowc(B_LINER, [(0, 0.0, GOLD), (C["soft"], 0.0, GOLD), (C["liner"], 0.7, GOLD), (C["at"], 0.0, GOLD)])
glowc(B_CAPS, [(0, 0.0, GOLD), (C["pleated"] - 0.05, 0.0, GOLD), (C["pleated"] + 0.25, 0.9, GOLD), (C["inside2"], 0.0, GOLD)])
# "plated with tin or chrome": a thin cyan plating shell slides over the steel
PLATE_ROOT = empty("PlateRoot", (XB, 0, ZB), CAPB_ROOT); PLATE_ROOT.location = (0, 0, 0)
M_PLAT, F_PLAT = ghost("Plating", CYAN)
PLAT = par(cap_obj("PlatingShell", N_TEETH, ["flare"], m_=M_PLAT, NU=22, per_tooth=6), CAPB_ROOT); PLAT.scale = (1.03, 1.03, 1.03)
keyval(F_PLAT, [(0, 0.0), (C["plated"] - 0.05, 0.0), (C["tin"], 0.55), (C["chrome"] + 0.6, 0.55), (C["around"], 0.0)])
windows(PLAT, [(C["plated"] - 0.1, C["around"] + 0.1)])

# =====================================================================
# SET C (x = 600): the crowning head on a bottling line
# =====================================================================
XC = 600.0
studio("SC", XC, -236.5, w=700)
box("Conveyor", XC - 340, XC + 340, -40, 40, -262, -236.5, M_DARK)
BELT = box("BeltTop", XC - 340, XC + 340, -36, 36, -236.6, -230.5, M_BELT)
for side in (-1, 1): box(f"Rail{side}", XC - 340, XC + 340, side * 38, side * 42, -230.5, -205, M_STEEL)
T_SLIDE0, T_SLIDE1 = C["slides"] - 0.3, C["head"] + 0.2
def slide_x(t): return XC - 150 * (1 - ease((t - T_SLIDE0) / (T_SLIDE1 - T_SLIDE0)))
BOTC = bottle("BottleC", (XC, 0, 0))
CAPC = cap_obj("CapC", N_TEETH, ["flare", "crimp"], m_=M_CAPS)
CAP_SEAT = 1.2                                    # loose cap sits a little high before it is pressed
T_PL0, T_PL1 = C["plunger"], C["holds"] + 0.5     # plunger down
T_TH0, T_TH1 = C["throat"], C["bends"] + 0.5      # throat down (crimps)
T_UP = C["now"] - 0.2
def crimp_amt(t): return ease((t - C["squeezes"]) / (T_TH1 - C["squeezes"]))
for o in BOTC: bake_loc(o, lambda t: (slide_x(t), 0, 0))
bake_loc(CAPC, lambda t: (slide_x(t), 0, CAP_SEAT * (1 - ease((t - T_PL0 - 0.3) / 0.4)) - 0.35 * crimp_amt(t)))
shape_bake(CAPC, "crimp", crimp_amt)
# a few bottles further down the line (already capped) + the next ones coming
for k, dx in enumerate((-260, 150, 260)):
    for o in bottle(f"LineBottle{k}", (XC + dx, 0, 0), with_beer=True):
        bake_loc(o, lambda t, dx=dx: (slide_x(t) + dx, 0, 0))
    cc = cap_obj(f"LineCap{k}", N_TEETH, ["crimp" if dx > 0 else "flare"], m_=M_CAPS, NU=20, per_tooth=6)
    bake_loc(cc, lambda t, dx=dx: (slide_x(t) + dx, 0, CAP_SEAT if dx < 0 else -0.35))
# head housing, plunger, throat
box("HeadHousing", XC - 34, XC + 34, -34, 34, 70, 150, M_DARK)
box("HeadColumn", XC - 16, XC + 16, 40, 70, 70, 400, M_DARK)
PLG = full_cyl("Plunger", 11.5, 0, 0, 0, 60, M_STEEL, seg=48)
def plg_z(t): return 2.0 + 1.0 + 40 * (1 - ease((t - T_PL0) / (T_PL1 - T_PL0))) + 45 * ease((t - T_UP) / 0.6)
bake_loc(PLG, lambda t: (XC, 0, plg_z(t)))
THR = revolve("Throat", [(13.0, 0.0), (17.5, 0.0), (17.5, 14.0), (15.5, 14.0), (13.0, 6.0)], M_THROAT, seg=72)
def thr_z(t): return -6.6 + 52 * (1 - ease((t - T_TH0) / (T_TH1 - T_TH0))) + 52 * ease((t - T_UP) / 0.6)
bake_loc(THR, lambda t: (XC, 0, thr_z(t)))
glowc(B_STEEL, [(0, 0.0, GOLD), (C["plunger"], 0.0, GOLD), (C["plunger"] + 0.25, 0.5, GOLD), (C["glass"], 0.0, GOLD)])
glowc(B_THROAT, [(0, 0.3, CYAN), (C["throat"], 0.3, CYAN), (C["throat"] + 0.25, 1.0, CYAN), (C["neck"], 1.2, CYAN)])
# hopper with loose caps (Geometry Nodes scatter)
HOP = box("HopperTray", XC + 120, XC + 260, 70, 170, 60, 64, M_DARK)
CAP_INST = cap_obj("CapInstance", N_TEETH, ["flare"], m_=M_CAPS, NU=14, per_tooth=4)
CAP_INST.location = (0, 0, 64.5); CAP_INST.rotation_euler = (math.pi, 0, 0)
fx.scatter(HOP, CAP_INST, density=0.004, scale_min=0.95, scale_max=1.05, seed=7)

# =====================================================================
# SET D (x = 1000): the cut in half (section plane y = 0, back half kept)
# =====================================================================
XD = 1000.0
studio("SD", XD, -230.5)
bottle("BottleD", (XD, 0, 0), half=True)
CAPD = cap_obj("CapD", N_TEETH, ["crimp"], half=True, loc=(XD, 0, 0))
LIND = liner_obj("LinerD", half=True, loc=(XD, 0, 0.72))
def squash(t): return ease((t - C["liner2"]) / (C["squashed"] + 0.6 - C["liner2"]))
bake_scale(LIND, lambda t: (1.0 + 0.03 * squash(t), 1.0 + 0.03 * squash(t), 1.0 - 0.38 * squash(t)))
bake_loc(LIND, lambda t: (XD, 0, 0.72 + 0.18 * squash(t)))
bake_loc(CAPD, lambda t: (XD, 0, -0.30 * ease((t - C["pulls"]) / 0.6)))
glowc(B_SECG, [(0, 0.08, (1.0, 0.55, 0.15)), (C["cut"], 0.08, (1.0, 0.55, 0.15)), (C["half"], 0.9, (1.0, 0.55, 0.15)), (C["teeth3"] + 0.4, 0.08, (1.0, 0.55, 0.15))])
glowc(B_LINER, [(C["liner2"] - 0.05, 0.0, GOLD), (C["liner2"] + 0.2, 0.8, GOLD), (C["ring"] - 0.1, 0.2, GOLD), (C["first"], 0.0, GOLD)])
SEALR = torus("SealRingD", 10.6, 0.7, M_RINGG, (XD, 0, 1.0), segU=64, segV=12)
keyval(B_RINGG.inputs["Emission Strength"],
       [(0, 0.0), (C["ring"] - 0.05, 0.0), (C["ring"] + 0.25, 5.0), (C["seal"] + 0.6, 3.0), (C["first"], 0.0)])
windows(SEALR, [(C["ring"] - 0.1, C["first"])])
GASD = []
for k, gx in enumerate((-6.0, -2.0, 2.0, 6.0)):
    bm = bmesh.new(); add_arrow(bm, (gx, -20.0), (0, 1), 13.0, 2.6, y=1.5); o = mesh_obj(f"GasD{k}", bm, M_GAS); o.location = (XD, 0, 0)
    bake_loc(o, lambda t, k=k: (XD, 0, 1.5 * math.sin(2 * math.pi * (t * 2.0 + k / 4))))
    windows(o, [(C["gas2"], C["first"])]); GASD.append(o)
# oxygen: red dots fly in from outside and bounce off the seal
for k in range(9):
    a0 = math.radians(-160 + 40 * k)
    start = Vector((XD + 40 * math.cos(a0), 6.0, 18 + 12 * math.sin(a0) + 6))
    hit = Vector((XD + (12.6 if math.cos(a0) > 0 else -12.6), 6.0, 2.0))
    o = obj_from(f"O2_{k}", sphere_mesh(f"O2Me{k}", 0.9, 2), M_O2)
    t0 = C["air"] + 0.12 * k
    def o2(t, s=start, h=hit, t0=t0):
        p = (t - t0) / 0.7
        if p <= 1: return tuple(s.lerp(h, ease(p)))
        return tuple(h + (s - h) * 0.5 * ease((p - 1) / 1.2))
    bake_loc(o, o2); windows(o, [(t0, C["first"])])

# =====================================================================
# SET E (x = 1350): 1892-style cap with 24 teeth (cork disc) vs today's 21
# =====================================================================
XE = 1350.0
studio("SE", XE, -8.0)
CAP24 = cap_obj("Cap24", 24, ["crimp"], m_=M_OLD, loc=(XE - 22, 0, 0))
CAP21 = cap_obj("Cap21", 21, ["crimp"], m_=M_CAP, loc=(XE + 22, 0, 0))
for o in (CAP24, CAP21): o.location.z = -1.2
bake_loc(CAP24, lambda t: (XE - 22, 0, -1.2 + 30 * (1 - ease((t - C["first"]) / 0.6))))
bake_loc(CAP21, lambda t: (XE + 22, 0, -1.2 + 30 * (1 - ease((t - C["todays"]) / 0.6))))
for i, (nn, x0, t_cue) in enumerate(((24, XE - 22, C["tf"]), (21, XE + 22, C["to2"]))):
    for k, o in enumerate(tooth_dots(f"Dot{nn}_", nn, (x0, 0, -1.2), r=RT + 1.5, z=-2.6, size=0.6)):
        windows(o, [(t_cue + 0.03 * k, C["two"])])
# (the cork disc + paper of the first cap is not shown: the narration doesn't say it)

# =====================================================================
# SET F (x = 1700): the opener; the cap pops off (rigid body), foam (Mantaflow), fizz particles
# =====================================================================
XF = 1700.0
studio("SF", XF, -230.5)
bottle("BottleF", (XF, 0, 0))
CAPF = cap_obj("CapF", N_TEETH, ["crimp", "pried"], loc=(XF, 0, 0))
T_POP = C["pops"]
shape_bake(CAPF, "pried", PW([(0, 0), (C["levers"], 0), (T_POP, 1.0)]))
windows(CAPF, [(0, T_POP)])
# opener: flat steel bar with a hole, hook under the tooth at +X, nose resting on the cap top at -X (fulcrum)
OPN = empty("OpenerPivot", (XF - 10.0, 0, 1.6))
bm = bmesh.new(); add_box(bm, -6, 108, -11, 11, 0.0, 2.2)
M_OPN, _ = mat("OpenerSteel", (0.42, 0.43, 0.46), rough=0.38, metallic=1.0)
op_body = mesh_obj("OpenerBody", bm, M_OPN); par(op_body, OPN)
hole = cyl("OpenerHoleCut", 9.0, 10, "Z", (17, 0, 1.0), None, seg=40); hole.hide_render = True; hole.display_type = "WIRE"; par(hole, OPN)
bo = op_body.modifiers.new("Hole", "BOOLEAN"); bo.object = hole; bo.operation = "DIFFERENCE"
par(box("OpenerHook", 25.0, 27.6, -6, 6, -4.6, 0.2, M_OPN), OPN)
def opn_rot(t): return (0.0, -math.radians(22) * ease((t - C["levers"]) / (T_POP - C["levers"])), 0.0)
def opn_loc(t):
    p = ease((t - C["opener"] + 0.2) / 0.7)
    base = Vector((XF - 10.0, 0, 1.6)); away = Vector((XF + 120, -40, 60))
    q = ease((t - T_POP - 0.4) / 0.8)
    return tuple(away.lerp(base, p).lerp(Vector((XF + 70, -25, -228.0)), q))
bake_loc(OPN, opn_loc); bake_rot(OPN, opn_rot)
windows(OPN, [(C["two"], C["end"])])
if hole.animation_data: hole.animation_data_clear()
hole.hide_render = True
# the popped cap: kinematic lift, then a real rigid-body fall onto the table
FLY = cap_obj("CapFly", N_TEETH, ["pried"], loc=(XF, 0, 0), NU=22, per_tooth=8)
FLY.modifiers["Solid"].thickness = 0.4
def fly_loc(t):
    p = ease((t - T_POP) / 0.22)
    return (XF + 44 * p, -14 * p, 26.0 * p)
bake_loc(FLY, fly_loc); bake_rot(FLY, lambda t: (math.radians(-40) * ease((t - T_POP) / 0.22), math.radians(25) * ease((t - T_POP) / 0.22), 0.0))
TABLE_RB = box("TableRB", XF - 200, XF + 200, -200, 200, -240.5, -230.5, None); TABLE_RB.hide_render = True; TABLE_RB.display_type = "WIRE"
BOT_RB = full_cyl("BottleRB", 30.0, XF, 0, -230.5, -1.0, None, seg=24); BOT_RB.hide_render = True; BOT_RB.display_type = "WIRE"
fx.rigid([FLY], passive=[TABLE_RB, BOT_RB], mass=0.002, friction=0.5, bounce=0.45)
try:
    FLY.rigid_body.kinematic = True; FLY.rigid_body.keyframe_insert("kinematic", frame=F(T_POP + 0.22))
    FLY.rigid_body.kinematic = False; FLY.rigid_body.keyframe_insert("kinematic", frame=F(T_POP + 0.22) + 1)
except Exception as e: print("fly kinematic key skipped", e)
windows(FLY, [(T_POP, C["end"])])
# fizz mist out of the mouth
FZ = obj_from("FizzEmitter", sphere_mesh("FizzMe", 4.0, 2), None, (XF, 0, -2.0)); FZ.hide_render = False
pm_f = fx.particles(FZ, "dust", F(T_POP), F(T_POP + 1.6), count=420)
if pm_f:
    ps = pm_f.particle_system.settings; ps.particle_size = 0.5; ps.normal_factor = 22.0; ps.lifetime = 30; ps.effector_weights.gravity = 0.004
    ps.instance_object.data.materials[0] = M_FOAM
DROPS = obj_from("DropEmitter", sphere_mesh("DropMe", 3.0, 1), None, (XF, 0, 2.0)); DROPS.hide_render = False
pm_d = fx.particles(DROPS, "rain", F(T_POP), F(T_POP + 0.5), count=160)
if pm_d:
    ps = pm_d.particle_system.settings; ps.particle_size = 0.6; ps.normal_factor = 60.0; ps.lifetime = 40; ps.effector_weights.gravity = 1.0
    ps.instance_object.data.materials[0] = M_BEER
# foam gush (Mantaflow, ~2.5 s, res 48, laptop --bake-fluid; hidden without the cache: the fizz particles still tell it)
FL_DOM = box("FoamDomain", XF - 45, XF + 45, -45, 45, -40, 60, None)
FL_IN = obj_from("FoamInflow", sphere_mesh("FoamInMe", 5.0, 2), None, (XF, 0, -14.0)); FL_IN.display_type = "WIRE"; FL_IN.hide_render = True
fx.fluid_domain(FL_DOM, FL_IN, eff=[], res=48, start=F(T_POP), end=F(T_POP + 2.5), cache_dir=os.path.join(HERE, "cache_fluid"))
FL_DOM.data.materials.append(M_FOAM)
windows(FL_DOM, [(T_POP, C["end"])] if FLUID_BAKE else [])
if not FLUID_BAKE: FL_DOM.hide_render = True
FOAM_CAP = revolve("FoamHead", [(0.05, -1.0), (9.0, -1.0), (10.0, 2.5), (6.0, 6.0), (0.05, 7.0)], M_FOAM, loc=(XF, 0, 0))
bake_scale(FOAM_CAP, lambda t: (1.0, 1.0, max(0.001, ease((t - T_POP - 0.3) / 1.0))))
windows(FOAM_CAP, [(T_POP + 0.3, C["end"])])
for _em in (HISS, BUBA, FZ, DROPS): _em.show_instancer_for_render = False; _em.show_instancer_for_viewport = False

# ================= lights + world =================
fx.hdri("studio", strength=0.35, rotation_deg=40.0, show_background=False)
fx.glare(threshold=1.0, strength=0.5, size=7)
def area(name, loc, size, energy, rgb=(1, 1, 1)):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
def aim(o, target):
    d = Vector(target) - o.location; o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
for X, zc in ((XA, -20), (XB, 0), (XC, -40), (XD, -10), (XE, 0), (XF, -20)):
    for nm, off, size, en, rgb in [("Key", (-90, -140, 120), 120, 6.0e4, (1.0, 0.93, 0.84)), ("Rim", (110, 120, 90), 90, 4.0e4, (0.6, 0.78, 1.0)),
                                   ("Low", (60, -120, -60), 80, 1.2e4, (1.0, 0.85, 0.7))]:
        o, _ = area(f"{nm}{int(X)}", (X + off[0], off[1], zc + off[2]), size, en, rgb); aim(o, (X, 0, zc))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 6000
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (XA + 10, -62, 30), (XA, 0, -1.0), 42),                                  # hook: the crimped cap, teeth light up
    (C["gas"] - 0.05, (XA + 30, -55, 26), (XA, 0, -2.0), 45),
    (C["gas"], (XA - 8, -95, -8), (XA, 0, -10), 40, "cut"),                        # gas pushes up inside the neck
    (C["weak"] - 0.05, (XA - 2, -88, -4), (XA, 0, -8), 42),
    (C["weak"], (XA + 24, -62, 10), (XA + 1.5, -8, -4), 48, "cut"),                # one tooth lifts, fizz hisses out
    (C["its"] - 0.05, (XA + 20, -55, 8), (XA + 1.5, -8, -4), 52),
    (C["its"], (XB + 8, -75, 30), (XB, 0, 0), 45, "cut"),                          # the loose cap: thin steel disc
    (C["around"], (XB + 25, -60, 12), (XB, 0, -2), 50),
    (C["inside2"], (XB + 10, -72, -22), (XB, 0, -2), 45),                          # flips: the liner drops out of it
    (C["at"] - 0.05, (XB + 5, -80, -26), (XB, 0, -3), 45),
    (C["at"], (XC - 40, -330, -40), (XC - 20, 0, -80), 32, "cut"),                 # the bottling line, bottle slides in
    (C["plunger"] - 0.2, (XC - 10, -250, -20), (XC, 0, -40), 35),
    (C["plunger"], (XC + 30, -95, 25), (XC, 0, 6), 45, "cut"),                     # plunger + throat
    (C["squeezes"], (XC + 18, -70, 6), (XC, 0, -2), 55),
    (C["now"] - 0.05, (XC + 14, -62, 2), (XC, 0, -3), 60),
    (C["now"], (XD - 10, -150, -10), (XD, 0, -10), 38, "cut"),                     # cut in half
    (C["teeth3"], (XD + 2, -75, -2), (XD + 6, 0, -2), 50),
    (C["teeth3"] + 0.6, (XD + 13, -40, -2), (XD + 12.5, 0, -2.5), 70),             # teeth hook under the glass like claws
    (C["liner2"], (XD + 9, -48, 1), (XD + 8, 0, 0), 65),                           # the liner squashed against the rim
    (C["ring"], (XD + 2, -80, 8), (XD, 0, 0), 48),
    (C["gas2"], (XD, -105, 2), (XD, 0, -4), 42),                                   # gas in, air out
    (C["first"] - 0.05, (XD - 4, -112, 4), (XD, 0, -4), 42),
    (C["first"], (XE - 22, -48, 52), (XE - 22, 0, -2), 45, "cut"),                 # the first cap: 24 teeth
    (C["todays"] - 0.05, (XE - 22, -44, 50), (XE - 22, 0, -2), 45),
    (C["todays"], (XE, -112, 104), (XE, 0, -2), 45, "cut"),                          # vs today's 21
    (C["two"] - 0.05, (XE, -102, 94), (XE, 0, -2), 45),
    (C["two"], (XF + 70, -150, 40), (XF + 15, 0, -8), 38, "cut"),                  # the opener comes in
    (C["hooks"], (XF + 35, -80, 18), (XF + 8, 0, 0), 48),
    (T_POP + 0.1, (XF + 40, -95, 24), (XF + 5, 0, 4), 45),
    (C["do"] - 0.05, (XF + 50, -130, 30), (XF + 10, 0, -10), 40),
    (C["do"], (XF + 60, -210, -70), (XF + 30, 0, -150), 35, "cut"),                # CTA: open bottle, cap on the table, pull-out
    (DUR, (XF + 80, -300, -60), (XF + 30, 0, -150), 35),
]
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0, min(32.0, 0.25 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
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
print("Cycles device:", scene.cycles.device)
scene.cycles.samples = int(arg("--samples", "24")); scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = 0.03
scene.cycles.use_denoising = True
try: scene.cycles.denoiser = "OPTIX" if use_gpu else "OPENIMAGEDENOISE"
except Exception: pass
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 8; scene.cycles.transparent_max_bounces = 12; scene.cycles.volume_bounces = 0
scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
r.use_persistent_data = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
r.fps = FPS; scene.frame_start, scene.frame_end = 1, FRAMES
r.use_motion_blur = False
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try: scene.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
scene.view_settings.exposure = float(arg("--exposure", "-0.2"))
prefs.keyframe_new_interpolation_type = "BEZIER"

# ================= simulations =================
fx.bake_rigid(F(T_POP), min(FRAMES, F(C["end"])))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
def W(o, p=(0, 0, 0)): return ("obj", o, p)
AP = {
    "cap": (XA, -RT - 1.0, -1.0), "weak": (XA + 1.6, -RT - 1.6, -3.6), "neck": (XA, -12.0, -14.0),
    "disc": W(CAPB_ROOT, (0, 0, 1.4)), "teeth": W(CAPB_ROOT, (-6.0, 0, -2.0)), "liner": W(LINB, (0, 0, -0.4)),
    "plunger": W(PLG, (11.5, 0, 4)), "throat": W(THR, (0, -17.5, 3.0)), "bottlec": (XC, -30.0, -140.0),
    "tooth": (XD + 12.6, -0.5, -3.6), "lip": (XD + 12.9, -0.5, -1.6), "linerd": (XD + 6.0, -0.5, 0.4), "ring": (XD - 10.6, -0.5, 1.0),
    "gas": (XD - 4.0, -0.5, -12.0), "air": (XD + 14.0, -0.5, 10.0),
    "cap24": (XE - 22, -RT - 2, -2.0), "cap21": (XE + 22, -RT - 2, -2.0),
    "opener": W(OPN, (20, 0, 2.2)), "capfly": W(FLY, (0, 0, 0)),
}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p_v = p_[1].matrix_world @ Vector(p_[2]) if isinstance(p_[0], str) else Vector(p_)
        p = world_to_camera_view(scene, cam, p_v)
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "teeth_on": round(C["twentyone"], 3), "weak": RR(C["weak"], C["spot"] + 0.2),
          "hiss": RR(C["fizz"] - 0.1, C["its"] - 0.3), "liner_drop": round(C["sits"], 3), "slide": RR(T_SLIDE0, T_SLIDE1),
          "plunger": RR(T_PL0, T_PL1), "throat": RR(T_TH0, T_TH1), "crimp": RR(C["squeezes"], T_TH1), "head_up": round(T_UP, 3),
          "cut_flash": round(C["half"], 3), "pull": round(C["pulls"], 3), "squash": RR(C["liner2"], C["squashed"] + 0.6), "ring": round(C["ring"], 3),
          "o2": RR(C["air"], C["air"] + 1.8), "cap24_in": round(C["first"], 3), "dots24": round(C["tf"], 3), "cap21_in": round(C["todays"], 3),
          "dots21": round(C["to2"], 3), "opener_in": round(C["opener"] - 0.2, 3), "lever": RR(C["levers"], T_POP), "pop": round(T_POP, 3),
          "land": round(T_POP + 0.7, 3)}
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
