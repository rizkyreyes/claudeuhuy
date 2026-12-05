# How a sinking house gets lifted back up (3d-100): "A sinking house can be lifted back up, and its own weight does the hard part."
# House section at y = 0 (camera at -y): one-storey brick house (facade in the section plane, window + door, stem wall + shallow strip
# footing). The facade is split along a stair-step crack; the left part (wall + stem + footing) rotates about the bottom of the crack,
# so the left corner SINKS (crack opens wider at the top) and is later LIFTED back toward level by three steel push piers.
# Soil layers in the cut face: weak clay (with a dry zone + desiccation cracks, a loose-fill band and a leaking drain that washes a void
# under the footing), a firm layer, bedrock. Station (P) at x = 4000: a big pier close-up beside a footing (pit dug in 3 bites, bracket,
# steel tube sections, hydraulic ram on a drive frame, pressure gauge), with a ghost house above (its weight = the reaction).
# Illustrative, not to scale (depth compressed, movement exaggerated). Generic, no brand, no text, no people. 1 unit = 1 cm.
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
# ================= tree-roots-foundation-3d =================
# =====================================================================================================
EXT = fx.extensions()
WATC = (0.25, 0.62, 1.0)
DEG = math.radians
def iv(t, wins): return any(a <= t < b for a, b in wins)
def tube_full(name, pts, r, m_, sm=1, r1=None):
    P = chaikin([Vector(p) for p in pts], sm)
    rr = [r + ((r1 if r1 is not None else r) - r) * i / max(1, len(P) - 1) for i in range(len(P))]
    o = mesh_obj(name, sweep_bm(P, rr, 16, cap=True), m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def seg_obj(name, p0, p1, r, m_):
    bm = bmesh.new(); add_seg(bm, p0, p1, r, 6); return mesh_obj(name, bm, m_)
def bracket(name, a, b, m_, tick=6.0, axis="z"):
    """dimension line a -> b with end ticks across (axis = tick direction)"""
    bm = bmesh.new(); add_seg(bm, a, b, 1.6, 6)
    for p in (a, b):
        if axis == "x": add_seg(bm, (p[0] - tick, p[1], p[2]), (p[0] + tick, p[1], p[2]), 1.0, 6)
        else: add_seg(bm, (p[0], p[1], p[2] - tick), (p[0], p[1], p[2] + tick), 1.0, 6)
    return mesh_obj(name, bm, m_)
def grow_tube(name, pts, r0, r1, m_, t0, t1, wins_end=None, sm=2, nseg=None, keep=None):
    """tube split into pieces that appear one after another from t0 to t1 (t0 <= 0: all there from frame 0).
    keep(x) -> end time for the piece at x (None = DUR + 1). Returns the pieces."""
    P = chaikin([Vector(p) for p in pts], sm); n = nseg or max(2, len(P) - 1)
    idx = [round(i * (len(P) - 1) / n) for i in range(n + 1)]
    out = []
    for k in range(n):
        a, b = idx[k], idx[k + 1]
        if b <= a: continue
        seg = P[a:b + 1]
        ra = r0 + (r1 - r0) * a / (len(P) - 1); rb = r0 + (r1 - r0) * b / (len(P) - 1)
        rr = [ra + (rb - ra) * i / max(1, len(seg) - 1) for i in range(len(seg))]
        o = mesh_obj(f"{name}{k}", sweep_bm(seg, rr, 14, cap=True), m_)
        try: o.data.shade_smooth()
        except Exception: pass
        ts = t0 + (t1 - t0) * k / n if t0 > 0 else 0.0
        te = keep(seg[0].x) if keep else (wins_end or DUR + 1)
        windows(o, [(ts, te)] if te > ts else [])
        out.append(o)
    return out

# =====================================================================================================
# ================= house-underpinning-3d =================
# =====================================================================================================
STEELC = (0.30, 0.92, 1.0)
# ---------- events (all from words) ----------
T_LIFTW, T_WEIGHT, T_WHEN, T_GIVES, T_DROPS, T_CRACKS = cue("lifted"), cue("weight"), cue("when"), cue("gives"), cue("drops"), cue("cracks")
T_WHY, T_CLAY, T_LOOSE, T_PACKS, T_LEAK, T_WASH = cue("why"), cue("clay"), cue("loose"), cue("packs"), cue("leaking"), cue("washes")
T_FOOTW, T_CANT, T_SO, T_DEEPER = cue("the3"), cue("cant"), cue("so"), cue("deeper")
T_CREW, T_DIGS, T_PIT, T_BOLTS, T_BRACKET = cue("a2"), cue("digs"), cue("pit"), cue("bolts"), cue("bracket")
T_TUBE, T_RAMW, T_PUSHES, T_BUT, T_PUSHQ, T_HOUSE = cue("a5"), cue("ram"), cue("pushes"), cue("but"), cue("push"), cue("the7")
T_ITSW, T_GOESIN, T_SECTION, T_PAST, T_FIRM, T_BEDROCK, T_REFUSES = cue("its2"), cue("goes3"), cue("section"), cue("past"), cue("firm"), cue("bedrock"), cue("refuses")
T_CLEVER, T_EACH, T_MORE, T_USUALLY, T_TIMES, T_EVERY, T_TESTED = cue("heres"), cue("each"), cue("more"), cue("usually"), cue("times"), cue("every"), cue("tested")
T_THEN, T_HOOKED, T_TOGETHER, T_RISES, T_LEVEL = cue("then"), cue("hooked"), cue("together"), cue("rises"), cue("level")
T_LOCKED, T_FILLED, T_STANDS, T_SOLID, T_CTA, T_LONGER = cue("locked"), cue("filled"), cue("stands"), cue("solid"), cue("is5"), cue("longer")
T_PIT0 = T_CREW                                         # macro station on screen: T_CREW .. T_THEN
PHMAX = 3.0
PHI = PW([(0.0, PHMAX), (T_LIFTW - 0.05, PHMAX), (T_LIFTW + 1.1, 0.7), (T_WHEN - 0.01, 0.7), (T_WHEN, 0.0), (T_DROPS - 0.15, 0.0), (T_DROPS + 0.30, PHMAX),
          (T_RISES - 0.3, PHMAX), (T_LEVEL + 0.2, 0.15), (DUR + 1, 0.15)])
def phi(t): return 0.0 if T_WHEN <= t < T_DROPS - 0.15 else PHI(t)

# ---------- materials ----------
M_CLAY = fluffy_mat("Clay", (0.33, 0.22, 0.14), 0.04)[0]
M_CLAYDRY = fx.pbr("brown_mud_dry", scale=0.008, dirt=0.1, name="ClayDry", bright=1.35); B_CLAYDRY = bsdf_of(M_CLAYDRY)
B_CLAYDRY.inputs["Emission Color"].default_value = (1.0, 0.30, 0.24, 1); B_CLAYDRY.inputs["Emission Strength"].default_value = 0.0
M_FIRM = fluffy_mat("FirmSoil", (0.24, 0.20, 0.16), 0.15)[0]
M_ROCK, B_ROCK = fluffy_mat("Bedrock", (0.30, 0.30, 0.32), 0.05); B_ROCK.inputs["Emission Color"].default_value = (0.98, 0.74, 0.27, 1)
M_FILLB = mat("FillBand", (0.10, 0.08, 0.06), rough=0.95)[0]
M_FILLS = mat("FillStone", (0.52, 0.47, 0.40), rough=0.9, noise=3.0)[0]
M_VOID = mat("Void", (0.02, 0.015, 0.012), rough=1.0)[0]
M_DCRACK, B_DCRACK = mat("DryCrack", (0.04, 0.025, 0.02), rough=0.95, emit_rgb=(1.0, 0.30, 0.24))
M_LAWN = mat("Lawn", (0.16, 0.34, 0.10), rough=0.9, noise=1.5)[0]
M_MULCH = mat("Mulch", (0.24, 0.14, 0.08), rough=0.95, noise=2.5)[0]
def brick_mat(name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    cmb = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs["X"], cmb.inputs[0]); L.new(sep.outputs["Z"], cmb.inputs[1])
    br = N.new("ShaderNodeTexBrick"); L.new(cmb.outputs[0], br.inputs["Vector"])
    br.offset = 0.5; br.offset_frequency = 2
    br.inputs["Scale"].default_value = 0.04; br.inputs["Mortar Size"].default_value = 0.035; br.inputs["Mortar Smooth"].default_value = 0.1
    br.inputs["Brick Width"].default_value = 0.8; br.inputs["Row Height"].default_value = 0.3; br.inputs["Bias"].default_value = 0.0
    br.inputs["Color1"].default_value = (0.30, 0.08, 0.05, 1); br.inputs["Color2"].default_value = (0.40, 0.12, 0.07, 1)
    br.inputs["Mortar"].default_value = (0.52, 0.50, 0.47, 1)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 8.0; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(mix_rgb(nt, MATH(nt, "MULTIPLY", nz.outputs["Fac"], 0.35), br.outputs["Color"], (0.22, 0.12, 0.08)), b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4; L.new(br.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.85; b.inputs["Emission Color"].default_value = (0.98, 0.74, 0.27, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
M_BRICKL, B_BRICKL = brick_mat("BrickLeft")
M_BRICKR, B_BRICKR = brick_mat("BrickRight")
M_STEM, B_STEM = mat("StemWall", (0.50, 0.49, 0.47), rough=0.9, noise=1.2, emit_rgb=(1.0, 0.30, 0.24))
M_STEMR = mat("StemWallR", (0.50, 0.49, 0.47), rough=0.9, noise=1.2)[0]
M_FOOT, B_FOOT = mat("Footing", (0.56, 0.55, 0.52), rough=0.9, noise=1.2, emit_rgb=(1.0, 0.30, 0.24))
M_FOOTR = mat("FootingR", (0.56, 0.55, 0.52), rough=0.9, noise=1.2)[0]
M_TRIM = mat("Trim", (0.92, 0.92, 0.90), rough=0.45)[0]
M_GLASS = mat("WindowGlass", (0.05, 0.07, 0.09), rough=0.05, metallic=0.3)[0]
M_DOOR = mat("Door", (0.18, 0.22, 0.30), rough=0.5)[0]
M_ROOF = mat("Roof", (0.20, 0.20, 0.22), rough=0.8, noise=3.0)[0]
M_SIDING = mat("Siding", (0.80, 0.78, 0.72), rough=0.7)[0]
M_HOUSE = mat("HouseBody", (0.48, 0.17, 0.10), rough=0.85)[0]
M_CRACKG, B_CRACKG = emit_mat("CrackGlow", (1.0, 0.25, 0.12), 0.0)
M_HAIR, B_HAIR = emit_mat("HairCrack", (1.0, 0.25, 0.12), 4.0)
M_ARROW, B_ARROW = emit_mat("ArrowRed", (1.0, 0.30, 0.24), 3.0)
M_ARROWG, B_ARROWG = emit_mat("ArrowGold", (0.98, 0.74, 0.27), 3.0)
M_ARROWC, B_ARROWC = emit_mat("ArrowCyan", STEELC, 3.0)
M_DIM, B_DIM = emit_mat("Dimension", STEELC, 3.0)
M_WB = emit_mat("WaterBead", WATC, 3.0)[0]
M_PIPE = mat("DrainPipe", (0.80, 0.80, 0.78), rough=0.4)[0]
M_PIPEIN = mat("PipeInside", (0.12, 0.12, 0.12), rough=0.5)[0]
M_STEEL, B_STEEL = mat("Steel", (0.55, 0.57, 0.60), rough=0.32, metallic=1.0, emit_rgb=STEELC)
M_STEELD = mat("SteelDark", (0.20, 0.21, 0.23), rough=0.35, metallic=1.0)[0]
M_BRKT, B_BRKT = mat("BracketSteel", (0.42, 0.44, 0.47), rough=0.35, metallic=1.0, emit_rgb=(0.98, 0.74, 0.27))
M_RAM, B_RAM = mat("RamBody", (0.85, 0.36, 0.08), rough=0.35, metallic=0.4, emit_rgb=(1.0, 0.30, 0.24))
M_CHROME = mat("Chrome", (0.90, 0.90, 0.92), rough=0.08, metallic=1.0)[0]
M_HOSE, B_HOSE = mat("Hose", (0.05, 0.05, 0.05), rough=0.6, emit_rgb=(0.98, 0.74, 0.27))
M_JACK, B_JACK = mat("LiftJack", (0.85, 0.36, 0.08), rough=0.35, metallic=0.4, emit_rgb=(0.98, 0.74, 0.27))
M_DIAL = mat("DialFace", (0.92, 0.92, 0.90), rough=0.3)[0]
M_NEEDLE = emit_mat("Needle", (1.0, 0.20, 0.12), 2.0)[0]
M_MARKG = emit_mat("MarkGold", (0.98, 0.74, 0.27), 4.0)[0]
M_MARKC = emit_mat("MarkCyan", STEELC, 4.0)[0]
M_TICK = mat("Tick", (0.05, 0.05, 0.05), rough=0.5)[0]
M_PGH, E_PGH, X_PGH = ghost_mat("PierGhost", STEELC, 0.0)
M_HGH, E_HGH, X_HGH = ghost_mat("HouseGhost", (0.98, 0.74, 0.27), 0.10)
M_CHIP = mat("MortarChip", (0.60, 0.40, 0.32), rough=0.9)[0]
M_CLOD = mat("Clod", (0.40, 0.28, 0.18), rough=0.95, noise=3.0)[0]
M_GRASS = mat("Grass", (0.18, 0.40, 0.10), rough=0.9)[0]
M_PEBBLE = mat("Pebble", (0.45, 0.43, 0.40), rough=0.8)[0]
M_SKYD = new_mat("Sky")[0]
M_DUST = mat("DustPuff", (0.62, 0.52, 0.40), rough=1.0)[0]

# ================= the house section =================
YD = 900
XP, ZP = 200.0, -90.0                                   # pivot: bottom of the crack (footing bottom)
ZFT, ZFB = -60.0, -90.0                                 # footing top / bottom
ZF, ZR, ZBOT = -480.0, -560.0, -1100.0                  # firm layer top, bedrock top, bottom of the section
XH0, XH1 = 0.0, 900.0
WX0, WX1, WZ0, WZ1 = 360.0, 520.0, 90.0, 210.0
DX0, DX1, DZ1 = 620.0, 720.0, 210.0
ROW = 7.5
PIERS = [25.0, 100.0, 175.0]                            # pier x under the left part
def crack_x(k):
    if k <= 11: return 240.0 + 10.0 * k
    if k <= 27: return WX0
    return WX0 - 10.0 * (k - 28)
NROW = int(math.ceil(280.0 / ROW))
LEFTG = empty("LeftHouse", (XP, 0, ZP))
def to_left(o):
    o.parent = LEFTG; o.matrix_parent_inverse = Matrix.Identity(4); o.location = (o.location.x - XP, o.location.y, o.location.z - ZP); return o
bmL, bmR = bmesh.new(), bmesh.new()
for k in range(NROW):
    z0, z1 = ROW * k, min(280.0, ROW * (k + 1)); xc = crack_x(k)
    add_box(bmL, XH0, xc, 0, 25, z0, z1)
    segs = [(xc if not (WZ0 <= z0 < WZ1) else WX1, XH1)]
    if z0 < DZ1:
        a, b = segs.pop(); segs += [(a, DX0), (DX1, b)]
    for a, b in segs:
        if b > a: add_box(bmR, a, b, 0, 25, z0, z1)
WALL_L = to_left(mesh_obj("FacadeLeft", bmL, M_BRICKL)); WALL_R = mesh_obj("FacadeRight", bmR, M_BRICKR)
STEM_L = to_left(prism("StemLeft", [(XH0, ZFT), (XP, ZFT), (240.0, 0.0), (XH0, 0.0)], 0, 25, M_STEM))
STEM_R = prism("StemRight", [(XP, ZFT), (XH1, ZFT), (XH1, 0.0), (240.0, 0.0)], 0, 25, M_STEMR)
FOOT_L = to_left(box("FootingLeft", -15, XP, -12, 37, ZFB, ZFT, M_FOOT))
FOOT_R = box("FootingRight", XP, XH1 + 15, -12, 37, ZFB, ZFT, M_FOOTR)
to_left(box("ToeLawn", -15, 0, 0, YD, -6, 0, M_LAWN)); to_left(box("ToeSoil", -15, 0, 0, YD, ZFT, -6, M_CLAY))
bake_fn(LEFTG, "rotation_euler", 1, lambda t: -DEG(phi(t)))
glow(B_FOOT, [(0, 0.0), (T_CANT - 0.05, 0.0), (T_CANT + 0.15, 0.6), (T_SO + 0.2, 0.6), (T_SO + 0.6, 0.0)])
glow(B_STEM, [(0, 0.0), (T_CANT - 0.05, 0.0), (T_CANT + 0.15, 0.3), (T_SO + 0.2, 0.3), (T_SO + 0.6, 0.0)])
glow(B_BRICKL, [(0, 0.0), (T_WEIGHT - 0.05, 0.0), (T_WEIGHT + 0.15, 0.5), (T_WHEN - 0.2, 0.5), (T_WHEN, 0.0),
                (T_STANDS - 0.05, 0.0), (T_STANDS + 0.2, 0.18), (T_SOLID + 0.5, 0.18), (T_SOLID + 0.9, 0.0)])
glow(B_BRICKR, [(0, 0.0), (T_WEIGHT - 0.05, 0.0), (T_WEIGHT + 0.15, 0.5), (T_WHEN - 0.2, 0.5), (T_WHEN, 0.0)])
CG = box("CrackGlow", 180, 358, 8, 10, ZFB, 284, M_CRACKG)
glow(B_CRACKG, fn_keys(lambda t: 5.0 * clamp01(abs(phi(t)) / 1.6) * (1.6 if T_CRACKS <= t < T_CRACKS + 1.5 else 1.0)))
def frame(name, x0, x1, z0, z1, w=7.0):
    bm = bmesh.new()
    add_box(bm, x0 - w, x1 + w, -3, 3, z1, z1 + w); add_box(bm, x0 - w, x0, -3, 3, z0, z1); add_box(bm, x1, x1 + w, -3, 3, z0, z1)
    if z0 > 0: add_box(bm, x0 - w - 3, x1 + w + 3, -7, 4, z0 - 5, z0)
    return mesh_obj(name, bm, M_TRIM)
frame("WindowFrame", WX0 + 2, WX1, WZ0, WZ1); box("WindowGlass", WX0 + 2, WX1, 6, 8, WZ0, WZ1, M_GLASS)
box("WindowMullion", (WX0 + WX1) / 2 - 2, (WX0 + WX1) / 2 + 2, -2, 4, WZ0, WZ1, M_TRIM); box("WindowRail", WX0 + 2, WX1, -2, 4, 148, 152, M_TRIM)
frame("DoorFrame", DX0, DX1, 0, DZ1); box("Door", DX0, DX1, 4, 8, 0, DZ1, M_DOOR)
cyl("DoorKnob", 2.5, 5, "Y", (DX1 - 12, 1, 100), M_TRIM, seg=16)
box("HouseBody", XH0, XH1, 25, YD - 100, 0, 280, M_HOUSE)
box("Soffit", -40, XH1 + 40, -40, 25, 278, 286, M_TRIM); box("Fascia", -42, XH1 + 42, -44, -38, 272, 292, M_TRIM)
bmr = bmesh.new()
a = [bmr.verts.new((x_, y_, z_)) for x_ in (-40.0, XH1 + 40) for (y_, z_) in ((-40.0, 286.0), (YD - 60.0, 286.0), ((YD - 100) / 2, 450.0))]
bmr.faces.new([a[0], a[1], a[2]][::-1]); bmr.faces.new([a[3], a[4], a[5]])
for i, j in ((0, 1), (1, 2), (2, 0)): bmr.faces.new([a[i], a[j], a[j + 3], a[i + 3]])
bmesh.ops.recalc_face_normals(bmr, faces=bmr.faces); mesh_obj("Roof", bmr, M_ROOF)
MULCH = box("MulchBed", -15, XH1 + 15, -45, 0, -8, 0, M_MULCH)
# CTA: a hairline crack by the window corner that keeps getting longer
HAIR = grow_tube("HairCrack", [(WX1 + 8, -3.2, WZ1 + 8), (WX1 + 16, -3.2, WZ1 + 15), (WX1 + 20, -3.2, WZ1 + 22.5), (WX1 + 30, -3.2, WZ1 + 30),
                               (WX1 + 34, -3.2, WZ1 + 37.5), (WX1 + 44, -3.2, WZ1 + 45), (WX1 + 48, -3.2, WZ1 + 52.5)], 0.9, 0.5, M_HAIR,
                 T_CTA + 0.2, T_LONGER + 0.6, nseg=8)

# ---------- soil slices: weak clay / firm layer / bedrock; under the left footing the clay follows the footing ----------
XS = sorted(set([-1800.0 + 60 * i for i in range(20)] + [-600.0 + 30 * i for i in range(20)] + [-15.0] + [-15.0 + 10 * i for i in range(22)] +
                [205.0 + 60 * i for i in range(12)] + [XH1 + 15] + [960.0 + 60 * i for i in range(15)] + [1800.0]))
XS = [x_ for x_ in XS if -1800 <= x_ <= 1800 and not (XH1 + 15 - 1 < x_ < XH1 + 15)]
PITW = 22.0
def in_pit(x): return any(abs(x - p) < PITW for p in PIERS)
PITS = []
for k, (xa, xb) in enumerate(zip(XS, XS[1:])):
    xc = (xa + xb) / 2
    if xb <= -15 or xa >= XH1 + 15:
        box(f"Soil{k}", xa, xb, 0, YD, ZF, -6, M_CLAY); box(f"Lawn{k}", xa, xb, 0, YD, -6, 0, M_LAWN)
    elif xc < XP:
        up = box(f"SoilU{k}", xa, xb, 0, YD, -150, ZFB, M_CLAY)
        lo = box(f"SoilL{k}", xa, xb, 0, YD, ZF, -150, M_CLAY)
        for o in (up, lo): bake_fn(o, "location", 2, lambda t, xc=xc: -(XP - xc) * math.sin(DEG(phi(t))))
        if in_pit(xc): windows(up, [(0, T_THEN), (T_FILLED + 0.4, DUR + 1)]); PITS.append(up)
    else:
        box(f"SoilU{k}", xa, xb, 0, YD, ZF, ZFB, M_CLAY)
FIRM = box("FirmLayer", -2600, 2600, 0, YD, ZR, ZF, M_FIRM)
ROCK = box("Bedrock", -2600, 2600, 0, YD, ZBOT, ZR, M_ROCK)
box("SoilFarL", -2600, -1800, 0, YD, ZF, -6, M_CLAY); box("LawnFarL", -2600, -1800, 0, YD, -6, 0, M_LAWN)
box("SoilFarR", 1800, 2600, 0, YD, ZF, -6, M_CLAY); box("LawnFarR", 1800, 2600, 0, YD, -6, 0, M_LAWN)
box("LawnBack", -6000, 6000, YD, 6000, -6, 0, M_LAWN)
glow(B_ROCK, [(0, 0.0), (T_BEDROCK - 0.05, 0.0), (T_BEDROCK + 0.2, 0.25), (T_REFUSES + 0.8, 0.25), (T_REFUSES + 1.2, 0.0),
              (T_SOLID - 0.05, 0.0), (T_SOLID + 0.2, 0.35), (T_CTA - 0.2, 0.35), (T_CTA, 0.0)])
# bumpy boundary between clay and the firm layer / bedrock (rocks poking up)
random.seed(7)
for j in range(26):
    rx = -1500 + 120 * j + random.uniform(-40, 40); rr = random.uniform(18, 40)
    o = obj_from(f"RockBump{j}", sphere_mesh(f"RockBumpMe{j}", rr, 2), M_ROCK, loc=(rx, -rr * 0.3, ZR + rr * 0.35)); o.scale = (1.6, 0.6, 0.8)

# ---------- causes (under the left footing): dry clay, loose fill, leaking drain + void ----------
CAUSE_END = T_CREW
DRY = to_left(prism("DryZone", [(-15, -152), (30, -150), (70, -158), (120, -151), (170, -160), (215, -152), (232, -200), (220, -262), (190, -300), (150, -318), (95, -306), (50, -322), (10, -295), (-15, -260)], -1.2, -0.6, M_CLAYDRY))
windows(DRY, [(T_CLAY - 0.05, CAUSE_END)])
glow(B_CLAYDRY, pulse(T_CLAY + 0.1, 0.6, hold=0.9))
random.seed(5)
for j in range(9):
    x0 = -5 + 26 * j + random.uniform(-6, 6); zt = -152.0; depth = random.uniform(70, 150)
    pts = [(x0, -1.6, zt)]
    for i in range(4): pts.append((pts[-1][0] + random.uniform(-7, 7), -1.6, zt - depth * (i + 1) / 4))
    bm = bmesh.new()
    for (ax, ay, az), (bx, by, bz) in zip(pts, pts[1:]):
        wa = 3.8 * (1 - (zt - az) / depth) + 0.4; wb = 3.8 * (1 - (zt - bz) / depth) + 0.4
        vs = [bm.verts.new(v) for v in ((ax - wa, ay, az), (ax + wa, ay, az), (bx + wb, by, bz), (bx - wb, by, bz))]
        bm.faces.new(vs)
    o = to_left(mesh_obj(f"DryCrack{j}", bm, M_DCRACK))
    windows(o, [(T_CLAY + 0.25 + 0.07 * j, CAUSE_END)])
glow(B_DCRACK, pulse(cue("shrinks"), 1.2, hold=0.8))
# loose fill: a band of stones under the footing that packs down (stones drop, gap opens under the footing)
FILLB = to_left(box("FillBand", -15, XP + 10, -2.4, -1.4, -150, ZFB, M_FILLB)); windows(FILLB, [(T_LOOSE - 0.05, CAUSE_END)])
random.seed(9)
STONES = []
for j in range(70):
    sx = random.uniform(-10, XP + 4); sz = random.uniform(-146, -94); sr = random.uniform(3.0, 5.5)
    o = obj_from(f"FillStone{j}", sphere_mesh(f"FillStoneMe{j}", sr, 1), M_FILLS, loc=(sx, -3.0, sz)); to_left(o)
    o.scale = (1.0, 0.7, random.uniform(0.6, 0.9)); o.rotation_euler = (0, random.uniform(0, 6.28), 0)
    washed = 25 <= sx <= 150 and sz > -132
    t_wash = T_WASH + 0.05 + (sx - 25) / 125 * 0.9
    windows(o, [(T_LOOSE - 0.05 + 0.004 * j, t_wash if washed else CAUSE_END)])
    z0_ = o.location.z; drop_ = 14.0 * (sz + 150) / 56.0
    bake_fn(o, "location", 2, lambda t, z0_=z0_, d=drop_: z0_ - d * ease((t - T_PACKS) / 0.7))
    STONES.append(o)
# leaking drain (half pipe in the section) + water beads + the void it washes out under the footing
DRAIN = tube_full("Drain", [(420, -9, -175), (200, -9, -172), (90, -9, -170), (-200, -9, -166)], 7.0, M_PIPE)
windows(DRAIN, [(0, CAUSE_END)])
DCRK = box("DrainCrack", 92, 99, -17, -15, -173, -167, M_VOID); windows(DCRK, [(0, CAUSE_END)])
VOIDS = []
for i, sc_ in enumerate((0.45, 0.75, 1.0)):                     # the void grows in three steps as the water washes the fill out
    cx_, cz_ = 90.0, -115.0
    pts_ = [(cx_ + (x_ - cx_) * sc_, cz_ + (z_ - cz_) * sc_) for x_, z_ in [(20, -96), (80, -93), (150, -98), (160, -118), (120, -134), (60, -136), (22, -124)]]
    o = to_left(prism(f"WashVoid{i}", pts_, -2.0 - 0.05 * i, -1.8 - 0.05 * i, M_VOID))
    windows(o, [(T_WASH + 0.2 + 0.4 * i, CAUSE_END)]); VOIDS.append(o)
FLOWS = [(T_LEAK, CAUSE_END)]
beads2("Leak", [(95, -4, -164), (88, -4, -150), (80, -4, -135), (65, -4, -118), (50, -4, -108), (30, -4, -104), (5, -4, -110), (-14, -4, -125)], 14, 2.2, M_WB,
       [(T_LEAK + 0.1, CAUSE_END)], [40.0 * t for t in TS])
# red down arrows under the footing ("can't hold it")
bma = bmesh.new()
for x_ in (25, 100, 175): add_arrow(bma, (x_, ZFB - 8), (0, -1), 40, 9, y=-14)
ARR_D = to_left(mesh_obj("SinkArrows", bma, M_ARROW)); windows(ARR_D, [(T_CANT - 0.05, T_SO + 0.6)])
# "the fix goes deeper": cyan dimension line from the footing down to bedrock
DEEPDIM = bracket("DeeperDim", (250, -16, ZFB), (250, -16, ZR), M_DIM, tick=10, axis="x")
windows(DEEPDIM, [(T_DEEPER - 0.05, T_CREW)])
glow(B_DIM, [(0, 3.0)])
# hook preview: ghost piers under the corner + gold weight arrows down from the house
GPIERS = []
for p in PIERS:
    o = cyl(f"GhostPier{int(p)}", 5.0, ZFB - 20 - ZR, "Z", (p, -16, (ZFB - 20 + ZR) / 2), M_PGH, seg=16); GPIERS.append(o)
ghost_keys(E_PGH, X_PGH, [(0, 0.0, STEELC), (T_LIFTW - 0.1, 0.0, STEELC), (T_LIFTW + 0.2, 0.55, STEELC), (T_WHEN - 0.3, 0.55, STEELC), (T_WHEN - 0.05, 0.0, STEELC)])
bmw = bmesh.new()
for x_ in (60, 180, 420, 700): add_arrow(bmw, (x_, 420), (0, -1), 220, 22, y=-60)
ARR_W = mesh_obj("WeightArrows", bmw, M_ARROWG); windows(ARR_W, [(T_WEIGHT - 0.05, T_WHEN - 0.05)])

# ---------- installed piers (house section, shown from T_THEN): steel tubes to bedrock, brackets on the footing, lift jacks + hose ----------
SPIERS, SJACKS, SBRK, SNUTS = [], [], [], []
for p in PIERS:
    o = cyl(f"Pier{int(p)}", 4.4, (ZFB - 15) - (ZR - 25), "Z", (p, -16, ((ZFB - 15) + (ZR - 25)) / 2), M_STEEL, seg=20); SPIERS.append(o)
    bm = bmesh.new(); add_box(bm, p - 12, p + 12, -30, -4, ZFB - 15, ZFB - 8); add_box(bm, p - 7, p + 7, -24, -8, ZFB - 40, ZFB - 8)
    add_box(bm, p - 12, p - 9, -30, -4, ZFB - 8, ZFT + 6); add_box(bm, p + 9, p + 12, -30, -4, ZFB - 8, ZFT + 6)
    b_ = to_left(mesh_obj(f"Bracket{int(p)}", bm, M_BRKT)); SBRK.append(b_)
    for dx in (-10.5, 10.5):
        nut = cyl(f"LockNut{int(p)}{int(dx)}", 2.4, 3.0, "Y", (p + dx, -31.5, ZFT - 2), M_BRKT, seg=10); to_left(nut); SNUTS.append(nut)
    j_ = cyl(f"LiftJack{int(p)}", 6.0, 26, "Z", (p, -17, ZFB + 1 + 13), M_JACK, seg=18); to_left(j_); SJACKS.append(j_)
for o in SPIERS + SJACKS + SBRK + SNUTS: windows(o, [(T_THEN, DUR + 1)])
for o in SJACKS: windows(o, [(T_THEN, T_LOCKED + 0.2)])
HOSE = poly_obj("LiftHose", [(PIERS[0], -24, ZFB + 26), (PIERS[0], -24, 8), (PIERS[1], -24, 8), (PIERS[1], -24, ZFB + 26), (PIERS[1], -24, 8),
                             (PIERS[2], -24, 8), (PIERS[2], -24, ZFB + 26), (PIERS[2] + 60, -24, 8), (PIERS[2] + 160, -40, 4)], 1.4, M_HOSE)
windows(HOSE, [(T_THEN, T_LOCKED + 0.2)])
glow(B_HOSE, [(0, 0.0), (T_TOGETHER - 0.1, 0.0), (T_TOGETHER + 0.2, 2.5), (T_LEVEL + 0.3, 2.5), (T_LEVEL + 0.7, 0.0)])
glow(B_JACK, [(0, 0.0), (T_HOOKED - 0.05, 0.0), (T_HOOKED + 0.2, 1.2), (T_LEVEL + 0.3, 1.2), (T_LEVEL + 0.7, 0.0)])
glow(B_BRKT, [(0, 0.0), (T_BOLTS - 0.05, 0.0), (T_BOLTS + 0.15, 0.45), (T_BRACKET + 0.9, 0.45), (T_BRACKET + 1.3, 0.0),
              (T_LOCKED - 0.05, 0.0), (T_LOCKED + 0.15, 1.5), (T_LOCKED + 1.0, 1.5), (T_LOCKED + 1.4, 0.0)])
glow(B_STEEL, [(0, 0.0), (T_PUSHES - 0.05, 0.0), (T_PUSHES + 0.2, 0.35), (T_REFUSES + 0.8, 0.35), (T_REFUSES + 1.1, 0.0), (T_EVERY - 0.05, 0.0), (T_EVERY + 0.2, 1.2), (T_TESTED + 1.0, 1.2), (T_TESTED + 1.3, 0.0),
               (T_STANDS - 0.05, 0.0), (T_STANDS + 0.2, 1.6), (T_CTA - 0.2, 1.6), (T_CTA, 0.3)])
# cyan up arrows on the corner while it rises
bmu = bmesh.new()
for x_ in (25, 100, 175): add_arrow(bmu, (x_ - 40, -40), (0, 1), 70, 14, y=-36)
ARR_U = to_left(mesh_obj("LiftArrows", bmu, M_ARROWC)); windows(ARR_U, [(T_RISES - 0.05, T_LEVEL + 0.4)])
# pit 2 floor (rigid passive) + clods that fill it
PFLOOR = box("PitFloor", PIERS[1] - PITW, PIERS[1] + PITW, -40, 40, -158, -150, M_CLAY)
random.seed(21)
CLODS = []
for j in range(12):
    o = rbox(f"Clod{j}", -5, 5, -5, 5, -4, 4, 2.0, M_CLOD)
    o.location = (PIERS[1] + random.uniform(-14, 14), random.uniform(-26, -10), 30 + 14 * j); o.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), 0)
    windows(o, [(T_FILLED - 0.3, T_FILLED + 2.6)]); CLODS.append(o)

# ================= (P) pier close-up station =================
PX = 4000.0
ZPIT = -150.0
PIERX = PX + 95.0
box("PFoot", PX - 520, PX + 60, -12, 37, ZFB, ZFT, M_FOOTR)
prism("PStem", [(PX - 520, ZFT), (PX + 40, ZFT), (PX + 40, 0), (PX - 520, 0)], 0, 25, M_STEMR)
box("PWall", PX - 520, PX + 40, 0, 25, 0, 280, M_BRICKR)
box("PHouseBody", PX - 520, PX + 40, 25, 700, 0, 280, M_HOUSE)
box("PSoffit", PX - 540, PX + 80, -40, 25, 278, 286, M_TRIM)
prism("PRoof", [(PX - 560, 286), (PX + 90, 286), (PX - 240, 470)], -40, 700, M_ROOF)
HGHOST = box("PHouseGhost", PX - 525, PX + 45, -30, -26, 0, 286, M_HGH)
ghost_keys(E_HGH, X_HGH, [(0, 0.0, GOLD), (T_HOUSE - 0.05, 0.0, GOLD), (T_HOUSE + 0.2, 0.18, GOLD), (T_GOESIN + 0.6, 0.18, GOLD), (T_GOESIN + 1.0, 0.0, GOLD)])
# soil around the pit (pit = x PX+60..PX+170, z ZPIT..0), three bites dug out
PSOIL = [box("PSoilL", PX - 900, PX + 60, 0, 700, ZF, ZFB, M_CLAY), box("PSoilL2", PX - 900, PX - 520, 0, 700, ZFB, 0, M_CLAY),
         box("PSoilR", PX + 170, PX + 900, 0, 700, ZF, 0, M_CLAY), box("PSoilB", PX + 60, PX + 170, 0, 700, ZF, ZPIT, M_CLAY)]
box("PFirm", PX - 900, PX + 900, 0, 700, ZR, ZF, M_FIRM)
box("PRock", PX - 900, PX + 900, 0, 700, -1200, ZR, M_ROCK)
box("PLawnL", PX - 900, PX - 520, 0, 700, -6, 0, M_LAWN); box("PLawnR", PX + 170, PX + 900, 0, 700, -6, 0, M_LAWN)
BITES = []
for i, (z0, z1) in enumerate(((-50, 0), (-100, -50), (ZPIT, -100))):
    o = box(f"PitBite{i}", PX + 60, PX + 170, 0, 140, z0, z1, M_CLAY)
    windows(o, [(0, T_DIGS + 0.35 * i)]); BITES.append(o)
random.seed(17)
for j in range(22):
    rx = PX - 850 + 80 * j + random.uniform(-25, 25); rr = random.uniform(15, 32)
    o = obj_from(f"PRockBump{j}", sphere_mesh(f"PRockBumpMe{j}", rr, 2), M_ROCK, loc=(rx, -rr * 0.3, ZR + rr * 0.35)); o.scale = (1.6, 0.6, 0.8)
# bracket under the footing edge (drops in, bolts pop in)
bm = bmesh.new()
add_box(bm, PX + 20, PX + 112, -30, 30, ZFB - 12, ZFB)            # seat plate under the footing
add_box(bm, PIERX - 9, PIERX + 9, -30, 30, ZFB - 46, ZFB)          # sleeve around the tube
add_box(bm, PX + 40, PX + 46, -32, -28, ZFB, ZFT + 2)              # face strap up the footing side (front)
P_BRKT = mesh_obj("PBracket", bm, M_BRKT)
bake_loc(P_BRKT, lambda t: (0, 0, drop(t, T_BRACKET - 0.45, h=60.0, d=0.45)))
windows(P_BRKT, [(T_BRACKET - 0.45, DUR + 1)])
P_BOLTS = []
for i, bz in enumerate((ZFB + 8, ZFT - 6)):
    o = cyl(f"PBolt{i}", 3.0, 8, "Y", (PX + 43, -34, bz), M_STEELD, seg=6)
    windows(o, [(T_BRACKET + 0.15 + 0.2 * i, DUR + 1)]); bake_scale(o, lambda t, i=i: (lambda s: (s, s, s))(max(0.01, pop(t, T_BRACKET + 0.15 + 0.2 * i))))
    P_BOLTS.append(o)
# drive frame: two rods from the bracket up to a crosshead; the ram body hangs from it, its rod pushes the top of the tube stack
ZCH = 70.0
FRAME = []
for dx in (-16, 16):
    FRAME.append(cyl(f"PRod{dx}", 1.6, ZCH - (ZFB - 12), "Z", (PIERX + dx, -36, (ZCH + ZFB - 12) / 2), M_STEELD, seg=10))
FRAME.append(box("PCross", PIERX - 22, PIERX + 22, -44, -28, ZCH, ZCH + 8, M_STEELD))
RAMB = cyl("PRamBody", 8.0, 60, "Z", (PIERX, -36, ZCH - 30), M_RAM, seg=24); FRAME.append(RAMB)
for o in FRAME: windows(o, [(T_RAMW - 0.3, DUR + 1)]); bake_loc(o, lambda t, o=o: (0, 0, drop(t, T_RAMW - 0.3, h=80.0, d=0.4)))
glow(B_RAM, [(0, 0.0), (T_PUSHES - 0.05, 0.0), (T_PUSHES + 0.1, 0.5), (T_PUSHES + 1.2, 0.5), (T_PUSHES + 1.5, 0.0),
             (T_REFUSES - 0.05, 0.0), (T_REFUSES + 0.1, 1.6), (T_REFUSES + 1.0, 1.6), (T_REFUSES + 1.4, 0.0)])
# tube depth D(t) (cm below the pit floor): strokes; sections of 90 cm stack up; refusal at bedrock
SEC = 90.0
DMAX = ZPIT - ZR                                                   # bottom reaches the bedrock top
def strokes(t, t0, t1, d0, d1, n):
    if t <= t0: return d0
    if t >= t1: return d1
    u = (t - t0) / (t1 - t0) * n; k = int(u); f = u - k
    return d0 + (d1 - d0) * (k + ease(min(1.0, f / 0.7))) / n
def D(t):
    if t < T_PUSHES: return 0.0
    if t < T_GOESIN: return strokes(t, T_PUSHES, T_PUSHES + 1.1, 0.0, 50.0, 2)
    if t < T_SECTION: return strokes(t, T_GOESIN, T_GOESIN + 0.9, 50.0, 85.0, 1)
    if t < T_BEDROCK: return strokes(t, T_SECTION, T_BEDROCK, 85.0, DMAX - 4, 9)
    return DMAX - 4 + 4 * ease((t - T_BEDROCK) / 0.5)
def nsec(t): return min(int(D(t) // SEC) + 1, int(DMAX // SEC) + 1)
def stack_top(t): return ZPIT - D(t) + SEC * nsec(t)
NS = int(DMAX // SEC) + 1
TUBES = []
for k in range(NS):
    o = cyl(f"PTube{k}", 4.4, SEC - 0.8, "Z", (PIERX, -2, 0), M_STEEL, seg=20)
    bake_loc(o, lambda t, k=k: (0, 0, (ZPIT - D(t) + SEC * (nsec(t) - 1 - k) + SEC / 2) if k < nsec(t) else -3000))
    # section k (counted from the top) exists while nsec > k; the top piece drops in when added
    TUBES.append(o)
windows(TUBES[0], [(T_TUBE + 0.3, DUR + 1)])
for k in range(1, NS):
    windows(TUBES[k], wins_of(lambda t, k=k: t >= T_TUBE + 0.3 and nsec(t) > k))
RODL = None
ROD = cyl("PRamRod", 3.2, 1.0, "Z", (PIERX, -36, 0), M_CHROME, seg=16)
bake_loc(ROD, lambda t: (0, 0, (ZCH - 60 + stack_top(t)) / 2))
bake_scale(ROD, lambda t: (1, 1, max(0.05, (ZCH - 60) - stack_top(t))))
windows(ROD, [(T_RAMW - 0.3 + 0.4, DUR + 1)])
HEAD = cyl("PRamHead", 7.0, 5, "Z", (PIERX, -2, 0), M_STEELD, seg=18)
bake_loc(HEAD, lambda t: (0, 0, stack_top(t) + 2.5)); windows(HEAD, [(T_RAMW + 0.1, DUR + 1)])
SECT_ADD = sorted(set(round(min(t for t in TS if nsec(t) > k and t >= T_SECTION), 3) for k in range(1, NS) if any(nsec(t) > k for t in TS)))
PUSH_EV = [round(T_PUSHES + 0.55 * i, 3) for i in range(2)] + [round(T_GOESIN, 3)] + [round(T_SECTION + (T_BEDROCK - T_SECTION) * i / 9, 3) for i in range(9)]
# arrows: cyan push down along the tube, red reaction up on the ram, gold house weight down into the bracket
bmc = bmesh.new(); add_arrow(bmc, (PIERX + 26, -40), (0, -1), 80, 16, y=-40)
ARR_PUSH = mesh_obj("PushArrow", bmc, M_ARROWC); windows(ARR_PUSH, [(T_PUSHES - 0.05, T_BUT), (T_GOESIN - 0.05, T_GOESIN + 1.0)])
bmr2 = bmesh.new(); add_arrow(bmr2, (PIERX - 40, 50), (0, 1), 90, 16, y=-46)
ARR_REACT = mesh_obj("ReactArrow", bmr2, M_ARROW); windows(ARR_REACT, [(T_PUSHQ - 0.1, T_HOUSE + 0.4)])
bmg = bmesh.new()
for x_ in (PX - 420, PX - 220, PX - 20): add_arrow(bmg, (x_, 400), (0, -1), 300, 30, y=-50)
add_arrow(bmg, (PX + 66, 30), (0, -1), 100, 18, y=-50)
ARR_HW = mesh_obj("HouseWeight", bmg, M_ARROWG); windows(ARR_HW, [(T_HOUSE - 0.05, T_GOESIN + 1.0)])
glow(B_ARROWG, [(0, 3.0)])
# pressure gauge on the ram (needle = drive force / house load)
GX, GZ = PIERX - 46, ZCH - 30
DIAL = cyl("PDial", 13.0, 3, "Y", (GX, -48, GZ), M_DIAL, seg=40); box("PDialArm", GX + 10, PIERX - 8, -44, -40, GZ - 2, GZ + 2, M_STEELD)
torus("PDialRim", 13.2, 1.3, M_STEELD, (GX, -49.6, GZ)).rotation_euler = (DEG(90), 0, 0)
def ang(x): return DEG(130 - 100 * x)                              # x = load / house load (0 -> 130 deg, 1 -> 30 deg, 2 -> -70 deg)
for i in range(11):
    a_ = ang(i * 0.25); tk = box(f"PTick{i}", -0.4, 0.4, -0.3, 0.3, 9.5, 12.0, M_TICK); tk.location = (GX, -50.0, GZ)
    tk.rotation_euler = (0, -a_ + DEG(90), 0)
MK1 = box("PMarkHouse", -0.9, 0.9, -0.3, 0.3, 8.0, 12.4, M_MARKG); MK1.location = (GX, -50.3, GZ); MK1.rotation_euler = (0, -ang(1.0) + DEG(90), 0)
bmb = bmesh.new()
for i in range(9):
    a0_, a1_ = ang(1.5 + i / 18), ang(1.5 + (i + 1) / 18)
    p = [(GX + r_ * math.cos(a_), -50.3, GZ + r_ * math.sin(a_)) for r_, a_ in ((10.5, a0_), (12.4, a0_), (12.4, a1_), (10.5, a1_))]
    vs = [bmb.verts.new(v) for v in p]; bmb.faces.new(vs)
MKB = mesh_obj("PMarkBand", bmb, M_MARKC)
NEED = box("PNeedle", -0.5, 0.5, -0.4, 0.4, -1.5, 10.5, M_NEEDLE); NEED.location = (GX, -50.8, GZ)
def gauge(t):
    if t < T_PUSHES: return 0.0
    d = D(t); base = 0.25 + 0.35 * clamp01(d / DMAX)
    stroke = 0.15 * math.sin(math.pi * clamp01(((t - T_SECTION) % ((T_BEDROCK - T_SECTION) / 9)) / 0.6)) if T_SECTION <= t < T_BEDROCK else 0.0
    if t >= T_FIRM - 0.4: base += 0.8 * ease((t - (T_FIRM - 0.4)) / (T_REFUSES + 0.4 - T_FIRM))
    if t >= T_REFUSES: base = 1.85 + 0.03 * math.sin(18 * (t - T_REFUSES))
    if t >= T_THEN: base = 0.0
    return min(2.05, base + stroke)
bake_fn(NEED, "rotation_euler", 1, lambda t: -ang(gauge(t)) + DEG(90))
for o in [DIAL, NEED, MK1, MKB] + [bpy.data.objects[n] for n in ("PDialArm", "PDialRim")] + [bpy.data.objects[f"PTick{i}"] for i in range(11)]:
    windows(o, [(T_RAMW - 0.3, DUR + 1)])
# "every pier is tested": cyan glow climbs the whole tube; dust puffs (digging, refusal at the tip)
DIGD = box("DigDust", PX + 70, PX + 160, -30, -10, -4, 0, M_DUST)
pm_dig = fx.particles(DIGD, "dust", F(T_DIGS), F(T_DIGS + 1.2), count=500)
particle_mat(pm_dig, M_DUST, 2.2, 60.0, 30, 0.6)
TIPD = box("TipDust", PIERX - 15, PIERX + 15, -8, -4, ZR - 2, ZR + 2, M_DUST)
pm_tip = fx.particles(TIPD, "dust", F(T_REFUSES - 0.2), F(T_REFUSES + 0.6), count=300)
particle_mat(pm_tip, M_DUST, 1.4, 30.0, 25, 0.0)
CRKD = box("CrackDust", 230, 360, -14, -10, 0, 280, M_DUST)
pm_crk = fx.particles(CRKD, "dust", F(T_CRACKS - 0.1), F(T_CRACKS + 0.9), count=400)
particle_mat(pm_crk, M_DUST, 1.6, 20.0, 30, 0.4)
FILLD = box("FillDust", PIERS[1] - 20, PIERS[1] + 20, -30, -10, -2, 2, M_DUST)
pm_fill = fx.particles(FILLD, "dust", F(T_FILLED), F(T_FILLED + 1.0), count=300)
particle_mat(pm_fill, M_DUST, 1.8, 40.0, 30, 0.5)

# mortar chips falling from the crack onto the mulch bed (rigid)
random.seed(31)
CHIPS = []
for j in range(14):
    k = random.randint(2, 30); cx = crack_x(k) + random.uniform(-3, 3); cz = ROW * k + 3
    o = rbox(f"Chip{j}", -2.2, 2.2, -2.0, 2.0, -1.5, 1.5, 0.6, M_CHIP); o.location = (cx, -6, cz)
    windows(o, [(T_CRACKS - 0.05, T_WHY + 0.5)]); CHIPS.append(o)

# ---------- scatter: grass on the lawn, pebbles on the firm layer ----------
gr = bmesh.new()
for j in range(5):
    a = j * 1.25; add_seg(gr, (0, 0, 0), (1.5 * math.cos(a), 1.5 * math.sin(a), 8), 0.35, seg=4)
GRASS = mesh_obj("GrassTuft", gr, M_GRASS); GRASS.location = (0, 0, -3000)
PEB = obj_from("PebbleInst", sphere_mesh("PebbleMe", 3.0, 1), M_PEBBLE, loc=(0, 0, -3000))
for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Lawn", "ToeLawn", "PLawn"))][::2]:
    fx.scatter(o, GRASS, density=0.010, scale_min=0.6, scale_max=1.5, seed=hash(o.name) % 97)
fx.scatter(bpy.data.objects["LawnBack"], GRASS, density=0.00006, scale_min=0.8, scale_max=1.6, seed=3)
fx.scatter(FIRM, PEB, density=0.0006, scale_min=0.5, scale_max=1.6, seed=5)
EMITTERS = [DIGD, TIPD, CRKD, FILLD]

# ================= rigid: mortar chips (cracks spread) + clods (pit filled) =================
for o in CHIPS + CLODS: o.hide_viewport = False; o.hide_set(False)   # rigidbody.object_add refuses hidden objects (windows() hides them at frame 1)
fx.rigid(CHIPS + CLODS, passive=[MULCH, PFLOOR], mass=0.02, friction=0.7, bounce=0.15)
try:
    scene.rigidbody_world.substeps_per_frame = 20
    for o in (MULCH, PFLOOR): o.rigid_body.collision_shape = "BOX"; o.rigid_body.collision_margin = 0.2
    for o in CHIPS + CLODS: o.rigid_body.collision_shape = "BOX"; o.rigid_body.collision_margin = 0.1
except Exception as e: print("[fx] rigid world tweak skipped", e)
for grp, t_rel in ((CHIPS, T_CRACKS), (CLODS, T_FILLED)):
    for i, o in enumerate(grp):
        try:
            o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
            o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(t_rel + 0.04 * i))
            linearize(o)
        except Exception as e: print("[fx] kinematic key skipped", e)
scene.frame_set(1)

# ================= world + lights =================
fx.hdri("sunrise", strength=0.35, show_background=False)
box("PPitBack", PX + 60, PX + 170, 140, 700, ZPIT, 0, M_CLAY); box("PPitLawn", PX + 60, PX + 170, 140, 700, -6, 0, M_LAWN)
_nt = M_SKYD.node_tree; _b = bsdf_of(M_SKYD)
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _sep = _nt.nodes.new("ShaderNodeSeparateXYZ"); _nt.links.new(_tc.outputs["Object"], _sep.inputs[0])
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = -200; _mr.inputs[2].default_value = 4000; _nt.links.new(_sep.outputs["Z"], _mr.inputs[0])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.98, 0.84, 0.66, 1); _cr.color_ramp.elements[1].color = (0.36, 0.55, 0.82, 1)
_nt.links.new(_mr.outputs[0], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Emission Color"]); _b.inputs["Emission Strength"].default_value = 1.0
_b.inputs["Base Color"].default_value = (0, 0, 0, 1)
box("SkyBackdrop", -12000, 12000, 7900, 8000, -1000, 9000, M_SKYD)
random.seed(11)
for j in range(10):
    hx = -4200 + 1100 * j + random.uniform(-120, 120)
    if -1200 < hx < 1300 or 3000 < hx < 5000: continue
    box(f"NHouse{j}", hx, hx + 600, 3600, 4100, 0, 300, M_SIDING); prism(f"NRoof{j}", [(hx - 40, 300), (hx + 640, 300), (hx + 300, 470)], 3580, 4120, M_ROOF)
M_LEAVES2 = mat("Canopy2", (0.14, 0.33, 0.08), rough=0.8, noise=0.1)[0]
M_BARK = mat("Bark", (0.20, 0.14, 0.09), rough=0.9, noise=6.0)[0]
random.seed(13)
for j in range(12):
    tx = -5000 + 1000 * j + random.uniform(-200, 200)
    obj_from(f"FarTree{j}", sphere_mesh(f"FarTreeMe{j}", random.uniform(260, 380), 2), M_LEAVES2, loc=(tx, 5200, 420))
    cyl(f"FarTrunk{j}", 30, 300, "Z", (tx, 5200, 150), M_BARK, seg=10)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 2.4; sun_d.angle = DEG(3); sun_d.color = (1.0, 0.92, 0.80)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (DEG(52), DEG(18), DEG(-38))
area("YFill", (200, -1500, 300), 1200, 3.5e6, (0.85, 0.90, 1.0), (200, 0, -60))
area("SoilKey", (100, -800, -300), 700, 7.0e5, (1.0, 0.95, 0.88), (100, 0, -300))
area("FacadeKey", (450, -900, 250), 700, 6.0e5, (1.0, 0.93, 0.85), (450, 0, 140))
area("PKey", (PX + 200, -700, 0), 600, 8.0e5, (1.0, 0.95, 0.88), (PX + 100, 0, -100))
area("PKeyLow", (PX + 100, -700, -450), 600, 6.0e5, (0.92, 0.95, 1.0), (PX + 100, 0, -450))
area("PRim", (PX + 400, -200, 200), 300, 2.0e5, (1.0, 0.85, 0.65), (PIERX, 0, -40))
area("PPitFill", (PX + 115, -160, 40), 120, 6.0e4, (1.0, 0.95, 0.88), (PX + 115, 140, -80))
fx.glare(threshold=1.0, strength=0.3, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 60000
def tipz(t): return ZPIT - D(t)
SHOTS = [
    (0.0, (240, -760, 40), (240, 0, -10), 24),                                         # hook: the sunk corner, red crack, ghost piers lift it
    (T_WHEN - 0.01, (240, -660, 30), (240, 0, -10), 24),
    (T_WHEN, (230, -820, 60), (230, 0, -40), 24, "cut"),                               # level house; soil gives way, the corner drops
    (T_CRACKS - 0.01, (230, -760, 50), (230, 0, -30), 24),
    (T_CRACKS, (300, -430, 160), (300, 0, 150), 26, "cut"),                            # cracks spread through the walls
    (T_WHY - 0.01, (295, -400, 160), (300, 0, 150), 26),
    (T_WHY, (100, -430, -150), (100, 0, -165), 24, "cut"),                              # causes under the footing
    (T_FOOTW - 0.01, (95, -400, -140), (95, 0, -150), 24),
    (T_FOOTW, (100, -360, -110), (100, 0, -125), 24, "cut"),                            # the footing can't be held
    (T_SO - 0.01, (100, -340, -110), (100, 0, -120), 24),
    (T_SO, (150, -700, -200), (150, 0, -230), 24, "cut"),                               # the fix goes deeper (tilt down to bedrock)
    (T_CREW - 0.01, (150, -800, -330), (150, 0, -360), 24),
    (T_CREW, (PX + 100, -420, -30), (PX + 100, 0, -60), 24, "cut"),                     # (P) dig the pit, bolt the bracket
    (T_TUBE - 0.01, (PX + 100, -380, -30), (PX + 100, 0, -55), 24),
    (T_TUBE, (PX + 110, -360, -10), (PX + 105, 0, -25), 24, "cut"),                     # tube + ram, pushes straight down
    (T_BUT - 0.01, (PX + 110, -340, -10), (PX + 105, 0, -25), 24),
    (T_BUT, (PX + 20, -760, 40), (PX + 30, 0, 20), 24, "cut"),                          # what does it push against?
    (T_HOUSE - 0.01, (PX - 10, -820, 50), (PX + 10, 0, 30), 24),
    (T_HOUSE, (PX - 180, -1150, 40), (PX - 160, 0, -20), 24, "cut"),                    # the house: weight down into the bracket
    (T_SECTION - 0.01, (PX - 120, -1100, 20), (PX - 100, 0, -40), 24),
    (T_SECTION, lambda t: (PIERX + 30, -560, tipz(t) + 130), lambda t: (PIERX, 0, tipz(t) + 90), 24, "cut"),   # follow the tip down
    (T_REFUSES - 0.01, lambda t: (PIERX + 30, -520, tipz(t) + 120), lambda t: (PIERX, 0, tipz(t) + 80), 24),
    (T_REFUSES, (PIERX + 20, -300, ZR + 40), (PIERX, 0, ZR + 10), 28, "cut"),          # refusal at bedrock
    (T_CLEVER - 0.01, (PIERX + 20, -280, ZR + 40), (PIERX, 0, ZR + 10), 28),
    (T_CLEVER, (GX - 4, -150, GZ + 4), (GX, 0, GZ), 35, "cut"),                         # the gauge: more than the house will ever put on it
    (T_EVERY - 0.01, (GX - 4, -128, GZ + 4), (GX, 0, GZ), 35),
    (T_EVERY, (PX + 40, -1000, -260), (PX + 60, 0, -270), 24, "cut"),                   # every pier is tested: the whole tube glows
    (T_THEN - 0.01, (PX + 40, -940, -250), (PX + 60, 0, -260), 24),
    (T_THEN, (130, -620, -70), (130, 0, -90), 24, "cut"),                               # house section: piers hooked to lift jacks
    (T_RISES - 0.01, (150, -660, -40), (150, 0, -70), 24),
    (T_RISES, (260, -780, 90), (260, 0, 40), 24, "cut"),                                # the corner rises back toward level
    (T_LOCKED - 0.01, (250, -740, 80), (250, 0, 40), 24),
    (T_LOCKED, (100, -300, -80), (100, 0, -95), 26, "cut"),                             # bracket locked, pit filled
    (T_STANDS - 0.01, (100, -330, -70), (100, 0, -95), 26),
    (T_STANDS, (180, -950, -210), (180, 0, -260), 24, "cut"),                           # steel legs down to solid ground
    (T_CTA - 0.01, (180, -1150, -190), (180, 0, -250), 24),
    (T_CTA, (WX1 + 30, -330, WZ1 + 30), (WX1 + 30, 0, WZ1 + 25), 30, "cut"),            # CTA: a crack that keeps getting longer
    (T_LONGER + 0.5, (WX1 + 30, -400, WZ1 + 30), (WX1 + 30, 0, WZ1 + 25), 30),
    (DUR, (400, -1100, 120), (400, 0, 60), 24),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0 if (cl - ct).length < 120 else 5.6, min(16.0, 0.05 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
else: fx.bake_rigid(max(1, F(T_CRACKS) - 6), min(FRAMES, F(T_FILLED + 2.6)))
print("[fx] fluid not used: the only water is a slow leak inside the soil (beads); Mantaflow would add nothing")

# ================= export =================
def lp(x, z, y=-4):
    """point on the left (rotating) part, in world space at time t"""
    def f(t):
        a = DEG(phi(t)); dx, dz = x - XP, z - ZP
        return (XP + dx * math.cos(a) + dz * math.sin(a), y, ZP - dx * math.sin(a) + dz * math.cos(a))
    return f
AP = {"crack": (330, -2, 245), "crack_low": (300, -2, 60), "corner": lp(0, 120, -2), "footing": lp(100, -75, -14), "clay": (110, -2, -280),
      "fill": lp(170, -120, -3), "leak": (200, -6, -172), "void": lp(90, -115, -3), "bedrock": (300, -2, ZR + 15), "bedrock2": (300, -2, ZR - 10), "weak": (300, -2, -320),
      "pit": (PX + 150, -2, -40), "bracket": (PX + 112, -30, ZFB - 6), "tube": lambda t: (PIERX + 6, -4, ZPIT - D(t) + 30),
      "ram": (PIERX - 8, -44, ZCH - 30), "house": (PX - 250, -30, 200), "gauge": (GX + 13, -50, GZ), "tip": lambda t: (PIERX, -4, ZPIT - D(t)),
      "firm": (PIERX - 120, -2, (ZF + ZR) / 2), "rock_p": (PIERX - 120, -2, ZR - 100), "weak_p": (PIERX - 120, -2, -300),
      "pier": (PIERS[1] + 5, -16, -230), "jacks": lp(PIERS[1] + 6, ZFB + 26, -17), "bracket_s": lp(PIERS[1] + 12, ZFB - 12, -30),
      "hair": (WX1 + 48, -3, WZ1 + 52)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "flows": [[round(a, 3), round(min(b, DUR), 3)] for a, b in FLOWS],
          "drop": round(T_DROPS, 3), "cracks": round(T_CRACKS, 3), "packs": round(T_PACKS, 3), "digs": [round(T_DIGS + 0.35 * i, 3) for i in range(3)],
          "bracket_land": round(T_BRACKET, 3), "bolts": [round(T_BRACKET + 0.15 + 0.2 * i, 3) for i in range(2)], "ram_land": round(T_RAMW + 0.1, 3),
          "tube_land": round(T_TUBE + 0.3, 3), "pushes": PUSH_EV, "sections": SECT_ADD, "refusal": round(T_REFUSES, 3), "bedrock": round(T_BEDROCK, 3),
          "lift": [round(T_RISES, 3), round(T_LEVEL + 0.2, 3)], "locked": round(T_LOCKED, 3), "filled": round(T_FILLED, 3)}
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
