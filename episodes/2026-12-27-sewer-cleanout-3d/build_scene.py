# What the capped pipe in your yard is (3d-97): "That capped pipe in your yard is a door straight into your sewer line."
# One big section at y = 0 (camera at -y): a house with a basement (floor drain, fixtures upstairs, stack, building drain under
# the slab), the yard, sidewalk and street, the sewer lateral sloping from the foundation to the city main under the street.
# The cleanout: cap, riser, combination Y angled toward the street; a snake goes down it and only turns downstream; the two-way
# branch facing the house; a clog downstream (water stands in the riser) vs in the house (riser dry); the relief cap that pops
# off so sewage spills in the yard, not the basement; a broken cap (rigid shards), rain + dirt falling in, sewer gas out.
# (POV) a separate full riser in a lawn patch, seen from above: cap off, water standing / dry.
# Illustrative, not to scale (lateral slope exaggerated). Generic, no brand, no text, no people. 1 unit = 1 cm.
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
# =====================================================================================================
# =====================================================================================================
# =====================================================================================================
TX = 4000.0
WATC = (0.25, 0.62, 1.0); HOTC = (1.0, 0.42, 0.14); AIRC = (0.75, 0.95, 1.0); CU = (0.78, 0.45, 0.28)
def wins_of(fn):
    out = []; cur = None
    for t in TS:
        v = fn(t)
        if v and cur is None: cur = t
        if not v and cur is not None: out.append((cur, t)); cur = None
    if cur is not None: out.append((cur, DUR + 1))
    return out
def key_shape(o, kb_name, fn):
    kb = o.data.shape_keys.key_blocks[kb_name]
    prefs.keyframe_new_interpolation_type = "LINEAR"
    for t, v in fn_keys(fn):
        kb.value = v; kb.keyframe_insert("value", frame=F(t))
    linearize(o.data.shape_keys)
def pipe(name, pts, r, m_, smooth=2, inner=None):
    """half pipe (back half, y >= 0) with a darker inner face so what flows inside reads"""
    pts = chaikin([Vector(p) for p in pts], smooth)
    bm = sweep_bm(pts, [r] * len(pts), 24, cap=False); cut_front(bm, 0.0, fill=False)
    o = mesh_obj(name, bm, [m_]); sd_ = solidify(o, 0.35); sd_.use_even_offset = False
    try: o.data.shade_smooth()
    except Exception: pass
    bm2 = sweep_bm(pts, [r - 0.37] * len(pts), 24, cap=False); cut_front(bm2, 0.0, fill=False)
    mesh_obj(name + "In", bm2, inner or M_PIPEIN)
    return o, pts



# =====================================================================================================
# ================= sewer-cleanout-3d =================
# =====================================================================================================
EXT = fx.extensions()
DEG = math.radians
WATC = (0.25, 0.62, 1.0)
SEWC = (0.42, 0.27, 0.10)
def colkeys(bsdf, keys):
    c_in = bsdf.inputs["Emission Color"]
    for t, rgb in keys: c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))
def seg_obj(name, p0, p1, r, m_):
    bm = bmesh.new(); add_seg(bm, p0, p1, r, 6); return mesh_obj(name, bm, m_)
def wet_mat(name, rgb, rough, emis=0.0, fac=0.4):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emis
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = fac
    L.new(tr.outputs[0], mx.inputs[1]); L.new(b.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m, b
def center_origin(o):
    c = sum((Vector(v.co) for v in o.data.vertices), Vector()) / len(o.data.vertices)
    o.data.transform(Matrix.Translation(-c)); o.location = o.location + c
def iv(t, wins): return any(a <= t < b for a, b in wins)

# ---------- materials ----------
M_SEC = mat("Section", (0.85, 0.30, 0.18), rough=0.5)[0]
M_PIPEIN = mat("PipeInside", (0.42, 0.42, 0.40), rough=0.5)[0]
M_SOIL = mat("Soil", (0.30, 0.21, 0.13), rough=0.95, noise=0.6)[0]
M_LAWN = mat("Lawn", (0.16, 0.34, 0.10), rough=0.9, noise=1.5)[0]
M_GRAVEL = mat("Gravel", (0.38, 0.36, 0.33), rough=0.9, noise=6.0)[0]
M_ASPH = mat("Asphalt", (0.07, 0.07, 0.075), rough=0.85, noise=5.0)[0]
M_CONC = mat("Concrete", (0.60, 0.59, 0.56), rough=0.85, noise=1.2)[0]
M_BWALL = mat("BasementWall", (0.55, 0.54, 0.52), rough=0.9, noise=1.0)[0]
M_FOOT = mat("Footing", (0.50, 0.49, 0.47), rough=0.9, noise=1.2)[0]
M_SLAB = mat("Slab", (0.58, 0.57, 0.55), rough=0.9, noise=1.2)[0]
M_SIDING = mat("Siding", (0.80, 0.78, 0.72), rough=0.7)[0]
M_WALLIN = mat("InteriorWall", (0.86, 0.84, 0.80), rough=0.85)[0]
M_FLOOR = mat("Floor", (0.55, 0.38, 0.22), rough=0.6)[0]
M_ROOF = mat("Roof", (0.20, 0.20, 0.22), rough=0.8, noise=3.0)[0]
M_STUD = mat("Stud", (0.80, 0.64, 0.42), rough=0.7)[0]
M_PORC = mat("Porcelain", (0.93, 0.93, 0.92), rough=0.15)[0]
M_VAN = mat("Vanity", (0.32, 0.22, 0.14), rough=0.6)[0]
M_DRAIN, B_DRAIN = mat("DrainPipe", (0.86, 0.87, 0.84), rough=0.4, emit_rgb=(0.30, 0.92, 1.0))
M_LAT, B_LAT = mat("LateralPipe", (0.88, 0.88, 0.85), rough=0.4, emit_rgb=(0.30, 0.92, 1.0))
M_RISER, B_RISER = mat("RiserPipe", (0.92, 0.92, 0.90), rough=0.35, emit_rgb=(0.98, 0.74, 0.27))
M_RISER2, B_RISER2 = mat("RiserPipe2", (0.92, 0.92, 0.90), rough=0.35, emit_rgb=(0.98, 0.74, 0.27))
M_CAP, B_CAP = mat("CleanoutCap", (0.80, 0.80, 0.78), rough=0.4, emit_rgb=(0.98, 0.74, 0.27))
M_MAIN, B_MAIN = mat("SewerMain", (0.52, 0.51, 0.49), rough=0.85, noise=2.0, emit_rgb=(0.30, 0.92, 1.0))
M_GRATE = mat("Grate", (0.18, 0.18, 0.19), rough=0.4, metallic=0.8, emit_rgb=(0.35, 1.0, 0.45))[0]
B_GRATE = bsdf_of(M_GRATE)
M_SNAKE, B_SNAKE = mat("Snake", (0.95, 0.42, 0.08), rough=0.35, emit_rgb=(1.0, 0.45, 0.12))
B_SNAKE.inputs["Emission Strength"].default_value = 0.6
M_HEAD = emit_mat("SnakeHead", (1.0, 0.80, 0.30), 4.0)[0]
M_CLOG, B_CLOG = mat("Clog", (0.55, 0.50, 0.40), rough=0.8, noise=3.0, emit_rgb=(1.0, 0.30, 0.24))
M_SEW = wet_mat("Sewage", SEWC, 0.12, emis=0.35, fac=0.82)[0]
M_SEWPUD = wet_mat("SewagePuddle", (0.36, 0.22, 0.08), 0.06, emis=0.25, fac=0.9)[0]
M_WB = emit_mat("WaterBead", WATC, 3.0)[0]
M_SB = emit_mat("SewageBead", (1.0, 0.55, 0.15), 2.5)[0]
M_DIM, B_DIM = emit_mat("Dimension", (0.30, 0.92, 1.0), 3.0)
M_ARROWC = emit_mat("ArrowCyan", (0.30, 0.92, 1.0), 3.5)[0]
M_ARROWR = emit_mat("ArrowRed", (1.0, 0.30, 0.24), 3.5)[0]
M_ARROWG = emit_mat("ArrowGold", (0.98, 0.74, 0.27), 3.5)[0]
M_BOX = mat("Cardboard", (0.62, 0.47, 0.30), rough=0.8)[0]
M_APPL = mat("Appliance", (0.90, 0.90, 0.92), rough=0.3)[0]
M_SKYD = new_mat("Sky")[0]
M_GRASS = mat("Grass", (0.18, 0.40, 0.10), rough=0.9)[0]
M_PEBBLE = mat("Pebble", (0.22, 0.20, 0.18), rough=0.7, noise=8.0)[0]
M_MULCH = mat("Mulch", (0.28, 0.16, 0.08), rough=0.95, noise=5.0)[0]
M_DRIP = mat("Drip", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=WATC)[0]; bsdf_of(M_DRIP).inputs["Emission Strength"].default_value = 1.0
M_GAS = emit_mat("SewerGas", (0.45, 1.0, 0.30), 2.0)[0]
M_DIRT = mat("DirtBit", (0.30, 0.20, 0.11), rough=0.95)[0]
M_SEWDROP = wet_mat("SewageDrop", (0.40, 0.25, 0.09), 0.1, emis=0.3, fac=0.95)[0]
M_DARK = mat("RiserDepth", (0.015, 0.015, 0.015), rough=0.9)[0]

# ---------- events (all from words) ----------
C_ = cue
T_CLOGS, T_BEFORE, T_EVERY, T_WHERE = C_("clogs"), C_("before"), C_("every"), C_("where")
T_OWN, T_SO, T_UNDER, T_THAT2 = C_("in4"), C_("so"), C_("under3"), C_("that2")
T_SNAKE, T_DOWN, T_TWO, T_BRANCH, T_SAY = C_("snake"), C_("downstream"), C_("a7"), C_("branch"), C_("say")
T_CATCH, T_WATER, T_HERES, T_OPEN, T_IF1 = C_("catches"), C_("water"), C_("heres"), C_("open"), C_("if")
T_THE18, T_IF2, T_ITS4, T_SOME, T_POPS = C_("the18"), C_("if2"), C_("its4"), C_("some"), C_("pops")
T_WHEN, T_BROKEN, T_CRACK, T_RAINW, T_DIRT, T_GAS, T_DO = C_("when"), C_("a10"), C_("crack"), C_("rainwater"), C_("dirt"), C_("sewer5"), C_("do")

# ================= the section =================
ZB, ZS0 = -200.0, -212.0                                            # basement floor (slab top), slab bottom
ZF0, ZF1 = -265.0, -235.0                                           # footing bottom / top
XW1 = 25.0                                                          # foundation wall x 0..25
YD = 900
def ground_z(x):
    if x >= 0: return 0.0
    if x >= -800: return 0.02 * x                                   # yard: gentle fall to the sidewalk
    if x >= -935: return -16.0                                      # sidewalk
    if x >= -950: return -14.0                                      # curb
    return -30.0                                                    # street
XMAIN, ZMAIN, RMAIN = -1250.0, -420.0, 32.0
def line_z(x):
    """centre of the building drain (x > 0) and the sewer lateral (x < 0)"""
    if x >= 0: return -228.0 + 10.0 * x / 560.0
    return -228.0 + 0.145 * x
RP = 6.0
XC, XB = -110.0, -200.0                                             # riser A (one-way, sweeps downstream), riser B (two-way branch, sweeps upstream)
XJA, XJB = XC - 30.0, XB + 30.0                                     # where each Y joins the line
CLOG_D, CLOG_U = -420.0, 300.0                                      # clog downstream (toward the street) / back in the house
DRAIN_PTS = [(560, 0, line_z(560)), (0, 0, line_z(0))]
LAT_PTS = [(0, 0, line_z(0)), (-1150, 0, line_z(-1150)), (XMAIN + RMAIN - 4, 0, line_z(-1150) - 6)]
def riser_pts(xr, xj):
    zj = line_z(xj); s = 1 if xj < xr else -1
    return [(xr, 0, ground_z(xr) + 2), (xr, 0, zj + 34), (xr - s * 6, 0, zj + 16), (xj, 0, zj + 3)]
RA_PTS, RB_PTS = riser_pts(XC, XJA), riser_pts(XB, XJB)
ZCAP = ground_z(XC) + 2.0
# ---- ground: soil (with channels cut for every pipe), lawn, sidewalk, curb, street ----
YS = 8.0                                                            # soil cut face sits just behind the pipe centreline (pipes = back halves, y 0..6)
RO = RMAIN + 7.0
_semi = lambda a0, a1: [(XMAIN + RO * math.cos(DEG(a0 + (a1 - a0) * i / 16)), ZMAIN + RO * math.sin(DEG(a0 + (a1 - a0) * i / 16))) for i in range(17)]
SOIL_L = prism("Soil", [(-3200, -4000), (XMAIN, -4000)] + _semi(270, 90)[::-1][::-1] + [(XMAIN, -70), (-3200, -70)], YS, YD, M_SOIL)
SOIL = prism("SoilYard", [(XMAIN, -4000), (0, -4000), (0, -8), (-800, -24), (-800, -40), (-950, -40), (-950, -70), (XMAIN, -70)] + _semi(90, -90), YS, YD, M_SOIL)
LAWN = prism("Lawn", [(-800, -24), (0, -8), (0, 0), (-800, -16)], YS, YD, M_LAWN)
box("SidewalkBase", -935, -800, 0, YD, -40, -26, M_GRAVEL)
box("Sidewalk", -935, -800, 0, YD, -26, -16, M_CONC)
box("Curb", -950, -935, 0, YD, -40, -14, M_CONC)
box("StreetBase", -3200, -950, 0, YD, -70, -40, M_GRAVEL)
STREET = box("Street", -3200, -950, 0, YD, -40, -30, M_ASPH)
for j in range(5): box(f"StreetLine{j}", -1420, -1400, 60 + 170 * j, 160 + 170 * j, -30, -29.6, mat(f"Paint{j}", (0.9, 0.75, 0.2), rough=0.6)[0])
box("LawnBack", -950, 2600, YD, 6000, -40, -30, M_LAWN)
box("StreetBack", -2800, -950, YD, 6000, -40, -30, M_ASPH)
# under the house
SOILH = box("SoilUnderHouse", 0, 2400, YS, YD, -4000, ZF0, M_SOIL)
SOILS = box("SoilUnderSlab", 55, 760, YS, YD, ZF0, ZS0, M_SOIL)
box("SoilBeyond", 760, 2400, YS, YD, ZF0, 0, M_SOIL)
box("LawnBeyond", 760, 2400, YS, YD, 0, 8, M_LAWN)
box("Footing", 0, 55, 0, YD, ZF0, ZF1, M_FOOT)
FWALL = box("FoundationWall", 0, XW1, 0, YD, ZF1, 20, M_BWALL)
box("FootingEnd", 705, 760, 0, YD, ZF0, ZF1, M_FOOT)
box("WallEnd", 735, 760, 0, YD, ZF1, 20, M_BWALL)
SLAB = box("Slab", XW1, 735, 0, YD, ZS0, ZB, M_SLAB)
box("Floor1", 0, 760, 0, YD, 20, 40, M_FLOOR)
for j in range(8): box(f"Joist{j}", 40 + 90 * j, 46 + 90 * j, 30, YD - 20, -5, 20, M_STUD)
box("HouseWallFront", 0, 18, 0, YD, 40, 300, M_SIDING)
box("HouseWallBack", 0, 760, YD - 20, YD, 40, 300, M_WALLIN)
box("HouseWallEnd", 742, 760, 0, YD, 40, 300, M_SIDING)
box("BWallBack", XW1, 735, YD - 20, YD, ZB, 20, M_BWALL)
box("Ceiling", 0, 760, 0, YD, 300, 312, M_WALLIN)
prism("Roof", [(-60, 312), (820, 312), (380, 480)], 0, YD, M_ROOF)
box("Fascia", -62, -56, 0, YD, 300, 316, M_SIDING)
# basement life: washer, water heater, boxes
rbox("Washer", 420, 490, 260, 330, ZB, ZB + 90, 3, M_APPL)
full_cyl("WaterHeater", 28, 640, 300, ZB, ZB + 150, M_APPL)
for j, (bx, s) in enumerate(((60, 45), (60, 38), (120, 40))):
    rbox(f"Box{j}", bx, bx + s, 140, 140 + s, ZB + (45 if j == 1 else 0), ZB + (45 if j == 1 else 0) + s, 1.5, M_BOX)
# upstairs bathroom fixtures (generic): toilet, vanity + basin, tub
_tb = full_cyl("ToiletBase", 11, 210, 45, 40, 62, M_PORC); _tb.scale = (1.0, 1.3, 1.0)
_bw = lathe("ToiletBowl", [(0.1, 0), (13, 0), (19, 14), (19.5, 18), (0.1, 18)], M_PORC, ang=2 * math.pi, seg=40, loc=(210, 40, 62)); _bw.scale = (1.0, 1.35, 1.0)
_st = torus("ToiletSeat", 16.5, 2.2, M_PORC, (210, 40, 81)); _st.scale = (1.0, 1.35, 1.0)
rbox("ToiletTank", 188, 232, 68, 88, 66, 112, 3, M_PORC); rbox("ToiletLid", 186, 234, 66, 90, 112, 116, 1.5, M_PORC)
rbox("Vanity", 340, 420, 30, 80, 40, 118, 2, M_VAN); rbox("Counter", 336, 424, 26, 82, 118, 122, 1, M_PORC)
lathe("Basin", [(0.1, 0), (14, 0), (17, 6), (0.1, 6)], M_PORC, ang=2 * math.pi, seg=40, loc=(380, 52, 120))
full_cyl("Faucet", 1.3, 380, 74, 122, 136, mat("Chrome", (0.9, 0.9, 0.92), rough=0.12, metallic=1.0)[0])
open_box("Tub", 560, 720, 18, 98, 40, 95, 6, M_PORC, open_=("top",))
# ---- pipes ----
DRAIN, _ = pipe("BuildingDrain", DRAIN_PTS, RP, M_DRAIN, smooth=0)
LAT, LATP = pipe("Lateral", LAT_PTS, RP, M_LAT, smooth=1)
RA, _ = pipe("RiserA", RA_PTS, RP, M_RISER, smooth=2)
RB, _ = pipe("RiserB", RB_PTS, RP, M_RISER2, smooth=2)
STACK, _ = pipe("Stack", [(560, 0, 30), (560, 0, line_z(560) + 4)], 5.0, M_DRAIN, smooth=0)
FIXP = {"toilet": [(210, 0, 42), (210, 0, 8), (560, 0, 2), (560, 0, 30)], "sink": [(380, 0, 118), (380, 0, 60), (385, 0, 10), (560, 0, 6)],
        "tub": [(640, 0, 42), (640, 0, 10), (560, 0, 8)]}
for k_, pts in FIXP.items(): pipe("Branch_" + k_, pts, 3.2, M_DRAIN, smooth=1)
FD_X = 250.0
FDT, _ = pipe("FloorDrainTrap", [(FD_X, 0, ZB), (FD_X, 0, ZB - 10), (FD_X + 8, 0, line_z(FD_X) + 4)], 4.0, M_DRAIN, smooth=1)
GRATE = cyl("FloorDrainGrate", 9.0, 1.2, "Z", (FD_X, 4, ZB + 0.4), M_GRATE, seg=32)
# the city main under the street: a concrete pipe along y (we look straight into it)
bm = sweep_bm([Vector((XMAIN, 0, ZMAIN)), Vector((XMAIN, YD, ZMAIN))], [RMAIN + 6] * 2, 48, cap=False)
MAIN = mesh_obj("SewerMain", bm, M_MAIN); sm_ = solidify(MAIN, 6.0); sm_.offset = 1.0
bm = sweep_bm([Vector((XMAIN, 0, ZMAIN)), Vector((XMAIN, YD, ZMAIN))], [RMAIN] * 2, 48, cap=False)
mesh_obj("SewerMainIn", bm, M_PIPEIN)
ring = torus("MainRing", RMAIN + 3, 3.2, M_SEC, (XMAIN, 0.5, ZMAIN)); ring.rotation_euler = (DEG(90), 0, 0)
_aw = math.degrees(math.asin(14.0 / RMAIN))
MAINW = prism("MainWater", [(XMAIN + RMAIN * math.cos(a), ZMAIN + RMAIN * math.sin(a)) for a in [DEG(180 + _aw + (180 - 2 * _aw) * i / 20) for i in range(21)]], 0.5, YD, M_SEW)
glow(B_DRAIN, pulse(C_("joins"), 1.2, hold=1.2))
glowc(B_LAT, [(0, 0.0, CYAN), (C_("lateral") - 0.01, 0.0, CYAN), (C_("lateral") + 0.15, 1.3, CYAN), (C_("main2"), 1.3, CYAN), (C_("main2") + 0.4, 0.0, CYAN),
              (C_("own") - 0.01, 0.0, GOLD), (C_("own") + 0.15, 1.6, GOLD), (T_SO - 0.1, 1.6, GOLD), (T_SO + 0.3, 0.0, GOLD)])
glow(B_MAIN, pulse(C_("city"), 0.8, hold=1.0))
glow(B_RISER, pulse(C_("cleanout"), 1.4, hold=1.0) + pulse(C_("cleanout2"), 1.4, hold=1.4)[1:] + pulse(C_("riser"), 1.6, hold=1.4)[1:] +
     pulse(C_("cleanout5"), 1.4, hold=2.0)[1:])
glow(B_RISER2, pulse(C_("twoway"), 1.6, hold=1.6))
glow(B_GRATE, [(0, 0.0), (C_("spills") - 0.01, 0.0), (C_("not") + 0.1, 2.5), (C_("inside") + 0.9, 2.5), (C_("inside") + 1.2, 0.0)])
# riser B (two-way) appears on "two-way"; its plug of soil goes
for o in (RB, bpy.data.objects["RiserBIn"]): windows(o, [(T_TWO, T_SAY)])
# ---- caps ----
def cap_obj(name, loc):
    g = empty(name + "Root", loc)
    c = cyl(name, RP + 1.4, 4.0, "Z", (0, 0, 0), M_CAP, parent=g, seg=36)
    n = rbox(name + "Nub", -3, 3, -3, 3, 2, 5.5, 0.6, M_CAP); par(n, g)
    return g, c
CAPA, CAPA_M = cap_obj("CapA", (XC, 0, ZCAP))
CAPB, _ = cap_obj("CapB", (XB, 0, ground_z(XB) + 2))
windows(CAPB, [(T_TWO, T_SAY)])
glow(B_CAP, pulse(C_("capped"), 1.6, hold=1.2) + pulse(C_("cap"), 1.6, hold=0.8)[1:] + pulse(C_("relief"), 1.8, hold=0.6)[1:] + pulse(C_("cap4"), 1.6, hold=0.8)[1:] +
     pulse(C_("cleanout5"), 1.4, hold=2.0)[1:])
T_FLY = T_POPS - 0.05
def capa_loc(t):
    x, z = XC, ZCAP
    u = ease((t - C_("cap")) / 0.3) * (1 - ease((t - C_("y") - 0.2) / 0.35))           # lifts to show what is under it
    z += 22 * u
    if T_FLY <= t < T_BROKEN:                                                          # relief: pops off, flies out, lands on the lawn
        p = min(1.0, (t - T_FLY) / 0.75)
        x = XC - 55 * p; z = ZCAP + 70 * p - 72 * p * p + (ground_z(XC - 55) - ZCAP + 2) * p
    return (x, 0, z)
def capa_rot(t):
    if T_FLY <= t < T_BROKEN:
        p = min(1.0, (t - T_FLY) / 0.75); return (0, DEG(-200) * p - DEG(70) * (1 if p >= 1 else 0), 0)
    return (0, 0, 0)
bake_loc(CAPA, capa_loc); bake_rot(CAPA, capa_rot)
windows(CAPA, [(0, T_CRACK), (T_DO - 0.2, DUR + 1)])
# ---- rigid: the cap cracks into shards (mowers) ----
SHARDS = []
random.seed(5)
for j in range(7):
    a0, a1 = 2 * math.pi * j / 7, 2 * math.pi * (j + 1) / 7
    bm = bmesh.new(); vs = []
    for z_ in (-2.0, 2.0):
        vs.append([bm.verts.new((0.6 * math.cos((a0 + a1) / 2), 0.6 * math.sin((a0 + a1) / 2), z_))] +
                  [bm.verts.new(((RP + 1.4) * math.cos(a0 + (a1 - a0) * i / 4), (RP + 1.4) * math.sin(a0 + (a1 - a0) * i / 4), z_)) for i in range(5)])
    bot, top = vs
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    for i in range(len(bot)):
        k2 = (i + 1) % len(bot); bm.faces.new([bot[i], bot[k2], top[k2], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sh = mesh_obj(f"CapShard{j}", bm, M_CAP); sh.location = (XC, 0, ZCAP); center_origin(sh)
    off = Vector((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0))
    sh.location += off * 2.5 + Vector((0, 0, 0.4)); sh.rotation_euler = (random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2), 0)
    SHARDS.append(sh); windows_r(sh, [(T_CRACK, T_DO - 0.2)])
SCOL = box("ShardCollider", XC - 80, XC + 80, -40, 60, ground_z(XC) - 20, ground_z(XC) - 0.5, M_LAWN); SCOL.hide_render = True
RIMC = []
for j in range(8):                                                                    # riser rim (8 boxes) so shards bounce off its edge
    a = 2 * math.pi * j / 8
    o = box(f"RimCol{j}", -2.2, 2.2, -1.0, 1.0, -6, 1.8, M_LAWN); o.location = (XC + (RP + 0.4) * math.cos(a), (RP + 0.4) * math.sin(a), ground_z(XC))
    o.rotation_euler = (0, 0, a + math.pi / 2); o.hide_render = True; RIMC.append(o)
for o in [SCOL] + RIMC: center_origin(o)
fx.rigid(SHARDS, passive=[SCOL] + RIMC, mass=0.05, friction=0.7, bounce=0.2)
try:
    scene.rigidbody_world.substeps_per_frame = 20
    for o in [SCOL] + RIMC: o.rigid_body.collision_shape = "BOX"; o.rigid_body.collision_margin = 0.2
    for o in SHARDS: o.rigid_body.collision_margin = 0.1
except Exception as e: print("[fx] rigid world tweak skipped", e)
for i, o in enumerate(SHARDS):
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_CRACK + 0.02 * i))
        linearize(o)
    except Exception as e: print("[fx] shard kinematic key skipped", e)
# ---- water backing up behind a clog (half-pipe segments filling from the clog toward the house) ----
SPEED = 700.0
SCEN = [  # (clog x, fill starts, ends, furthest x)
    (CLOG_D, T_CLOGS + 0.15, T_EVERY, 560.0),                       # stake preview: all the way into the house, out of the floor drain
    (CLOG_D, T_CATCH + 0.25, T_IF2, 30.0),                          # "water stacks up behind it" (the riser fills, standing water)
    (CLOG_U, T_IF2 + 0.1, T_SOME, 560.0),                           # clog back in the house: only the building drain behind it fills
    (CLOG_D, T_SOME + 0.35, T_BROKEN, 560.0),                       # relief cap: the line backs up, the cap pops
]
XS = [-1100.0 + 40.0 * i for i in range(42)]                         # segment starts (x)
for i, xa_ in enumerate(XS):
    xb_ = xa_ + 40.0; xc_ = (xa_ + xb_) / 2
    wins = []
    for clog, t0, t1, xmax in SCEN:
        if clog < xc_ <= xmax + 20: wins.append((t0 + (xc_ - clog) / SPEED, t1))
    if not wins: continue
    pts = [Vector((xa_, 0, line_z(xa_))), Vector((xb_ + 0.5, 0, line_z(xb_ + 0.5)))]
    if xa_ < 0 < xb_: pts = [pts[0], Vector((0, 0, line_z(0))), pts[1]]
    bm = sweep_bm(pts, [RP - 0.8] * len(pts), 20, cap=True); cut_front(bm, 0.0)
    windows(mesh_obj(f"Backup{i}", bm, M_SEW), wins)
# riser A water column (half, y >= 0): origin at its bottom, scale z = fill fraction
ZR0 = RA_PTS[1][2] - 4; HR = ZCAP - 1.5 - ZR0
bm = bmesh.new(); add_cyl(bm, RP - 0.8, HR, "Z", (0, 0, HR / 2), 24); cut_front(bm, 0.0)
RCOL = mesh_obj("RiserWater", bm, M_SEW); RCOL.location = (XC, 0, ZR0)
_ps = chaikin([Vector(p) for p in RA_PTS[1:]], 2); bm = sweep_bm(_ps, [RP - 0.8] * len(_ps), 20, cap=True); cut_front(bm, 0.0)
RSLANT = mesh_obj("RiserWaterSlant", bm, M_SEW)
def riser_fill(t):
    for (clog, t0, t1, xmax), top in zip(SCEN, (1.0, 0.42, 0.0, 1.0)):
        if t0 <= t < t1 and top > 0:
            ta = t0 + (XJA - clog) / SPEED; return top * ease((t - ta) / 0.9)
    return 0.0
bake_scale(RCOL, lambda t: (1.0, 1.0, max(0.002, riser_fill(t))))
RWINS = wins_of(lambda t: riser_fill(t) > 0.003)
windows(RCOL, RWINS); windows(RSLANT, RWINS)
# floor drain overflow (stake preview only) + sewage spill on the lawn (relief cap)
FDW = cyl("FloorDrainWater", 3.6, 12, "Z", (FD_X, 0, ZB - 6), M_SEW, seg=16); windows(FDW, [(T_CLOGS + 0.15 + (FD_X - CLOG_D) / SPEED, T_EVERY)])
PUD = cyl("BasementSewage", 70, 0.8, "Z", (0, 0, 0), M_SEWPUD, seg=40); PUD.location = (FD_X, 60, ZB + 0.6)
bake_scale(PUD, lambda t: (max(0.01, ease((t - C_("sewage")) / 1.3)),) * 2 + (1.0,) if T_BEFORE <= t < T_EVERY else (0.01, 0.01, 1.0))
windows(PUD, [(T_BEFORE, T_EVERY)])
M_SPILL, B_SPILL = mat("SpillSurf", (0.22, 0.14, 0.05), rough=0.05, emit_rgb=(0.55, 0.36, 0.14)); B_SPILL.inputs["Emission Strength"].default_value = 0.35
SPILL = cyl("LawnSewage", 55, 0.8, "Z", (0, 0, 0), M_SPILL, seg=40); SPILL.location = (XC - 25, 30, ground_z(XC) + 2.5)
bake_scale(SPILL, lambda t: (max(0.01, ease((t - T_POPS - 0.2) / 2.2)),) * 2 + (1.0,) if T_POPS <= t < T_BROKEN else (0.01, 0.01, 1.0))
windows(SPILL, [(T_POPS, T_BROKEN)])
# ---- clogs ----
def blob(name, x):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=RP - 1.0)
    rnd = random.Random(int(abs(x)))
    for v in bm.verts: v.co *= 1.0 + rnd.uniform(-0.18, 0.18); v.co.x *= 1.7
    o = mesh_obj(name, bm, M_CLOG); o.location = (x, 1.5, line_z(x)); o.rotation_euler = (0, math.atan(0.145 if x < 0 else -10 / 560), 0)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
CLOGD = blob("ClogDown", CLOG_D); windows(CLOGD, [(T_CLOGS - 0.05, T_EVERY), (T_CATCH - 0.1, T_IF2), (T_SOME + 0.2, T_BROKEN)])
CLOGU = blob("ClogUp", CLOG_U); windows(CLOGU, [(T_IF2, T_SOME)])
glow(B_CLOG, pulse(T_CLOGS, 2.5, hold=0.8) + pulse(T_CATCH, 2.5, hold=0.8)[1:] + pulse(C_("clog"), 2.5, hold=1.2)[1:] + pulse(C_("back"), 2.5, hold=0.8)[1:])
# ---- the snake (drain auger): a curve whose visible length grows; head follows ----
def snake(name, pts, t0, t1, wins):
    P = chaikin([Vector(p) for p in pts], 2)
    cd = bpy.data.curves.new(name, "CURVE"); cd.dimensions = "3D"; cd.bevel_depth = 1.2; cd.bevel_resolution = 3
    sp = cd.splines.new("POLY"); sp.points.add(len(P) - 1)
    for i, p in enumerate(P): sp.points[i].co = (p.x, 1.6, p.z, 1)
    try: cd.bevel_factor_mapping_end = "SPLINE"
    except Exception: pass
    o = bpy.data.objects.new(name, cd); CL.objects.link(o); cd.materials.append(M_SNAKE)
    frac = lambda t: max(0.002, min(1.0, (t - t0) / (t1 - t0)))
    bake_scalar(cd, "bevel_factor_end", [frac(t) for t in TS])
    path = Path([Vector((p.x, 1.6, p.z)) for p in P])
    hd = obj_from(name + "Head", sphere_mesh(name + "HeadMe", 2.2, 2), M_HEAD)
    bake_loc(hd, lambda t: tuple(path.at(frac(t) * path.L)))
    windows(o, wins); windows(hd, wins)
    return o, path, frac
SNA_PTS = [(XC, 0, ZCAP + 40), (XC, 0, ZCAP)] + RA_PTS[1:] + [(x, 0, line_z(x)) for x in (-180, -260, -340)]
SNB_PTS = [(XB, 0, ZCAP + 40), (XB, 0, ZCAP)] + RB_PTS[1:] + [(x, 0, line_z(x)) for x in (-120, -60, 0, 60)]
SNA_W, SNB_W = [(C_("snake") - 0.05, T_TWO + 0.3)], [(C_("branch") - 0.05, T_SAY)]
SNA, SNA_PATH, SNA_F = snake("SnakeA", SNA_PTS, C_("fed"), T_DOWN + 0.4, SNA_W)
SNB, SNB_PATH, SNB_F = snake("SnakeB", SNB_PTS, C_("branch"), C_("both"), SNB_W)
# ---- arrows (flat, in front of the section) ----
def arrow(name, base, d, L_, w, m_, wins, y=-9.0):
    bm = bmesh.new(); add_arrow(bm, base, d, L_, w, y=y); o = mesh_obj(name, bm, m_); windows(o, wins); return o
arrow("ArrowAngle", (XC - 2, line_z(XJA) + 40), (-0.7, -0.75), 34, 7, M_ARROWG, [(C_("angled") - 0.05, T_THAT2 + 1.4)])
arrow("ArrowDown", (-200, line_z(-200) + 26), (-1, -0.145), 95, 9, M_ARROWC, [(T_DOWN - 0.05, T_TWO)])
arrow("ArrowNoUp", (XJA + 12, line_z(XJA) + 26), (1, 0.145), 60, 8, M_ARROWR, [(C_("only") - 0.05, T_DOWN)])
arrow("ArrowBoth1", (-150, line_z(-150) + 30), (-1, -0.145), 70, 8, M_ARROWG, [(C_("both") - 0.05, T_SAY)])
arrow("ArrowBoth2", (-150, line_z(-150) + 30), (1, 0.145), 70, 8, M_ARROWG, [(C_("both") - 0.05, T_SAY)])
arrow("ArrowStack", (CLOG_D + 20, line_z(CLOG_D) + 24), (1, 0.145), 140, 9, M_ARROWR, [(C_("stacks") - 0.05, T_HERES)])
# property line (dashed, cyan) + the stretch under the street (gold)
for j in range(13):
    z0 = 70 - 42 * j; o = seg_obj(f"PropLine{j}", (-800, -6, z0), (-800, -6, z0 - 26), 1.6, M_DIM); windows(o, [(C_("own") - 0.05, T_SO)])
o = seg_obj("UnderStreet", (-950, -6, line_z(-950) + 14), (-1150, -6, line_z(-1150) + 14), 2.2, M_ARROWG); windows(o, [(C_("even") - 0.05, T_SO)])
# ---- clean water beads: fixtures -> stack -> building drain -> lateral -> main ----
FLOWS = [(0.0, T_CLOGS), (T_EVERY, T_SO), (T_DO, DUR + 1)]
DOWNLINE = [(560, 0, line_z(560) + 4)] + DRAIN_PTS + LAT_PTS[1:]
for j, (k_, pts) in enumerate(FIXP.items()):
    chain = pts + ([(560, 0, 30)] if pts[-1][0] != 560 or pts[-1][2] != 30 else []) + DOWNLINE
    P = Path([Vector((p[0], 1.8, p[2] - 1.0)) for p in chaikin([Vector(p) for p in chain], 1)])
    beads(f"FlowB{j}", P, 30, 1.6, M_WB, [(T_EVERY, T_SO), (T_DO, DUR + 1)], 160.0 + 12 * j)
P = Path([Vector((p[0], 2.0, p[2] - 2.0)) for p in chaikin([Vector(p) for p in DRAIN_PTS + LAT_PTS[1:]], 1)])
beads("LineB", P, 34, 1.7, M_WB, [(0.0, T_CLOGS)], 150.0)
for j, dx in enumerate((-14, 0, 14)):
    beads(f"MainB{j}", Path([Vector((XMAIN + dx, 2, ZMAIN - 15)), Vector((XMAIN + dx, YD, ZMAIN - 15))]), 10, 2.0, M_WB, FLOWS, 120.0 + 10 * j)
# ================= (POV) a full riser in a lawn patch, seen from above =================
TOPX = 6000.0
POVG = revolve("PovLawn", [(RP, -8), (420, -8), (420, 0), (RP, 0)], M_LAWN, seg=96, loc=(TOPX, 0, 0))
revolve("PovSoilRing", [(RP, -170), (420, -170), (420, -8), (RP, -8)], M_SOIL, seg=96, loc=(TOPX, 0, 0))
revolve("PovRiser", [(RP - 0.6, -170), (RP, -170), (RP, 2), (RP - 0.6, 2)], M_RISER, loc=(TOPX, 0, 0))
cyl("PovDepth", RP - 0.6, 1, "Z", (TOPX, 0, -150), M_DARK, seg=24)
revolve("PovInnerWall", [(RP - 0.62, -150), (RP - 0.62, 1.0)], mat("PovPipeIn", (0.30, 0.30, 0.29), rough=0.5)[0], seg=48, loc=(TOPX, 0, 0), closed=False)
PCAP, _ = cap_obj("PovCap", (TOPX, 0, 2))
def pcap_loc(t):
    u = ease((t - T_OPEN) / 0.45); return (TOPX - 40 * u, -30 * u, 2 + 90 * u)
bake_loc(PCAP, pcap_loc)
bake_rot(PCAP, lambda t: (DEG(-50) * ease((t - T_OPEN) / 0.45), 0, 0))
M_POVW, B_POVW = mat("PovWaterSurf", (0.08, 0.055, 0.025), rough=0.02, emit_rgb=(0.45, 0.30, 0.12)); B_POVW.inputs["Emission Strength"].default_value = 0.12
PWAT = cyl("PovWater", RP - 0.65, 1.0, "Z", (TOPX, 0, -30), M_POVW, seg=32)
windows(PWAT, [(T_IF1 - 0.05, T_THE18)])
point("PovLamp", (TOPX - 30, -60, 140), 2.5e5, (1.0, 0.96, 0.9), 20)
area("PovFill", (TOPX + 20, -120, 260), 400, 2.0e5, (0.85, 0.92, 1.0), (TOPX, 0, 0))
# ================= particles =================
def disc_emitter(name, r, loc):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=r)
    o = mesh_obj(name, bm, M_SEW); o.location = loc; return o
FDE = disc_emitter("FloorDrainEmitter", 6, (FD_X, 2, ZB + 1.0))
pm_fd = fx.particles(FDE, "mud", F(C_("sewage")), F(T_EVERY - 0.6), count=500)
particle_mat(pm_fd, M_SEWDROP, 1.6, 40, 14, 1.0)
RLE = disc_emitter("ReliefEmitter", RP - 1.5, (XC, 0, ZCAP + 1.0))
pm_rl = fx.particles(RLE, "mud", F(T_POPS), F(T_BROKEN - 1.8), count=2600)
particle_mat(pm_rl, M_SEWDROP, 2.0, 260, 30, 1.0)
if pm_rl: pm_rl.particle_system.settings.factor_random = 1.2
RAINE = box("RainEmitter", XC - 220, XC + 160, -260, 260, 260, 261, M_WB)
pm_rain = fx.particles(RAINE, "rain", F(T_RAINW - 0.6), F(T_DO), count=2500)
if pm_rain:
    ps = pm_rain.particle_system.settings; ps.instance_object.data.materials[0] = M_DRIP; ps.particle_size = 0.5; ps.lifetime = 20
DIRTE = disc_emitter("DirtEmitter", RP - 2.0, (XC, 0, ZCAP + 24))
pm_dirt = fx.particles(DIRTE, "mud", F(T_DIRT - 0.15), F(T_DIRT + 0.6), count=260)
particle_mat(pm_dirt, M_DIRT, 0.9, 2, 30, 1.0)
GASE = disc_emitter("GasEmitter", RP - 2.0, (XC, 0, ZCAP + 1.0))
pm_gas = fx.particles(GASE, "dust", F(T_GAS - 0.2), F(T_DO), count=500)
particle_mat(pm_gas, M_GAS, 1.4, 14, 40, -0.06)
for pm, wins in ((pm_fd, [(T_BEFORE, T_EVERY)]), (pm_rl, [(T_POPS, T_BROKEN)]), (pm_rain, [(T_RAINW - 0.6, T_DO)]),
                 (pm_dirt, [(T_DIRT - 0.15, T_DO)]), (pm_gas, [(T_GAS - 0.2, T_DO)])):
    if pm: windows(pm.particle_system.settings.instance_object, wins)
EMITTERS = [FDE, RLE, RAINE, DIRTE, GASE]
# lawn tufts + pebbles (scatter)
gr = bmesh.new()
for j in range(5):
    a = j * 1.25; add_seg(gr, (0, 0, 0), (1.5 * math.cos(a), 1.5 * math.sin(a), 7), 0.3, seg=4)
GRASS = mesh_obj("GrassTuft", gr, M_GRASS); GRASS.location = (0, 0, -3000)
PEB = obj_from("PebbleInst", sphere_mesh("PebbleMe", 1.4, 1), M_PEBBLE, loc=(0, 0, -3000))
fx.scatter(LAWN, GRASS, density=0.010, scale_min=0.6, scale_max=1.4, seed=3)
fx.scatter(POVG, GRASS, density=0.03, scale_min=0.5, scale_max=1.1, seed=4)
fx.scatter(SOIL, PEB, density=0.0025, scale_min=0.5, scale_max=1.4, seed=5)

# ================= world + lights =================
fx.hdri("city", strength=0.45, show_background=False)
_nt = M_SKYD.node_tree; _b = bsdf_of(M_SKYD)
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _sep = _nt.nodes.new("ShaderNodeSeparateXYZ"); _nt.links.new(_tc.outputs["Object"], _sep.inputs[0])
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = -100; _mr.inputs[2].default_value = 3000; _nt.links.new(_sep.outputs["Z"], _mr.inputs[0])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.70, 0.80, 0.92, 1); _cr.color_ramp.elements[1].color = (0.22, 0.40, 0.72, 1)
_nt.links.new(_mr.outputs[0], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Emission Color"]); _b.inputs["Emission Strength"].default_value = 1.0
_b.inputs["Base Color"].default_value = (0, 0, 0, 1)
box("SkyBackdrop", -9000, 9000, 5900, 6000, -800, 7000, M_SKYD)
random.seed(11)
for j in range(6):
    hx = -800 + 700 * j + random.uniform(-80, 80)
    box(f"NHouse{j}", hx, hx + 380, 3200, 3500, -40, 240, M_SIDING); prism(f"NRoof{j}", [(hx - 30, 240), (hx + 410, 240), (hx + 190, 370)], 3180, 3520, M_ROOF)
for j in range(4):
    hx = -2700 + 420 * j
    box(f"XHouse{j}", hx, hx + 300, 1600, 1900, -30, 230, M_SIDING); prism(f"XRoof{j}", [(hx - 30, 230), (hx + 330, 230), (hx + 150, 340)], 1580, 1920, M_ROOF)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 2.4; sun_d.angle = DEG(6); sun_d.color = (1.0, 0.95, 0.88)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (DEG(48), DEG(18), DEG(-35))
area("YFill", (-400, -1400, 300), 1200, 9.0e6, (0.85, 0.90, 1.0), (-300, 0, -150))
area("CleanoutKey", (-220, -300, 60), 240, 2.4e5, (1.0, 0.95, 0.88), (-130, 0, -120))
area("BaseKey", (320, -320, -100), 300, 5.0e5, (1.0, 0.95, 0.88), (320, 100, -180))
area("BathKey", (400, -320, 220), 260, 2.0e5, (1.0, 0.95, 0.88), (400, 100, 80))
area("MainKey", (-1180, -300, -330), 220, 2.0e5, (1.0, 0.95, 0.88), (XMAIN, 0, ZMAIN))
area("LatKey", (-600, -600, -150), 500, 6.0e5, (1.0, 0.95, 0.88), (-600, 0, -320))
fx.glare(threshold=1.0, strength=0.3, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
T_ITS, T_STREET2 = C_("its"), C_("angled")
SHOTS = [
    (0.0, (-150, -150, 45), (-110, 0, -35), 26),                                            # hook: the cap in the lawn, the riser down to the line
    (T_ITS - 0.01, (-160, -175, 10), (-112, 0, -95), 26),
    (T_ITS, (-85, -980, 80), (-85, 0, -140), 24, "cut"),                                  # what it is: house + basement drain + yard + cleanout; the clog, the backup
    (T_EVERY - 0.01, (-85, -930, 60), (-85, 0, -150), 24),
    (T_EVERY, (400, -560, 90), (400, 0, -40), 26, "cut"),                                   # every drain joins one pipe under the floor
    (T_WHERE - 0.01, (380, -560, 50), (380, 0, -80), 26),
    (T_WHERE, (-560, -1500, 480), (-600, 0, -210), 24, "cut"),                              # the lateral to the city main
    (T_OWN - 0.01, (-600, -1460, 440), (-620, 0, -220), 24),
    (T_OWN, (-640, -1560, 520), (-640, 0, -200), 24, "cut"),                                # you own all of it, even under the street
    (T_SO - 0.01, (-640, -1680, 560), (-640, 0, -200), 24),
    (T_SO, (-30, -470, -40), (-105, 0, -120), 28, "cut"),                                   # codes require a cleanout near the house
    (T_UNDER - 0.01, (-50, -430, -50), (-110, 0, -125), 28),
    (T_UNDER, (-170, -250, -40), (-118, 0, -90), 30, "cut"),                                # under the cap: riser, Y, angled toward the street
    (C_("drops") - 0.01, (-170, -250, -40), (-118, 0, -95), 30),
    (C_("drops"), (-175, -260, -150), (-125, 0, -225), 30),
    (T_THAT2 - 0.01, (-180, -255, -160), (-130, 0, -230), 30),
    (T_THAT2, (-220, -400, -140), (-200, 0, -225), 28, "cut"),                              # the snake only goes one way: downstream
    (T_DOWN - 0.01, (-250, -420, -150), (-240, 0, -235), 28),
    (T_TWO, (-120, -430, -110), (-130, 0, -180), 28, "cut"),                                # two-way: a branch facing the house
    (T_SAY - 0.01, (-90, -450, -110), (-100, 0, -190), 28),
    (T_SAY, (-200, -1000, -110), (-200, 0, -210), 26, "cut"),                               # a clog downstream, water stacks up behind it
    (T_HERES - 0.01, (-190, -960, -110), (-190, 0, -210), 26),
    (T_HERES, (TOPX, -30, 120), (TOPX, 0, -10), 40, "cut"),                                 # POV: open the cap and look
    (T_IF1 - 0.01, (TOPX, -22, 92), (TOPX, 0, -12), 40),
    (T_IF1, (TOPX, -20, 88), (TOPX, 0, -15), 42),                                          # water standing in the riser
    (T_THE18 - 0.01, (TOPX, -18, 80), (TOPX, 0, -15), 42),
    (T_THE18, (-200, -980, -100), (-190, 0, -200), 26, "cut"),                              # ...the clog is past the cleanout, toward the street
    (T_IF2 - 0.01, (-220, -960, -100), (-200, 0, -200), 26),
    (T_IF2, (TOPX, -20, 88), (TOPX, 0, -15), 42, "cut"),                                   # dry
    (T_ITS4 - 0.01, (TOPX, -18, 80), (TOPX, 0, -15), 42),
    (T_ITS4, (230, -700, -60), (230, 0, -170), 26, "cut"),                                  # ...it's back in the house
    (T_SOME - 0.01, (250, -680, -60), (240, 0, -170), 26),
    (T_SOME, (-190, -430, 95), (-140, 0, 0), 30, "cut"),                                  # the relief cap pops off
    (T_WHEN - 0.01, (-200, -460, 105), (-145, 0, 0), 30),
    (T_WHEN, (40, -880, 260), (60, 0, -90), 24, "cut"),                                   # sewage spills in the yard, not inside
    (T_BROKEN - 0.01, (40, -840, 240), (60, 0, -90), 24),
    (T_BROKEN, (-165, -150, 50), (-110, 0, 0), 32, "cut"),                                  # a broken cap: shards, rain + dirt in, gas out
    (C_("lets") - 0.01, (-170, -165, 46), (-110, 0, -4), 32),
    (C_("lets"), (-185, -270, 50), (-112, 0, -55), 30, "cut"),
    (T_DO - 0.01, (-190, -280, 40), (-112, 0, -60), 30),
    (T_DO, (-120, -1150, 160), (-60, 0, -60), 24, "cut"),                                   # CTA: house + yard + cleanout, pull back
    (DUR, (-120, -1350, 210), (-60, 0, -60), 24),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(4.0, min(16.0, 0.05 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
else: fx.bake_rigid(max(1, F(T_CRACK) - 6), min(FRAMES, F(T_DO)))
print("[fx] fluid not used: the backup stays inside a 4 in pipe and a riser (filling segments + a rising column read better than a liquid sim); spills = particles")

# ================= export =================
def snake_head(t):
    if iv(t, SNB_W): return SNB_PATH.at(SNB_F(t) * SNB_PATH.L)
    return SNA_PATH.at(SNA_F(t) * SNA_PATH.L)
AP = {"cap": (XC, -4, ZCAP + 4), "riser": (XC - RP, -2, -120), "yfit": (XJA + 6, -2, line_z(XJA) + 12), "lateral": (-620, -2, line_z(-620) + RP),
      "main": (XMAIN, -2, ZMAIN + RMAIN + 6), "drain": (430, -2, line_z(430) + RP), "floordrain": (FD_X, -2, ZB + 2), "foundation": (12, -2, -120),
      "clog": (CLOG_D, -2, line_z(CLOG_D) + RP), "clog_up": (CLOG_U, -2, line_z(CLOG_U) + RP), "snake": snake_head, "branch": (XB - RP, -2, -120),
      "property": (-800, -6, 40), "street": (-1300, -2, -30), "toilet": (210, -2, 125), "stack": (560, -2, -80), "pov": (TOPX + RP, 0, 2),
      "yard": (-420, -2, ground_z(-420)), "basement": (300, -2, -120), "relief": (XC, -4, ZCAP + 8), "spill": (XC - 40, -2, ZCAP)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4],
          "cap_lift": round(C_("cap"), 3), "cap_down": round(C_("y") + 0.2, 3), "cap_pop": round(T_FLY, 3), "cap_land": round(T_FLY + 0.75, 3),
          "crack": round(T_CRACK, 3), "pov_cap_off": round(T_OPEN, 3),
          "snake_a": [round(C_("fed"), 3), round(T_DOWN + 0.4, 3)], "snake_b": [round(C_("branch"), 3), round(C_("both"), 3)],
          "clog_on": [round(T_CLOGS, 3), round(T_CATCH, 3), round(T_IF2, 3), round(T_SOME + 0.2, 3)],
          "fills": [[round(t0, 3), round(t1, 3)] for _, t0, t1, _ in SCEN], "spill": round(T_POPS, 3),
          "rain": [round(T_RAINW - 0.6, 3), round(T_DO, 3)], "dirt": round(T_DIRT, 3), "gas": round(T_GAS, 3),
          "floor_overflow": round(C_("sewage"), 3), "flows": [[round(a, 3), round(min(b, DUR), 3)] for a, b in FLOWS]}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # Rizky 5 Dec 2026 retrofit (pbr textures, sun position, shake)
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
