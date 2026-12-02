# NEVER let snow sit on the edge of your roof (3d-65): "Never let snow sit on the edge of your roof. That's where an ice dam grows."
# Roof eave of a house cut open at y = 0 (camera at -y), winter night, outside at x < 0. Heat leaks through ceiling gaps into the attic and
# warms the deck -> snow over the attic melts -> water runs down to the overhang (cold, over nothing warm) and refreezes: the ice dam grows,
# icicles -> meltwater pools behind it, creeps under the shingles, into the attic insulation and down the wall + ceiling (stains) ->
# hammer chipping wrecks the shingles (rigid shards) -> roof rake from the ground pulls the lower snow off -> real fix: seal the gaps + add
# insulation, the deck stays cold, the snow stays put. Illustrative, 1 unit = 1 cm. Generic parts, no brand, no text, no people, no animals.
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
CUES = [("never","Never"),("snow","snow"),("edge","edge"),("roof","roof."),("thats","That's"),("ice","ice"),("dam","dam"),("grows","grows,"),("push","push"),("water","water"),
  ("walls","walls."),("heres","Here's"),("heat","Heat"),("house","house"),("leaks","leaks"),("attic","attic,"),("gaps","gaps"),("ceiling","ceiling."),("warms","warms"),
  ("roof2","roof"),("below","below,"),("snow2","snow"),("top","top"),("melt","melt,"),("freezing","freezing"),("outside","outside."),
  ("water2","water"),("runs","runs"),("edge2","edge."),("but","But"),("edge3","edge"),("hangs","hangs"),("wall","wall,"),("nothing","nothing"),("warm","warm,"),("cold","cold"),
  ("air","air."),("water3","water"),("freezes","freezes"),("layer","layer"),("ridge","ridge"),("ice2","ice."),("thats2","That's"),("dam2","dam,"),("keeps","keeps"),
  ("growing","growing"),("melting","melting."),("now","Now"),("meltwater","meltwater"),("cant","can't"),("pools","pools"),("behind","behind"),("shingles","shingles"),
  ("shed","shed"),("hold","hold"),("so","So"),("creeps","creeps"),("underneath","underneath"),("attic2","attic,"),("soaks","soaks"),("insulation","insulation,"),
  ("drips","drips"),("walls2","walls"),("ceilings","ceilings."),("chipping","Chipping"),("hammer","hammer"),("wrecks","wrecks"),("shingles2","shingles."),("pinch","pinch,"),
  ("pull","pull"),("lower","lower"),("rake","rake,"),("ground","ground."),("but2","But"),("real","real"),("fix","fix"),("inside","inside"),("seal","seal"),("leaks2","leaks"),
  ("add","add"),("insulation2","insulation,"),("stays","stays"),("cold2","cold"),("cant2","can't"),("below2","below."),("do","Do"),("icicles","icicles"),("winter","winter?"),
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
M_DECK, DECKW = mask_x_mat("RoofDeck", (0.55, 0.42, 0.26), ORANGE, 15.0, "DeckWarm")
M_SHING, _ = mask_x_mat("Shingles", (0.18, 0.17, 0.16), ORANGE, 1e9, "ShingleGlow", rough=0.8, tex=shingle_tex)
M_RAFT, _ = concrete_mat("Rafter", (0.62, 0.46, 0.27), 0.25)
M_SNOW, B_SNOW = mat("Snow", (0.90, 0.93, 1.0), rough=0.55, emit_rgb=(0.85, 0.90, 1.0)); B_SNOW.inputs["Emission Strength"].default_value = 0.22
M_ICE, B_ICE = mat("Ice", (0.45, 0.80, 1.0), rough=0.1, emit_rgb=(0.35, 0.80, 1.0)); B_ICE.inputs["Emission Strength"].default_value = 0.8
try: B_ICE.inputs["Transmission Weight"].default_value = 0.4
except Exception: pass
M_POOL, B_POOL = mat("PoolWater", (0.10, 0.40, 0.55), rough=0.05, emit_rgb=CYAN); B_POOL.inputs["Emission Strength"].default_value = 0.6
M_INS, INSW = stain_mat("AtticInsulation", (0.92, 0.62, 0.64), 40.0, 285.0, "InsWet")
M_CAV, _ = mat("WallInsulation", (0.88, 0.58, 0.60), rough=0.95)
M_DRYI, STAINW = stain_mat("WallDrywall", (0.84, 0.82, 0.78), 14.0, 225.0, "WallStain")
M_CEIL, STAINC = stain_mat("Ceiling", (0.86, 0.85, 0.82), 45.0, 262.0, "CeilStain")
M_SIDING, _ = mat("Siding", (0.45, 0.30, 0.22), rough=0.5)
M_SHEA, _ = concrete_mat("Sheathing", (0.48, 0.36, 0.22), 0.6)
M_STUD, _ = concrete_mat("Stud", (0.62, 0.45, 0.26), 0.25)
M_FLOOR, _ = concrete_mat("Floor", (0.45, 0.30, 0.17), 0.03)
M_ROOMW, _ = mat("RoomWall", (0.80, 0.76, 0.68), rough=0.6)
M_SOFA, _ = mat("Sofa", (0.28, 0.38, 0.30), rough=0.8)
M_PINE, _ = mat("Pine", (0.05, 0.16, 0.08), rough=0.8)
M_TRUNK, _ = mat("Trunk", (0.22, 0.14, 0.08), rough=0.8)
M_STEEL, _ = mat("Steel", (0.72, 0.73, 0.75), rough=0.25, metallic=1.0)
M_HWOOD, _ = mat("HammerWood", (0.55, 0.36, 0.18), rough=0.5)
M_ALU, _ = mat("Aluminium", (0.80, 0.82, 0.85), rough=0.3, metallic=1.0)
M_GAP, _ = mat("Gap", (0.02, 0.02, 0.02), rough=0.9)
M_SEALG, B_SEALG = emit_mat("SealGlow", GREEN, 0.0)
M_WARMB, _ = emit_mat("WarmAirBead", ORANGE, 3.0)
M_DROP, _ = emit_mat("MeltBead", CYAN, 2.5)
M_SNOWP, _ = emit_mat("SnowFlake", (0.9, 0.95, 1.0), 1.0)
M_LAMP, _ = emit_mat("Lamp", (1.0, 0.8, 0.5), 6.0)

# ================= the set =================
A = math.radians(30.0)                        # roof pitch
O = Vector((-60.0, 0.0, 262.0))               # eave tip (bottom of the deck at the fascia); outside is x < 0
U = Vector((math.cos(A), 0, math.sin(A))); VN = Vector((-math.sin(A), 0, math.cos(A)))
def RP(u, v, y=0.0): return O + U * u + VN * v + Vector((0, y, 0))
UL = 760.0                                    # slope length to the ridge
ROOF = empty("RoofFrame"); ROOF.location = O; ROOF.rotation_euler = (0, -A, 0)
def rbox_l(name, u0, u1, y0, y1, v0, v1, m_):
    """box in roof-local coords (x = u up the slope, y, z = v normal)."""
    o = box(name, u0, u1, y0, y1, v0, v1, m_); par(o, ROOF); return o
rbox_l("Fascia", -2.5, 0, 0, 900, -14, 4.5, M_RAFT)
rbox_l("Rafter", 0, UL, 25, 31, -14, 0, M_RAFT)
rbox_l("Deck", 0, UL, 0, 900, 0, 2, M_DECK)
rbox_l("ShingleLayer", 0, UL, 0, 900, 2, 4.5, M_SHING)
box("Soffit", -60, 0, 0, 900, 246, 250, M_RAFT)
# wall (outside at x < 0): siding, sheathing, cavity insulation, drywall; top plate
box("WallSiding", 0, 2, 0, 900, 0, 250, M_SIDING); box("WallSheath", 2, 4, 0, 900, 0, 258, M_SHEA)
box("WallCavity", 5, 12, 6, 900, 0, 255, M_CAV); box("WallStudBack", 4, 13, 40, 44, 0, 255, M_STUD)
box("WallDrywall", 13, 15, 0, 900, 0, 262, M_DRYI); box("TopPlate", 0, 15, 0, 900, 255, 262, M_STUD)
# ceiling with two leaky gaps (light / pipe openings), room below, attic insulation above
GAPS = (150.0, 380.0)
bm = bmesh.new(); xs = [15.0] + [g for c in GAPS for g in (c - 4, c + 4)] + [800.0]
for x0, x1 in zip(xs[0::2], xs[1::2]): add_box(bm, x0, x1, 0, 900, 262, 270)
mesh_obj("Ceiling", bm, M_CEIL)
for c in GAPS: box(f"CeilGap{c:.0f}", c - 4, c + 4, 0.5, 900, 262, 270, M_GAP)
SEALS = [box(f"Seal{c:.0f}", c - 6, c + 6, -0.5, 60, 268, 272, M_SEALG) for c in GAPS]
for o in SEALS: windows(o, [(C["seal"], DUR + 1)])
glow(B_SEALG, [(0, 0.0), (C["seal"], 0.0), (C["seal"] + 0.2, 3.0), (C["leaks2"] + 0.8, 3.0), (C["add"] + 0.5, 0.8)])
INS = box("AtticInsulation", 30, 800, 0, 900, 0, 1, M_INS); bake_loc(INS, lambda t: (0, 0, 270))
INS2 = box("AtticInsulationAdded", 75, 800, 0, 900, 0, 1, M_INS)
bake_scale(INS, lambda t: (1, 1, 22.0)); bake_loc(INS2, lambda t: (0, 0, 292)); bake_scale(INS2, lambda t: (1, 1, max(0.01, 24.0 * ease((t - C["add"]) / 0.8))))
windows(INS2, [(C["add"], DUR + 1)])
box("RoomFloor", 15, 900, 0, 900, -6, 0, M_FLOOR); box("RoomBack", 15, 900, 700, 720, 0, 262, M_ROOMW)
rbox("Sofa", 300, 560, 520, 660, 0, 80, 12, M_SOFA, seg=2)
full_cyl("LampPole", 2, 620, 600, 0, 150, M_STEEL); full_cyl("LampShade", 16, 620, 600, 150, 175, M_LAMP)
# outside ground + trees
box("GroundSnow", -3000, 0, 0, 3000, -2, 6, M_SNOW)
box("Earth", -3000, 900, 0, 3000, -700, -2, concrete_mat("Earth", (0.20, 0.14, 0.09), 0.01)[0])
box("Foundation", 0, 15, 0, 900, -120, 0, concrete_mat("FoundationC", (0.5, 0.5, 0.5), 0.05)[0])
bm = bmesh.new()
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=110, radius2=0, depth=480)["verts"]: v.co.z += 290
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=14, radius2=14, depth=60)["verts"]: v.co.z += 30
for f in bm.faces: f.material_index = 0 if f.calc_center_median().z > 55 else 1
PINE = mesh_obj("PineInst", bm, [M_PINE, M_TRUNK])
TREEBED = box("TreeBed", -3000, -300, 900, 3000, 6, 6.2, M_SNOW)
fx.scatter(TREEBED, PINE, density=0.0000015, scale_min=0.7, scale_max=1.5, seed=6)
LUMPI = obj_from("SnowLumpInst", sphere_mesh("SnowLumpMesh", 12.0, 1), M_SNOW)
GS2 = box("GroundSnowTop", -3000, -100, 60, 3000, 6, 6.5, M_SNOW)
fx.scatter(GS2, LUMPI, density=0.000005, scale_min=0.4, scale_max=1.6, seed=2)
# ---------- snow on the roof: segments along the slope (melt over the warm attic, stay at the cold eave, raked off the lower roof) ----------
NSEG, SEGL = 20, UL / 20
U_WALL = (15.0 - O.x) / math.cos(A)           # u above the inside face of the wall (~87)
RAKE_U = 200.0
def seg_h(k, t):
    uc = (k + 0.5) * SEGL; warm = uc > U_WALL + 10
    if t < C["heres"]: return 8.0 if warm else 28.0
    if t < C["but2"]:
        if warm: return 28.0 - 20.0 * ease((t - (C["melt"] - 0.3)) / (C["edge2"] + 1.0 - C["melt"]))
        return 28.0
    return 28.0
def seg_du(k, t):
    uc = (k + 0.5) * SEGL
    if uc < RAKE_U and C["pull"] <= t < C["but2"]: return -280.0 * ease((t - C["pull"] - 0.15 * (RAKE_U - uc) / RAKE_U) / 1.3)
    return 0.0
SNOWS = []
for k in range(NSEG):
    o = rbox_l(f"RoofSnow{k}", 0, SEGL + 0.4, 0, 900, 0, 1, M_SNOW)
    bake_loc(o, lambda t, k=k: (k * SEGL + seg_du(k, t), 0, 4.5 - (max(0.0, -seg_du(k, t) - (k + 0.5) * SEGL) * 0.9)))
    bake_scale(o, lambda t, k=k: (1, 1, seg_h(k, t))); SNOWS.append(o)
    if (k + 0.5) * SEGL < RAKE_U: windows(o, [(0, C["ground"] + 0.6), (C["but2"], DUR + 1)])
# ---------- ice dam at the eave, pooled water behind it, icicles ----------
def dam_g(t):
    if t < C["heres"]: return 1.0
    if t < C["but2"]: return 0.01 + 0.7 * ease((t - C["freezes"]) / (C["ice2"] - C["freezes"])) + 0.3 * ease((t - C["keeps"]) / (C["melting"] + 0.4 - C["keeps"]))
    return 0.01
bm = bmesh.new(); prof = [(2, 0), (78, 0), (78, 24), (48, 36), (16, 30), (2, 18)]
a_ = [bm.verts.new((u, 0, v)) for u, v in prof]; b_ = [bm.verts.new((u, 900, v)) for u, v in prof]
bm.faces.new(a_); bm.faces.new(list(reversed(b_)))
for i in range(len(prof)): j = (i + 1) % len(prof); bm.faces.new([a_[i], a_[j], b_[j], b_[i]])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
DAM = mesh_obj("IceDam", bm, M_ICE); par(DAM, ROOF)
bake_loc(DAM, lambda t: (0, 0, 4.5)); bake_scale(DAM, lambda t: (1, 1, max(0.01, dam_g(t))))
windows(DAM, [(0, C["heres"]), (C["freezes"] - 0.05, C["but2"])])
def pool_w(t):
    if t < C["heres"]: return 1.0
    if t < C["but2"]: return ease((t - C["pools"]) / (C["hold"] - C["pools"]))
    return 0.0
POOL = rbox_l("PoolWater", 78, 190, 0, 900, 0, 1, M_POOL)
bake_loc(POOL, lambda t: (0, 0, 4.5)); bake_scale(POOL, lambda t: (1, 1, max(0.01, 20.0 * pool_w(t))))
windows(POOL, [(0, C["heres"]), (C["pools"] - 0.05, C["but2"])])
ICICLES = []
for k, (y, L0) in enumerate(((8, 38), (55, 26), (110, 44), (170, 30), (240, 36))):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=3.2, radius2=0.2, depth=1.0)
    for v in bm.verts: v.co.z -= 0.5
    o = mesh_obj(f"Icicle{k}", bm, M_ICE); o.location = (-61.5, y, 255); ICICLES.append(o)
    bake_scale(o, lambda t, L0=L0: (1, 1, max(0.01, L0 * (1.0 if t < C["heres"] else ease((t - C["freezes"]) / (C["melting"] - C["freezes"]))))))
    windows(o, [(0, C["heres"]), (C["freezes"], C["but2"]), (C["do"], DUR + 1)])
    if k == 0: pass
# CTA wide keeps the icicles (the question is about icicles)
for o in ICICLES: bake_scale(o, lambda t, L0=o.location.y: (1, 1, 1)) if False else None
# ---------- beads: warm air up through the gaps, melt water down the roof, creeping under the shingles, drips into the attic + the wall ----------
WARMB = []
for k, c in enumerate(GAPS):
    for j in range(3):
        u_t = (c - O.x) / math.cos(A) + 40 * (j - 1)
        top = RP(u_t, -16, -1.0)
        WARMB += beads2(f"WarmUp{k}{j}", [(c + 30 * (j - 1), -1.0, 150), (c, -1.0, 250), (c, -1.0, 275), (c + 15 * (j - 1), -1.0, 300), tuple(top)], 3, 2.6, M_WARMB,
                        [(0, C["heres"]), (C["heat"] - 0.2, C["seal"] + 0.3)], integ(lambda t: 70.0))
MELTB = beads2("MeltRun", [tuple(RP(520, 6, -1.0)), tuple(RP(300, 6, -1.0)), tuple(RP(90, 6, -1.0))], 10, 2.2, M_DROP,
               [(C["water2"] - 0.1, C["freezes"] + 1.0), (C["keeps"], C["now"])], integ(lambda t: 120.0))
CREEP = beads2("Creep", [tuple(RP(150, 3.2, -1.0)), tuple(RP(110, 3.2, -1.0)), tuple(RP(95, 3.2, -1.0))], 6, 1.6, M_DROP,
               [(0, C["heres"]), (C["creeps"] - 0.1, C["chipping"])], integ(lambda t: 40.0), smooth=False)
p0 = RP(100, -1, -1.0)
ATTICD = beads2("AtticDrip", [tuple(p0), (p0.x, -1.0, 293)], 3, 1.8, M_DROP, [(0, C["heres"]), (C["attic2"] - 0.1, C["chipping"])], integ(lambda t: 90.0), smooth=False)
WALLD = beads2("WallDrip", [(9, -1.0, 254), (9, -1.0, 180), (10, -1.0, 90)], 5, 1.8, M_DROP, [(0, C["heres"]), (C["drips"] - 0.1, C["chipping"])], integ(lambda t: 80.0), smooth=False)
keyval(INSW, hard([(0, 30.0)] + step(C["heres"], 30.0, 0.0) + [(C["soaks"] - 0.1, 0.0), (C["insulation"] + 0.6, 40.0)] + step(C["but2"], 40.0, 0.0)))
keyval(STAINW, hard([(0, 35.0)] + step(C["heres"], 35.0, 0.0) + [(C["walls2"] - 0.2, 0.0), (C["chipping"], 45.0)] + step(C["but2"], 45.0, 0.0)))
keyval(STAINC, hard([(0, 25.0)] + step(C["heres"], 25.0, 0.0) + [(C["ceilings"] - 0.2, 0.0), (C["chipping"] - 0.2, 30.0)] + step(C["but2"], 30.0, 0.0)))
keyval(DECKW, hard([(0, 0.6)] + step(C["heres"], 0.6, 0.0) + [(C["warms"] - 0.1, 0.0), (C["below"] + 0.3, 0.9), (C["but2"], 0.9), (C["seal"], 0.9), (C["stays"], 0.0)]))
# ---------- the wrong fix: a hammer chips the dam (no hands), shingle + ice shards fall (rigid body) ----------
HPIV = empty("HammerPivot"); HPIV.location = (-160, -12, 300)
par(box("HammerHandle", 0, 70, -1.5, 1.5, -1.5, 1.5, M_HWOOD), HPIV)
par(box("HammerHead", 62, 76, -3.5, 3.5, -8, 8, M_STEEL), HPIV)
def ham_rot(t):
    a0 = C["chipping"]; r = -math.radians(55)
    for hit in (a0 + 0.35, a0 + 1.05, a0 + 1.75):
        if hit - 0.35 <= t < hit + 0.35: return r * (1 - ease((t - (hit - 0.35)) / 0.35)) if t < hit else r * ease((t - hit) / 0.35)
    return r
bake_rot(HPIV, lambda t: (0, ham_rot(t), math.radians(-8)))
windows(HPIV, [(C["chipping"] - 0.1, C["pinch"])])
random.seed(21)
SHARDS = []
for k in range(10):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * random.uniform(3, 7), v.co.y * random.uniform(2, 4), v.co.z * random.uniform(1, 3)))
    p = RP(random.uniform(10, 70), random.uniform(5, 30), random.uniform(2, 20))
    o = mesh_obj(f"Shard{k}", bm, M_SHING if k % 2 else M_ICE); o.location = p; SHARDS.append(o)
for o in SHARDS: windows_r(o, [(C["wrecks"], C["pinch"] + 0.4)])
fx.rigid(SHARDS, passive=[bpy.data.objects["GroundSnow"]], mass=0.2, friction=0.8, bounce=0.2)
try:
    for o in SHARDS:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(C["wrecks"]))
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(C["wrecks"]) + 1)
    scene.rigidbody_world.substeps_per_frame = 10
except Exception as e: print("kinematic keys skipped", e)
# ---------- the stopgap: a roof rake from the ground pulls the lower snow off ----------
RAKE = empty("Rake")
par(box("RakeBlade", -3, 3, 0, 60, -2, 14, M_ALU), RAKE)
def rake_head(t):
    u = RAKE_U - (RAKE_U + 40) * ease((t - C["pull"]) / 1.3)
    return RP(u, 34.0, 20.0)
bake_loc(RAKE, lambda t: tuple(rake_head(t))); bake_rot(RAKE, lambda t: (0, -A, 0))
windows(RAKE, [(C["pinch"], C["but2"])])
POLE = box("RakePole", 0, 1, -1.5, 1.5, -1.5, 1.5, M_ALU)
GROUNDP = Vector((-420, 30, 120))
def pole_xf(t):
    h = rake_head(t) + Vector((0, 10, 0)); d = h - GROUNDP; return d
bake_loc(POLE, lambda t: tuple(GROUNDP)); bake_scale(POLE, lambda t: (pole_xf(t).length, 1, 1))
bake_rot(POLE, lambda t: (0, -math.atan2(pole_xf(t).z, pole_xf(t).x), 0))
windows(POLE, [(C["pinch"], C["but2"])])
# ---------- particles: falling snow outside; snow puff when the rake drops the snow ----------
EMITTERS = []
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
for v in bm.verts: v.co = Vector((v.co.x * 1500 - 600, v.co.y * 700 + 500, 1200))
SNOWE = mesh_obj("SnowEmitter", bm, None)
pm = fx.particles(SNOWE, "rain", 1, FRAMES, count=4000)
if pm:
    particle_mat(pm, M_SNOWP, 2.0, -90.0, 320, 0.04)
    try: pm.particle_system.settings.frame_start = -300
    except Exception: pass
EMITTERS.append(SNOWE)
PUFFE = obj_from("PuffEmitter", sphere_mesh("PuffMesh", 12.0, 1), None, (-90, 20, 240))
pm = fx.particles(PUFFE, "dust", F(C["lower"]), F(C["ground"] + 0.5), count=500)
if pm: particle_mat(pm, M_SNOWP, 1.6, 60.0, 30, 0.6)
EMITTERS.append(PUFFE)
# Mantaflow: meltwater pooling behind the dam (one short shot, laptop bake only)
FL_DOM = box("PoolDomain", -20, 120, 0, 60, 280, 380, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("PoolInflow", sphere_mesh("PoolInMesh", 4.0), None, tuple(RP(185, 16, 20)))
fx.fluid_domain(FL_DOM, FL_IN, eff=[DAM, bpy.data.objects["ShingleLayer"]], res=48, start=F(C["pools"] - 0.1), end=F(C["pools"] + 3.0), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try:
        mw, _, _ = water_sec("PoolSimWater"); FL_DOM.data.materials.append(mw); windows(FL_DOM, [(C["pools"] - 0.1, C["pools"] + 3.0)])
    except Exception as e: print("fluid material skipped", e)

# ================= lights + world =================
fx.hdri("night", strength=0.35, rotation_deg=60.0, show_background=False)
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
area("MoonKey", (-1500, -1800, 1600), 1200, 3.0e6 * LS, (0.75, 0.82, 1.0), (0, 0, 280))
area("SectionFill", (100, -900, 300), 900, 6.0e5 * LS, (0.95, 0.96, 1.0), (100, 0, 280))
area("RoomWarm", (350, 200, 240), 400, 2.5e5 * LS, (1.0, 0.75, 0.45), (350, 200, 0))
area("AtticFill", (300, -300, 330), 400, 6.0e4 * LS, (1.0, 0.85, 0.65), (300, 0, 320))
area("EaveFill", (-40, -260, 330), 200, 2.5e4 * LS, (0.9, 0.95, 1.0), (-20, 0, 300))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 40000
EAVE = ((-15, -270, 335), (-5, 0, 312), 30)
INTER = ((300, -680, 230), (300, 0, 230), 26)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-280, -640, 300), (40, 0, 270), 26),                                     # hook: the damage, snow falling, icicles
    (C["thats"] - 0.2, (-120, -420, 320), (0, 0, 300), 28),
    (C["heres"], *INTER, "cut"),                                                    # heat leaks into the attic through gaps
    (C["warms"], (300, -400, 335), (300, 0, 340), 28, "cut"),                       # warms the roof from below
    (C["snow2"], (240, -440, 540), (300, 0, 440), 28, "cut"),                       # the snow on top melts
    (C["water2"], (150, -400, 440), (170, 0, 380), 28),
    (C["but"], (-30, -430, 300), (-20, 0, 285), 28, "cut"),                         # the edge hangs out over nothing warm
    (C["water3"], *EAVE, "cut"),                                                    # freezes, layer after layer: the dam
    (C["melting"], (-10, -255, 340), (0, 0, 316), 30),
    (C["now"], (45, -270, 350), (45, 0, 330), 30, "cut"),                           # pools behind the ice
    (C["so"], (60, -290, 305), (60, 0, 298), 30, "cut"),                            # under the shingles, into the attic
    (C["drips"], (70, -340, 210), (25, 0, 225), 28, "cut"),                         # down inside the walls and ceilings
    (C["chipping"], (-260, -420, 330), (-50, 0, 310), 28, "cut"),                   # the hammer (wrong fix)
    (C["pinch"], (-520, -950, 260), (-160, 0, 220), 26, "cut"),                     # roof rake from the ground
    (C["but2"], *INTER, "cut"),                                                     # the real fix: seal + insulate
    (C["stays"], (-120, -950, 470), (160, 0, 360), 26, "cut"),                      # the roof stays cold, snow stays put
    (C["do"], (-520, -1150, 360), (80, 0, 280), 26, "cut"),                         # CTA
    (DUR, (-620, -1300, 390), (80, 0, 290), 26),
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
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("WarmAirBead", "MeltBead", "SnowFlake", "SealGlow"):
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
else: fx.bake_rigid(max(1, F(C["wrecks"]) - 10), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================

# ================= export cues, events and projected anchors for the typography =================
AP = {"dam": tuple(RP(40, 30, -1)), "pool": tuple(RP(130, 18, -1)), "eave": (-40, 0, 262), "attic": (260, 0, 330), "gap": (GAPS[0], 0, 266), "deck": tuple(RP(300, -8, -1)),
      "snowtop": tuple(RP(300, 30, -1)), "shingle": tuple(RP(120, 3.5, -1)), "insul": (60, 0, 285), "wallstain": (14, 0, 215), "ceilstain": (45, 0, 262),
      "icicle": (-61.5, 0, 235), "rake": (-300, 0, 160), "hammer": (-110, 0, 310), "wall": (8, 0, 120), "seal": (GAPS[1], 0, 272), "roof": tuple(RP(380, 30, -1))}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
a0 = C["chipping"]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "warm_air": RR(C["heat"] - 0.2, C["seal"] + 0.3), "melt": RR(C["melt"] - 0.3, C["edge2"] + 1.0),
          "run": RR(C["water2"] - 0.1, C["freezes"] + 1.0), "freeze": RR(C["freezes"], C["ice2"]), "grow": RR(C["keeps"], C["melting"] + 0.4), "pool": RR(C["pools"], C["hold"]),
          "creep": RR(C["creeps"] - 0.1, C["chipping"]), "attic_drip": RR(C["attic2"] - 0.1, C["chipping"]), "wall_drip": RR(C["drips"] - 0.1, C["chipping"]),
          "hammer_hits": [round(a0 + d, 3) for d in (0.35, 1.05, 1.75)], "shards": round(C["wrecks"], 3), "rake": RR(C["pull"], C["pull"] + 1.3), "puff": round(C["lower"], 3),
          "seal": round(C["seal"], 3), "insulate": RR(C["add"], C["add"] + 0.8)}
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
