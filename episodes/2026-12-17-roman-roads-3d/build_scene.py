# How Roman roads lasted 2,000 years (3d-118 roman-roads-3d): "Some Roman roads are over two thousand years old, and people still walk on them."
# A Roman road running along +Y through a dry Mediterranean landscape at golden hour, cut open at y = 0 (camera at -y).
# Profile: side ditches, agger (earth bank), kerbs, statumen (big stones), rudus (crushed rock + lime), nucleus (gravel + sand),
# polygonal basalt paving, crowned. A small modern-street set at x = 6000 for the water / pothole beat.
# Beats: worn paving with cart-wheel grooves -> section: it's the layers -> water ruins a modern street (pothole, rigid chunks) -> groma +
# sight line -> ditches + agger -> big stones (water drains through) -> crushed rock + lime -> gravel + sand, rammer -> basalt blocks like a
# puzzle -> crown sheds rain into the ditches -> myth-bust: 1 in 5 paved, the rest gravel -> Appian Way grooves -> CTA.
# Illustrative, 1 unit = 1 cm. Generic parts, no brand, no text, no people, no animals.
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
CUES = [("some","Some"),("thousand","thousand"),("walk","walk"),("the","The"),("secret","secret"),("stone","stone"),("layers","layers"),("buried","buried"),
  ("underneath","underneath"),("every","Every"),("road","road"),("enemy","enemy"),("water","water"),("soaks","soaks"),("base","base"),("soft","soft"),
  ("surface","surface"),("cracks","cracks"),("thats","That's"),("potholes","potholes"),("first","First"),("surveyor","surveyor"),("straight","straight"),
  ("line","line"),("groma","groma"),("cross","cross"),("pole","pole"),("hanging","hanging"),("weights","weights"),("crews","Crews"),("dug","dug"),("two","two"),
  ("ditches","ditches"),("piled","piled"),("dirt","dirt"),("raised","raised"),("bank","bank"),("agger","agger"),("then","Then"),("layers2","layers"),
  ("bottom","bottom"),("big","big"),("stones","stones"),("fist","fist"),("water2","water"),("drain","drain"),("through","through"),("above","Above"),
  ("crushed","crushed"),("rock","rock"),("lime","lime"),("then2","Then"),("finer","finer"),("gravel","gravel"),("sand","sand"),("pounded","pounded"),
  ("hard","hard"),("on","On"),("busiest","busiest"),("top","top"),("huge","huge"),("blocks","blocks"),("volcanic","volcanic"),("fitted","fitted"),
  ("puzzle","puzzle"),("and","And"),("surface2","surface"),("flat","flat"),("crowned","crowned"),("higher","higher"),("middle","middle"),("rain","rain"),
  ("sides","sides"),("ditches2","ditches"),("most","Most"),("never","never"),("blocks2","blocks"),("only","Only"),("one","one"),("mile","mile"),("five","five"),
  ("paved","paved"),("stone2","stone"),("rest","rest"),("gravel2","gravel"),("on2","On"),("appian","Appian"),("started","started"),("three","three"),
  ("twelve","twelve"),("bc","BC"),("outside","outside"),("rome","Rome"),("grooves","grooves"),("wheels","wheels"),("would","Would"),("drive","drive"),
  ("built","built"),("tell","Tell"),("comments","comments")]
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
# =====================================================================================================
# ================= roman-roads-3d =================
# =====================================================================================================
EXT = fx.extensions()
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
random.seed(11)
LEN = 30000.0                     # road length along +Y (300 m)
BY = -3.0                         # beads ride just in front of the cut plane
KX = 213.0                        # inner kerb face
Z_AG, Z_ST, Z_RU, Z_NU, Z_PV = 40.0, 70.0, 92.0, 110.0, 128.0
CROWN = 7.0
def ztop(x): return Z_PV + CROWN * max(0.0, 1.0 - (x / KX) ** 2)
T_BUILD = cue("first")            # before this the finished road shows (hook + section reveal)

# ---------- materials ----------
def noise_mat(name, c1, c2, scale, rough=0.8, bump=0.0, detail=8.0, emit=GOLD):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(mix_rgb(nt, nz.outputs["Fac"], c1, c2), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
def voro_mat(name, c1, c2, scale, rough=0.85, bump=0.4):
    """speckled aggregate (crushed rock, gravel): voronoi cells in two tones + bump."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = scale
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    L.new(mix_rgb(nt, vo.outputs["Color"], c1, c2), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; L.new(vo.outputs["Distance"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Emission Color"].default_value = (*GOLD, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
M_SOIL, B_SOIL = noise_mat("SoilSection", (0.23, 0.15, 0.09), (0.36, 0.25, 0.15), 0.02, bump=0.3)
M_GROUND, B_GROUND = noise_mat("DryGround", (0.42, 0.33, 0.20), (0.33, 0.33, 0.17), 0.004, bump=0.2)
M_AGGER, B_AGGER = noise_mat("AggerEarth", (0.30, 0.20, 0.12), (0.42, 0.30, 0.18), 0.03, bump=0.3)
M_STONE, B_STONE = noise_mat("StatumenStone", (0.12, 0.11, 0.09), (0.22, 0.20, 0.17), 0.15, rough=0.8, bump=0.8)
M_STFAR, B_STFAR = voro_mat("StatumenBed", (0.18, 0.16, 0.13), (0.34, 0.30, 0.25), 0.06)
M_RUDUS, B_RUDUS = voro_mat("RudusLime", (0.40, 0.38, 0.35), (0.62, 0.60, 0.55), 0.25)
M_NUCL, B_NUCL = voro_mat("NucleusSand", (0.48, 0.37, 0.22), (0.62, 0.50, 0.33), 0.6, bump=0.2)
M_BAS, B_BAS = noise_mat("Basalt", (0.045, 0.045, 0.05), (0.10, 0.095, 0.095), 0.08, rough=0.5, bump=0.35)
M_BASNEW, B_BASNEW = noise_mat("BasaltNew", (0.05, 0.05, 0.055), (0.11, 0.105, 0.105), 0.08, rough=0.65, bump=0.45)
M_KERB, B_KERB = noise_mat("KerbStone", (0.62, 0.58, 0.50), (0.74, 0.70, 0.62), 0.05, rough=0.7, bump=0.3)
M_GRAV, B_GRAV = voro_mat("GravelTop", (0.55, 0.47, 0.34), (0.70, 0.62, 0.48), 0.5, bump=0.35)
M_WOOD, B_WOOD = noise_mat("RoughWood", (0.30, 0.19, 0.10), (0.42, 0.28, 0.15), 0.3, rough=0.7, bump=0.2)
M_IRON, _ = mat("IronWeight", (0.25, 0.24, 0.23), rough=0.4, metallic=1.0)
M_STRING, _ = mat("String", (0.85, 0.80, 0.68), rough=0.6)
M_ASPH, B_ASPH = voro_mat("Asphalt", (0.07, 0.07, 0.075), (0.16, 0.16, 0.16), 1.2, bump=0.3)
M_BASEMOD, B_BASEMOD = voro_mat("ModernBase", (0.46, 0.44, 0.40), (0.60, 0.58, 0.54), 0.5)
M_CLAY, B_CLAY = noise_mat("Clay", (0.26, 0.16, 0.09), (0.36, 0.23, 0.13), 0.03, bump=0.3)
M_PINEN, _ = noise_mat("PineNeedles", (0.07, 0.15, 0.06), (0.13, 0.22, 0.09), 0.2, rough=0.8, bump=0.6)
M_CYP, _ = noise_mat("Cypress", (0.05, 0.12, 0.05), (0.09, 0.17, 0.07), 0.3, rough=0.8, bump=0.6)
M_TRUNK, _ = noise_mat("PineTrunk", (0.22, 0.15, 0.10), (0.32, 0.22, 0.14), 0.2, rough=0.8, bump=0.5)
M_ROCK, _ = noise_mat("FieldRock", (0.45, 0.42, 0.37), (0.60, 0.56, 0.50), 0.1, rough=0.8, bump=0.5)
M_GRASS, _ = noise_mat("DryGrass", (0.50, 0.42, 0.22), (0.36, 0.36, 0.16), 0.5, rough=0.9)
M_FLOOR, _ = mat("DioramaFloor", (0.12, 0.08, 0.05), rough=0.9)
M_WATER, B_WATER = emit_mat("WaterBead", CYAN, 3.0)
M_SIGHT, B_SIGHT = emit_mat("SightLine", WHITE, 6.0)
M_CRACK, B_CRACK = emit_mat("CrackGlow", RED, 0.0)
M_ARC, B_ARC = emit_mat("CrownArc", GOLD, 0.0)
M_RAINP, _ = mat("RainDrop", (0.75, 0.85, 1.0), rough=0.1); bsdf_of(M_RAINP).inputs["Emission Color"].default_value = (*CYAN, 1); bsdf_of(M_RAINP).inputs["Emission Strength"].default_value = 0.6
M_DUSTP, _ = mat("DustPuff", (0.55, 0.45, 0.32), rough=1.0)
# soft (wet) base: darkens on "soft"
def wet_mat(name, base_m):
    m = base_m.copy(); m.name = name; nt = m.node_tree; b = bsdf_of(m)
    lnk = next((l for l in nt.links if l.to_socket == b.inputs["Base Color"]), None)
    v = VALUE(nt, name + "Wet", [(0, 0.0)])
    if lnk:
        src = lnk.from_socket; nt.links.remove(lnk)
        L_ = nt.links; mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; L_.new(v, mm.inputs[0]); L_.new(src, mm.inputs[6])
        mm.inputs[7].default_value = (0.10, 0.12, 0.14, 1); L_.new(mm.outputs[2], b.inputs["Base Color"])
    return m, v

# layer flashes (gold) on "layers"/"buried" and on each layer's own beat
LAYER_B = [B_STONE, B_STFAR, B_RUDUS, B_NUCL, B_BAS, B_BASNEW]
def flash(bsdf, t0, peak=1.2): return pulse(t0, peak, 0.0, 0.12, 0.35, 0.5)
t_l = cue("layers")
FL = {id(B_STONE): [t_l], id(B_STFAR): [t_l], id(B_RUDUS): [t_l + 0.25], id(B_NUCL): [t_l + 0.5], id(B_AGGER): [t_l - 0.25]}
FL[id(B_STONE)] += [cue("big")]; FL[id(B_RUDUS)] += [cue("crushed")]; FL[id(B_NUCL)] += [cue("finer")]; FL[id(B_BASNEW)] = [cue("volcanic")]
for b_ in (B_STONE, B_STFAR, B_RUDUS, B_NUCL, B_BAS, B_BASNEW, B_AGGER):
    ks = [(0, 0.0)]
    for t0 in sorted(FL.get(id(b_), [])): ks += flash(b_, t0, 0.9)
    glow(b_, hard(sorted(ks)))

# ---------- ground: diorama block x +-1500 (section face at y = 0), terrain beyond ----------
XB = 1500.0; ZB = -700.0
DX0, DX1, DD = 390.0, 470.0, 55.0                 # ditch outer edges (|x|), depth
def ground_profile():
    pts = [(-XB, ZB), (XB, ZB), (XB, 0)]
    for s in (1, -1):
        seq = [(DX1, 0), (DX1 - 20, -DD), (DX0 + 20, -DD), (DX0, 0)]
        if s == 1: pts += [(x, z) for x, z in seq]
        else: pts += [(-x, z) for x, z in reversed(seq)]
        if s == 1: pts += [(360, 0), (-360, 0)]
    pts += [(-XB, 0)]
    return pts
GP = ground_profile()
GROUND = prism("GroundBlock", GP, 0.0, LEN + 6000, M_SOIL)
# top skin (dry ground) so the surface reads as ground and the cut face as soil
def strip(name, x0, x1, y0, y1, z, m_):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]; bm.faces.new(vs); return mesh_obj(name, bm, m_)
SKL = strip("GroundSkinL", -XB, -DX1, 0, LEN + 6000, 0.3, M_GROUND); SKR = strip("GroundSkinR", DX1, XB, 0, LEN + 6000, 0.3, M_GROUND)
strip("GroundSkinMid", -DX0, DX0, 0, LEN + 6000, 0.2, M_GROUND)
FAR = []
FAR.append(strip("TerrainW", -40000, -XB, -3000, 90000, 0.3, M_GROUND)); FAR.append(strip("TerrainE", XB, 4700, -3000, 90000, 0.3, M_GROUND))
FAR.append(strip("TerrainE2", 7300, 40000, -3000, 90000, 0.3, M_GROUND)); FAR.append(strip("TerrainE3", 4700, 7300, 1700, 90000, 0.3, M_GROUND))
FAR.append(strip("TerrainN", -XB, XB, LEN + 6000, 90000, 0.3, M_GROUND))
strip("DioramaFloor", -XB, XB, -3000, 0, ZB - 1, M_FLOOR)
# ditch fill: earth that is dug out on "dug"
DFILL = []
for s in (1, -1):
    pts = [(s * DX1, 0), (s * (DX1 - 20), -DD), (s * (DX0 + 20), -DD), (s * DX0, 0)]
    o = prism(f"DitchFill{'R' if s > 0 else 'L'}", [(x, z + DD) for x, z in pts], 0.0, LEN + 6000, M_GROUND); o.location.z = -DD
    windows(o, [(T_BUILD, cue("ditches") + 0.8)])
    bake_scale(o, lambda t: (1, 1, max(0.001, 1.0 - ease((t - cue("dug")) / (cue("ditches") + 0.6 - cue("dug"))))))
    DFILL.append(o)
# agger (earth bank) rises on "piled" -> "agger"
AGGER = prism("Agger", [(-360, 0), (360, 0), (270, Z_AG), (-270, Z_AG)], 0.0, LEN, M_AGGER)
windows(AGGER, [(0, T_BUILD), (cue("piled"), DUR + 1)])
bake_scale(AGGER, lambda t: (1, 1, 1.0 if t < T_BUILD else max(0.001, ease((t - cue("piled")) / (cue("agger") + 0.3 - cue("piled"))))))
# kerbs
KERB = []
for s in (1, -1):
    bm = rbox_bm(min(s * KX, s * (KX + 24)), max(s * KX, s * (KX + 24)), 0, LEN, Z_AG, Z_PV + 10, 2.5, 2)
    o = mesh_obj(f"Kerb{'R' if s > 0 else 'L'}", bm, M_KERB)
    windows(o, [(0, T_BUILD), (cue("then"), DUR + 1)])
    bake_loc(o, lambda t: (0, 0, 0 if t < T_BUILD else drop(t, cue("then"), 80.0, 0.45)))
    KERB.append(o)

# ---------- statumen: big stones (near the cut they drop in one by one; further back a stone bed) ----------
ST_NEAR = 640.0
ST_BED = prism("StatumenBed", [(-KX, Z_AG), (KX, Z_AG), (KX, Z_ST), (-KX, Z_ST)], ST_NEAR, LEN, M_STFAR)
STONES = []
stone_meshes = []
for k in range(6):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        v.co *= 1.0 + 0.35 * (random.random() - 0.5)
    me = bpy.data.meshes.new(f"StoneMesh{k}"); bm.to_mesh(me); bm.free(); me.materials.append(M_STONE)
    try: me.shade_smooth()
    except Exception: pass
    stone_meshes.append(me)
t_st0, t_st1 = cue("big"), cue("fist") + 0.4
rows = []
yy = 16.0
while yy < ST_NEAR - 10:
    rows.append(yy); yy += 25.0
for ri, yy in enumerate(rows):
    xx = -KX + 15.0 + (7.0 if ri % 2 else 0.0)
    while xx < KX - 12:
        o = obj_from(f"Stone{len(STONES)}", stone_meshes[random.randrange(6)], None)
        r_ = 11.0 + 5.0 * random.random()
        o.scale = (r_ * (0.9 + 0.35 * random.random()), r_ * (0.8 + 0.4 * random.random()), r_ * (0.6 + 0.25 * random.random()))
        o.rotation_euler = (random.random() * 3, random.random() * 3, random.random() * 3)
        zrest = Z_AG + 9.0 + 4.0 * random.random()
        o.location = (xx + 3.0 * (random.random() - 0.5), yy + 3.0 * (random.random() - 0.5), zrest)
        td = t_st0 + (t_st1 - t_st0) * (ri / max(1, len(rows) - 1)) * 0.85 + 0.12 * random.random()
        windows(o, [(0, T_BUILD), (td, DUR + 1)])
        bake(o, "location", 2, [zrest if t < T_BUILD else zrest + drop(t, td, 70.0, 0.4) for t in TS])
        STONES.append((o, td)); xx += 24.0 + 5.0 * random.random()
windows(ST_BED, [(0, T_BUILD), (t_st1 - 0.2, DUR + 1)])
bake_loc(ST_BED, lambda t: (0, 0, 0 if t < T_BUILD else drop(t, t_st1 - 0.2, 60.0, 0.4)))
# rudus + nucleus rise (scale z from their bottom)
def layer(name, z0, z1, m_, t0, t1):
    o = prism(name, [(-KX, 0), (KX, 0), (KX, z1 - z0), (-KX, z1 - z0)], 0.0, LEN, m_); o.location.z = z0
    windows(o, [(0, T_BUILD), (t0, DUR + 1)])
    bake_scale(o, lambda t: (1, 1, 1.0 if t < T_BUILD else max(0.001, ease((t - t0) / (t1 - t0)))))
    return o
RUDUS = layer("Rudus", Z_ST, Z_RU, M_RUDUS, cue("above"), cue("lime") + 0.2)
NUCL = layer("Nucleus", Z_RU, Z_NU, M_NUCL, cue("finer"), cue("sand") + 0.3)

# ---------- paving: polygonal basalt blocks (periodic Voronoi tile, 600 cm long) ----------
TL = 600.0
def clip_poly(poly, a, b):
    m = (a + b) * 0.5; n = b - a; out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        dp, dq = (p - m).dot(n), (q - m).dot(n)
        if dp <= 0: out.append(p)
        if (dp < 0) != (dq < 0) and abs(dp - dq) > 1e-9:
            out.append(p + (q - p) * (dp / (dp - dq)))
    return out
from mathutils import Vector as V2
rnd = random.Random(5)
SEEDS = []
nx, ny = 10, 14
for j in range(ny):
    for i in range(nx):
        SEEDS.append(V2((-KX + (i + 0.5) * (2 * KX / nx) + rnd.uniform(-13, 13), (j + 0.5) * (TL / ny) + rnd.uniform(-14, 14))))
ALL = SEEDS + [V2((p.x, p.y + TL)) for p in SEEDS] + [V2((p.x, p.y - TL)) for p in SEEDS]
CELLS = []
for p in SEEDS:
    poly = [V2((-KX, -60)), V2((KX, -60)), V2((KX, TL + 60)), V2((-KX, TL + 60))]
    for q in ALL:
        if q is p or (q - p).length > 140: continue
        poly = clip_poly(poly, p, q)
        if len(poly) < 3: break
    # clip to the tile strip y in [0, TL] (cells crossing the seam are cut, the neighbour tile carries the rest)
    poly = clip_poly(poly, V2((0, 1)), V2((0, -1)))       # keep y >= 0
    poly = clip_poly(poly, V2((0, TL - 1)), V2((0, TL + 1)))  # keep y <= TL
    if len(poly) >= 3: CELLS.append((p, poly))
def block_bm(bm, poly, cen, gap=0.8, top_drop=0.0):
    """prism from a 2D polygon (x, y), bottom Z_NU, crowned top; shrunk toward its centroid for joints."""
    c = sum(poly, V2((0, 0))) / len(poly)
    pts = []
    for q in poly:
        d = q - c; L = d.length
        pts.append(c + d * max(0.0, (L - gap) / L) if L > 0 else q)
    lo = [bm.verts.new((q.x, q.y, Z_NU)) for q in pts]
    hi = [bm.verts.new((q.x, q.y, ztop(q.x) - top_drop - 0.6 * (1 if (q - c).length > 6 else 0))) for q in pts]
    cc = bm.verts.new((c.x, c.y, ztop(c.x) - top_drop + 0.4))
    bm.faces.new(list(reversed(lo)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]]); bm.faces.new([hi[i], hi[j], cc])
# worn tile mesh (with cart-wheel grooves) shared by all tiles
GX = 70.0; GR = 9.0; GDEPTH = 2.2
def groove_drop(x):
    d = min(abs(x - GX), abs(x + GX))
    return GDEPTH * max(0.0, 1.0 - (d / GR) ** 2)
def worn_tile_mesh(name, grooves=True):
    bm = bmesh.new()
    for cen, poly in CELLS:
        before = len(bm.verts); block_bm(bm, poly, cen, 0.8)
    if grooves:
        # subdivide top faces so the grooves can be carved into the vertices
        bm.verts.ensure_lookup_table()
        tops = [f for f in bm.faces if f.normal.z > 0.5 or f.calc_center_median().z > Z_NU + 5 and len(f.verts) == 3]
        bmesh.ops.subdivide_edges(bm, edges=list({e for f in tops for e in f.edges}), cuts=3, use_grid_fill=True)
        for v in bm.verts:
            if v.co.z > Z_NU + 4: v.co.z -= groove_drop(v.co.x)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(M_BAS)
    return me
PAVE_ME = worn_tile_mesh("PavingTileWorn")
NT = int(LEN // TL)
TILES = []
def paved(k): return k % 5 == 0
t_most = cue("most"); t_on2 = cue("on2")
for k in range(NT):
    o = obj_from(f"PaveTile{k}", PAVE_ME); o.location = (0, k * TL, 0)
    if k == 0:
        wins = [(0, T_BUILD), (t_most, DUR + 1)]
    else:
        ts = t_most + 0.55 + 0.12 * (k % 25) if not paved(k) else None
        wins = [(0, T_BUILD), (cue("puzzle") + 0.2, ts if ts else DUR + 1)] + ([(t_on2, DUR + 1)] if ts else [])
    windows(o, wins); TILES.append(o)
# gravel tops for the myth-bust (4 of every 5 tiles)
def gravel_tile_mesh():
    bm = bmesh.new(); n = 16
    xs = [-KX + 2 * KX * i / n for i in range(n + 1)]
    lo0 = [bm.verts.new((x, 0, Z_NU)) for x in xs]; lo1 = [bm.verts.new((x, TL, Z_NU)) for x in xs]
    hi0 = [bm.verts.new((x, 0, ztop(x) - 1.0)) for x in xs]; hi1 = [bm.verts.new((x, TL, ztop(x) - 1.0)) for x in xs]
    for i in range(n):
        bm.faces.new([hi0[i], hi0[i + 1], hi1[i + 1], hi1[i]]); bm.faces.new([lo0[i + 1], lo0[i], lo1[i], lo1[i + 1]])
        bm.faces.new([lo0[i], lo0[i + 1], hi0[i + 1], hi0[i]]); bm.faces.new([lo1[i + 1], lo1[i], hi1[i], hi1[i + 1]])
    bm.faces.new([lo0[0], hi0[0], hi1[0], lo1[0]]); bm.faces.new([lo1[-1], hi1[-1], hi0[-1], lo0[-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("GravelTile"); bm.to_mesh(me); bm.free(); me.materials.append(M_GRAV); return me
GRAV_ME = gravel_tile_mesh()
GRAVT = []
for k in range(NT):
    if paved(k): continue
    o = obj_from(f"GravelTile{k}", GRAV_ME); o.location = (0, k * TL, 0)
    ts = t_most + 0.55 + 0.12 * (k % 25)
    windows(o, [(ts, t_on2)])
    bake(o, "location", 2, [drop(t, ts, 25.0, 0.3) for t in TS]); GRAVT.append(o)
# new blocks that drop in during the build (tile 0, no grooves), centre first
NEWB = []
t_b0, t_b1 = cue("top"), cue("puzzle") + 0.1
order = sorted(CELLS, key=lambda cp: (cp[0].y // 45, abs(cp[0].x)))
for i, (cen, poly) in enumerate(order):
    bm = bmesh.new(); block_bm(bm, poly, cen, 0.8)
    o = mesh_obj(f"NewBlock{i}", bm, M_BASNEW)
    td = t_b0 + (t_b1 - t_b0 - 0.4) * i / len(order)
    windows(o, [(td, t_most)])
    bake(o, "location", 2, [drop(t, td, 60.0, 0.35) for t in TS]); NEWB.append((o, td))
for o in TILES: 
    try: o.data.shade_flat()
    except Exception: pass
bev = None

# ---------- front block (covers the section face in the hook, drops on "layers") ----------
FRONTS = []
fe = prism("FrontEarth", GP, -700.0, 0.0, M_SOIL); FRONTS.append(fe)
FRONTS.append(strip("FrontSkinL", -XB, -DX1, -700, 0, 0.35, M_GROUND)); FRONTS.append(strip("FrontSkinR", DX1, XB, -700, 0, 0.35, M_GROUND))
FRONTS.append(prism("FrontAgger", [(-360, 0), (360, 0), (270, Z_AG), (-270, Z_AG)], -700, 0, M_AGGER))
FRONTS.append(prism("FrontRoad", [(-KX - 24, Z_AG), (KX + 24, Z_AG), (KX + 24, Z_PV), (0, Z_PV + CROWN), (-KX - 24, Z_PV)], -700, 0, M_BAS))
for o in FRONTS:
    windows(o, [(0, cue("layers") + 0.9)])
    bake_loc(o, lambda t: (0, -40.0 * ease((t - cue("layers") + 0.05) / 0.8), -900.0 * ease((t - cue("layers") + 0.05) / 0.8)))

# ---------- groma, sight line, stakes ----------
GY = 260.0
GROMA = empty("Groma", (0, GY, 0))
gparts = [cyl("GromaPole", 3.2, 230, "Z", (0, 0, 115), M_WOOD), cyl("GromaShoe", 4.5, 12, "Z", (0, 0, 6), M_IRON)]
gparts.append(box("GromaArm", -18, 0, -2, 2, 222, 226, M_WOOD))
CROSS = empty("GromaCross", (-18, 0, 226), GROMA)
for ang in (0, 90):
    o = box(f"GromaBar{ang}", -48, 48, -2.2, 2.2, -2.2, 2.2, M_WOOD); o.rotation_euler = (0, 0, math.radians(ang + 45)); par(o, CROSS)
    gparts.append(o)
PLUMBS = []
for k in range(4):
    a = math.radians(45 + 90 * k)
    hx, hy = 46 * math.cos(a), 46 * math.sin(a)
    pe = empty(f"PlumbPivot{k}", (hx, hy, 0), CROSS)
    s_ = cyl(f"PlumbString{k}", 0.35, 70, "Z", (0, 0, -35), M_STRING); par(s_, pe)
    w_ = cyl(f"PlumbWeight{k}", 3.0, 8, "Z", (0, 0, -74), M_IRON); par(w_, pe)
    PLUMBS.append(pe)
for o in gparts[:3]: par(o, GROMA)
t_g0 = cue("first")
bake_scale(GROMA, lambda t: (1, 1, max(0.001, ease((t - t_g0 + 0.1) / 0.6))))
for k, pe in enumerate(PLUMBS):
    bake_rot(pe, lambda t, k=k: (0.10 * math.sin(3.1 * t + k) * math.exp(-max(0.0, t - t_g0) * 0.25), 0.08 * math.cos(2.7 * t + 2 * k) * math.exp(-max(0.0, t - t_g0) * 0.25), 0))
windows(GROMA, [(T_BUILD, cue("crews"))])
SIGHT = box("SightLine", -0.6, 0.6, 0, 1, -0.6, 0.6, M_SIGHT); SIGHT.location = (0, GY, 212)
bake_scale(SIGHT, lambda t: (1, max(0.001, 26000.0 * ease((t - cue("straight")) / 1.4)), 1))
windows(SIGHT, [(cue("straight"), cue("crews"))])
STAKES = []
for k in range(8):
    yk = GY + 900 + k * 1400
    o = box(f"Stake{k}", -3, 3, yk - 3, yk + 3, 0, 120, M_WOOD)
    ts = cue("line") + 0.2 + 0.25 * k
    windows(o, [(ts, cue("crews"))]); bake(o, "scale", 2, [max(0.001, pop(t, ts)) for t in TS]); STAKES.append(o)

# ---------- rammer (pounds the gravel + sand) ----------
RAM = empty("Rammer", (70, 180, Z_NU))
par(cyl("RamFoot", 13, 7, "Z", (0, 0, 3.5), M_WOOD), RAM); par(cyl("RamShaft", 3.2, 120, "Z", (0, 0, 65), M_WOOD), RAM)
par(box("RamHandle", -28, 28, -2, 2, 112, 116, M_WOOD), RAM)
tp = cue("pounded")
def ram_z(t):
    z = Z_NU + 45.0
    for k in range(3):
        t0 = tp - 0.05 + 0.33 * k
        p = (t - t0) / 0.33
        if 0 <= p < 1: z = Z_NU + 45.0 * (abs(math.cos(math.pi * p)) ** 0.7)
    return z
bake_loc(RAM, lambda t: (70, 180, ram_z(t)))
windows(RAM, [(cue("then2"), cue("on"))])

# ---------- water beads ----------
def zigzag(x0, n=6, amp=14.0):
    pts = [(x0, BY, Z_ST + 4)]
    for k in range(1, n + 1):
        pts.append((x0 + amp * (1 if k % 2 else -1) * random.random(), BY, Z_ST - (Z_ST - Z_AG) * k / n))
    pts.append((x0 + 5, BY, Z_AG - 2))
    return pts
DRAIN = []
for x0 in (-150, -80, -10, 60, 130):
    DRAIN += beads2(f"DrainBead{x0}", zigzag(x0), 4, 2.6, M_WATER, [(cue("water2"), cue("above") + 0.3)], integ(lambda t: 26.0))
RUN = []
for s in (1, -1):
    pts = [(s * 8, BY, ztop(8) + 2.5), (s * 110, BY, ztop(110) + 2.5), (s * 200, BY, ztop(200) + 2.5), (s * 240, BY, Z_PV + 12), (s * 262, BY, Z_AG + 2),
           (s * 330, BY, 22), (s * 360, BY, 2), (s * (DX0 + 5), BY, -10), (s * (DX0 + 25), BY, -DD + 3), (s * 430, BY, -DD + 3)]
    RUN += beads2(f"RunBead{'R' if s > 0 else 'L'}", pts, 14, 3.0, M_WATER, [(cue("rain") - 0.2, cue("most"))], integ(lambda t: 120.0))
# crown arc (gold dashes over the surface)
arc_pts = [(x, BY - 1, ztop(x) + 9) for x in [-KX + 2 * KX * i / 30 for i in range(31)]]
ARC = poly_obj("CrownArc", arc_pts, 1.4, M_ARC)
glow(B_ARC, [(0, 0.0), (cue("crowned") - 0.05, 0.0), (cue("crowned") + 0.2, 6.0), (cue("most") - 0.1, 6.0), (cue("most"), 0.0)])
windows(ARC, [(cue("crowned") - 0.05, cue("most"))])

# ---------- modern street set (x = 6000) ----------
MX0 = 6000.0
MY1 = 1600.0
HS = 34.0; HX, HY = 40.0, 1.5 * 34.0                      # pothole centre (near the cut) and chunk size
box("ModClay", MX0 - 330, MX0 + 330, 0, MY1, -220, -32, M_CLAY)
M_BASEWET, V_BASEWET = wet_mat("ModernBaseWet", M_BASEMOD)
box("ModBaseA", MX0 - 330, MX0 + HX - 1.5 * HS - 20, 0, MY1, -32, -10, M_BASEMOD)
box("ModBaseB", MX0 + HX + 1.5 * HS + 20, MX0 + 330, 0, MY1, -32, -10, M_BASEMOD)
box("ModBaseC", MX0 + HX - 1.5 * HS - 20, MX0 + HX + 1.5 * HS + 20, HY + 1.5 * HS + 20, MY1, -32, -10, M_BASEMOD)
SOFT = box("ModBaseSoft", -1.5 * HS - 20, 1.5 * HS + 20, -HY, 1.5 * HS + 20, -32, -10, M_BASEWET); SOFT.location = (MX0 + HX, HY, 0)
keyval(V_BASEWET, [(0, 0.0), (cue("soaks"), 0.0), (cue("soft") + 0.4, 0.85)])
t_ph = cue("potholes")
bake_loc(SOFT, lambda t: (MX0 + HX, HY, -22.0 * ease((t - t_ph + 0.1) / 0.35)))
box("ModAsphA", MX0 - 330, MX0 + HX - 1.5 * HS, 0, MY1, -10, 0, M_ASPH)
box("ModAsphB", MX0 + HX + 1.5 * HS, MX0 + 330, 0, MY1, -10, 0, M_ASPH)
box("ModAsphC", MX0 + HX - 1.5 * HS, MX0 + HX + 1.5 * HS, HY + 1.5 * HS, MY1, -10, 0, M_ASPH)
CHUNKS = []
for i in range(3):
    for j in range(3):
        cx = MX0 + HX + (i - 1) * HS; cy = HY + (j - 1) * HS
        if cy - HS / 2 < 0: cy = HS / 2 + 0.5
        bm = rbox_bm(-HS / 2 + 1.2, HS / 2 - 1.2, -HS / 2 + 1.2, HS / 2 - 1.2, -5, 5, 1.0, 1)
        o = mesh_obj(f"Chunk{i}{j}", bm, M_ASPH); o.location = (cx, cy, -5.0); o.rotation_euler = (0, 0, random.uniform(-0.05, 0.05))
        CHUNKS.append(o)
box("ModKerbL", MX0 - 360, MX0 - 330, 0, MY1, -32, 14, concrete_mat("ModCurb", (0.62, 0.62, 0.60), 0.05)[0])
box("ModKerbR", MX0 + 330, MX0 + 360, 0, MY1, -32, 14, bpy.data.materials["ModCurb"])
box("ModVerge", MX0 - 1200, MX0 - 360, 0, MY1, -220, 0, M_SOIL); box("ModVerge2", MX0 + 360, MX0 + 1200, 0, MY1, -220, 0, M_SOIL)
strip("ModFloor", MX0 - 1200, MX0 + 1200, -3000, 0, -221, M_FLOOR)
strip("ModVergeTopL", MX0 - 1200, MX0 - 360, 0, MY1, 0.3, M_GRASS); strip("ModVergeTopR", MX0 + 360, MX0 + 1200, 0, MY1, 0.3, M_GRASS)
# crack lines (glow red on "cracks")
CRK = []
bm = bmesh.new()
for (a, b) in [((-50, 20), (-10, 75)), ((-10, 75), (35, 95)), ((35, 95), (80, 140)), ((-10, 75), (5, 130)), ((35, 95), (60, 55)), ((60, 55), (95, 40))]:
    add_seg(bm, (MX0 + HX - 40 + a[0], a[1], 0.4), (MX0 + HX - 40 + b[0], b[1], 0.4), 0.8, 6)
CRACK = mesh_obj("CrackLines", bm, M_CRACK)
glow(B_CRACK, [(0, 0.0), (cue("cracks") - 0.05, 0.0), (cue("cracks") + 0.15, 8.0), (t_ph, 8.0), (t_ph + 0.3, 0.0)])
windows(CRACK, [(cue("surface") - 0.1, t_ph + 0.35)])
SEEP = []
for k, x0 in enumerate((-30, 0, 30, 55)):
    pts = [(MX0 + HX + x0, BY, 4), (MX0 + HX + x0 + 4, BY, -6), (MX0 + HX + x0 - 6, BY, -14), (MX0 + HX + x0 + 8, BY, -24), (MX0 + HX + x0 - 3, BY, -31)]
    SEEP += beads2(f"SeepBead{k}", pts, 3, 2.4, M_WATER, [(cue("water") - 0.1, t_ph)], integ(lambda t: 14.0))
# ---------- rigid body: pothole chunks fall into the softened base ----------
fx.rigid(CHUNKS, [SOFT], mass=4.0, friction=0.8, bounce=0.05)
try: SOFT.rigid_body.kinematic = True
except Exception as e: print("[fx] kinematic", e)
# ---------- particles: rain (modern street + crown), dust (digging, rammer, pothole) ----------
EMITTERS = []
def plane(name, x0, x1, y0, y1, z):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]; bm.faces.new(vs)
    return mesh_obj(name, bm, None)
RAINM = plane("RainModern", MX0 - 400, MX0 + 400, -50, 1200, 600)
pm = fx.particles(RAINM, "rain", F(cue("every") - 0.8), F(cue("thats")), count=2500)
if pm: particle_mat(pm, M_RAINP, 0.6, -800.0, 24, 1.0)
EMITTERS.append(RAINM)
RAINR = plane("RainRoman", -500, 500, -50, 1500, 700)
pm = fx.particles(RAINR, "rain", F(cue("rain") - 0.9), F(cue("most") - 0.6), count=3000)
if pm: particle_mat(pm, M_RAINP, 0.6, -800.0, 24, 1.0)
EMITTERS.append(RAINR)
for nm, loc, t0, t1, n in (("DustDitchL", (-430, 200, -20), cue("dug"), cue("piled"), 300), ("DustDitchR", (430, 200, -20), cue("dug"), cue("piled"), 300),
                           ("DustRam", (70, 180, Z_NU + 2), cue("pounded") - 0.05, cue("hard") + 0.3, 250), ("DustPothole", (MX0 + HX, HY, -10), t_ph + 0.1, t_ph + 0.6, 200)):
    e = obj_from(nm, sphere_mesh(nm + "M", 14.0, 1), None, loc)
    pm = fx.particles(e, "dust", F(t0), F(t1), count=n)
    if pm: particle_mat(pm, M_DUSTP, 1.6, 50.0, 30, 0.3)
    EMITTERS.append(e)
print("[fx] fluid_domain not used: thin water reads better as beads than a sim (PLAN.md)")

# ---------- landscape: umbrella pines, cypress, rocks, dry grass (Geometry Nodes scatter) ----------
bm = bmesh.new()
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=22, radius2=14, depth=700)["verts"]: v.co.z += 350
r0 = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)["verts"]
for v in r0: v.co = Vector((v.co.x * 420, v.co.y * 420, v.co.z * 130 + 760))
for f in bm.faces: f.material_index = 0 if f.calc_center_median().z > 640 else 1
PINE = mesh_obj("UmbrellaPineInst", bm, [M_PINEN, M_TRUNK])
try: PINE.data.shade_smooth()
except Exception: pass
bm = bmesh.new()
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=110, radius2=0, depth=1300)["verts"]: v.co.z += 700
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=14, radius2=14, depth=60)["verts"]: v.co.z += 30
for f in bm.faces: f.material_index = 0 if f.calc_center_median().z > 70 else 1
CYP = mesh_obj("CypressInst", bm, [M_CYP, M_TRUNK])
ROCKI = obj_from("RockInst", sphere_mesh("RockMesh", 30.0, 1), M_ROCK)
bm = bmesh.new()
for k in range(7):
    a = 2 * math.pi * k / 7
    add_seg(bm, (0, 0, 0), (12 * math.cos(a), 12 * math.sin(a), 40), 1.4, 4)
TUFT = mesh_obj("GrassTuftInst", bm, M_GRASS)
for s in (1, -1):
    bed = strip(f"PineBed{s}", s * 900 if s > 0 else -2600, s * 2600 if s > 0 else -900, 0, LEN + 4000, 0.5, M_GROUND)
    fx.scatter(bed, PINE if s > 0 else CYP, density=0.0000016, scale_min=0.7, scale_max=1.3, seed=3 + s)
    bed2 = strip(f"FarBed{s}", 12000 if s > 0 else -12000, 20000 if s > 0 else -2600, 6000 if s > 0 else 0, 60000, 0.4, M_GROUND)   # right side starts past the modern-street set
    fx.scatter(bed2, PINE if s < 0 else CYP, density=0.0000003, scale_min=0.6, scale_max=1.4, seed=8 + s)
    tb = strip(f"TuftBed{s}", s * DX1 if s > 0 else -XB, s * XB if s > 0 else -DX1, 0, LEN, 0.5, M_GROUND)
    fx.scatter(tb, TUFT, density=0.00025, scale_min=0.5, scale_max=1.5, seed=11 + s)
    rb = strip(f"RockBed{s}", s * 600 if s > 0 else -4000, s * 4000 if s > 0 else -600, 0, LEN, 0.45, M_GROUND)
    fx.scatter(rb, ROCKI, density=0.000004, scale_min=0.3, scale_max=1.6, seed=21 + s)

# ================= lights + world =================
fx.hdri("sunset", strength=2.2, rotation_deg=160.0, show_background=False)
def sky_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    u = MATH(nt, "MULTIPLY", MATH(nt, "ADD", sep.outputs["Z"], 0.0), 1.0 / 40000.0, clamp=True)
    ramp = N.new("ShaderNodeValToRGB"); L.new(u, ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (1.0, 0.62, 0.32, 1); ramp.color_ramp.elements[1].color = (0.20, 0.36, 0.70, 1)
    e = ramp.color_ramp.elements.new(0.12); e.color = (1.0, 0.80, 0.55, 1)
    e = ramp.color_ramp.elements.new(0.45); e.color = (0.50, 0.62, 0.85, 1)
    em = N.new("ShaderNodeEmission"); L.new(ramp.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    L.new(em.outputs[0], out.inputs["Surface"]); return m
SKY = box("SkyBackdrop", -200000, 200000, 100000, 100010, -3000, 120000, sky_mat("GoldenSky"))
try: SKY.visible_shadow = False; SKY.visible_diffuse = False; SKY.visible_glossy = False
except Exception: pass
# distant low hills
M_HILL, _ = noise_mat("DistantHills", (0.32, 0.30, 0.22), (0.25, 0.27, 0.18), 0.0003, rough=0.9)
for k in range(9):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * random.uniform(12000, 22000), v.co.y * 6000, max(-0.2, v.co.z) * random.uniform(2500, 5500)))
    o = mesh_obj(f"Hill{k}", bm, M_HILL); o.location = (-70000 + k * 17500 + random.uniform(-4000, 4000), 75000 + random.uniform(-6000, 6000), 0)
fx.glare(threshold=1.2, strength=0.35, size=6)
LS = float(arg("--light", "1.0"))
sun_d = bpy.data.lights.new("GoldenSun", "SUN"); sun_d.energy = 2.6 * LS; sun_d.color = (1.0, 0.80, 0.58); sun_d.angle = math.radians(1.5)
SUN = bpy.data.objects.new("GoldenSun", sun_d); scene.collection.objects.link(SUN); SUN.rotation_euler = (math.radians(74), 0, math.radians(-38))
area("SectionFill", (0, -1400, 300), 1400, 1.2e6 * LS, (1.0, 0.93, 0.85), (0, 0, 40))
area("ModernFill", (MX0, -900, 260), 900, 2.0e5 * LS, (0.95, 0.97, 1.0), (MX0, 0, -40))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 400000
SEC = ((0, -760, 150), (0, 0, 55), 26)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-55, 260, 168), (40, 2600, 115), 24),                                          # hook: low over the worn paving
    (cue("secret") - 0.2, (-40, 900, 185), (30, 3200, 115), 24),
    (cue("layers") + 0.1, (-560, -1150, 330), (0, 0, 40), 26),                            # swing to the cut face, front drops
    (cue("every") - 0.01, (-430, -900, 260), (0, 0, 40), 26),
    (cue("every"), (MX0 - 300, -520, 150), (MX0 + 40, 90, -20), 30, "cut"),             # modern street: water
    (cue("thats"), (MX0 - 190, -330, 95), (MX0 + 40, 60, -22), 32),
    (cue("potholes") + 0.9, (MX0 - 170, -300, 85), (MX0 + 40, 60, -25), 32),
    (cue("first"), (-250, -230, 175), (60, GY, 150), 26, "cut"),                          # bare land, groma
    (cue("straight") - 0.01, (-210, -180, 190), (0, GY, 160), 26),
    (cue("straight"), (-160, -130, 235), (0, 2600, 170), 26),                             # the sight line shoots out
    (cue("crews") - 0.01, (-120, -60, 250), (0, 3200, 160), 26),
    (cue("crews"), (0, -1500, 210), (0, 0, 30), 20, "cut"),                             # ditches + agger
    (cue("then"), (0, -1150, 200), (0, 0, 20), 22),
    (cue("bottom") - 0.01, (0, -720, 150), (0, 0, 50), 28),
    (cue("bottom"), (-70, -430, 120), (-40, 60, 55), 30, "cut"),                          # big stones
    (cue("above"), (40, -440, 130), (20, 60, 75), 30),
    (cue("then2"), (110, -470, 190), (40, 80, 100), 30, "cut"),                           # gravel + sand, rammer
    (cue("on"), (-300, -360, 360), (0, 300, 110), 26, "cut"),                             # basalt blocks drop
    (cue("puzzle") + 0.2, (-240, -300, 300), (0, 280, 115), 26),
    (cue("and"), (-330, -560, 300), (0, 120, 50), 24, "cut"),                                                            # crown, rain, ditches
    (cue("most") - 0.01, (-240, -640, 260), (0, 120, 45), 24),
    (cue("most"), (-180, -500, 700), (0, 4500, 0), 24, "cut"),                          # myth-bust, high wide
    (cue("on2") - 0.01, (-140, -200, 640), (0, 5000, 0), 24),
    (cue("on2"), (95, 420, 150), (75, 2400, 126), 30, "cut"),                             # Appian Way grooves
    (cue("would") - 0.01, (95, 1350, 148), (75, 3400, 126), 30),
    (cue("would"), (-150, -200, 300), (0, 3200, 110), 26, "cut"),                         # CTA pull-out
    (DUR, (-260, -900, 480), (0, 3200, 110), 26),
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
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("WaterBead", "SightLine", "CrackGlow", "CrownArc", "RainDrop"):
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

if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred (--no-rigid-bake)")
else: fx.bake_rigid(max(1, F(cue("potholes")) - 15), min(FRAMES, F(cue("first")) + 5))

# ================= export cues, events and projected anchors for the typography =================
AP = {"groma": (-18, GY, 226), "pole": (0, GY, 120), "ditchL": (-430, 0, -30), "ditchR": (430, 0, -30), "agger": (300, 0, 25),
      "statumen": (-120, 0, 55), "rudus": (90, 0, 81), "nucleus": (-60, 0, 101), "paving": (60, 0, 130), "kerb": (225, 0, 130),
      "crown": (0, 0, ztop(0) + 10), "drain": (0, 0, 50), "runoffL": (-330, 0, 20), "runoffR": (330, 0, 20),
      "stoneT": (0, TL * 5.5, 132), "gravelT": (0, TL * 3.5, 128), "grooves": (GX, 1800, 132), "grooveL": (-GX, 1800, 132),
      "crack": (MX0 + HX, 90, 0), "pothole": (MX0 + HX, HY, -10), "base": (MX0 - 150, 0, -21), "asphalt": (MX0 - 150, 0, -5),
      "road": (0, 2000, 130), "section": (0, 0, 60)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "front_drop": RR(cue("layers"), cue("layers") + 0.85),
          "layer_flash": [round(cue("layers") + 0.25 * k - 0.25, 3) for k in range(5)], "rain_modern": RR(cue("every") - 0.8, cue("thats")),
          "seep": RR(cue("water"), t_ph), "soft": round(cue("soft"), 3), "cracks": round(cue("cracks"), 3), "pothole": round(t_ph, 3),
          "groma_up": round(t_g0, 3), "sight_line": RR(cue("straight"), cue("straight") + 1.4),
          "stakes": [round(cue("line") + 0.2 + 0.25 * k, 3) for k in range(8)], "dig": RR(cue("dug"), cue("ditches") + 0.6),
          "agger_rise": RR(cue("piled"), cue("agger") + 0.3), "kerbs": round(cue("then") + 0.45, 3),
          "stones": sorted(set(round(td + 0.4, 2) for _, td in STONES))[::6], "drain": RR(cue("water2"), cue("above") + 0.3),
          "rudus": RR(cue("above"), cue("lime") + 0.2), "nucleus": RR(cue("finer"), cue("sand") + 0.3),
          "ram": [round(tp - 0.05 + 0.33 * k + 0.165, 3) for k in range(3)], "blocks": [round(td + 0.35, 3) for _, td in NEWB][::5],
          "crown_arc": round(cue("crowned"), 3), "rain_roman": RR(cue("rain") - 0.9, cue("most") - 0.6), "runoff": RR(cue("rain") - 0.2, cue("most")),
          "gravel_swap": [round(t_most + 0.55 + 0.12 * (k % 25) + 0.3, 3) for k in range(NT) if not paved(k) and k < 26],
          "stone_back": round(t_on2, 3), "cta": round(cue("would"), 3)}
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
