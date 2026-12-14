# Where your gutter water goes underground (3d-95): "Your downspout can dump hundreds of gallons against your basement wall."
# One big section at y = 0 (camera at -y): a house with a block-wall basement, the roof edge + gutter, a downspout down the siding,
# the yard sloping away. What-if: the downspout splashes at the wall, the soil soaks, red pressure arrows, cracks leak into the
# basement. The fix: the trench is dug, an adapter + buried SOLID pipe sloping away, a cleanout Y with a cap, the pipe turns up into
# a pop-up emitter 10+ ft out; rain fills the pipe, the cap pops up and spreads the water, drops shut, leaves stay out (rigid).
# (P) macro: solid vs perforated pipe (holes leak by the house). Rulers: 5 ft / 10 ft, slope 1/8 in per ft, grade 6 in in 10 ft.
# Illustrative, not to scale (pipe slope and grade exaggerated). Generic, no brand, no text, no people. 1 unit = 1 cm.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--no-rigid-bake]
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
# =====================================================================================================
# ================= downspout-drain-3d =================
# =====================================================================================================
EXT = fx.extensions()
WATC = (0.25, 0.62, 1.0)
DEG = math.radians
def colkeys(bsdf, keys):
    c_in = bsdf.inputs["Emission Color"]
    for t, rgb in keys: c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))
def tube_full(name, pts, r, m_, sm=1):
    P = chaikin([Vector(p) for p in pts], sm)
    o = mesh_obj(name, sweep_bm(P, [r] * len(P), 24, cap=True), m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def box_top(name, x0, x1, y0, y1, ztop, h, m_):
    """box hanging down from ztop (origin at the top, grows down with scale z)"""
    bm = bmesh.new(); add_box(bm, x0, x1, y0, y1, -h, 0); o = mesh_obj(name, bm, m_); o.location.z = ztop; return o
def seg_obj(name, p0, p1, r, m_):
    bm = bmesh.new(); add_seg(bm, p0, p1, r, 6); return mesh_obj(name, bm, m_)
def bracket(name, a, b, m_, tick=5.0, axis="x"):
    """dimension line a -> b (points), with end ticks across"""
    bm = bmesh.new(); add_seg(bm, a, b, 1.5, 6)
    for p in (a, b):
        if axis == "x": add_seg(bm, (p[0] - tick, p[1], p[2]), (p[0] + tick, p[1], p[2]), 0.8, 6)
        else: add_seg(bm, (p[0], p[1], p[2] - tick), (p[0], p[1], p[2] + tick), 0.8, 6)
    return mesh_obj(name, bm, m_)

# ---------- materials ----------
M_SEC = mat("Section", (0.85, 0.30, 0.18), rough=0.5)[0]
M_PIPEIN = mat("PipeInside", (0.12, 0.12, 0.12), rough=0.5)[0]
M_SOIL = mat("Soil", (0.30, 0.21, 0.13), rough=0.95, noise=0.6)[0]
M_BACKF = mat("Backfill", (0.36, 0.26, 0.16), rough=0.95, noise=0.8)[0]
M_LAWN = mat("Lawn", (0.16, 0.34, 0.10), rough=0.9, noise=1.5)[0]
M_BWALL, B_BWALL = mat("BasementWall", (0.55, 0.54, 0.52), rough=0.9, noise=1.0)
M_FOOT = mat("Footing", (0.50, 0.49, 0.47), rough=0.9, noise=1.2)[0]
M_SLAB = mat("Slab", (0.58, 0.57, 0.55), rough=0.9, noise=1.2)[0]
M_SIDING = mat("Siding", (0.80, 0.78, 0.72), rough=0.7)[0]
M_WALLIN = mat("InteriorWall", (0.86, 0.84, 0.80), rough=0.85)[0]
M_FLOOR = mat("Floor", (0.55, 0.38, 0.22), rough=0.6)[0]
M_ROOF = mat("Roof", (0.20, 0.20, 0.22), rough=0.8, noise=3.0)[0]
M_FASCIA = mat("Fascia", (0.92, 0.92, 0.90), rough=0.5)[0]
M_STUD = mat("Stud", (0.80, 0.64, 0.42), rough=0.7)[0]
M_GUT, B_GUT = mat("Gutter", (0.93, 0.93, 0.91), rough=0.35, emit_rgb=(0.30, 0.92, 1.0))
M_DS, B_DS = mat("Downspout", (0.93, 0.93, 0.91), rough=0.35, emit_rgb=(0.30, 0.92, 1.0))
M_SOLID, B_SOLID = mat("SolidPipe", (0.86, 0.88, 0.84), rough=0.4, emit_rgb=(0.30, 0.92, 1.0))
M_ADAPT, B_ADAPT = mat("Adapter", (0.12, 0.12, 0.13), rough=0.5, emit_rgb=(0.98, 0.74, 0.27))
M_CO, B_CO = mat("Cleanout", (0.86, 0.88, 0.84), rough=0.4, emit_rgb=(0.98, 0.74, 0.27))
M_CAPCO = mat("CleanoutCap", (0.75, 0.76, 0.74), rough=0.4)[0]
M_EMIT, B_EMIT = mat("EmitterCap", (0.12, 0.42, 0.14), rough=0.5, emit_rgb=(0.98, 0.74, 0.27))
M_EBODY = mat("EmitterBody", (0.12, 0.30, 0.12), rough=0.5)[0]
M_PERF, B_PERF = mat("PerfPipe", (0.07, 0.07, 0.08), rough=0.45, emit_rgb=(1.0, 0.30, 0.24))
M_BOX = mat("Cardboard", (0.62, 0.47, 0.30), rough=0.8)[0]
M_RUG = mat("Rug", (0.35, 0.18, 0.14), rough=0.95, noise=4.0)[0]
M_CRACK, B_CRACK = emit_mat("Crack", (1.0, 0.25, 0.15), 0.0)
M_ARROW, B_ARROW = emit_mat("PressureArrow", (1.0, 0.30, 0.24), 3.0)
M_DIM, B_DIM = emit_mat("Dimension", (0.30, 0.92, 1.0), 3.0)
M_WB = emit_mat("WaterBead", WATC, 3.0)[0]
M_LEAKB = emit_mat("LeakBead", (1.0, 0.30, 0.24), 3.0)[0]
M_PUD = mat("Puddle", (0.35, 0.55, 0.70), rough=0.05, emit_rgb=WATC)[0]; bsdf_of(M_PUD).inputs["Emission Strength"].default_value = 0.4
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
    return m, mx.inputs[0]
M_WET = wet_mat("WetFront", (0.10, 0.28, 0.50), 0.15, emis=0.25, fac=0.22)[0]
M_TRBACK = mat("TrenchBack", (0.13, 0.09, 0.06), rough=0.95, noise=0.8)[0]
M_WETR = wet_mat("WetSoilRed", (0.55, 0.08, 0.05), 0.3, emis=0.6, fac=0.55)[0]
M_RISE = wet_mat("PipeWater", (0.10, 0.36, 0.75), 0.08, emis=0.8, fac=0.6)[0]
M_SPREAD = wet_mat("LawnWater", (0.20, 0.50, 0.85), 0.05, emis=0.5, fac=0.35)[0]
M_TABLE = mat("Table", (0.10, 0.10, 0.11), rough=0.45, noise=3.0)[0]
M_BACK = mat("Backdrop", (0.025, 0.03, 0.04), rough=0.85)[0]
M_GRASS = mat("Grass", (0.18, 0.40, 0.10), rough=0.9)[0]
M_LEAF = mat("Leaf", (0.55, 0.28, 0.08), rough=0.7, noise=4.0)[0]
M_LEAF2 = mat("Leaf2", (0.62, 0.45, 0.10), rough=0.7, noise=4.0)[0]
M_PEBBLE = mat("Pebble", (0.22, 0.20, 0.18), rough=0.7, noise=8.0)[0]
M_SKYD = new_mat("Sky")[0]
M_DRIP = mat("Drip", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=WATC)[0]; bsdf_of(M_DRIP).inputs["Emission Strength"].default_value = 1.0

# ---------- events (all from words) ----------
T_THATS, T_IF, T_SO = cue("thats"), cue("if"), cue("so")
WHATIF = [(0.0, T_THATS), (T_IF, T_SO)]                           # no buried line: the downspout splashes at the wall
T_DIG, T_ADAPT, T_PIPE, T_BACK = T_SO + 0.25, cue("adapter"), cue("buried") - 0.2, cue("pipe") + 0.3
T_CO = cue("many") - 0.1
LINE_WINS = [(T_THATS, T_IF), (T_PIPE - 0.3, DUR + 1)]
T_FILLS, T_PUSH, T_STOP, T_DROPS = cue("fills"), cue("pushes2"), cue("when3"), cue("drops")
RAIN = [(0.0, T_SO), (cue("when2") - 0.1, T_STOP + 0.6), (cue("where") - 0.2, DUR + 1)]
FLOWS = [(T_THATS, T_IF), (cue("slopes"), cue("guidelines")), (T_FILLS - 0.6, T_STOP + 0.8), (cue("where"), DUR + 1)]
def iv(t, wins): return any(a <= t < b for a, b in wins)
OPEN = [(cue("pop") - 0.05, T_IF), (T_PUSH, T_DROPS), (cue("where") + 0.6, DUR + 1)]
def cap_lift(t):
    for a, b in OPEN:
        if a <= t < b: return 5.0 * ease((t - a) / 0.25) * (1.0 - ease((t - (b - 0.3)) / 0.3))
    return 0.0
SPRAY = [(cue("pop") + 0.1, T_IF), (cue("spreading") - 0.4, T_DROPS), (cue("where") + 0.8, DUR + 1)]

# ================= the section =================
ZB, ZF0, ZF1 = -250.0, -295.0, -265.0                              # basement floor, footing bottom/top
XW0, XW1 = 0.0, 25.0                                               # basement wall (outside face at x = 0)
def ground_z(x):
    if x >= 0: return 0.0
    if x >= -305: return -45.0 * (-x / 305.0)                     # 6 in in the first 10 ft (drawn x3)
    return -45.0 - 0.05 * (-305.0 - x)
YD = 900
# the buried line (finished): downspout -> adapter -> elbow -> sloped solid pipe -> elbow up -> pop-up emitter
XD, RD = -12.0, 5.0                                                # downspout centre x, radius
XE = -338.0                                                        # emitter x (beyond 10 ft = 305 cm)
ZE = ground_z(XE)
def pipe_z(x): return -40.0 + (x + 34.0) * (48.0 / 286.0)          # -40 at x -34, -88 at x -320 (slope drawn big)
RP = 5.5
LINE_PTS = [(XD, 0, 16), (XD, 0, -14), (XD - 3, 0, -32), (-34, 0, pipe_z(-34)), (-320, 0, pipe_z(-320)), (XE + 2, 0, pipe_z(-320) + 4),
            (XE, 0, pipe_z(-320) + 14), (XE, 0, ZE - 4)]
# trench (x range) and soil slices
XTR0, XTR1 = -352.0, -2.0
def band(xc):
    """z band around the pipe at slice centre xc (the front of the soil is recessed there so the half pipe shows)"""
    if xc > -26: return (-50.0, ground_z(xc))                                 # vertical drop by the wall
    if xc < -322: return (pipe_z(-320) - 10, ground_z(xc))                    # riser to the emitter
    z = pipe_z(xc); return (z - RP - 1.5, z + RP + 1.5)
def trench_bot(xc): return min(band(xc)[0], pipe_z(max(-320, min(-34, xc))) - RP - 8)
box("SoilFar", -2600, -800, 0, YD, -700, ground_z(-800) - 6, M_SOIL)
box("LawnFar", -2600, -800, 0, YD, ground_z(-800) - 6, ground_z(-800), M_LAWN)
box("SoilDeepAll", -2600, 700, 0, YD, -1600, -700, M_SOIL)
FILL, PLUG = [], []
x = -800.0; k = 0
while x < 0.0:
    w = 20.0 if (x < XTR0 - 1 or x >= XTR1) else 8.0
    xa, xb = x, min(0.0, x + w); xc = (xa + xb) / 2; zt = min(ground_z(xa), ground_z(xb))
    if XTR0 <= xc <= XTR1:
        zb = trench_bot(xc); b0, b1 = band(xc); b1 = min(b1, zt - 6)
        box(f"SoilLow{k}", xa, xb + 0.3, 0, YD, -700, zb, M_SOIL)
        box(f"SoilBehind{k}", xa, xb + 0.3, 32, YD, zb, zt - 6, M_TRBACK)
        box(f"LawnBehind{k}", xa, xb + 0.3, 32, YD, zt - 6, zt, M_LAWN)
        parts = []
        if b0 > zb + 0.5: parts.append(box(f"FillLo{k}", xa, xb + 0.3, 0, 32, zb, b0, M_BACKF))
        parts.append(box(f"FillBand{k}", xa, xb + 0.3, 9, 32, b0, b1, M_BACKF))
        if zt - 6 > b1 + 0.5: parts.append(box(f"FillHi{k}", xa, xb + 0.3, 0, 32, b1, zt - 6, M_BACKF))
        parts.append(box(f"FillLawn{k}", xa, xb + 0.3, 0, 32, zt - 6, zt, M_LAWN))
        pl = box(f"Plug{k}", xa, xb + 0.3, 0, 9, b0, b1, M_BACKF)
        u = (xc - XTR1) / (XTR0 - XTR1)                            # 0 at the wall, 1 at the emitter
        t_dig = T_DIG + 1.1 * u; t_back = T_BACK + 0.9 * (1 - u)
        for o in parts: windows(o, [(0, t_dig), (t_back, DUR + 1)])
        windows(pl, [(0, T_THATS), (T_IF, t_dig)])
        FILL += parts; PLUG.append(pl)
    else:
        box(f"Soil{k}", xa, xb + 0.3, 0, YD, -700, zt - 6, M_SOIL)
        box(f"Lawn{k}", xa, xb + 0.3, 0, YD, zt - 6, zt, M_LAWN)
    x = xb; k += 1
box("SoilUnder", XW0, 700, 0, YD, -700, ZF0, M_SOIL)
box("SoilBelowSlab", 55, 600, 0, YD, ZF0, ZB - 12, M_SOIL)
box("LawnBack", -2600, 2600, YD, 6000, -80, -74, M_LAWN)
# the house: footing, block wall, slab, ground floor, walls, roof, fascia
box("Footing", XW0, 55, 0, YD, ZF0, ZF1, M_FOOT)
box("BlockWall", XW0, XW1, 0, YD, ZF1, 20, M_BWALL)
box("WallEnd", 600, 625, 0, YD, ZF1, 20, M_BWALL)
box("Slab", XW1, 600, 0, YD, ZB - 12, ZB, M_SLAB)
box("Floor1", XW0, 625, 0, YD, 20, 40, M_FLOOR)
for j in range(7): box(f"Joist{j}", 40 + 85 * j, 46 + 85 * j, 0, YD - 20, -5, 20, M_STUD)
box("HouseWallFront", XW0, 18, 0, YD, 20, 300, M_SIDING)
box("HouseWallBack", XW0, 625, YD - 20, YD, 40, 300, M_WALLIN)
box("HouseWallEnd", 607, 625, 0, YD, 40, 300, M_SIDING)
box("BWallBack", XW1, 600, YD - 20, YD, ZB, 20, M_BWALL)
box("Ceiling", XW0, 625, 0, YD, 300, 312, M_WALLIN)
prism("Roof", [(-62, 312), (685, 312), (312, 470)], 0, YD, M_ROOF)
box("Fascia", -64, -58, 0, YD, 300, 316, M_FASCIA)
RUG = box("Rug", 120, 420, 40, 380, ZB, ZB + 1.2, M_RUG)
for j, (bx, bz, s) in enumerate(((60, ZB, 45), (60, ZB + 45, 38), (110, ZB, 40), (470, ZB, 50))):
    rbox(f"Box{j}", bx, bx + s, 120, 120 + s, bz, bz + s, 1.5, M_BOX)
# gutter (U channel along y, cut open at the front) + downspout (half pipe, always) down the siding
GUT = open_box("Gutter", -84, -64, 0, YD, 296, 312, 1.2, M_GUT, open_=("front", "top"))
DS_PTS = [(-74, 0, 297), (-74, 0, 286), (XD, 0, 262), (XD, 0, 250), (XD, 0, 16)]
DSO, _ = pipe("Downspout", DS_PTS, RD, M_DS, smooth=2)
for zb_ in (230, 120): box(f"Strap{int(zb_)}", XD - 6, 0, -0.5, 7, zb_, zb_ + 3, M_FASCIA)
glow(B_GUT, pulse(cue("gutters"), 1.2, hold=1.2))
glow(B_DS, pulse(cue("downspouts"), 1.2, hold=0.8) + pulse(cue("downspout2"), 1.2, hold=1.2)[1:])
# what-if end: a short elbow out at the wall + splash
ELB, _ = pipe("ElbowOut", [(XD, 0, 18), (XD, 0, 8), (XD - 6, 0, 4), (-34, 0, 3)], RD, M_DS, smooth=2)
for o in (ELB, bpy.data.objects["ElbowOutIn"]): windows(o, WHATIF)
SPL = cyl("SplashEmitter", 2.5, 1.0, "X", (-37, -3, 3), M_WB, seg=8)
pm_spl = fx.particles(SPL, "rain", 1, F(T_SO), count=900)
if pm_spl:
    ps = pm_spl.particle_system.settings; ps.normal_factor = 30; ps.lifetime = 10; ps.particle_size = 1.1; ps.instance_object.data.materials[0] = M_DRIP
    windows(ps.instance_object, WHATIF)
# ---- the line (dropped into the trench on "buried") ----
LINEG = empty("LineRoot", (0, 0, 0))
LO, LPTS = pipe("BuriedPipe", LINE_PTS[1:], RP, M_SOLID, smooth=2)
for o in (LO, bpy.data.objects["BuriedPipeIn"]): o.parent = LINEG; o.matrix_parent_inverse = Matrix.Identity(4)
EB, _ = pipe("EmitterBody", [(XE, 0, pipe_z(-320) + 6), (XE, 0, ZE - 1)], 8.0, M_EBODY, smooth=0)
for o in (EB, bpy.data.objects["EmitterBodyIn"]): o.parent = LINEG; o.matrix_parent_inverse = Matrix.Identity(4)
bake_loc(LINEG, lambda t: (0, 0, 0.0 if (t < T_IF or t >= T_PIPE + 0.6) else 140.0 * (1 - ease((t - T_PIPE) / 0.6))))
windows(LINEG, LINE_WINS)
glow(B_SOLID, pulse(cue("pipe"), 0.9, hold=0.6) + pulse(cue("solid"), 1.2, hold=1.0)[1:] + pulse(cue("slopes"), 0.8, hold=1.2)[1:])
# adapter collar at the downspout base (drops on "adapter")
ADG = empty("AdapterRoot", (0, 0, 0))
AD = half_rev("Adapter", rrect(RD - 0.2, RD + 1.8, 6, 22, 0.6), M_ADAPT, sec=M_SEC, loc=(XD, 0, 0)); AD.parent = ADG; AD.matrix_parent_inverse = Matrix.Identity(4)
AD.rotation_euler = (0, 0, 0)
bake_loc(ADG, lambda t: (0, 0, 0.0 if (t < T_IF or t >= T_ADAPT + 0.4) else 60.0 * (1 - ease((t - T_ADAPT + 0.1) / 0.5))))
windows(ADG, [(T_THATS, T_IF), (T_ADAPT - 0.1, DUR + 1)])
glow(B_ADAPT, pulse(cue("adapter"), 1.5, hold=0.9))
# cleanout Y: a branch up and out at the base, with a cap
COG = empty("CleanoutRoot", (0, 0, 0))
CO_A, CO_B = (XD - 2, 0, 6), (XD - 20, 0, 24)
CO, _ = pipe("CleanoutBranch", [CO_A, CO_B], RD, M_CO, smooth=0)
for o in (CO, bpy.data.objects["CleanoutBranchIn"]): o.parent = COG; o.matrix_parent_inverse = Matrix.Identity(4)
CAPG = empty("CleanoutCapRoot", CO_B); CAPG.parent = COG; CAPG.matrix_parent_inverse = Matrix.Identity(4)
CAPC = cyl("CleanoutCap", RD + 1.2, 4.0, "Z", (0, 0, 1.5), M_CAPCO, parent=CAPG, seg=24)
CAPG.rotation_euler = (0, DEG(-45), 0)
def co_cap(t):
    u = ease((t - cue("leaves")) / 0.3) * (1 - ease((t - cue("pipe2") + 0.4) / 0.3))
    return (CO_B[0] - 7 * u, 0, CO_B[2] + 7 * u)
bake_loc(CAPG, co_cap)
bake_loc(COG, lambda t: (0, 0, 0.0 if (t < T_IF or t >= T_CO + 0.5) else 50.0 * (1 - ease((t - T_CO) / 0.5))))
windows(COG, [(T_THATS, T_IF), (T_CO, DUR + 1)])
glow(B_CO, pulse(cue("cleanout"), 1.5, hold=1.2))
# leaf bits caught at the bottom elbow (the clog the cleanout is for)
random.seed(3)
for j in range(7):
    lf = rbox(f"ClogLeaf{j}", 0, 3.2, 0, 2.2, 0, 0.4, 0.2, M_LEAF if j % 2 else M_LEAF2)
    lf.location = (XD - 3 - random.uniform(0, 14), random.uniform(1.0, 3.0), -30 + random.uniform(-3, 4)); lf.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), 0)
    windows(lf, [(cue("leaves") + 0.1, cue("pipe2"))])
# pop-up emitter cap (flush with the grass, lifts when the pipe is full)
CAPE = cyl("EmitterCap", 10.0, 2.2, "Z", (0, 0, 0), M_EMIT, seg=40)
for j in range(8):
    a = j * math.pi / 4; s_ = seg_obj(f"CapSlot{j}", (3.5 * math.cos(a), 3.5 * math.sin(a), 1.15), (8.0 * math.cos(a), 8.0 * math.sin(a), 1.15), 0.5, M_EBODY)
    s_.parent = CAPE; s_.matrix_parent_inverse = Matrix.Identity(4)
bake_loc(CAPE, lambda t: (XE, 0, ZE + 0.2 + cap_lift(t)))
windows(CAPE, LINE_WINS)
glow(B_EMIT, pulse(cue("emitter"), 1.5, hold=0.8) + pulse(cue("cap"), 1.5, hold=0.8)[1:])
COLL = box("EmitterSkirt", XE - 9, XE + 9, -1, 9, ZE - 2, ZE, M_EBODY); windows(COLL, LINE_WINS)
# water inside the line: beads (gutter -> downspout -> pipe -> emitter) + the pipe filling from the low end
FULL_PATH = Path(chaikin([Vector(p) for p in [(-74, 300, 304), (-74, 20, 302), (-74, 0, 290)] + [(p[0], 0, p[2]) for p in DS_PTS[2:]] + [(p[0], 0, p[2]) for p in LINE_PTS[1:]]], 2))
for j in range(3):
    pth = Path([Vector((v.x, 1.8 + 1.0 * j, v.z - 1.5)) for v in FULL_PATH.p])
    beads(f"LineB{j}", pth, 26, 1.7, M_WB, FLOWS, 140.0 + 15 * j)
FILLSEG = []
for j in range(6):
    xa_, xb_ = -320 + 45 * j, -320 + 45 * (j + 1)
    pts = [(xa_, 0, pipe_z(xa_)), (xb_, 0, pipe_z(xb_))]
    bm = sweep_bm([Vector((p[0], 0, p[2])) for p in pts], [RP - 0.7] * 2, 20, cap=True); cut_front(bm, 0.0)
    o = mesh_obj(f"PipeWater{j}", bm, M_RISE); o.parent = LINEG; o.matrix_parent_inverse = Matrix.Identity(4)
    windows(o, [(T_FILLS + 0.18 * j, T_STOP + 0.5 + 0.12 * (5 - j)), (cue("where") + 0.1 * j, DUR + 1)])
bm = sweep_bm([Vector((XE, 0, pipe_z(-320) + 2)), Vector((XE, 0, ZE - 2))], [7.0, 7.0], 24, cap=True); cut_front(bm, 0.0)
RISER = mesh_obj("RiserWater", bm, M_RISE)
windows(RISER, [(T_PUSH - 0.4, T_DROPS), (cue("where") + 0.5, DUR + 1)])
# spray + spreading water on the lawn
SPE = cyl("SprayEmitter", 6.0, 1.0, "Z", (XE, 0, ZE + 4), M_WB, seg=12)
bake_loc(SPE, lambda t: (XE, 0, ZE + 3 + cap_lift(t)))
pm_spr = fx.particles(SPE, "rain", 1, FRAMES, count=1400)
if pm_spr:
    ps = pm_spr.particle_system.settings; ps.normal_factor = 18; ps.lifetime = 8; ps.particle_size = 0.9; ps.instance_object.data.materials[0] = M_DRIP
    windows(ps.instance_object, SPRAY)
SPREAD = cyl("LawnWater", 60, 0.6, "Z", (0, 0, 0), M_SPREAD, seg=48); SPREAD.location = (XE, 20, ZE + 0.3)
def spread_s(t):
    for a, b in SPRAY:
        if a <= t < b + 1.5: return max(0.02, ease((t - a) / 1.6) * (1 - 0.5 * ease((t - b) / 1.5)))
    return 0.02
bake_scale(SPREAD, lambda t: (spread_s(t), spread_s(t), 1.0))
windows(SPREAD, [(a, b + 1.5) for a, b in SPRAY])
# ---- what-if: wet soil at the wall, pressure arrows, cracks, leaks, puddle ----
WETF = box_top("WetFront", -120, -1, -0.9, -0.6, -1.0, 262, M_WET)
def wet_s(t):
    if t < T_THATS: return 0.25 + 0.35 * ease(t / 3.5)
    if T_IF <= t < T_SO: return 0.25 + 0.75 * ease((t - cue("soaks")) / 2.5)
    return 0.001
bake(WETF, "scale", 2, [max(0.001, wet_s(t)) for t in TS])
windows(WETF, WHATIF)
CRK = []
for j, zc in enumerate((-120, -185, -225)):
    bm = bmesh.new()
    pts = [(XW0 - 0.5, -0.6, zc + 6), (XW0 + 8, -0.6, zc + 1), (XW0 + 14, -0.6, zc + 4), (XW1 + 0.5, -0.6, zc - 2)]
    add_poly(bm, pts, 0.9, 6); CRK.append(mesh_obj(f"Crack{j}", bm, M_CRACK))
glow(B_CRACK, [(0.0, 0.0), (cue("every") - 0.1, 0.0), (cue("crack") - 0.1, 6.0), (T_SO - 0.2, 6.0), (T_SO, 0.0)])
for o in CRK: windows(o, [(T_IF, T_SO)])
for j, zc in enumerate((-122, -186, -226)):
    P = Path([Vector((XW1 + 1, -2, zc)), Vector((XW1 + 18, -2, zc - 3)), Vector((XW1 + 30, -2, zc - 30)), Vector((XW1 + 34, -2, ZB + 2))])
    beads(f"LeakB{j}", P, 6, 1.6, M_WB, [(cue("every") + 0.1, T_SO)], 45.0)
PUD = cyl("Puddle", 60, 0.8, "Z", (0, 0, 0), M_PUD, seg=40); PUD.location = (120, 40, ZB + 1.6)
bake_scale(PUD, lambda t: (max(0.01, ease((t - cue("every")) / 1.5)) if T_IF <= t < T_SO else 0.01,) * 2 + (1.0,))
windows(PUD, [(T_IF, T_SO)])
for j in range(6):
    z = -40 - 38 * j; L_ = 18 + 9 * j
    bm = bmesh.new(); add_arrow(bm, (-6 - L_, z), (1, 0), L_, 7.0, y=-1.5)
    a = mesh_obj(f"Arrow{j}", bm, M_ARROW)
    windows(a, [(cue("pushes") + 0.05 * j, T_SO - 0.1)])
    bake_scale(a, lambda t, j=j: (1.0 + 0.10 * math.sin(2 * math.pi * 1.2 * t + j), 1.0, 1.0))
for j in range(4):                                                 # splash water soaking down along the wall (what-if)
    P = Path([Vector((-36 + 6 * j, -1.5, 0)), Vector((-28 + 5 * j, -1.5, -60)), Vector((-12 + 2 * j, -1.5, -150)), Vector((-3, -1.5, -240))])
    beads(f"SoakB{j}", P, 6, 1.8, M_WB, WHATIF, 34.0 + 5 * j)
# ---- rulers: 5 ft / 10 ft from the wall, slope along the pipe, grade 6 in over 10 ft ----
def ground_line(name, x0, x1, dz=3.0, y=-5.0):
    pts = [(x0 + (x1 - x0) * i / 12, y, ground_z(x0 + (x1 - x0) * i / 12) + dz) for i in range(13)]
    bm = bmesh.new(); add_poly(bm, pts, 1.8, 6); return mesh_obj(name, bm, M_DIM)
R5 = ground_line("Ruler5", -1, -152); windows(R5, [(cue("five") - 0.1, cue("out5"))])
R10 = ground_line("Ruler10", -152, -305); windows(R10, [(cue("ten") - 0.1, cue("out5"))])
for nm, xx, t0 in (("Tick5", -152, cue("five")), ("Tick10", -305, cue("ten"))):
    o = seg_obj(nm, (xx, -5, ground_z(xx) - 4), (xx, -5, ground_z(xx) + 26), 1.8, M_DIM); windows(o, [(t0 - 0.1, cue("out5"))])
SLOPEH = seg_obj("SlopeLevel", (-34, -8, pipe_z(-34)), (-280, -8, pipe_z(-34)), 0.8, M_DIM)
SLOPEV = bracket("SlopeDrop", (-280, -8, pipe_z(-34)), (-280, -8, pipe_z(-280)), M_DIM, axis="x")
for o in (SLOPEH, SLOPEV): windows(o, [(cue("eighth") - 0.3, cue("guidelines"))])
GRADEH = seg_obj("GradeLevel", (0, -6, 2), (-305, -6, 2), 1.6, M_DIM)
GRADEV = bracket("GradeDrop", (-305, -6, 2), (-305, -6, ground_z(-305) + 1), M_DIM, axis="x")
windows(GRADEH, [(cue("ground2") - 0.1, cue("where"))]); windows(GRADEV, [(cue("six2") - 0.1, cue("where"))])
GL = ground_line("GradeGlow", -1, -305, dz=1.2, y=-3.0); windows(GL, [(cue("helps") - 0.1, cue("where"))])
# ---- rigid: leaves blown onto the closed emitter cap ----
LEAVES = []
random.seed(7)
for j in range(12):
    o = rbox(f"FallLeaf{j}", -3.4, 3.4, -2.3, 2.3, -0.25, 0.25, 0.4, M_LEAF if j % 2 else M_LEAF2)
    o.location = (XE + random.uniform(-14, 14) * (1.0 if j < 7 else 2.2), random.uniform(-8, 6), ZE + 16 + 3 * j); o.rotation_euler = (random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6), random.uniform(0, 3))
    LEAVES.append(o); windows_r(o, [(cue("leaves2") - 0.7, cue("ground2"))])
LCOL = box("LeafCollider", XE - 60, XE + 60, -20, 30, ZE - 30, ZE + 4, M_LAWN); LCOL.hide_render = True
CCOL = cyl("CapCollider", 10.0, 2.4, "Z", (XE, 0, ZE + 4.6), M_EMIT, seg=24); CCOL.hide_render = True
def center_origin(o):
    c = sum((Vector(v.co) for v in o.data.vertices), Vector()) / len(o.data.vertices)
    o.data.transform(Matrix.Translation(-c)); o.location = o.location + c
for o in (LCOL, CCOL): center_origin(o)               # Bullet box shapes are centred on the object origin
fx.rigid(LEAVES, passive=[LCOL, CCOL], mass=0.01, friction=0.8, bounce=0.05)
try:
    scene.rigidbody_world.effector_weights.gravity = 0.5      # thin leaves: slower fall
    scene.rigidbody_world.substeps_per_frame = 20
    for o in (LCOL, CCOL): o.rigid_body.collision_shape = "BOX"; o.rigid_body.collision_margin = 0.5
    for o in LEAVES: o.rigid_body.collision_shape = "BOX"; o.rigid_body.collision_margin = 0.2
except Exception as e: print("[fx] rigid world tweak skipped", e)
for o in LEAVES:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(cue("leaves2") - 0.6 + 0.08 * LEAVES.index(o)))
        linearize(o)
    except Exception as e: print("[fx] leaf kinematic key skipped", e)
# ================= (P) macro: solid vs perforated =================
PX = 5000.0
studio("PStudio", PX, ztab=-85.0, w=420)
for nm, zc, m_, holes in (("MacroSolid", 40.0, M_SOLID, False), ("MacroPerf", -32.0, M_PERF, True)):
    bm = sweep_bm([Vector((PX - 70, 0, zc)), Vector((PX + 70, 0, zc))], [18, 18], 48, cap=False); cut_front(bm, 0.0, fill=False)
    mp = mesh_obj(nm, bm, m_); solidify(mp, 1.4)
    bm = sweep_bm([Vector((PX - 70, 0, zc)), Vector((PX + 70, 0, zc))], [16.5, 16.5], 48, cap=False); cut_front(bm, 0.0, fill=False)
    mesh_obj(nm + "In", bm, M_PIPEIN)
    if holes:
        for j in range(7):
            for a in (DEG(-35), DEG(-70)):
                h = cyl(f"MHole{j}_{int(math.degrees(a))}", 2.6, 3.0, "Y", (0, 0, 0), M_LEAKB, seg=12)
                h.location = (PX - 60 + 20 * j, 17.4 * math.cos(a), zc + 17.4 * math.sin(a))
                h.rotation_euler = (a, 0, 0)
    windows(mp, [(cue("pipe2") - 0.1, cue("slopes"))])
B_MHOLE = bsdf_of(M_LEAKB)
box("MacroSoil", PX - 85, PX + 85, 0, 80, -85, -58, M_SOIL)
MWET = box_top("MacroWet", PX - 80, PX + 80, -0.9, -0.6, -58.5, 26, M_WETR)
bake(MWET, "scale", 2, [max(0.001, ease((t - cue("holes") - 0.3) / 1.6)) for t in TS])
windows(MWET, [(cue("holes"), cue("slopes"))])
beads("MSolidB", Path([Vector((PX - 70, 6, 36)), Vector((PX + 70, 6, 36))]), 9, 2.4, M_WB, [(cue("pipe2"), cue("slopes"))], 60.0)
beads("MPerfB", Path([Vector((PX - 70, 6, -38)), Vector((PX + 70, 6, -38))]), 9, 2.4, M_WB, [(cue("not") - 0.1, cue("slopes"))], 60.0)
for j in range(7):
    hx = PX - 60 + 20 * j
    beads(f"MLeakB{j}", Path([Vector((hx, 8, -46)), Vector((hx + 3, 6, -52)), Vector((hx + 6, 4, -60))]), 2, 1.8, M_LEAKB, [(cue("holes") + 0.1 * (j % 3), cue("slopes"))], 16.0)
for o in [bpy.data.objects[n] for n in ("MacroSolidIn", "MacroPerfIn")]: windows(o, [(cue("pipe2") - 0.1, cue("slopes"))])
area("PKey", (PX - 160, -260, 180), 240, 1.8e5, (1.0, 0.95, 0.9), (PX, 0, 0))
area("PRim", (PX + 200, 120, 60), 180, 0.9e5, (0.75, 0.85, 1.0), (PX, 0, 0))
# rain over the yard + roof (beads sliding down the roof into the gutter)
RAINE = box("RainEmitter", -900, 700, -400, 600, 700, 701, M_WB)
pm_rain = fx.particles(RAINE, "rain", 1, FRAMES, count=6000)
if pm_rain:
    ps = pm_rain.particle_system.settings; ps.instance_object.data.materials[0] = M_DRIP; ps.particle_size = 0.6; ps.lifetime = 30
for j, yy in enumerate((120, 260, 420, 580, 740)):
    P = Path([Vector((300, yy, 466)), Vector((60, yy, 365)), Vector((-60, yy, 314)), Vector((-74, yy, 304)), Vector((-74, 10, 302))])
    beads(f"RoofB{j}", P, 7, 2.2, M_WB, [(cue("one") - 0.2, T_IF)], 120.0)
# lawn tufts + pebbles (scatter)
gr = bmesh.new()
for j in range(5):
    a = j * 1.25; add_seg(gr, (0, 0, 0), (1.5 * math.cos(a), 1.5 * math.sin(a), 7), 0.3, seg=4)
GRASS = mesh_obj("GrassTuft", gr, M_GRASS); GRASS.location = (0, 0, -3000)
PEB = obj_from("PebbleInst", sphere_mesh("PebbleMe", 1.2, 1), M_PEBBLE, loc=(0, 0, -3000))
for o in [o for o in bpy.data.objects if o.name.startswith(("Lawn", "LawnBehind", "FillLawn")) and o.type == "MESH"][::3]:
    fx.scatter(o, GRASS, density=0.012, scale_min=0.6, scale_max=1.4, seed=hash(o.name) % 97)
for o in [o for o in bpy.data.objects if o.name.startswith("SoilLow")][::4]:
    fx.scatter(o, PEB, density=0.004, scale_min=0.5, scale_max=1.3, seed=hash(o.name) % 89)
EMITTERS = [SPL, SPE, RAINE]

# ================= world + lights =================
fx.hdri("courtyard", strength=0.45, show_background=False)
_nt = M_SKYD.node_tree; _b = bsdf_of(M_SKYD)
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _sep = _nt.nodes.new("ShaderNodeSeparateXYZ"); _nt.links.new(_tc.outputs["Object"], _sep.inputs[0])
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = -100; _mr.inputs[2].default_value = 2500; _nt.links.new(_sep.outputs["Z"], _mr.inputs[0])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.55, 0.60, 0.66, 1); _cr.color_ramp.elements[1].color = (0.24, 0.29, 0.38, 1)
_nt.links.new(_mr.outputs[0], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Emission Color"]); _b.inputs["Emission Strength"].default_value = 1.0
_b.inputs["Base Color"].default_value = (0, 0, 0, 1)
box("SkyBackdrop", -7000, 7000, 5900, 6000, -800, 6000, M_SKYD)
random.seed(11)
for j in range(6):
    hx = -2600 + 800 * j + random.uniform(-80, 80)
    box(f"NHouse{j}", hx, hx + 380, 3200, 3500, -80, 200, M_SIDING); prism(f"NRoof{j}", [(hx - 30, 200), (hx + 410, 200), (hx + 190, 330)], 3180, 3520, M_ROOF)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 2.0; sun_d.angle = DEG(8); sun_d.color = (0.92, 0.95, 1.0)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (DEG(50), DEG(20), DEG(-30))
area("YFill", (-300, -900, 250), 900, 5.0e6, (0.85, 0.90, 1.0), (-200, 0, -60))
area("LineKey", (-180, -320, 60), 260, 2.2e5, (1.0, 0.95, 0.88), (-180, 0, -60))
area("BaseKey", (300, -260, -120), 260, 2.6e5, (1.0, 0.95, 0.88), (300, 100, -200))
area("EaveKey", (-150, -300, 380), 160, 1.2e5, (1.0, 0.95, 0.88), (-60, 0, 290))
fx.glare(threshold=1.0, strength=0.3, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
SHOTS = [
    (0.0, (-130, -430, 20), (-30, 0, -70), 26),                                         # hook: the downspout splashing at the wall, soil soaking
    (T_THATS - 0.01, (-120, -400, 10), (-25, 0, -75), 26),
    (T_THATS, (-175, -780, 30), (-175, 0, -50), 24, "cut"),                             # the smart way: buried line, the emitter pops up in the lawn
    (cue("one") - 0.01, (-185, -740, 20), (-180, 0, -50), 24),
    (cue("one"), (-260, -760, 560), (-40, 0, 330), 26, "cut"),                          # rain on the roof, beads into the gutter
    (cue("gutters") - 0.01, (-240, -700, 520), (-40, 0, 320), 26),
    (cue("gutters"), (-150, -300, 360), (-60, 0, 290), 30, "cut"),                      # the gutter funnels into the downspout
    (T_IF - 0.01, (-120, -300, 200), (-30, 0, 160), 30),
    (T_IF, (-110, -500, -20), (20, 0, -110), 28, "cut"),                                # what-if: splash at the wall, soak, arrows, cracks
    (T_SO - 0.01, (-90, -470, -40), (30, 0, -120), 28),
    (T_SO, (-170, -600, 0), (-160, 0, -70), 26, "cut"),                                # dig, adapter, buried pipe
    (cue("many") - 0.01, (-120, -540, 20), (-110, 0, -40), 26),
    (cue("many"), (-70, -190, 30), (-20, 0, 0), 32, "cut"),                             # cleanout Y + cap
    (cue("pipe2") - 0.01, (-64, -175, 26), (-20, 0, 0), 32),
    (cue("pipe2"), (PX, -270, 6), (PX, 0, 2), 34, "cut"),                               # solid vs perforated (macro)
    (cue("slopes") - 0.01, (PX, -255, 6), (PX, 0, 2), 34),
    (cue("slopes"), (-160, -430, -30), (-160, 0, -66), 30, "cut"),                      # slope along the pipe, gravity
    (cue("guidelines") - 0.01, (-170, -410, -36), (-165, 0, -66), 30),
    (cue("guidelines"), (-170, -900, 140), (-165, 0, -40), 24, "cut"),                  # 5 ft / 10 ft from the foundation
    (cue("out5") - 0.01, (-180, -880, 120), (-170, 0, -40), 24),
    (cue("out5"), (-300, -230, -10), (-336, 0, -62), 32, "cut"),                        # elbow up into the pop-up emitter, flush with the grass
    (cue("when2") - 0.01, (-305, -215, -14), (-336, 0, -60), 32),
    (cue("when2"), (-280, -300, 10), (-336, 0, -55), 30, "cut"),                         # rain: the pipe fills, the cap pops, water spreads
    (T_STOP - 0.01, (-290, -280, 4), (-336, 0, -55), 30),
    (T_STOP, (-300, -200, -8), (-338, 0, -48), 34, "cut"),                              # flow stops, cap drops shut, leaves land on it
    (cue("ground2") - 0.01, (-310, -190, -10), (-338, 0, -48), 34),
    (cue("ground2"), (-150, -820, 60), (-150, 0, -30), 26, "cut"),                      # grade: 6 in in the first 10 ft
    (cue("where") - 0.01, (-150, -790, 50), (-150, 0, -30), 26),
    (cue("where"), (-160, -950, 120), (-130, 0, -10), 24, "cut"),                       # CTA: house + yard in the rain, emitter popping
    (DUR, (-160, -1120, 150), (-130, 0, -10), 24),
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
if pm_rain: windows(pm_rain.particle_system.settings.instance_object, RAIN)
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
T_LEAF = cue("leaves2") - 0.6
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(T_LEAF) - 6), min(FRAMES, F(cue("ground2") + 0.2)))
print("[fx] fluid not used: water stays inside a 4 in pipe and a small emitter (beads + the filling segments read better than a liquid sim); spray = particles")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"gutter": (-74, -2, 300), "downspout": (XD - 4, -2, 70), "downspout_hi": (XD - 4, -2, 215), "wall": (XW0 + 12, -2, -120), "foundation": (12, -2, -190),
      "crack": (XW1 + 2, -2, -186), "basement": (250, -2, -180), "soil": (-70, -2, -90), "splash": (-36, -3, 4),
      "adapter": (XD - 7, -2, 14), "cleanout": (CO_B[0] - 4, -2, CO_B[2] + 4), "pipe": (-170, -4, pipe_z(-170) + RP), "elbow": (XE + 4, -4, pipe_z(-320) + 8),
      "emitter": (XE - 9, -4, ZE + 2), "cap": (XE, -4, ZE + 3), "lawn": (-250, -4, ground_z(-250) + 2), "slope": (-280, -8, (pipe_z(-34) + pipe_z(-280)) / 2),
      "ft5": (-152, -5, ground_z(-152) + 16), "ft10": (-305, -5, ground_z(-305) + 16), "grade": (-305, -6, ground_z(-305) / 2),
      "solid": (PX + 45, -2, 58), "perforated": (PX + 45, -2, -14), "roof": (100, 300, 420)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "rain": [[round(a, 3), round(min(b, DUR), 3)] for a, b in RAIN],
          "whatif": [[round(a, 3), round(b, 3)] for a, b in WHATIF], "dig": round(T_DIG, 3), "adapter_land": round(T_ADAPT + 0.4, 3),
          "pipe_land": round(T_PIPE + 0.6, 3), "backfill": round(T_BACK, 3), "cleanout_land": round(T_CO + 0.5, 3),
          "co_cap_off": round(cue("leaves"), 3), "co_cap_on": round(cue("pipe2") - 0.1, 3),
          "cap_open": [round(a, 3) for a, b in OPEN], "cap_shut": [round(b, 3) for a, b in OPEN if b < DUR],
          "spray": [[round(a, 3), round(min(b, DUR), 3)] for a, b in SPRAY], "leaves_drop": round(T_LEAF, 3),
          "flows": [[round(a, 3), round(min(b, DUR), 3)] for a, b in FLOWS]}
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
