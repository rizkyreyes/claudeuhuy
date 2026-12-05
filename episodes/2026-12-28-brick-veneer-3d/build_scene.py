# Why a brick house isn't held up by its brick (3d-102): "Most new brick houses are made of wood."
# A one-storey brick house on a lawn. Its front wall is a wood frame (studs 16 in o.c., OSB, house wrap) with ONE wythe of brick
# (NC courses, running bond, mortar per course) standing on a ledge of the foundation, a 1 in air gap behind it, corrugated metal
# ties nailed through the wrap into the studs with their other leg in a bed joint, flashing on the ledge, open head joints (weeps)
# in the first course. Hook: x-ray shows the wood inside; the brick steps forward like a coat; the whole brick face is pulled off
# and the house keeps standing; the frame carries the roof + floors; the brick goes back up on its ledge; what-if it tips (no ties);
# (T) one tie macro; all ties glow (x-ray); the 1 in gap at the cut end; (S) a cut brick soaks up rain like a sponge; drops run down
# the back of the brick; what-if it touched the wall (wet sheathing rots, seen from inside); water falls to the flashing and out a
# weep; weeps from outside; plugged weeps + mortar droppings (rigid) fill the gap, water rises behind the brick; CTA x-ray again.
# Generic parts, no brand, no text, no people. 1 unit = 1 m. Illustrative, not to scale where noted (stations S and T at x 60 / 70).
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
C = {}
_cnt = {}
for w in WORDS:                                  # every word is a cue: "wire", "wire2", ... (n-th occurrence), same names in timeline.json
    n = norm(w["text"]); _cnt[n] = _cnt.get(n, 0) + 1
    C[n if _cnt[n] == 1 else f"{n}{_cnt[n]}"] = round(VO + w["start"], 3)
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
scene.gravity = (0.0, 0.0, -9.81)                # 1 unit = 1 m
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

def colkeys(bsdf, keys):
    c_in = bsdf.inputs["Emission Color"]
    for t, rgb in keys:
        c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))

# ================= this episode: helpers =================
BLUE = (0.30, 0.68, 1.0)
GAS = (0.45, 1.0, 0.30)
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
def half_rev(name, prof, m_, sec=None, loc=(0, 0, 0), seg=72):
    """half lathe (y >= 0) with section faces (material 1)."""
    return revolve(name, prof, m_, ang=math.pi, seg=seg, loc=loc, sec_mat=sec)
def quarter_rev(name, prof, m_, a0, sec=None, seg=36):
    """quarter lathe from angle a0 to a0 + pi/2 (y >= 0), section faces on both ends."""
    bm = bmesh.new(); n = len(prof); rings = []
    for i in range(seg + 1):
        a = a0 + (math.pi / 2) * i / seg
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof])
    for i in range(seg):
        A, B_ = rings[i], rings[i + 1]
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new([A[k], A[k2], B_[k2], B_[k]])
    for R_ in (rings[0], rings[-1]): bm.faces.new(R_).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, [m_, sec or m_])
    try: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(50))
    except Exception: pass
    return o
def rrect(r0, r1, z0, z1, rad=0.6, n=3):
    """rounded rectangle profile (r, z) for lathes."""
    pts = []
    for cx, cz, a0 in ((r1 - rad, z0 + rad, -90), (r1 - rad, z1 - rad, 0), (r0 + rad, z1 - rad, 90), (r0 + rad, z0 + rad, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); pts.append((cx + rad * math.cos(a), cz + rad * math.sin(a)))
    return pts
def stain_mat(name, base_rgb, wet_rgb, rot_rgb, center, weights, wet_keys, rot_keys, noise_amp=4.0, grain=None):
    """base colour darkens where dist(world pos, center) (weighted per axis) + noise < W (keyed): wet, then rot."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry")
    sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = center
    L.new(geo.outputs["Position"], sub.inputs[0])
    mul = N.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = weights
    L.new(sub.outputs[0], mul.inputs[0])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(mul.outputs[0], ln.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.12; nz.inputs["Detail"].default_value = 6.0
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    d = MATH(nt, "ADD", ln.outputs["Value"], MATH(nt, "MULTIPLY", nz.outputs["Fac"], noise_amp))
    W = VALUE(nt, name + "W", wet_keys); R = VALUE(nt, name + "R", rot_keys)
    def soft(thr):
        mr = N.new("ShaderNodeMapRange"); L.new(MATH(nt, "SUBTRACT", d, thr), mr.inputs[0])
        mr.inputs[1].default_value = -2.5; mr.inputs[2].default_value = 0.0; mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0
        return mr.outputs[0]
    wet, rot = soft(W), soft(R)
    if grain:
        wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = grain[0]; wv.inputs["Scale"].default_value = grain[1]
        wv.inputs["Distortion"].default_value = 3.0; L.new(geo.outputs["Position"], wv.inputs["Vector"])
        base = mix_rgb(nt, wv.outputs["Fac"], tuple(c * 0.82 for c in base_rgb), base_rgb)
    else: base = base_rgb
    c1 = mix_rgb(nt, wet, base, wet_rgb); c2 = mix_rgb(nt, rot, c1, rot_rgb)
    L.new(c2, b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); L.new(rot, rr.inputs[0]); rr.inputs[3].default_value = 0.55; rr.inputs[4].default_value = 0.95
    L.new(rr.outputs[0], b.inputs["Roughness"])
    b.inputs["Emission Color"].default_value = (*GOLD, 1)
    return m, b
def clamp01(x): return max(0.0, min(1.0, x))
# ================= this episode =================
WARMW = (1.0, 0.80, 0.52)
COLS = {"red": (1.0, 0.10, 0.06), "green": (0.10, 0.95, 0.25), "blue": (0.15, 0.35, 1.0), "amber": (1.0, 0.55, 0.08), "white": (1.0, 0.86, 0.62)}
CORDER = ["red", "green", "amber", "blue", "white"]
prefs.keyframe_new_interpolation_type = "LINEAR"
def fn_keys(fn, step=1):
    """(t, v) keys only where the sampled value changes (linear between, exact steps)."""
    vals = [fn(t) for t in TS]; out = []
    for i, v in enumerate(vals):
        if i == 0 or i == len(vals) - 1 or abs(v - vals[i - 1]) > 1e-6 or abs(v - vals[i + 1]) > 1e-6: out.append((TS[i], v))
    return out
def glass_mat(name, tint=(0.97, 0.98, 1.0), rough=0.03):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*tint, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.45
    b.inputs["Emission Color"].default_value = (*WARMW, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b




# =====================================================================================================
# ================= circuit-breaker-3d: room + panel, giant breaker cutaway, outlet box =================
# =====================================================================================================
BX, OX = 3000.0, -3000.0                      # stations: breaker macro, outlet box macro (room at the origin)
ELEC = (1.0, 0.80, 0.22)                      # normal current (gold beads)
HOTW = (1.0, 0.93, 0.75)                      # short-circuit current (white-hot beads)
HEAT = (1.0, 0.32, 0.06)                      # heat glow
ARCC = (0.55, 0.80, 1.0)                      # arc (blue-white)
DEG = math.radians
def iv(t, a, b): return a <= t < b
def smooth_step(t, t0, d): return ease((t - t0) / d) if d > 0 else (1.0 if t >= t0 else 0.0)
# ---------- all material / light keys linear (Blender 5 auto-clamped Bezier overshoots between step keys) ----------
def linearize(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return
    act = ad.action
    try: fcs = act.fcurves
    except AttributeError:
        from bpy_extras import anim_utils
        fcs = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
def linearize_all():
    for m_ in bpy.data.materials:
        if m_.node_tree: linearize(m_.node_tree)
    for l_ in bpy.data.lights: linearize(l_)





# =====================================================================================================
# ================= brick-veneer-3d: brick house front = wood frame + one wythe of brick =================
# =====================================================================================================
def at(word, after=0.0):
    """time of the first occurrence of word starting after `after` (video time)."""
    for w in WORDS:
        t = round(VO + w["start"], 3)
        if t > after + 0.005 and norm(w["text"]) == norm(word): return t
    raise ValueError(f'cue "{word}" after {after} not found')
EMITTERS = []
GOLD = (0.98, 0.74, 0.27); CYAN = (0.30, 0.92, 1.0); RED = (1.0, 0.30, 0.24); BLUE = (0.30, 0.68, 1.0)
ORANGE = (1.0, 0.45, 0.12); WHITE = (1.0, 1.0, 1.0); WARMW = (1.0, 0.80, 0.52)
DEG = math.radians
# ---------- geometry (1 unit = 1 m; wall face plane y = 0, outside = -y, inside = +y) ----------
OC, SW, SD = 0.4064, 0.038, 0.089                   # studs 16 in on center, 2x4
HZ = 2.44                                           # 8 ft wall
HOUSE_X1, HOUSE_Y1 = 7.2, 6.0
Y_SH0 = -0.011                                      # OSB front face (back face y = 0)
Y_WR = -0.0118                                      # house wrap face
GAP = 0.0254                                        # 1 in air space
Y_BR1 = Y_WR - GAP                                  # brick back face
BD = 0.092                                          # brick depth (3 5/8 in actual = "three or four inches" nominal)
Y_BR0 = Y_BR1 - BD                                  # brick front face
ZL = -0.20                                          # top of the brick ledge on the foundation
MJ = 0.0097                                         # 3/8 in mortar joint
BH, BL = 0.057, 0.194                               # brick height + length (modular)
CH, BP = BH + MJ, BL + MJ                           # course height, brick pitch
NC = int((HZ + 0.03 - ZL) / CH)                     # courses up to the top plate
WIN = (4.0, 4.9, 0.88, 2.02)                        # window opening x0, x1, z0, z1
WEEPX = [BP - MJ / 2 + k * 3 * BP for k in range(12)]   # open head joints in course 0 (every third joint, ~24 in)
WEEPX = [x for x in WEEPX if x < HOUSE_X1 - 0.2 and not (WIN[0] - 0.1 < x < WIN[1] + 0.1)]
SX, TX = 60.0, 70.0                                 # macro stations: (S) sponge brick, (T) one tie
# ---------- times ----------
T_WOOD, T_COAT, T_ITSELF = at("wood"), at("coat"), at("itself")
T_PULL, T_STAND = at("pull"), at("standing")
T_BEHIND, T_FRAME, T_ROOF, T_FLOORS = at("behind"), at("frame"), at("roof"), at("floors")
T_REB = at("brick", T_FLOORS)
T_REBC = [T_REB - 0.15 + 0.032 * k for k in range(NC)]
T_THREE, T_LEDGE, T_FOUND = at("three"), at("ledge"), at("foundation")
T_SO, T_TIP, T_THIN, T_TIES = at("so", T_FOUND), at("tipping"), at("thin"), at("ties")
T_ONE, T_NAIL, T_STUD = at("one", T_TIES), at("nailed"), at("stud")
T_OTHER, T_BURY, T_MORTAR = at("other"), at("buried"), at("mortar")
T_HUND = at("hundreds"); T_BUT, T_NEVER = at("but", at("house", T_HUND)), at("never")
T_GAP, T_INCH, T_PURP = at("gap"), at("inch"), at("purpose")
T_BEC, T_SOAK, T_SPONGE = at("because"), at("soaks"), at("sponge")
T_STORM, T_RAIN, T_THRU = at("storm"), at("rain"), at("through", at("rain"))
T_RUNS, T_IF, T_TOUCHED = at("runs"), at("if"), at("touched")
T_SOAK2, T_ROT = at("soak", T_TOUCHED), at("rot")
T_INSTEAD, T_FALLS, T_BOTTOM = at("instead"), at("falls"), at("bottom")
T_FLASH, T_SENDS, T_HOLES, T_BASE = at("flashing"), at("sends"), at("holes"), at("base")
T_WEEP, T_THOSE, T_MISSING, T_EXIT = at("weep"), at("those"), at("missing"), at("exit")
T_PLUG, T_FILL, T_TRAP = at("plug"), at("fill"), at("trapped")
T_WATER2 = at("water", T_FILL)
T_IS = at("is", T_TRAP); T_WOOD2 = at("wood", T_IS); T_COAT2 = at("coat", T_IS); T_TELL = at("tell")
# ================= materials =================
def brick_mat(name):
    """per-brick colour variation (Random Per Island) + surface noise; X-ray via a transparency mix (keyed)."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry"); tc = N.new("ShaderNodeTexCoord")
    ramp = N.new("ShaderNodeValToRGB"); el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.12, 0.030, 0.018, 1); el[1].position, el[1].color = 1.0, (0.30, 0.085, 0.045, 1)
    e2 = el.new(0.55); e2.color = (0.20, 0.050, 0.028, 1)
    try: L.new(geo.outputs["Random Per Island"], ramp.inputs["Fac"])
    except Exception: pass
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 90.0; nz.inputs["Detail"].default_value = 10.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    col = mix_rgb(nt, MATH(nt, "MULTIPLY", nz.outputs["Fac"], 0.55), ramp.outputs["Color"], (0.09, 0.035, 0.02))
    L.new(col, b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); L.new(nz.outputs["Fac"], rr.inputs[0]); rr.inputs[3].default_value = 0.65; rr.inputs[4].default_value = 0.95
    L.new(rr.outputs[0], b.inputs["Roughness"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; L.new(nz.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Emission Color"].default_value = (*RED, 1); b.inputs["Emission Strength"].default_value = 0.0
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.0
    L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m, b, mx.inputs[0]
def keyx(sock, keys):
    for t, v in keys: sock.default_value = v; sock.keyframe_insert("default_value", frame=F(t))
def rot_mat(name, base_rgb, emit_rgb, keys_rot, keys_wet, zrange=(0.0, 2.44), flakes=False, grain_axis="X", grain_scale=2.0):
    """wood that gets wet (darker) and rots from the bottom up as keyed W / R go 0 -> 1."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 8.0
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = grain_axis; wv.inputs["Scale"].default_value = grain_scale
    wv.inputs["Distortion"].default_value = 4.0; L.new(geo.outputs["Position"], wv.inputs["Vector"])
    base = mix_rgb(nt, wv.outputs["Fac"], tuple(c * 0.80 for c in base_rgb), base_rgb)
    if flakes:
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 16.0
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 3.5)
        L.new(geo.outputs["Position"], mp.inputs["Vector"]); L.new(mp.outputs[0], vo.inputs["Vector"])
        sp = N.new("ShaderNodeSeparateColor"); L.new(vo.outputs["Color"], sp.inputs[0])
        base = mix_rgb(nt, MATH(nt, "MULTIPLY", sp.outputs[0], 0.55), base, (0.48, 0.34, 0.18))
    zn = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", sep.outputs["Z"], zrange[0]), 1.0 / (zrange[1] - zrange[0]))
    v = MATH(nt, "ADD", MATH(nt, "MULTIPLY", nz.outputs["Fac"], 0.30), MATH(nt, "MULTIPLY", zn, 1.5))
    R = VALUE(nt, name + "R", keys_rot); Wv = VALUE(nt, name + "W", keys_wet)
    fac = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", MATH(nt, "MULTIPLY", R, 1.05), v), 14.0, clamp=True)
    wf = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", MATH(nt, "MULTIPLY", Wv, 1.05), v), 10.0, clamp=True)
    col = mix_rgb(nt, wf, base, tuple(c * 0.50 for c in base_rgb))
    col = mix_rgb(nt, fac, col, (0.045, 0.05, 0.03))
    L.new(col, b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); L.new(MATH(nt, "SUBTRACT", fac, MATH(nt, "MULTIPLY", wf, 0.5)), rr.inputs[0])
    rr.inputs[1].default_value = -0.5; rr.inputs[3].default_value = 0.25; rr.inputs[4].default_value = 0.95
    L.new(rr.outputs[0], b.inputs["Roughness"])
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1)
    return m, b
WET_KEYS = [(0, 0.0), (T_SOAK2 - 0.1, 0.0), (T_SOAK2 + 1.0, 0.9), (T_INSTEAD - 0.05, 0.9), (T_INSTEAD + 0.25, 0.0),
            (T_WATER2 - 0.1, 0.0), (T_WATER2 + 1.2, 0.30), (T_IS - 0.05, 0.30), (T_IS + 0.1, 0.0), (DUR, 0.0)]
ROT_KEYS = [(0, 0.0), (T_ROT - 0.25, 0.0), (T_ROT + 0.7, 0.6), (T_INSTEAD - 0.05, 0.6), (T_INSTEAD + 0.25, 0.0), (DUR, 0.0)]
M_BRICK, B_BRICK, X_BRICK = brick_mat("Brick")
def add_xray(m_):
    nt = m_.node_tree; N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); src = out.inputs["Surface"].links[0].from_socket
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.0
    L.new(src, mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m_.blend_method = "BLEND"
    except Exception: pass
    return mx.inputs[0]
M_MORTAR, B_MORTAR = mat("Mortar", (0.28, 0.27, 0.25), rough=0.9, noise=120.0, emit_rgb=RED)
M_STUD, B_STUD = rot_mat("Stud", (0.66, 0.44, 0.22), GOLD, [(0, 0.0)], [(0, 0.0)], grain_axis="Z", grain_scale=9.0)
M_OSB, B_OSB = rot_mat("Sheathing", (0.70, 0.52, 0.30), GOLD, ROT_KEYS, WET_KEYS, zrange=(0.0, 2.44), flakes=True)
M_WRAP, B_WRAP = mat("HouseWrap", (0.78, 0.80, 0.82), rough=0.45, noise=40.0, emit_rgb=CYAN)
X_OSB = add_xray(M_OSB); X_WRAP = add_xray(M_WRAP)
M_TIE, B_TIE = mat("Ties", (0.70, 0.72, 0.74), rough=0.28, metallic=1.0, emit_rgb=CYAN)
M_NAIL, B_NAIL = mat("Nails", (0.62, 0.63, 0.65), rough=0.3, metallic=1.0, emit_rgb=GOLD)
M_FLASH, B_FLASH = mat("Flashing", (0.10, 0.10, 0.11), rough=0.35, emit_rgb=GOLD)
M_CONC, B_CONC = mat("Foundation", (0.56, 0.55, 0.52), rough=0.85, noise=12.0, emit_rgb=GOLD)
M_LEDGE, B_LEDGE = mat("Ledge", (0.56, 0.55, 0.52), rough=0.85, noise=12.0, emit_rgb=GOLD)
M_TRIM = mat("Trim", (0.94, 0.94, 0.92), rough=0.45)[0]
M_ROOF = mat("Roof", (0.16, 0.16, 0.17), rough=0.9, noise=40.0)[0]
M_GRASS = mat("Lawn", (0.12, 0.25, 0.07), rough=0.9, noise=6.0)[0]
M_LEAF = mat("Shrub", (0.08, 0.20, 0.06), rough=0.85)[0]
M_FLOOR, B_FLOOR = mat("RoomFloor", (0.52, 0.36, 0.22), rough=0.45, noise=10.0, emit_rgb=GOLD)
M_PAINT = mat("RoomPaint", (0.86, 0.84, 0.78), rough=0.8)[0]
M_SIDEBRICK = mat("SideBrick", (0.45, 0.17, 0.09), rough=0.85)[0]          # pbr red_brick_03 via upgrade.json
M_STREET = mat("Street", (0.12, 0.12, 0.13), rough=0.8, noise=20.0)[0]
M_WIN, B_WIN = mat("WindowGlass", (0.06, 0.08, 0.10), rough=0.05, emit_rgb=WARMW); B_WIN.inputs["Emission Strength"].default_value = 0.6
M_STEEL = mat("Steel", (0.30, 0.31, 0.33), rough=0.35, metallic=1.0)[0]
M_WATER, B_WATER = mat("Drop", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=(0.45, 0.75, 1.0)); B_WATER.inputs["Emission Strength"].default_value = 1.5
M_BLUEG = emit_mat("BeadBlue", (0.05, 0.35, 1.0), 4.0)[0]
M_POOL, B_POOL = mat("TrappedWater", (0.10, 0.35, 0.80), rough=0.05, emit_rgb=(0.15, 0.50, 1.0))
B_POOL.inputs["Emission Strength"].default_value = 3.0; B_POOL.inputs["Alpha"].default_value = 0.75
try: M_POOL.blend_method = "BLEND"
except Exception: pass
M_GOLDG, B_GOLDG = emit_mat("GoldArrow", GOLD, 9.0)
M_REDG, B_REDG = emit_mat("RedArrow", RED, 9.0)
M_CYANG, B_CYANG = emit_mat("DimBar", CYAN, 9.0)
M_GAPG, B_GAPG = emit_mat("GapGlow", CYAN, 0.0)
M_WEEPG, B_WEEPG = emit_mat("WeepGlow", CYAN, 0.0)
M_BACKD = mat("StudioBack", (0.02, 0.025, 0.035), rough=0.9)[0]
M_FLOORS = mat("StudioFloor", (0.03, 0.035, 0.045), rough=0.7)[0]
M_HIDE = mat("Collider", (0.5, 0.5, 0.5))[0]
M_PLUG = mat("Caulk", (0.80, 0.80, 0.78), rough=0.6)[0]
M_DROP, B_DROP = mat("MortarDropping", (0.55, 0.54, 0.50), rough=0.95, noise=80.0, emit_rgb=RED)
# ================= (H) house + yard =================
box("Lawn", -30, 40, -30, 0.20, -1.2, -0.35, M_GRASS)
LAWNB = box("LawnBack", -30, 40, 0.20, 40, -0.36, -0.35, M_GRASS)
box("Street", -30, 40, -14, -8, -0.36, -0.345, M_STREET)
box("Walk", 5.4, 6.4, -8, Y_BR0 - 0.02, -0.355, -0.34, M_CONC)
box("FoundUpper", -0.05, HOUSE_X1 + 0.05, -0.012, HOUSE_Y1, -0.9, 0.0, M_CONC)
LEDGE = box("Ledge", -0.05, HOUSE_X1 + 0.05, Y_BR0 - 0.02, -0.012, -0.9, ZL, M_LEDGE)
FLOOR = box("RoomFloor", 0.10, HOUSE_X1 - 0.1, SD + 0.002, HOUSE_Y1 - 0.1, 0.0, 0.02, M_FLOOR)
box("LeftWall", -0.14, 0.10, 1.2, HOUSE_Y1, -0.35, HZ, M_SIDEBRICK)              # cut back from the corner (cutaway)
box("RightWall", HOUSE_X1 - 0.10, HOUSE_X1 + 0.14, Y_BR0, HOUSE_Y1, -0.35, HZ, M_SIDEBRICK)
box("BackWall", -0.14, HOUSE_X1 + 0.14, HOUSE_Y1 - 0.10, HOUSE_Y1 + 0.14, -0.35, HZ, M_SIDEBRICK)
box("InnerDrywall", 2.2, HOUSE_X1 - 0.1, SD, SD + 0.013, 0.02, HZ, M_PAINT)       # finished room right of the open bays
box("Ceiling", 0.1, HOUSE_X1 - 0.1, 0.0, HOUSE_Y1 - 0.1, HZ, HZ + 0.03, M_PAINT)
# gable roof (ridge along x), overhanging the front
bm = bmesh.new(); RZ = HZ + 1.7
for (y0, y1) in ((-0.55, HOUSE_Y1 / 2), (HOUSE_Y1 + 0.55, HOUSE_Y1 / 2)):
    v = [bm.verts.new(p) for p in ((-0.35, y0, HZ - 0.05), (HOUSE_X1 + 0.35, y0, HZ - 0.05), (HOUSE_X1 + 0.35, y1, RZ), (-0.35, y1, RZ))]
    bm.faces.new(v)
ROOF = mesh_obj("Roof", bm, M_ROOF); solidify(ROOF, 0.06)
box("Fascia", -0.35, HOUSE_X1 + 0.35, -0.57, -0.53, HZ - 0.25, HZ - 0.02, M_TRIM)
box("Soffit", -0.35, HOUSE_X1 + 0.35, -0.55, Y_BR0, HZ - 0.07, HZ - 0.05, M_TRIM)
# gable end walls (brick texture) so the roof doesn't float
for nm, x0, x1 in (("GableL", -0.14, 0.10), ("GableR", HOUSE_X1 - 0.10, HOUSE_X1 + 0.14)):
    bm = bmesh.new(); prof = [(0.05, HZ), (HOUSE_Y1 - 0.05, HZ), (HOUSE_Y1 / 2, RZ - 0.08)]
    f0 = [bm.verts.new((x0, y, z)) for y, z in prof]; f1 = [bm.verts.new((x1, y, z)) for y, z in prof]
    bm.faces.new(f0); bm.faces.new(list(reversed(f1)))
    for i in range(3): j = (i + 1) % 3; bm.faces.new([f0[i], f0[j], f1[j], f1[i]])
    mesh_obj(nm, bm, M_SIDEBRICK)
# window (frame + glass + steel lintel angle over it)
bm = bmesh.new()
for (a0, a1, c0, c1) in ((WIN[0], WIN[0] + 0.05, WIN[2], WIN[3]), (WIN[1] - 0.05, WIN[1], WIN[2], WIN[3]), (WIN[0], WIN[1], WIN[2], WIN[2] + 0.05),
                         (WIN[0], WIN[1], WIN[3] - 0.05, WIN[3]), (WIN[0], WIN[1], (WIN[2] + WIN[3]) / 2 - 0.02, (WIN[2] + WIN[3]) / 2 + 0.02)):
    add_box(bm, a0, a1, Y_BR0 + 0.03, Y_BR0 + 0.07, c0, c1)
mesh_obj("WinFrame", bm, M_TRIM)
box("WinGlass", WIN[0] + 0.05, WIN[1] - 0.05, Y_BR0 + 0.045, Y_BR0 + 0.055, WIN[2] + 0.05, WIN[3] - 0.05, M_WIN)
box("WinSill", WIN[0] - 0.05, WIN[1] + 0.05, Y_BR0 - 0.03, Y_BR0 + 0.04, WIN[2] - 0.05, WIN[2], M_CONC)
box("LintelV", WIN[0] - 0.15, WIN[1] + 0.15, Y_BR1 - 0.008, Y_BR1 - 0.002, WIN[3] + 0.005, WIN[3] + 0.09, M_STEEL)
box("LintelH", WIN[0] - 0.15, WIN[1] + 0.15, Y_BR0 + 0.01, Y_BR1 - 0.002, WIN[3], WIN[3] + 0.008, M_STEEL)
# shrubs + far trees (Geometry Nodes scatter)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.35); SHRUB = mesh_obj("ShrubInst", bm, M_LEAF); SHRUB.location = (0, 0, -50)
fx.scatter(LAWNB, SHRUB, density=0.02, scale_min=0.6, scale_max=1.6, seed=5)
bm = bmesh.new(); add_cyl(bm, 1.5, 4.0, "Z", (0, 0, 3.6), seg=10, r2=0.0); add_cyl(bm, 0.15, 1.8, "Z", (0, 0, 0.9), seg=8, mi=1)
TREE = mesh_obj("TreeInst", bm, [M_LEAF, mat("Bark", (0.28, 0.17, 0.09), rough=0.8, noise=12.0)[0]]); TREE.location = (0, 0, -60)
BACKLOT = box("BackLot", -30, 40, 10, 40, -0.35, -0.34, M_GRASS)
fx.scatter(BACKLOT, TREE, density=0.02, scale_min=0.7, scale_max=1.3, seed=9)
# foundation shrubs along the front (right part only, keeps the corner clear)
FBED = box("ShrubBed", 2.6, 3.8, -0.9, Y_BR0 - 0.15, -0.35, -0.34, M_GRASS)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.22); BUSH = mesh_obj("BushInst", bm, M_LEAF); BUSH.location = (0, 0, -55)
fx.scatter(FBED, BUSH, density=3.0, scale_min=0.7, scale_max=1.2, seed=3)
# ================= frame (studs, plates, header), sheathing, wrap =================
in_win = lambda x0, x1: x1 > WIN[0] - 0.02 and x0 < WIN[1] + 0.02
STUDX = [i * OC for i in range(int(HOUSE_X1 / OC) + 1)] + [HOUSE_X1 - 0.14 - SW]
bm = bmesh.new()
add_box(bm, 0, HOUSE_X1 - 0.14, 0.0, SD, 0.0, SW)                                  # bottom plate
add_box(bm, 0, HOUSE_X1 - 0.14, 0.0, SD, HZ - 2 * SW, HZ)                           # double top plate
for x in STUDX:
    if in_win(x, x + SW): continue
    add_box(bm, x, x + SW, 0.0, SD, SW, HZ - 2 * SW)
for x in (WIN[0] - 2 * SW, WIN[0] - SW, WIN[1], WIN[1] + SW): add_box(bm, x, x + SW, 0.0, SD, SW, HZ - 2 * SW if x in (WIN[0] - 2 * SW, WIN[1] + SW) else WIN[3])
add_box(bm, WIN[0] - SW, WIN[1] + SW, 0.0, SD, WIN[3], WIN[3] + 0.235)               # header
add_box(bm, WIN[0], WIN[1], 0.0, SD, WIN[2] - SW, WIN[2])                           # rough sill
for x in (WIN[0] + 0.3, WIN[0] + 0.6): add_box(bm, x, x + SW, 0.0, SD, SW, WIN[2] - SW); add_box(bm, x, x + SW, 0.0, SD, WIN[3] + 0.235, HZ - 2 * SW)
FRAME = mesh_obj("Frame", bm, M_STUD)
def sheet_bm(y0, y1):
    bm = bmesh.new()
    add_box(bm, 0, WIN[0], y0, y1, 0.0, HZ); add_box(bm, WIN[1], HOUSE_X1 - 0.12, y0, y1, 0.0, HZ)
    add_box(bm, WIN[0], WIN[1], y0, y1, 0.0, WIN[2]); add_box(bm, WIN[0], WIN[1], y0, y1, WIN[3], HZ)
    return bm
OSB = mesh_obj("Sheathing", sheet_bm(Y_SH0, 0.0), M_OSB)
WRAP = mesh_obj("HouseWrap", sheet_bm(Y_WR, Y_SH0 - 0.0002), M_WRAP)
glow(B_STUD, [(0, 0.0), (T_WOOD - 0.05, 0.0), (T_WOOD + 0.2, 0.6), (T_COAT, 0.0), (T_BEHIND, 0.0), (T_FRAME, 0.9), (T_FLOORS + 0.8, 0.9), (T_REB, 0.0),
              (T_STUD - 0.05, 0.0), (T_STUD + 0.15, 0.0), (T_IS, 0.0), (T_WOOD2 - 0.05, 0.0), (T_WOOD2 + 0.2, 0.6), (T_COAT2, 0.0), (DUR, 0.0)])
glow(B_FLOOR, [(0, 0.0), (T_FLOORS - 0.05, 0.0), (T_FLOORS + 0.15, 0.8), (T_REB, 0.0)])
glow(B_WRAP, [(0, 0.0), (T_NEVER - 0.05, 0.0), (T_NEVER + 0.15, 0.25), (T_GAP + 0.6, 0.0)])
# gold arrows: roof load down the studs (B3)
bm = bmesh.new()
for x in (0.6, 1.4, 2.6, 3.4, 5.6, 6.4): add_arrow(bm, (x, HZ + 0.65), (0, -1), 0.6, 0.12, y=-0.02)
for x in (0.6, 1.4, 2.6, 3.4, 5.6, 6.4): add_arrow(bm, (x, 1.6), (0, -1), 0.9, 0.10, y=-0.02)
ROOFARROWS = mesh_obj("RoofArrows", bm, M_GOLDG); windows(ROOFARROWS, [(T_ROOF - 0.1, T_REB - 0.1)])
# ================= brick veneer: NC courses (running bond), mortar per course, weep joints open in course 0 =================
PIVOT = empty("BrickPivot", (0.0, Y_BR0, ZL))
COURSES, MORTARS = [], []
def clip_runs(x0, x1, z0, z1):
    """split a brick span around the window opening."""
    if z1 > WIN[2] and z0 < WIN[3] + 0.09 and x1 > WIN[0] and x0 < WIN[1]:
        out = []
        if x0 < WIN[0]: out.append((x0, WIN[0]))
        if x1 > WIN[1]: out.append((WIN[1], x1))
        return out
    return [(x0, x1)]
px, py, pz = PIVOT.location
for k in range(NC):
    z0 = ZL + k * CH + MJ; z1 = z0 + BH
    off = (k % 2) * BP / 2
    bm = bmesh.new(); xs = -off
    while xs < HOUSE_X1 - 0.14:
        a, b_ = max(0.0, xs), min(HOUSE_X1 - 0.14, xs + BL)
        if b_ - a > 0.02:
            for (u0, u1) in clip_runs(a, b_, z0, z1):
                if u1 - u0 > 0.02: add_box(bm, u0 - px, u1 - px, Y_BR0 - py, Y_BR1 - py, z0 - pz, z1 - pz)
        xs += BP
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0025, segments=1, profile=0.5, affect="EDGES")
    o = mesh_obj(f"Course{k:02d}", bm, M_BRICK, parent=PIVOT)
    # mortar: bed joint under the course + head joints (recessed 4 mm), weeps left open in course 0
    bm = bmesh.new(); yb0, yb1 = Y_BR0 + 0.004 - py, Y_BR1 - 0.004 - py
    for (u0, u1) in clip_runs(0.0, HOUSE_X1 - 0.14, z0 - MJ, z0):
        add_box(bm, u0 - px, u1 - px, yb0, yb1, z0 - MJ - pz, z0 - pz)
    xs = -off + BL
    while xs < HOUSE_X1 - 0.14:
        if xs > 0 and not (k == 0 and any(abs(xs + MJ / 2 - w) < 0.004 for w in WEEPX)):
            for (u0, u1) in clip_runs(xs, xs + MJ, z0, z1):
                if u1 - u0 > 0.004: add_box(bm, u0 - px, u1 - px, yb0, yb1, z0 - pz, z1 - pz)
        xs += BP
    mo = mesh_obj(f"Mortar{k:02d}", bm, M_MORTAR, parent=PIVOT)
    COURSES.append(o); MORTARS.append(mo)
# pull away (top course first) + rebuild (bottom course first)
def course_off(k):
    tk = T_PULL + 0.04 + 0.032 * (NC - 1 - k); dz = (k * CH)
    rng = random.Random(k)
    def fn(t):
        y, z = 0.0, 0.0
        if tk <= t < T_REBC[k] + 0.5:
            u = t - tk; y = -2.2 * ease(u / 0.9) - 0.4 * u; z = -min(4.0, 4.9 * u * u)
            if t >= T_REB - 0.3: y, z = -9.0, 0.0
        if T_REBC[k] - 0.3 <= t:
            p = ease((t - T_REBC[k]) / 0.22); y = 0.0; z = 0.55 * (1 - p)
        return (0.0, y, z)
    return fn
for k in range(NC):
    for o in (COURSES[k], MORTARS[k]): bake_loc(o, course_off(k))
    tk = T_PULL + 0.04 + 0.032 * (NC - 1 - k)
    for o in (COURSES[k], MORTARS[k]): windows(o, [(0, tk + 1.1), (T_REBC[k] - 0.3, DUR)])
# pivot: "coat" explode, the tipping what-if, the touching what-if
PIV_Y = PW([(0, 0.0), (T_COAT - 0.05, 0.0), (T_COAT + 0.45, -0.45), (T_ITSELF + 0.3, -0.45), (T_PULL - 0.05, 0.0),
            (T_TOUCHED - 0.1, 0.0), (T_TOUCHED + 0.35, GAP - 0.0004), (T_INSTEAD - 0.05, GAP - 0.0004), (T_INSTEAD + 0.25, 0.0), (DUR, 0.0)])
PIV_RX = PW([(0, 0.0), (T_SO, 0.0), (T_TIP + 0.4, DEG(7.0)), (T_THIN - 0.2, DEG(7.5)), (T_THIN + 0.15, 0.0), (DUR, 0.0)])
bake_loc(PIVOT, lambda t: (0.0, Y_BR0 + PIV_Y(t), ZL))
bake(PIVOT, "rotation_euler", 0, [PIV_RX(t) for t in TS])
# brick X-ray (transparency) + red glow
XB_KEYS = [(0, 0.0), (T_WOOD - 0.1, 0.0), (T_WOOD + 0.25, 0.85), (T_COAT - 0.1, 0.85), (T_COAT + 0.2, 0.0),
               (T_HUND - 0.15, 0.0), (T_HUND + 0.25, 0.8), (T_BUT - 0.15, 0.8), (T_BUT + 0.05, 0.0),
               (T_THRU - 0.1, 0.0), (T_THRU + 0.2, 0.72), (T_IF - 0.1, 0.72), (T_IF + 0.05, 0.0),
               (T_FALLS - 0.25, 0.0), (T_FALLS + 0.05, 0.72), (T_WEEP - 0.1, 0.72), (T_WEEP + 0.02, 0.0),
               (T_FILL - 0.05, 0.0), (T_FILL + 0.2, 0.72), (T_IS - 0.1, 0.72), (T_IS + 0.02, 0.0),
               (T_WOOD2 - 0.15, 0.0), (T_WOOD2 + 0.2, 0.85), (T_COAT2 - 0.05, 0.85), (T_COAT2 + 0.3, 0.0), (DUR, 0.0)]
keyx(X_BRICK, XB_KEYS); X_MORTAR = add_xray(M_MORTAR); keyx(X_MORTAR, [(t, min(0.95, v * 1.1)) for t, v in XB_KEYS])
XR_SHEET = [(0, 0.0), (T_WOOD - 0.1, 0.0), (T_WOOD + 0.25, 0.92), (T_COAT - 0.1, 0.92), (T_COAT + 0.2, 0.0),
            (T_BEHIND - 0.3, 0.0), (T_BEHIND + 0.1, 0.92), (T_REB - 0.1, 0.92), (T_REB + 0.2, 0.0),
            (T_WOOD2 - 0.15, 0.0), (T_WOOD2 + 0.2, 0.92), (T_COAT2 - 0.05, 0.92), (T_COAT2 + 0.3, 0.0), (DUR, 0.0)]
keyx(X_OSB, XR_SHEET); keyx(X_WRAP, XR_SHEET)
glow(B_BRICK, [(0, 0.0), (T_SO, 0.0), (T_TIP, 1.2), (T_THIN, 0.0), (T_TOUCHED - 0.05, 0.0), (T_TOUCHED + 0.3, 0.45), (T_SOAK2, 0.0), (DUR, 0.0)])
glow(B_LEDGE, [(0, 0.0), (T_ITSELF - 0.4, 0.0), (T_ITSELF, 0.7), (T_PULL - 0.1, 0.0), (T_LEDGE - 0.05, 0.0), (T_LEDGE + 0.2, 1.4), (T_SO - 0.1, 1.4), (T_SO + 0.2, 0.0)])
# gold arrows down the brick face to the ledge ("nothing but itself")
bm = bmesh.new()
for x in (0.5, 1.2, 1.9, 2.6): add_arrow(bm, (x, 1.9), (0, -1), 1.75, 0.13, y=Y_BR0 - 0.47)
SELFARROWS = mesh_obj("SelfArrows", bm, M_GOLDG); windows(SELFARROWS, [(T_ITSELF - 0.5, T_PULL - 0.05)])
# red arrow: tipping
bm = bmesh.new(); add_arrow(bm, (0.0, 0.0), (-1, 0), 0.5, 0.12)
TIPARROW = mesh_obj("TipArrow", bm, M_REDG); TIPARROW.rotation_euler = (0, 0, DEG(90)); TIPARROW.location = (-0.06, Y_BR0 - 0.10, 2.0)
windows(TIPARROW, [(T_TIP - 0.2, T_THIN + 0.1)])
# ================= ties: corrugated strips nailed through the wrap into each stud, the other leg in a bed joint =================
TIE_Z = []
for zt in (0.30, 0.71, 1.11, 1.52, 1.93, 2.33):
    k = int(round((zt - ZL - MJ) / CH)); TIE_Z.append(ZL + k * CH + MJ / 2)            # centre of a bed joint
def add_tie(bm, xc, zb, y_wall=Y_WR, y_end=Y_BR1 - 0.055):
    w = 0.011
    add_box(bm, xc - w, xc + w, y_wall - 0.0012, y_wall, zb, zb + 0.075)                    # wall leg (on the wrap, over the stud)
    n = 40; th = 0.0006                                                                       # corrugated leg across the gap into the joint
    top, bot = [], []
    for i in range(n + 1):
        y = y_wall - (y_wall - y_end) * i / n; dz = 0.0016 * math.sin(i / n * 7 * 2 * math.pi)
        top.append((bm.verts.new((xc - w, y, zb + dz + th)), bm.verts.new((xc + w, y, zb + dz + th))))
        bot.append((bm.verts.new((xc - w, y, zb + dz - th)), bm.verts.new((xc + w, y, zb + dz - th))))
    for i in range(n):
        bm.faces.new([top[i][0], top[i][1], top[i + 1][1], top[i + 1][0]]); bm.faces.new([bot[i][0], bot[i + 1][0], bot[i + 1][1], bot[i][1]])
        bm.faces.new([top[i][0], top[i + 1][0], bot[i + 1][0], bot[i][0]]); bm.faces.new([top[i][1], bot[i][1], bot[i + 1][1], top[i + 1][1]])
    bm.faces.new([top[n][0], top[n][1], bot[n][1], bot[n][0]])
def add_nail(bm, xc, zb, y_wall=Y_WR):
    add_cyl(bm, 0.0045, 0.002, "Y", (xc, y_wall - 0.0022, zb + 0.05), seg=12)
    add_cyl(bm, 0.0016, 0.06, "Y", (xc, y_wall + 0.028, zb + 0.05), seg=8)
bm = bmesh.new(); bmn = bmesh.new()
for x in STUDX:
    xc = x + SW / 2
    if in_win(x, x + SW) or xc > HOUSE_X1 - 0.2: continue
    for zb in TIE_Z: add_tie(bm, xc, zb); add_nail(bmn, xc, zb)
TIES = mesh_obj("Ties", bm, M_TIE); TNAILS = mesh_obj("TieNails", bmn, M_NAIL)
for o in (TIES, TNAILS): windows(o, [(T_THIN - 0.05, DUR)])
glow(B_TIE, [(0, 0.0), (T_TIES - 0.05, 0.0), (T_TIES + 0.15, 4.0), (T_ONE, 0.6), (T_HUND - 0.05, 0.6), (T_HUND + 0.2, 5.0), (T_BUT, 0.0), (DUR, 0.0)])
# ================= flashing on the ledge + weep glow cards =================
bm = bmesh.new()
add_box(bm, 0.0, HOUSE_X1 - 0.14, Y_WR - 0.0012, Y_WR, ZL, ZL + 0.20)                  # up the wall
add_box(bm, 0.0, HOUSE_X1 - 0.14, Y_BR0 - 0.014, Y_WR, ZL - 0.002, ZL)                  # across the gap, out under the bricks
add_box(bm, 0.0, HOUSE_X1 - 0.14, Y_BR0 - 0.016, Y_BR0 - 0.014, ZL - 0.018, ZL)         # drip edge
FLASH = mesh_obj("Flashing", bm, M_FLASH)
glow(B_FLASH, [(0, 0.0), (T_FLASH - 0.05, 0.0), (T_FLASH + 0.15, 3.0), (T_HOLES, 1.0), (T_WEEP, 0.0), (DUR, 0.0)])
bm = bmesh.new()
for w in WEEPX: add_box(bm, w - MJ / 2 + 0.001, w + MJ / 2 - 0.001, Y_BR1 + 0.001, Y_BR1 + 0.003, ZL + MJ + 0.002, ZL + MJ + BH - 0.002)
WEEPG = mesh_obj("WeepGlow", bm, M_WEEPG, parent=None)
glow(B_WEEPG, [(0, 0.0), (T_HOLES - 0.05, 0.0), (T_HOLES + 0.15, 6.0), (T_EXIT + 0.5, 6.0), (T_PLUG - 0.05, 6.0), (T_PLUG + 0.1, 0.0), (DUR, 0.0)])
# caulk plugs (B12) + ghost "missing mortar" plug (B11)
bm = bmesh.new()
for w in WEEPX: add_box(bm, w - MJ / 2, w + MJ / 2, Y_BR0 - 0.002, Y_BR0 + 0.03, ZL + MJ, ZL + MJ + BH)
PLUGS = mesh_obj("WeepPlugs", bm, M_PLUG)
bake_scale(PLUGS, lambda t: (1.0, 1.0 if t >= T_PLUG + 0.2 else max(0.01, ease((t - T_PLUG) / 0.2)), 1.0)); windows(PLUGS, [(T_PLUG, T_IS)])
# gap glow sheet at the cut end (B7) + dimension bars
M_GAPG2, GG_EM, GG_MX = ghost_mat("GapGlowSheet", CYAN, 0.0)
GAPG = box("GapGlow", -0.003, 0.0, Y_BR1 + 0.0008, Y_WR - 0.0008, ZL + 0.02, HZ - 0.05, M_GAPG2)
GG_EM.inputs["Strength"].default_value = 2.5
ghost_keys(GG_EM, GG_MX, [(0, 0.0, CYAN), (T_NEVER - 0.05, 0.0, CYAN), (T_NEVER + 0.2, 0.6, CYAN), (T_PURP + 0.6, 0.6, CYAN), (T_BEC, 0.0, CYAN), (DUR, 0.0, CYAN)])
bm = bmesh.new(); zb = 1.30
add_bar(bm, (-0.012, Y_BR1, zb), (-0.012, Y_WR, zb), 0.0016)
for yy in (Y_BR1, Y_WR): add_bar(bm, (-0.012, yy, zb - 0.012), (-0.012, yy, zb + 0.012), 0.0014)
DIM1 = mesh_obj("DimGap", bm, M_CYANG); windows(DIM1, [(T_INCH - 0.15, T_BEC)])
bm = bmesh.new(); zb = 1.10
add_bar(bm, (-0.012, Y_BR0, zb), (-0.012, Y_BR1, zb), 0.0022)
for yy in (Y_BR0, Y_BR1): add_bar(bm, (-0.012, yy, zb - 0.02), (-0.012, yy, zb + 0.02), 0.0018)
DIM2 = mesh_obj("DimBrick", bm, M_CYANG); windows(DIM2, [(T_THREE - 0.15, T_LEDGE)])
# ================= water: beads down the back of the brick, onto the flashing, out a weep =================
W0 = WEEPX[0]
DPATH = [(0.06, Y_BR1 + 0.004, 1.55), (0.07, Y_BR1 + 0.004, 0.60), (0.08, Y_BR1 + 0.004, ZL + 0.012),
         (W0, Y_BR1 + 0.004, ZL + 0.008), (W0, Y_BR0 + 0.004, ZL + 0.006), (W0, Y_BR0 - 0.008, ZL - 0.004), (W0, Y_BR0 - 0.012, ZL - 0.12)]
RUN = [(0.04 + 0.05 * i, Y_BR1 + 0.004, 1.9 - 0.11 * i) for i in range(6)]
def vrun(t): return 0.35 if T_RUNS - 0.2 <= t < T_IF else (0.30 if T_FALLS - 0.3 <= t < T_EXIT else 0.0)
DIST = integ(vrun)
BEADS = beads2("Bead", DPATH, 9, 0.007, M_BLUEG, [(T_RUNS - 0.2, T_IF), (T_FALLS - 0.3, T_EXIT)], DIST, smooth=False)
for j, xr in enumerate((0.28, 0.52, 0.78, 1.02)):
    BEADS += beads2(f"Trail{j}_", [(xr, Y_BR1 + 0.004, 1.85 - 0.1 * j), (xr + 0.01, Y_BR1 + 0.004, 0.9), (xr + 0.02, Y_BR1 + 0.004, ZL + 0.012), (W0 + 3 * BP * (j % 2), Y_BR1 + 0.004, ZL + 0.008)],
                    5, 0.0065, M_BLUEG, [(T_RUNS - 0.2, T_IF), (T_FALLS - 0.3, T_FLASH + 0.6)], DIST, smooth=False)
# soak-through drops on the back face (B8 "gets through")
SEEP = []
random.seed(21)
for j in range(10):
    x = random.uniform(0.04, 0.9); z = random.uniform(0.4, 2.0)
    me = sphere_mesh(f"Seep{j}", 0.0045); me.materials.append(M_BLUEG); o = obj_from(f"Seep{j}", me, loc=(x, Y_BR1 + 0.003, z))
    t0 = T_THRU + 0.12 * j
    bake_scale(o, lambda t, t0=t0: (pop(t, t0, 0.3),) * 3)
    bake_loc(o, lambda t, x=x, z=z, t0=t0: (x, Y_BR1 + 0.003, z - (0.0 if t < T_RUNS else min(0.9, 0.35 * (t - T_RUNS)))))
    windows(o, [(t0, T_IF)]); SEEP.append(o)
# trapped water behind the brick (B12): grows in the gap
POOL = box("TrappedWater", 0.0, HOUSE_X1 - 0.14, Y_BR1 + 0.0006, Y_WR - 0.0006, 0.0, 1.0, M_POOL)
bake_loc(POOL, lambda t: (0.0, 0.0, ZL + 0.10))
bake_scale(POOL, lambda t: (1.0, 1.0, max(0.002, 0.42 * ease((t - T_WATER2 + 0.1) / 1.4))))
windows(POOL, [(T_WATER2 - 0.1, T_IS)])
# mortar filling the gap bottom (B12) + droppings (rigid)
MFILL = box("MortarFill", 0.0, HOUSE_X1 - 0.14, Y_BR1 + 0.0004, Y_WR - 0.0004, 0.0, 1.0, M_DROP)
bake_loc(MFILL, lambda t: (0.0, 0.0, ZL))
bake_scale(MFILL, lambda t: (1.0, 1.0, max(0.002, 0.10 * ease((t - T_FILL - 0.5) / 0.6))))
windows(MFILL, [(T_FILL + 0.45, T_IS)])
glow(B_DROP, [(0, 0.0), (T_TRAP - 0.05, 0.0), (T_TRAP + 0.2, 0.8), (T_IS, 0.0)])
DROPS = []
random.seed(8)
for j in range(12):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.008)
    for v in bm.verts: v.co *= random.uniform(0.7, 1.25)
    o = mesh_obj(f"Dropping{j}", bm, M_DROP); o.location = (0.03 + 0.035 * j, (Y_BR1 + Y_WR) / 2, 0.55 + random.uniform(0, 0.35))
    DROPS.append(o)
COLL = [box("CollBrick", -0.05, 0.55, Y_BR1 - 0.05, Y_BR1, ZL - 0.05, 1.2, M_HIDE), box("CollWrap", -0.05, 0.55, Y_WR, Y_WR + 0.05, ZL - 0.05, 1.2, M_HIDE),
        box("CollFloor", -0.05, 0.55, Y_BR1 - 0.05, Y_WR + 0.05, ZL - 0.05, ZL + 0.01, M_HIDE),
        box("CollEndL", -0.05, 0.0, Y_BR1 - 0.05, Y_WR + 0.05, ZL - 0.05, 1.2, M_HIDE), box("CollEndR", 0.50, 0.55, Y_BR1 - 0.05, Y_WR + 0.05, ZL - 0.05, 1.2, M_HIDE)]
T_DROP = T_FILL + 0.05
fx.rigid(DROPS, passive=COLL, mass=0.02, friction=0.7, bounce=0.05)
for c_ in COLL: c_.hide_render = True; c_.display_type = "WIRE"
for j, o in enumerate(DROPS):
    windows(o, [(T_DROP, T_IS)])
    try:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=1)
        o.rigid_body.keyframe_insert("kinematic", frame=F(T_DROP + 0.04 * j) - 1)
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(T_DROP + 0.04 * j))
    except Exception as e: print("[fx] dropping kinematic", e)
# ================= (S) sponge station: one brick cut in half soaking up water =================
box("SBack", SX - 4, SX + 4, 1.2, 1.25, -2, 4, M_BACKD); box("SFloor", SX - 4, SX + 4, -2, 2, -0.002, 0.0, M_FLOORS)
SB = (SX - BL / 2, SX + BL / 2, -BD / 2, BD / 2, 0.0, BH)
def soak_mat(name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 70.0; nz.inputs["Detail"].default_value = 10.0; L.new(geo.outputs["Position"], nz.inputs["Vector"])
    yn = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", sep.outputs["Y"], -BD / 2), 1.0 / BD)          # 0 at the rain face (-y), 1 at the back
    Wv = VALUE(nt, name + "W", [(0, 0.0), (T_SOAK, 0.0), (T_SPONGE + 0.6, 1.15), (DUR, 1.15)])
    wf = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", Wv, MATH(nt, "ADD", yn, MATH(nt, "MULTIPLY", nz.outputs["Fac"], 0.25))), 10.0, clamp=True)
    dry = mix_rgb(nt, MATH(nt, "MULTIPLY", nz.outputs["Fac"], 0.6), (0.60, 0.25, 0.13), (0.30, 0.10, 0.05))
    L.new(mix_rgb(nt, wf, dry, (0.16, 0.06, 0.04)), b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); L.new(wf, rr.inputs[0]); rr.inputs[3].default_value = 0.85; rr.inputs[4].default_value = 0.25
    L.new(rr.outputs[0], b.inputs["Roughness"])
    edge = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", 1.0, MATH(nt, "ABSOLUTE", MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", wf, 0.5), 2.0))), 1.2)
    b.inputs["Emission Color"].default_value = (0.15, 0.55, 1.0, 1); L.new(edge, b.inputs["Emission Strength"])
    return m, b
M_SOAK = soak_mat("SoakBrick")[0]
SBR = rbox("SpongeBrick", SB[0], SB[1], SB[2], SB[3], SB[4], SB[5], 0.003, M_SOAK, seg=2)
SDROPS = []
for j in range(5):
    me = sphere_mesh(f"SDrop{j}", 0.004); me.materials.append(M_BLUEG)
    x = SX - 0.07 + 0.035 * j; t0 = T_SPONGE + 0.15 + 0.12 * j
    o = obj_from(f"SDrop{j}", me, loc=(x, BD / 2 + 0.003, 0.04))
    bake_loc(o, lambda t, x=x, t0=t0: (x, BD / 2 + 0.004, 0.045 - min(0.045, 0.03 * max(0.0, t - t0 - 0.3))))
    bake_scale(o, lambda t, t0=t0: (pop(t, t0, 0.3),) * 3); windows(o, [(t0, T_STORM)]); SDROPS.append(o)
SR_E = box("SpongeRainEmitter", SX - 0.25, SX + 0.25, -0.35, -0.08, 0.5, 0.51, M_HIDE)
pm = fx.particles(SR_E, "rain", F(T_BEC - 0.2), F(T_STORM), count=500); particle_mat(pm, M_WATER, 0.003, -1.0, 12, 0.6); EMITTERS.append(SR_E)
# ================= (T) one tie: stud piece, sheathing, wrap, tie, nail, two bricks + mortar bed =================
box("TBack", TX - 4, TX + 4, 1.0, 1.05, -2, 4, M_BACKD); box("TFloor", TX - 4, TX + 4, -2, 2, -0.002, 0.0, M_FLOORS)
TZ = 0.02
box("TStud", TX - SW / 2, TX + SW / 2, 0.0, SD, 0.0, 0.42, M_STUD)
M_OSB2 = rot_mat("SheathingT", (0.70, 0.52, 0.30), GOLD, [(0, 0.0)], [(0, 0.0)], flakes=True)[0]
M_WRAP2 = mat("HouseWrapT", (0.78, 0.80, 0.82), rough=0.45, noise=40.0)[0]
box("TOSB", TX - 0.10, TX + 0.16, Y_SH0, 0.0, 0.0, 0.36, M_OSB2)
box("TWrap", TX - 0.07, TX + 0.16, Y_WR, Y_SH0 - 0.0002, 0.0, 0.33, M_WRAP2)
LOWB = rbox("TBrickLow", TX - 0.15, TX + 0.044, Y_BR0, Y_BR1, TZ, TZ + BH, 0.0025, M_BRICK, seg=1)
zbj = TZ + BH + MJ / 2
bm = bmesh.new(); add_tie(bm, TX, zbj); TTIE = mesh_obj("TTie", bm, M_TIE)
bm = bmesh.new(); add_cyl(bm, 0.0045, 0.002, "Y", (0, -0.0022, 0), seg=16); add_cyl(bm, 0.0016, 0.06, "Y", (0, 0.028, 0), seg=10)
TNAIL = mesh_obj("TNail", bm, M_NAIL)
bake_loc(TNAIL, lambda t: (TX, Y_WR - 0.07 * (1 - ease((t - T_NAIL) / 0.45)), zbj + 0.05))
windows(TTIE, [(T_ONE - 0.1, T_HUND)]); windows(TNAIL, [(T_ONE, T_HUND)])
bake_loc(TTIE, lambda t: (0.0, 0.0, 0.0) if t >= T_ONE + 0.3 else (0.0, -0.10 * (1 - ease((t - T_ONE) / 0.3)), 0.0))
TBED = box("TBed", TX - 0.15, TX + 0.044, Y_BR0 + 0.003, Y_BR1 - 0.003, zbj - MJ / 2, zbj + MJ / 2, M_MORTAR)
bake_loc(TBED, lambda t: (0.0, 0.0, 0.12 * (1 - ease((t - T_BURY) / 0.35)))); windows(TBED, [(T_BURY, T_HUND)])
UPB = rbox("TBrickUp", TX - 0.05, TX + 0.144, Y_BR0, Y_BR1, zbj + MJ / 2, zbj + MJ / 2 + BH, 0.0025, M_BRICK, seg=1)
bake_loc(UPB, lambda t: (0.0, 0.0, 0.25 * (1 - ease((t - T_MORTAR - 0.3) / 0.35)))); windows(UPB, [(T_MORTAR + 0.3, T_HUND)])
# ================= particles: dust when the brick comes off, rain, weep drips, CTA rain =================
DUST_E = box("DustEmitter", 0.0, HOUSE_X1 - 0.2, Y_BR0 - 0.4, Y_BR0 - 0.1, -0.34, -0.33, M_HIDE)
pm = fx.particles(DUST_E, "dust", F(T_PULL + 0.5), F(T_BEHIND + 0.5), count=900); particle_mat(pm, mat("DustP", (0.55, 0.42, 0.33), rough=0.9)[0], 0.006, 0.8, 40, -0.05); EMITTERS.append(DUST_E)
for j, (a, b) in enumerate([(T_STORM - 0.4, T_IF), (T_FALLS - 0.3, T_THOSE), (T_TELL - 1.6, DUR)]):
    e = box(f"RainEmitter{j}", -2.5, 8.0, -4.0, -0.6, HZ + 3.0, HZ + 3.01, M_HIDE)
    pm = fx.particles(e, "rain", max(1, F(a)), F(b), count=1800)
    particle_mat(pm, M_WATER, 0.006, -1.5, 25, 1.0); EMITTERS.append(e); windows(e, [(a, b)])
bm = bmesh.new()
for w in WEEPX[:6]: add_box(bm, w - 0.003, w + 0.003, Y_BR0 - 0.016, Y_BR0 - 0.010, ZL - 0.016, ZL - 0.015)
DRIP_E = mesh_obj("WeepDripEmitter", bm, M_HIDE)
pm = fx.particles(DRIP_E, "rain", F(T_SENDS), F(T_PLUG), count=160); particle_mat(pm, M_BLUEG, 0.0035, -0.2, 18, 1.0); EMITTERS.append(DRIP_E)
# gold arrows out of the weeps ("They're the exit")
bm = bmesh.new()
for w in WEEPX[:4]:
    add_seg(bm, (w, Y_BR1, ZL + 0.04), (w, Y_BR0 - 0.08, ZL + 0.04), 0.003, seg=8)
    add_cyl(bm, 0.008, 0.02, "Y", (w, Y_BR0 - 0.09, ZL + 0.04), seg=12, r2=0.0)
EXITARR = mesh_obj("ExitArrows", bm, M_GOLDG)
windows(EXITARR, [(T_EXIT - 0.1, T_PLUG - 0.05)])
# ghost mortar plug in the first weep ("aren't missing mortar")
GHOSTP_M, GP_EM, GP_MX = ghost_mat("GhostPlug", RED, 0.35)
GHOSTP = box("GhostPlug", W0 - MJ / 2, W0 + MJ / 2, Y_BR0 - 0.001, Y_BR1, ZL + MJ, ZL + MJ + BH, GHOSTP_M)
windows(GHOSTP, [(T_MISSING - 0.1, T_EXIT - 0.1)])
# ================= world + lights =================
fx.hdri("forest", strength=0.5, rotation_deg=120.0, show_background=True)
SUN_D = bpy.data.lights.new("Sun", "SUN"); SUN_D.energy = 1.8; SUN_D.color = (1.0, 0.90, 0.80); SUN_D.angle = math.radians(5)
SUN = bpy.data.objects.new("Sun", SUN_D); scene.collection.objects.link(SUN); SUN.rotation_euler = (math.radians(58), 0, math.radians(-40))
light_keys(SUN_D, [(0, 2.2), (T_STORM - 0.4, 2.2), (T_STORM, 0.7), (T_IF, 2.2), (T_FALLS - 0.3, 2.2), (T_FALLS, 0.9), (T_THOSE, 2.2), (T_TELL - 1.6, 2.2), (T_TELL - 1.2, 0.9), (DUR, 0.9)])
area("ExtKey", (-2.4, -3.0, 2.8), 2.5, 60, (1.0, 0.95, 0.88), target=(1.0, 0.0, 1.0))
area("ExtFill", (3.5, -3.0, 1.0), 2.5, 35, (0.85, 0.92, 1.0), target=(1.5, 0.0, 0.8))
area("EdgeKey", (-0.7, -0.45, 1.5), 0.5, 4, (1.0, 0.96, 0.92), target=(0.0, -0.06, 1.2))
area("BaseKey", (-0.6, -0.7, 0.1), 0.5, 4, (1.0, 0.96, 0.92), target=(0.1, -0.08, -0.18))
area("RoomKey", (1.0, 2.6, 2.0), 2.0, 110, WARMW, target=(1.0, 0.0, 0.9))
area("RoomFill", (3.0, 1.6, 2.2), 1.5, 40, (1.0, 0.93, 0.85), target=(1.5, 0.0, 1.0))
area("SKey", (SX + 0.2, -0.6, 0.6), 0.6, 7, (1.0, 0.95, 0.92), target=(SX, 0, 0.03))
area("SRim", (SX + 0.6, 0.6, 0.4), 0.5, 12, (0.6, 0.8, 1.0), target=(SX, 0, 0.03))
area("TKey", (TX - 0.6, -0.6, 0.6), 0.6, 18, (1.0, 0.95, 0.92), target=(TX, -0.03, 0.1))
area("TRim", (TX + 0.5, 0.5, 0.5), 0.5, 10, (0.6, 0.8, 1.0), target=(TX, 0, 0.1))
fx.glare(threshold=1.0, strength=0.35, size=7)
# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.005; cam_d.clip_end = 600
SHOTS = [
    (0.0, (-3.2, -7.4, 1.9), (2.4, 0.0, 1.1), 26),                                            # hook: the brick house, push in
    (T_WOOD - 0.01, (-2.7, -6.4, 1.8), (2.2, 0.0, 1.1), 26),
    (T_WOOD, (-2.6, -6.2, 1.8), (2.2, 0.0, 1.1), 26),                                          # x-ray: wood inside
    (T_COAT - 0.01, (-2.5, -6.0, 1.75), (2.2, 0.0, 1.1), 26),
    (T_COAT, (-5.4, -2.2, 1.5), (1.4, -0.3, 1.0), 26, "cut"),                                  # side view: the brick coat steps forward
    (T_PULL - 0.01, (-5.2, -2.6, 1.45), (1.4, -0.3, 0.95), 26),
    (T_PULL, (-1.8, -8.6, 2.2), (3.1, 0.0, 1.2), 24, "cut"),                                   # the brick comes off, the house stands
    (T_FRAME - 0.01, (-1.6, -7.9, 2.1), (3.1, 0.0, 1.2), 24),
    (T_FRAME, (2.0, -6.4, 1.7), (3.0, 0.0, 1.35), 24, "cut"),                                   # frame carries roof + floors
    (T_REB - 0.01, (2.3, -5.8, 1.6), (3.0, 0.0, 1.3), 24),
    (T_REB, (-2.2, -5.9, 1.6), (1.8, 0.0, 1.0), 24, "cut"),                                    # brick goes back up, course by course
    (T_THREE - 0.01, (-1.9, -5.2, 1.5), (1.6, 0.0, 1.0), 24),
    (T_THREE, (-0.42, -0.30, 1.16), (0.0, -0.07, 1.10), 34, "cut"),                            # cut end: 3-4 in brick
    (T_LEDGE - 0.01, (-0.40, -0.32, 1.10), (0.0, -0.07, 1.06), 34),
    (T_LEDGE, (-0.75, -0.80, 0.15), (0.05, -0.08, -0.15), 30, "cut"),                          # on the ledge
    (T_SO - 0.01, (-0.70, -0.74, 0.12), (0.05, -0.08, -0.15), 30),
    (T_SO, (-5.2, -1.2, 1.3), (0.0, -0.2, 1.05), 26, "cut"),                                   # profile: the brick tips over (what if)
    (T_TIES - 0.01, (-5.0, -1.3, 1.3), (0.0, -0.2, 1.05), 26),
    (T_TIES, (-0.30, -0.26, TIE_Z[3] + 0.08), (0.03, -0.04, TIE_Z[3]), 30, "cut"),               # ties in the gap at the cut end
    (T_ONE - 0.01, (-0.28, -0.24, TIE_Z[3] + 0.07), (0.03, -0.04, TIE_Z[3]), 30),
    (T_ONE, (TX - 0.34, -0.28, 0.27), (TX - 0.01, -0.02, 0.12), 34, "cut"),                    # (T) one tie: nailed into the stud
    (T_OTHER - 0.01, (TX - 0.31, -0.26, 0.25), (TX - 0.01, -0.02, 0.12), 36),
    (T_OTHER, (TX - 0.36, -0.30, 0.20), (TX - 0.02, -0.05, 0.09), 34, "cut"),                 # the other end in the mortar joint
    (T_HUND - 0.01, (TX - 0.33, -0.28, 0.19), (TX - 0.02, -0.05, 0.09), 36),
    (T_HUND, (2.4, -6.6, 1.3), (2.6, 0.0, 1.1), 24, "cut"),                                    # hundreds: X-ray, every tie glows
    (T_BUT - 0.01, (2.2, -5.9, 1.3), (2.6, 0.0, 1.1), 24),
    (T_BUT, (-0.55, -0.40, 1.45), (0.0, -0.05, 1.25), 30, "cut"),                              # the gap, from the cut end
    (T_GAP - 0.01, (-0.42, -0.30, 1.40), (0.0, -0.03, 1.28), 32),
    (T_GAP, (-0.22, -0.12, 1.33), (0.0, -0.025, 1.30), 36, "cut"),                             # 1 inch
    (T_BEC - 0.01, (-0.20, -0.11, 1.33), (0.0, -0.025, 1.30), 38),
    (T_BEC, (SX + 0.36, -0.20, 0.17), (SX + 0.04, 0.0, 0.03), 40, "cut"),                             # (S) sponge brick
    (T_STORM - 0.01, (SX + 0.30, -0.15, 0.14), (SX + 0.05, 0.0, 0.03), 44),
    (T_STORM, (-1.2, -4.4, 1.2), (1.2, 0.0, 1.2), 26, "cut"),                                  # storm on the wall
    (T_THRU - 0.01, (-1.0, -4.0, 1.2), (1.2, 0.0, 1.2), 26),
    (T_THRU, (0.10, -0.80, 1.55), (0.45, -0.03, 1.25), 30, "cut"),                             # drops on the back of the brick, run down
    (T_IF - 0.01, (0.15, -0.72, 1.25), (0.45, -0.03, 0.95), 30),
    (T_IF, (-0.50, -0.40, 1.30), (0.0, -0.05, 1.20), 32, "cut"),                               # what if it touched: the gap closes
    (T_SOAK2 - 0.01, (-0.48, -0.38, 1.28), (0.0, -0.05, 1.20), 32),
    (T_SOAK2, (0.9, 1.75, 0.85), (0.9, 0.0, 0.60), 30, "cut"),                                 # inside: wet + rot from the bottom
    (T_INSTEAD - 0.01, (0.9, 1.45, 0.65), (0.9, 0.0, 0.45), 30),
    (T_INSTEAD, (-0.05, -0.75, 0.75), (0.25, -0.04, 0.25), 28, "cut"),                         # down the gap to the bottom
    (T_FLASH - 0.01, (-0.10, -0.62, 0.20), (0.22, -0.05, -0.12), 30),
    (T_FLASH, (-0.18, -0.48, 0.06), (0.18, -0.06, -0.17), 32, "cut"),                         # flashing sends it out the weep
    (T_WEEP - 0.01, (-0.12, -0.50, 0.0), (0.20, -0.07, -0.17), 32),
    (T_WEEP, (0.85, -0.95, -0.02), (0.75, -0.10, -0.15), 30, "cut"),                           # weep holes from the outside
    (T_PLUG - 0.01, (0.80, -0.82, -0.04), (0.70, -0.10, -0.15), 32),
    (T_PLUG, (0.92, -0.75, -0.05), (0.80, -0.10, -0.15), 32, "cut"),                           # plugged
    (T_FILL, (0.02, -0.62, 0.30), (0.28, -0.04, -0.04), 30, "cut"),                           # mortar fills the gap, water trapped
    (T_IS - 0.01, (0.06, -0.55, 0.24), (0.28, -0.04, -0.04), 32),
    (T_IS, (-2.4, -6.0, 1.6), (2.2, 0.0, 1.1), 26, "cut"),                                     # CTA: the house, x-ray on "wood house"
    (DUR, (-3.8, -9.0, 2.2), (2.6, 0.0, 1.2), 26),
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
bake_scalar(cam_d, "dof.aperture_fstop", [(max(8.0, min(16.0, 6.0 * (cl - ct).length)) if (cl - ct).length < 1.2 else max(4.0, min(16.0, 2.2 * (cl - ct).length))) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False; o_.visible_transmission = False
        except Exception: pass
emitter_off(*EMITTERS)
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
linearize_all()
# ================= simulations =================
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(T_DROP) - 3), min(FRAMES, F(T_IS) + 2))
print("[fx] fluid not used: the only water is thin films/beads inside a 1 in gap + a slow level rise; beads + a growing water volume show it, see run-log")
# ================= export =================
def BR(x, y, z):
    """a point on the brick veneer: follows the pivot (coat explode, tip, touch)."""
    def f(t):
        ry = PIV_RX(t); yy, zz = y - Y_BR0, z - ZL
        return (x, Y_BR0 + PIV_Y(t) + yy * math.cos(ry) - zz * math.sin(ry), ZL + yy * math.sin(ry) + zz * math.cos(ry))
    return f
AP = {"brick": BR(1.1, Y_BR0 - 0.002, 1.55), "brickcut": BR(0.0, (Y_BR0 + Y_BR1) / 2, 1.0), "frame": (STUDX[2] + SW / 2, -0.02, 1.7), "roof": (2.0, -0.4, HZ + 0.5),
      "floor": (1.2, 0.5, 0.02), "ledge": (0.0, (Y_BR0 + Y_WR) / 2 - 0.03, ZL - 0.03), "ledgefar": (2.2, Y_BR0 - 0.02, ZL - 0.05), "dimbrick": (-0.012, (Y_BR0 + Y_BR1) / 2, 1.10),
      "tie": (0.019, (Y_WR + Y_BR1) / 2, TIE_Z[3]), "ttie": (TX, (Y_WR + Y_BR1) / 2, zbj), "tnail": (TX, Y_WR - 0.003, zbj + 0.05), "tstud": (TX - SW / 2, SD / 2, 0.17),
      "tjoint": (TX - 0.08, Y_BR0 + 0.002, zbj), "gap": (0.0, (Y_BR1 + Y_WR) / 2, 1.30), "dimgap": (-0.012, (Y_BR1 + Y_WR) / 2, 1.30),
      "wrap": (0.0, Y_WR, 1.285), "sheathing": (0.0, Y_SH0 / 2, 1.55), "stud": (0.0, SD / 2, 1.62), "sponge": (SX, -BD / 2, 0.03), "spongeback": (SX + 0.05, BD / 2, 0.03),
      "seep": (0.4, Y_BR1 + 0.003, 1.3), "osbin": (0.62, 0.002, 0.30), "rot": (0.62, 0.002, 0.15),
      "flashing": (0.1, (Y_BR1 + Y_WR) / 2, ZL + 0.004), "flashup": (0.0, Y_WR, ZL + 0.15), "weep": (W0, Y_BR0, ZL + MJ + BH / 2), "weep2": (WEEPX[1], Y_BR0, ZL + MJ + BH / 2),
      "plug": (WEEPX[1], Y_BR0 - 0.002, ZL + MJ + BH / 2), "fill": (0.25, (Y_BR1 + Y_WR) / 2, ZL + 0.05), "pool": (0.25, (Y_BR1 + Y_WR) / 2, ZL + 0.3),
      "house": (2.6, Y_BR0, 1.4), "tip": BR(0.0, Y_BR0, 2.1), "brickgap": BR(0.0, Y_BR1 - 0.03, 1.36)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "xray": [round(T_WOOD, 3), round(T_COAT, 3)], "coat": round(T_COAT, 3),
          "pull": [round(T_PULL + 0.04 + 0.032 * (NC - 1 - k), 3) for k in range(0, NC, 4)], "rebuild": [round(T_REBC[k], 3) for k in range(0, NC, 4)],
          "tip": [round(T_SO, 3), round(T_THIN, 3)], "ties": round(T_TIES, 3), "nail": round(T_NAIL, 3), "bed": round(T_BURY, 3), "upbrick": round(T_MORTAR + 0.3, 3),
          "hundreds": round(T_HUND, 3), "gap": round(T_NEVER, 3), "inch": round(T_INCH, 3), "soak": [round(T_SOAK, 3), round(T_SPONGE + 0.6, 3)],
          "storm": round(T_STORM, 3), "seep": round(T_THRU, 3), "touch": round(T_TOUCHED, 3), "wet": round(T_SOAK2, 3), "rot": round(T_ROT, 3),
          "release": round(T_INSTEAD, 3), "flash": round(T_FLASH, 3), "weeps": round(T_HOLES, 3), "plug": round(T_PLUG, 3), "drop": round(T_DROP, 3),
          "water": round(T_WATER2, 3), "xray2": [round(T_WOOD2, 3), round(T_COAT2, 3)], "courses": NC}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # Rizky 5 Dec 2026 retrofit (pbr textures, sun, shake)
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
