# How a tree can crack your house without touching it (3d-96): "A tree can crack your house without its roots ever touching it."
# One big section at y = 0 (camera at -y): a one-storey brick house (facade in the section plane, window + door, stem wall + shallow
# strip footing), a big tree 6.5 m to the left (trunk behind the cut, roots in the cut face stopping short of the house), clay soil with
# a moisture shader (wet / dry pale / soaked dark). The facade is split along a stair-step crack (mortar joints): the left part
# (wall + stem + footing) rotates about the bottom of the crack, so the crack opens WIDER AT THE TOP when that side sinks, at the
# bottom when it heaves. Stations: (K) clay platelets + clay vs sand columns, (R) root meets a footing and grows along it.
# Illustrative, not to scale (movement exaggerated ~10x). Generic, no brand, no text, no people. 1 unit = 1 cm.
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

# ---------- events (all from words) ----------
T_DRINK, T_K, T_TREE, T_DRY, T_SHR, T_REST = cue("it2"), cue("clay2"), cue("a2"), cue("in"), cue("the6"), cue("the8")
T_CRK, T_RAIN, T_RST, T_DMG, T_TWIST, T_SOAK = cue("cracks"), cue("when"), cue("roots4"), cue("the15"), cue("heres"), cue("the19")
T_FIX, T_CTA = cue("so"), cue("follow2")
T_TEAR, T_CUT, T_LIFT = cue("tears"), cue("down"), cue("lift")
T_FALL0, T_FALL1 = T_CUT - 0.35, T_CUT + 0.75
# tilt of the left part of the house, degrees (+ = left side sinks, - = left side lifted by heave)
PHI = PW([(0.0, 1.0), (3.4, 1.6), (T_DRINK + 1.0, 1.35), (cue("shrinks2"), 1.35), (cue("with") + 0.2, 1.8), (T_TEAR - 0.02, 1.8), (T_TEAR + 0.25, 2.3),
          (cue("swells2"), 2.3), (cue("close") + 0.3, 0.12), (cue("summer2") - 0.1, 0.12), (cue("summer2") + 0.5, 0.6),
          (T_SOAK, 0.6), (cue("swells3"), 0.0), (T_LIFT - 0.1, 0.0), (T_LIFT + 0.9, -1.5), (T_FIX - 0.02, -1.5)])
def phi(t): return 0.0 if t >= T_FIX else PHI(t)
# dry zone radius (moisture shader), soaked (heave) zone radius
WK = [(0.0, 470), (T_DRINK, 470), (T_DRINK + 3.0, 560), (T_TREE, 560), (cue("summer") + 0.5, 600), (T_DRY, 600), (cue("house2"), 760),
      (T_RAIN + 0.3, 760), (cue("close"), 300), (cue("summer2") - 0.1, 300), (cue("summer2") + 0.8, 520), (T_SOAK, 520), (cue("swells3"), 60),
      (T_FIX - 0.02, 60), (T_FIX, 330), (cue("evenly") - 0.05, 330), (cue("evenly") + 0.8, 0), (T_CTA - 0.02, 0), (T_CTA, 420)]
RK = [(0.0, 0), (T_SOAK - 0.02, 0), (T_SOAK, 60), (cue("swells3") + 0.4, 950), (T_FIX - 0.02, 950), (T_FIX, 0)]
RAIN = [(T_RAIN - 0.1, cue("summer2") - 0.1)]
TREE_DOWN = [(T_FALL0, T_FIX)]

# ---------- materials ----------
M_PIPEIN = mat("PipeInside", (0.12, 0.12, 0.12), rough=0.5)[0]
CLAY_W, CLAY_D, CLAY_S = (0.34, 0.22, 0.14), (0.66, 0.52, 0.36), (0.13, 0.085, 0.065)
M_CLAY, B_CLAY = stain_mat("Clay", CLAY_W, CLAY_D, CLAY_S, (-380.0, 0.0, -90.0), (1.0, 1.0, 1.7), [(t, float(v)) for t, v in WK],
                           [(t, float(v)) for t, v in RK], noise_amp=70.0, grain=None)
def mottle(m_, scale=0.05, lo=0.82):
    nt = m_.node_tree; b = bsdf_of(m_); lk = b.inputs["Base Color"].links[0]; src = lk.from_socket
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 12.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = lo; mr.inputs[4].default_value = 1.08; nt.links.new(nz.outputs["Fac"], mr.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
    nt.links.new(src, mx.inputs[6]); nt.links.new(mr.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
mottle(M_CLAY, 0.06, 0.78)
M_DEEP = mat("DeepClay", (0.30, 0.21, 0.14), rough=0.95, noise=0.4)[0]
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
    b.inputs["Roughness"].default_value = 0.85; b.inputs["Emission Color"].default_value = (0.30, 0.92, 1.0, 1); b.inputs["Emission Strength"].default_value = 0.0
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
M_BARK, B_BARK = mat("Bark", (0.20, 0.14, 0.09), rough=0.9, noise=6.0, emit_rgb=(0.98, 0.74, 0.27))
M_ROOT, B_ROOT = mat("Root", (0.36, 0.24, 0.14), rough=0.8, noise=3.0, emit_rgb=(0.98, 0.74, 0.27))
M_LEAVES, B_LEAVES = mat("Canopy", (0.10, 0.26, 0.06), rough=0.8, noise=0.08, emit_rgb=(0.98, 0.74, 0.27))
M_LEAVES2 = mat("Canopy2", (0.14, 0.33, 0.08), rough=0.8, noise=0.1)[0]
M_CRACKG, B_CRACKG = emit_mat("CrackGlow", (1.0, 0.25, 0.12), 0.0)
M_DCRACK, B_DCRACK = mat("DryCrack", (0.04, 0.025, 0.02), rough=0.95, emit_rgb=(1.0, 0.30, 0.24))
M_ARROW, B_ARROW = emit_mat("ArrowRed", (1.0, 0.30, 0.24), 3.0)
M_DIM, B_DIM = emit_mat("Dimension", (0.30, 0.92, 1.0), 3.0)
M_DIMG = emit_mat("DimensionGold", (0.98, 0.74, 0.27), 3.0)[0]
M_WB = emit_mat("WaterBead", WATC, 3.0)[0]
M_PIER, E_PIER, X_PIER = ghost_mat("PierGhost", (0.30, 0.92, 1.0), 0.0)
M_BARRIER, B_BARRIER = mat("RootBarrier", (0.05, 0.05, 0.06), rough=0.4, emit_rgb=(0.98, 0.74, 0.27))
M_HOSE = mat("SoakerHose", (0.06, 0.06, 0.06), rough=0.8)[0]
M_TABLE = mat("Table", (0.10, 0.10, 0.11), rough=0.45, noise=3.0)[0]
M_BACK = mat("Backdrop", (0.025, 0.03, 0.04), rough=0.85)[0]
M_PLATE, B_PLATE = mat("ClayPlate", (0.62, 0.48, 0.32), rough=0.6, noise=2.0, emit_rgb=(0.98, 0.74, 0.27))
M_FILM, B_FILM = mat("WaterFilm", (0.03, 0.18, 0.55), rough=0.1, emit_rgb=(0.10, 0.45, 1.0)); B_FILM.inputs["Emission Strength"].default_value = 0.9
M_CLOD = mat("Clod", (0.70, 0.56, 0.38), rough=0.95, noise=3.0)[0]
M_SAND, B_SAND = mat("Sand", (0.78, 0.66, 0.44), rough=0.95, noise=9.0, emit_rgb=(1.0, 1.0, 1.0))
M_CLAYK, B_CLAYK = mat("ClayColumn", (0.34, 0.22, 0.14), rough=0.9, noise=1.5, emit_rgb=(0.98, 0.74, 0.27))
M_CONC = mat("Concrete", (0.58, 0.57, 0.54), rough=0.9, noise=1.5)[0]
M_REBAR = mat("Rebar", (0.25, 0.16, 0.10), rough=0.6, metallic=0.6)[0]
M_GHOSTR, E_GHOSTR, X_GHOSTR = ghost_mat("GhostRoot", (1.0, 0.30, 0.24), 0.0)
M_CHIP = mat("MortarChip", (0.60, 0.40, 0.32), rough=0.9)[0]
M_GRASS = mat("Grass", (0.18, 0.40, 0.10), rough=0.9)[0]
M_LITTER = mat("LeafLitter", (0.45, 0.30, 0.10), rough=0.8, noise=4.0)[0]
M_SKYD = new_mat("Sky")[0]
M_DRIP = mat("Drip", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=WATC)[0]; bsdf_of(M_DRIP).inputs["Emission Strength"].default_value = 1.0
M_DUST = mat("DustPuff", (0.62, 0.52, 0.40), rough=1.0)[0]

# ================= the section =================
YD = 900
XP, ZP = 200.0, -90.0                                   # pivot: bottom of the crack (footing bottom)
ZFT, ZFB = -60.0, -90.0                                 # footing top / bottom
XH0, XH1 = 0.0, 900.0                                   # facade
WX0, WX1, WZ0, WZ1 = 360.0, 520.0, 90.0, 210.0          # window opening
DX0, DX1, DZ1 = 620.0, 720.0, 210.0                     # door opening
ROW = 7.5
def crack_x(k):
    """x of the crack in brick row k (z 7.5k .. 7.5(k+1)); stair-steps along the head joints (half a brick per row)"""
    if k <= 11: return 240.0 + 10.0 * k
    if k <= 27: return WX0
    return WX0 - 10.0 * (k - 28)
NROW = int(math.ceil(280.0 / ROW))
# left part (rotates about the pivot): brick rows, stem wall, footing, the soil filler at the toe
LEFTG = empty("LeftHouse", (XP, 0, ZP))
def to_left(o):
    o.parent = LEFTG; o.matrix_parent_inverse = Matrix.Identity(4); o.location = (-XP, 0, -ZP); return o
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
TOE_L = to_left(box("ToeSoil", -15, 0, 0, YD, ZFT, -6, M_CLAY)); to_left(box("ToeLawn", -15, 0, 0, YD, -6, 0, M_LAWN))
bake_fn(LEFTG, "rotation_euler", 1, lambda t: -DEG(phi(t)))
glow(B_FOOT, [(0, 0.0), (cue("shallow") - 0.05, 0.0), (cue("shallow") + 0.15, 0.5), (cue("sinks") + 0.8, 0.5), (cue("sinks") + 1.2, 0.0)])
glow(B_STEM, [(0, 0.0), (cue("shallow") - 0.05, 0.0), (cue("shallow") + 0.15, 0.3), (cue("sinks") + 0.8, 0.3), (cue("sinks") + 1.2, 0.0)])
glow(B_BRICKR, pulse(cue("stays"), 0.9, hold=1.0))
# the gap glows red from inside the wall
CG = box("CrackGlow", 180, 358, 8, 10, ZFB, 284, M_CRACKG)
glow(B_CRACKG, fn_keys(lambda t: 5.0 * clamp01(abs(phi(t)) / 1.6) * (1.6 if (T_TEAR <= t < T_TEAR + 1.2 or T_CRK <= t < T_RAIN) else 1.0)))
# window, door, trim, house body, roof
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
# hairline crack at the door's top corner (glows on "doors")
HC = poly_obj("DoorCrack", [(DX0 - 7, -3.4, DZ1 + 7), (DX0 - 16, -3.4, DZ1 + 15), (DX0 - 20, -3.4, DZ1 + 22.5), (DX0 - 30, -3.4, DZ1 + 30)], 0.8, M_CRACKG)
windows(HC, [(cue("doors") - 0.1, T_RAIN)])
# mulch bed along the facade (the chips land on it)
MULCH = box("MulchBed", -15, XH1 + 15, -45, 0, -8, 0, M_MULCH)

# ---------- soil slices (yard sinks with the drying clay; under the left footing they follow the footing) ----------
def yard_prof(x): return clamp01(1.0 - abs(x + 220.0) / 480.0)
def shrink(t):                                           # yard surface drop (cm), + down, - up (heave)
    p = phi(t); return 4.5 * p
MOVING = []
XS = sorted(set([-1800.0 + 60 * i for i in range(18)] + [-760.0 + 20 * i for i in range(38)] + [-15.0] + [0.0 + 20 * i for i in range(11)] +
                [220.0 + 60 * i for i in range(12)] + [XH1 + 15] + [960.0 + 60 * i for i in range(15)] + [1800.0]))
XS = [x_ for x_ in XS if -1800 <= x_ <= 1800 and not (XH1 + 15 - 1 < x_ < XH1 + 15) and not (-15 < x_ < -14)]
ZBOT = -1600.0
for k, (xa, xb) in enumerate(zip(XS, XS[1:])):
    xc = (xa + xb) / 2
    if xb <= -15 or xa >= XH1 + 15:
        s_ = box(f"Soil{k}", xa, xb, 0, YD, ZBOT, -6, M_CLAY); l_ = box(f"Lawn{k}", xa, xb, 0, YD, -6, 0, M_LAWN)
        if -760 <= xc < -15:
            for o in (s_, l_): bake_fn(o, "location", 2, lambda t, xc=xc: -shrink(t) * yard_prof(xc)); MOVING.append(o)
    else:
        s_ = box(f"SoilU{k}", xa, xb, 0, YD, ZBOT, ZFB, M_CLAY)
        if xc < XP: bake_fn(s_, "location", 2, lambda t, xc=xc: -(XP - xc) * math.sin(DEG(phi(t)))); MOVING.append(s_)
box("SoilFarL", -2600, -1800, 0, YD, ZBOT, -6, M_CLAY); box("LawnFarL", -2600, -1800, 0, YD, -6, 0, M_LAWN)
box("SoilFarR", 1800, 2600, 0, YD, ZBOT, -6, M_CLAY); box("LawnFarR", 1800, 2600, 0, YD, -6, 0, M_LAWN)
box("LawnBack", -6000, 6000, YD, 6000, -6, 0, M_LAWN)
# desiccation cracks in the drying clay (dark wedges in the cut face)
random.seed(5)
DRYWINS = [(cue("dry3") - 0.2, cue("close")), (cue("summer2"), T_SOAK + 1.2)]
DCR = []
for j in range(14):
    x0 = -560 + 52 * j + random.uniform(-14, 14); x0 = min(x0, -30) if x0 < 0 else x0
    if -15 < x0 < 210: zt = ZFB
    else: zt = -2.0
    depth = random.uniform(40, 95) * (0.7 if zt < -50 else 1.0)
    pts = [(x0, -0.8, zt)]
    for i in range(4): pts.append((pts[-1][0] + random.uniform(-6, 6), -0.8, zt - depth * (i + 1) / 4))
    bm = bmesh.new()
    for (ax, ay, az), (bx, by, bz) in zip(pts, pts[1:]):
        wa = 3.2 * (1 - (zt - az) / depth) + 0.4; wb = 3.2 * (1 - (zt - bz) / depth) + 0.4
        vs = [bm.verts.new(v) for v in ((ax - wa, ay, az), (ax + wa, ay, az), (bx + wb, by, bz), (bx - wb, by, bz))]
        bm.faces.new(vs)
    o = mesh_obj(f"DryCrack{j}", bm, M_DCRACK)
    if -15 < x0 < XP: to_left(o)
    t_in = cue("dry3") - 0.2 + (0.13 * j) % 1.6
    windows(o, [(t_in, cue("close")), (cue("summer2") + (0.11 * j) % 0.9, T_SOAK + 1.2)]); DCR.append(o)
glow(B_DCRACK, pulse(cue("shrinks2"), 1.2, hold=0.8))

# ---------- the tree (trunk behind the cut at y = 120, roots in the cut face) ----------
TXX, TYY = -560.0, 120.0
TREEG = empty("TreeTop", (TXX, TYY, 0.0))
def to_tree(o):
    o.parent = TREEG; o.matrix_parent_inverse = Matrix.Identity(4); o.location = (o.location.x - TXX, o.location.y - TYY, o.location.z); return o
TRUNK = to_tree(cyl("Trunk", 44, 520, "Z", (0, 0, 0), M_BARK, seg=24)); TRUNK.location = (0, 0, 260)
bmt = TRUNK.data
for v in bmt.vertices:
    u = (v.co.z + 260) / 520.0; s = 1.0 - 0.45 * clamp01(u); v.co.x *= s; v.co.y *= s
for j, (dx, dz, ang) in enumerate(((-150, 640, 0.0), (160, 660, 0.4), (-40, 760, 2.0), (90, 560, 3.6))):
    to_tree(tube_full(f"Branch{j}", [(TXX, TYY, 400 + 30 * j), (TXX + dx * 0.5, TYY + 30 * math.sin(ang), (400 + dz) / 2 + 40), (TXX + dx, TYY + 50 * math.sin(ang), dz)], 13, M_BARK, r1=6))
random.seed(2)
CAN = []
for j in range(16):
    a = j * 2.4; rr = random.uniform(0, 1) ** 0.5
    c = (TXX + 230 * rr * math.cos(a), TYY + 140 * rr * math.sin(a), 700 + random.uniform(-110, 130))
    me = sphere_mesh(f"CanopyMe{j}", random.uniform(130, 190), 3)
    for v in me.vertices: v.co *= 1.0 + 0.12 * math.sin(v.co.x * 0.08 + j) * math.cos(v.co.z * 0.07)
    o = obj_from(f"Canopy{j}", me, M_LEAVES if j % 3 else M_LEAVES2, loc=c); to_tree(o); CAN.append(o)
STUMP = cyl("Stump", 44, 44, "Z", (TXX, TYY, 18), M_BARK, seg=24)
def tree_rot(t):
    if T_FALL0 <= t < T_FIX:
        u = clamp01((t - T_FALL0) / (T_FALL1 - T_FALL0)); ang = 86.0 * u * u
        if t > T_FALL1: ang = 86.0 + 3.0 * math.sin(min(1.0, (t - T_FALL1) / 0.3) * math.pi) * math.exp(-(t - T_FALL1) * 4)
        return -DEG(ang)
    return 0.0
bake_fn(TREEG, "rotation_euler", 1, tree_rot)
glow(B_BARK, pulse(cue("pulls"), 0.6, hold=1.4))
glow(B_LEAVES, pulse(cue("branches"), 0.25, hold=0.8))
# roots in the cut face (y = 0); the main ones run toward the house and stop ~65 cm short of the footing
XB = -258.0                                               # root barrier x (fixes)
def root_keep(x0):
    return cue("barrier") + 0.5 if x0 > XB + 4 else DUR + 1
def rkeep(x0):
    e = root_keep(x0)
    return e
ROOTS = []
RPTS = [
    [(TXX, 0, -18), (TXX + 120, 0, -40), (TXX + 280, 0, -48), (-210, 0, -62), (-130, 0, -58), (-80, 0, -62)],
    [(TXX, 0, -24), (TXX + 90, 0, -70), (TXX + 230, 0, -105), (-290, 0, -120), (-170, 0, -135), (-110, 0, -150)],
    [(TXX + 120, 0, -42), (TXX + 180, 0, -12), (TXX + 250, 0, -20), (-230, 0, -22), (-160, 0, -16)],
    [(TXX, 0, -20), (TXX - 130, 0, -45), (TXX - 300, 0, -60), (TXX - 480, 0, -50)],
    [(TXX, 0, -25), (TXX - 80, 0, -95), (TXX - 220, 0, -140), (TXX - 330, 0, -180)],
    [(TXX, 0, -28), (TXX + 20, 0, -120), (TXX + 50, 0, -210)],
    [(TXX + 230, 0, -104), (TXX + 300, 0, -180), (TXX + 360, 0, -220)],
]
RRAD = [(11, 2.4), (9, 2.0), (6, 1.6), (10, 2.0), (8, 1.6), (9, 2.4), (5, 1.4)]
for j, (pts, (r0, r1)) in enumerate(zip(RPTS, RRAD)):
    ROOTS += grow_tube(f"Root{j}_", pts, r0, r1, M_ROOT, 0.0, 0.0, sm=2, nseg=10, keep=rkeep)
# fine root tips that grow out on "spread"
FINE = [[(-80, 0, -62), (-62, 0, -70), (-48, 0, -66)], [(-110, 0, -150), (-80, 0, -160), (-60, 0, -172)], [(-160, 0, -16), (-120, 0, -10), (-96, 0, -14)]]
for j, pts in enumerate(FINE):
    grow_tube(f"FineRoot{j}_", pts, 1.6, 0.8, M_ROOT, cue("spread"), cue("past"), sm=2, nseg=5, keep=rkeep)
glow(B_ROOT, pulse(cue("roots"), 1.2, hold=1.0) + pulse(cue("roots2"), 1.0, hold=0.6)[1:] + pulse(cue("spread"), 1.4, hold=1.2)[1:])
ROOTTIP = (-48.0, -2.0, -66.0)
# water beads: out of the clay under the footing -> root tips -> roots -> up the trunk (y jumps to the trunk front face)
FLOWS = [(T_DRINK, T_K), (cue("pulls") - 0.2, T_DRY + 0.2), (cue("they"), T_SHR)]
for j in range(4):
    z0 = -110 - 18 * j
    P = [(150 - 30 * j, -3, z0), (60, -3, z0 + 8), (-20, -3, -64 - 5 * j), (-80, -3, -62)] + [(p[0], -3, p[2]) for p in RPTS[0][::-1][1:]] + \
        [(TXX, 40, -10), (TXX, 80, 30), (TXX + 6 * j - 9, 84, 300), (TXX + 6 * j - 9, 70, 520), (TXX - 60 + 40 * j, 60, 640)]
    path = Path(chaikin([Vector(p) for p in P], 2))
    beads(f"WaterB{j}", path, 18, 2.6, M_WB, FLOWS, 120.0 + 12 * j)
for j in range(3):                                        # the second main root also drinks
    P = [(-60 + 20 * j, -3, -175 - 10 * j), (-110, -3, -150)] + [(p[0], -3, p[2]) for p in RPTS[1][::-1][1:]] + [(TXX, 40, -10), (TXX, 80, 30), (TXX + 8, 84, 300)]
    beads(f"WaterC{j}", Path(chaikin([Vector(p) for p in P], 2)), 12, 2.3, M_WB, FLOWS, 110.0 + 10 * j)
# gap bracket (roots never touch the house), drip line + "past its branches"
GAP = bracket("GapBracket", (ROOTTIP[0], -8, -70), (-15, -8, -70), M_DIM, axis="z"); windows(GAP, [(cue("ever") - 0.1, T_DRINK + 0.3), (cue("spread"), T_DRY)])
DRIPL = []
for j in range(11):
    z0 = 560 - 62 * j
    o = seg_obj(f"DripLine{j}", (TXX + 320, -150, z0), (TXX + 320, -150, z0 - 34), 2.0, M_DIM); DRIPL.append(o); windows(o, [(cue("far") - 0.1, T_DRY)])
PAST = bracket("PastBracket", (TXX + 320, -8, -86), (ROOTTIP[0], -8, -86), M_DIMG, axis="z"); windows(PAST, [(cue("past") - 0.05, T_DRY)])
# red arrows: the footing sinks (down), heave (up)
ARR = []
for j in range(4):
    xa_ = 20 + 50 * j
    bm = bmesh.new(); add_arrow(bm, (xa_, -100), (0, -1), 44, 14.0, y=-16); o = mesh_obj(f"DownArrow{j}", bm, M_ARROW)
    windows(o, [(cue("sinks") - 0.1 + 0.05 * j, T_REST + 0.2)]); ARR.append(o)
    bm = bmesh.new(); add_arrow(bm, (xa_, -160), (0, 1), 44, 14.0, y=-16); o = mesh_obj(f"UpArrow{j}", bm, M_ARROW)
    windows(o, [(cue("swells3") + 0.05 * j, T_FIX)]); ARR.append(o)
for j in range(5):                                        # heave: soaked clay pushes up under the yard too
    xa_ = -500 + 95 * j
    bm = bmesh.new(); add_arrow(bm, (xa_, -150), (0, 1), 40, 12.0, y=-16); o = mesh_obj(f"YardUpArrow{j}", bm, M_ARROW)
    windows(o, [(cue("swells3") + 0.08 * j, cue("engineers"))])
# soaking water back into the old dry zone (heave)
for j in range(6):
    xs = -520 + 90 * j
    P = Path([Vector((xs, -3, 6)), Vector((xs + 10, -3, -60)), Vector((xs + 30, -3, -140)), Vector((xs + 40, -3, -220))])
    beads(f"SoakB{j}", P, 5, 2.2, M_WB, [(T_SOAK, cue("swells3") + 0.6)], 60.0)
# rain returns: beads soaking down into the clay
for j in range(6):
    xs = -420 + 80 * j
    P = Path([Vector((xs, -3, 4)), Vector((xs - 8, -3, -70)), Vector((xs + 6, -3, -150))])
    beads(f"RainSoak{j}", P, 4, 2.0, M_WB, [(cue("rain") + 0.3, cue("close"))], 50.0)
# wall-tear: mortar chips fall from the crack onto the mulch bed (rigid) + dust puff
CHIPS = []
random.seed(9)
for j in range(10):
    kz = random.randint(3, 36); kz = kz if not (12 <= kz <= 27) else kz + 12 if kz < 20 else kz - 16
    kz = max(1, min(36, kz)); cx = crack_x(kz); s_ = random.uniform(1.6, 3.0)
    o = rbox(f"Chip{j}", -s_, s_, -s_ * 0.6, s_ * 0.6, -s_ * 0.7, s_ * 0.7, 0.3, M_CHIP)
    o.location = (cx + random.uniform(-3, 3), -4.0 - random.uniform(0, 3), ROW * kz + 3); o.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), 0)
    CHIPS.append(o); windows_r(o, [(T_TEAR - 0.1, T_CRK + 2.0)])
MCOL = box("MulchCollider", -15, XH1 + 15, -45, 0, -10, 0, M_MULCH); MCOL.hide_render = True
def center_origin(o):
    c = sum((Vector(v.co) for v in o.data.vertices), Vector()) / len(o.data.vertices)
    o.data.transform(Matrix.Translation(-c)); o.location = o.location + c
center_origin(MCOL)
TEARD = cyl("TearDustEmitter", 10, 200, "Z", (300, -6, 140), M_DUST, seg=8)
pm_td = fx.particles(TEARD, "dust", F(T_TEAR), F(T_TEAR + 0.4), count=260)
if pm_td:
    ps = pm_td.particle_system.settings; ps.particle_size = 1.2; ps.normal_factor = 25; ps.lifetime = 40; ps.instance_object.data.materials[0] = M_DUST
    windows(ps.instance_object, [(T_TEAR, T_TEAR + 2.0)])
FALLD = box("FallDustEmitter", -1700, -900, 60, 180, 2, 6, M_DUST)
pm_fd = fx.particles(FALLD, "dust", F(T_FALL1 - 0.05), F(T_FALL1 + 0.3), count=500)
if pm_fd:
    ps = pm_fd.particle_system.settings; ps.particle_size = 4.0; ps.normal_factor = 60; ps.lifetime = 50; ps.instance_object.data.materials[0] = M_DUST
    windows(ps.instance_object, [(T_FALL1 - 0.05, T_FIX)])
# ---------- fixes: deeper piers, root barrier, even moisture (soaker line) ----------
PIERS = []
for j, xx in enumerate((40.0, 150.0)):
    o = cyl(f"Pier{j}", 15, 1.0, "Z", (0, 0, -0.5), M_PIER, seg=24); o.location = (xx, 0, ZFB)
    bake(o, "scale", 2, [330.0 * ease((t - cue("deeper") - 0.12 * j) / 0.7) if t >= cue("deeper") else 0.01 for t in TS])
    windows(o, [(cue("deeper") - 0.05, T_CTA)]); PIERS.append(o)
ghost_keys(E_PIER, X_PIER, [(0, 0.0, (0.30, 0.92, 1.0)), (cue("deeper") - 0.05, 0.0, (0.30, 0.92, 1.0)), (cue("deeper") + 0.2, 0.55, (0.30, 0.92, 1.0))])
FIRM = box("FirmLayerLine", -900, 1100, -3, -1, -424, -420, M_DIM); windows(FIRM, [(cue("deeper") + 0.3, cue("root"))])
BAR = box("RootBarrier", XB - 7, XB + 7, -9, 400, -230, 8, M_BARRIER)
bake_fn(BAR, "location", 2, lambda t: 260.0 * (1 - ease((t - cue("barrier") + 0.15) / 0.55)))
windows(BAR, [(cue("barrier") - 0.15, T_CTA)])
glow(B_BARRIER, pulse(cue("barrier"), 2.5, hold=1.0, base=0.35)[:-1] + [(cue("barrier") + 2.5, 0.35)])
HOSE = tube_full("SoakerHose", [(-430, -10, 3), (-250, -12, 3), (-80, -10, 3), (-20, -12, 3)], 1.8, M_HOSE, sm=1)
windows(HOSE, [(cue("evenly") - 0.2, T_CTA)])
for j in range(7):
    xs = -400 + 60 * j
    beads(f"HoseDrip{j}", Path([Vector((xs, -3, 2)), Vector((xs + 4, -3, -60)), Vector((xs - 4, -3, -130))]), 3, 1.9, M_WB, [(cue("evenly"), T_CTA)], 45.0)
# ---------- CTA: the tree's height laid down toward the house ----------
TH = 960.0
RULV = cyl("HeightRuler", 2.6, 1.0, "Z", (0, 0, 0.5), M_DIM, seg=12); RULV.location = (TXX + 50, -40, 0)
bake(RULV, "scale", 2, [max(0.01, TH * ease((t - cue("follow2") + 0.1) / 0.7)) for t in TS])
def rul_rot(t): return DEG(90) * ease((t - cue("hiding")) / 0.9)
bake_fn(RULV, "rotation_euler", 1, rul_rot)
windows(RULV, [(cue("follow2") - 0.1, DUR + 1)])
ARC = []
for j in range(18):
    a0, a1 = DEG(90) * j / 18, DEG(90) * (j + 0.6) / 18
    o = seg_obj(f"HeightArc{j}", (TXX + 50 + TH * math.sin(a0), -40, TH * math.cos(a0)), (TXX + 50 + TH * math.sin(a1), -40, TH * math.cos(a1)), 1.6, M_DIM)
    windows(o, [(cue("hiding") + 0.9 * j / 18, DUR + 1)]); ARC.append(o)

# ================= (K) clay platelets + clay vs sand =================
KX = 6000.0
studio("KStudio", KX + 300, ztab=0.0, w=1100)
box("KBigBack", KX - 1500, KX + 2100, 600, 640, -600, 2200, M_BACK)
NPL = 7
def gap(t):
    g = PW([(0, 3.0), (cue("swells") - 0.1, 3.0), (cue("swells") + 0.5, 8.0), (cue("dry") - 0.05, 8.0), (cue("shrinks") + 0.4, 0.3)])(t)
    return g
PLATES = []
random.seed(4)
for i in range(NPL):
    o = rbox(f"Plate{i}", -62, 62, -40, 40, -2.2, 2.2, 0.8, M_PLATE)
    dx_, dy_, rz = random.uniform(-5, 5), random.uniform(-4, 4), random.uniform(-0.05, 0.05)
    o.rotation_euler = (0, 0, rz)
    bake_loc(o, lambda t, i=i, dx_=dx_, dy_=dy_: (KX + dx_, dy_ + 20, 2.2 + i * (4.4 + gap(t))))
    windows(o, [(T_K - 0.1, T_TREE)]); PLATES.append(o)
    if i < NPL - 1:
        f_ = box(f"Film{i}", -58, 58, -36, 36, 0, 1, M_FILM)
        bake_loc(f_, lambda t, i=i: (KX, 20, 4.4 + i * (4.4 + gap(t))))
        bake(f_, "scale", 2, [max(0.01, gap(t) - 0.2) for t in TS])
        windows(f_, [(T_K - 0.1, cue("shrinks") + 0.4)])
SOD = rbox("SodBlock", -64, 64, -42, 42, 0, 10, 0.8, M_CLOD)
SODL = box("SodLawn", -64, 64, -42, 42, 10, 13, M_LAWN); SODL.parent = SOD; SODL.matrix_parent_inverse = Matrix.Identity(4)
bake_loc(SOD, lambda t: (KX, 20, NPL * 4.4 + (NPL - 1) * gap(t)))
windows(SOD, [(T_K - 0.1, T_TREE)])
glow(B_PLATE, pulse(cue("tiny"), 0.8, hold=0.9))
KARR = []
for j in range(3):
    bm = bmesh.new(); add_arrow(bm, (KX - 40 + 40 * j, 120), (0, -1), 40, 12.0, y=-50); o = mesh_obj(f"KArrow{j}", bm, M_ARROW)
    windows(o, [(cue("ground") - 0.05, T_TREE)]); KARR.append(o)
# dry clods on the front edge of the top plates: released when the stack shrinks (rigid)
CLODS = []
random.seed(12)
for j in range(9):
    s_ = random.uniform(2.0, 3.6); o = rbox(f"Clod{j}", -s_, s_, -s_, s_, -s_ * 0.7, s_ * 0.7, 0.6, M_CLOD)
    o.location = (KX - 50 + 12 * j + random.uniform(-3, 3), 20 - 40 - s_ * 0.4, 2.2 + 6 * (4.4 + 8.0) + 2.2 + s_ * 0.7)
    o.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 3)); CLODS.append(o)
    windows_r(o, [(cue("swells") + 0.6, T_TREE)])
KCOL = box("KTableCollider", KX - 300, KX + 300, -300, 300, -6, 0, M_TABLE); KCOL.hide_render = True; center_origin(KCOL)
# clay vs sand columns (B11)
SX = KX + 650.0
CLAYC = box("ClayColumn", -40, 40, -30, 30, 0, 90, M_CLAYK); CLAYC.location = (SX - 90, 20, 0)
SANDC = box("SandColumn", -40, 40, -30, 30, 0, 90, M_SAND); SANDC.location = (SX + 90, 20, 0)
def clay_h(t): return 1.0 - 0.35 * ease((t - cue("shrinkable")) / 0.9)
bake(CLAYC, "scale", 2, [clay_h(t) for t in TS])
BLK = []
for nm, xx, col in (("ClayHouse", SX - 90, True), ("SandHouse", SX + 90, False)):
    o = rbox(nm, -30, 30, -24, 24, 0, 28, 0.8, M_BRICKR)
    rf = prism(nm + "Roof", [(-34, 28), (34, 28), (0, 48)], -26, 26, M_ROOF); rf.parent = o; rf.matrix_parent_inverse = Matrix.Identity(4)
    if col:
        bake_loc(o, lambda t, xx=xx: (xx, 20, 90 * clay_h(t)))
        bake_fn(o, "rotation_euler", 1, lambda t: -DEG(8.0) * ease((t - cue("shrinkable") - 0.3) / 0.8))
    else: o.location = (xx, 20, 90)
    BLK.append(o)
for o in [CLAYC, SANDC] + BLK: windows(o, [(T_DMG - 0.1, T_TWIST)])
# drying: both columns go pale on "missing water"
nt = M_CLAYK.node_tree; b_ = bsdf_of(M_CLAYK)
keyval(b_.inputs["Base Color"], [(0, (0.22, 0.13, 0.08, 1)), (cue("missing") - 0.05, (0.22, 0.13, 0.08, 1)), (cue("missing") + 0.6, (0.40, 0.27, 0.16, 1))])
keyval(B_SAND.inputs["Base Color"], [(0, (0.55, 0.42, 0.18, 1)), (cue("missing") - 0.05, (0.55, 0.42, 0.18, 1)), (cue("missing") + 0.6, (0.72, 0.58, 0.28, 1))])
glow(B_CLAYK, pulse(cue("shrinkable"), 0.12, hold=1.0)); glow(B_SAND, pulse(cue("sand"), 0.08, hold=0.8))
area("KKey", (KX + 150, -380, 260), 300, 1.4e5, (1.0, 0.95, 0.9), (KX + 300, 0, 40))
area("KRim", (KX + 500, 260, 160), 260, 1.2e5, (0.75, 0.85, 1.0), (KX + 300, 0, 40))

# ================= (R) root meets a sound footing =================
RX = -6000.0
studio("RStudio", RX, ztab=-150.0, w=700)
box("RBigBack", RX - 1800, RX + 1800, 600, 640, -900, 2200, M_BACK)
box("RClay", RX - 260, RX + 260, 0, 160, -150, 60, M_DEEP)
box("RLawn", RX - 260, RX + 260, 0, 160, 60, 66, M_LAWN)
box("RFooting", RX - 60, RX + 160, -12, 120, -60, 40, M_CONC)
for j in range(3): cyl(f"RRebar{j}", 2.2, 3, "Y", (RX - 30 + 70 * j, -12.5, -40), M_REBAR, seg=12)
RW = [(RX - 50, 0)]
real = [(RX - 250, -3, 10), (RX - 160, -3, 14), (RX - 90, -3, 12), (RX - 66, -3, 6), (RX - 64, -3, -20), (RX - 66, -3, -66), (RX - 40, -3, -72), (RX + 60, -3, -74), (RX + 150, -3, -72)]
grow_tube("RRootA_", real[:4], 7, 5, M_ROOT, T_RST, cue("rarely") + 0.6, sm=2, nseg=5)
grow_tube("RRootB_", real[3:], 5, 2.2, M_ROOT, cue("grow"), cue("it4") + 0.4, sm=2, nseg=8)
GR = tube_full("GhostRootIn", [(RX - 66, -3, 8), (RX - 10, -3, 10), (RX + 50, -3, 9)], 5, M_GHOSTR, r1=3); windows(GR, [(cue("break") - 0.1, cue("they3"))])
ghost_keys(E_GHOSTR, X_GHOSTR, [(0, 0.0, (1.0, 0.3, 0.24)), (cue("break") - 0.1, 0.0, (1.0, 0.3, 0.24)), (cue("break") + 0.2, 0.7, (1.0, 0.3, 0.24)),
                                (cue("sound") + 0.3, 0.7, (1.0, 0.3, 0.24)), (cue("they3") - 0.05, 0.0, (1.0, 0.3, 0.24))])
XM = []
for j, (a, b) in enumerate((((-26, -26), (26, 26)), ((-26, 26), (26, -26)))):
    o = seg_obj(f"RedX{j}", (RX - 20 + a[0], -30, 10 + a[1]), (RX - 20 + b[0], -30, 10 + b[1]), 3.0, M_ARROW); windows(o, [(cue("footing3") - 0.1, cue("they3"))]); XM.append(o)
area("RKey", (RX - 200, -420, 200), 300, 2.4e5, (1.0, 0.95, 0.9), (RX, 0, 0))
area("RRim", (RX + 260, 240, 120), 240, 1.2e5, (0.75, 0.85, 1.0), (RX, 0, 0))

# ---------- rain + scatter ----------
RAINE = box("RainEmitter", -1500, 1100, -400, 700, 900, 901, M_WB)
pm_rain = fx.particles(RAINE, "rain", F(T_RAIN - 1.0), F(cue("summer2")), count=7000)
if pm_rain:
    ps = pm_rain.particle_system.settings; ps.instance_object.data.materials[0] = M_DRIP; ps.particle_size = 0.7; ps.lifetime = 40
gr = bmesh.new()
for j in range(5):
    a = j * 1.25; add_seg(gr, (0, 0, 0), (1.5 * math.cos(a), 1.5 * math.sin(a), 8), 0.35, seg=4)
GRASS = mesh_obj("GrassTuft", gr, M_GRASS); GRASS.location = (0, 0, -3000)
LIT = rbox("LitterLeaf", -3, 3, -2, 2, -0.2, 0.2, 0.3, M_LITTER); LIT.location = (0, 0, -3000)
for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Lawn", "ToeLawn"))][::2]:
    fx.scatter(o, GRASS, density=0.010, scale_min=0.6, scale_max=1.5, seed=hash(o.name) % 97)
fx.scatter(bpy.data.objects["LawnBack"], GRASS, density=0.00006, scale_min=0.8, scale_max=1.6, seed=3)
for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Lawn") and o.name[4:].isdigit() and -1100 < o.bound_box[0][0] + o.location.x < -300]:
    fx.scatter(o, LIT, density=0.004, scale_min=0.6, scale_max=1.3, seed=hash(o.name) % 83)
EMITTERS = [RAINE, TEARD, FALLD]

# ================= rigid: mortar chips (wall tears) + dry clods (clay shrinks) =================
T_CLOD = cue("dry") + 0.15
fx.rigid(CHIPS + CLODS, passive=[MCOL, KCOL], mass=0.02, friction=0.7, bounce=0.15)
try:
    scene.rigidbody_world.substeps_per_frame = 20
    for o in (MCOL, KCOL): o.rigid_body.collision_shape = "BOX"; o.rigid_body.collision_margin = 0.2
    for o in CHIPS + CLODS: o.rigid_body.collision_shape = "BOX"; o.rigid_body.collision_margin = 0.1
except Exception as e: print("[fx] rigid world tweak skipped", e)
for grp, t_rel in ((CHIPS, T_TEAR - 0.02), (CLODS, T_CLOD)):
    for i, o in enumerate(grp):
        try:
            o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
            o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(t_rel + 0.04 * i))
            linearize(o)
        except Exception as e: print("[fx] kinematic key skipped", e)

# ================= world + lights =================
fx.hdri("sunset", strength=0.5, show_background=False)
_nt = M_SKYD.node_tree; _b = bsdf_of(M_SKYD)
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _sep = _nt.nodes.new("ShaderNodeSeparateXYZ"); _nt.links.new(_tc.outputs["Object"], _sep.inputs[0])
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = -200; _mr.inputs[2].default_value = 4000; _nt.links.new(_sep.outputs["Z"], _mr.inputs[0])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.95, 0.80, 0.62, 1); _cr.color_ramp.elements[1].color = (0.32, 0.50, 0.78, 1)
_nt.links.new(_mr.outputs[0], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Emission Color"]); _b.inputs["Emission Strength"].default_value = 1.0
_b.inputs["Base Color"].default_value = (0, 0, 0, 1)
SKYB = box("SkyBackdrop", -12000, 12000, 7900, 8000, -1000, 9000, M_SKYD)
keyval(_b.inputs["Emission Strength"], [(0, 1.0), (T_RAIN - 0.1, 1.0), (T_RAIN + 0.4, 0.45), (cue("summer2") - 0.2, 0.45), (cue("summer2") + 0.4, 1.0)])
random.seed(11)
for j in range(8):
    hx = -4200 + 1100 * j + random.uniform(-120, 120)
    if -1200 < hx < 1300: continue
    box(f"NHouse{j}", hx, hx + 600, 3600, 4100, 0, 300, M_SIDING); prism(f"NRoof{j}", [(hx - 40, 300), (hx + 640, 300), (hx + 300, 470)], 3580, 4120, M_ROOF)
random.seed(13)
for j in range(10):                                       # far trees behind the yard
    tx = -5000 + 1100 * j + random.uniform(-200, 200)
    o = obj_from(f"FarTree{j}", sphere_mesh(f"FarTreeMe{j}", random.uniform(260, 380), 2), M_LEAVES2, loc=(tx, 5200, 420))
    cyl(f"FarTrunk{j}", 30, 300, "Z", (tx, 5200, 150), M_BARK, seg=10)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.2; sun_d.angle = DEG(3); sun_d.color = (1.0, 0.90, 0.75)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (DEG(52), DEG(18), DEG(-38))
light_keys(sun_d, [(0, 3.2), (T_DRY - 0.05, 3.2), (cue("spell"), 4.6), (T_RAIN - 0.1, 4.6), (T_RAIN + 0.4, 0.8), (cue("summer2") - 0.2, 0.8),
                   (cue("summer2") + 0.4, 3.6)])
area("YFill", (-300, -1400, 300), 1200, 6.0e6, (0.85, 0.90, 1.0), (-200, 0, -60))
area("SoilKey", (-250, -700, -120), 500, 5.0e5, (1.0, 0.95, 0.88), (-150, 0, -200))
area("FacadeKey", (450, -900, 250), 700, 6.0e5, (1.0, 0.93, 0.85), (450, 0, 140))
fx.glare(threshold=1.0, strength=0.3, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 60000
SHOTS = [
    (0.0, (-130, -1330, 90), (-120, 0, 70), 24),                                        # hook: tree + roots + the house corner, the crack opening, push-in
    (T_DRINK - 0.01, (-110, -1170, 70), (-110, 0, 60), 24),
    (T_DRINK, (-160, -720, -40), (-90, 0, -95), 24, "cut"),                             # it drinks the water out of the clay under the footing
    (T_K - 0.01, (-140, -660, -50), (-80, 0, -100), 24),
    (T_K, (KX - 40, -330, 70), (KX, 0, 30), 35, "cut"),                                 # (K) clay platelets: swell, shrink, the ground drops
    (T_TREE - 0.01, (KX + 30, -300, 80), (KX, 0, 30), 35),
    (T_TREE, (-520, -2350, 420), (-430, 0, 230), 24, "cut"),                            # the tree drinks all summer, roots past the branches
    (cue("spread") - 0.01, (-470, -2200, 330), (-420, 0, 170), 24),
    (cue("spread"), (-300, -1300, 120), (-280, 0, 40), 24, "cut"),
    (T_DRY - 0.01, (-280, -1250, 100), (-270, 0, 30), 24),
    (T_DRY, (-120, -1150, -30), (-30, 0, -130), 24, "cut"),                             # long dry spell: the dry zone spreads under the house
    (T_SHR - 0.01, (-90, -1080, -40), (-10, 0, -130), 24),
    (T_SHR, (110, -600, -30), (110, 0, -80), 24, "cut"),                                # the soil shrinks, the footing sinks
    (T_REST - 0.01, (120, -560, -40), (120, 0, -85), 24),
    (T_REST, (470, -1250, 130), (450, 0, 110), 24, "cut"),                              # the rest stays put, the wall tears
    (T_CRK - 0.01, (420, -1100, 130), (400, 0, 115), 24),
    (T_CRK, (330, -480, 180), (315, 0, 175), 30, "cut"),                                # cracks around windows, wider at the top
    (cue("brick") - 0.01, (325, -440, 190), (312, 0, 180), 30),
    (cue("brick"), (295, -270, 250), (300, 0, 245), 30, "cut"),                         # in brick: along the mortar
    (T_RAIN - 0.01, (300, -255, 252), (300, 0, 245), 30),
    (T_RAIN, (120, -1600, 80), (100, 0, -10), 24, "cut"),                               # rain returns, the crack closes, until next summer
    (T_RST - 0.01, (130, -1500, 70), (110, 0, -10), 24),
    (T_RST, (RX - 30, -420, 0), (RX - 20, 0, -10), 32, "cut"),                          # (R) roots grow along a sound footing
    (T_DMG - 0.01, (RX - 10, -390, -6), (RX - 10, 0, -14), 32),
    (T_DMG, (SX, -560, 95), (SX, 0, 60), 32, "cut"),                                    # (K) clay vs sand
    (T_TWIST - 0.01, (SX, -520, 90), (SX, 0, 60), 32),
    (T_TWIST, (-500, -2800, 300), (-450, 0, 200), 24, "cut"),                           # the twist: the tree comes down
    (T_SOAK - 0.01, (-520, -2700, 280), (-460, 0, 180), 24),
    (T_SOAK, (-200, -1250, -60), (-150, 0, -140), 24, "cut"),                           # the clay soaks water back up and swells
    (T_LIFT - 0.01, (-170, -1180, -60), (-120, 0, -140), 24),
    (T_LIFT, (380, -1500, 110), (360, 0, 70), 24, "cut"),                               # it lifts the house: heave
    (T_FIX - 0.01, (360, -1380, 110), (350, 0, 70), 24),
    (T_FIX, (-160, -1400, -60), (-110, 0, -160), 24, "cut"),                            # fixes: deeper piers, root barrier, even moisture
    (T_CTA - 0.01, (-150, -1320, -60), (-100, 0, -160), 24),
    (T_CTA, (-150, -2700, 380), (-120, 0, 300), 24, "cut"),                             # CTA: the tree's height laid down toward the house
    (DUR, (-160, -3150, 420), (-120, 0, 300), 24),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(16.0, 0.05 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(T_CLOD) - 6), min(FRAMES, F(T_CRK + 2.2)))
print("[fx] fluid not used: no free water on screen (water moves inside the clay: beads + the moisture shader); rain = particles")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"roots": (-300, -4, -46), "rootsmain": (-170, -4, -60), "footing": (90, -14, -75), "footing_l": (60, -14, -75), "clay": (-160, -2, -170),
      "gap": (-30, -8, -70), "crack": (330, -2, 245), "crack_low": (300, -2, 50), "mortar": (300, -2, 262), "window": (440, -4, 150),
      "branches": (TXX + 320, -150, 560), "trunk": (TXX, 80, 250), "wall_r": (720, -2, 250), "water_k": (KX + 50, -25, 30), "clay_k": (SX - 90, -32, 45),
      "sand_k": (SX + 90, -32, 45), "footing_r": (RX + 50, -14, 0), "root_r": (RX - 30, -4, -72), "pier": (95, -2, -300), "barrier": (XB, -6, -150),
      "hose": (-250, -12, 4), "stump": (TXX, 80, 40)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "rain": [[round(a, 3), round(min(b, DUR), 3)] for a, b in RAIN],
          "flows": [[round(a, 3), round(min(b, DUR), 3)] for a, b in FLOWS], "tear": round(T_TEAR, 3), "clods": round(T_CLOD, 3),
          "tree_fall": round(T_FALL0, 3), "tree_land": round(T_FALL1, 3), "barrier_land": round(cue("barrier") + 0.4, 3),
          "piers": round(cue("deeper"), 3), "crack_close": round(cue("close") + 0.3, 3), "lift": round(T_LIFT, 3), "stack_swell": round(cue("swells"), 3),
          "stack_shrink": round(cue("dry"), 3)}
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
