# How a French drain keeps your basement dry (3d-87): "A French drain doesn't stop water. It gives water an easier way out."
# One big section at y = 0 (camera at -y): a house basement (block wall, footing, slab, boxes, sump pit + pump), the yard soil outside
# sloping down to a low spot, the trench along the foundation built layer by layer (dig, filter fabric, gravel bed, perforated pipe
# with holes down, more gravel), rain, the wet front sinking, water rising into the pipe from below, a solid outlet pipe running
# downhill to daylight; the no-drain what-if (hydrostatic arrows, wall cracks leaking, puddle). (K) an old book on a desk (1859).
# Illustrative, not to scale (pipe and gravel bigger, slope exaggerated). Generic, no brand, no text, no people. 1 unit = 1 cm.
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
# ================= french-drain-3d =================
# =====================================================================================================
EXT = fx.extensions()
KX = -5000.0
WATC = (0.25, 0.62, 1.0)
DEG = math.radians
def zrot(o, fn, base=(0.0, 0.0)):
    vals = [fn(t) for t in TS]; o.rotation_euler = (base[0], base[1], 0); bake(o, "rotation_euler", 2, vals)
def colkeys(bsdf, keys):
    c_in = bsdf.inputs["Emission Color"]
    for t, rgb in keys: c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))
def grow_z(o, z0, fn):
    """scale an object (origin at z0) in z by fn(t) 0..1 (0 -> 0.001)"""
    o.location.z = z0
    bake(o, "scale", 2, [max(0.001, fn(t)) for t in TS])
def box_at(name, x0, x1, y0, y1, z0, z1, m_):
    """box with its origin at the bottom centre (for growing in z)"""
    bm = bmesh.new(); add_box(bm, x0, x1, y0, y1, 0, z1 - z0); o = mesh_obj(name, bm, m_); o.location.z = z0; return o

def tube_full(name, pts, r, m_):
    P = chaikin([Vector(p) for p in pts], 1)
    o = mesh_obj(name, sweep_bm(P, [r] * len(P), 24, cap=True), m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
# ---------- materials ----------
M_SEC = mat("Section", (0.85, 0.30, 0.18), rough=0.5)[0]
M_PIPEIN = mat("PipeInside", (0.10, 0.10, 0.10), rough=0.5)[0]
M_SOIL = mat("Soil", (0.30, 0.21, 0.13), rough=0.95, noise=0.6)[0]
M_BACKF = mat("Backfill", (0.33, 0.24, 0.15), rough=0.95, noise=0.8)[0]
M_LAWN = mat("Lawn", (0.16, 0.34, 0.10), rough=0.9, noise=1.5)[0]
M_BWALL, B_BWALL = mat("BasementWall", (0.55, 0.54, 0.52), rough=0.9, noise=1.0)
M_FOOT = mat("Footing", (0.50, 0.49, 0.47), rough=0.9, noise=1.2)[0]
M_SLAB = mat("Slab", (0.58, 0.57, 0.55), rough=0.9, noise=1.2)[0]
M_SIDING = mat("Siding", (0.82, 0.80, 0.74), rough=0.7)[0]
M_WALLIN = mat("InteriorWall", (0.86, 0.84, 0.80), rough=0.85)[0]
M_FLOOR = mat("Floor", (0.55, 0.38, 0.22), rough=0.6)[0]
M_ROOF = mat("Roof", (0.22, 0.22, 0.24), rough=0.8)[0]
M_STUD = mat("Stud", (0.80, 0.64, 0.42), rough=0.7)[0]
M_GRAV = mat("Gravel", (0.55, 0.54, 0.50), rough=0.8, noise=6.0)[0]
M_STONE = mat("Stone", (0.36, 0.35, 0.33), rough=0.7, noise=8.0)[0]
M_STONE2 = mat("Stone2", (0.27, 0.26, 0.24), rough=0.75, noise=8.0)[0]
M_FAB, B_FAB = mat("FilterFabric", (0.22, 0.22, 0.24), rough=0.9, noise=12.0, emit_rgb=(1.0, 0.74, 0.27))
M_PIPE, B_PIPE = mat("DrainPipe", (0.08, 0.08, 0.09), rough=0.45, emit_rgb=(1.0, 0.74, 0.27))
M_SOLID = mat("OutletPipe", (0.85, 0.85, 0.83), rough=0.4)[0]
M_BOX = mat("Cardboard", (0.62, 0.47, 0.30), rough=0.8)[0]
M_RUG = mat("Rug", (0.35, 0.18, 0.14), rough=0.95, noise=4.0)[0]
M_PUMP = mat("Pump", (0.20, 0.35, 0.65), rough=0.4)[0]
M_PIT = mat("SumpPit", (0.15, 0.15, 0.16), rough=0.6)[0]
M_CRACK, B_CRACK = emit_mat("Crack", (1.0, 0.25, 0.15), 0.0)
M_ARROW, B_ARROW = emit_mat("PressureArrow", (1.0, 0.30, 0.24), 3.0)
M_DIM, B_DIM = emit_mat("Dimension", (0.30, 0.92, 1.0), 3.0)
M_WB = emit_mat("WaterBead", WATC, 3.0)[0]
M_FINE = mat("FineSoil", (0.42, 0.28, 0.16), rough=0.9, emit_rgb=(1.0, 0.45, 0.2))[0]; bsdf_of(M_FINE).inputs["Emission Strength"].default_value = 0.3
_ws = water_sec("WaterSec"); M_WSEC = _ws[0] if isinstance(_ws, tuple) else _ws
M_PUD = mat("Puddle", (0.35, 0.55, 0.70), rough=0.05, emit_rgb=WATC)[0]; bsdf_of(M_PUD).inputs["Emission Strength"].default_value = 0.4
def wet_mat(name, rgb, rough, emis=0.0):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emis
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.0
    L.new(tr.outputs[0], mx.inputs[1]); L.new(b.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m, mx.inputs[0]
M_WET, F_WET = wet_mat("WetFront", (0.07, 0.05, 0.04), 0.3)
M_RISE, F_RISE = wet_mat("RisingWater", (0.10, 0.30, 0.62), 0.08, emis=0.35)
M_TABLE = mat("Table", (0.30, 0.18, 0.10), rough=0.45, noise=3.0)[0]
M_BACK = mat("Backdrop", (0.025, 0.03, 0.04), rough=0.85)[0]
M_BOOK = mat("BookLeather", (0.32, 0.12, 0.07), rough=0.6, noise=5.0)[0]
M_PAGE = mat("Pages", (0.88, 0.82, 0.66), rough=0.8)[0]
M_GRASS = mat("Grass", (0.18, 0.40, 0.10), rough=0.9)[0]
M_SKYD = new_mat("Sky")[0]
M_DRIP = mat("Drip", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=WATC)[0]; bsdf_of(M_DRIP).inputs["Emission Strength"].default_value = 1.0

# ---------- events (all from words) ----------
NODRAIN = (cue("without"), cue("so"))                             # what-if: the drain is gone, water hits the wall
T_DIG, T_FAB, T_BED, T_PIPE, T_TOP = cue("dig"), cue("line"), cue("gravel"), cue("pipe"), cue("bury")
def built(t, t0, d=0.6): return ease((t - t0) / d)
def drain_vis(t, t0): return t < NODRAIN[0] or t >= t0             # hook shows the finished drain; gone in the what-if; rebuilt from t0
RAIN = [(0.0, cue("without") + 0.3), (cue("now"), cue("the7") + 1.0), (cue("does") - 0.3, DUR + 1)]
FLOWS = [(0.0, cue("without")), (cue("the7"), cue("thats")), (cue("the12"), cue("the15"))]

# ================= the section =================
ZB, ZF0, ZF1 = -250.0, -295.0, -265.0                              # basement floor, footing bottom/top
XW0, XW1 = 0.0, 25.0                                               # basement wall (outside face at x = 0)
XT0 = -95.0                                                        # trench outer face
def ground_z(x): return 0.0 if x > -450 else -330.0 * ease((-450 - x) / 850.0)    # yard slopes down to a low spot
YD = 900
# soil outside (left of the trench), as vertical slices following the ground slope
box("SoilFar", -2600, -1300, 0, YD, -700, ground_z(-1300) - 6, M_SOIL)
box("LawnFar", -2600, -1300, 0, YD, ground_z(-1300) - 6, ground_z(-1300), M_LAWN)
box("SoilDeepAll", -2600, 700, 0, YD, -1600, -700, M_SOIL)
for k in range(64):
    xa, xb = -1300 + 19.0 * k, -1300 + 19.0 * (k + 1)
    if xb > XT0: xb = XT0
    if xa >= XT0: break
    zt = min(ground_z(xa), ground_z(xb))
    box(f"Soil{k}", xa, xb + 0.5, 0, YD, -700, zt - 6, M_SOIL)
    box(f"Lawn{k}", xa, xb + 0.5, 0, YD, zt - 6, zt, M_LAWN)
box("SoilUnderL", XT0, 495, 0, YD, -700, ZF0, M_SOIL)
box("SoilUnderR", 565, 700, 0, YD, -700, ZF0, M_SOIL)
box("SoilUnderPit", 495, 565, 0, YD, -700, ZB - 75, M_SOIL)
box("SoilPitBack", 495, 565, 60, YD, ZB - 75, ZF0, M_SOIL)
box("SoilBelowSlab", 55, 495, 0, YD, ZF0, ZB - 12, M_SOIL)
box("LawnBack", -2600, 2600, YD, 6000, -340, -334, M_LAWN)
# the house: footing, block wall, slab, ground floor, walls, roof
box("Footing", -30, 55, 0, YD, ZF0, ZF1, M_FOOT)
WALL = box("BlockWall", XW0, XW1, 0, YD, ZF1, 20, M_BWALL)
box("WallEnd", 600, 625, 0, YD, ZF1, 20, M_BWALL)
SLAB = box("Slab", XW1, 497, 0, YD, ZB - 12, ZB, M_SLAB)
box("SlabR", 563, 600, 0, YD, ZB - 12, ZB, M_SLAB)
box("SlabBack", 497, 563, 63, YD, ZB - 12, ZB, M_SLAB)
box("Floor1", XW0, 625, 0, YD, 20, 40, M_FLOOR)
for k in range(7): box(f"Joist{k}", 40 + 85 * k, 46 + 85 * k, 0, YD - 20, -5, 20, M_STUD)
box("HouseWallFront", XW0, 18, 0, YD, 40, 300, M_SIDING)
box("HouseWallBack", XW0, 625, YD - 20, YD, 40, 300, M_WALLIN)
box("HouseWallEnd", 607, 625, 0, YD, 40, 300, M_SIDING)
box("BWallBack", XW1, 600, YD - 20, YD, ZB, 20, M_BWALL)
box("Ceiling", XW0, 625, 0, YD, 300, 312, M_WALLIN)
prism("Roof", [(-60, 312), (685, 312), (312, 470)], 0, YD, M_ROOF)
# basement life: rug, boxes, a shelf (what the leak would ruin)
RUG = box("Rug", 120, 420, 40, 380, ZB, ZB + 1.2, M_RUG)
for k, (bx, bz, s) in enumerate(((60, ZB, 45), (60, ZB + 45, 38), (110, ZB, 40), (470, ZB, 50))):
    rbox(f"Box{k}", bx, bx + s, 120, 120 + s, bz, bz + s, 1.5, M_BOX)
# sump pit + pump in the basement corner (x 500-560)
open_box("SumpPit", 497, 563, 0, 63, ZB - 75, ZB, 3, M_PIT, open_=("front", "top"))
cyl("SumpPump", 14, 28, "Z", (530, 30, ZB - 58), M_PUMP, seg=24)
tube_full("SumpOut", [(530, 0, ZB - 44), (530, 0, ZB + 160), (560, 0, ZB + 200), (600, 0, ZB + 200)], 3.0, M_SOLID)
# cracks in the wall section face + water through them + puddle (the what-if)
CRK = []
for k, (zc, w_) in enumerate(((-120, 14), (-185, 18), (-225, 12))):
    bm = bmesh.new()
    pts = [(XW0 - 0.5, -0.6, zc + 6), (XW0 + 8, -0.6, zc + 1), (XW0 + 14, -0.6, zc + 4), (XW1 + 0.5, -0.6, zc - 2)]
    add_poly(bm, pts, 0.9, 6); CRK.append(mesh_obj(f"Crack{k}", bm, M_CRACK))
glow(B_CRACK, [(cue("every") - 0.1, 0.0), (cue("crack") - 0.1, 6.0), (cue("so") - 0.2, 6.0), (cue("so"), 0.0)])
for o in CRK: windows(o, [NODRAIN])
P_LEAKS = [Path([Vector((XW1 + 1, -2, zc)), Vector((XW1 + 18, -2, zc - 3)), Vector((XW1 + 30, -2, zc - 30)), Vector((XW1 + 34, -2, ZB + 2))]) for zc in (-122, -186, -226)]
for k, P in enumerate(P_LEAKS): beads(f"LeakB{k}", P, 6, 1.6, M_WB, [(cue("push") + 0.1, cue("so") - 0.1)], 45.0)
PUD = cyl("Puddle", 60, 0.8, "Z", (0, 0, 0), M_PUD, seg=40); PUD.location = (120, 40, ZB + 1.6)
bake_scale(PUD, lambda t: (max(0.01, ease((t - cue("push")) / 5.0)) if NODRAIN[0] <= t < NODRAIN[1] else 0.01,) * 2 + (1.0,))
# hydrostatic pressure arrows (soil side, longer with depth)
ARROWS = []
for k in range(6):
    z = -60 - 38 * k; L_ = 18 + 9 * k
    bm = bmesh.new(); add_arrow(bm, (-6 - L_, z), (1, 0), L_, 7.0, y=-1.5)
    a = mesh_obj(f"Arrow{k}", bm, M_ARROW); ARROWS.append(a)
    windows(a, [(cue("press") + 0.05 * k, cue("so") - 0.1)])
    bake_scale(a, lambda t, k=k: (1.0 + 0.10 * math.sin(2 * math.pi * 1.2 * t + k), 1.0, 1.0))
# wet front in the soil (ghost overlay, y = -0.6), grows down from the surface
box("WetFrontFar", -2600, -1300, -0.9, -0.6, -700, ground_z(-1300) - 6, M_WET)
for k in range(64):
    xa, xb = -1300 + 19.0 * k, min(XT0, -1300 + 19.0 * (k + 1))
    if xa >= XT0: break
    box(f"WetFront{k}", xa, xb + 0.5, -0.9, -0.6, -700, min(ground_z(xa), ground_z(xb)) - 6, M_WET)
def wet_depth(t):
    if NODRAIN[0] <= t < NODRAIN[1]: return 0.35 + 0.65 * ease((t - cue("rain")) / 3.5)
    if cue("water4") <= t < DUR: return min(1.0, 0.1 + 0.9 * ease((t - cue("water4")) / 2.6))
    return 0.0
# the wet front as a descending sheet: drive with a top-down mask (z threshold keyed)
nt = M_WET.node_tree; N_, L_ = nt.nodes, nt.links
geo = N_.new("ShaderNodeNewGeometry"); sep = N_.new("ShaderNodeSeparateXYZ"); L_.new(geo.outputs["Position"], sep.inputs[0])
thr = N_.new("ShaderNodeValue"); keyval(thr.outputs[0], [(t, v) for t, v in [(0.0, 0.0)] + [(TS[i], -15.0 - 330.0 * wet_depth(TS[i])) for i in range(0, len(TS), 6)]])
cmp_ = MATH(nt, "GREATER_THAN", sep.outputs["Z"], thr.outputs[0])
src_fac = F_WET
fac_v = N_.new("ShaderNodeValue"); keyval(fac_v.outputs[0], [(0.0, 0.0), (cue("rain") - 0.2, 0.0), (cue("rain") + 0.6, 0.4), (cue("so") - 0.3, 0.4), (cue("so"), 0.0),
               (cue("water4") - 0.2, 0.0), (cue("water4") + 0.8, 0.38), (cue("the12"), 0.38), (cue("the12") + 0.6, 0.0)])
L_.new(MATH(nt, "MULTIPLY", cmp_, fac_v.outputs[0]), src_fac)

# ================= the trench: dig, fabric, gravel bed, pipe, more gravel =================
XC, ZPC, RP = -45.0, -280.0, 8.0                                   # pipe centre, radius (bigger than real for reading)
ZBED0 = ZF0 - 2                                                   # bed bottom
# trench plug of soil (fills the trench before the dig, sinks out on "dig")
PLUG = box_at("TrenchSoil", XT0, XW0, 0, YD, ZBED0 - 8, 0 - 6, M_BACKF)
def plug_h(t):
    if t < NODRAIN[0]: return 0.0                                  # hook: finished drain
    if t < T_DIG: return 1.0                                       # what-if: plain soil against the wall
    return 1.0 - ease((t - T_DIG) / 1.4)
bake(PLUG, "scale", 2, [max(0.001, plug_h(t)) for t in TS])
# backfill on top of the finished drain (soil above the gravel)
ZGT = -150.0                                                      # top of the gravel
BACK = box_at("TrenchBackfill", XT0, XW0, 0, YD, ZGT, -6, M_BACKF)
bake(BACK, "scale", 2, [1.0 if (t < NODRAIN[0] or t >= cue("building") + 0.0) else 0.001 for t in TS])
LAWNT = box("TrenchLawn", XT0, XW0, 0, YD, -6, 0, M_LAWN)
windows(LAWNT, [(0, NODRAIN[0]), (cue("building"), DUR + 1)])
# filter fabric: U-shaped liner (bottom + two sides), wraps over the top at the end
FAB = []
for nm, x0, x1, z0, z1 in (("FabBot", XT0, XW0, ZBED0 - 1.2, ZBED0), ("FabL", XT0, XT0 + 1.2, ZBED0, ZGT + 2), ("FabR", XW0 - 1.2, XW0, ZBED0, ZGT + 2)):
    o = box_at(nm, x0, x1, 0, YD, z0, z1, M_FAB); FAB.append(o)
    bake(o, "scale", 2, [max(0.001, 1.0 if t < NODRAIN[0] else (built(t, T_FAB + 0.2, 0.8) if t >= T_FAB else 0.0)) for t in TS])
FTOP = box("FabTop", XT0, XW0, 0, YD, ZGT, ZGT + 1.2, M_FAB)
windows(FTOP, [(0, NODRAIN[0]), (cue("building"), DUR + 1)])
glow(B_FAB, [(cue("fabric") - 0.1, 0.0), (cue("fabric") + 0.2, 1.2), (cue("add") + 0.2, 0.0), (cue("fabric2") - 0.1, 0.0), (cue("fabric2") + 0.2, 1.2), (cue("the17") - 0.2, 0.0)])
# gravel bed (2 in = 5 cm under the pipe, drawn bigger: 10) + gravel over (grows up to ZGT)
BED = box_at("GravelBed", XT0 + 1.2, XW0 - 1.2, 0, YD, ZBED0, ZPC - RP, M_GRAV)
bake(BED, "scale", 2, [max(0.001, 1.0 if t < NODRAIN[0] else (built(t, T_BED, 0.8) if t >= T_BED else 0.0)) for t in TS])
OVER = box_at("GravelOver", XT0 + 1.2, XW0 - 1.2, RP + 2, YD, ZPC - RP, ZGT, M_GRAV)
bake(OVER, "scale", 2, [max(0.001, 1.0 if t < NODRAIN[0] else (built(t, cue("gravel2") - 0.4, 1.2) if t >= cue("gravel2") - 0.4 else 0.0)) for t in TS])
# stones on the section face (scatter on thin face plates that grow with the gravel)
STN = obj_from("StoneInst", sphere_mesh("StoneMe", 1.7, 1), M_STONE, loc=(0, 0, -2000))
STN2 = obj_from("StoneInst2", sphere_mesh("StoneMe2", 1.3, 1), M_STONE2, loc=(0, 0, -2000))
FACES = [("BedFace", BED, [(XT0 + 2, XW0 - 2, 0, ZPC - RP - ZBED0)]),
         ("OverFace", OVER, [(XT0 + 2, XC - RP - 3, 0, 2 * RP + 3), (XC + RP + 3, XW0 - 2, 0, 2 * RP + 3), (XT0 + 2, XW0 - 2, 2 * RP + 3, ZGT - (ZPC - RP))])]
for nm, src, rects in FACES:
    bm = bmesh.new()
    for x0, x1, z0, z1 in rects: add_box(bm, x0, x1, -0.4, 0.0, z0, z1)
    fo = mesh_obj(nm, bm, M_GRAV); fo.location.z = src.location.z
    fo.animation_data_create(); fo.animation_data.action = src.animation_data.action
    try: fo.animation_data.action_slot = src.animation_data.action_slot
    except Exception: pass
    fx.scatter(fo, STN, density=0.035, scale_min=0.6, scale_max=1.3, seed=11 if src is BED else 12)
    fx.scatter(fo, STN2, density=0.03, scale_min=0.6, scale_max=1.2, seed=21 if src is BED else 22)
# falling stones while the bed is poured (rigid)
STONES = []
random.seed(5)
for k in range(28):
    o = obj_from(f"Pour{k}", sphere_mesh(f"PourMe{k}", random.uniform(1.6, 2.4), 1), M_STONE if k % 2 else M_STONE2,
                 loc=(random.uniform(XT0 + 8, XW0 - 8), random.uniform(-3, 3), ZBED0 + 60 + 9 * k))
    STONES.append(o); windows_r(o, [(T_BED - 0.2, cue("lay") + 0.4)])
FLOORP = box("TrenchFloorCollider", XT0, XW0, -10, 30, ZBED0 - 2, ZBED0, M_GRAV); FLOORP.hide_render = True
fx.rigid(STONES, passive=[FLOORP], mass=0.05, friction=0.7, bounce=0.1)
for o in STONES:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_BED - 0.1))
        linearize(o)
    except Exception as e: print("[fx] stone kinematic key skipped", e)
# perforated pipe along the wall (runs along y, cut at y = 0), holes at about 5 and 7 o'clock
PIPEG = empty("PipeRoot", (XC, 0, ZPC))
bm = sweep_bm([Vector((0, 0, 0)), Vector((0, YD, -12))], [RP, RP], 36, cap=False); cut_front(bm, 0.0, fill=False)
po = mesh_obj("DrainPipeMesh", bm, M_PIPE, parent=PIPEG); solidify(po, 0.6)
for k in range(8):                                                 # hole rows (dark dots) on the visible half
    for a in (DEG(-60), DEG(-120)):
        h = cyl(f"Hole{k}_{a:.1f}", 1.1, 1.6, "Y", (0, 0, 0), M_PIPEIN, parent=PIPEG, seg=10)
        h.location = (RP * math.cos(a) * 1.02, 6 + 18 * k, RP * math.sin(a) * 1.02 - 12 * (6 + 18 * k) / YD)
        h.rotation_euler = (DEG(90), 0, a - DEG(90))
bake_loc(PIPEG, lambda t: (XC, 0, ZPC + (0.0 if t < NODRAIN[0] else drop(t, T_PIPE - 0.25, h=120.0, d=0.6))))
windows(PIPEG, [(0, NODRAIN[0]), (T_PIPE - 0.3, DUR + 1)])
glow(B_PIPE, [(cue("perforated") - 0.1, 0.0), (cue("perforated") + 0.2, 1.0), (cue("then") + 0.2, 0.0), (cue("holes") - 0.2, 0.0), (cue("holes"), 1.0), (cue("the12"), 0.0)])
# dimension brackets: 2 in under, 6 in over (cyan)
def bracket(name, z0, z1, x):
    bm = bmesh.new()
    for p0, p1 in (((x, -2, z0), (x, -2, z1)), ((x - 5, -2, z0), (x + 5, -2, z0)), ((x - 5, -2, z1), (x + 5, -2, z1))): add_seg(bm, p0, p1, 0.8, 6)
    return mesh_obj(name, bm, M_DIM)
DIM2 = bracket("Dim2in", ZBED0, ZPC - RP, XC + 22); windows(DIM2, [(cue("two") - 0.1, cue("now"))])
DIM6 = bracket("Dim6in", ZPC + RP, ZGT, XC + 22); windows(DIM6, [(cue("six") - 0.1, cue("now"))])
# rising water in the gravel (ghost), bottom-up, then into the pipe
RISE = box_at("RisingWater", XT0 + 1.5, XW0 - 1.5, -1.2, -0.9, ZBED0, ZGT - 8, M_RISE)
def rise_h(t):
    if t < NODRAIN[0]: return 0.45
    if cue("fills") <= t < cue("the15"): return 0.05 + 0.40 * ease((t - cue("fills")) / 2.0)
    return 0.0
bake(RISE, "scale", 2, [max(0.001, rise_h(t)) for t in TS])
keyval(F_RISE, [(0.0, 0.6), (NODRAIN[0], 0.0), (cue("fills") - 0.1, 0.0), (cue("fills") + 0.4, 0.6), (cue("the15") - 0.3, 0.6), (cue("the15"), 0.0)])
# water beads: soil -> gravel (slow in soil, fast in gravel) -> up into the pipe from below
def soil_path(x0):
    return Path([Vector((x0, -2.5, ground_z(x0) - 5)), Vector((x0 + 10, -2.5, -120)), Vector((XT0 + 6, -2.5, -170)), Vector((XT0 + 20, -2.5, -240)),
                 Vector((XC - 12, -2.5, ZBED0 + 6)), Vector((XC, -2.5, ZPC - RP - 2)), Vector((XC, -2.5, ZPC))])
for k, x0 in enumerate((-420, -330, -250, -180, -130)):
    beads(f"SoilB{k}", soil_path(x0), 7, 2.2, M_WB, FLOWS[:2] + [(cue("water4"), cue("the7"))], 30.0 + 6 * k)
# beads along the solid outlet pipe to daylight (in the section, y = 60 cut half pipe) + to the sump
OUT_PTS = [(XT0 + 4, 0, -283), (-150, 0, -286), (-600, 0, -300), (-1050, 0, -315), (-1200, 0, ground_z(-1200) + 4)]
for _o in (tube_full("Outlet", OUT_PTS, 5.0, M_SOLID),): windows(_o, [(0, NODRAIN[0]), (T_PIPE, DUR + 1)])
beads("OutB", Path([Vector((p[0], -6.5, p[2])) for p in OUT_PTS]), 22, 2.6, M_WB, [(0, cue("without")), (cue("the12"), cue("or") + 0.3)], 120.0)
SUMP_PTS = [(XW0 + 2, 0, ZF0 - 20), (200, 0, ZF0 - 24), (480, 0, ZF0 - 26), (512, 0, ZB - 60)]
for _o in (tube_full("ToSumpX", [(XT0 + 4, 0, -283), (XC, 0, ZF0 - 12), (XW0 + 2, 0, ZF0 - 20)], 4.0, M_SOLID), tube_full("ToSumpIn", SUMP_PTS, 4.0, M_SOLID)):
    windows(_o, [(0, NODRAIN[0]), (T_PIPE, DUR + 1)])
beads("SumpB", Path([Vector((XC, -5.5, ZF0 - 12)), Vector((XW0 + 2, -5.5, ZF0 - 20))] + [Vector((p[0], -5.5, p[2])) for p in SUMP_PTS[1:]]), 10, 2.4, M_WB, [(cue("or"), cue("the15"))], 110.0)
beads("PumpB", Path([Vector((530, -2, ZB - 40)), Vector((530, -2, ZB + 160)), Vector((600, -2, ZB + 200))]), 8, 2.4, M_WB, [(cue("pump") - 0.2, cue("the15"))], 90.0)
# daylight outlet: a round grate at the low spot + water spilling (particles)
cyl("OutletGrate", 7, 3, "X", (-1203, 60, ground_z(-1200) + 4), M_SOLID, seg=24)
OEM = cyl("OutletEmitter", 2.0, 1.0, "X", (-1206, 60, ground_z(-1200) + 3), M_WB, seg=8)
pm_out = fx.particles(OEM, "rain", F(cue("the12")), F(cue("the15")), count=300)
if pm_out:
    ps = pm_out.particle_system.settings; ps.normal_factor = 40; ps.lifetime = 14; ps.particle_size = 1.0; ps.instance_object.data.materials[0] = M_DRIP
# fabric close: fine soil grains stopped at the fabric, water beads pass through
FINE = []
for k in range(40):
    o = obj_from(f"Fine{k}", sphere_mesh(f"FineMe{k % 4}", 0.9, 1) if k < 4 else bpy.data.meshes[f"FineMe{k % 4}"], M_FINE)
    z = -200 + 2.2 * (k % 20); x0 = XT0 - 3 - 2.2 * (k // 20) - random.uniform(0, 1.5)
    bake_loc(o, lambda t, x0=x0, z=z: (x0 - 8 * (1 - ease((t - cue("keeps")) / 0.6)), -2.8, z + 0.8 * math.sin(3 * t + z)))
    windows(o, [(cue("fabric2") - 0.2, cue("the17"))]); FINE.append(o)
beads("FabB", Path([Vector((XT0 - 30, -2.8, -190)), Vector((XT0 + 20, -2.8, -195)), Vector((XT0 + 40, -2.8, -230))]), 6, 1.5, M_WB, [(cue("lets") - 0.2, cue("the17"))], 22.0)
# rain over the yard
RAINE = box("RainEmitter", -1300, 700, -400, 600, 700, 701, M_WB)
pm_rain = fx.particles(RAINE, "rain", 1, FRAMES, count=6000)
if pm_rain:
    ps = pm_rain.particle_system.settings; ps.instance_object.data.materials[0] = M_DRIP; ps.particle_size = 0.6; ps.lifetime = 30
def rain_on(t): return any(a <= t < b for a, b in RAIN)
RAINE.scale = (1, 1, 1)
# lawn tufts
gr = bmesh.new()
for k in range(5):
    a = k * 1.25; add_seg(gr, (0, 0, 0), (1.5 * math.cos(a), 1.5 * math.sin(a), 7), 0.3, seg=4)
GRASS = mesh_obj("GrassTuft", gr, M_GRASS); GRASS.location = (0, 0, -3000)
for k in range(0, 64, 6):
    o = bpy.data.objects.get(f"Lawn{k}")
    if o: fx.scatter(o, GRASS, density=0.01, scale_min=0.6, scale_max=1.4, seed=k)
# ================= (P) macro: a perforated pipe cut in half, holes down, water rising in from below =================
PX = 5000.0
studio("PStudio", PX, ztab=-60.0, w=420)
box("PGravelBed", PX - 120, PX + 120, 0, 120, -60, -34, M_GRAV)
bm = sweep_bm([Vector((PX - 90, 0, 0)), Vector((PX + 90, 0, 0))], [25, 25], 48, cap=False); cut_front(bm, 0.0, fill=False)
M_MPIPE = mat("MacroPipe", (0.07, 0.07, 0.08), rough=0.4)[0]
mp = mesh_obj("MacroPipe", bm, M_MPIPE); solidify(mp, 1.5)
M_MHOLE, B_MHOLE = emit_mat("MacroHole", (0.30, 0.92, 1.0), 0.0)
glow(B_MHOLE, [(cue("holes") - 0.2, 0.0), (cue("holes"), 4.0), (cue("the12"), 4.0)])
for k in range(6):
    hx = PX - 75 + 30 * k
    for ang in (DEG(150), ):                                        # 5 o'clock seen from the front half cut: the back-bottom row (y > 0)
        y_, z_ = 25 * math.sin(DEG(30)), -25 * math.cos(DEG(30))
        h = cyl(f"MHole{k}", 3.0, 4.0, "Y", (hx, y_, z_), M_MHOLE, seg=16); h.rotation_euler = (DEG(-30), 0, 0)
random.seed(9)
for k in range(70):
    sx, sy, sz = random.uniform(PX - 115, PX + 115), random.uniform(2, 110), random.uniform(-34, -10)
    if abs(sy) < 40 and sz > -30 and abs(sx - PX) < 95: sz = -33
    obj_from(f"MStone{k}", sphere_mesh(f"MStoneMe{k}", random.uniform(4, 7), 1), M_STONE if k % 2 else M_STONE2, loc=(sx, sy, sz))
MRISE = box_at("MacroWater", PX - 118, PX + 118, 26, 115, -60, -12, M_RISE)
MRISE2 = box_at("MacroWaterIn", PX - 89, PX + 89, 0.5, 22, -24, -16, M_RISE)
bake(MRISE2, "scale", 2, [max(0.001, ease((t - cue("holes")) / 1.0)) for t in TS])
bake(MRISE, "scale", 2, [max(0.001, 0.2 + 0.8 * ease((t - cue("thats") + 0.2) / 1.6)) for t in TS])
for k in range(6):
    hx = PX - 75 + 30 * k
    beads(f"MRiseB{k}", Path([Vector((hx, 14, -40)), Vector((hx, 13, -22)), Vector((hx, 10, -14)), Vector((hx + 20, 6, -12))]), 3, 2.2, M_WB, [(cue("thats") + 0.4, cue("the12"))], 14.0)
area("PKey", (PX - 160, -220, 160), 220, 1.6e5, (1.0, 0.95, 0.9), (PX, 0, -10))
area("PFill", (PX + 200, -160, 40), 180, 0.7e5, (0.75, 0.85, 1.0), (PX, 0, -10))

# ================= (K) an old book on a desk (1859) =================
studio("KStudio", KX, ztab=0.0, w=240)
BOOKR = empty("BookRoot", (KX, 0, 0))
for side in (-1, 1):
    hb = empty(f"BookHalf{side}", (0, 0, 0.6)); hb.parent = BOOKR; hb.matrix_parent_inverse = Matrix.Identity(4)
    c_ = rbox(f"BookCover{side}", 0 if side > 0 else -16, 16 if side > 0 else 0, -11, 11, 0, 0.6, 0.2, M_BOOK); c_.parent = hb; c_.matrix_parent_inverse = Matrix.Identity(4)
    p_ = rbox(f"BookPages{side}", 0.4 if side > 0 else -15.4, 15.4 if side > 0 else -0.4, -10.4, 10.4, 0.6, 2.4, 0.4, M_PAGE); p_.parent = hb; p_.matrix_parent_inverse = Matrix.Identity(4)
    hb.rotation_euler = (0, DEG(-6) * side, 0)
for k in range(3): rbox(f"OldBook{k}", -60 + 2 * k, -30 + 2 * k, 10 - k, 32 - k, 4.2 * k, 4.2 * k + 4.0, 0.5, M_BOOK if k != 1 else M_TABLE)
cyl("LampBase", 6, 2, "Z", (38, 22, 1), M_BOOK, seg=24)
lampg = obj_from("LampGlow", sphere_mesh("LampMe", 5, 2), emit_mat("LampLight", (1.0, 0.72, 0.38), 6.0)[0], loc=(38, 22, 14))
lampg.parent = BOOKR; lampg.matrix_parent_inverse = Matrix.Identity(4)
bpy.data.objects["LampBase"].parent = BOOKR; bpy.data.objects["LampBase"].matrix_parent_inverse = Matrix.Identity(4)
zrot(BOOKR, lambda t: DEG(-12) + DEG(5) * ease((t - cue("the17")) / 4.0))
EMITTERS = [OEM, RAINE]

# ================= world + lights =================
fx.hdri("forest", strength=0.5, show_background=False)
_nt = M_SKYD.node_tree; _b = bsdf_of(M_SKYD)
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _sep = _nt.nodes.new("ShaderNodeSeparateXYZ"); _nt.links.new(_tc.outputs["Object"], _sep.inputs[0])
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = -400; _mr.inputs[2].default_value = 2500; _nt.links.new(_sep.outputs["Z"], _mr.inputs[0])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.62, 0.66, 0.70, 1); _cr.color_ramp.elements[1].color = (0.30, 0.36, 0.46, 1)
_nt.links.new(_mr.outputs[0], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Emission Color"]); _b.inputs["Emission Strength"].default_value = 1.0
_b.inputs["Base Color"].default_value = (0, 0, 0, 1)
box("SkyBackdrop", -7000, 7000, 5900, 6000, -800, 6000, M_SKYD)
for k_ in range(6):
    hx = -2400 + 800 * k_ + random.uniform(-80, 80)
    box(f"NHouse{k_}", hx, hx + 380, 3200, 3500, -334, -80, M_SIDING); prism(f"NRoof{k_}", [(hx - 30, -80), (hx + 410, -80), (hx + 190, 40)], 3180, 3520, M_ROOF)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 2.0; sun_d.angle = DEG(6); sun_d.color = (0.92, 0.95, 1.0)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (DEG(50), DEG(20), DEG(-30))
area("YFill", (-300, -900, 200), 900, 5.0e6, (0.85, 0.90, 1.0), (-300, 0, -150))
area("TrenchKey", (-160, -260, -60), 220, 2.4e5, (1.0, 0.95, 0.88), (-45, 0, -230))
area("BaseKey", (300, -260, -120), 260, 2.6e5, (1.0, 0.95, 0.88), (300, 100, -200))
area("KKey", (KX - 80, -110, 100), 90, 3.0e4, (1.0, 0.85, 0.65), (KX, 0, 0))
area("KRim", (KX + 60, 90, 50), 60, 1.2e4, (1.0, 0.8, 0.55), (KX, 0, 0))
fx.glare(threshold=1.0, strength=0.3, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
TR = (-45, 0, -230)
SHOTS = [
    (0.0, (-120, -520, -60), (-60, 0, -190), 30),                                      # hook: the finished drain in the rain, water into the pipe
    (cue("without") - 0.01, (-110, -470, -70), (-50, 0, -190), 30),
    (cue("without"), (120, -650, -40), (60, 0, -150), 28, "cut"),                        # what-if: no drain, wall leaks into the basement
    (cue("that2") - 0.01, (110, -600, -50), (60, 0, -150), 28),
    (cue("that2"), (-40, -330, -150), (-10, 0, -170), 30, "cut"),                       # hydrostatic pressure arrows on the wall
    (cue("so") - 0.01, (-30, -300, -150), (-10, 0, -170), 30),
    (cue("so"), (-60, -380, -140), (-45, 0, -210), 30, "cut"),                          # the dig + layers
    (cue("building") - 0.01, (-50, -330, -180), (-45, 0, -230), 30),
    (cue("building"), (-20, -260, -225), (-40, 0, -235), 34, "cut"),                    # 2 in under, 6 in over
    (cue("now") - 0.01, (-24, -240, -225), (-40, 0, -235), 34),
    (cue("now"), (-300, -900, -60), (-260, 0, -170), 26, "cut"),                        # it rains: the wet front sinks
    (cue("because") - 0.01, (-280, -820, -80), (-240, 0, -180), 26),
    (cue("because"), (-110, -300, -180), (-80, 0, -200), 30, "cut"),                    # loose stone vs packed dirt
    (cue("the7") - 0.01, (-100, -280, -190), (-75, 0, -205), 30),
    (cue("the7"), (-60, -210, -250), (-45, 0, -262), 32, "cut"),                        # fills from the bottom up
    (cue("thats") - 0.01, (-52, -170, -265), (-45, 0, -272), 32),
    (cue("thats"), (PX + 170, -120, 35), (PX + 10, 10, -12), 32, "cut"),                      # holes down: water rises in from below
    (cue("the12") - 0.01, (PX + 150, -100, 28), (PX + 10, 10, -12), 34),
    (cue("the12"), (-560, -1250, -150), (-600, 0, -280), 26, "cut"),                     # outlet pipe downhill to daylight
    (cue("or") - 0.01, (-1000, -1000, -200), (-1060, 0, -320), 26),
    (cue("or"), (420, -420, -210), (450, 0, -260), 28, "cut"),                          # or a sump pit + pump
    (cue("the15") - 0.01, (440, -390, -200), (470, 0, -250), 28),
    (cue("the15"), (XT0 - 6, -95, -195), (XT0, 0, -200), 38, "cut"),                    # the fabric: water through, soil kept out
    (cue("the17") - 0.01, (XT0 - 4, -85, -197), (XT0, 0, -200), 38),
    (cue("the17"), (KX + 30, -85, 55), (KX - 4, 4, 4), 40, "cut"),                          # 1859: an old book on a desk
    (cue("does") - 0.01, (KX + 22, -72, 46), (KX - 4, 4, 4), 40),
    (cue("does"), (-150, -1400, 120), (-120, 0, -120), 24, "cut"),                      # CTA: house + yard + drain in the rain
    (DUR, (-150, -1600, 140), (-120, 0, -120), 24),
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
# rain particles only render while it rains (hide the instancer object outside RAIN)
if pm_rain:
    dot = pm_rain.particle_system.settings.instance_object
    windows(dot, RAIN)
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
else: fx.bake_rigid(max(1, F(T_BED) - 6), min(FRAMES, F(cue("lay") + 0.6)))
print("[fx] fluid not used: groundwater seeps through soil and gravel (a porous flow a liquid sim cannot show); wet-front shader + beads + rising ghost water show it; outlet spill = particles")

# ================= export =================
AP = {"pipe": (XC + 6, -2, ZPC + 2), "holes": (PX + 15, 12, -22), "fabric": (XT0 + 0.6, -2, -205), "gravel": (XC - 18, -2, -200), "bed": (XC + 15, -2, ZBED0 + 4),
      "wall": (XW0 + 12, -2, -120), "footing": (10, -2, (ZF0 + ZF1) / 2), "crack": (XW1 + 2, -2, -186), "basement": (250, -2, -180), "soil": (-300, -2, -150),
      "outlet": (-1195, -4, ground_z(-1200) + 8), "solidpipe": (-600, -6, -296), "sump": (515, -2, ZB - 30), "pump": (530, 16, ZB - 50), "trench": (XC, -2, -120),
      "book": (KX, 0, 5)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "rain": [[round(a, 3), round(min(b, DUR), 3)] for a, b in RAIN], "nodrain": [round(NODRAIN[0], 3), round(NODRAIN[1], 3)],
          "dig": round(T_DIG, 3), "fabric": round(T_FAB, 3), "bed": round(T_BED, 3), "pipe_land": round(T_PIPE + 0.35, 3), "over": round(cue("gravel2") - 0.4, 3),
          "flows": [[round(a, 3), round(b, 3)] for a, b in FLOWS]}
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
