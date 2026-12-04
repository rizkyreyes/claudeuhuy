# The pipe pulling gas from under your floor (3d-57): "Some houses have a pipe that pulls a radioactive gas out from under the floor."
# One house cross-section seen from the front (camera at -y, section plane y = 0, the house runs back to y = 600): basement on a concrete
# slab over a gravel layer, soil below, uranium-bearing rock deep down. Radon (red glowing beads + particles) drifts up from the rock, through
# the gravel and into the basement through a slab crack, the slab-wall joint and the gap around a pipe; warm air rises in the house (stack
# effect). The fix (active sub-slab depressurization): core hole through the slab (rigid core plug + pebbles), suction pit in the gravel, a PVC
# pipe (cut in half) up through the house to an inline fan in the attic, exhaust above the roof; the gravel goes low-pressure (cyan), the gas
# goes up the pipe instead of the cracks, cracks sealed (Mantaflow pour, laptop bake only), U-tube manometer uneven -> even when the fan stops.
# Illustrative, 1 unit = 1 cm. Generic parts, no brand, no text, no people.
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
# ================= materials (this episode) =================
WHITEHOT = (1.0, 0.92, 0.80)
RADON = (1.0, 0.30, 0.24)
def gradient_sky(name, bottom, mid, top):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); L.new(sep.outputs["Z"], cr.inputs[0])
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = (*bottom, 1)
    cr.color_ramp.elements[1].position = 0.55; cr.color_ramp.elements[1].color = (*top, 1)
    e = cr.color_ramp.elements.new(0.12); e.color = (*mid, 1)
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    L.new(cr.outputs["Color"], em.inputs["Color"]); L.new(em.outputs[0], out.inputs["Surface"])
    return m
M_SKY = gradient_sky("PaintedSky", (0.95, 0.52, 0.22), (0.55, 0.36, 0.42), (0.05, 0.08, 0.20))
M_SOIL, B_SOIL = concrete_mat("Soil", (0.36, 0.24, 0.14), 0.012)
M_SOILD, _ = concrete_mat("Topsoil", (0.20, 0.13, 0.08), 0.03)
M_ROCK, B_ROCK = concrete_mat("Rock", (0.22, 0.21, 0.22), 0.006)
M_SPECK, B_SPECK = mat("UraniumSpeck", (0.35, 0.30, 0.10), rough=0.3, metallic=0.6, emit_rgb=GOLD)
M_GRAVEL, B_GRAVEL = concrete_mat("Gravel", (0.40, 0.39, 0.37), 0.25)
B_GRAVEL.inputs["Emission Color"].default_value = (*CYAN, 1)
M_PEBBLE, B_PEBBLE = mat("Pebble", (0.58, 0.57, 0.54), rough=0.6, emit_rgb=CYAN)
M_CONC, _ = concrete_mat("Concrete", (0.66, 0.65, 0.62), 0.05)
M_SLAB, B_SLAB = concrete_mat("Slab", (0.72, 0.71, 0.68), 0.05)
M_CRACK, B_CRACK = mat("Crack", (0.03, 0.03, 0.03), rough=0.8, emit_rgb=RED)
M_JOINT, B_JOINT = mat("Joint", (0.03, 0.03, 0.03), rough=0.8, emit_rgb=RED)
M_GAP, B_GAP = mat("PipeGap", (0.03, 0.03, 0.03), rough=0.8, emit_rgb=RED)
M_SEAL, _ = mat("Sealant", (0.55, 0.56, 0.58), rough=0.35)
M_WOOD, _ = fluffy_mat("Joists", (0.70, 0.52, 0.32), 0.05)
M_FLOORW = tiles("Planks", (0.55, 0.38, 0.22), (0.50, 0.34, 0.20), 0.03, plane="XY")
M_WALLW, _ = mat("WallWarm", (0.86, 0.82, 0.74), rough=0.8)
M_SIDING, _ = lap_mat("Siding", (0.42, 0.50, 0.58), 0.09)
M_DRY, _ = mat("Ceiling", (0.92, 0.91, 0.88), rough=0.8)
M_INSUL, _ = fluffy_mat("Insulation", (0.95, 0.80, 0.55), 0.15)
M_ROOF, _ = fluffy_mat("Shingles", (0.16, 0.16, 0.18), 0.4)
M_ROOFDECK, _ = fluffy_mat("RoofDeck", (0.62, 0.46, 0.27), 0.3)
M_GRASS, _ = fluffy_mat("Grass", (0.16, 0.30, 0.10), 0.01)
M_TREE, _ = mat("TreeDark", (0.04, 0.09, 0.05), rough=0.9)
M_WIN, B_WIN = mat("WindowGlow", (0.2, 0.3, 0.4), rough=0.3, emit_rgb=(0.95, 0.72, 0.45)); B_WIN.inputs["Emission Strength"].default_value = 1.6
M_SOFA, _ = fluffy_mat("Sofa", (0.22, 0.35, 0.48), 1.5)
M_HEATER, _ = mat("Heater", (0.85, 0.86, 0.88), rough=0.35, metallic=0.2)
M_COPPER, _ = mat("Copper", (0.95, 0.52, 0.30), rough=0.25, metallic=0.9)
M_PVC, B_PVC = mat("PVC", (0.82, 0.83, 0.82), rough=0.35, emit_rgb=CYAN)
M_PVCIN, _ = mat("PVCInside", (0.55, 0.56, 0.57), rough=0.5)
M_FAN, B_FAN = mat("FanHousing", (0.86, 0.87, 0.88), rough=0.35, emit_rgb=CYAN)
M_FANRING, B_FANRING = emit_mat("FanRing", CYAN, 0.0)
M_BLADE, _ = mat("Blade", (0.15, 0.16, 0.18), rough=0.4)
M_RUBBER, _ = mat("Coupling", (0.05, 0.05, 0.06), rough=0.6)
M_METAL, _ = mat("Clamp", (0.80, 0.81, 0.83), rough=0.25, metallic=1.0)
M_PLATE, _ = mat("ManoPlate", (0.95, 0.95, 0.94), rough=0.4)
M_TICK, _ = mat("ManoTick", (0.05, 0.05, 0.06), rough=0.5)
M_GLASS, _ = mat("ManoTube", (0.85, 0.90, 0.95), rough=0.05, alpha=0.12)
M_LIQ, B_LIQ = mat("ManoLiquid", (0.95, 0.45, 0.03), rough=0.15, emit_rgb=(1.0, 0.55, 0.08)); B_LIQ.inputs["Emission Strength"].default_value = 3.0
M_KIT, B_KIT = mat("TestKit", (0.94, 0.94, 0.93), rough=0.4, emit_rgb=GOLD)
M_KITTOP, _ = mat("TestKitMesh", (0.20, 0.21, 0.22), rough=0.6, metallic=0.5)
M_BRAD, B_BRAD = emit_mat("BeadRadon", RADON, 8.0)
M_BRAD2, B_BRAD2 = emit_mat("BeadRadonOut", RADON, 8.0)
M_BWARM, B_BWARM = emit_mat("BeadWarm", GOLD, 6.0)
M_HAZE, EM_HAZE, MX_HAZE = ghost_mat("BasementHaze", RADON, 0.0)
M_LOWP, EM_LOWP, MX_LOWP = ghost_mat("LowPressure", CYAN, 0.0); EM_LOWP.inputs["Strength"].default_value = 3.0
M_CORE, _ = concrete_mat("CorePlug", (0.72, 0.71, 0.68), 0.05)

# ================= geometry =================
XW0, XW1 = -400.0, 400.0          # basement inside faces of the foundation walls
ZSLAB0, ZSLAB1 = -242.0, -228.0   # slab
ZGRAV = -275.0                    # bottom of the gravel layer
ZDECK0, ZDECK1 = 40.0, 62.0       # first floor deck
ZCEIL0, ZCEIL1 = 300.0, 315.0
YB = 600.0                        # back of the house
PX, PY = 200.0, 0.0               # the radon pipe (cut in half by the section plane)
ZFAN0, ZFAN1 = 330.0, 372.0; ZFANC = (ZFAN0 + ZFAN1) / 2
def roof_z(x): return 540.0 - 240.0 * abs(x) / 470.0          # roof top surface
ZROOF = roof_z(PX); ZEXH = ZROOF + 44.0
# soil (cut face at y = 0) around and under the basement, rock deep down
box("SoilUnder", -1600, 1600, 0, 1000, -560, ZGRAV, M_SOIL)
box("SoilL", -1600, -425, 0, 1000, ZGRAV, -45, M_SOIL)
box("SoilR", 425, 1600, 0, 1000, ZGRAV, -45, M_SOIL)
box("TopsoilL", -1600, -425, 0, 1000, -45, 0, M_SOILD)
box("TopsoilR", 425, 1600, 0, 1000, -45, 0, M_SOILD)
box("Rock", -1600, 1600, 0, 1000, -1400, -560, M_ROCK)
box("Grass", -4000, 4000, 0, 4000, 0, 1.0, M_GRASS)
GRASSCUT = box("GrassHole", -425, 425, 0, YB + 15, 0.0, 1.2, M_CONC); GRASSCUT.hide_render = True
boolean(bpy.data.objects["Grass"], GRASSCUT, "HouseHole")
box("Sky", -9000, 9000, 4500, 4510, -1500, 7000, M_SKY)
# uranium glints in the rock (Geometry Nodes scatter on the cut face)
SPECKI = obj_from("SpeckInst", sphere_mesh("SpeckMesh", 1.6, 1), M_SPECK)
SPECKF = box("SpeckFace", -1500, 1500, -0.4, -0.2, -1380, -575, M_ROCK)
fx.scatter(SPECKF, SPECKI, density=0.0009, scale_min=0.5, scale_max=1.8, seed=11)
# gravel layer + pebbles on its cut face (scatter), pit area handled separately
GRAV_SOLID = box("GravelSolid", XW0, XW1, 0, YB, ZGRAV, ZSLAB0, M_GRAVEL)
GRAV_PIT = box("GravelPit", XW0, XW1, 0, YB, ZGRAV, ZSLAB0, M_GRAVEL)
PITC = obj_from("PitCutter", sphere_mesh("PitCutMesh", 27.0, 3), None, (PX, 0, ZSLAB0 - 6)); PITC.hide_render = True; PITC.display_type = "WIRE"
boolean(GRAV_PIT, PITC, "Pit")
PEBI = obj_from("PebbleInst", sphere_mesh("PebbleMesh", 1.5, 1), M_PEBBLE); PEBI.scale = (1.0, 0.7, 0.75)
bm = bmesh.new(); add_box(bm, XW0, PX - 30, -0.5, -0.3, ZGRAV, ZSLAB0); add_box(bm, PX + 30, XW1, -0.5, -0.3, ZGRAV, ZSLAB0)
PEBF = mesh_obj("PebbleFace", bm, M_GRAVEL)
fx.scatter(PEBF, PEBI, density=0.10, scale_min=0.5, scale_max=1.5, seed=3)
PEBI2 = obj_from("PebbleInst2", sphere_mesh("PebbleMesh2", 1.5, 1), M_PEBBLE); PEBI2.scale = (1.0, 0.7, 0.75)
PEBF2 = box("PebbleFacePit", PX - 30, PX + 30, -0.5, -0.3, ZGRAV, ZSLAB0, M_GRAVEL)
fx.scatter(PEBF2, PEBI2, density=0.10, scale_min=0.5, scale_max=1.5, seed=4)
# foundation walls + footings + back wall
for nm, (x0, x1) in {"FoundL": (-425, XW0), "FoundR": (XW1, 425)}.items():
    box(nm, x0, x1, 0, YB + 15, ZGRAV, ZDECK0, M_CONC)
box("FootL", -445, -380, -0.3, YB + 15, ZGRAV - 25, ZGRAV, M_CONC); box("FootR", 380, 445, -0.3, YB + 15, ZGRAV - 25, ZGRAV, M_CONC)
box("BackFound", XW0, XW1, YB, YB + 15, ZGRAV, ZDECK0, M_CONC)
# slab: solid / with the core hole
SLAB_SOLID = box("SlabSolid", XW0 + 1.5, XW1, 0, YB, ZSLAB0, ZSLAB1, M_SLAB)
SLAB_HOLE = box("SlabHole", XW0 + 1.5, XW1, 0, YB, ZSLAB0, ZSLAB1, M_SLAB)
HOLEC = cyl("HoleCutter", 7.5, 40, "Z", (PX, 0, ZSLAB0 + 7), None); HOLEC.hide_render = True; HOLEC.display_type = "WIRE"
boolean(SLAB_HOLE, HOLEC, "Core")
# entry points: crack (x -150), second crack (x 90), slab-wall joint (x -400), gap around a water pipe (x -60)
CRACK1 = prism("Crack1", [(-151.4, ZSLAB0), (-149.2, ZSLAB0 + 4), (-151.0, ZSLAB0 + 9), (-149.0, ZSLAB1 + 0.15), (-151.6, ZSLAB1 + 0.15), (-153.0, ZSLAB0 + 9), (-151.2, ZSLAB0 + 4), (-153.4, ZSLAB0)], -0.2, 260, M_CRACK)
CRACK2 = prism("Crack2", [(89.0, ZSLAB0), (91.0, ZSLAB0 + 6), (89.6, ZSLAB1 + 0.15), (87.8, ZSLAB1 + 0.15), (89.2, ZSLAB0 + 6), (87.2, ZSLAB0)], -0.2, 180, M_CRACK)
JOINT = box("Joint", XW0, XW0 + 1.6, -0.2, YB, ZSLAB0, ZSLAB1 + 0.15, M_JOINT)
GAP = box("PipeGap", -64.5, -55.5, -0.2, 6.0, ZSLAB0, ZSLAB1 + 0.15, M_GAP)
WPIPE, _ = tube("WaterPipe", [(-60, 1.5, ZGRAV - 40), (-60, 1.5, -150), (-60, 1.5, -128), (-80, 1.5, -120), (-238, 40, -110)], 2.4, M_COPPER, seg=14)
# sealant (after "sealed")
SEALS = [box("Seal1", -154.5, -146.5, -0.25, 260, ZSLAB1 - 0.4, ZSLAB1 + 1.0, M_SEAL), box("Seal2", 86.0, 92.5, -0.25, 180, ZSLAB1 - 0.4, ZSLAB1 + 1.0, M_SEAL),
         box("SealJ", XW0, XW0 + 4.0, -0.25, YB, ZSLAB1 - 0.4, ZSLAB1 + 1.0, M_SEAL), box("SealG", -66.0, -54.0, -0.25, 7.0, ZSLAB1 - 0.4, ZSLAB1 + 1.0, M_SEAL)]
# first floor, ceiling, attic, walls, roof
box("Deck", -410, 410, 0, YB, ZDECK0, ZDECK1, M_WOOD)
box("FloorFinish", -410, 410, 0, YB, ZDECK1, ZDECK1 + 1.5, M_FLOORW)
box("Ceiling", -410, 410, 0, YB, ZCEIL0, ZCEIL1, M_DRY)
box("Insulation", -410, 410, 0, YB, ZCEIL1, ZCEIL1 + 28, M_INSUL)
for nm, (x0, x1) in {"WallL": (-425, -410), "WallR": (410, 425)}.items():
    box(nm, x0, x1, 0, YB + 15, ZDECK0, ZCEIL1, M_SIDING)
box("BackWallUp", -410, 410, YB - 10, YB, ZDECK1, ZCEIL0, M_WALLW)
box("BackWallBase", XW0, XW1, YB - 10, YB, ZSLAB1, ZDECK0, M_CONC)
box("WindowBack", -280, -150, YB - 10.5, YB - 10.2, 140, 250, M_WIN)
prism("Gable", [(-410, ZCEIL1), (0, roof_z(0) - 18), (410, ZCEIL1)], YB, YB + 15, M_ROOFDECK)
for sgn, nm in ((-1, "RoofL"), (1, "RoofR")):
    pts = [(sgn * 470, 300.0 - 18), (0, 540.0 - 18), (0, 540.0), (sgn * 470, 300.0)]
    if sgn > 0: pts = list(reversed(pts))
    prism(nm, pts, 0, YB + 30, M_ROOF)
# basement + living room props (generic, no brands)
full_cyl("WaterHeater", 28, -250, 120, ZSLAB1, -70, M_HEATER)
rbox("Sofa", -330, -170, 420, 560, ZDECK1 + 1.5, ZDECK1 + 80, 8, M_SOFA)
for k in range(8):                                                  # basement stairs at the back
    box(f"Step{k}", 230 + 18 * k, 300, 480, 580, ZSLAB1, ZSLAB1 + 33.5 * (8 - k), M_WOOD)
# far trees on the painted ground (scatter)
bm = bmesh.new(); add_cyl(bm, 90, 380, "Z", (0, 0, 190), 10, r2=0.0); TREEI = mesh_obj("TreeInst", bm, M_TREE)
TREEF = box("TreeStrip", -5000, 5000, 1800, 3600, 0.5, 1.0, M_GRASS)
fx.scatter(TREEF, TREEI, density=0.000010, scale_min=0.6, scale_max=1.5, seed=8)

# ================= the mitigation system =================
def build_window(t0, t1=None):
    return [(0, C["the2"] - 0.02), (t0, t1 or DUR)]
PIPE_LO = half_pipe("PipeLow", [Vector((0, 0, 0)), Vector((0, 0, ZFAN0 - ZGRAV - 8))], [5.5, 5.5], [M_PVC], seg=40)
PIPE_LO.location = (PX, PY, ZGRAV + 8); solidify(PIPE_LO, 0.7)
PIPE_HI = half_pipe("PipeHigh", [Vector((0, 0, 0)), Vector((0, 0, ZEXH - ZFAN1))], [5.5, 5.5], [M_PVC], seg=40)
PIPE_HI.location = (PX, PY, ZFAN1); solidify(PIPE_HI, 0.7)
T_PIPE0, T_PIPE1 = C["pipe2"] - 0.15, C["fan"] - 0.05
T_HI0, T_HI1 = C["attic"], C["outside"] + 0.4
bake_scale(PIPE_LO, lambda t: (1, 1, 1.0 if t < C["the2"] else max(0.001, ease((t - T_PIPE0) / (T_PIPE1 - T_PIPE0)))))
bake_scale(PIPE_HI, lambda t: (1, 1, 1.0 if t < C["the2"] else max(0.001, ease((t - T_HI0) / (T_HI1 - T_HI0)))))
windows(PIPE_LO, build_window(T_PIPE0)); windows(PIPE_HI, build_window(T_HI0))
FAN = [revolve("FanBody", [(r, z - ZFANC) for r, z in [(5.6, ZFAN0 - 8), (7.2, ZFAN0 - 8), (7.2, ZFAN0), (15.5, ZFAN0 + 6), (15.5, ZFAN1 - 6), (7.2, ZFAN1), (7.2, ZFAN1 + 8), (5.6, ZFAN1 + 8),
                                (5.6, ZFAN1 - 1.5), (14.0, ZFAN1 - 7), (14.0, ZFAN0 + 7), (5.6, ZFAN0 + 1.5)]], M_FAN, ang=HALF, loc=(PX, PY, ZFANC))]
FANRING = torus("FanRing", 15.7, 0.7, M_FANRING, (PX, PY, ZFANC))
IMP = empty("Impeller", (PX, PY, ZFANC))
for k in range(5):
    a = 2 * math.pi * k / 5
    bl = box(f"Blade{k}", 2.0, 12.6, -0.5, 0.5, -9.0, 9.0, M_BLADE); par(bl, IMP); bl.rotation_euler = (math.radians(25), 0, a)
hub = full_cyl("Hub", 3.0, 0, 0, -10, 10, M_BLADE); par(hub, IMP)
for zc in (ZFAN0 - 4, ZFAN1 + 4):
    FAN.append(revolve(f"Coupling{int(zc)}", [(5.8, zc - 5), (7.6, zc - 5), (7.6, zc + 5), (5.8, zc + 5)], M_RUBBER, ang=HALF, loc=(PX, PY, 0)))
FLASH = torus("Flashing", 9.5, 1.6, M_RUBBER, (PX, PY, ZROOF + 1.0))
CAP = revolve("RainCap", [(5.5, ZEXH - 1), (6.6, ZEXH - 1), (6.6, ZEXH + 1.5), (5.5, ZEXH + 1.5)], M_PVC, ang=HALF, loc=(PX, PY, 0))
T_FAN = C["fan"] - 0.05
for o in FAN + [FANRING, IMP]: windows(o, build_window(T_FAN))
windows(CAP, build_window(T_HI1 - 0.2))
bake_scale(FAN[0], lambda t: (pop(t, T_FAN),) * 3 if t >= C["the2"] else (1, 1, 1))
windows(FLASH, build_window(T_HI1 - 0.2))
# fan speed: running in the hook, off while hidden, spins up on "pulls", stops on "even", restarts on "the only"
def run_level(t):
    if t < C["the2"]: return 1.0
    if t < C["pulls3"] - 0.1: return 0.0
    if t < C["even"]: return ease((t - C["pulls3"] + 0.1) / 0.8)
    if t < C["the29"]: return 1.0 - ease((t - C["even"]) / 0.5)
    return ease((t - C["the29"]) / 0.6)
OMEGA = 34.0
ang = integ(lambda t: OMEGA * run_level(t))
bake(IMP, "rotation_euler", 2, ang)
glow(B_FANRING, [(0, 6.0), (C["the2"] - 0.05, 6.0), (C["the2"], 0.0), (C["pulls3"], 0.0), (C["pulls3"] + 0.6, 6.0), (C["even"], 6.0), (C["even"] + 0.5, 0.0),
                 (C["the29"], 0.0), (C["the29"] + 0.6, 6.0)])
# core hole: slab versions, rigid core plug, pebbles from the pit, dust
T_HOLE, T_PIT = C["hole"], C["pit"]
windows(SLAB_SOLID, [(C["the2"] - 0.02, T_HOLE)]); windows(SLAB_HOLE, [(0, C["the2"] - 0.02), (T_HOLE, DUR)])
windows(GRAV_SOLID, [(C["the2"] - 0.02, T_PIT)]); windows(GRAV_PIT, [(0, C["the2"] - 0.02), (T_PIT, DUR)])
windows(PEBF2, [(C["the2"] - 0.02, T_PIT)])
SLAB_COL = box("SlabCollider", 60, 380, -60, 80, ZSLAB0, ZSLAB1, None); SLAB_COL.hide_render = True; SLAB_COL.display_type = "WIRE"
CORE = cyl("CorePlug", 7.2, 14.0, "Z", (0, 0, 0), M_CORE, seg=24)
CORE0 = Vector((PX, -6.0, ZSLAB1 + 20.0))
CORE.location = CORE0
ROCKS = []
for k in range(7):
    o = obj_from(f"PitRock{k}", sphere_mesh(f"PitRockMesh{k}", 2.2 + 0.4 * (k % 3), 1), M_PEBBLE, (PX + 22 + 6 * (k % 4), -6.0 - 3 * (k % 2), ZSLAB1 + 14 + 6 * k)); ROCKS.append(o)
fx.rigid([CORE] + ROCKS, passive=[SLAB_COL], mass=0.5, friction=0.7, bounce=0.2)
windows_r(CORE, [(T_HOLE + 0.15, DUR)])
for o in ROCKS: windows_r(o, [(C["dug"], DUR)])
try:
    for o, t_rel in [(CORE, T_HOLE + 0.15)] + [(o, C["dug"]) for o in ROCKS]:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(t_rel) + 1)
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(t_rel) + 2)
    scene.rigidbody_world.substeps_per_frame = 20
except Exception as e: print("kinematic keys skipped", e)
EMITTERS = []
DUSTE = obj_from("HoleDust", sphere_mesh("HoleDustMesh", 6.0, 1), None, (PX, -4.0, ZSLAB1 + 1))
pm = fx.particles(DUSTE, "dust", F(T_HOLE), F(T_HOLE + 0.8), count=260)
if pm:
    ps = pm.particle_system.settings; ps.particle_size = 0.6; ps.normal_factor = 40.0; ps.lifetime = 40; ps.factor_random = 1.0; ps.effector_weights.gravity = 0.15
windows(DUSTE, [(T_HOLE - 0.05, T_HOLE + 2.3)]); EMITTERS.append(DUSTE)
# radon rising out of the rock (particles, red glow, slight lift)
RADE = box("RadonEmitter", -600, 600, -4.0, -1.0, -566, -560, None)
pm = fx.particles(RADE, "dust", F(C["you"] - 0.2), F(C["then"]), count=900)
if pm:
    ps = pm.particle_system.settings; ps.particle_size = 1.3; ps.normal_factor = 30.0; ps.lifetime = 90; ps.factor_random = 0.4; ps.effector_weights.gravity = -0.03
    try: ps.instance_object.data.materials[0] = M_BRAD
    except Exception as e: print("radon particle material skipped", e)
windows(RADE, [(C["you"] - 0.25, C["then"] + 0.1)]); EMITTERS.append(RADE)

# ================= manometer (U-tube) on the pipe =================
MX0, MZ0 = PX + 16.0, -150.0          # U bottom
MANO = []
MANO.append(box("ManoPlate", MX0 - 7.0, MX0 + 7.0, -0.9, -0.1, MZ0 - 4, MZ0 + 52, M_PLATE))
for k in range(11):
    w = 3.0 if k % 5 == 0 else 1.8
    MANO.append(box(f"ManoTick{k}", MX0 - w / 2, MX0 + w / 2, -1.05, -0.9, MZ0 + 14 + 3 * k - 0.2, MZ0 + 14 + 3 * k + 0.2, M_TICK))
TL, TR = MX0 - 3.2, MX0 + 3.2
for nm, x in (("ManoTubeL", TL), ("ManoTubeR", TR)):
    MANO.append(full_cyl(nm, 1.15, x, -2.3, MZ0, MZ0 + 48, M_GLASS))
MANO.append(tube("ManoTubeU", [(TL, -2.3, MZ0 + 0.5), (TL, -2.3, MZ0 - 2.2), (MX0, -2.3, MZ0 - 3.0), (TR, -2.3, MZ0 - 2.2), (TR, -2.3, MZ0 + 0.5)], 1.15, M_GLASS, seg=12)[0])
MANO.append(tube("ManoUliq", [(TL, -2.3, MZ0 + 0.5), (TL, -2.3, MZ0 - 2.2), (MX0, -2.3, MZ0 - 3.0), (TR, -2.3, MZ0 - 2.2), (TR, -2.3, MZ0 + 0.5)], 0.85, M_LIQ, seg=12)[0])
MANO.append(tube("ManoHose", [(TL, -2.3, MZ0 + 48), (TL, -2.3, MZ0 + 52), (PX + 7.5, -2.0, MZ0 + 54), (PX + 5.0, -1.0, MZ0 + 54)], 0.6, M_TICK, seg=10)[0])
LIQL = full_cyl("ManoLiqL", 0.85, TL, -2.3, MZ0, MZ0 + 1.0, M_LIQ); LIQR = full_cyl("ManoLiqR", 0.85, TR, -2.3, MZ0, MZ0 + 1.0, M_LIQ)
for o in (LIQL, LIQR): o.data.transform(Matrix.Translation((0, 0, -MZ0))); o.location = (o.location.x, o.location.y, MZ0)
LIQ0, DH = 24.0, 7.0                    # even level (cm above the U bottom), half the shift
def mano_u(t):
    if t < C["the2"]: return 1.0
    if t < C["even"]: return ease((t - C["uneven"] - 0.05) / 0.7)
    if t < C["the29"]: return 1.0 - ease((t - C["even"] - 0.1) / 0.6)
    return ease((t - C["the29"] - 0.1) / 0.6)
bake_scale(LIQL, lambda t: (1, 1, LIQ0 + DH * mano_u(t)))      # pipe side: pulled up by the suction
bake_scale(LIQR, lambda t: (1, 1, LIQ0 - DH * mano_u(t)))
T_MANO = C["on"] - 0.1
for o in MANO + [LIQL, LIQR]: windows(o, build_window(T_MANO))

# ================= test kit (generic charcoal canister) =================
KIT = [full_cyl("TestKit", 5.5, 60, 25, ZSLAB1 + 4, ZSLAB1 + 7.5, M_KIT), full_cyl("TestKitTop", 4.4, 60, 25, ZSLAB1 + 7.5, ZSLAB1 + 7.9, M_KITTOP)]
box("KitStand", 48, 72, 13, 37, ZSLAB1, ZSLAB1 + 4, M_WOOD)
glow(B_KIT, [(0, 0.0)] + pulse(C["test"] - 0.1, 1.2, hold=1.2))

# ================= gas paths (beads) =================
def fade_beads(name, pts, n, r, m_, wins, dist, f_in=0.05, f_out=0.12, smooth=True):
    path = Path(chaikin([Vector(p) for p in pts], 2) if smooth else [Vector(p) for p in pts])
    me = sphere_mesh(name, r); me.materials.append(m_); out = []
    gap = path.L / n
    for i in range(n):
        o = obj_from(f"{name}{i}", me)
        ss = [(i * gap + dist[k]) % path.L for k in range(FRAMES)]
        vals = [tuple(path.at(s)) for s in ss]
        for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
        sc = [max(0.001, min(1.0, (s / path.L) / f_in, (1.0 - s / path.L) / f_out)) for s in ss]
        for ax in range(3): bake(o, "scale", ax, sc)
        windows(o, wins); out.append(o)
    return out
Y = -2.0
IN_PATHS = {
    "RnCrack":  [(-260, Y, -760), (-235, Y, -560), (-200, Y, -360), (-165, Y, -268), (-151, Y, -250), (-151, Y, -226), (-140, 12, -180), (-165, 30, -120), (-135, 50, -55), (-155, 70, 10)],
    "RnCrack2": [(160, Y, -760), (130, Y, -520), (100, Y, -330), (90, Y, -262), (89, Y, -226), (100, 15, -170), (78, 40, -95), (100, 60, -15)],
    "RnJoint":  [(-560, Y, -740), (-500, Y, -480), (-440, Y, -310), (-405, Y, -262), (-400.8, Y, -245), (-400.8, Y, -226), (-385, 12, -180), (-360, 40, -100), (-372, 60, -20)],
    "RnGap":    [(-20, Y, -770), (-40, Y, -470), (-55, Y, -310), (-63, Y, -262), (-63, Y, -226), (-75, 15, -170), (-50, 40, -100), (-72, 60, -20)],
}
OUT_TAIL = [(PX, 1.8, ZGRAV + 12), (PX, 1.8, ZEXH - 2), (PX + 2, 0.0, ZEXH + 18), (PX + 22, -10, ZEXH + 75), (PX + 55, -20, ZEXH + 150)]
OUT_PATHS = {
    "RnOut1": [(-220, Y, -700), (-170, Y, -400), (-150, Y, -264), (0, Y, -262), (175, Y, -258)] + OUT_TAIL,
    "RnOut2": [(-560, Y, -650), (-440, Y, -330), (-395, Y, -262), (-200, Y, -266), (172, Y, -262)] + OUT_TAIL,
    "RnOut3": [(380, Y, -720), (300, Y, -420), (250, Y, -268), (226, Y, -258)] + OUT_TAIL,
    "RnOut4": [(40, Y, -760), (70, Y, -420), (95, Y, -266), (178, Y, -256)] + OUT_TAIL,
}
T_IN0 = C["the2"]
IN_WIN = [(T_IN0 - 0.02, C["instead"] + 0.2)]
d_in = integ(lambda t: 48.0)
for nm, pts in IN_PATHS.items(): fade_beads(nm, pts, 26, 2.6, M_BRAD, IN_WIN, d_in)
OUT_WIN = [(0, C["the2"] - 0.02), (C["pulls3"], DUR)]
d_out = integ(lambda t: 135.0 * max(0.0, run_level(t)))
for nm, pts in OUT_PATHS.items(): fade_beads(nm, pts, 30, 2.6, M_BRAD2, OUT_WIN, d_out, f_in=0.04, f_out=0.08)
# warm air rising in the house (stack effect)
WARM = {"WarmL": [(-260, -3, -215), (-240, -3, -90), (-265, -3, 60), (-240, -3, 200), (-255, -3, 296)],
        "WarmM": [(-20, -3, -215), (0, -3, -80), (-25, -3, 70), (5, -3, 210), (-10, -3, 296)],
        "WarmR": [(300, -3, -215), (320, -3, -70), (295, -3, 80), (318, -3, 220), (305, -3, 296)]}
WARM_WIN = [(C["warm"] - 0.1, C["so"])]
d_w = integ(lambda t: 70.0)
for nm, pts in WARM.items(): fade_beads(nm, pts, 14, 3.2, M_BWARM, WARM_WIN, d_w, f_in=0.08, f_out=0.15)

# ================= hazes + glows =================
HAZE = box("BasementHaze", XW0 + 2, XW1 - 2, 2, YB - 12, ZSLAB1 + 0.5, ZDECK0 - 0.5, M_HAZE)
ghost_keys(EM_HAZE, MX_HAZE, [(0, 0.0, RADON), (C["the2"], 0.0, RADON), (C["the2"] + 1.5, 0.025, RADON), (C["so"], 0.035, RADON), (C["the13"], 0.04, RADON),
                              (C["more"], 0.09, RADON), (C["that2"], 0.09, RADON), (C["percent"], 0.0, RADON)])
LOWP = box("LowPressureZone", XW0 + 1, XW1 - 1, -0.15, YB - 1, ZGRAV + 1, ZSLAB0 - 0.5, M_LOWP)
ghost_keys(EM_LOWP, MX_LOWP, [(0, 0.10, CYAN), (C["the2"] - 0.05, 0.10, CYAN), (C["the2"], 0.0, CYAN), (C["under2"], 0.0, CYAN), (C["under2"] + 0.5, 0.30, CYAN),
                              (C["the22"], 0.30, CYAN), (C["the22"] + 1.0, 0.10, CYAN), (C["even"], 0.10, CYAN), (C["even"] + 0.5, 0.0, CYAN), (C["the29"], 0.0, CYAN), (C["the29"] + 0.6, 0.10, CYAN)])
glow(B_SPECK, [(0, 0.6), (C["uranium"] - 0.1, 0.6), (C["uranium"] + 0.2, 6.0), (C["soil"] + 0.6, 6.0), (C["then"], 0.6)])
glow(B_CRACK, [(0, 0.0)] + pulse(C["cracks"] - 0.05, 6.0, hold=0.9) + pulse(C["cracks2"] - 0.05, 4.0, hold=0.5) + [(C["sealed"], 0.0)])
glow(B_JOINT, [(0, 0.0)] + pulse(C["joint"] - 0.05, 6.0, hold=0.8) + pulse(C["cracks2"] - 0.05, 4.0, hold=0.5) + [(C["sealed"], 0.0)])
glow(B_GAP, [(0, 0.0)] + pulse(C["pipes"] - 0.05, 6.0, hold=0.7) + pulse(C["cracks2"] - 0.05, 4.0, hold=0.5) + [(C["sealed"], 0.0)])
glow(B_PVC, [(0, 0.0)] + pulse(C["pipe2"] + 0.2, 0.8, hold=1.0))
glow(B_PEBBLE, [(0, 0.5), (C["the2"] - 0.05, 0.5), (C["the2"], 0.0)] + pulse(C["gravel"] - 0.1, 0.8, hold=0.8) + pulse(C["suction"] - 0.1, 1.0, hold=0.8) +
     [(C["under2"], 0.0), (C["under2"] + 0.5, 1.6), (C["the22"] + 1.0, 1.6), (C["the22"] + 1.8, 0.5), (C["even"], 0.5), (C["even"] + 0.5, 0.0), (C["the29"], 0.0), (C["the29"] + 0.6, 0.5)])
SEAL_T = C["sealed"] - 0.3
for o in SEALS: windows(o, build_window(SEAL_T))
# Mantaflow: sealant poured into the crack (one short shot, laptop bake only; cloud stills use the static sealant strip)
FL_DOM = box("SealDomain", -175, -125, 0, 40, ZSLAB0, ZSLAB1 + 30, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("SealInflow", sphere_mesh("SealInMesh", 1.6), None, (-150, 15, ZSLAB1 + 24)); FL_IN.display_type = "WIRE"
T_FL0, T_FL1 = C["the26"], C["sealed"] + 0.2
fx.fluid_domain(FL_DOM, FL_IN, eff=[SLAB_HOLE], res=64, start=F(T_FL0), end=F(T_FL1), cache_dir=os.path.join(HERE, "cache_fluid"))
FLUID_BAKE = "--bake-fluid" in ARGS
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try: FL_DOM.data.materials.append(M_SEAL); windows(FL_DOM, [(T_FL0, T_FL1 + 0.5)])
    except Exception as e: print("fluid material skipped", e)

# ================= lights + world =================
fx.hdri("sunset", strength=0.35, rotation_deg=200.0, show_background=False)      # light only: the bundled plate is never on screen
fx.glare(threshold=1.0, strength=0.35, size=6)
LS = float(arg("--light", "1.0"))
area("Key", (-700, -1700, 900), 900, 8.0e6 * LS, (1.0, 0.95, 0.88), (0, 0, -100))
area("Fill", (900, -1200, -200), 700, 2.5e6 * LS, (0.80, 0.88, 1.0), (0, 0, -250))
area("Basement", (0, -320, -40), 500, 7.0e5 * LS, (1.0, 0.95, 0.88), (0, 200, -228))
area("SoilFill", (0, -900, -700), 900, 3.0e6 * LS, (1.0, 0.92, 0.85), (0, 0, -600))
area("Living", (0, -260, 260), 500, 5.0e5 * LS, (1.0, 0.90, 0.75), (0, 300, 62))
area("Attic", (100, -220, 470), 300, 4.0e5 * LS, (1.0, 0.85, 0.65), (150, 200, 330))
area("ManoKey", (PX + 60, -160, -60), 60, 2.0e4 * LS, (1.0, 0.98, 0.95), (MX0, 0, -125))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 30000
WIDE = ((0, -1550, -60), (0, 0, -60), 30)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (PX - 70, -270, -195), (PX - 10, 0, -240), 30),                                    # hook: gas pulled into the suction pit...
    (C["floor"], (PX - 70, -380, ZEXH - 60), (PX, 0, ZEXH - 25), 30),                  # ... up the pipe, out above the roof
    (C["the2"], *WIDE, "cut"),                                                           # radon in the basement (no system)
    (C["you"] - 0.01, (0, -1300, -110), (0, 0, -110), 30),
    (C["you"], (-150, -460, -590), (-150, 0, -560), 34, "cut"),                         # uranium in the rock, gas drifts up
    (C["and2"], (-150, -460, -560), (-150, 0, -530), 34),
    (C["then"] - 0.01, (-150, -430, -330), (-150, 0, -300), 34),
    (C["then"], (0, -1600, -20), (0, 0, -20), 30, "cut"),                               # the house pulls it in (warm air rising)
    (C["leaves"], (0, -1450, -40), (0, 0, -40), 30),
    (C["the8"], (0, -1050, -140), (0, 0, -150), 30),
    (C["so"], (-150, -250, -175), (-150, 0, -232), 34, "cut"),                          # the crack
    (C["slab"] + 0.2, (-160, -235, -178), (-152, 0, -232), 34),
    (C["the11"] + 0.3, (-360, -240, -175), (-385, 0, -232), 34),                        # the joint
    (C["and3"], (-365, -240, -176), (-388, 0, -232), 34),
    (C["gaps"] + 0.3, (-80, -230, -175), (-62, 0, -230), 34),                           # gaps around pipes
    (C["the13"], (0, -1150, -110), (0, 0, -110), 30, "cut"),                            # EPA estimate, action level
    (C["the14"] - 0.01, (0, -950, -110), (0, 0, -110), 30),
    (C["the14"], (PX - 30, -210, -168), (PX, 0, -238), 34, "cut"),                      # hole through the slab
    (C["pit"], (PX - 25, -175, -205), (PX, 0, -252), 34),                               # the suction pit
    (C["a7"], (PX - 40, -330, -150), (PX, 0, -175), 32, "cut"),                         # the pipe rises...
    (C["fan"], (PX - 35, -250, ZFANC - 15), (PX, 0, ZFANC), 32),                        # ... to the fan in the attic
    (C["outside"] + 0.4, (PX - 45, -330, ZFANC + 20), (PX, 0, ZFANC + 35), 32),
    (C["the19"], (PX - 35, -120, ZFANC + 8), (PX, 0, ZFANC), 34, "cut"),                # the fan pulls nonstop
    (C["so2"], (60, -820, -190), (60, 0, -200), 30, "cut"),                             # low pressure under the slab
    (C["the22"], (90, -520, -230), (90, 0, -240), 30, "cut"),                           # the gas flows into the pipe...
    (C["leaves2"], (PX - 20, -520, ZEXH - 60), (PX, 0, ZEXH - 30), 30),                 # ... and leaves above the roof
    (C["the26"], (-150, -150, -172), (-150, 0, -229), 34, "cut"),                       # the cracks get sealed
    (C["that2"], *WIDE, "cut"),                                                          # up to 99 %
    (C["on"] - 0.01, (0, -1350, -80), (0, 0, -80), 30),
    (C["on"], (MX0 - 4, -88, -118), (MX0, 0, -124), 40, "cut"),                         # the U-tube manometer
    (C["the29"] - 0.01, (MX0 - 2, -74, -120), (MX0, 0, -124), 40),
    (C["the29"], (60, -95, -196), (60, 25, -224), 38, "cut"),                           # a test
    (C["have2"], (0, -1450, -40), (0, 0, -40), 30, "cut"),                              # CTA
    (DUR, (0, -1700, -20), (0, 0, -20), 30),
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
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("BeadRadon", "BeadRadonOut", "BeadWarm", "BasementHaze", "LowPressure", "FanRing"):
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
else: fx.bake_rigid(max(1, F(T_HOLE) - 5), min(FRAMES, F(C["the19"])))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
AP = {"pit": (PX, 0, ZSLAB0 - 10), "hole": (PX, -2, ZSLAB1), "pipe": (PX - 5.5, -1, -120), "pipehigh": (PX - 5.5, -1, 250), "fan": (PX - 15, -2, ZFANC),
      "exhaust": (PX, 0, ZEXH + 4), "roof": (PX, 0, ZROOF), "slab": (-250, -1, (ZSLAB0 + ZSLAB1) / 2), "gravel": (-250, -1, (ZGRAV + ZSLAB0) / 2),
      "soil": (-250, -1, -420), "rock": (-150, -1, -585), "crack": (-151, -1, ZSLAB1), "crack2": (89, -1, ZSLAB1), "joint": (XW0, -1, ZSLAB1),
      "pipegap": (-60, -1, ZSLAB1), "basement": (0, -1, -100), "house": (0, -1, 180), "attic": (0, -1, 400), "mano": (MX0, -1, MZ0 + 50),
      "manoL": (TL, -2.3, MZ0 + LIQ0 + DH), "manoR": (TR, -2.3, MZ0 + LIQ0 - DH), "testkit": (60, 25, ZSLAB1 + 8)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "inflow": RR(*IN_WIN[0]), "outflow": RR(C["pulls3"], DUR), "warm": RR(*WARM_WIN[0]),
          "uranium": round(C["uranium"], 3), "crack": round(C["cracks"], 3), "joint": round(C["joint"], 3), "gap": round(C["pipes"], 3),
          "hole": round(T_HOLE, 3), "core_land": round(T_HOLE + 0.6, 3), "pit": round(T_PIT, 3), "rocks": round(C["dug"], 3), "rocks_land": round(C["dug"] + 0.55, 3),
          "pipe_grow": RR(T_PIPE0, T_PIPE1), "pipe_high": RR(T_HI0, T_HI1), "fan_pop": round(T_FAN, 3), "fan_start": round(C["pulls3"], 3),
          "lowp": round(C["under2"], 3), "seal": RR(T_FL0, T_FL1), "mano_on": round(T_MANO, 3), "mano_shift": round(C["uneven"] + 0.05, 3),
          "fan_stop": round(C["even"], 3), "fan_restart": round(C["the29"], 3), "kit": round(C["test"], 3)}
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
