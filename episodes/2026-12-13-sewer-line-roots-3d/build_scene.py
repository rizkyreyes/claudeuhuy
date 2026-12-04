# How tree roots get into your sewer pipe (3d-70): "The tree in your yard can find your sewer pipe by following the moisture leaking out of it."
# Yard cut in section (plane y = 0; camera at -y): house with a basement on the left (foundation wall, slab, floor drain), lawn, a tree
# in the middle with its root system in the soil, the street on the right with the city sewer main. The clay lateral (half cut, short
# sections with bell joints) runs from under the basement slab through the wall and slopes down to the main. One joint near the tree has
# shifted and cracked: wastewater moisture seeps out (a blue plume in the soil + mist particles), a thin root grows to it (animated
# curve), slips in, branches into a mat inside the pipe and pries the joint wider; paper bits catch on the mat, the water backs up,
# rises in the floor drain and spills onto the basement floor (Mantaflow on the laptop). A cutter head clears the roots (cut chunks =
# rigid body), the roots regrow, a liner slides in / a new plastic section replaces the cracked one.
# Illustrative, 1 unit = 1 cm, distances compressed. Generic parts, no brand, no text, no people.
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

# =====================================================================================================
# ================= sewer-line-roots-3d: yard section, clay lateral, roots =================
# =====================================================================================================
PR_OUT, PR_IN = 7.0, 5.9          # clay pipe (4-inch class, drawn a bit fat)
BELL_R, BELL_L = 9.6, 10.0
XA, ZA = -340.0, -150.0           # under the floor drain
XW = -260.0                       # foundation wall
XM, ZM, RM = 470.0, -215.0, 26.0  # city main (axis along y)
XB_ = XM - RM + 2.0               # lateral end at the main
def pz(x): return ZA + (x - XA) * (ZM + 6.0 - ZA) / (XB_ - XA)     # pipe centre height along the slope
SLOPE = math.atan2(ZM + 6.0 - ZA, XB_ - XA)
JX = 100.0; JZ = pz(JX)            # the leaky joint
JOINTS = [x for x in range(-200, 440, 60)]
TREE_X = 40.0
T_PREV0, T_PREV1 = cue("once") - 0.1, cue("heres") - 0.1           # hook preview: roots inside, backup in the basement
T_SHIFT = cue("shifts")
T_ROOT0, T_ROOT1 = cue("a5"), cue("inside2") + 0.1
T_MAT0, T_MAT1 = cue("branches") - 0.1, cue("thickens") + 0.4
T_PRY = cue("pries")
T_BLOCK = cue("blocked")
T_CUT0, T_CUT1 = cue("cutting") - 0.1, cue("clears") + 0.1
T_REG0, T_REG1 = cue("grow") - 0.1, cue("gap3") + 0.3
T_LIN0, T_LIN1 = cue("sealing") - 0.1, cue("inside4") + 0.3
T_PVC = cue("plastic") - 0.15
def mat_grow(t):
    """0..1 growth of the root mat inside the pipe."""
    if T_PREV0 <= t < T_PREV1: return 1.0
    if t < T_MAT0: return 0.0
    if t < T_CUT1: return min(1.0, ease((t - T_MAT0) / (T_MAT1 - T_MAT0)))
    if t < T_REG0: return 0.0
    if t < T_LIN0: return 0.65 * ease((t - T_REG0) / (T_REG1 - T_REG0))
    return 0.0
def mat_thick(t):
    if T_PREV0 <= t < T_PREV1: return 1.0
    if t < cue("thickens"): return 0.55
    return 0.55 + 0.45 * ease((t - cue("thickens")) / 1.2)
def joint_open(t):
    """bell offset 0..1 (1 = pried wide)."""
    if t < T_SHIFT - 0.1: return 0.0 if not (T_PREV0 <= t < T_PREV1) else 0.45
    if t < T_PRY: return 0.45 * ease((t - T_SHIFT + 0.1) / 0.6)
    if t < T_PVC: return 0.45 + 0.55 * ease((t - T_PRY) / 0.9)
    return 0.0
def backup_front(t):
    """x of the backed-up water front (from the mat toward the house); None = no backup."""
    if T_PREV0 <= t < T_PREV1: return XA - 20
    if T_BLOCK - 0.2 <= t < T_CUT1: return JX - 6 - (JX - 6 - XA + 20) * ease((t - T_BLOCK + 0.2) / (cue("go") - T_BLOCK + 0.2))
    return JX + 999
def drain_rise(t):
    """0..1 water rising in the floor drain + puddle on the slab."""
    if T_PREV0 <= t < T_PREV1: return ease((t - T_PREV0 - 2.4) / 1.4) if t > T_PREV0 + 2.4 else 0.0
    if cue("sewage2") - 0.2 <= t < T_CUT1: return ease((t - cue("sewage2") + 0.2) / (cue("drain2") - cue("sewage2")))
    return 0.0
def liner_x(t):
    if t < T_LIN0: return XA - 50
    if t < T_PVC - 0.2: return XA - 20 + (XB_ - XA + 40) * ease((t - T_LIN0) / (T_LIN1 - T_LIN0))
    return XA - 50

# ================= materials =================
M_CLAY, B_CLAY = mat("Clay", (0.62, 0.30, 0.16), rough=0.6, noise=0.8, emit_rgb=GOLD)
M_CLAYCUT = mat("ClayCut", (0.78, 0.48, 0.30), rough=0.7)[0]
M_PVC, B_PVC = mat("PVC", (0.92, 0.93, 0.92), rough=0.3, emit_rgb=GREEN)
M_MAIN = concrete_mat("MainConcrete", (0.45, 0.45, 0.44), 0.1)[0]
M_CONC = concrete_mat("Concrete", (0.60, 0.60, 0.58), 0.05)[0]
M_ASPH = concrete_mat("Asphalt", (0.10, 0.10, 0.11), 0.3)[0]
M_SIDING = mat("Siding", (0.80, 0.78, 0.72), rough=0.6)[0]
M_TRIM = mat("Trim", (0.95, 0.95, 0.95), rough=0.4)[0]
M_WINDOW = mat("Window", (0.15, 0.22, 0.30), rough=0.05, metallic=0.3)[0]
M_GRASS = mat("Lawn", (0.20, 0.38, 0.12), rough=0.85, noise=0.8)[0]
M_BLADE = mat("GrassBlade", (0.22, 0.45, 0.14), rough=0.8)[0]
M_BARK = mat("Bark", (0.30, 0.20, 0.13), rough=0.85, noise=1.2)[0]
M_LEAF = mat("Leaves", (0.16, 0.36, 0.12), rough=0.8, noise=0.25)[0]
M_ROOT, B_ROOT = mat("Root", (0.52, 0.38, 0.24), rough=0.8, emit_rgb=GOLD)
M_THIN, B_THIN = mat("ThinRoot", (0.82, 0.70, 0.52), rough=0.7, emit_rgb=GOLD)
M_MAT, B_MAT = mat("RootMat", (0.72, 0.58, 0.40), rough=0.75, emit_rgb=RED)
M_PAPER = mat("Paper", (0.85, 0.83, 0.78), rough=0.9)[0]
M_SEW, B_SEW = mat("Sewage", (0.16, 0.12, 0.06), rough=0.08, emit_rgb=(0.45, 0.32, 0.12)); B_SEW.inputs["Emission Strength"].default_value = 0.08
M_FLOW, B_FLOW = mat("FlowWater", (0.06, 0.20, 0.45), rough=0.08, emit_rgb=CYAN); B_FLOW.inputs["Emission Strength"].default_value = 0.5
M_PLUME, PLUME_EM, PLUME_MX = ghost_mat("Moisture", (0.35, 0.75, 1.0), alpha=0.0)
M_CRACK, B_CRACK = emit_mat("CrackRed", RED, 0.0)
M_STEEL, B_STEEL = mat("Cutter", (0.70, 0.71, 0.74), rough=0.25, metallic=1.0, emit_rgb=CYAN)
M_LINER, B_LINER = mat("Liner", (0.35, 0.55, 0.85), rough=0.35, emit_rgb=CYAN)
M_GRATE = mat("Grate", (0.25, 0.25, 0.27), rough=0.35, metallic=1.0)[0]
M_BACKD, B_BACKD = mat("Backdrop", (0.015, 0.02, 0.035), rough=0.9, emit_rgb=(0.04, 0.09, 0.16)); B_BACKD.inputs["Emission Strength"].default_value = 0.4
M_CLEAR = ghost_mat("Clear", (0, 0, 0), alpha=0.0)[0]
M_BASEW = mat("BasementWall", (0.55, 0.55, 0.53), rough=0.8, noise=0.3)[0]
def soil_mat():
    m, nt, b = new_mat("Soil"); N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.06; nz.inputs["Detail"].default_value = 8.0; L.new(geo.outputs["Position"], nz.inputs["Vector"])
    zz = MATH(nt, "ADD", sep.outputs["Z"], MATH(nt, "MULTIPLY", nz.outputs["Fac"], 16.0))
    top = MATH(nt, "GREATER_THAN", zz, -36.0)
    c1 = mix_rgb(nt, nz.outputs["Fac"], (0.34, 0.24, 0.15), (0.46, 0.33, 0.21))
    L.new(mix_rgb(nt, top, c1, (0.16, 0.11, 0.07)), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.92
    return m, b
M_SOIL, B_SOIL = soil_mat()
def xclip_mat(name, base_rgb, emit_rgb, emit, xkeys, keep_below=True, rough=0.2):
    """visible where object x < X(t) (keep_below) else transparent: used for growing water / the liner."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    b.inputs["Base Color"].default_value = (*base_rgb, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); b.inputs["Emission Strength"].default_value = emit
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    X = VALUE(nt, name + "X", xkeys)
    vis_ = MATH(nt, "LESS_THAN" if keep_below else "GREATER_THAN", sep.outputs["X"], X)
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(vis_, mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(b.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "HASHED"
    except Exception: pass
    return m, b
def thin(keys, eps=1e-3):
    out = []
    for i, (t, v) in enumerate(keys):
        if i == 0 or i == len(keys) - 1 or abs(v - keys[i - 1][1]) > eps or abs(v - keys[i + 1][1]) > eps: out.append((t, v))
    return out

# ================= the set =================
SOIL = box("Soil", -900, 1100, 0, 300, -900, 0, M_SOIL)
def hole(target, o):
    o.hide_render = True; o.display_type = "WIRE"; boolean(target, o); return o
hole(SOIL, box("BasementCut", -430, -250, -1, 282, -130, 10, None))
hole(SOIL, box("SlabCut", -430, -250, -1, 282, -140, -130, None))
hole(SOIL, box("WallCut", -270, -250, -1, 282, -140, 10, None))
# pipe tunnel through the soil + the main
def pipe_pts(x0, x1, n=2): return [Vector((x0 + (x1 - x0) * i / (n - 1), 0, pz(x0 + (x1 - x0) * i / (n - 1)))) for i in range(n)]
hole(SOIL, mesh_obj("PipeTunnel", sweep_bm(pipe_pts(XA, XB_ + 4), [BELL_R + 0.3] * 2, 24, cap=True), None))
hole(SOIL, cyl("MainTunnel", RM + 0.5, 320, "Y", (XM, 150, ZM), None, seg=48))
hole(SOIL, cyl("DrainTunnel", 6.5, 30, "Z", (XA, 0, -140), None, seg=24))
# house: basement slab, foundation wall, back wall, siding above grade, a window; floor drain
box("Slab", -430, -250, 0, 282, -140, -130, M_CONC)
box("Foundation", -270, -250, 0, 282, -140, 20, M_CONC)
box("BasementBack", -430, -250, 280, 290, -140, 20, M_BASEW)
box("HouseWall", -430, -250, 0, 282, 20, 300, M_SIDING)
box("HouseWindow", -400, -320, -0.5, 4, 120, 210, M_WINDOW)
box("HouseTrim", -406, -314, -0.3, 2, 114, 120, M_TRIM)
cyl("FloorDrainPipe", 5.0, 20, "Z", (XA, 4.0, -141), M_PVC, seg=24)
GRATE = cyl("FloorDrainGrate", 8.0, 1.0, "Z", (XA, 0, -129.6), M_GRATE, seg=32)
hole(bpy.data.objects["Slab"], cyl("SlabDrainHole", 6.0, 20, "Z", (XA, 0, -135), None, seg=24))
# lawn, street, curb
box("Lawn", -250, 380, 0, 300, -4, 0, M_GRASS)
box("Curb", 380, 395, 0, 300, -20, 6, M_CONC)
box("Street", 395, 560, 0, 300, -16, -2, M_ASPH)
LAWNSURF = box("LawnTop", -250, 378, 2, 300, 0, 0.2, M_GRASS)
BLADE = obj_from("Blade", sphere_mesh("BladeMesh", 0.8, 1), M_BLADE); BLADE.scale = (0.35, 0.35, 3.5); BLADE.location = (0, 0, -900)
fx.scatter(LAWNSURF, BLADE, density=0.035, scale_min=0.6, scale_max=1.4, seed=4)
# the main (concrete ring, half-filled)
MAINR = revolve("Main", tube_prof(RM - 3.5, RM, 0, 300), M_MAIN, ang=2 * math.pi, seg=48); MAINR.rotation_euler = (math.radians(-90), 0, 0); MAINR.location = (XM, 0, ZM)
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=RM - 3.6)
geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, -6, 0), plane_no=(0, 1, 0), clear_outer=True)
for v in bm.verts: v.co = Vector((v.co.x, 0, v.co.y))
mw = mesh_obj("MainWater", bm, M_FLOW); mw.location = (XM, -0.2, ZM); mw.rotation_euler = (0, 0, 0)

# ================= the clay lateral (half cut) =================
PIPE_PTS = pipe_pts(XA, XB_)
seg_o = mesh_obj("ClayPipe", sweep_bm(PIPE_PTS, [PR_OUT, PR_OUT], 32, cap=False), [M_CLAY, M_CLAYCUT])
bm = bmesh.new(); bm.from_mesh(seg_o.data); cut_front(bm, 0.0, fill=False); bm.to_mesh(seg_o.data); bm.free()
solidify(seg_o, PR_OUT - PR_IN)
try: seg_o.modifiers["Solid"].material_offset_rim = 1; seg_o.data.shade_smooth()
except Exception: pass
DRISER = mesh_obj("DrainRiser", sweep_bm([Vector((XA, 0, ZA)), Vector((XA, 0, -140))], [PR_OUT, PR_OUT], 24, cap=False), [M_CLAY, M_CLAYCUT])
bm = bmesh.new(); bm.from_mesh(DRISER.data); cut_front(bm, 0.0, fill=False); bm.to_mesh(DRISER.data); bm.free(); solidify(DRISER, PR_OUT - PR_IN)
# bells (joints): half lathes aligned with the slope
BELLS = {}
for jx in JOINTS:
    o = revolve(f"Bell{jx}", tube_prof(PR_OUT - 0.2, BELL_R, -BELL_L / 2, BELL_L / 2), M_CLAY, ang=math.pi, seg=40, sec_mat=M_CLAYCUT)
    o.location = (jx, 0, pz(jx)); o.rotation_euler = (0, math.pi / 2 - SLOPE, 0)
    # revolve makes y >= 0 around the local z axis; rotate about the pipe axis so the cut stays at y = 0
    BELLS[jx] = o
JB = BELLS[JX]
bake_loc(JB, lambda t: (JX + 0.8 * joint_open(t), 0, JZ - 2.2 * joint_open(t)))
bake_rot(JB, lambda t: (0, math.pi / 2 - SLOPE + math.radians(9) * joint_open(t), 0))
glow(B_CLAY, pulse(cue("clay") - 0.05, 1.2, hold=0.7, down=0.5) + pulse(cue("solid") - 0.05, 1.0, hold=0.8, down=0.5))
CRACK = box("JointCrack", -BELL_R - 0.3, BELL_R + 0.3, -0.4, 0.2, -0.35, 0.35, M_CRACK)
CRACK.parent = JB; CRACK.matrix_parent_inverse = Matrix.Identity(4); CRACK.location = (0, -0.1, -BELL_L / 2 - 0.4)
glow(B_CRACK, [(0, 0.0), (T_SHIFT - 0.05, 0.0), (T_SHIFT + 0.2, 3.5), (cue("cracks") + 0.6, 1.5), (cue("gap") - 0.05, 2.5), (cue("gap") + 0.15, 3.5), (cue("gap") + 0.8, 2.5),
                   (cue("gap2") - 0.05, 2.5), (cue("gap2") + 0.15, 3.5), (cue("gap2") + 0.8, 2.5), (T_PRY, 2.5), (T_PRY + 0.3, 4.5), (T_PRY + 1.0, 3.0), (T_PVC - 0.05, 3.0), (T_PVC, 0.0)])
windows(CRACK, [(T_PREV0, T_PREV1), (T_SHIFT - 0.1, T_PVC)])
# new plastic section at the bad joint (the second lasting fix)
PVC = mesh_obj("PVCSection", sweep_bm(pipe_pts(JX - 58, JX + 58), [PR_OUT + 0.2] * 2, 32, cap=False), [M_PVC, M_CLAYCUT])
bm = bmesh.new(); bm.from_mesh(PVC.data); cut_front(bm, 0.0, fill=False); bm.to_mesh(PVC.data); bm.free(); solidify(PVC, 1.3)
windows(PVC, [(T_PVC, DUR)]); windows(JB, [(0.0, T_PVC)])
glow(B_PVC, pulse(T_PVC + 0.05, 1.5, hold=0.6, down=0.6))

# ================= wastewater: thin flowing layer at the pipe bottom; backup fill; floor drain + puddle =================
FLOW_PTS = [p + Vector((0, 0, -PR_IN + 1.6)) for p in PIPE_PTS]
FLOW = mesh_obj("Flow", sweep_bm(FLOW_PTS, [1.6, 1.6], 20, cap=True), M_FLOW)
bm = bmesh.new(); bm.from_mesh(FLOW.data); cut_front(bm, 0.0, fill=True); bm.to_mesh(FLOW.data); bm.free()
glow(B_FLOW, [(0, 0.5), (cue("wastewater") - 0.05, 0.5), (cue("wastewater") + 0.2, 2.0), (cue("gap") + 0.6, 0.6), (cue("flow") - 0.05, 0.6), (cue("flow") + 0.2, 1.4), (cue("slows") + 0.6, 0.3)])
BK_KEYS = thin([(t, backup_front(t)) for t in TS])
M_BK, B_BK = xclip_mat("BackupFill", (0.16, 0.12, 0.06), (0.45, 0.32, 0.12), 0.1, [(t, 0.0) for t, v in []] or [(0, -9999.0)], keep_below=False, rough=0.1)
# the backup fills the pipe interior on the house side of the mat: visible where x > front
nt = M_BK.node_tree; xv = next(n for n in nt.nodes if n.type == "VALUE")
for t, v in BK_KEYS: xv.outputs[0].default_value = v; xv.outputs[0].keyframe_insert("default_value", frame=F(t))
BKF = mesh_obj("BackupFillMesh", sweep_bm(pipe_pts(XA, JX - 6), [PR_IN - 0.1] * 2, 28, cap=True), M_BK)
bm = bmesh.new(); bm.from_mesh(BKF.data); cut_front(bm, 0.0, fill=True); bm.to_mesh(BKF.data); bm.free()
# limit the fill to x < JX - 6 by the mesh itself; the shader hides x < front (the front moves toward the house)
DRW = cyl("DrainWater", 4.9, 1.0, "Z", (0, 0, 0.5), M_SEW, seg=24)
bake_loc(DRW, lambda t: (XA, 2.0, ZA)); bake_scale(DRW, lambda t: (1, 1, max(0.01, 20.5 * min(1.0, drain_rise(t) * 1.6))))
PUD = cyl("BasementPuddle", 1.0, 0.6, "Z", (0, 0, 0), M_SEW, seg=48)
bake_loc(PUD, lambda t: (XA + 10, 60, -129.6)); bake_scale(PUD, lambda t: ((max(0.01, 85 * max(0.0, drain_rise(t) * 1.6 - 0.6) / 1.0),) * 2) + (1,))
# paper bits catching on the mat
PAPERS = []
random.seed(5)
for k in range(9):
    o = rbox(f"Paper{k}", -1.6, 1.6, -1.2, 1.2, -0.2, 0.2, 0.15, M_PAPER, seg=1); PAPERS.append(o)
    t_in = cue("catches") - 0.6 + 0.28 * k; stop = JX - 7 - 2.6 * k
    def px(t, t_in=t_in, stop=stop):
        if t < t_in: return XA + 30
        return min(stop, XA + 30 + 260 * (t - t_in))
    bake_loc(o, lambda t, px=px, k=k: (px(t), 1.0 + 0.8 * math.sin(k), pz(px(t)) - PR_IN + 2.6 + 0.6 * (k % 3)))
    o.rotation_euler = (random.random(), random.random(), random.random())
    windows(o, [(t_in, T_CUT1)])

# ================= the tree + roots =================
TR = lathe("Trunk", [(0.0, -10), (22.0, -10), (16.0, 20), (11.0, 140), (8.0, 230), (0.0, 232)], M_BARK, ang=2 * math.pi, seg=32, loc=(TREE_X, 60, 0))
for k, (cx, cy, cz, rr) in enumerate(((TREE_X, 60, 260, 70), (TREE_X - 50, 50, 225, 50), (TREE_X + 55, 70, 230, 55), (TREE_X + 10, 40, 320, 52), (TREE_X - 20, 80, 300, 48))):
    lf = obj_from(f"Canopy{k}", sphere_mesh(f"CanopyMesh{k}", rr, 3), M_LEAF); lf.location = (cx, cy, cz)
def curve_obj(name, pts, depth, m_, order=3):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = depth; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for p_, (x, y, z) in zip(sp.points, pts): p_.co = (x, y, z, 1.0)
    sp.order_u = min(order, len(pts)); sp.use_endpoint_u = True
    o = bpy.data.objects.new(name, cu); CL.objects.link(o); cu.materials.append(m_); return o, cu
def grow(cu, keys):
    for t, v in keys: cu.bevel_factor_end = max(0.0, min(1.0, v)); cu.keyframe_insert("bevel_factor_end", frame=F(t))
ROOTS = []
random.seed(13)
BIG = [((TREE_X - 10, -3, -6), (-60, -3, -50), (-140, -2.5, -80), (-200, -2.5, -100)),
       ((TREE_X + 12, -3, -6), (90, -3, -55), (150, -2.5, -80), (230, -2.5, -95)),
       ((TREE_X, -3.5, -6), (20, -3, -70), (-10, -2.5, -110), (-40, -2.5, -128)),
       ((TREE_X + 6, -3.5, -6), (64, -3, -70), (72, -2.5, -110), (70, -2.5, -138)),
       ((TREE_X - 4, -3, -6), (-10, -3, -40), (-70, -2.5, -45), (-120, -2.5, -70))]
for k, pts in enumerate(BIG):
    o, cu = curve_obj(f"Root{k}", pts, 3.2 - 0.35 * k, M_ROOT)
    try: cu.taper_radius_mode = "MULTIPLY"
    except Exception: pass
    ROOTS.append(o)
    for j in range(3):                                    # small side roots
        a = Vector(pts[1 + (j % 2)]); b = a + Vector((random.uniform(-40, 40), 0.8, random.uniform(-40, -10)))
        curve_obj(f"Root{k}_{j}", [tuple(a), tuple(a.lerp(b, 0.5) + Vector((random.uniform(-8, 8), 0, 0))), tuple(b)], 1.0, M_ROOT)
# the thin root: from the tip of root 3 to the top of the cracked joint, grows 31.4-34.6 s
TP = [(70, -2.5, -138), (78, -2.2, -150), (88, -1.8, -162), (97, -1.2, JZ + 10), (JX + 1, 0.8, JZ + 3.5)]
THIN, THINC = curve_obj("ThinRoot", TP, 0.9, M_THIN)
grow(THINC, [(0, 0.0), (T_PREV0 - 0.05, 0.0), (T_PREV0, 1.0), (T_PREV1 - 0.05, 1.0), (T_PREV1, 0.0), (T_ROOT0, 0.0)] + [(T_ROOT0 + (T_ROOT1 - T_ROOT0) * i / 8, ease(i / 8)) for i in range(1, 9)]
     + [(T_PVC - 0.05, 1.0), (T_PVC, 0.0)])
glow(B_THIN, pulse(cue("thin") - 0.05, 1.6, hold=2.0, down=0.6))
# the mat inside the pipe: curly root curves along the inside of the back half around the joint
MAT = []
random.seed(31)
for k in range(16):
    x0 = JX + random.uniform(-3, 3); pts = []
    dirn = -1 if k % 3 else 1
    for i in range(6):
        x = x0 + dirn * i * random.uniform(4, 8); a = random.uniform(0.15, 2.95)
        r_ = PR_IN * random.uniform(0.25, 0.85)
        pts.append((x, max(0.3, r_ * math.sin(a)), pz(x) + r_ * math.cos(a) * 0.9))
    o, cu = curve_obj(f"Mat{k}", pts, 0.45, M_MAT, order=4); MAT.append((o, cu))
for o, cu in MAT:
    gk = thin([(t, mat_grow(t)) for t in TS]); grow(cu, gk)
    for t, v in thin([(t, mat_thick(t)) for t in TS]): cu.bevel_depth = 0.6 * v; cu.keyframe_insert("bevel_depth", frame=F(t))
glow(B_MAT, pulse(cue("mat") - 0.05, 1.2, hold=0.8, down=0.5) + pulse(cue("blocked") - 0.05, 1.5, hold=0.8, down=0.6))
# moisture plume out of the joint (ghost sphere + mist particles)
PL = obj_from("MoisturePlume", sphere_mesh("PlumeMesh", 1.0, 3), M_PLUME); PL.location = (JX, 2.0, JZ + 4)
def plume_s(t):
    if T_PREV0 <= t < T_PREV1: return 0.0
    if t < cue("moisture2") - 0.2: return 0.01
    if t < T_ROOT0: return 3.0 + 25.0 * ease((t - cue("moisture2") + 0.2) / (cue("signal") - cue("moisture2") + 0.2))
    return max(0.01, 28.0 * (1 - ease((t - T_ROOT0) / (T_ROOT1 - T_ROOT0))))
bake_scale(PL, lambda t: (plume_s(t) * 1.25, 0.4 * plume_s(t), plume_s(t)))
ghost_keys(PLUME_EM, PLUME_MX, [(0, 0.0, (0.35, 0.75, 1.0)), (cue("moisture2") - 0.2, 0.0, (0.35, 0.75, 1.0)), (cue("moisture2") + 0.3, 0.12, (0.35, 0.75, 1.0)), (cue("signal"), 0.16, (0.45, 0.85, 1.0)), (T_ROOT1, 0.0, (0.35, 0.75, 1.0))])
glow(B_SOIL, [(0, 0.0)])
MIST = cyl("MistEmitter", 3.0, 2.0, "Z", (JX, 1.5, JZ + 7), M_CLEAR, seg=12)
pmm = fx.particles(MIST, "dust", F(cue("seep") - 0.2), F(cue("signal") + 1.0), count=220)
particle_mat(pmm, emit_mat("MistDot", (0.55, 0.85, 1.0), 3.0)[0], 0.35, 14.0, 50, -0.02)
windows(MIST, [(cue("seep") - 0.3, cue("a5") + 1.0)])
EMITTERS = [MIST]

# ================= the cutter, cut chunks (rigid), the liner =================
CUT = empty("Cutter")
def cutter_x(t):
    if t < T_CUT0: return XA - 30
    return min(JX + 30, XA + (JX + 30 - XA) * ease((t - T_CUT0) / (T_CUT1 - T_CUT0 + 0.6)))
bake_loc(CUT, lambda t: (cutter_x(t), 0.5, pz(cutter_x(t))))
bake_rot(CUT, lambda t: (math.radians(1500) * t, SLOPE, 0))
for k in range(3):
    bl = rbox(f"CutterBlade{k}", -1.2, 1.2, -0.6, 0.6, 0, PR_IN - 0.6, 0.2, M_STEEL); bl.parent = CUT; bl.matrix_parent_inverse = Matrix.Identity(4)
    bl.rotation_euler = (math.radians(120 * k), 0, 0)
CABLE = mesh_obj("CutterCable", sweep_bm(pipe_pts(XA - 30, JX + 30), [0.6, 0.6], 10, cap=True), M_STEEL)
M_CAB = xclip_mat("CableClip", (0.55, 0.55, 0.58), CYAN, 0.0, thin([(t, cutter_x(t)) for t in TS]), keep_below=True, rough=0.3)[0]
CABLE.data.materials[0] = M_CAB
windows(CUT, [(T_CUT0, T_CUT1 + 0.8)]); windows(CABLE, [(T_CUT0, T_CUT1 + 0.8)])
glow(B_STEEL, pulse(T_CUT1 - 0.4, 2.0, hold=0.5, down=0.4))
CHUNKS = []
random.seed(41)
for k in range(7):
    x = JX - 18 + 6 * k
    ch = rbox(f"RootChunk{k}", -1.6, 1.6, -0.7, 0.7, -0.7, 0.7, 0.3, M_MAT, seg=1); ch.location = (x, 1.5, pz(x) + random.uniform(-1, 2.5))
    ch.rotation_euler = (random.random(), random.random(), random.random()); CHUNKS.append(ch)
FLOORC = mesh_obj("PipeFloorCollider", sweep_bm([p + Vector((0, 0, -PR_IN + 0.4)) for p in pipe_pts(JX - 40, JX + 40)], [0.6, 0.6], 8, cap=True), None)
FLOORC.hide_render = True; FLOORC.display_type = "WIRE"
fx.rigid(CHUNKS, passive=[FLOORC], mass=0.02, friction=0.7, bounce=0.1)
T_RIG0 = T_CUT1 - 0.1
for i, ch in enumerate(CHUNKS):
    windows_r(ch, [(T_RIG0, T_REG0 + 0.4)])
    try:
        ch.rigid_body.kinematic = True; ch.rigid_body.keyframe_insert("kinematic", frame=F(T_RIG0) + 1)
        ch.rigid_body.kinematic = False; ch.rigid_body.keyframe_insert("kinematic", frame=F(T_RIG0) + 2)
    except Exception as e: print("kinematic keys skipped", e)
try: scene.rigidbody_world.substeps_per_frame = 20
except Exception: pass
M_LIN, B_LIN = xclip_mat("LinerClip", (0.35, 0.55, 0.85), CYAN, 0.25, thin([(t, liner_x(t)) for t in TS]), keep_below=True, rough=0.35)
LINER = mesh_obj("Liner", sweep_bm(pipe_pts(XA, XB_), [PR_IN - 0.15] * 2, 32, cap=False), M_LIN)
bm = bmesh.new(); bm.from_mesh(LINER.data); cut_front(bm, 0.0, fill=False); bm.to_mesh(LINER.data); bm.free(); solidify(LINER, 0.5)
windows(LINER, [(T_LIN0, T_PVC - 0.1)])
# Mantaflow: sewage rising out of the floor drain onto the slab (laptop bake)
FL_DOM = box("BackupDomain", XA - 70, XA + 70, -10, 120, -152, -90, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("BackupInflow", sphere_mesh("BackupInMesh", 3.5), None, (XA, 3.0, -136)); FL_IN.display_type = "WIRE"
T_FL0, T_FL1 = cue("sewage2") - 0.1, cue("sewage2") + 3.3
fx.fluid_domain(FL_DOM, FL_IN, eff=[bpy.data.objects["Slab"]], res=80, start=F(T_FL0), end=F(T_FL1), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try: FL_DOM.data.materials.append(M_SEW); windows(FL_DOM, [(T_FL0, T_FL1 + 0.3)])
    except Exception as e: print("fluid material skipped", e)

# ================= lights + world =================
fx.hdri("forest", strength=0.55, rotation_deg=60.0, show_background=True)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "0.6"))
area("Key", (-300, -420, 420), 300, 2.6e5 * LS, (1.0, 0.94, 0.84), (0, 0, -60))
area("Fill", (400, -380, 40), 240, 1.1e5 * LS, (0.78, 0.86, 1.0), (60, 0, -150))
area("Under", (60, -300, -300), 240, 1.2e5 * LS, (1.0, 0.92, 0.82), (60, 0, -240))
area("Basement", (-340, -150, -60), 120, 0.4e5 * LS, (1.0, 0.88, 0.7), (-340, 0, -190))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 50000
JP = (JX, 0, JZ)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (40, -640, 20), (40, 0, -60), 32),                                        # hook: yard, tree, roots, the pipe below
    (cue("moisture") + 0.3, (70, -420, -90), (80, 0, -150), 35),
    (cue("once"), (JX + 22, -95, JZ + 6), JP, 50, "cut"),                           # preview: roots inside the pipe
    (cue("sewage") - 0.1, (XA + 30, -240, -80), (XA, 0, -135), 45, "cut"),          # preview: sewage up the floor drain
    (cue("heres"), (-300, -330, -100), (-260, 0, -155), 40, "cut"),                  # the lateral: house -> main
    (cue("street"), (420, -330, -150), (440, 0, -205), 40),
    (cue("in2"), (-70, -150, pz(-60) + 30), (-60, 0, pz(-60)), 50, "cut"),                       # clay sections, joints every few feet
    (cue("feet") + 0.4, (-40, -150, pz(-20) + 30), (-20, 0, pz(-20)), 50),
    (cue("over"), (JX + 25, -120, JZ + 18), JP, 50, "cut"),                           # the joint shifts / cracks
    (cue("to2"), (90, -380, -90), (80, 0, -150), 40, "cut"),                         # the root senses the plume
    (cue("a5"), (90, -200, -140), (84, 0, -160), 45, "cut"),                          # thin root grows to the gap
    (cue("slips"), (JX + 20, -110, JZ + 10), JP, 50),
    (cue("roots2"), (JX + 40, -170, JZ + 20), (JX + 20, 0, JZ), 50, "cut"),           # can't punch through solid pipe
    (cue("inside3"), (JX + 14, -70, JZ + 4), (JX, 0, JZ - 1), 50, "cut"),             # the mat grows inside, pries the joint
    (cue("the12"), (JX - 26, -80, JZ + 6), (JX - 12, 0, pz(JX - 12) - 1), 50, "cut"), # paper catches on the mat
    (cue("then"), (-100, -540, -110), (-110, 0, -160), 36, "cut"),                    # blocked: backup runs toward the house
    (cue("sewage2") - 0.1, (XA + 30, -240, -80), (XA, 0, -135), 45, "cut"),          # sewage out of the floor drain
    (cue("cutting"), (JX - 30, -110, JZ + 10), (JX - 10, 0, JZ), 50, "cut"),           # cutter clears it
    (cue("grow") - 0.1, (JX + 14, -75, JZ + 4), (JX, 0, JZ - 1), 50, "cut"),          # roots grow back
    (cue("the20"), (40, -600, -100), (40, 0, -180), 34, "cut"),                       # liner slides in
    (cue("new"), (JX + 25, -120, JZ + 18), JP, 50, "cut"),                            # new plastic section
    (cue("has2"), (30, -760, 40), (40, 0, -70), 32, "cut"),                            # CTA
    (DUR, (20, -860, 60), (40, 0, -70), 32),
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
FSTOP = float(arg("--fstop", "0.0012"))
bake_scalar(cam_d, "dof.aperture_fstop", [max(0.02, min(0.8, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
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
else: fx.bake_rigid(max(1, F(T_RIG0) - 5), min(FRAMES, F(T_REG0) + 15))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)




# ================= export cues, events and projected anchors for the typography =================
AP = {"tree": (TREE_X + 14, 0, 120.0), "roots": (-60, -3, -60), "pipe": lambda t: (max(XA + 20, min(XB_ - 20, cam_tgt[min(FRAMES - 1, int(round(t * FPS)))].x)), 0, pz(max(XA + 20, min(XB_ - 20, cam_tgt[min(FRAMES - 1, int(round(t * FPS)))].x))) + PR_OUT),
      "joint": (JX, 0, JZ + BELL_R), "jointN": (-20.0, 0, pz(-20.0) + BELL_R), "crack": (JX, -0.2, JZ - BELL_R), "plume": (JX + 30, 0, JZ + 30), "thin": (84, -2.0, -156),
      "mat": (JX - 4, 0, JZ + 2), "paper": (JX - 14, 0, pz(JX - 14) - 3), "drain": (XA, 0, -126.0), "basement": (XA + 40, 0, -90.0), "main": (XM + RM, 0, ZM),
      "house": (-330, 0, 160.0), "liner": (-60.0, 0, pz(-60.0) + PR_OUT), "pvc": (JX - 20, 0, pz(JX - 20) + PR_OUT + 1)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "preview": RR(T_PREV0, T_PREV1), "shift": round(T_SHIFT, 3), "plume": RR(cue("moisture2") - 0.2, cue("signal")),
          "root": RR(T_ROOT0, T_ROOT1), "mat": RR(T_MAT0, T_MAT1), "pry": round(T_PRY, 3), "papers": RR(cue("catches") - 0.6, cue("catches") + 2.0), "block": round(T_BLOCK, 3),
          "backup": RR(T_BLOCK - 0.2, cue("go")), "drain_rise": RR(cue("sewage2") - 0.2, cue("drain2")), "cutter": RR(T_CUT0, T_CUT1), "chunks": round(T_RIG0, 3),
          "regrow": RR(T_REG0, T_REG1), "liner": RR(T_LIN0, T_LIN1), "pvc": round(T_PVC, 3)}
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
