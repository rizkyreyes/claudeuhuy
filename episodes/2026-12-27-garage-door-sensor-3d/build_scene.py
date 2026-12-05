# Why your garage door stops and goes back up (3d-98): "Your garage door watches the floor with an invisible beam."
# A one-car garage seen from inside and from the side (left wall left out as the cutaway): a sectional door rolling in its tracks
# (4 panels following the vertical track, the radius and the ceiling track), the opener on the ceiling (rail, trolley, arm),
# the two safety eyes low on each side with the infrared beam drawn in cyan (red when broken). Events: a ball rolls through ->
# the door stops and goes back up; a car backs out under the closing door; a bucket in the beam -> the door won't start;
# a plank the beam can't see -> the door hits it and reverses (inherent force sensing); low sun into the receiver; a bumped
# eye; a door that touches the floor and bounces back up (down travel too short); the 2x4 test (rigid board drop).
# (M) macro: the motor unit opened: motor, worm, gear, logic board, a slotted speed disc + sensor, and a force gauge.
# Illustrative, generic, no brand, no text, no people. 1 unit = 1 cm.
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
# ================= garage-door-sensor-3d =================
# =====================================================================================================
EXT = fx.extensions()
DEG = math.radians
def colkeys(bsdf, keys):
    c_in = bsdf.inputs["Emission Color"]
    for t, rgb in keys: c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))
def seg_obj(name, p0, p1, r, m_):
    bm = bmesh.new(); add_seg(bm, p0, p1, r, 6); return mesh_obj(name, bm, m_)
def center_origin(o):
    c = sum((Vector(v.co) for v in o.data.vertices), Vector()) / len(o.data.vertices)
    o.data.transform(Matrix.Translation(-c)); o.location = o.location + c
def iv(t, wins): return any(a <= t < b for a, b in wins)
def lin_keys(keys):
    """piecewise-linear through (t, v); equal times = a hard step"""
    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t < t1: return v0 + (v1 - v0) * ((t - t0) / (t1 - t0)) if t1 > t0 else v1
        return keys[-1][1]
    return f
# ---------- materials ----------
M_FLOOR = mat("Concrete", (0.55, 0.54, 0.52), rough=0.8, noise=1.5)[0]
M_DRIVE = mat("Driveway", (0.62, 0.61, 0.58), rough=0.85, noise=1.2)[0]
M_LAWN = mat("Lawn", (0.16, 0.34, 0.10), rough=0.9, noise=1.5)[0]
M_ASPH = mat("Asphalt", (0.07, 0.07, 0.075), rough=0.85, noise=5.0)[0]
M_WALLIN = mat("Drywall", (0.84, 0.83, 0.80), rough=0.85)[0]
M_SIDING = mat("Siding", (0.78, 0.76, 0.70), rough=0.7)[0]
M_ROOF = mat("Roof", (0.20, 0.20, 0.22), rough=0.8, noise=3.0)[0]
M_TRIM = mat("Trim", (0.95, 0.95, 0.93), rough=0.45)[0]
M_PANEL, B_PANEL = mat("DoorPanel", (0.93, 0.93, 0.91), rough=0.35, emit_rgb=(0.30, 0.92, 1.0))
M_GROOVE = mat("DoorGroove", (0.70, 0.70, 0.69), rough=0.4)[0]
M_SEAL = mat("BottomSeal", (0.03, 0.03, 0.03), rough=0.6)[0]
M_TRACK = mat("Track", (0.72, 0.73, 0.75), rough=0.3, metallic=1.0)[0]
M_STEEL = mat("Steel", (0.60, 0.61, 0.63), rough=0.3, metallic=1.0)[0]
M_OPENER, B_OPENER = mat("OpenerHousing", (0.88, 0.88, 0.86), rough=0.4, emit_rgb=(0.98, 0.74, 0.27))
M_BULB = emit_mat("OpenerLight", (1.0, 0.86, 0.62), 4.0)[0]
M_SENS, B_SENS = mat("SensorHousing", (0.12, 0.12, 0.13), rough=0.45, emit_rgb=(0.98, 0.74, 0.27))
M_LENS = mat("Lens", (0.02, 0.02, 0.03), rough=0.05)[0]
M_LEDA = emit_mat("LedAmber", (1.0, 0.55, 0.08), 6.0)[0]
M_LEDG, B_LEDG = emit_mat("LedGreen", (0.25, 1.0, 0.35), 6.0)
M_BEAM, B_BEAM = emit_mat("Beam", (0.30, 0.92, 1.0), 5.0)
M_BEAD = emit_mat("BeamBead", (0.55, 1.0, 1.0), 8.0)[0]
M_SUNHIT, B_SUNHIT = emit_mat("SunGlare", (1.0, 0.80, 0.45), 0.0)
M_BALL = mat("Ball", (0.85, 0.12, 0.10), rough=0.4)[0]
M_BALL2 = mat("Ball2", (0.10, 0.35, 0.85), rough=0.4)[0]
M_CAR = mat("CarPaint", (0.20, 0.30, 0.42), rough=0.25, metallic=0.6)[0]
M_GLASS = mat("CarGlass", (0.04, 0.05, 0.06), rough=0.05)[0]
M_TIRE = mat("Tire", (0.03, 0.03, 0.03), rough=0.8)[0]
M_TAIL = emit_mat("TailLight", (1.0, 0.08, 0.05), 3.0)[0]
M_BUCKET = mat("Bucket", (0.95, 0.55, 0.10), rough=0.5)[0]
M_WOOD = mat("Lumber", (0.78, 0.62, 0.40), rough=0.7, noise=6.0)[0]
M_DIM, B_DIM = emit_mat("Dimension", (0.30, 0.92, 1.0), 3.0)
M_LIMIT = emit_mat("LimitLine", (1.0, 0.30, 0.24), 3.0)[0]
M_SHELF = mat("Shelf", (0.30, 0.31, 0.33), rough=0.5, metallic=0.6)[0]
M_BOX = mat("Cardboard", (0.62, 0.47, 0.30), rough=0.8)[0]
M_SKYD = new_mat("Sky")[0]
M_GRASS = mat("Grass", (0.18, 0.40, 0.10), rough=0.9)[0]
M_PEBBLE = mat("Pebble", (0.40, 0.38, 0.35), rough=0.8, noise=8.0)[0]
M_DUST = emit_mat("Dust", (1.0, 0.85, 0.6), 1.5)[0]
# macro
M_TABLE = mat("Table", (0.10, 0.10, 0.11), rough=0.45, noise=3.0)[0]
M_BACK = mat("Backdrop", (0.025, 0.03, 0.04), rough=0.85)[0]
M_MOTOR, B_MOTOR = mat("Motor", (0.25, 0.26, 0.28), rough=0.35, metallic=0.8, emit_rgb=(0.98, 0.74, 0.27))
M_COPPER = mat("Copper", (0.78, 0.45, 0.28), rough=0.3, metallic=1.0)[0]
M_GEAR, B_GEAR = mat("Gear", (0.92, 0.92, 0.90), rough=0.4, emit_rgb=(0.30, 0.92, 1.0))
M_PCB, B_PCB = mat("Board", (0.05, 0.35, 0.15), rough=0.4, emit_rgb=(0.30, 0.92, 1.0))
M_CHIP = mat("Chip", (0.03, 0.03, 0.03), rough=0.4)[0]
M_DISC, B_DISC = mat("SpeedDisc", (0.85, 0.85, 0.88), rough=0.3, metallic=0.8, emit_rgb=(0.30, 0.92, 1.0))
M_GAUGE, B_GAUGE = emit_mat("GaugeFill", (0.30, 0.92, 1.0), 4.0)
M_GFRAME = mat("GaugeFrame", (0.20, 0.20, 0.22), rough=0.4, metallic=0.5)[0]
M_PULSE = emit_mat("Pulse", (0.30, 0.92, 1.0), 6.0)[0]

# ---------- events ----------
T = C
DUR_ = DUR
T_BREAK, T_INSTEAD, T_LOOK, T_TWO, T_NO, T_ONE, T_THEIR, T_AS = T["break"], T["instead"], T["look"], T["two"], T["no"], T["one"], T["their"], T["as"]
T_MOMENT, T_BLOCKS, T_AND4, T_BUT, T_SO, T_FEELS, T_IF, T_HITS = T["moment"], T["blocks"], T["and4"], T["but"], T["so"], T["feels"], T["if"], T["hits"]
T_PAST, T_REV, T_FED, T_GLITCH, T_SUN, T_BUMP, T_AND5, T_FLOOR3 = T["past"], T["reversing"], T["federal"], T["glitches"], T["sun"], T["a6"], T["and5"], T["floor3"]
T_DOWN3, T_YOU, T_LAY, T_CLOSE2, T_TOUCH2, T_DOES2 = T["down3"], T["you"], T["lay"], T["close2"], T["touches2"], T["does2"]
H_OPEN, W_OPEN = 213.0, 274.0
PANEL_H = H_OPEN / 4
TRAVEL = H_OPEN + 12.0
YT, RT = 10.0, 38.0                     # door plane (track) y, track radius
Y_EYE, Z_EYE, X_EYE = 16.0, 13.0, 131.0
# blocked beam windows (ball, car, ball 2, bucket, sun, bumped eye)
T_BALL1 = T_BREAK - 0.65
T_CAR0, T_CAR1 = T_INSTEAD, T_LOOK - 0.1
T_BALL2 = T_BLOCKS - 1.25
T_BUCKET = T_AND4 - 0.25
BLOCK = [(T_BALL1 + 1.2, T_BALL1 + 1.95), (T_CAR0 + 0.47, T_CAR0 + 2.85), (T_BALL2 + 1.2, T_BALL2 + 1.95), (T_BUCKET + 0.2, T_BUT),
         (T_SUN, T_BUMP), (T["bumped"], T_AND5 - 0.1)]
T_B1, T_CB, T_B2 = BLOCK[0][0], BLOCK[1][0], BLOCK[2][0]
DOOR = lin_keys([(0, 0.66), (T_B1, 0.40), (T["goes"], 0.40), (T["goes"] + 1.1, 1.0), (T_INSTEAD, 1.0), (T_CB, 0.90), (T_CB + 0.35, 0.90), (T_CB + 1.1, 1.0),
                 (T_AS, 1.0), (T_B2, 0.52), (T["reverses"], 0.52), (T["reverses"] + 1.6, 1.0), (T_BUT + 0.1, 1.0), (T_HITS, 0.376), (T_REV, 0.376),
                 (T_REV + 1.8, 1.0), (T_FED + 0.1, 1.0), (T_GLITCH - 0.3, 0.0), (T_GLITCH, 0.0), (T_GLITCH, 1.0), (T_AND5 + 0.05, 1.0), (T_FLOOR3, 0.0),
                 (T_FLOOR3 + 0.1, 0.0), (T_FLOOR3 + 3.4, 1.0), (T_CLOSE2 - 0.25, 1.0), (T_TOUCH2, 0.018), (T_TOUCH2 + 0.25, 0.018), (T_TOUCH2 + 1.6, 1.0),
                 (T_DOES2 + 1.2, 1.0), (DUR, 0.55)])
DS = [DOOR(t) for t in TS]
VEL = [0.0] + [(DS[i] - DS[i - 1]) * FPS for i in range(1, len(DS))]
# ---------- track path (u = arc length from the floor) ----------
TRACK_PTS = [Vector((0, YT, 0)), Vector((0, YT, H_OPEN))] + \
    [Vector((0, YT + RT - RT * math.cos(a), H_OPEN + RT * math.sin(a))) for a in [math.pi / 2 * i / 10 for i in range(1, 11)]] + [Vector((0, YT + RT + 360, H_OPEN + RT))]
TRACK = Path(TRACK_PTS)
def panel_pose(i, s):
    u0 = i * PANEL_H + s * TRAVEL; a, b = TRACK.at(u0), TRACK.at(u0 + PANEL_H); c = (a + b) / 2; d = b - a
    return (0.0, c.y, c.z), -math.atan2(d.y, d.z)

# ================= the garage =================
box("Slab", -200, 200, 0, 620, -15, 0, M_FLOOR)
box("Driveway", -200, 200, -950, 0, -15, -1, M_DRIVE)
LAWNL = box("LawnL", -1400, -200, -950, 700, -15, -3, M_LAWN); LAWNR = box("LawnR", 200, 1400, -950, 700, -15, -3, M_LAWN)
box("Street", -1600, 1600, -1500, -950, -18, -8, M_ASPH)
box("LawnBack", -3000, 3000, 700, 6000, -15, -3, M_LAWN)
# front wall with the opening, right + back wall, ceiling; the left wall is the cutaway (hidden in the side shots)
box("FrontL", -330, -137, -2, 10 - 6, 0, 280, M_SIDING); box("FrontR", 137, 330, -2, 4, 0, 280, M_SIDING); box("Header", -137, 137, -2, 4, H_OPEN, 280, M_SIDING)
box("FrontInL", -200, -137, 4, 6, 0, 270, M_WALLIN); box("FrontInR", 137, 200, 4, 6, 0, 270, M_WALLIN); box("HeaderIn", -137, 137, 4, 6, H_OPEN, 270, M_WALLIN)
for nm, xa, xb, za, zb in (("TrimL", -147, -137, 0, H_OPEN + 10), ("TrimR", 137, 147, 0, H_OPEN + 10), ("TrimT", -147, 147, H_OPEN, H_OPEN + 10)):
    box(nm, xa, xb, -5, -2, za, zb, M_TRIM)
box("WallR", 200, 212, 0, 620, 0, 270, M_WALLIN)
box("WallBack", -212, 212, 620, 632, 0, 270, M_WALLIN)
box("Ceiling", -212, 212, 0, 632, 270, 280, M_WALLIN)
LWALL = box("WallL", -212, -200, 0, 620, 0, 270, M_WALLIN)
prism("Roof", [(-360, 280), (360, 280), (0, 420)], -40, 660, M_ROOF)
box("SideWallOutR", 330, 340, -2, 632, 0, 280, M_SIDING)
# shelves + boxes on the back wall (life)
for j in range(3):
    box(f"Shelf{j}", -160, 160, 570, 618, 40 + 60 * j, 43 + 60 * j, M_SHELF)
for j, (bx, bz) in enumerate(((-140, 43), (-60, 43), (40, 103), (100, 163), (-120, 163))):
    rbox(f"SBox{j}", bx, bx + 50, 575, 612, bz, bz + 38, 1.5, M_BOX)
box("WallButton", 196, 200, 70, 82, 132, 146, M_TRIM)
# tracks (vertical angle + radius + ceiling track) each side
for sx in (-1, 1):
    x = sx * (W_OPEN / 2 + 3)
    bm = bmesh.new()
    pts = [Vector((x, p.y + 2.5, p.z)) for p in TRACK_PTS]
    for a, b in zip(pts, pts[1:]): add_bar(bm, a, b, 3.0)
    mesh_obj(f"Track{sx}", bm, M_TRACK)
    box(f"TrackAngle{sx}", x - 1.5 + sx * 4, x + 1.5 + sx * 4, 4, 12, 0, H_OPEN + 4, M_TRACK)
    seg_obj(f"HangerA{sx}", (x, YT + RT + 300, H_OPEN + RT + 2), (x, YT + RT + 300, 270), 0.8, M_STEEL)
# ---- door panels ----
PANELS = []
for i in range(4):
    bm = bmesh.new(); add_box(bm, -W_OPEN / 2 + 1, W_OPEN / 2 - 1, -2.0, 2.0, -PANEL_H / 2 + 0.4, PANEL_H / 2 - 0.4)
    p = mesh_obj(f"Panel{i}", bm, M_PANEL)
    for k in range(4):                                                                   # raised-panel look: 4 recessed rectangles per section
        g = box(f"Panel{i}Inset{k}", -W_OPEN / 2 + 12 + k * 65, -W_OPEN / 2 + 72 + k * 65, -2.4, -1.9, -PANEL_H / 2 + 9, PANEL_H / 2 - 9, M_GROOVE); par(g, p)
    for sx in (-1, 1):
        r_ = cyl(f"Panel{i}Roller{sx}", 2.4, 4, "X", (sx * (W_OPEN / 2 + 1), 2.5, -PANEL_H / 2 + 6), M_STEEL, seg=12); par(r_, p)
    if i == 0: par(box("BottomSeal", -W_OPEN / 2 + 1, W_OPEN / 2 - 1, -2.4, 2.4, -PANEL_H / 2 - 0.6, -PANEL_H / 2 + 1.5, M_SEAL), p)
    vals = [panel_pose(i, s) for s in DS]
    for ax in range(3): bake(p, "location", ax, [v[0][ax] for v in vals])
    bake(p, "rotation_euler", 0, [v[1] for v in vals])
    PANELS.append(p)
glow(B_PANEL, pulse(T["hits"], 0.35, hold=1.0))
colkeys(B_PANEL, [(0, CYAN), (T["hits"] - 0.05, CYAN), (T["hits"], RED)])
# ---- opener: motor unit, rail, trolley, arm ----
MOT_Y = YT + RT + 330
OPN = rbox("OpenerUnit", -22, 22, MOT_Y - 4, MOT_Y + 46, 222, 248, 3, M_OPENER)
box("OpenerLens", -14, 14, MOT_Y + 4, MOT_Y + 30, 221, 222.5, M_BULB)
for sx in (-1, 1): seg_obj(f"OpenerHanger{sx}", (sx * 18, MOT_Y + 20, 248), (sx * 18, MOT_Y + 20, 270), 0.8, M_STEEL)
box("Rail", -2.5, 2.5, 14, MOT_Y, 252, 256, M_STEEL)
box("HeaderBracket", -6, 6, 4, 14, 248, 258, M_STEEL)
glow(B_OPENER, pulse(T["opener"], 1.4, hold=1.0) + pulse(T["motor2"], 1.4, hold=1.0)[1:])
TROL = rbox("Trolley", -4, 4, -6, 6, 246, 252, 1, M_STEEL)
def top_pt(s): return TRACK.at(3 * PANEL_H + s * TRAVEL + PANEL_H - 6)
bake_loc(TROL, lambda t: (0, max(14, top_pt(DOOR(t)).y + 22), 0))
ARMT = empty("ArmTarget")
bake_loc(ARMT, lambda t: tuple(top_pt(DOOR(t)) + Vector((0, -1.5, 0))))
bm = bmesh.new(); add_seg(bm, (0, 0, 0), (0, 1, 0), 1.3, 8); ARM = mesh_obj("Arm", bm, M_STEEL)
bake_loc(ARM, lambda t: (0, max(14, top_pt(DOOR(t)).y + 22), 248))
cst = ARM.constraints.new("STRETCH_TO"); cst.target = ARMT; cst.rest_length = 1.0; cst.volume = "NO_VOLUME"
# ---- safety eyes + beam ----
def eye(name, sx, led_m):
    g = empty(name + "Root", (sx * X_EYE, Y_EYE, Z_EYE))
    hb = rbox(name + "Housing", -4, 4, -3.5, 3.5, -4.5, 4.5, 1.2, M_SENS); par(hb, g)
    ln = cyl(name + "Lens", 2.2, 1.0, "X", (-sx * 4.3, 0, 0.5), M_LENS, seg=20); par(ln, g)
    ld = sphere_mesh(name + "LedMe", 0.8, 1); lo = obj_from(name + "Led", ld, led_m); lo.location = (-sx * 2.0, -3.6, 3.2); par(lo, g)
    br = box(name + "Bracket", -1, 1, -3, 3, -10, -4.5, M_STEEL); par(br, g)
    bb = box(name + "BracketArm", -sx * 1 + sx * 0, sx * 10, -2, 2, -10, -8, M_STEEL); par(bb, g)
    return g
SENDER = eye("Sender", -1, M_LEDA)
RECV = eye("Receiver", 1, M_LEDG)
glow(B_SENS, pulse(T["boxes"], 1.2, hold=1.2) + pulse(T["shines"], 1.0, hold=0.8)[1:])
bake_rot(RECV, lambda t: (0, 0, DEG(-20) * ease((t - T["bumped"]) / 0.15) * (1 - ease((t - T_AND5 + 0.2) / 0.2))))
BEAM = seg_obj("Beam", (-X_EYE + 4.5, Y_EYE, Z_EYE + 0.5), (X_EYE - 4.5, Y_EYE, Z_EYE + 0.5), 0.55, M_BEAM)
ck = [(0, CYAN)]; gk = [(0, 6.0)]; sk = [(0, 5.0)]
for a, b in BLOCK:
    ck += [(a - 0.02, CYAN), (a, RED), (b - 0.02, RED), (b, CYAN)]
    gk += [(a - 0.02, 6.0), (a, 0.0), (b - 0.02, 0.0), (b, 6.0)]
colkeys(B_BEAM, ck); glow(B_LEDG, gk)
glow(B_SUNHIT, [(0, 0.0), (T_SUN - 0.3, 0.0), (T_SUN + 0.2, 30.0), (T_BUMP - 0.2, 30.0), (T_BUMP, 0.0)])
SUNG = sphere_mesh("SunGlareMe", 3.5, 2); SG = obj_from("SunGlare", SUNG, M_SUNHIT); SG.location = (X_EYE - 4.6, Y_EYE, Z_EYE + 0.5)
windows(SG, [(T_SUN - 0.3, T_BUMP)])
beads("BeamB", Path([Vector((-X_EYE + 5, Y_EYE, Z_EYE + 0.5)), Vector((X_EYE - 5, Y_EYE, Z_EYE + 0.5))]), 10, 0.9, M_BEAD,
      [(a, b) for a, b in wins_of(lambda t: not iv(t, BLOCK))], 260.0)
# 6-inch ruler next to the sender
RUL = seg_obj("Ruler6", (-X_EYE - 9, Y_EYE - 6, 0.2), (-X_EYE - 9, Y_EYE - 6, 15.2), 0.6, M_DIM)
for z_ in (0.4, 15.2): seg_obj(f"RulerTick{int(z_)}", (-X_EYE - 13, Y_EYE - 6, z_), (-X_EYE - 5, Y_EYE - 6, z_), 0.45, M_DIM)
for o in [RUL, bpy.data.objects["RulerTick0"], bpy.data.objects["RulerTick15"]]: windows(o, [(T_NO - 0.1, T_ONE)])
# ---- things that cross the beam ----
def ball(name, t0, m_, r=11.0):
    me = sphere_mesh(name + "Me", r, 3); o = obj_from(name, me, m_)
    def loc(t):
        p = clamp(t - t0, 0.0, 2.3) / 2.3; return (-230 + 460 * p, -150 + 310 * p, r)
    bake_loc(o, loc); bake_rot(o, lambda t: (DEG(-560) * clamp(t - t0, 0, 2.3) / 2.3, DEG(560) * clamp(t - t0, 0, 2.3) / 2.3, 0))
    windows(o, [(t0 - 0.05, t0 + 2.4)]); return o
def clamp(v, a, b): return max(a, min(b, v))
ball("Ball1", T_BALL1, M_BALL); ball("Ball2", T_BALL2, M_BALL2)
CAR = empty("CarRoot")
for nm, a in (("CarBody", (-88, 88, -225, 225, 22, 95)), ("CarCabin", (-80, 80, -120, 110, 95, 145))):
    rbox(nm, *a, 12 if nm == "CarBody" else 18, M_CAR).parent = CAR
par(rbox("CarRearGlass", -72, 72, -128, -110, 100, 140, 4, M_GLASS), CAR); par(rbox("CarFrontGlass", -72, 72, 100, 118, 100, 140, 4, M_GLASS), CAR)
for sx in (-1, 1):
    par(rbox(f"CarSideGlass{sx}", sx * 80.5 - 1, sx * 80.5 + 1, -110, 100, 102, 138, 0.5, M_GLASS), CAR)
    par(box(f"CarTail{sx}", sx * 70 - 12, sx * 70 + 12, -226.5, -224, 70, 82, M_TAIL), CAR)
    for yy in (-150, 145): par(cyl(f"CarWheel{sx}{yy}", 32, 22, "X", (sx * 80, yy, 32), M_TIRE, seg=24), CAR)
bake_loc(CAR, lambda t: (0, 330 - 190 * clamp(t - T_CAR0, 0, 3.6), 0))
windows(CAR, [(T_CAR0 - 0.05, T_CAR1)])
BUCK = lathe("Bucket", [(0.1, 0), (13, 0), (15, 36), (14, 36), (12, 1.5), (0.1, 1.5)], M_BUCKET, ang=2 * math.pi, seg=32)
bake_loc(BUCK, lambda t: (40, Y_EYE, 30 * (1 - ease((t - T_BUCKET) / 0.3))))
windows(BUCK, [(T_BUCKET - 0.05, T_BUT)])
# plank on two sawhorses outside, its end in the door's path above the beam
PLK = empty("PlankRoot")
par(box("Plank", 30, 50, -190, YT + 3, 78, 82, M_WOOD), PLK)
for j, yy in enumerate((-160, -95)):
    par(box(f"HorseTop{j}", 10, 70, yy - 4, yy + 4, 70, 78, M_WOOD), PLK)
    for sx in (-1, 1):
        for dy in (-1, 1): par(seg_obj(f"HorseLeg{j}{sx}{dy}", (40 + sx * 26, yy, 72), (40 + sx * 34, yy + dy * 14, 0), 2.0, M_WOOD), PLK)
windows(PLK, [(T_BUT, T_FED)])
# down-travel limit marker (too short) + 2x4 board (rigid drop)
LIM = seg_obj("LimitMark", (-W_OPEN / 2 - 8, YT - 7, 1.5), (W_OPEN / 2 + 8, YT - 7, 1.5), 0.8, M_LIMIT); windows(LIM, [(T_DOWN3 - 0.1, T_YOU)])
BOARD = rbox("Board2x4", -45, 45, -4.45, 4.45, -1.9, 1.9, 0.4, M_WOOD); BOARD.location = (0, YT, 45); BOARD.rotation_euler = (0.05, 0.08, 0.1)
windows_r(BOARD, [(T_LAY - 0.1, T_DOES2 + 0.5)])
FCOL = box("FloorCollider", -150, 150, -60, 80, -10, 0, M_FLOOR); FCOL.hide_render = True; center_origin(FCOL)
fx.rigid([BOARD], passive=[FCOL], mass=2.0, friction=0.8, bounce=0.15)
try:
    scene.rigidbody_world.substeps_per_frame = 20
    FCOL.rigid_body.collision_shape = "BOX"; BOARD.rigid_body.collision_shape = "BOX"
    BOARD.rigid_body.kinematic = True; BOARD.keyframe_insert("rigid_body.kinematic", frame=1)
    BOARD.rigid_body.kinematic = False; BOARD.keyframe_insert("rigid_body.kinematic", frame=F(T_LAY))
    linearize(BOARD)
except Exception as e: print("[fx] board rigid tweak skipped", e)
# the left wall is the cutaway in the side shots
SIDE = [(T_AS, T_AND4), (T["seconds"] - 0.25, T_FED)]
windows(LWALL, [(0, SIDE[0][0]), (SIDE[0][1], SIDE[1][0]), (SIDE[1][1], DUR + 1)])
# ================= (M) the motor unit opened (studio) =================
MX = 5000.0
box("MTable", MX - 200, MX + 200, -150, 150, -33, -30, M_TABLE)
box("MBack", MX - 260, MX + 260, 140, 144, -33, 300, M_BACK)
open_box("MHousing", MX - 42, MX + 42, -2, 34, -30, 22, 1.2, M_OPENER, open_=("front",))
MOTOR = cyl("MMotor", 9, 26, "X", (MX - 18, 12, -6), M_MOTOR, seg=32)
cyl("MMotorWinding", 7.5, 18, "X", (MX - 18, 3.2, -6), M_COPPER, seg=24)
SHAFT_Y = 12.0
WORM = empty("MWormRoot", (MX + 4, SHAFT_Y, -6))
bm = bmesh.new()
for k in range(14):
    a = k * 0.9; add_seg(bm, (-9 + 1.3 * k, 3.2 * math.cos(a), 3.2 * math.sin(a)), (-9 + 1.3 * (k + 1), 3.2 * math.cos(a + 0.9), 3.2 * math.sin(a + 0.9)), 0.9, 8)
add_seg(bm, (-14, 0, 0), (12, 0, 0), 2.0, 12); par(mesh_obj("MWorm", bm, M_STEEL), WORM)
GEAR = empty("MGearRoot", (MX + 4, SHAFT_Y, 13.5))
bm = bmesh.new(); add_cyl(bm, 14, 3, "Y", (0, 0, 0), 48)
for k in range(32):
    a = 2 * math.pi * k / 32; c = Vector((15.0 * math.cos(a), 0, 15.0 * math.sin(a)))
    vs = add_box(bm, -1.0, 1.0, -1.5, 1.5, -1.4, 1.4); bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(-a + math.pi / 2, 3, "Y")); bmesh.ops.translate(bm, verts=vs, vec=c)
par(mesh_obj("MGear", bm, M_GEAR), GEAR)
for k in range(6): par(seg_obj(f"MGearSpoke{k}", (0, -1.8, 0), (10 * math.cos(k * math.pi / 3), -1.8, 10 * math.sin(k * math.pi / 3)), 1.0, M_STEEL), GEAR)
DISC = empty("MDiscRoot", (MX - 33, SHAFT_Y, -6))
bm = bmesh.new(); add_cyl(bm, 7, 0.8, "X", (0, 0, 0), 40)
DM = mesh_obj("MDisc", bm, M_DISC); par(DM, DISC)
for k in range(12):
    a = 2 * math.pi * k / 12; par(box(f"MDiscSlot{k}", -0.6, 0.6, 5.3 * math.cos(a) - 0.6, 5.3 * math.cos(a) + 0.6, 5.3 * math.sin(a) - 0.6, 5.3 * math.sin(a) + 0.6, M_CHIP), DISC)
rbox("MFork", MX - 36, MX - 30, SHAFT_Y - 3, SHAFT_Y + 3, -16, -12, 0.5, M_CHIP)
box("MForkLed", MX - 34, MX - 32, SHAFT_Y - 3.5, SHAFT_Y - 3, -13.5, -12.5, M_LEDA)
PCB = box("MBoard", MX + 18, MX + 40, 30, 32, -26, 18, M_PCB)
for k, (cx, cz, w, h) in enumerate(((26, 8, 8, 6), (34, -4, 5, 5), (24, -14, 6, 4), (35, 12, 3, 8))):
    box(f"MChip{k}", MX + cx - w / 2, MX + cx + w / 2, 28.5, 30, cz - h / 2, cz + h / 2, M_CHIP)
glow(B_MOTOR, pulse(T["motor2"], 1.2, hold=0.8))
glow(B_PCB, pulse(T["feels"], 0.25, hold=2.0))
glow(B_DISC, pulse(T["feels"], 0.8, hold=1.5))
ANG = integ(lambda t: VEL[min(FRAMES - 1, int(round(t * FPS)))])
bake(GEAR, "rotation_euler", 1, [-28.0 * a for a in ANG])
bake(WORM, "rotation_euler", 0, [400.0 * a for a in ANG])
bake(DISC, "rotation_euler", 0, [400.0 * a for a in ANG])
MOVING = lambda t: abs(VEL[min(FRAMES - 1, int(round(t * FPS)))]) > 0.01
STALL = (T_HITS, T_REV)
def force(t):
    if STALL[0] <= t < STALL[1]: return 0.45 + 0.55 * ease((t - STALL[0]) / 0.9)
    if MOVING(t): return 0.42 + 0.03 * math.sin(2 * math.pi * 3 * t)
    return 0.10
# gauge (outside the housing, to the right)
box("MGaugeFrameB", MX + 50, MX + 62, 2, 4, -30, 24, M_GFRAME)
for zz in (-30, 23): box(f"MGaugeCap{zz}", MX + 50, MX + 62, 0, 4, zz, zz + 1.5, M_GFRAME)

bm = bmesh.new(); add_box(bm, MX + 52, MX + 60, 0.5, 2.0, 0, 51); GF = mesh_obj("MGaugeFill", bm, M_GAUGE); GF.location.z = -28.5 - 0

bake(GF, "scale", 2, [max(0.02, force(t)) for t in TS])
for k in range(5): box(f"MGaugeTick{k}", MX + 61, MX + 64, 0.5, 2, -28.5 + 51 * (k + 1) / 5 - 0.4, -28.5 + 51 * (k + 1) / 5 + 0.4, M_GFRAME)
colkeys(B_GAUGE, [(0, CYAN), (STALL[0] + 0.3, CYAN), (STALL[0] + 0.7, RED), (STALL[1] + 0.2, RED), (STALL[1] + 0.5, CYAN)])
beads("MPulse", Path([Vector((MX - 33, SHAFT_Y - 3.6, -14)), Vector((MX - 10, SHAFT_Y - 3.6, -22)), Vector((MX + 20, 29, -22)), Vector((MX + 26, 29, 8))]), 8, 0.8, M_PULSE,
      [(a, b) for a, b in wins_of(MOVING)], 60.0)
area("MKey", (MX - 120, -200, 120), 200, 1.2e5, (1.0, 0.95, 0.9), (MX, 10, -5))
area("MRim", (MX + 150, 60, 80), 150, 0.7e5, (0.75, 0.85, 1.0), (MX, 10, -5))
# ================= particles =================
def disc_emitter(name, r, loc):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=r)
    o = mesh_obj(name, bm, M_DUST); o.location = loc; return o
SUNE = box("SunDustEmitter", X_EYE - 80, X_EYE + 10, -120, 30, 5, 60, M_DUST)
pm_sun = fx.particles(SUNE, "dust", F(T_SUN - 0.4), F(T_BUMP), count=500)
particle_mat(pm_sun, M_DUST, 0.35, 1, 60, -0.01)
FLE = disc_emitter("FloorPuffEmitter", 60, (0, YT - 4, 0.5))
pm_fl = fx.particles(FLE, "dust", F(T_FLOOR3 - 0.05), F(T_FLOOR3 + 0.3), count=260)
particle_mat(pm_fl, M_DUST, 0.5, 25, 30, 0.05)
BDE = disc_emitter("BoardPuffEmitter", 40, (0, YT, 0.5))
pm_bd = fx.particles(BDE, "dust", F(T_LAY + 0.25), F(T_LAY + 0.55), count=160)
particle_mat(pm_bd, M_DUST, 0.45, 20, 30, 0.05)
for pm, wins in ((pm_sun, [(T_SUN - 0.4, T_BUMP + 0.5)]), (pm_fl, [(T_FLOOR3 - 0.05, T_FLOOR3 + 1.6)]), (pm_bd, [(T_LAY + 0.2, T_LAY + 1.8)])):
    if pm: windows(pm.particle_system.settings.instance_object, wins)
EMITTERS = [SUNE, FLE, BDE]
# grass tufts on the lawns, pebbles at the driveway edges (scatter)
gr = bmesh.new()
for j in range(5):
    a = j * 1.25; add_seg(gr, (0, 0, 0), (1.5 * math.cos(a), 1.5 * math.sin(a), 7), 0.3, seg=4)
GRASS = mesh_obj("GrassTuft", gr, M_GRASS); GRASS.location = (0, 0, -3000)
PEB = obj_from("PebbleInst", sphere_mesh("PebbleMe", 1.0, 1), M_PEBBLE, loc=(0, 0, -3000))
fx.scatter(LAWNL, GRASS, density=0.004, scale_min=0.6, scale_max=1.4, seed=3)
fx.scatter(LAWNR, GRASS, density=0.004, scale_min=0.6, scale_max=1.4, seed=4)
fx.scatter(bpy.data.objects["Driveway"], PEB, density=0.0006, scale_min=0.4, scale_max=1.0, seed=5)
# ================= world + lights =================
fx.hdri("sunset", strength=0.5, show_background=False)
_nt = M_SKYD.node_tree; _b = bsdf_of(M_SKYD)
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _sep = _nt.nodes.new("ShaderNodeSeparateXYZ"); _nt.links.new(_tc.outputs["Object"], _sep.inputs[0])
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = -100; _mr.inputs[2].default_value = 2600; _nt.links.new(_sep.outputs["Z"], _mr.inputs[0])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.98, 0.78, 0.55, 1); _cr.color_ramp.elements[1].color = (0.28, 0.42, 0.70, 1)
_nt.links.new(_mr.outputs[0], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Emission Color"]); _b.inputs["Emission Strength"].default_value = 1.0
_b.inputs["Base Color"].default_value = (0, 0, 0, 1)
box("SkyBackdropN", -9000, 9000, 5900, 6000, -800, 7000, M_SKYD)
box("SkyBackdropS", -9000, 9000, -6000, -5900, -800, 7000, M_SKYD)
box("SkyBackdropW", -6000, -5900, -6000, 6000, -800, 7000, M_SKYD)
random.seed(11)
for j in range(6):
    hx = -2400 + 900 * j + random.uniform(-80, 80)
    if hx + 450 > -900 and hx < 900: continue
    box(f"NHouse{j}", hx, hx + 420, 1200, 1700, 0, 260, M_SIDING); prism(f"NRoof{j}", [(hx - 30, 260), (hx + 450, 260), (hx + 210, 380)], 1180, 1720, M_ROOF)
for j in range(5):
    hx = -2000 + 900 * j
    box(f"XHouse{j}", hx, hx + 450, -2300, -1900, 0, 260, M_SIDING); prism(f"XRoof{j}", [(hx - 30, 260), (hx + 480, 260), (hx + 225, 380)], -2320, -1880, M_ROOF)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.0; sun_d.angle = DEG(4); sun_d.color = (1.0, 0.84, 0.66)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (DEG(-72), DEG(0), DEG(35))
area("GarageCeil", (0, 300, 262), 260, 1.6e5, (1.0, 0.92, 0.80), (0, 300, 0))
area("DoorFill", (0, 220, 120), 200, 0.8e5, (1.0, 0.95, 0.9), (0, 0, 60))
area("SideFill", (-700, 200, 200), 600, 1.0e6, (0.9, 0.93, 1.0), (0, 200, 100))
area("FrontFill", (0, -900, 300), 800, 1.5e6, (1.0, 0.92, 0.85), (0, 0, 120))
SUNSPOT_d = bpy.data.lights.new("LowSun", "SPOT"); SUNSPOT_d.energy = 0.0; SUNSPOT_d.color = (1.0, 0.80, 0.55); SUNSPOT_d.spot_size = DEG(14); SUNSPOT_d.shadow_soft_size = 2
SUNSPOT = bpy.data.objects.new("LowSun", SUNSPOT_d); scene.collection.objects.link(SUNSPOT); SUNSPOT.location = (-300, -900, 60); aim(SUNSPOT, (X_EYE, Y_EYE, Z_EYE))
light_keys(SUNSPOT_d, [(0, 0.0), (T_SUN - 0.4, 0.0), (T_SUN, 4.0e6), (T_BUMP - 0.1, 4.0e6), (T_BUMP, 0.0)])
fx.glare(threshold=1.0, strength=0.35, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
SHOTS = [
    (0.0, (-60, 320, 45), (0, 0, 80), 20),                                                   # hook: inside, the door coming down, the beam across the floor
    (T_INSTEAD - 0.01, (-50, 290, 40), (0, 0, 70), 20),
    (T_INSTEAD, (-260, -700, 150), (0, 0, 90), 24, "cut"),                                    # a car backs out under the closing door
    (T_LOOK - 0.01, (-280, -760, 160), (0, 0, 90), 24),
    (T_LOOK, (95, -45, 22), (X_EYE, Y_EYE, 12), 34, "cut"),                                   # low on each side: the receiver
    (T_TWO - 0.01, (90, -50, 20), (X_EYE, Y_EYE, 12), 34),
    (T_TWO, (0, -280, 32), (0, Y_EYE, 16), 18, "cut"),                                        # two boxes face each other
    (T_NO - 0.01, (0, -265, 30), (0, Y_EYE, 16), 18),
    (T_NO, (-100, -70, 24), (-X_EYE, Y_EYE, 9), 30, "cut"),                                   # no higher than six inches
    (T_ONE - 0.01, (-105, -66, 22), (-X_EYE, Y_EYE, 9), 30),
    (T_ONE, (-40, -250, 34), (0, Y_EYE, 15), 18, "cut"),                                      # infrared beam sender -> receiver
    (T_THEIR - 0.01, (30, -240, 32), (0, Y_EYE, 15), 18),
    (T_THEIR, (118, -32, 22), (X_EYE, Y_EYE, 14), 40, "cut"),                                 # the lights show they're lined up
    (T_AS - 0.01, (120, -30, 22), (X_EYE, Y_EYE, 14), 40),
    (T_AS, (-430, 230, 140), (0, 210, 120), 18, "cut"),                                       # side cutaway: door down, the opener watches, ball -> reverse
    (T_AND4 - 0.01, (-440, 210, 135), (0, 200, 110), 18),
    (T_AND4, (-70, 300, 70), (10, 0, 35), 22, "cut"),                                         # bucket in the beam: it won't start
    (T_BUT - 0.01, (-60, 280, 65), (10, 0, 35), 22),
    (T_BUT, (-280, -330, 100), (20, -50, 70), 24, "cut"),                                     # a plank above the beam
    (T_SO - 0.01, (-300, -340, 110), (20, -40, 70), 24),
    (T_SO, (MX - 5, -135, 14), (MX, 10, -2), 32, "cut"),                                      # the motor unit opened
    (T_IF - 0.01, (MX + 5, -125, 10), (MX + 4, 10, -2), 32),
    (T_IF, (-170, -190, 120), (35, 0, 82), 28, "cut"),                                        # the door hits the plank
    (T_PAST - 0.01, (-160, -180, 115), (35, 0, 82), 28),
    (T_PAST, (MX + 30, -110, 4), (MX + 32, 10, -4), 36, "cut"),                                # gauge spikes, gear stalls, reverses
    (T["seconds"] - 0.25, (MX + 32, -115, 4), (MX + 33, 10, -4), 36),
    (T["seconds"] - 0.25, (-430, 230, 140), (0, 210, 120), 18, "cut"),                       # the door goes back up (side)
    (T_FED - 0.01, (-440, 220, 140), (0, 210, 120), 18),
    (T_FED, (-160, -920, 170), (0, 0, 140), 24, "cut"),                                      # outside: federal rules since the early nineties
    (T_GLITCH - 0.01, (-150, -980, 180), (0, 0, 140), 24),
    (T_GLITCH, (55, -130, 28), (X_EYE, Y_EYE, 14), 30, "cut"),                                # low sun into the receiver
    (T_BUMP - 0.01, (60, -120, 26), (X_EYE, Y_EYE, 14), 30),
    (T_BUMP, (10, -230, 30), (70, Y_EYE, 14), 22, "cut"),                                     # a bumped eye
    (T_AND5 - 0.01, (15, -225, 30), (70, Y_EYE, 14), 22),
    (T_AND5, (-250, -210, 65), (0, YT, 30), 26, "cut"),                                       # touches the floor, bounces back up
    (T_YOU - 0.01, (-240, -200, 55), (0, YT, 25), 26),
    (T_YOU, (-200, -240, 75), (0, YT, 18), 26, "cut"),                                        # the 2x4 test
    (T_DOES2 - 0.01, (-190, -225, 65), (0, YT, 15), 26),
    (T_DOES2, (-120, -820, 160), (0, 0, 120), 24, "cut"),                                     # CTA outside, pull back
    (DUR, (-120, -1020, 190), (0, 0, 120), 24),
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
else: fx.bake_rigid(max(1, F(T_LAY) - 6), min(FRAMES, F(T_DOES2)))
print("[fx] fluid not used: no liquid in this story (beam, door, motor)")

# ================= export =================
def ball_pos(t0):
    return lambda t: (-230 + 460 * clamp(t - t0, 0.0, 2.3) / 2.3, -150 + 310 * clamp(t - t0, 0.0, 2.3) / 2.3, 22)
AP = {"beam": (0, Y_EYE, Z_EYE + 2), "sender": (-X_EYE, Y_EYE - 4, Z_EYE + 5), "receiver": (X_EYE, Y_EYE - 4, Z_EYE + 5), "led": (X_EYE - 2, Y_EYE - 4, Z_EYE + 4),
      "door": lambda t: tuple(TRACK.at(DOOR(t) * TRAVEL + 2 * PANEL_H) + Vector((-60, -3, 0))), "door_edge": lambda t: tuple(TRACK.at(DOOR(t) * TRAVEL) + Vector((-90, -3, 0))),
      "opener": (0, MOT_Y + 20, 222), "trolley": lambda t: (0, max(14, top_pt(DOOR(t)).y + 22), 246), "ball1": ball_pos(T_BALL1), "ball2": ball_pos(T_BALL2),
      "car": lambda t: (0, 330 - 190 * clamp(t - T_CAR0, 0, 3.6) - 225, 80), "bucket": (40, Y_EYE, 36), "plank": (40, YT - 20, 84), "ruler": (-X_EYE - 9, Y_EYE - 6, 8),
      "motor": (MX - 18, 2, 4), "gear": (MX + 4, 9, 30), "disc": (MX - 33, 4, 2), "board": (MX + 29, 28, 18), "gauge": (MX + 56, 0, 24),
      "limit": (-W_OPEN / 2 + 30, YT - 7, 2), "two4": (0, YT - 4, 5), "facade": (0, -3, 150), "track": (-W_OPEN / 2 - 3, YT, 150)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "blocked": [[round(a, 3), round(b, 3)] for a, b in BLOCK],
          "door_stop": [round(T_B1, 3), round(T_CB, 3), round(T_B2, 3)], "door_up": [round(T["goes"], 3), round(T_CB + 0.35, 3), round(T["reverses"], 3), round(T_REV, 3), round(T_FLOOR3 + 0.1, 3), round(T_TOUCH2 + 0.25, 3)],
          "door_runs": [[round(a, 3), round(min(b, DUR), 3)] for a, b in wins_of(MOVING)], "car": [round(T_CAR0, 3), round(T_CAR1, 3)],
          "bucket_land": round(T_BUCKET + 0.3, 3), "hit": round(T_HITS, 3), "floor_touch": round(T_FLOOR3, 3), "board_drop": round(T_LAY + 0.3, 3),
          "board_touch": round(T_TOUCH2, 3), "bump": round(T["bumped"], 3), "sun": [round(T_SUN, 3), round(T_BUMP, 3)]}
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
