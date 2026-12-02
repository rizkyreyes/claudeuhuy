# How a basement becomes a swimming pool (3d-63): "Your basement is a concrete box buried in wet ground, and one pit in the floor keeps it
# from turning into a swimming pool." Rain/snowmelt -> water table rises -> pressure on every wall (~500 lb/ft2 at the bottom of an 8 ft
# wall, water alone, soil soaked to the top) -> seeps at the cove joint + pushes up under the slab -> drain tile (perforated pipe in gravel
# beside the footing, under the floor) -> sump pit -> pump + float switch -> discharge outside, often 10 ft+ away -> check valve ->
# storm knocks out power -> pit overflows -> battery backup pump with a higher float.
# Illustrative, 1 unit = 1 cm. ONE set: side section of a house + basement + surrounding soil, cut at y = 0 (camera at -y).
# Grade z = 0, basement floor top z = -245, interior x 0..420, y 0..520. Sump pit in the front-right corner, centred ON the cut plane.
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
CUES = [("your","Your"),("basement","basement"),("concrete","concrete"),("box","box"),("buried","buried"),("wet","wet"),("one","one"),("pit","pit"),
  ("floor","floor"),("keeps","keeps"),("swimming","swimming"),("pool","pool."),
  ("after","After"),("heavy","heavy"),("rain","rain"),("snowmelt","snowmelt,"),("soil","soil"),("house","house"),("fills","fills"),("water","water,"),
  ("table","table"),("rises","rises."),("that","That"),("pushes","pushes"),("every","every"),("wall","wall."),("if","If"),("ground","ground"),
  ("soaked","soaked"),("top","top,"),("bottom","bottom"),("eight","eight-foot"),("wall2","wall"),("takes","takes"),("five","five"),("hundred","hundred"),
  ("pounds","pounds"),("square","square"),("foot","foot."),("and","And"),("finds","finds"),("weakest","weakest"),("spot","spot:"),("seam","seam"),
  ("meets","meets"),("floor2","floor."),("seeps","seeps"),("through","through,"),("pushes2","pushes"),("up","up"),("slab","slab."),
  ("so","So"),("builders","builders"),("hide","hide"),("drain","drain"),("edge","edge."),("pipe","pipe"),("holes","holes"),("sits","sits"),
  ("gravel","gravel"),("beside","beside"),("footing","footing,"),("under","under"),("runs","runs"),("holes2","holes"),("pressure","pressure"),
  ("build","build,"),("carries","carries"),("corner","corner:"),("sump","sump"),("pit2","pit."),("inside","Inside"),("pump","pump"),("float","float."),
  ("when","When"),("rises2","rises,"),("float2","float"),("lifts","lifts"),("switches","switches"),("on","on."),("it","It"),("pushes3","pushes"),
  ("up2","up"),("pipe2","pipe"),("outside","outside,"),("ten","ten"),("feet","feet"),("soak","soak"),("in","in."),("check","check"),("valve","valve"),
  ("stops","stops"),("falling","falling"),("pit3","pit."),("but","But"),("catch","catch."),("storms","storms"),("raise","raise"),("knock","knock"),
  ("power","power."),("no","No"),("power2","power,"),("nopump","pump,"),("overflows","overflows."),("thats","That's"),("homes","homes"),
  ("battery","battery"),("backup","backup"),("higher","higher"),("float3","float."),("does","Does"),("basement2","basement"),("sumppit","pit?"),
  ("tell","Tell"),("comments","comments.")]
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
CL = coll("Basement")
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
WHITE = (1.0, 1.0, 1.0)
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
M_SOIL, WT_SOCK = soil_mat("Soil")
M_CONC, B_CONC = concrete_mat("Concrete", (0.62, 0.62, 0.60))
M_FOOT, B_FOOT = concrete_mat("Footing", (0.48, 0.48, 0.47))
M_SLAB, B_SLAB = concrete_mat("Slab", (0.70, 0.69, 0.66), 0.05)
M_GRAV, B_GRAV = gravel_mat("Gravel")
M_DRAIN, B_DRAIN = drain_mat("DrainTile")
M_GRASS, B_GRASS = mat("Grass", (0.10, 0.30, 0.06), rough=0.8)
M_SIDING, _ = mat("Siding", (0.78, 0.82, 0.86), rough=0.5)
M_WOOD, B_WOOD = mat("Wood", (0.55, 0.38, 0.20), rough=0.6, noise=0.2)
M_DRYWALL, _ = mat("Drywall", (0.86, 0.84, 0.80), rough=0.8)
M_ROOF, _ = mat("Roof", (0.16, 0.17, 0.19), rough=0.7)
M_PVC, B_PVC = mat("PVC", (0.92, 0.93, 0.95), rough=0.35, emit_rgb=CYAN)
M_BASIN, B_BASIN = mat("Basin", (0.06, 0.06, 0.07), rough=0.5, emit_rgb=GOLD)
M_PUMP, B_PUMP = mat("Pump", (0.05, 0.16, 0.08), rough=0.35, metallic=0.6, emit_rgb=GREEN)
M_PUMP2, B_PUMP2 = mat("BackupPump", (0.20, 0.22, 0.30), rough=0.35, metallic=0.6, emit_rgb=GREEN)
M_FLOAT, B_FLOAT = mat("Float", (0.95, 0.55, 0.10), rough=0.4, emit_rgb=GOLD)
M_ROD, _ = mat("Rod", (0.6, 0.6, 0.62), rough=0.3, metallic=1.0)
M_VALVE, EM_VALVE, MX_VALVE = ghost_mat("ValveBody", CYAN, alpha=0.22)
M_FLAP, B_FLAP = mat("Flap", (0.9, 0.9, 0.92), rough=0.3, metallic=0.5, emit_rgb=CYAN)
M_BATT, B_BATT = mat("Battery", (0.10, 0.10, 0.12), rough=0.4, emit_rgb=GREEN)
M_BOXC, _ = mat("Cardboard", (0.55, 0.40, 0.24), rough=0.8)
M_HEATER, _ = mat("Heater", (0.82, 0.83, 0.85), rough=0.3, metallic=0.4)
M_WINDOW, B_WINDOW = emit_mat("WindowGlow", (1.0, 0.78, 0.45), 4.0)
M_BULB, B_BULB = emit_mat("Bulb", (1.0, 0.85, 0.6), 12.0)
M_BEAD, B_BEAD = emit_mat("WaterBead", CYAN, 6.0)
M_BEADR, _ = emit_mat("WaterBeadRed", RED, 6.0)
M_ARROW, B_ARROW = emit_mat("PressureArrow", CYAN, 3.0)
M_ARROWR, B_ARROWR = emit_mat("PressureArrowRed", RED, 4.0)
M_SEAM, B_SEAM = emit_mat("SeamGlow", RED, 0.0)
M_WTLINE, B_WTLINE = emit_mat("WaterTableLine", CYAN, 0.0)
M_DIM, B_DIM = emit_mat("DimLine", GOLD, 0.0)
M_WATER, B_WATER, VA_WATER = water_sec("FloodWater", dens=0.02)
M_PITW, B_PITW, _ = water_sec("PitWater", dens=0.03)
M_RAIN, _ = emit_mat("RainDrop", (0.6, 0.8, 1.0), 1.5)

# ================= the set =================
GZ, FZ = 0.0, -245.0                       # grade, basement floor top
X0, X1, YB = 0.0, 420.0, 520.0             # interior
WT = 25.0                                  # wall thickness
PX, PY, PR, PZ0 = 375.0, 0.0, 24.0, -320.0 # sump pit (centre on the cut plane)
# soil, built from non-overlapping boxes so no faces fight on the section plane
SOILS = [box("SoilBottom", -900, 1300, 0, 1000, -1400, -285, M_SOIL), box("SoilLeft", -900, -45, 0, 1000, -285, GZ, M_SOIL),
         box("SoilRight", 465, 1300, 0, 1000, -285, GZ, M_SOIL), box("SoilBack", -45, 465, 565, 1000, -285, GZ, M_SOIL),
         box("BackfillL", -45, -25, 0, 565, -255, GZ, M_SOIL), box("BackfillR", 445, 465, 0, 565, -255, GZ, M_SOIL),
         box("BackfillB", -25, 445, 545, 565, -255, GZ, M_SOIL)]
GRASS_L = box("GrassL", -900, -25, 0, 1000, GZ, GZ + 3, M_GRASS); GRASS_R = box("GrassR", 445, 1300, 0, 1000, GZ, GZ + 3, M_GRASS)
FOOTS = [box("FootingL", -45, 20, 0, 565, -285, -255, M_FOOT), box("FootingR", 400, 465, 0, 565, -285, -255, M_FOOT),
         box("FootingB", 20, 400, 500, 565, -285, -255, M_FOOT)]
GRAVEL = box("GravelBed", 20, 400, 0, 500, -285, -266, M_GRAV)                 # lower gravel (the drain tile sits half in it)
GRAVEL_C = box("GravelCentre", 70, 340, 0, 450, -266, -255, M_GRAV)
WALLS = [box("WallL", -25, 0, 0, 545, -255, 20, M_CONC), box("WallR", 420, 445, 0, 545, -255, 20, M_CONC), box("WallB", 0, 420, 520, 545, -255, 20, M_CONC)]
# slab: centre + three perimeter strips (they lift away to reveal the drain tile, then come back)
SLAB_C = box("SlabCentre", 70, 340, 0, 450, -255, FZ, M_SLAB)
STRIP_L = box("SlabStripL", 0, 70, 0, 520, -255, FZ, M_SLAB)
STRIP_B = box("SlabStripB", 70, 420, 450, 520, -255, FZ, M_SLAB)
STRIP_R = box("SlabStripR", 340, 420, 0, 450, -255, FZ, M_SLAB)
PITCUT = cyl("PitCutter", PR + 1.0, 90, "Z", (PX, PY, PZ0 + 35), None, seg=48); PITCUT.hide_render = True; PITCUT.display_type = "WIRE"
# upper gravel under each strip lifts with it (the reveal) and comes back with it
GU_L = par(box("GravelUpL", 20, 70, 0, 500, -266, -255, M_GRAV), STRIP_L)
GU_B = par(box("GravelUpB", 70, 400, 450, 500, -266, -255, M_GRAV), STRIP_B)
GU_R = par(box("GravelUpR", 340, 400, 0, 450, -266, -255, M_GRAV), STRIP_R)
for o in (STRIP_R, GU_R, GRAVEL, SOILS[0]): boolean(o, PITCUT, "Pit")
# sump basin: half (y >= 0) open-top plastic tub
BASIN = revolve("SumpBasin", [(PR - 2, PZ0 + 2), (PR - 2, FZ + 1), (PR, FZ + 1), (PR, PZ0), (0.0, PZ0), (0.0, PZ0 + 2)], M_BASIN, ang=HALF, seg=64,
                loc=(PX, PY, 0), sec_mat=M_BASIN)
# house above grade: rim joist + subfloor, ground-floor walls with siding, ceiling, roof, a glowing window
box("RimL", -25, 0, 0, 545, 20, 45, M_WOOD); box("RimR", 420, 445, 0, 545, 20, 45, M_WOOD); box("RimB", 0, 420, 520, 545, 20, 45, M_WOOD)
for k in range(9): box(f"Joist{k}", 0, 420, 20 + k * 62, 25 + k * 62, 20, 45, M_WOOD)
box("Subfloor", -25, 445, 0, 545, 45, 50, M_WOOD)
box("HouseWallL", -25, -10, 0, 545, 50, 300, M_SIDING); box("HouseWallR", 430, 445, 0, 545, 50, 300, M_SIDING)
box("HouseWallB", -10, 430, 530, 545, 50, 300, M_SIDING); box("DrywallB", -10, 430, 527, 530, 50, 300, M_DRYWALL)
box("Ceiling", -25, 445, 0, 545, 300, 312, M_DRYWALL)
prism("Roof", [(-70, 300), (490, 300), (210, 470)], 0, 545, M_ROOF)
WIN = box("Window", 140, 280, 526, 527, 130, 240, M_WINDOW)
# basement contents: ceiling bulb, water heater, a few boxes
BULB = obj_from("Bulb", sphere_mesh("BulbMesh", 6), M_BULB, (200, 260, 8))
full_cyl("WaterHeater", 28, 70, 440, FZ, FZ + 150, M_HEATER, seg=40)
for k, (bx, by, s) in enumerate(((150, 380, 40), (195, 395, 34), (170, 380, 30))):
    box(f"StoreBox{k}", bx, bx + s, by, by + s, FZ + (0 if k < 2 else 40), FZ + s + (0 if k < 2 else 40), M_BOXC)

# ---------- water functions ----------
WT_KEYS = [(0, -60.0), (C["after"] - 0.05, -60.0), (C["after"], -400.0), (C["fills"], -400.0), (C["rises"] + 0.6, -70.0), (C["soaked"], -70.0),
           (C["top"] + 0.4, -2.0), (C["it"], -2.0), (C["it"] + 0.01, -60.0)]
WTZ = PW(WT_KEYS)
for t, v in WT_KEYS: keyval(WT_SOCK, [(t, v)])
def FLOOD(t):                    # water standing on the basement floor (cm)
    if t < C["after"]: return 25.0 + 95.0 * ease((t - 0.0) / (C["pool"] - 0.0))   # the hook: the basement filling like a pool
    if t < C["overflows"] - 0.2: return 0.0
    if t < C["battery"]: return 7.0 * ease((t - (C["overflows"] - 0.2)) / 1.2)
    return 7.0 * (1 - ease((t - C["backup"]) / (C["does"] - 0.2 - C["backup"])))
T_PUMPON, T_PUMPOFF = C["on"] - 0.1, C["check"] + 0.2
def PITW(t):                      # water level in the pit (z)
    lo, hi, brim = PZ0 + 14, -262.0, FZ + 1
    if t < C["after"]: return brim
    if t < C["runs"]: return lo
    if t < C["rises2"]: return lo + (hi - lo - 6) * ease((t - C["runs"]) / (C["rises2"] - C["runs"]))
    if t < T_PUMPON: return hi - 6 + 6 * ease((t - C["rises2"]) / (T_PUMPON - C["rises2"]))
    if t < T_PUMPOFF: return hi - (hi - lo) * ease((t - T_PUMPON) / (T_PUMPOFF - T_PUMPON))
    if t < C["storms"]: return lo
    if t < C["no"]: return lo + 20 * ease((t - C["storms"]) / (C["no"] - C["storms"]))
    if t < C["overflows"]: return lo + 20 + (brim - lo - 20) * ease((t - C["no"]) / (C["overflows"] - C["no"]))
    if t < C["backup"]: return brim
    return brim - (brim - lo) * ease((t - C["backup"]) / (C["does"] - C["backup"]))
FLOODW = box("FloodWater", X0 + 0.5, X1 - 0.5, 0.0, YB - 0.5, 0.0, 1.0, M_WATER)
bake_loc(FLOODW, lambda t: (0, 0, FZ + 0.2)); bake_scale(FLOODW, lambda t: (1, 1, max(0.01, FLOOD(t))))
windows(FLOODW, [(0, C["after"]), (C["overflows"] - 0.25, C["does"] - 0.1)])
PITWAT = revolve("PitWaterMesh", [(0.0, 0.0), (PR - 2.2, 0.0), (PR - 2.2, 1.0), (0.0, 1.0)], M_PITW, ang=HALF, seg=48, loc=(PX, PY, PZ0 + 2), sec_mat=M_PITW)
bake_scale(PITWAT, lambda t: (1, 1, max(0.01, PITW(t) - PZ0 - 2)))
glowc(B_WATER, [(0, 0.4, CYAN), (C["swimming"], 1.4, CYAN), (C["after"] - 0.05, 0.4, CYAN), (C["overflows"], 0.6, RED), (C["battery"], 0.3, CYAN)])
glow(B_PITW, [(0, 0.3), (C["pit"] - 0.05, 0.3), (C["pit"] + 0.2, 2.0), (C["floor"] + 0.4, 0.3), (C["sump"] - 0.05, 0.3), (C["sump"] + 0.2, 1.6), (C["inside"], 0.15)])
glowc(B_BASIN, [(0, 0.0, GOLD), (C["pit"] - 0.05, 0.0, GOLD), (C["pit"] + 0.15, 3.0, GOLD), (C["keeps"] + 0.3, 0.0, GOLD),
                (C["sump"] - 0.05, 0.0, GOLD), (C["sump"] + 0.15, 3.0, GOLD), (C["inside"] + 0.4, 0.0, GOLD), (C["overflows"] - 0.2, 0.0, RED), (C["overflows"], 2.5, RED), (C["thats"], 0.0, RED)])

# ---------- water table line (on the section face, both sides) ----------
WTL = empty("WaterTableLine")
for nm, a, b_ in (("L", -900, -25), ("R", 445, 1300)): par(box(f"WTLine{nm}", a, b_, -1.2, 0.0, -1.2, 1.2, M_WTLINE), WTL)
bake_loc(WTL, lambda t: (0, 0, WTZ(t)))
glow(B_WTLINE, [(0, 0.0), (C["after"] + 0.3, 0.0), (C["fills"], 6.0), (C["foot"], 6.0), (C["and"], 1.5), (C["it"], 1.5), (C["it"] + 0.01, 0.0)])
windows(WTL, [(C["after"], C["it"])])

# ---------- pressure arrows on the left wall (hydrostatic triangle: longer with depth) ----------
ARROWS = []
for k, z in enumerate((-30, -75, -120, -165, -210)):
    bm = bmesh.new(); depth = -z; Lr = 14 + 0.28 * depth
    add_arrow(bm, (-25 - Lr - 2, z), (1, 0), Lr, 14 + 0.04 * depth, y=-1.5)
    o = mesh_obj(f"Arrow{k}", bm, M_ARROW); o.location = (0, 0, 0)
    t0 = C["pushes"] + 0.08 * k
    bake_scale(o, lambda t, t0=t0, z=z: (pop(t, t0, 0.3),) * 3)
    for ob in [o]:                 # scale about the arrow tip at the wall
        ob.data.transform(Matrix.Translation((25, 0, -z))); ob.location = (-25, 0, z)
    windows(o, [(C["pushes"] - 0.05, C["and"])]); ARROWS.append(o)
bm = bmesh.new(); add_arrow(bm, (-120, 0), (1, 0), 92, 30, y=-1.6); BIGARROW = mesh_obj("ArrowBottom", bm, M_ARROWR)
BIGARROW.data.transform(Matrix.Translation((25, 0, 0))); BIGARROW.location = (-25, 0, -235)
bake_scale(BIGARROW, lambda t: (pop(t, C["bottom"], 0.3),) * 3); windows(BIGARROW, [(C["bottom"] - 0.05, C["and"])])
# 8 ft dimension line on the wall's inside face
DIM = empty("Dim8ft")
par(box("DimV", 8, 11, -1.5, 0.0, FZ, 20, M_DIM), DIM); par(box("DimT", 3, 16, -1.5, 0.0, 17, 20, M_DIM), DIM); par(box("DimB", 3, 16, -1.5, 0.0, FZ, FZ + 3, M_DIM), DIM)
windows(DIM, [(C["eight"] - 0.05, C["and"])]); glow(B_DIM, [(C["eight"] - 0.05, 0.0), (C["eight"] + 0.15, 4.0)])

# ---------- the weak spot: cove joint (wall meets floor) + slab crack ----------
SEAM = box("CoveSeam", -1.0, 2.0, -1.0, YB, FZ - 10, FZ + 0.5, M_SEAM)
glow(B_SEAM, [(0, 0.0), (C["seam"] - 0.05, 0.0), (C["seam"] + 0.15, 8.0), (C["slab"] + 0.3, 8.0), (C["so"], 0.0), (C["no"], 0.0)])
windows(SEAM, [(C["seam"] - 0.1, C["so"])])
CRACK = prism("SlabCrack", [(118, -255.2), (124, -255.2), (121, -250), (126, -246), (122, FZ + 0.3), (117, FZ + 0.3), (120, -249)], -1.4, 0.0, M_SEAM)
windows(CRACK, [(C["pushes2"] - 0.1, C["so"])])
PUDDLE = cyl("Puddle", 1.0, 1.0, "Z", (0, 0, 0.5), M_WATER, seg=40)
PUDDLE.data.transform(Matrix.Diagonal((1, 0.6, 1, 1))); PUDDLE.location = (60, 60, FZ + 0.2)
bake_scale(PUDDLE, lambda t: (2 + 55 * ease((t - C["seeps"]) / 3.0), 2 + 55 * ease((t - C["seeps"]) / 3.0), 0.6))
windows(PUDDLE, [(C["seeps"], C["so"])])
SEEP = beads2("Seep", [(-90, -1.0, -230), (-40, -1.0, -242), (0, -1.0, -246), (25, -1.0, -244), (70, -1.0, -244)], 7, 2.2, M_BEAD, [(C["seeps"] - 0.1, C["so"])],
              integ(lambda t: 38.0))
UPB = beads2("UnderSlab", [(160, -1.0, -282), (130, -1.0, -268), (121, -1.0, -256), (122, -1.0, -246), (128, -1.0, -243)], 5, 2.0, M_BEAD,
             [(C["pushes2"] - 0.05, C["so"])], integ(lambda t: 30.0))

# ---------- drain tile (perforated pipe in gravel beside the footing, under the floor) to the pit ----------
DZ = -262.0
DRAIN_PTS = [(32, 0, DZ), (32, 488, DZ), (388, 488, DZ), (388, 30, DZ), (382, 22, DZ)]
bm = sweep_bm([Vector(p) for p in [(32, -0.3, DZ), (32, 470, DZ)]], [5.0, 5.0], 24, cap=True)
bm2 = sweep_bm(chaikin([Vector(p) for p in DRAIN_PTS[1:]], 2), [5.0] * len(chaikin([Vector(p) for p in DRAIN_PTS[1:]], 2)), 24, cap=True)
DRAIN1 = mesh_obj("DrainTileLeft", bm, M_DRAIN); DRAIN2 = mesh_obj("DrainTileRest", bm2, M_DRAIN)
box("DrainJoint", 26, 38, 466, 494, DZ - 6, DZ + 6, M_DRAIN)
glowc(B_DRAIN, [(0, 0.0, CYAN), (C["drain"] - 0.05, 0.0, CYAN), (C["drain"] + 0.2, 2.0, CYAN), (C["pipe"] + 0.6, 0.3, CYAN), (C["holes"], 1.5, CYAN),
                (C["sits"], 0.3, CYAN), (C["inside"], 0.0, CYAN)])
T_STRIP0, T_STRIP1 = C["hide"], C["inside"] - 0.6
def strip_z(t):
    if t < T_STRIP0: return 0.0
    if t < T_STRIP1: return 260.0 * ease((t - T_STRIP0) / 0.9)
    return 260.0 * (1 - ease((t - T_STRIP1) / 0.6))
for o in (STRIP_L, STRIP_B, STRIP_R): bake_loc(o, lambda t: (0, 0, strip_z(t)))
for o in (STRIP_L, STRIP_B, STRIP_R): windows(o, [(0, T_STRIP0 + 0.85), (T_STRIP1, DUR + 1)])
# water into the holes and along the pipe to the pit
INFLOW = []
for k, y in enumerate((60, 150, 240, 330, 420)):
    INFLOW += beads2(f"Inflow{k}", [(-20, y, -262), (5, y, -275), (22, y, -270), (32, y, DZ)], 3, 2.0, M_BEAD, [(C["runs"] - 0.1, C["inside"])], integ(lambda t: 24.0))
FLOWP = [(32, 30, DZ), (32, 488, DZ), (388, 488, DZ), (388, 30, DZ), (382, 18, DZ), (378, 12, DZ - 10)]
ALONG = beads2("AlongPipe", FLOWP, 26, 2.4, M_BEAD, [(C["runs"] + 0.4, C["inside"] + 1.0)], integ(lambda t: 120.0))
PITIN = beads2("PitInflow", [(388, 22, DZ), (380, 14, DZ - 6), (376, 12, DZ - 30)], 3, 2.2, M_BEAD, [(C["inside"], C["rises2"] + 0.6)], integ(lambda t: 30.0))
# gravel pebbles dropped around the pipe (rigid body) + scattered pebbles on the gravel top (geometry nodes)
PEB_ME = []
random.seed(7)
PEBBLES = []
for k in range(36):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * random.uniform(1.6, 2.6), v.co.y * random.uniform(1.4, 2.2), v.co.z * random.uniform(1.1, 1.8)))
    o = mesh_obj(f"Pebble{k}", bm, M_GRAV)
    o.location = (random.uniform(18, 62), random.uniform(5, 140), random.uniform(-200, -150)); o.rotation_euler = Euler([random.uniform(0, 6.28) for _ in range(3)])
    PEBBLES.append(o)
for o in PEBBLES: windows_r(o, [(C["gravel"] - 0.2, T_STRIP1 + 0.5)])
fx.rigid(PEBBLES, passive=[GRAVEL, DRAIN1, FOOTS[0], WALLS[0]], mass=0.05, friction=0.8, bounce=0.15)
T_PEB = C["gravel"] - 0.1
PEB_TOP = box("GravelTopScatter", 20, 70, 0, 500, -266.2, -266.0, M_GRAV)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.6); PEBI = mesh_obj("PebbleInst", bm, M_GRAV)
fx.scatter(PEB_TOP, PEBI, density=0.03, scale_min=0.6, scale_max=1.5, seed=4)
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=1.4, radius2=0.0, depth=9); bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 4.5))
GRASSI = mesh_obj("GrassBlade", bm, M_GRASS)
fx.scatter(GRASS_L, GRASSI, density=0.02, scale_min=0.5, scale_max=1.4, seed=2); fx.scatter(GRASS_R, GRASSI, density=0.02, scale_min=0.5, scale_max=1.4, seed=5)

# ---------- pump, float switch, discharge pipe, check valve ----------
PUMP = full_cyl("SumpPump", 9.0, PX, 10, PZ0 + 2, PZ0 + 26, M_PUMP, seg=32)
box("PumpHandle", PX - 2, PX + 2, 6, 14, PZ0 + 26, PZ0 + 32, M_ROD)
ROD = full_cyl("FloatRod", 0.8, PX - 14, 10, PZ0 + 6, -258, M_ROD, seg=12)
FLOAT = full_cyl("FloatBody", 3.6, 0, 0, -3.5, 3.5, M_FLOAT, seg=24)
F_LO, F_HI = PZ0 + 16, -264.0
def float_z(t):
    if t > C["power"] and t < C["battery"]: return min(F_HI, PITW(t) - 2)      # stuck at the top: no power
    return max(F_LO, min(F_HI, PITW(t) - 2))
bake_loc(FLOAT, lambda t: (PX - 14, 10, float_z(t)))
PON = [(T_PUMPON, T_PUMPOFF)]
glowc(B_PUMP, [(0, 0.0, GREEN), (T_PUMPON - 0.04, 0.0, GREEN), (T_PUMPON + 0.05, 2.5, GREEN), (T_PUMPOFF, 2.5, GREEN), (T_PUMPOFF + 0.1, 0.0, GREEN),
               (C["power"] - 0.05, 0.0, RED), (C["power"] + 0.1, 1.2, RED), (C["thats"], 0.0, RED)])
glowc(B_FLOAT, [(0, 0.0, GOLD), (C["float"] - 0.05, 0.0, GOLD), (C["float"] + 0.15, 2.5, GOLD), (C["on"] + 0.3, 0.6, GOLD), (C["it"], 0.0, GOLD)])
DIS_PTS = [(PX, 10, PZ0 + 32), (PX, 10, 32), (470, 10, 32), (470, 10, GZ + 6), (760, 10, GZ + 6)]
DIS = poly_obj("DischargePipe", DIS_PTS, 2.6, M_PVC, seg=16)
for k, p in enumerate(DIS_PTS[1:4]): obj_from(f"Elbow{k}", sphere_mesh(f"ElbowMesh{k}", 3.3), M_PVC, p)
VZ = -180.0
VALVE = full_cyl("CheckValve", 4.6, PX, 10, VZ - 7, VZ + 7, M_VALVE, seg=32)
FLAP = box("ValveFlap", -3.6, 3.6, -3.6, 3.6, -0.5, 0.5, M_FLAP)
T_SLAM = C["falling"] + 0.25
def flap_rot(t):
    if T_PUMPON <= t < T_PUMPOFF: return math.radians(80)
    if T_PUMPOFF <= t < T_SLAM: return math.radians(80) * (1 - ease((t - T_PUMPOFF) / 0.15)) if t < T_PUMPOFF + 0.15 else 0.0
    if C["backup"] <= t < C["does"]: return math.radians(80)
    return 0.0
def flap_rot2(t):                 # open while pumping; it re-opens for a moment at "check valve" so the slam lands on "falling back"
    if C["check"] <= t < T_SLAM: return math.radians(80) * (1 - ease((t - (T_SLAM - 0.15)) / 0.15))
    return flap_rot(t)
FLAP.location = (PX, 10, VZ); bake_rot(FLAP, lambda t: (flap_rot2(t), 0, 0))
glowc(B_FLAP, [(0, 0.0, CYAN), (C["check"] - 0.05, 0.0, CYAN), (C["check"] + 0.15, 3.0, CYAN), (T_SLAM, 4.0, RED), (T_SLAM + 0.6, 2.0, CYAN), (C["but"], 0.0, CYAN)])
ghost_keys(EM_VALVE, MX_VALVE, [(0, 0.22, CYAN), (C["check"] - 0.05, 0.22, CYAN), (C["check"] + 0.15, 0.45, CYAN), (C["but"], 0.22, CYAN)])
UPPIPE = beads2("UpPipe", DIS_PTS, 30, 2.3, M_BEAD, [(T_PUMPON, T_PUMPOFF)], integ(lambda t: 160.0 if T_PUMPON <= t <= T_PUMPOFF else 0.0), smooth=False)
BACKB = beads2("FallBack", [(PX, 10, -60), (PX, 10, VZ + 7.5)], 6, 2.3, M_BEADR, [(C["falling"] - 0.3, C["but"])],
               [min(1e9, 0.0) for _ in TS], smooth=False)
for i, o in enumerate(BACKB):     # fall, then sit on the closed flap
    z0 = -60 - i * 18
    bake_loc(o, lambda t, z0=z0, i=i: (PX, 10, max(VZ + 9.5 + i * 4.8, z0 - 260.0 * max(0.0, t - (C["falling"] - 0.3)) ** 1.0)))
# 10 ft from the house: dimension on the lawn + outlet splash
DIM10 = empty("Dim10ft")
par(box("D10H", 445, 760, -2.0, 0.0, GZ + 18, GZ + 21, M_DIM), DIM10); par(box("D10A", 443, 447, -2.0, 0.0, GZ + 10, GZ + 29, M_DIM), DIM10)
par(box("D10B", 758, 762, -2.0, 0.0, GZ + 10, GZ + 29, M_DIM), DIM10)
windows(DIM10, [(C["ten"] - 0.05, C["check"])]); glow(B_DIM, [(C["ten"] - 0.05, 0.0), (C["ten"] + 0.15, 4.0), (C["check"], 4.0)])
SPLASH = beads2("Splash", [(760, 10, GZ + 6), (785, 10, GZ + 14), (805, 10, GZ + 3)], 8, 2.0, M_BEAD, [(C["outside"] - 0.3, C["check"])], integ(lambda t: 90.0))
FL_DOM = box("SplashDomain", 740, 840, -30, 50, GZ, GZ + 40, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("SplashInflow", sphere_mesh("SplashInMesh", 2.2), None, (762, 10, GZ + 6)); FL_IN.display_type = "WIRE"
fx.fluid_domain(FL_DOM, FL_IN, eff=[GRASS_R], res=48, start=F(C["outside"] - 0.3), end=F(C["outside"] + 3.2), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try: FL_DOM.data.materials.append(M_WATER); windows(FL_DOM, [(C["outside"] - 0.3, C["outside"] + 3.2)])
    except Exception as e: print("fluid material skipped", e)

# ---------- battery backup pump (higher float) ----------
BK = empty("BackupGroup")
par(full_cyl("BackupPump", 7.0, PX + 9, 14, PZ0 + 36, PZ0 + 54, M_PUMP2, seg=28), BK)
par(full_cyl("BackupRod", 0.7, PX + 19, 14, PZ0 + 40, -252, M_ROD, seg=10), BK)
BF = full_cyl("BackupFloat", 3.0, 0, 0, -3, 3, M_FLOAT, seg=20)
F2_LO, F2_HI = PZ0 + 44, -254.0
bake_loc(BF, lambda t: (PX + 19, 14, max(F2_LO, min(F2_HI, PITW(t) - 2))))
par(poly_obj("BackupPipe", [(PX + 9, 14, PZ0 + 54), (PX + 9, 14, -230), (PX + 2.6, 10, -230)], 1.8, M_PVC, seg=12), BK)
par(box("BatteryBox", 290, 330, 40, 70, FZ, FZ + 26, M_BATT), BK)
par(box("BattTermA", 296, 302, 50, 56, FZ + 26, FZ + 29, M_ROD), BK); par(box("BattTermB", 318, 324, 50, 56, FZ + 26, FZ + 29, M_ROD), BK)
par(poly_obj("BattWire", [(321, 53, FZ + 29), (345, 40, FZ + 12), (365, 20, FZ + 2), (PX + 9, 14, PZ0 + 50)], 0.9, M_BATT, seg=8), BK)
windows(BK, [(C["battery"] - 0.05, DUR + 1)]); windows(BF, [(C["battery"] - 0.05, DUR + 1)])
bake_scale(BK, lambda t: (1, 1, 1))
glowc(B_PUMP2, [(0, 0.0, GREEN), (C["backup"] - 0.05, 0.0, GREEN), (C["backup"] + 0.1, 2.5, GREEN), (C["does"], 2.5, GREEN), (C["does"] + 0.4, 0.0, GREEN)])
glowc(B_BATT, [(0, 0.0, GREEN), (C["battery"] - 0.05, 0.0, GREEN), (C["battery"] + 0.15, 1.8, GREEN), (C["does"] + 0.4, 0.4, GREEN)])
UPPIPE2 = beads2("UpPipe2", [(PX + 9, 14, PZ0 + 54), (PX + 9, 14, -230), (PX, 10, -230)] + DIS_PTS[1:], 26, 2.3, M_BEAD, [(C["backup"], C["does"])],
                 integ(lambda t: 140.0), smooth=False)

# ---------- power: house window, basement bulb, lightning ----------
T_OFF = C["power"] - 0.05
glow(B_WINDOW, [(0, 4.0), (T_OFF, 4.0), (T_OFF + 0.08, 0.05)])
glow(B_BULB, [(0, 12.0), (T_OFF, 12.0), (T_OFF + 0.08, 0.0)])

# ---------- rain (particles) ----------
EMITTERS = []
RAINE = box("RainEmitter", -500, 1100, -150, 600, 820, 821, None)
pm = fx.particles(RAINE, "rain", F(C["after"]), F(C["that"]), count=2600); particle_mat(pm, M_RAIN, 0.7, -420.0, 40, 1.0) if pm else None; EMITTERS.append(RAINE)
RAINE2 = box("RainEmitter2", -500, 1100, -150, 600, 820, 821, None)
pm = fx.particles(RAINE2, "rain", F(C["but"] - 0.6), F(C["thats"]), count=2600); particle_mat(pm, M_RAIN, 0.7, -420.0, 40, 1.0) if pm else None; EMITTERS.append(RAINE2)
RAINE3 = box("RainEmitter3", -500, 1100, -150, 600, 820, 821, None)        # the hook: storm over the flooded basement
pm = fx.particles(RAINE3, "rain", 1, F(C["after"]), count=1800); particle_mat(pm, M_RAIN, 0.7, -420.0, 40, 1.0) if pm else None; EMITTERS.append(RAINE3)

# rigid bodies: kinematic until their release time
try:
    for o in PEBBLES:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(T_PEB))
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(T_PEB) + 1)
    scene.rigidbody_world.substeps_per_frame = 20
except Exception as e: print("kinematic keys skipped", e)

# ================= lights + world =================
fx.hdri("night", strength=0.45, rotation_deg=20.0, show_background=False)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "1.0"))
area("Key", (-500, -900, 700), 500, 3.2e5 * LS, (0.85, 0.9, 1.0), (200, 0, -100))
area("Fill", (900, -700, 0), 400, 1.4e5 * LS, (0.8, 0.85, 1.0), (300, 0, -150))
area("Rim", (300, 900, 900), 400, 8e4 * LS, (0.6, 0.75, 1.0), (200, 0, 0))
area("SectionFill", (200, -700, -250), 700, 3.5e5 * LS, (0.95, 0.95, 1.0), (200, 100, -250))
area("PitFill", (PX - 40, -150, -230), 70, 9000 * LS, (0.95, 0.97, 1.0), (PX, 10, -290))
area("ValveFill", (PX - 60, -120, VZ + 20), 50, 4000 * LS, (0.95, 0.97, 1.0), (PX, 10, VZ))
_, BL = point("BulbLight", (200, 260, 0), 4.0e4 * LS, (1.0, 0.85, 0.6), radius=6)
light_keys(BL, [(0, 4.0e4 * LS), (T_OFF, 4.0e4 * LS), (T_OFF + 0.08, 0.0)])
_, HL = point("HouseLight", (210, 300, 220), 6.0e4 * LS, (1.0, 0.8, 0.55), radius=20)
light_keys(HL, [(0, 6.0e4 * LS), (T_OFF, 6.0e4 * LS), (T_OFF + 0.08, 0.0)])
_, LG = area("Lightning", (300, -600, 1400), 800, 0.0, (0.75, 0.82, 1.0), (200, 0, 0))
def flash(t0): return [(t0 - 0.02, 0.0), (t0, 2.5e6 * LS), (t0 + 0.06, 2e5 * LS), (t0 + 0.12, 1.8e6 * LS), (t0 + 0.3, 0.0)]
light_keys(LG, [(0, 0.0)] + flash(1.2) + flash(C["storms"]) + flash(C["knock"] + 0.1))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 12000
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (620, -760, 160), (210, 160, -60), 30),                                 # hook: house + basement filling like a pool, storm
    (C["pool"], (560, -680, 120), (210, 160, -70), 30),
    (C["after"], (210, -1200, -40), (210, 0, -70), 30, "cut"),                   # wide straight section: rain, water table rises both sides
    (C["rises"] + 0.6, (200, -1080, -80), (205, 0, -90), 30),
    (C["that"], (-70, -440, -125), (-55, 0, -125), 34, "cut"),                    # left wall: pressure arrows
    (C["bottom"], (-60, -400, -175), (-45, 0, -185), 34),
    (C["and"], (50, -210, -212), (15, 0, -244), 34, "cut"),                       # cove joint
    (C["seeps"], (45, -200, -214), (25, 0, -245), 34),
    (C["pushes2"], (130, -210, -216), (112, 0, -252), 34),
    (C["so"], (450, -420, 160), (205, 240, -255), 28, "cut"),                     # from above: slab strips lift, drain tile revealed
    (C["pipe"], (150, -190, -150), (40, 140, -266), 30, "cut"),                   # the pipe full of holes in gravel
    (C["sits"], (140, -175, -170), (40, 100, -266), 32),
    (C["runs"], (180, -230, -150), (60, 160, -268), 30),
    (C["carries"], (560, -300, -90), (370, 160, -268), 30),
    (C["inside"], (PX, -175, -276), (PX, 10, -284), 36, "cut"),                  # pit section close: pump + float
    (C["on"], (PX - 10, -165, -270), (PX, 10, -282), 38),
    (C["it"], (600, -930, 10), (575, 0, -20), 30, "cut"),                        # pull out: up the pipe, out 10 ft
    (C["soak"], (620, -960, 20), (585, 0, -10), 30),
    (C["check"], (PX + 26, -115, VZ + 6), (PX, 10, VZ), 40, "cut"),               # check valve close
    (C["but"], (640, -980, 280), (220, 150, -10), 30, "cut"),                    # storm wide, power goes out
    (C["power"] + 0.4, (600, -900, 240), (220, 150, -30), 30),
    (C["no"], (330, -340, -170), (320, 120, -255), 30, "cut"),                    # pit overflows across the floor
    (C["thats"], (PX - 30, -210, -248), (PX, 20, -272), 32, "cut"),              # battery backup
    (C["does"], (600, -800, 150), (210, 160, -70), 30, "cut"),                   # CTA pull back
    (DUR, (680, -960, 210), (210, 160, -50), 30),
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
    if C["knock"] <= t <= C["knock"] + 0.5:                                         # thunder jolt
        a = 3.0 * math.sin(math.pi * (t - C["knock"]) / 0.5)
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
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("WaterBead", "WaterBeadRed", "PressureArrow", "PressureArrowRed", "SeamGlow", "WaterTableLine", "DimLine", "Bulb", "RainDrop"):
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
else: fx.bake_rigid(max(1, F(T_PEB) - 10), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
def W(o, p=(0, 0, 0)): return ("obj", o, p)
AP = {
    "waterTableL": W(WTL, (-300, 0, 0)), "waterTableR": W(WTL, (700, 0, 0)), "wall": (-12, 0, -120), "wallBottom": (-25, 0, -235), "seam": (0, 0, FZ),
    "crack": (121, 0, -250), "drain": (32, 0, DZ), "drainBack": (200, 488, DZ), "gravel": (120, 0, -278), "footing": (-15, 0, -272),
    "pit": (PX, 0, -270), "pitTop": (PX, 0, FZ), "pump": (PX, 10, PZ0 + 14), "float": W(FLOAT), "valve": (PX, 10, VZ), "outlet": (760, 10, GZ + 6),
    "pipeUp": (PX, 10, -60), "battery": (310, 55, FZ + 26), "backup": (PX + 9, 14, PZ0 + 45), "basement": (210, 260, -150), "floor": (210, 200, FZ),
}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p_v = p_[1].matrix_world @ Vector(p_[2]) if isinstance(p_[0], str) else Vector(p_)
        p = world_to_camera_view(scene, cam, p_v)
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "flood_hook": RR(0.0, C["after"]), "lightning": [1.2, round(C["storms"], 3), round(C["knock"] + 0.1, 3)],
          "rain1": RR(C["after"], C["that"]), "rain2": RR(C["but"] - 0.6, C["thats"]), "table_rise": RR(C["fills"], C["rises"] + 0.6), "table_top": RR(C["soaked"], C["top"] + 0.4),
          "arrows": round(C["pushes"], 3), "arrow_big": round(C["bottom"], 3), "seam": round(C["seam"], 3), "seep": RR(C["seeps"], C["so"]),
          "strips_up": round(T_STRIP0, 3), "strips_down": round(T_STRIP1, 3), "pebbles": round(T_PEB, 3), "pebbles_land": round(T_PEB + 0.45, 3),
          "inflow": RR(C["runs"], C["inside"] + 1.0), "pump_on": round(T_PUMPON, 3), "pump_off": round(T_PUMPOFF, 3), "flap_slam": round(T_SLAM, 3),
          "outlet": RR(C["outside"] - 0.3, C["check"]), "power_off": round(T_OFF, 3), "overflow": RR(C["no"], C["overflows"] + 1.2),
          "backup_on": round(C["backup"], 3), "backup_off": round(C["does"], 3)}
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
