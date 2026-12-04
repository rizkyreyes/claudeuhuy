# Why your outdoor faucet's valve is a foot inside your wall (3d-53): "The valve on a frost-free outdoor faucet isn't behind the handle.
# It sits inside your house, as much as a foot behind the wall." One fixed side cutaway at y = 0 (camera at -y): snowy yard (x < -22) |
# house wall (siding, sheathing, insulation, drywall) | heated room (x > -3). The frost-free sillcock lies across the wall, cut in half along
# its axis, sloped slightly down to the outside: handle -> rod -> tube -> washer + seat in the warm room. Old-style bib for comparison
# (water up to the outside wall freezes, +9 %, splits) -> shutoff indoors, tube drains -> hose left on: water stays, freezes, splits inside
# the wall -> spring: opened, sprays into the wall -> unscrew the hose (rigid drop). Illustrative, 1 unit = 1 cm. Generic parts, no brand,
# no text, no people, no animals.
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
CUES = [("the","The"),("valve","valve"),("frostfree","frost-free"),("faucet","faucet"),("isnt","isn't"),("behind","behind"),("handle","handle."),("it","It"),
  ("sits","sits"),("inside","inside"),("house","house,"),("much","much"),("foot","foot"),("behind2","behind"),("wall","wall."),("and","And"),("garden","garden"),
  ("hose","hose"),("burst","burst."),("an","An"),("oldstyle","old-style"),("spigot","spigot"),("shuts","shuts"),("outside","outside"),("wall2","wall."),("so","So"),
  ("winter","winter,"),("water","water"),("coldest","coldest"),("house2","house."),("when","When"),("freezes","freezes,"),("ice","ice"),("nine","nine"),
  ("percent","percent"),("room","room,"),("pipe","pipe"),("splits","splits."),("the2","The"),("frostfree2","frost-free"),("moves","moves"),("shutoff","shutoff"),
  ("indoors","indoors."),("handle2","handle"),("turns","turns"),("long","long"),("rod","rod."),("rod2","rod"),("runs","runs"),("tube","tube"),("rubber","rubber"),
  ("washer","washer"),("seat","seat"),("heated","heated"),("house3","house."),("turn","Turn"),("handle3","handle,"),("washer2","washer"),("presses","presses"),
  ("seat2","seat,"),("stops","stops"),("warm","warm."),("everything","Everything"),("empty","empty"),("tube2","tube."),("its","It's"),("installed","installed"),
  ("slight","slight"),("downward","downward"),("slope","slope"),("outside2","outside,"),("left","left"),("tube3","tube"),("runs2","runs"),("spout","spout."),
  ("now","Now"),("screw","screw"),("hose2","hose"),("leave","leave"),("hose3","hose"),("blocks","blocks"),("cant","can't"),("drain","drain."),("stays","stays"),
  ("freezes2","freezes,"),("splits2","splits"),("because","because"),("split","split"),("inside2","inside"),("wall3","wall,"),("often","often"),("spring","spring,"),
  ("open","open"),("faucet2","faucet"),("sprays","sprays"),("wall4","wall"),("instead","instead"),("spout2","spout."),("so2","So"),("before","before"),
  ("freeze","freeze,"),("unscrew","unscrew"),("hose4","hose."),("is","Is"),("garden2","garden"),("hooked","hooked"),("outside3","outside?"),("tell","Tell"),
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
CL = coll("Set")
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
def lap_mat(name, rgb, rows=0.09):
    """lap siding: horizontal boards (light / shadow bands along z)."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"; w.wave_profile = "SAW"
    w.inputs["Scale"].default_value = rows; L.new(geo.outputs["Position"], w.inputs["Vector"])
    L.new(mix_rgb(nt, w.outputs["Fac"], tuple(c * 0.72 for c in rgb), rgb), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    return m, b
def fluffy_mat(name, rgb, scale=0.6):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 8.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(mix_rgb(nt, nz.outputs["Fac"], tuple(c * 0.78 for c in rgb), rgb), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9; b.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    return m, b
M_SIDING, _ = lap_mat("Siding", (0.62, 0.70, 0.76))
M_SHEATH, _ = fluffy_mat("Sheathing", (0.72, 0.56, 0.34), 0.9)
M_INSUL, B_INSUL = fluffy_mat("Insulation", (0.96, 0.62, 0.62), 0.35)
M_DRY, _ = mat("Drywall", (0.93, 0.91, 0.87), rough=0.7)
M_PAINT, _ = mat("RoomPaint", (0.86, 0.72, 0.55), rough=0.7)
M_FLOOR, _ = fluffy_mat("WoodFloor", (0.48, 0.30, 0.17), 0.08)
M_CONC, _ = concrete_mat("Foundation", (0.55, 0.55, 0.53), 0.06)
M_SOIL, _ = concrete_mat("Soil", (0.20, 0.14, 0.09), 0.02)
M_SNOW, B_SNOW = mat("Snow", (0.90, 0.93, 0.98), rough=0.55, emit_rgb=(0.80, 0.88, 1.0)); B_SNOW.inputs["Emission Strength"].default_value = 0.08
M_GRASS, _ = fluffy_mat("SpringGrass", (0.20, 0.42, 0.12), 0.4)
M_PINE, _ = mat("Pine", (0.07, 0.20, 0.10), rough=0.8)
M_TRUNK, _ = mat("Trunk", (0.22, 0.14, 0.08), rough=0.8)
M_BRASS, B_BRASS = mat("Brass", (0.95, 0.68, 0.30), rough=0.32, metallic=0.8, emit_rgb=GOLD)
M_TUBE, B_TUBE = mat("BrassTube", (0.92, 0.66, 0.32), rough=0.35, metallic=0.75, emit_rgb=RED)
M_SEAT, B_SEAT = mat("Seat", (0.90, 0.62, 0.20), rough=0.2, metallic=1.0, emit_rgb=GOLD)
M_COPPER, _ = mat("Copper", (0.90, 0.48, 0.30), rough=0.3, metallic=0.8)
M_ROD, B_ROD = mat("Rod", (0.80, 0.82, 0.85), rough=0.3, metallic=0.8, emit_rgb=CYAN)
M_RUBBER, B_RUBBER = mat("Washer", (0.04, 0.04, 0.04), rough=0.6, emit_rgb=GOLD)
M_HANDLE, _ = mat("HandleRed", (0.55, 0.08, 0.06), rough=0.35, metallic=0.4)
M_HOSE, _ = mat("Hose", (0.10, 0.42, 0.14), rough=0.35)
M_WATER, B_WATER, _ = water_sec("Water")
M_SECB, B_SECB = mat("BrassCut", (1.0, 0.80, 0.45), rough=0.4, emit_rgb=(1.0, 0.80, 0.45)); B_SECB.inputs["Emission Strength"].default_value = 0.12
M_SECC, B_SECC = mat("CopperCut", (1.0, 0.62, 0.42), rough=0.4, emit_rgb=(1.0, 0.62, 0.42)); B_SECC.inputs["Emission Strength"].default_value = 0.12
M_ICE, B_ICE = mat("Ice", (0.82, 0.93, 1.0), rough=0.15, emit_rgb=(0.75, 0.92, 1.0))
M_CRACK, B_CRACK = emit_mat("Crack", RED, 6.0)
M_GOLDL, _ = emit_mat("GoldLine", GOLD, 4.0)
M_WHITEL, _ = emit_mat("WhiteLine", (0.9, 0.95, 1.0), 1.5)
M_REDR, B_REDR = emit_mat("RedRing", RED, 5.0)
M_WARMH, B_WARMH = emit_mat("HeaterGlow", (1.0, 0.45, 0.15), 2.0)
M_SNOWP, _ = mat("SnowFlake", (0.95, 0.97, 1.0), rough=0.5, emit_rgb=(0.9, 0.95, 1.0))
bsdf_of(M_SNOWP).inputs["Emission Strength"].default_value = 0.6
M_DROP, _ = mat("Drop", (0.55, 0.85, 1.0), rough=0.05, emit_rgb=CYAN); bsdf_of(M_DROP).inputs["Emission Strength"].default_value = 1.5
M_EMPTY, EM_EMPTY, MX_EMPTY = ghost_mat("EmptyTubeGhost", CYAN, 0.0)
M_WET, EM_WET, MX_WET = ghost_mat("WetStain", (0.05, 0.12, 0.25), 0.0)

# ================= the set (x < -22 outside, wall -22..-3, room x > -3) =================
WX0, WX1 = -22.0, -3.0          # outside face of the siding, inside face of the drywall
ZFLOOR = 20.0
SLOPE = math.radians(4.0)       # "slight" (no angle said in the VO); slightly exaggerated to read on screen
ORIG = Vector((WX0, 0, 60))
RS = Matrix.Rotation(-SLOPE, 3, "Y")
def SCW(lx, ly=0.0, lz=0.0): return ORIG + RS @ Vector((lx, ly, lz))
# outside ground: soil + snow (winter) / grass (spring)
box("Soil", -3000, WX0, 0, 3000, -120, 0, M_SOIL)
SNOWG = box("GroundSnow", -3000, WX0, 0, 3000, 0, 5, M_SNOW)
GRASSG = box("GroundGrass", -3000, WX0, 0, 3000, 0, 1.5, M_GRASS)
box("Foundation", WX0 + 1.5, 120, 0, 600, -120, ZFLOOR - 8, M_CONC)
# the wall (runs along y, cut at y = 0)
WALL = []
WALL.append(box("Siding", WX0, WX0 + 1.6, 0, 600, ZFLOOR - 10, 320, M_SIDING))
WALL.append(box("Sheathing", WX0 + 1.6, WX0 + 2.8, 0, 600, ZFLOOR - 10, 320, M_SHEATH))
WALL.append(box("Insulation", WX0 + 2.8, WX1 - 1.3, 0, 600, ZFLOOR - 4, 316, M_INSUL))
WALL.append(box("Drywall", WX1 - 1.3, WX1, 0, 600, ZFLOOR, 320, M_DRY))
box("SillPlate", WX0 + 2.8, WX1 - 1.3, 0, 600, ZFLOOR - 8, ZFLOOR - 4, M_SHEATH)
box("TopPlate", WX0 + 2.8, WX1 - 1.3, 0, 600, 316, 320, M_SHEATH)
for k, y in enumerate((40, 80, 120, 160, 200, 240, 280, 320, 360, 400, 440, 480, 520, 560)):
    box(f"Stud{k}", WX0 + 2.8, WX1 - 1.3, y, y + 4, ZFLOOR - 4, 316, M_SHEATH)
# the room
box("Floor", WX1, 420, 0, 600, ZFLOOR - 8, ZFLOOR, M_FLOOR)
box("RoomBack", WX1, 420, 600, 606, ZFLOOR, 320, M_PAINT)
box("Baseboard", WX1, WX1 + 1.2, 0, 600, ZFLOOR, ZFLOOR + 8, M_DRY)
HEAT = box("BaseboardHeater", 60, 160, 560, 598, ZFLOOR + 4, ZFLOOR + 24, M_WARMH)
# wall holes (sloped for the frost-free tube, level for the old-style pipe), keyed per set
HOLE_FF = cyl("HoleFF", 2.3, 40, "X", (0, 0, 0), None); HOLE_FF.location = SCW(10); HOLE_FF.rotation_euler = (0, -SLOPE, 0)
HOLE_OLD = cyl("HoleOld", 1.25, 40, "X", (WX0 + 10, 0, 60), None)
for h in (HOLE_FF, HOLE_OLD): h.hide_render = True; h.display_type = "WIRE"
HOLE_MODS = []
for w in WALL:
    HOLE_MODS.append((boolean(w, HOLE_FF, "HoleFF"), boolean(w, HOLE_OLD, "HoleOld")))

# ================= the frost-free sillcock (SC frame: +x = into the house, rises at SLOPE) =================
SC = empty("Sillcock"); SC.location = ORIG; SC.rotation_euler = (0, -SLOPE, 0)
SCAX = par(empty("SillcockAxis"), SC); SCAX.rotation_euler = (0, math.radians(90), 0)     # revolve frame: local z = SC +x
TUBE_L, R_IN, R_OUT = 30.0, 1.6, 2.0
FF = []
FF.append(par(revolve("Tube", tube_prof(R_IN, R_OUT, 0.0, TUBE_L), M_TUBE, ang=HALF, sec_mat=M_SECB), SCAX))
FF.append(par(revolve("Head", [(R_IN, -7.0), (3.2, -7.0), (3.2, 0.0), (R_IN, 0.0)], M_BRASS, ang=HALF, sec_mat=M_SECB), SCAX))
FF.append(par(revolve("SeatRing", [(0.7, 29.3), (R_IN, 29.3), (R_IN, 30.0), (0.7, 30.0)], M_SEAT, ang=HALF, sec_mat=M_SECB), SCAX))
FF.append(par(revolve("ValveBody", [(2.4, 29.0), (3.1, 29.0), (3.1, 36.0), (0.95, 36.0), (0.95, 35.3), (2.4, 35.3)], M_BRASS, ang=HALF, sec_mat=M_SECB), SCAX))
FF.append(par(revolve("InletPipe", tube_prof(0.75, 0.95, 36.0, 42.0), M_COPPER, ang=HALF, sec_mat=M_SECC), SCAX))
FF.append(par(box("Flange", 0.0, 0.8, 0, 5.0, -5.0, 5.0, M_BRASS), SC))
FF.append(par(half_cyl("Spout", 1.4, -3.5, 0, 0, -8.0, -1.5, M_BRASS), SC))
FF.append(par(half_cyl("SpoutThread", 1.6, -3.5, 0, 0, -8.0, -6.0, M_BRASS), SC))
FF.append(par(half_cyl("BreakerCap", 1.6, -3.5, 0, 0, 2.0, 5.0, M_BRASS), SC))
# supply pipe: from the inlet end, elbow down to the floor (world coords), cut in half
p_in = SCW(42.0)
SUP_PTS = chaikin([p_in, p_in + Vector((4, 0, 0)), Vector((p_in.x + 6, 0, p_in.z - 4)), Vector((p_in.x + 6, 0, ZFLOOR - 6))], 3)
FF.append(half_pipe("SupplyPipe", SUP_PTS, [0.95] * len(SUP_PTS), M_COPPER))
# handle (pivot outside) + rod + washer (pivot slides along x)
HP = par(empty("HandlePivot"), SC); HP.location = (-9.0, 0, 0)
hw = torus("HandleWheel", 3.4, 0.55, M_HANDLE, (0, 0, 0)); hw.rotation_euler = (0, math.radians(90), 0); par(hw, HP)
bm = bmesh.new(); add_box(bm, -0.5, 0.5, -3.2, 3.2, -0.5, 0.5); add_box(bm, -0.5, 0.5, -0.5, 0.5, -3.2, 3.2); add_cyl(bm, 1.0, 2.0, "X", (0.5, 0, 0))
hs = mesh_obj("HandleSpokes", bm, M_HANDLE); par(hs, HP)
FF += [hw, hs]
RP_ = par(empty("RodPivot"), SC)
ROD = par(cyl("Rod", 0.55, 37.0, "X", (-8.0 + 18.5, 0, 0), M_ROD, seg=16), RP_)
WASH = par(cyl("WasherDisc", 1.5, 1.2, "X", (28.7, 0, 0), M_RUBBER, seg=24), RP_)
SCREWH = par(cyl("WasherScrew", 0.35, 0.5, "X", (29.45, 0, 0), M_BRASS, seg=12), RP_)
FF += [ROD, WASH, SCREWH]
# water: supply side (always), tube column (drains toward the spout), ice version
WS = [par(revolve("WaterValve", [(0.0, 30.0), (2.35, 30.0), (2.35, 35.3), (0.72, 35.3), (0.72, 42.0), (0.0, 42.0)], M_WATER, ang=HALF, sec_mat=M_WATER), SCAX)]
bm = sweep_bm(SUP_PTS, [0.72] * len(SUP_PTS), 20, cap=True); cut_front(bm, 0.0)
WS.append(mesh_obj("WaterSupply", bm, M_WATER))
WTP = par(empty("WaterTubePivot"), SCAX); WTP.location = (0, 0, -4.0)
WT = par(revolve("WaterTube", [(0.0, 0.0), (1.55, 0.0), (1.55, 33.25), (0.0, 33.25)], M_WATER, ang=HALF, sec_mat=M_WATER), WTP)
WTS = par(half_cyl("WaterSpout", 1.2, -3.5, 0, 0, -7.8, -1.5, M_WATER), SC)
WI = par(revolve("IceTube", [(0.0, -3.0), (1.57, -3.0), (1.57, 29.25), (0.0, 29.25)], M_ICE, ang=HALF, sec_mat=M_ICE), SCAX)
WIS = par(half_cyl("IceSpout", 1.2, -3.5, 0, 0, -7.8, -1.5, M_ICE), SC)
EMPTYG = par(cyl("EmptyGhost", 1.5, 29.2, "X", (14.7, 0, 0), M_EMPTY, seg=20), SC)
# split inside the wall: on the back inner surface of the tube (visible through the cut)
CRACK = par(box("Split", 7.0, 15.0, 1.3, 2.1, -0.35, 0.35, M_CRACK), SC)
CRACK2 = par(box("SplitB", 9.0, 13.0, 1.3, 2.1, 0.2, 0.9, M_CRACK), SC)

# ---------- states ----------
T_BURST = C["burst"] - 0.1
FF_WIN = [(0, C["an"] - 0.05), (C["the2"] - 0.05, DUR)]
OLD_WIN = [(C["an"] - 0.05, C["the2"] - 0.05)]
for o in FF + WS: windows(o, FF_WIN)
for o in (EMPTYG,): windows(o, [(C["everything"] - 0.2, C["its"])])
ghost_keys(EM_EMPTY, MX_EMPTY, [(C["everything"] - 0.2, 0.0, CYAN), (C["empty"], 0.45, CYAN), (C["its"] - 0.3, 0.45, CYAN), (C["its"], 0.0, CYAN)])
for md_ff, md_old in HOLE_MODS:
    for t0, t1 in [(0, False), (C["an"] - 0.05, True), (C["the2"] - 0.05, False)]:
        key(md_ff, "show_render", F(t0), not t1, "CONSTANT"); key(md_ff, "show_viewport", F(t0), not t1, "CONSTANT")
        key(md_old, "show_render", F(t0), t1, "CONSTANT"); key(md_old, "show_viewport", F(t0), t1, "CONSTANT")
# valve: closed (seated, offset 0) / open (offset -1.6); handle 2 turns per stroke
T_CLOSE1 = (C["turn"], C["presses"] + 0.1); T_OPEN2 = (C["open"], C["faucet2"] + 0.5)
def valve_open(t):
    if t < C["the2"] - 0.05: return 0.0                         # hook + old-style: closed (winter)
    if t < T_CLOSE1[0]: return 1.0                              # B4: open, water through the tube
    if t < T_CLOSE1[1]: return 1.0 - ease((t - T_CLOSE1[0]) / (T_CLOSE1[1] - T_CLOSE1[0]))
    if t < T_OPEN2[0]: return 0.0
    if t < T_OPEN2[1]: return ease((t - T_OPEN2[0]) / (T_OPEN2[1] - T_OPEN2[0]))
    if t < C["so2"] - 0.05: return 1.0
    return 0.0
bake_loc(RP_, lambda t: (-1.6 * valve_open(t), 0, 0))
def handle_rot(t):
    a = -4 * math.pi * valve_open(t)
    if C["handle2"] <= t < C["rod"] + 0.6: a += -2 * math.pi * ease((t - C["handle2"]) / (C["rod"] + 0.6 - C["handle2"]))   # "turns a long metal rod"
    elif t >= C["rod"] + 0.6 and t < T_CLOSE1[0]: a += -2 * math.pi
    return a
bake_rot(HP, lambda t: (handle_rot(t), 0, 0)); bake_rot(RP_, lambda t: (handle_rot(t), 0, 0))
# water in the tube (column scale along its axis; origin at the spout end)
def wt_scale(t):
    a, b = C["presses"] + 0.2, C["stops"] + 1.0
    if a <= t < b + 0.5: return max(0.001, 1 - ease((t - a) / (b - a)))
    a, b = C["left"] + 0.1, C["spout"] + 0.5
    if C["left"] - 0.5 <= t < b + 0.5: return max(0.001, 1 - ease((t - a) / (b - a)))
    return 1.0
bake_scale(WTP, lambda t: (1, 1, wt_scale(t)))
WT_WIN = [(C["the2"] - 0.05, C["stops"] + 1.0), (C["left"] - 0.45, C["spout"] + 0.5), (C["blocks"] - 0.3, C["freezes2"]), (C["spring"], C["so2"] - 0.05)]
windows(WT, WT_WIN); windows(WTS, [(C["the2"] - 0.05, C["presses"] + 0.8), (C["left"] - 0.45, C["spout"] + 0.5), (C["blocks"] - 0.3, C["freezes2"]), (C["spring"], C["so2"] - 0.05)])
windows(WI, [(C["freezes2"], C["spring"])]); windows(WIS, [(C["freezes2"], C["spring"])])
glow(B_ICE, [(C["freezes2"], 3.0), (C["freezes2"] + 0.6, 0.4)])
CR_WIN = [(T_BURST, C["an"] - 0.05), (C["splits2"], C["so2"] - 0.05)]
windows(CRACK, CR_WIN); windows(CRACK2, CR_WIN)
glow(B_CRACK, [(T_BURST, 12.0), (T_BURST + 0.5, 5.0), (C["splits2"], 12.0), (C["splits2"] + 0.5, 5.0)])
# glows: tube red flash on the stake, rod cyan on "rod", washer + seat gold, water glow where it stops
glow(B_TUBE, [(0, 0.0)] + pulse(C["hose"], 2.5, hold=1.2) + pulse(C["splits2"] - 0.2, 1.5, hold=1.0))
glow(B_ROD, [(0, 0.0)] + pulse(C["rod"] - 0.1, 3.0, hold=1.4))
glow(B_RUBBER, [(0, 0.0)] + pulse(C["washer"], 4.0, hold=0.6) + pulse(C["presses"], 4.0, hold=0.8))
glow(B_SEAT, [(0, 1.5), (C["isnt"], 1.5), (C["sits"], 5.0), (C["wall"] + 0.5, 1.0)] + pulse(C["seat"], 5.0, base=1.0, hold=0.6) + pulse(C["seat2"], 6.0, base=1.0, hold=0.8))
glow(B_WATER, [(0, 0.2)] + pulse(C["stops"], 2.5, base=0.2, hold=1.0))
glow(B_WARMH, [(0, 2.0), (C["heated"], 2.0), (C["heated"] + 0.3, 8.0), (C["house3"] + 1.0, 8.0), (C["turn"], 2.0)])

# ================= the old-style spigot (B3) =================
OLD = []
OLD.append(half_pipe("OldPipe", [Vector((WX0 - 2, 0, 60)), Vector((p_in.x + 6, 0, 60))], [0.95, 0.95], M_COPPER))
OLD_PTS = chaikin([Vector((p_in.x, 0, 60)), Vector((p_in.x + 6, 0, 60)), Vector((p_in.x + 6, 0, 54)), Vector((p_in.x + 6, 0, ZFLOOR - 6))], 3)
OLD.append(half_pipe("OldSupply", OLD_PTS, [0.95] * len(OLD_PTS), M_COPPER))
ob = revolve("OldBibBody", [(0.75, 0.0), (2.6, 0.0), (2.9, 3.0), (2.6, 7.0), (0.75, 7.0)], M_BRASS, ang=HALF, sec_mat=M_SECB); ob.location = (WX0 - 1.5, 0, 60); ob.rotation_euler = (0, math.radians(-90), 0)
OLD.append(ob)
OLD.append(half_cyl("OldBibSpout", 1.4, WX0 - 7.5, 0, 0, 52.0, 58.0, M_BRASS))
OLD.append(full_cyl("OldBibStem", 0.6, WX0 - 5.0, 0, 62.0, 68.0, M_ROD))
OLD.append(box("OldBibHandle", WX0 - 9.0, WX0 - 1.0, -0.8, 0.8, 68.0, 69.5, M_HANDLE))
bm = sweep_bm([Vector((WX0 - 6.0, 0, 60)), Vector((p_in.x + 6, 0, 60))], [0.72, 0.72], 20, cap=True); cut_front(bm, 0.0)
OW = mesh_obj("OldWater", bm, M_WATER)
OI_P = empty("OldIcePivot", (0, 0, 60))
bm = sweep_bm([Vector((WX0 - 6.0, 0, 0)), Vector((p_in.x + 6, 0, 0))], [0.74, 0.74], 20, cap=True); cut_front(bm, 0.0)
OI = par(mesh_obj("OldIce", bm, M_ICE), OI_P)
OCR = box("OldSplit", WX0 + 6.0, WX0 + 13.0, 0.5, 1.0, 60.4, 61.1, M_CRACK)
for o in OLD + [OW]: windows(o, OLD_WIN)
windows(OI, [(C["freezes"], C["the2"] - 0.05)]); windows(OW, [(C["an"] - 0.05, C["freezes"] + 0.05)])
windows(OCR, [(C["splits"], C["the2"] - 0.05)])
bake_scale(OI_P, lambda t: (1, 1 + 0.10 * ease((t - C["nine"]) / 0.8), 1 + 0.10 * ease((t - C["nine"]) / 0.8)))
glow(B_ICE, [(C["freezes"], 3.0), (C["freezes"] + 0.6, 0.4)])

# ================= measure bar (hook), slope line + arrow (B6), red ring at the blocked spout (B7) =================
MB_P = empty("MeasurePivot", (WX0, 0, 50.0))
MB = par(box("MeasureBar", 0, SCW(29.6).x - WX0, -0.6, 0.6, -0.4, 0.4, M_GOLDL), MB_P)
for xx in (0.0, SCW(29.6).x - WX0):
    par(box(f"MeasureTick{int(xx)}", xx - 0.3, xx + 0.3, -0.6, 0.6, -2.2, 2.2, M_GOLDL), MB_P)
bake_scale(MB_P, lambda t: (max(0.001, ease((t - C["much"]) / 0.7)), 1, 1)); windows(MB_P, [(C["much"] - 0.05, C["and"] - 0.05)])
SL = par(box("SlopeLine", -6.0, 34.0, -0.5, 0.5, -3.0, -2.6, M_GOLDL), SC)
LEVEL = box("LevelLine", WX0 - 6.0, WX0 + 34.0, -0.5, 0.5, 60 - 3.2, 60 - 2.9, M_WHITEL)
bm = bmesh.new(); add_arrow(bm, (0, 0), (-1.0, -0.07), 12.0, 2.2, y=-1.0)
ARR = mesh_obj("SlopeArrow", bm, M_GOLDL); ARR.location = SCW(26.0, 0, 4.5); ARR.rotation_euler = (0, -SLOPE, 0)
for o in (SL, LEVEL, ARR): windows(o, [(C["slight"] - 0.05, C["now"] - 0.1)])
RING = torus("BlockRing", 2.6, 0.35, M_REDR, (0, 0, 0)); RING.location = SCW(-3.5, 0, -7.0)
windows(RING, [(C["blocks"] - 0.05, C["stays"] - 0.1)])

# ================= garden hose =================
sp = SCW(-3.5, 0, -8.0)
HT_PTS = chaikin([sp, sp + Vector((0, 0, -12)), Vector((sp.x - 1.5, 0, 18)), Vector((sp.x - 4, 0, 9))], 3)
HG_PTS = chaikin([Vector((sp.x - 4, 0, 9)), Vector((sp.x - 10, 0, 6.5)), Vector((-55, -4, 6.5)), Vector((-95, -18, 6.5)), Vector((-160, 15, 6.5)), Vector((-230, 110, 6.5)), Vector((-320, 260, 6.5))], 3)
def hose_bm(with_coupling=True):
    bm = sweep_bm(HT_PTS, [1.3] * len(HT_PTS), 20, cap=True)
    if with_coupling: add_cyl(bm, 1.9, 3.0, "Z", (sp.x, 0, sp.z - 1.2), 24)
    return bm
HOSE_P = empty("HosePivot")
HTOP = par(mesh_obj("HoseTop", hose_bm(), M_HOSE), HOSE_P)
HGND = mesh_obj("HoseGround", sweep_bm(HG_PTS, [1.3] * len(HG_PTS), 20, cap=True), M_HOSE)
try: HTOP.data.shade_smooth(); HGND.data.shade_smooth()
except Exception: pass
# coupling brass ring (separate material)
CPL = par(cyl("Coupling", 1.95, 2.6, "Z", (sp.x, 0, sp.z - 1.2), M_BRASS, seg=24), HOSE_P)
HOSE_ON = [(C["and"] - 0.05, C["an"] - 0.05), (C["screw"] - 0.05, C["unscrew"])]
windows(HTOP, HOSE_ON); windows(CPL, HOSE_ON)
windows(HGND, [(C["and"] - 0.05, C["an"] - 0.05), (C["screw"] - 0.05, DUR)])
bake_loc(HOSE_P, lambda t: (0, 0, -6.0 * (1 - ease((t - C["screw"]) / 0.7)) if C["screw"] - 0.1 <= t < C["screw"] + 0.8 else 0.0))
# rigid: the unscrewed hose end drops into the snow
bm = hose_bm(); HDROP = mesh_obj("HoseDrop", bm, M_HOSE)
fx.rigid([HDROP], passive=[SNOWG], mass=0.4, friction=0.8, bounce=0.15)
windows_r(HDROP, [(C["unscrew"], DUR)])
try:
    HDROP.rigid_body.kinematic = True; HDROP.rigid_body.keyframe_insert("kinematic", frame=F(C["unscrew"]) + 4)
    HDROP.rigid_body.kinematic = False; HDROP.rigid_body.keyframe_insert("kinematic", frame=F(C["unscrew"]) + 5)
    scene.rigidbody_world.substeps_per_frame = 10
except Exception as e: print("kinematic keys skipped", e)
bake_loc(HDROP, lambda t: (-2.5 * ease((t - C["unscrew"]) / 0.15), 0, 0))     # pulled off the spout, then falls (physics)

# ================= outside: trees + snow lumps (GN scatter), spring swap =================
bm = bmesh.new()
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=90, radius2=0, depth=380)["verts"]: v.co.z += 230
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=12, radius2=12, depth=50)["verts"]: v.co.z += 25
for f in bm.faces: f.material_index = 0 if f.calc_center_median().z > 45 else 1
PINE = mesh_obj("PineInst", bm, [M_PINE, M_TRUNK])
TREEBED = box("TreeBed", -3000, -250, 700, 3000, 5, 5.2, M_SNOW)
fx.scatter(TREEBED, PINE, density=0.0000016, scale_min=0.7, scale_max=1.5, seed=9)
LUMPI = obj_from("SnowLumpInst", sphere_mesh("SnowLumpMesh", 9.0, 1), M_SNOW)
GS2 = box("SnowLumpBed", -3000, -45, 40, 3000, 5, 5.3, M_SNOW)
fx.scatter(GS2, LUMPI, density=0.000006, scale_min=0.4, scale_max=1.5, seed=3)
SPRING = [(C["spring"], C["so2"] - 0.05)]
WINTER = [(0, C["spring"]), (C["so2"] - 0.05, DUR)]
for o in (SNOWG, GS2): windows_r(o, WINTER)
windows(GRASSG, SPRING)

# ================= particles: snow outside; drips at the spout; spray from the split =================
EMITTERS = []
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
for v in bm.verts: v.co = Vector((v.co.x * 300 - 330, v.co.y * 500 + 350, 330))
SNOWE = mesh_obj("SnowEmitter", bm, None)
pm = fx.particles(SNOWE, "rain", 1, FRAMES, count=3500)
if pm:
    particle_mat(pm, M_SNOWP, 0.7, -60.0, 260, 0.03)
    try: pm.particle_system.settings.frame_start = -260
    except Exception: pass
windows(SNOWE, WINTER); EMITTERS.append(SNOWE)
for k, (a, b) in enumerate([(C["presses"] + 0.2, C["stops"] + 1.0), (C["left"] + 0.1, C["spout"] + 0.6), (C["instead"] - 0.3, C["so2"] - 0.1)]):
    DE = obj_from(f"DripEmitter{k}", sphere_mesh(f"DripMesh{k}", 0.6, 1), None, tuple(SCW(-3.5, 0, -8.2)))
    pm = fx.particles(DE, "rain", F(a), F(b), count=60 if k < 2 else 40)
    if pm:
        particle_mat(pm, M_DROP, 0.35, -15.0, 25, 1.0)
    windows(DE, [(a - 0.05, b + 0.8)]); EMITTERS.append(DE)
SPE = obj_from("SprayEmitter", sphere_mesh("SprayMesh", 0.8, 1), None, tuple(SCW(11.0, -1.2, 0.8)))
pm = fx.particles(SPE, "rain", F(C["sprays"] - 0.1), F(C["so2"] - 0.1), count=700)
if pm:
    particle_mat(pm, M_DROP, 0.3, 45.0, 14, 0.6)
windows(SPE, [(C["sprays"] - 0.15, C["so2"] - 0.05)]); EMITTERS.append(SPE)
WET_P = empty("WetPivot", tuple(SCW(11.0, -0.12, 0.0)))
WET = par(obj_from("WetStain", sphere_mesh("WetMesh", 1.0, 2), M_WET), WET_P)
bake_scale(WET_P, lambda t: (2 + 6 * ease((t - C["sprays"]) / 2.0), 0.05, 2 + 11 * ease((t - C["sprays"]) / 2.0)))
windows(WET, [(C["sprays"] - 0.05, C["so2"] - 0.05)])
ghost_keys(EM_WET, MX_WET, [(C["sprays"] - 0.05, 0.0, (0.05, 0.12, 0.25)), (C["sprays"] + 0.8, 0.7, (0.03, 0.08, 0.18))])
# Mantaflow: water spraying into the wall cavity in spring (one short shot, laptop bake only)
FL_DOM = box("SprayDomain", WX0 + 2.9, WX1 - 1.4, -8, 2, 38, 76, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("SprayInflow", sphere_mesh("SprayInMesh", 0.9), None, tuple(SCW(11.0, -1.0, 1.2))); FL_IN.display_type = "WIRE"
fx.fluid_domain(FL_DOM, FL_IN, eff=[bpy.data.objects["Tube"]], res=48, start=F(C["sprays"] - 0.1), end=F(C["sprays"] + 2.4), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try:
        mw, _, _ = water_sec("SpraySimWater"); FL_DOM.data.materials.append(mw); windows(FL_DOM, [(C["sprays"] - 0.1, C["sprays"] + 2.4)])
    except Exception as e: print("fluid material skipped", e)

# ================= lights + world =================
fx.hdri("courtyard", strength=0.25, rotation_deg=200.0, show_background=False)       # light only: the bundled plate is never on screen
def sky_mat(name, low, mid, high):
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
    ramp.color_ramp.elements[0].color = (*low, 1); ramp.color_ramp.elements[1].color = (*high, 1)
    e = ramp.color_ramp.elements.new(0.22); e.color = (*mid, 1)
    em = N.new("ShaderNodeEmission"); L.new(ramp.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    L.new(em.outputs[0], out.inputs["Surface"]); return m
SKYW = box("SkyWinter", -14000, 16000, 9000, 9010, -6000, 9000, sky_mat("WinterDusk", (0.55, 0.62, 0.80), (0.30, 0.38, 0.60), (0.05, 0.08, 0.22)))
SKYS = box("SkySpring", -14000, 16000, 9020, 9030, -6000, 9000, sky_mat("SpringDay", (0.85, 0.90, 0.95), (0.55, 0.72, 0.92), (0.22, 0.42, 0.80)))
for s_ in (SKYW, SKYS):
    try: s_.visible_shadow = False; s_.visible_diffuse = False
    except Exception: pass
windows(SKYW, WINTER); windows(SKYS, SPRING)
fx.glare(threshold=1.3, strength=0.3, size=6)
LS = float(arg("--light", "1.0"))
_, KEY = area("ColdKey", (-1500, -1800, 1600), 1200, 2.4e6 * LS, (0.75, 0.84, 1.0), (0, 0, 60))
light_keys(KEY, [(0, 2.4e6 * LS), (C["spring"] - 0.05, 2.4e6 * LS), (C["spring"], 4.5e6 * LS), (C["so2"] - 0.1, 4.5e6 * LS), (C["so2"] - 0.05, 2.4e6 * LS)])
area("SectionFill", (-10, -700, 160), 700, 3.0e5 * LS, (0.95, 0.96, 1.0), (-10, 0, 60))
_, WARM = area("RoomWarm", (150, 250, 250), 300, 1.6e5 * LS, (1.0, 0.70, 0.40), (150, 250, 20))
light_keys(WARM, [(0, 1.6e5 * LS), (C["heated"], 1.6e5 * LS), (C["heated"] + 0.3, 3.2e5 * LS), (C["turn"], 3.2e5 * LS), (C["turn"] + 0.5, 1.6e5 * LS)])
area("PartsFill", (-10, -160, 110), 150, 9.0e4 * LS, (1.0, 0.97, 0.92), (-8, 0, 60))
area("OutsideCold", (-200, -150, 200), 250, 4.0e4 * LS, (0.70, 0.80, 1.0), (-60, 0, 20))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 40000
WIDE = ((-18, -135, 80), (-14, 0, 58), 26)
TUBEV = ((-8, -115, 76), (-7, 0, 61), 28)
SEATC = ((4, -44, 69), (5, 0, 62), 34)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-46, -66, 72), (-28, 0, 60), 30),                                            # hook: the handle outside, snow falling
    (C["isnt"], (-40, -62, 71), (-24, 0, 60), 30),
    (C["sits"], (0, -56, 72), (6, 0, 62), 32),                                          # follow the tube in to the seat
    (C["much"], (-10, -118, 80), (-8, 0, 60), 28),                                      # pull back: up to a foot
    (C["and"] - 0.25, (-11, -126, 81), (-9, 0, 60), 28),
    (C["and"], (-50, -170, 78), (-26, 0, 46), 26, "cut"),                              # hose on: it can still burst
    (C["an"] - 0.1, (-46, -150, 74), (-24, 0, 48), 26),
    (C["an"], (-36, -88, 74), (-20, 0, 60), 28, "cut"),                                 # old-style bib at the outside wall
    (C["so"], (-12, -135, 84), (-10, 0, 60), 26, "cut"),                                 # water sits in the coldest spot
    (C["when"], (-16, -62, 68), (-14, 0, 60), 32, "cut"),                               # freezes, +9 %, splits
    (C["splits"] + 0.6, (-15, -54, 67), (-13, 0, 60), 34),
    (C["the2"], TUBEV[0], TUBEV[1], 28, "cut"),                                         # frost-free: shutoff indoors
    (C["handle2"], (-46, -54, 68), (-30, 0, 59), 30, "cut"),                            # the handle turns the rod
    (C["rod2"], (-22, -58, 70), (-16, 0, 60), 32, "cut"),                               # the rod runs through the tube
    (C["washer"] - 0.1, (4, -50, 70), (6, 0, 62), 32),                                  # to the washer + seat
    (C["heated"], (25, -150, 96), (22, 0, 76), 26, "cut"),                              # the heated part of the house
    (C["turn"], *SEATC, "cut"),                                                         # turn: washer presses the seat
    (C["everything"], TUBEV[0], TUBEV[1], 28, "cut"),                                   # empty tube
    (C["its"], (-8, -100, 58), (-8, 0, 59), 30, "cut"),                                 # the slope, level eye height
    (C["left"], (-26, -64, 54), (-22, 0, 54), 30, "cut"),                               # water runs out of the spout
    (C["now"], (-58, -88, 58), (-32, 0, 40), 28, "cut"),                                # screw on a hose
    (C["blocks"], (-36, -46, 54), (-27, 0, 52), 34, "cut"),                             # it blocks the spout
    (C["stays"], TUBEV[0], TUBEV[1], 28, "cut"),                                        # stays, freezes, splits
    (C["splits2"], (-14, -60, 68), (-12, 0, 61), 32),
    (C["because"], (-13, -48, 66), (-12, 0, 61), 34, "cut"),                            # the split is inside your wall
    (C["spring"], (-16, -130, 82), (-12, 0, 58), 26, "cut"),                            # spring
    (C["open"], (-16, -66, 68), (-14, 0, 60), 30, "cut"),                               # opened: sprays into the wall
    (C["instead"], (-34, -52, 54), (-28, 0, 50), 32, "cut"),                            # not out of the spout
    (C["so2"], (-64, -110, 52), (-36, 0, 30), 28, "cut"),                               # unscrew the hose
    (C["is"], *WIDE, "cut"),                                                            # CTA
    (DUR, (-22, -175, 92), (-14, 0, 60), 26),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0, min(22.0, 0.12 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("GoldLine", "WhiteLine", "RedRing", "Crack", "EmptyGhost", "WetStain"):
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
else: fx.bake_rigid(max(1, F(C["unscrew"]) - 10), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
AP = {"handle": tuple(SCW(-9, 0, 3.6)), "valve": tuple(SCW(29.6, 0, 2.8)), "seat": tuple(SCW(29.6, 0, -1.4)), "washer": tuple(SCW(28.9, 0, 1.2)),
      "rod": tuple(SCW(14, 0, 0)), "tube": tuple(SCW(18, 0, 1.6)), "spout": tuple(SCW(-3.5, 0, -7.5)), "crack": tuple(SCW(11, 0, 1.5)),
      "room": (60, 0, 110), "wall": (-12, 0, 110), "hose": (-40, 0, 12), "oldbib": (WX0 - 5, 0, 64), "oldpipe": (-12, 0, 60), "outside": (-60, 0, 90)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "handle_turn": RR(C["handle2"], C["rod"] + 0.6), "close": RR(*T_CLOSE1), "open": RR(*T_OPEN2),
          "drain1": RR(C["presses"] + 0.2, C["stops"] + 1.0), "drain2": RR(C["left"] + 0.1, C["spout"] + 0.6), "freeze_old": round(C["freezes"], 3),
          "split_old": round(C["splits"], 3), "hook_crack": round(T_BURST, 3), "screw": RR(C["screw"], C["screw"] + 0.8), "freeze": round(C["freezes2"], 3),
          "split": round(C["splits2"], 3), "spray": RR(C["sprays"], C["so2"] - 0.1), "spring": RR(C["spring"], C["so2"] - 0.05), "hose_drop": round(C["unscrew"] + 0.15, 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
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
