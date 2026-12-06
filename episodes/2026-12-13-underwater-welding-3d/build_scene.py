# How underwater welding works (3d-101): "Welders repair steel at the bottom of the sea with an electric arc, and the water can't put it out."
# (S0) seabed: a steel pipeline on sleepers, a jacket leg behind, a generic diver in a closed helmet (no face) welding the girth joint,
# sparks + bubbles rising, umbilical + welding cable up. (S1) macro, cut at y = 0: the electrode (steel core, flux, waterproof coat), the
# groove between two plates, the arc inside its gas bubble, pool, bead, slag crust, H/O gas collecting under a flange, blast (rigid debris),
# hydrogen into the bead, quench, cracks. (S2) dry habitat lowered over the same pipeline, water blown out with gas, pressure arrows, a
# welder working dry. (S3) topside deck: DC machine + knife switch tended by a gloved hand, cable into the sea.
# Illustrative, not to scale (macro drawn giant). Generic, no brand, no text, no faces. 1 unit = 1 cm.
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
# ================= underwater-welding-3d =================
# =====================================================================================================
EXT = fx.extensions()
DEG = math.radians
ARCW = (0.75, 0.88, 1.0)                      # arc blue-white
MOLT = (1.0, 0.45, 0.10)                      # molten orange
HCOL = (0.80, 0.95, 1.0)                      # hydrogen beads (white-cyan)
OCOL = (1.0, 0.30, 0.24)                      # oxygen beads (red)
WATC = (0.25, 0.62, 1.0)
def iv(t, wins): return any(a <= t < b for a, b in wins)
def colkeys(bsdf, keys):
    c_in = bsdf.inputs["Emission Color"]
    for t, rgb in keys: c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))
def seg_obj(name, p0, p1, r, m_):
    bm = bmesh.new(); add_seg(bm, p0, p1, r, 12); return mesh_obj(name, bm, m_)
def center_origin(o):
    c = sum((Vector(v.co) for v in o.data.vertices), Vector()) / len(o.data.vertices)
    o.data.transform(Matrix.Translation(-c)); o.location = o.location + c
def prism2(name, pts, y0, y1, m_, m_sec):
    """polygon in XZ extruded y0..y1; the y0 face (the cut) gets material 1"""
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in pts]; b = [bm.verts.new((x, y1, z)) for x, z in pts]
    fa = bm.faces.new(a); fa.material_index = 1; bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new([a[i], a[j], b[j], b[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, [m_, m_sec])
def rim_mat(name, rgb, strength=2.0, alpha=0.08):
    """transparent shell with a glowing fresnel rim (gas bubble, pocket)"""
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = strength
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.05
    ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(gl.outputs[0], ad.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent")
    fac = MATH(nt, "ADD", lw.outputs["Facing"], alpha, clamp=True)
    fac = MATH(nt, "POWER", fac, 1.6, clamp=True)
    mx = N.new("ShaderNodeMixShader"); L.new(fac, mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(ad.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m, em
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
    return m, mx.inputs[0], b
def flicker(seed, lo, hi, rate=1):
    rnd = random.Random(seed); vals = []
    v = (lo + hi) / 2
    for i in range(FRAMES):
        if i % rate == 0: v = rnd.uniform(lo, hi)
        vals.append(v)
    return vals

# ---------- materials ----------
M_SEC = mat("CutFace", (0.80, 0.80, 0.82), rough=0.3, metallic=0.6)[0]
M_PIPEIN = mat("PipeInside", (0.10, 0.10, 0.11), rough=0.5)[0]
M_SAND = mat("Seabed", (0.42, 0.38, 0.30), rough=0.95, noise=0.4)[0]
M_PIPE, B_PIPE = mat("PipeSteel", (0.30, 0.26, 0.22), rough=0.7, metallic=0.5, emit_rgb=(0.98, 0.74, 0.27))
M_BARE = mat("BareSteel", (0.55, 0.55, 0.57), rough=0.35, metallic=1.0)[0]
M_SLEEP = mat("Sleeper", (0.45, 0.44, 0.42), rough=0.9, noise=1.0)[0]
M_LEG = mat("JacketSteel", (0.32, 0.22, 0.15), rough=0.8, metallic=0.4, noise=0.5)[0]
M_GROW = mat("MarineGrowth", (0.30, 0.34, 0.22), rough=0.9, noise=6.0)[0]
M_ROCK = mat("Rock", (0.26, 0.25, 0.23), rough=0.85, noise=5.0)[0]
M_WEED = mat("SeaGrass", (0.14, 0.30, 0.10), rough=0.7)[0]
M_SUIT, B_SUIT = mat("DrySuit", (0.035, 0.04, 0.045), rough=0.6, emit_rgb=(1.0, 0.30, 0.24))
M_HELM, B_HELM = mat("Helmet", (0.95, 0.62, 0.05), rough=0.25)
M_VISOR = mat("Visor", (0.01, 0.012, 0.015), rough=0.04, metallic=0.8)[0]
M_BRASS = mat("Brass", (0.80, 0.58, 0.25), rough=0.3, metallic=1.0)[0]
M_GLOVE = mat("Glove", (0.02, 0.02, 0.02), rough=0.5)[0]
M_FIN = mat("Fin", (0.03, 0.03, 0.035), rough=0.5)[0]
M_TANK = mat("Tank", (0.85, 0.85, 0.82), rough=0.35, metallic=0.3)[0]
M_HOSE = mat("Umbilical", (0.85, 0.65, 0.08), rough=0.5)[0]
M_CABLE, B_CABLE = mat("WeldCable", (0.03, 0.03, 0.03), rough=0.5, emit_rgb=(1.0, 0.30, 0.24))
M_HOLD, B_HOLD = mat("Holder", (0.90, 0.32, 0.05), rough=0.45, emit_rgb=(0.98, 0.74, 0.27))
M_ROD0 = mat("RodSmall", (0.28, 0.10, 0.06), rough=0.4)[0]
M_ARC, B_ARC = emit_mat("Arc", ARCW, 40.0)
M_SPARKD = emit_mat("SparkDot", (1.0, 0.70, 0.30), 30.0)[0]
M_BUB = rim_mat("BubbleSmall", (0.70, 0.90, 1.0), 1.2, 0.05)[0]
# macro
M_CORE, B_CORE = mat("RodCore", (0.62, 0.62, 0.64), rough=0.3, metallic=1.0, emit_rgb=(0.98, 0.74, 0.27))
M_CORES, B_CORES = mat("RodCoreCut", (0.50, 0.54, 0.60), rough=0.25, metallic=1.0, emit_rgb=(0.98, 0.74, 0.27))
M_FLUX, B_FLUX = mat("Flux", (0.66, 0.56, 0.40), rough=0.85, noise=8.0, emit_rgb=(0.98, 0.74, 0.27))
M_FLUXS, B_FLUXS = mat("FluxCut", (0.72, 0.56, 0.30), rough=0.9, noise=12.0, emit_rgb=(0.98, 0.74, 0.27))
M_COAT, B_COAT = mat("WaterproofCoat", (0.30, 0.06, 0.04), rough=0.15, emit_rgb=(0.30, 0.92, 1.0))
M_COATS, B_COATS = mat("CoatCut", (0.55, 0.06, 0.03), rough=0.2, emit_rgb=(0.30, 0.92, 1.0))
M_PLATE = mat("PlateSteel", (0.42, 0.42, 0.44), rough=0.45, metallic=0.9)[0]
M_PLATES = mat("PlateCut", (0.36, 0.40, 0.46), rough=0.35, metallic=1.0, noise=2.0)[0]
M_BEAD, B_BEAD = mat("WeldBead", (0.50, 0.50, 0.52), rough=0.35, metallic=1.0, emit_rgb=MOLT)
M_BEADS, B_BEADS = mat("WeldBeadCut", (0.62, 0.50, 0.36), rough=0.3, metallic=1.0, emit_rgb=MOLT)
_nt = M_BEADS.node_tree; _wv = _nt.nodes.new("ShaderNodeTexWave"); _wv.wave_type = "RINGS"; _wv.inputs["Scale"].default_value = 0.08; _wv.inputs["Distortion"].default_value = 4.0
_gco = _nt.nodes.new("ShaderNodeNewGeometry"); _nt.links.new(_gco.outputs["Position"], _wv.inputs["Vector"])
_nt.links.new(mix_rgb(_nt, _wv.outputs["Fac"], (0.42, 0.33, 0.24), (0.70, 0.58, 0.42)), B_BEADS.inputs["Base Color"])
M_SLAG, B_SLAG = mat("Slag", (0.08, 0.06, 0.05), rough=0.2, emit_rgb=(0.98, 0.74, 0.27))
M_POOL, B_POOL = emit_mat("Pool", MOLT, 10.0)
M_BUBBLE, E_BUBBLE = rim_mat("GasBubble", (0.55, 0.90, 1.0), 2.5, 0.04)
M_POCKET, E_POCKET = rim_mat("GasPocket", (1.0, 0.45, 0.30), 2.5, 0.10)
M_STEAM = emit_mat("SteamBead", (0.85, 0.95, 1.0), 2.5)[0]
M_HB = emit_mat("HBead", HCOL, 4.0)[0]
M_OB = emit_mat("OBead", OCOL, 4.0)[0]
M_HDOT = emit_mat("HDot", (0.10, 0.80, 1.0), 2.2)[0]
M_CUR = emit_mat("CurrentBead", (0.98, 0.74, 0.27), 6.0)[0]
M_CRACK, B_CRACK = emit_mat("Crack", (1.0, 0.25, 0.15), 0.0)
M_FLASH, E_FLASH = rim_mat("Flash", (1.0, 0.55, 0.20), 0.0, 0.02)
M_ARROWC, B_ARROWC = emit_mat("ArrowCyan", (0.30, 0.92, 1.0), 0.0)
M_ARROWG, B_ARROWG = emit_mat("ArrowGold", (0.98, 0.74, 0.27), 0.0)
M_ARROWC2, B_ARROWC2 = emit_mat("ArrowCyan2", (0.30, 0.92, 1.0), 0.0)
M_ZAP, B_ZAP = emit_mat("Zap", (1.0, 0.25, 0.20), 0.0)
M_BENDS = emit_mat("BendsDot", (1.0, 1.0, 1.0), 4.0)[0]
M_DEBRIS = mat("Debris", (0.20, 0.17, 0.14), rough=0.8, noise=6.0)[0]
# habitat + topside
M_HAB, B_HAB = mat("HabitatSteel", (0.85, 0.62, 0.10), rough=0.5, metallic=0.4, emit_rgb=(0.98, 0.74, 0.27))
M_HABS = mat("HabitatCut", (0.80, 0.30, 0.18), rough=0.5)[0]
M_SEAL, B_SEAL = mat("Seal", (0.05, 0.05, 0.05), rough=0.6, emit_rgb=(0.98, 0.74, 0.27))
M_GRATE = mat("Grating", (0.25, 0.25, 0.26), rough=0.5, metallic=0.8)[0]
M_HWATER, F_HWATER, B_HWATER = wet_mat("HabWater", (0.10, 0.32, 0.55), 0.1, emis=0.3, fac=0.35)
M_GASB = emit_mat("GasBead", (0.98, 0.74, 0.27), 4.0)[0]
M_DECK = mat("Deck", (0.30, 0.31, 0.32), rough=0.6, metallic=0.6, noise=2.0)[0]
M_HULL = mat("Hull", (0.45, 0.10, 0.08), rough=0.5, metallic=0.3)[0]
M_RAIL = mat("Rail", (0.90, 0.90, 0.88), rough=0.4, metallic=0.3)[0]
M_MACH = mat("Machine", (0.20, 0.36, 0.55), rough=0.45, metallic=0.3)[0]
M_PANEL = mat("Panel", (0.12, 0.12, 0.13), rough=0.5)[0]
M_BLADE, B_BLADE = mat("SwitchBlade", (0.78, 0.50, 0.28), rough=0.3, metallic=1.0, emit_rgb=(0.98, 0.74, 0.27))
M_KNOB = mat("Knob", (0.05, 0.05, 0.05), rough=0.4)[0]
M_LAMP, B_LAMP = emit_mat("Lamp", (1.0, 0.15, 0.10), 8.0)
M_SURF = mat("SeaSurface", (0.04, 0.16, 0.22), rough=0.08, noise=0.0)[0]
M_COVER = mat("Coverall", (0.06, 0.10, 0.22), rough=0.8)[0]
M_SKY = new_mat("SunsetSky")[0]

# ---------- events (all from words) ----------
T_ARC2, T_IN, T_ROD, T_TOUCH, T_ARC3 = cue("arc2") - 0.16, cue("in"), cue("rod"), cue("touch"), cue("arc3")
T_BOIL, T_FLUX2, T_BLOW, T_BACK = cue("boils"), cue("flux2"), cue("blow"), cue("back")
T_THE11, T_MELT, T_CRUST, T_THE14 = cue("the11"), cue("melts"), cue("crust"), cue("the14")
T_UP, T_WELD2, T_BUT, T_TRAP, T_SPARK = cue("up"), cue("welding2"), cue("but"), cue("trapped"), cue("spark")
T_H2, T_COLD, T_BRIT, T_FOR2 = cue("hydrogen2"), cue("cold"), cue("brittle"), cue("for2")
T_SEAL, T_PIPE, T_BLOWG, T_GAS5, T_WELDER = cue("sealing"), cue("pipe"), cue("blowing"), cue("the25"), cue("welder")
T_ADD, T_WOULD = cue("add"), cue("would")
# macro: rod tip height, arc, bubble size, bead fill
def rod_tip(t):
    if t < T_IN: return 12.0                                         # preview: welding
    if t < T_TOUCH: return 34.0                                      # rod intro, lifted
    if t < T_TOUCH + 0.5: return 34.0 - 30.0 * ease((t - T_TOUCH) / 0.45)   # down onto the steel
    if t < cue("gap") - 0.1: return 4.0
    if t < T_ARC3 + 0.15: return 4.0 + 8.0 * ease((t - cue("gap") + 0.1) / 0.5)
    if t < T_H2 + 0.6: return 12.0
    return 12.0 + 40.0 * ease((t - T_H2 - 0.6) / 0.8)                 # lifted off for the bead close-up
ARC_M = [(T_ARC2 - 0.01, T_IN), (T_ARC3, T_TRAP), (T_SPARK, T_H2 + 0.6)]   # macro arc on (off while the pocket fills, re-strikes on "spark")
def bub_r(t):
    if T_ARC2 - 0.01 <= t < T_IN: return 30.0
    if t < T_ARC3: return 0.0
    if t < T_BOIL: return 6.0 * ease((t - T_ARC3) / 0.4)
    if t < T_BACK + 0.4: return 6.0 + 24.0 * ease((t - T_BOIL) / (T_BACK + 0.4 - T_BOIL))
    if t < T_TRAP: return 30.0
    if t < T_SPARK: return 30.0 * (1 - ease((t - T_TRAP) / 0.4))
    if t < T_H2 + 0.6: return 30.0 * ease((t - T_SPARK) / 0.3)
    return 30.0 * (1 - ease((t - T_H2 - 0.6) / 0.4))
def bead_s(t):
    if t < T_IN: return 0.55                                          # preview: half-filled groove
    if t < T_MELT: return 0.0
    return 0.02 + 0.98 * ease((t - T_MELT) / 1.8)
def slag_on(t): return (t < T_IN) or (t >= T_CRUST)
def rod_len(t):
    if t < T_MELT: return 1.0
    return 1.0 - 0.22 * ease((t - T_MELT) / 1.8)

# ================= (S0) seabed: pipeline, jacket leg, diver =================
PY, PZ, PR = 60.0, 52.0, 40.0
bm = bmesh.new()
NX, NY = 120, 90; X0, X1, Y0, Y1 = -3000.0, 3000.0, -1500.0, 3000.0
vg = [[bm.verts.new((X0 + (X1 - X0) * i / NX, Y0 + (Y1 - Y0) * j / NY,
        3.0 * math.sin(0.011 * (X0 + (X1 - X0) * i / NX) + 0.7) * math.cos(0.008 * (Y0 + (Y1 - Y0) * j / NY))
        + 2.0 * math.sin(0.031 * (X0 + (X1 - X0) * i / NX) + 0.023 * (Y0 + (Y1 - Y0) * j / NY))))
       for j in range(NY + 1)] for i in range(NX + 1)]
for i in range(NX):
    for j in range(NY): bm.faces.new([vg[i][j], vg[i + 1][j], vg[i + 1][j + 1], vg[i][j + 1]])
SAND = mesh_obj("Seabed", bm, M_SAND)
try: SAND.data.shade_smooth()
except Exception: pass
# the pipeline (bare steel band at the joint, coated pipe elsewhere)
PIPE = cyl("Pipeline", PR, 5200, "X", (0, PY, PZ), M_PIPE, seg=64)
BAND = cyl("JointBand", PR + 0.4, 46, "X", (0, PY, PZ), M_BARE, seg=64)
BAND2 = cyl("JointBand2", PR + 0.4, 46, "X", (1800, PY, PZ), M_BARE, seg=64)
M_GIRTH = mat("GirthBead", (0.45, 0.42, 0.40), rough=0.4, metallic=1.0, emit_rgb=MOLT)[0]; bsdf_of(M_GIRTH).inputs["Emission Strength"].default_value = 0.06
GIRTH = torus("GirthWeld", PR + 0.5, 1.4, M_GIRTH, (0, PY, PZ)); GIRTH.rotation_euler = (0, DEG(90), 0)
GIRTH2 = torus("GirthWeld2", PR + 0.5, 1.4, M_GIRTH, (1800, PY, PZ)); GIRTH2.rotation_euler = (0, DEG(90), 0)
for j, sx in enumerate((-600, 600, 1250, 2400, -1500)):
    rbox(f"Sleeper{j}", sx - 40, sx + 40, PY - 70, PY + 70, -6, PZ - PR + 3, 2.0, M_SLEEP)
# jacket leg + braces behind, with barnacle bumps (scatter)
LEGS = []
for j, (lx, ly) in enumerate(((-520, 620), (950, 980))):
    LEGS.append(cyl(f"JacketLeg{j}", 55, 4000, "Z", (lx, ly, 1990), M_LEG, seg=48))
    for zb_ in (260, 1100):
        seg_ = poly_obj(f"Brace{j}_{zb_}", [(lx, ly, zb_), (lx + (700 if j == 0 else -700), ly + 300, zb_ + 600)], 18, M_LEG, seg=20)
BUMP = obj_from("BarnacleDot", sphere_mesh("BarnacleDot", 2.2, 1), M_GROW)
for o in LEGS: fx.scatter(o, BUMP, density=0.004, scale_min=0.6, scale_max=1.8, seed=3)
# rocks + sea grass on the seabed (scatter)
_rme = sphere_mesh("RockProto", 6.0, 2); _rr = random.Random(77)
for v in _rme.vertices: v.co *= _rr.uniform(0.75, 1.2); v.co.z *= 0.5
ROCK = obj_from("RockProto", _rme, M_ROCK)
bm = bmesh.new()
for k in range(5):
    a = 2 * math.pi * k / 5; add_seg(bm, (0, 0, 0), (2.5 * math.cos(a), 2.5 * math.sin(a), 22 + 6 * (k % 2)), 0.5, 5)
WEED = mesh_obj("SeaGrassProto", bm, M_WEED)
SANDN = box("SandNear", -900, 900, -500, 900, -3, -2.5, M_SAND)        # scatter carrier (hidden under the dunes)
fx.scatter(SAND, ROCK, density=0.00012, scale_min=0.5, scale_max=2.2, seed=5)
fx.scatter(SANDN, WEED, density=0.0006, scale_min=0.6, scale_max=1.5, seed=9)
SANDN.hide_render = False
# the joint point on the pipe surface
P_ARC = Vector((0.0, PY - math.sqrt(PR * PR - (62 - PZ) ** 2) - 0.3, 62.0))
# ---- the diver (generic, closed helmet, no face) ----
def diver(name, base, theta, kneel=True, arc_pt=None, fins=True):
    c, s = math.cos(theta), math.sin(theta)
    W = lambda p: Vector((base[0] + c * p[0] - s * p[1], base[1] + s * p[0] + c * p[1], base[2] + p[2]))
    parts = []
    def T(nm, pts, r, m_, seg=16):
        o, _ = tube(f"{name}{nm}", [W(p) for p in pts], r, m_, seg=seg); parts.append(o); return o
    def S(nm, p, r, m_, sc=(1, 1, 1)):
        o = obj_from(f"{name}{nm}", sphere_mesh(f"{name}{nm}", r, 3), m_, loc=W(p)); o.scale = sc; o.rotation_euler = (0, 0, theta); parts.append(o); return o
    if kneel:
        for sd in (-1, 1):
            T(f"Thigh{sd}", [(0, 10 * sd, 48), (8, 11 * sd, 30), (16, 11 * sd, 12)], 7.5, M_SUIT)
            T(f"Shin{sd}", [(16, 11 * sd, 10), (-6, 11 * sd, 7), (-26, 11 * sd, 6)], 6.0, M_SUIT)
            S(f"Knee{sd}", (16, 11 * sd, 11), 7.6, M_SUIT)
            if fins:
                fo = rbox(f"{name}Fin{sd}", -64, -26, -8, 8, -1.2, 1.2, 1.0, M_FIN)
                fo.location = W((0, 11 * sd, 5)); fo.rotation_euler = (0, DEG(-6), theta); parts.append(fo)
            else:
                S(f"Boot{sd}", (-28, 11 * sd, 6), 7, M_GLOVE, (1.5, 1, 0.8))
    else:
        for sd in (-1, 1):
            T(f"Leg{sd}", [(0, 10 * sd, 48), (2, 11 * sd, 24), (0, 11 * sd, 4)], 7.0, M_SUIT)
            S(f"Boot{sd}", (4, 11 * sd, 4), 7, M_GLOVE, (1.5, 1, 0.7))
    T("Torso", [(0, 0, 46), (3, 0, 62), (8, 0, 82), (10, 0, 92)], 16.0, M_SUIT, seg=24)
    S("Chest", (9, 0, 86), 16.5, M_SUIT, (1.0, 1.1, 0.9))
    S("Hips", (0, 0, 48), 15.0, M_SUIT, (1.0, 1.15, 0.8))
    T("Belt", [(0, -15.5, 52), (6, 0, 54), (0, 15.5, 52)], 2.2, M_GLOVE)
    T("Tank", [(-16, 0, 60), (-12, 0, 96)], 7.0, M_TANK, seg=20)
    S("TankTop", (-12, 0, 97), 7.0, M_TANK)
    T("Neck", [(10, 0, 92), (14, 0, 102)], 9.0, M_SUIT)
    S("Helmet", (16, 0, 112), 15.0, M_HELM)
    S("Visor", (27.5, 0, 112), 9.5, M_VISOR, (0.38, 1.0, 0.75))
    for sd in (-1, 1): S(f"Port{sd}", (16, 14.2 * sd, 112), 4.0, M_BRASS, (1, 0.4, 1))
    T("Collar", [(12, 0, 100), (14, 0, 99)], 12.0, M_BRASS, seg=24)
    # arms
    for sd in (-1, 1):
        sh = (9, 16 * sd, 90)
        if sd == -1 and arc_pt is not None:
            el, hd = (30, -26, 76), (50, -18, 70)
        else:
            el, hd = (28, 24 * sd, 72), (46, 22 * sd, 74)
        T(f"UpperArm{sd}", [sh, el], 5.5, M_SUIT); T(f"Fore{sd}", [el, hd], 5.0, M_SUIT)
        S(f"Shoulder{sd}", sh, 7.0, M_SUIT); S(f"Elbow{sd}", el, 5.6, M_SUIT); S(f"Glove{sd}", hd, 5.5, M_GLOVE, (1.3, 1, 1))
    hand = W((50, -18, 70))
    out = {"parts": parts, "hand": hand, "helmet": W((16, 0, 112)), "chest": W((9, 0, 86)), "back": W((-14, 0, 100)), "hip": W((0, 0, 50)), "W": W}
    if arc_pt is not None:
        hold_end = hand + (Vector(arc_pt) - hand).normalized() * 12.0
        bmh = bmesh.new(); add_seg(bmh, hand, hold_end, 2.6, 12); parts.append(mesh_obj(f"{name}Holder", bmh, M_HOLD))
        bmr = bmesh.new(); add_seg(bmr, hold_end, Vector(arc_pt), 0.45, 8); parts.append(mesh_obj(f"{name}Rod", bmr, M_ROD0))
        out["holder"] = hold_end
    return out
DV = diver("Diver", (-46.0, -44.0, 0.0), DEG(52), arc_pt=P_ARC)
HAND = DV["hand"]
# umbilical from the helmet back + welding cable from the holder, both up to the surface
UMB, _ = tube("UmbilicalHose", [DV["helmet"] + Vector((-12, -4, 6)), DV["back"] + Vector((-14, -6, 18)), Vector((-110, -90, 180)), Vector((-150, -120, 600)), Vector((-170, -130, 1400))], 2.0, M_HOSE, seg=10)
CAB_PTS = [HAND + Vector((-2, -2, -2)), DV["hip"] + Vector((4, -18, 0)), Vector((-70, -80, 30)), Vector((-120, -110, 90)), Vector((-160, -140, 500)), Vector((-180, -150, 1400))]
CABLE, CAB_P = tube("WeldCable", CAB_PTS, 1.4, M_CABLE, seg=10)
CAB_PATH = Path(list(reversed(CAB_P)))
cab_beads = beads("CableBead", CAB_PATH, 22, 2.6, M_CUR, [(cue("the14"), T_UP)], 260.0)
glowc(B_CABLE, [(0, 0, (0.98, 0.74, 0.27)), (cue("direct") - 0.1, 0, (0.98, 0.74, 0.27)), (cue("direct") + 0.1, 1.5, (0.98, 0.74, 0.27)), (T_UP, 1.5, (0.98, 0.74, 0.27)), (T_UP + 0.04, 0, (0.98, 0.74, 0.27)),
                (cue("shock") - 0.25, 0, (1.0, 0.25, 0.2)), (cue("shock") - 0.15, 3.0, (1.0, 0.25, 0.2)), (cue("gas6") - 0.2, 0, (1.0, 0.25, 0.2))])
# arc at S0: flicker glow + light + sparks + bubbles
ARC0_WINS = [(0.0, T_ARC2), (T_IN, T_ROD), (cue("the14"), T_UP), (T_ADD, DUR + 1)]
ARC0 = obj_from("Arc0", sphere_mesh("Arc0", 1.6, 2), M_ARC, loc=P_ARC + Vector((0, -0.6, 0)))
bake_scale(ARC0, lambda t, v=flicker(1, 0.6, 1.5): (v[min(FRAMES - 1, int(t * FPS))],) * 3)
windows(ARC0, ARC0_WINS)
ARCL0, ARCLD0 = point("ArcLight0", P_ARC + Vector((0, -10, 2)), 0.0, (0.70, 0.85, 1.0), radius=1.0)
_fl0 = flicker(2, 0.55, 1.0)
bake_scalar(ARCLD0, "energy", [(4.5e4 * _fl0[i] if iv(TS[i], ARC0_WINS) else 0.0) for i in range(FRAMES)])
SPK0 = obj_from("SparkEmit0", sphere_mesh("SparkEmit0", 1.0, 1), M_ARC, loc=P_ARC + Vector((0, -1.5, 0)))
pm_spk0 = fx.particles(SPK0, "sparks", 1, FRAMES, count=2400)
if pm_spk0:
    ps = pm_spk0.particle_system.settings; ps.normal_factor = 70; ps.lifetime = 9; ps.particle_size = 0.35; ps.effector_weights.gravity = 0.25
    ps.instance_object.data.materials[0] = M_SPARKD; windows(ps.instance_object, ARC0_WINS)
BUB0 = obj_from("BubbleEmit0", sphere_mesh("BubbleEmit0", 2.0, 1), M_BUB, loc=P_ARC + Vector((0, -2, 4)))
pm_bub0 = fx.particles(BUB0, "dust", -60, FRAMES, count=2600)
if pm_bub0:
    ps = pm_bub0.particle_system.settings; ps.normal_factor = 6; ps.object_align_factor = (0, 0, 55); ps.lifetime = 120; ps.particle_size = 0.9
    ps.size_random = 0.8; ps.effector_weights.gravity = 0.0; ps.brownian_factor = 2.0; ps.instance_object.data.materials[0] = M_BUB
# marine snow (S0 + S1)
SNOW = []
for j, (sx, sz) in enumerate(((0, 300), (5000, 80), (1800, 200))):
    em_ = box(f"SnowVol{j}", sx - 700, sx + 700, -700, 600, sz - 250, sz + 450, M_BUB)
    pm_ = fx.particles(em_, "dust", -300, FRAMES, count=2200)
    if pm_:
        ps = pm_.particle_system.settings; ps.emit_from = "VOLUME"; ps.lifetime = 2000; ps.normal_factor = 0.0; ps.particle_size = 0.22
        ps.effector_weights.gravity = 0.004; ps.brownian_factor = 0.6
        ps.instance_object.data.materials[0] = mat("SnowDot", (0.75, 0.80, 0.78), rough=0.6)[0]
    SNOW.append(em_)
# danger montage at S0: shock zap on the cable, gas flash at the pipe, bends dots in the diver
rnd = random.Random(4)
bmz = bmesh.new()
for k in range(3):
    pts = []
    p0 = HAND + Vector((0, -3, 0)); p1 = CAB_P[min(len(CAB_P) - 1, 6 + 4 * k)]
    for i in range(9):
        q = p0.lerp(p1, i / 8) + Vector((rnd.uniform(-5, 5), rnd.uniform(-5, 2), rnd.uniform(-5, 5)))
        pts.append(q)
    add_poly(bmz, pts, 0.7, 6)
ZAP = mesh_obj("ShockZap", bmz, M_ZAP)
glow(B_ZAP, [(0, 0), (cue("shock") - 0.25, 0), (cue("shock") - 0.15, 30), (cue("shock") + 0.15, 4), (cue("shock") + 0.3, 30), (cue("gas6") - 0.2, 0)])
windows(ZAP, [(cue("shock") - 0.3, cue("gas6"))])
glow(B_SUIT, [(0, 0), (cue("shock") - 0.2, 0), (cue("shock"), 1.6), (cue("gas6") - 0.1, 0)])
FLASH0 = obj_from("Flash0", sphere_mesh("Flash0", 1.0, 3), M_FLASH, loc=(40, PY - 30, PZ + 48))
bake_scale(FLASH0, lambda t: (max(0.01, 45 * ease((t - cue("explosions")) / 0.3)),) * 3)
windows(FLASH0, [(cue("explosions") - 0.05, cue("explosions") + 0.9)])
FL0, FLD0 = point("FlashLight0", (40, PY - 40, PZ + 60), 0.0, (1.0, 0.6, 0.25), radius=20)
bake_scalar(FLD0, "energy", [(2.0e6 * max(0.0, 1 - (t - cue("explosions")) / 0.9) if cue("explosions") <= t < cue("explosions") + 0.9 else 0.0) for t in TS])
for t_, v_ in [(0, 0), (cue("explosions") - 0.05, 0), (cue("explosions"), 6), (cue("explosions") + 0.4, 2), (cue("explosions") + 0.9, 0), (T_SPARK - 0.05, 0), (T_SPARK, 6), (T_SPARK + 0.4, 2), (T_SPARK + 1.0, 0)]:
    E_FLASH.inputs["Strength"].default_value = v_; E_FLASH.inputs["Strength"].keyframe_insert("default_value", frame=F(t_))
rnd = random.Random(8); BENDS = []
dot_me = sphere_mesh("BendsDot", 1.1, 1)
for k in range(26):
    lp = (rnd.uniform(-6, 18), rnd.uniform(-20, -10), rnd.uniform(20, 105))
    o = obj_from(f"BendsDot{k}", dot_me, M_BENDS, loc=DV["W"](lp)); BENDS.append(o)
    windows(o, [(cue("bends") + 0.04 * k, cue("and10") + 0.6)])

# ================= (S1) macro: rod, groove, arc, bubble, bead, slag, pocket =================
MX = 5000.0
box("MacroBack", MX - 900, MX + 900, 900, 910, -600, 900, mat("MacroBackdrop", (0.01, 0.03, 0.045), rough=0.9)[0])
box("MacroFloor", MX - 900, MX + 900, -400, 900, -62, -56, M_SAND)
PL = prism2("PlateL", [(MX - 200, -55), (MX - 3, -55), (MX - 3, -45), (MX - 28, 0), (MX - 200, 0)], 0, 420, M_PLATE, M_PLATES)
PRt = prism2("PlateR", [(MX + 3, -45), (MX + 3, -55), (MX + 200, -55), (MX + 200, 0), (MX + 28, 0)], 0, 420, M_PLATE, M_PLATES)
# flange overhang (inverted L) right of the joint: gas collects under it
FLG = prism2("Flange", [(MX + 60, 112), (MX + 260, 112), (MX + 260, 126), (MX + 60, 126)], 0, 420, M_PLATE, M_PLATES)
WEB = prism2("FlangeWeb", [(MX + 246, 0), (MX + 260, 0), (MX + 260, 112), (MX + 246, 112)], 0, 420, M_PLATE, M_PLATES)
# bead (fills the groove, grows up from the root), slag crust over it
BEAD = prism2("Bead", [(MX - 3, 0), (MX + 3, 0), (MX + 28, 45), (MX + 32, 49), (MX + 20, 54), (MX, 55), (MX - 20, 54), (MX - 32, 49), (MX - 28, 45)], 0, 420, M_BEAD, M_BEADS)
BEAD.location = (0, 0, -45)
bake_scale(BEAD, lambda t: (1.0, 1.0, max(0.001, bead_s(t))))
SLAG = prism2("Slag", [(MX - 33, 4), (MX - 20, 9.3), (MX, 10.3), (MX + 20, 9.3), (MX + 33, 4), (MX + 36, 6.5), (MX + 21, 13.5), (MX, 15), (MX - 21, 13.5), (MX - 36, 6.5)], 0, 420, M_SLAG, M_SLAG)
windows(SLAG, [(0, T_IN), (T_CRUST, DUR + 1)])
bake_scale(SLAG, lambda t: (1.0, 1.0, 1.0 if t < T_IN else ease((t - T_CRUST) / 0.4)))
glow(B_SLAG, [(0, 0), (T_CRUST - 0.05, 0), (cue("slag"), 2.0), (cue("slag") + 0.9, 2.0), (cue("slag") + 1.4, 0)])
# rod: core / flux / coat, cut at y = 0, origin at the tip, scale z = length
ROD = empty("Rod", (MX, 0, 12))
L_ROD = 260.0
CORE = half_rev("RodCore", rrect(0.01, 6.0, 3.0, L_ROD, 0.4), M_CORE, sec=M_CORES); par(CORE, ROD)
FLUX = half_rev("RodFlux", rrect(6.0, 11.0, 0.0, L_ROD - 4, 0.6), M_FLUX, sec=M_FLUXS); par(FLUX, ROD)
COAT = half_rev("RodCoat", rrect(11.0, 12.6, 0.0, L_ROD - 4, 0.3), M_COAT, sec=M_COATS); par(COAT, ROD)
bake_loc(ROD, lambda t: (MX, 0, rod_tip(t)))
bake_scale(ROD, lambda t: (1.0, 1.0, rod_len(t)))
for b_, w_ in ((B_CORES, "rod"), (B_FLUXS, "flux"), (B_COATS, "waterproof")):
    glow(b_, [(0, 0)] + pulse(cue(w_), 0.45, hold=1.0))
glow(B_CORE, [(0, 0)] + pulse(cue("rod"), 0.4, hold=1.0))
# current beads down the core (touch -> arc)
CUR_P = Path([Vector((MX - 2.5, -1.0, 250)), Vector((MX - 2.5, -1.0, 14))])
cur_beads = beads("CurBead", CUR_P, 8, 2.0, M_CUR, [(cue("current") - 0.2, cue("its"))], 140.0)
# arc (tapered column) + pool + light
bm = bmesh.new(); add_cyl(bm, 6.0, 1.0, "Z", (0, 0, 0.5), 20, 0, r2=2.6)
ARCM = mesh_obj("ArcMacro", bm, M_ARC); ARCM.location = (MX, 0, 0)
_fm = flicker(5, 0.75, 1.25)
bake_scale(ARCM, lambda t: (_fm[min(FRAMES - 1, int(t * FPS))], _fm[min(FRAMES - 1, int(t * FPS))], max(0.5, rod_tip(t) - 0.5)))
windows(ARCM, ARC_M)
POOL = obj_from("Pool", sphere_mesh("Pool", 1.0, 3), M_POOL, loc=(MX, 0, -1)); POOL.scale = (15, 15, 4.5)
windows(POOL, ARC_M)
ARCLM, ARCLDM = point("ArcLightMacro", (MX, -30, 16), 0.0, (0.75, 0.88, 1.0), radius=4.0)
_fl1 = flicker(6, 0.6, 1.0)
bake_scalar(ARCLDM, "energy", [(9.0e4 * _fl1[i] if iv(TS[i], ARC_M) else 0.0) for i in range(FRAMES)])
POOLL, POOLLD = point("PoolLight", (MX, -20, 6), 0.0, MOLT, radius=6.0)
bake_scalar(POOLLD, "energy", [(2.5e4 if iv(t, ARC_M) else (2.5e4 * max(0, 1 - (t - T_H2 - 0.6) / 2.0) if T_H2 + 0.6 <= t < T_COLD + 0.4 else 0.0)) for t in TS])
# gas bubble around the arc
BUBM = obj_from("GasBubble", sphere_mesh("GasBubble", 1.0, 4), M_BUBBLE, loc=(MX, 0, 16))
bake_scale(BUBM, lambda t: tuple(max(0.01, bub_r(t) * k * (1 + 0.04 * math.sin(9 * t + i))) for i, k in enumerate((1.05, 1.0, 0.92))))
bake_loc(BUBM, lambda t: (MX, 0, 4 + 0.75 * max(0.0, bub_r(t))))
E_BUBBLE.inputs["Color"].keyframe_insert("default_value", frame=1)
for t_, c_ in ((cue("explode") - 0.05, (0.55, 0.90, 1.0)), (cue("explode") + 0.05, (1.0, 0.30, 0.24)), (T_IN - 0.1, (1.0, 0.30, 0.24)), (T_IN, (0.55, 0.90, 1.0))):
    E_BUBBLE.inputs["Color"].default_value = (*c_, 1); E_BUBBLE.inputs["Color"].keyframe_insert("default_value", frame=F(t_))
# steam beads: boil off the arc to the bubble wall, then detached bubbles rise
rnd = random.Random(12); STEAM = []
st_me = sphere_mesh("SteamBead", 1.6, 2)
for k in range(28):
    a = rnd.uniform(0, 2 * math.pi); ph = rnd.uniform(0, 1); sp = rnd.uniform(0.8, 1.3)
    o = obj_from(f"Steam{k}", st_me, M_STEAM)
    def fn(t, a=a, ph=ph, sp=sp):
        u = (t * 0.9 * sp + ph) % 1.0; rr = max(2.0, bub_r(t)) * 0.9 * u
        return (MX + rr * math.cos(a), -2.0 - 2.0 * abs(math.sin(a)), 8 + rr * 0.8 * abs(math.sin(a)) + 18 * u)
    bake_loc(o, fn); windows(o, [(T_ARC2, T_IN), (T_BOIL, T_TRAP), (T_SPARK + 0.2, T_H2)]); STEAM.append(o)
RISE = []
for k in range(10):
    ph = k / 10.0; o = obj_from(f"Rise{k}", sphere_mesh(f"Rise{k}", 4.0 + 2.5 * (k % 3), 3), M_BUBBLE)
    def fn(t, ph=ph, k=k):
        u = (t * 0.45 + ph) % 1.0
        return (MX + 8 * math.sin(6 * u + k) + (k % 3 - 1) * 10, -6.0, 40 + 260 * u)
    bake_loc(o, fn); windows(o, [(T_ARC2, T_IN), (T_BLOW, T_BUT)]); RISE.append(o)
# flux smoke (particles from the rod tip) + outward arrows ("holds the sea back")
SMK = obj_from("FluxSmokeEmit", sphere_mesh("FluxSmokeEmit", 3.0, 1), M_STEAM, loc=(MX, -4, 14))
pm_smk = fx.particles(SMK, "dust", F(T_FLUX2) - 3, F(T_THE14), count=500)
if pm_smk:
    ps = pm_smk.particle_system.settings; ps.normal_factor = 14; ps.object_align_factor = (0, 0, 22); ps.lifetime = 50; ps.particle_size = 1.4
    ps.effector_weights.gravity = 0.0; ps.brownian_factor = 3.0
    ps.instance_object.data.materials[0] = mat("SmokeDot", (0.62, 0.62, 0.60), rough=0.9)[0]
bm = bmesh.new()
for ang in (0, 45, 135, 180):
    a = DEG(ang); add_arrow(bm, (MX + 36 * math.cos(a), 26 + 36 * math.sin(a)), (math.cos(a), math.sin(a)), 30, 9, y=-40)
ARRB = mesh_obj("BubbleArrows", bm, M_ARROWC)
glow(B_ARROWC, [(0, 0)] + pulse(T_BACK - 0.2, 6.0, hold=0.9))
windows(ARRB, [(T_BACK - 0.3, T_THE11)])
# H / O beads out of the bubble toward the flange, then the pocket
HO_P = Path(chaikin([Vector((MX, -3, 42)), Vector((MX + 30, -3, 80)), Vector((MX + 90, -3, 104)), Vector((MX + 160, -3, 106))], 2))
hb = beads("HBead", HO_P, 9, 2.6, M_HB, [(T_BUT + 0.6, T_SPARK)], 70.0)
ob = beads("OBead", HO_P, 5, 3.2, M_OB, [(T_BUT + 0.9, T_SPARK)], 62.0)
POCK = obj_from("GasPocket", sphere_mesh("GasPocket", 1.0, 4), M_POCKET, loc=(MX + 160, 0, 106))
bake_scale(POCK, lambda t: (max(0.01, 80 * ease((t - T_TRAP + 0.3) / 2.0)), max(0.01, 80 * ease((t - T_TRAP + 0.3) / 2.0)), max(0.01, 14 * ease((t - T_TRAP + 0.3) / 2.0))))
windows(POCK, [(T_TRAP - 0.3, T_SPARK + 0.05)])
FLASHM = obj_from("FlashMacro", sphere_mesh("FlashMacro", 1.0, 3), M_FLASH, loc=(MX + 160, -10, 100))
bake_scale(FLASHM, lambda t: (max(0.01, 75 * ease((t - T_SPARK) / 0.18) * (1 - ease((t - T_SPARK - 0.25) / 0.35))),) * 3)
windows(FLASHM, [(T_SPARK, T_SPARK + 1.0)])
FLM, FLDM = point("FlashLightMacro", (MX + 150, -60, 100), 0.0, (1.0, 0.6, 0.25), radius=30)
bake_scalar(FLDM, "energy", [(3.0e6 * max(0.0, 1 - (t - T_SPARK) / 1.0) if T_SPARK <= t < T_SPARK + 1.0 else 0.0) for t in TS])
SPKM = obj_from("SparkEmitMacro", sphere_mesh("SparkEmitMacro", 2.0, 1), M_ARC, loc=(MX, -4, 8))
pm_spkm = fx.particles(SPKM, "sparks", F(T_SPARK) - 1, F(T_SPARK) + 8, count=400)
if pm_spkm:
    ps = pm_spkm.particle_system.settings; ps.normal_factor = 260; ps.lifetime = 14; ps.particle_size = 1.0; ps.effector_weights.gravity = 0.2
    ps.instance_object.data.materials[0] = M_SPARKD
# rigid: debris knocked off the flange by the blast falls onto the plate
DEB = []; rnd = random.Random(21)
for j in range(10):
    o = rbox(f"Debris{j}", -4, 4, -3, 3, -2, 2, 0.8, M_DEBRIS)
    o.location = (MX + 90 + 14 * j + rnd.uniform(-4, 4), rnd.uniform(4, 40), 104 - rnd.uniform(0, 4)); o.rotation_euler = (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))
    DEB.append(o); windows_r(o, [(T_SPARK, T_H2)])
DCOL = box("DebrisCollider", MX + 28, MX + 246, -20, 120, -10, 0, M_PLATE); DCOL.hide_render = True
center_origin(DCOL)
fx.rigid(DEB, passive=[DCOL], mass=0.2, friction=0.7, bounce=0.2)
try:
    scene.rigidbody_world.effector_weights.gravity = 0.75              # under water: slower fall
    scene.rigidbody_world.substeps_per_frame = 20
    DCOL.rigid_body.collision_shape = "BOX"; DCOL.rigid_body.collision_margin = 0.3
    for o in DEB: o.rigid_body.collision_shape = "BOX"; o.rigid_body.collision_margin = 0.2
except Exception as e: print("[fx] rigid world tweak skipped", e)
for o in DEB:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_SPARK) + 1)
        linearize(o)
    except Exception as e: print("[fx] debris kinematic key skipped", e)
# hydrogen dots into the bead section, quench wash, cracks
rnd = random.Random(31); HD = []
hd_me = sphere_mesh("HDot", 1.3, 2)
for k in range(30):
    while True:
        x_ = rnd.uniform(-26, 26); z_ = rnd.uniform(-42, 8)
        if abs(x_) < 3 + (z_ + 45) * 25 / 45 - 1.5: break
    o = obj_from(f"HDot{k}", hd_me, M_HDOT, loc=(MX + x_, -0.8, z_)); HD.append(o)
    t0 = T_H2 + 0.6 + 0.06 * k
    bake_loc(o, lambda t, x_=x_, z_=z_, t0=t0: (MX + x_ * min(1.0, 0.3 + 0.7 * ease((t - t0) / 0.6)), -0.8, z_ + 60 * (1 - ease((t - t0) / 0.6))))
    windows(o, [(t0, T_FOR2)])
glowc(B_BEADS, [(0, 0.5, MOLT), (T_IN - 0.01, 0.5, MOLT), (T_IN, 0, MOLT), (T_MELT, 1.0, MOLT), (T_THE14 - 0.3, 0.6, MOLT), (T_THE14, 0, MOLT),
                (T_BUT, 0.5, MOLT), (T_H2, 0.5, MOLT), (T_COLD - 0.1, 0.5, MOLT), (cue("quenches") + 0.1, 1.2, (0.30, 0.80, 1.0)),
                (cue("quenches") + 0.9, 0.35, (0.30, 0.80, 1.0)), (T_FOR2, 0, (0.30, 0.80, 1.0))])
glowc(B_BEAD, [(0, 0, MOLT), (T_MELT - 0.01, 0, MOLT), (T_MELT, 1.5, MOLT), (T_THE14, 0, MOLT)])
bm = bmesh.new(); rnd = random.Random(41)
for k in range(5):
    x_ = rnd.uniform(-18, 18); z_ = rnd.uniform(-30, 0); pts = [(x_, z_)]
    for i in range(4): x_ += rnd.uniform(-5, 5); z_ += rnd.uniform(3, 7); pts.append((x_, z_))
    add_poly(bm, [Vector((MX + px, -0.9, pz)) for px, pz in pts], 0.55, 6)
CRK = mesh_obj("Cracks", bm, M_CRACK)
glow(B_CRACK, [(0, 0), (T_BRIT - 0.1, 0), (T_BRIT + 0.2, 8), (T_FOR2, 8)])
windows(CRK, [(T_BRIT - 0.1, T_FOR2)])
bm = bmesh.new()
for x_ in (-110, 110):
    add_arrow(bm, (MX + x_, 30), (-x_ / abs(x_), -0.35), 50, 12, y=-30)
ARRQ = mesh_obj("QuenchArrows", bm, M_ARROWC2)
glow(B_ARROWC2, [(0, 0)] + pulse(T_COLD, 6.0, hold=1.0))
windows(ARRQ, [(T_COLD - 0.1, T_BRIT)])

# ================= (S2) dry habitat on the pipeline at x 1800 =================
HX = 1800.0
HAB = empty("Habitat", (0, 0, 0))
def hab_z(t):
    if t < T_SEAL: return 380.0
    return 380.0 * (1 - ease((t - T_SEAL) / 1.0))
HX0, HX1, HY0, HY1, HZ1, TH = HX - 170, HX + 170, -40.0, 200.0, 280.0, 8.0
hab_parts = [box("HabBack", HX0, HX1, HY1 - TH, HY1, 0, HZ1, M_HAB), box("HabRoof", HX0, HX1, HY0, HY1, HZ1 - TH, HZ1, M_HAB)]
for nm, xa, xb in (("HabEndL", HX0, HX0 + TH), ("HabEndR", HX1 - TH, HX1)):
    o = box(nm, xa, xb, HY0, HY1, 0, HZ1, M_HAB); hab_parts.append(o)
    ct = cyl(nm + "Hole", PR + 2, 40, "X", ((xa + xb) / 2, PY, PZ), None, seg=48); ct.hide_render = True; ct.display_type = "WIRE"
    boolean(o, ct)
# front cut edges (frame) in the section colour + stiffener ribs + hatch on the roof
for nm, x0_, x1_, z0_, z1_ in (("FrameL", HX0, HX0 + TH, 0, HZ1), ("FrameR", HX1 - TH, HX1, 0, HZ1), ("FrameT", HX0, HX1, HZ1 - TH, HZ1)):
    hab_parts.append(box("Hab" + nm, x0_, x1_, HY0 - 1, HY0, z0_, z1_, M_HABS))
for k in range(5):
    xk = HX0 + 40 + 65 * k; hab_parts.append(box(f"HabRib{k}", xk, xk + 6, HY1, HY1 + 8, 0, HZ1, M_HAB))
hab_parts.append(cyl("HabHatch", 32, 14, "Z", (HX + 90, 80, HZ1 + 7), M_HAB, seg=32))
for k, (xa, xb) in enumerate(((HX0 + 10, HX - 10), (HX + 10, HX1 - 10))):
    hab_parts.append(seg_obj(f"HabSling{k}a", (xa, 40, HZ1), (HX, 80, HZ1 + 220), 1.2, M_RAIL)); hab_parts.append(seg_obj(f"HabSling{k}b", (xb, 160, HZ1), (HX, 80, HZ1 + 220), 1.2, M_RAIL))
hab_parts.append(seg_obj("HabWire", (HX, 80, HZ1 + 220), (HX, 80, HZ1 + 2400), 1.6, M_RAIL))
hab_parts.append(torus("HabHook", 7, 2, M_RAIL, (HX, 80, HZ1 + 226)))
for k in range(3):
    hab_parts.append(cyl(f"HabPort{k}", 13, 4, "Y", (HX - 110 + 110 * k, HY1 + 6, 210), M_VISOR, seg=24))
SEALS = []
for xs in (HX0 - 4, HX1 + 4):
    o = torus(f"HabSeal{int(xs)}", PR + 3, 3.5, M_SEAL, (xs, PY, PZ)); o.rotation_euler = (0, DEG(90), 0); SEALS.append(o); hab_parts.append(o)
glow(B_SEAL, [(0, 0)] + pulse(T_PIPE - 0.1, 4.0, hold=1.2))
hab_parts.append(box("HabGrate", HX0 + TH, HX1 - TH, HY0, HY1 - TH, 8, 10, M_GRATE))
for o in hab_parts:
    if o.parent is None: par(o, HAB)
bake_loc(HAB, lambda t: (0, 0, hab_z(t)))
glow(B_HAB, [(0, 0)] + pulse(cue("chamber"), 0.8, hold=0.8))
# gas hose from the surface into the roof, gold gas beads
GHOSE, _ = tube("GasHose", [(HX - 60, 60, HZ1 + 2), (HX - 70, 40, HZ1 + 120), (HX - 140, 0, HZ1 + 900)], 2.6, M_HOSE, seg=10)
par(GHOSE, HAB)
GAS_P = Path([Vector((HX - 140, -2, HZ1 + 900)), Vector((HX - 70, -2, HZ1 + 120)), Vector((HX - 60, -2, HZ1 - 10)), Vector((HX - 60, -2, 200))])
gb = beads("GasBead", GAS_P, 14, 3.5, M_GASB, [(T_BLOWG - 0.3, T_GAS5 + 0.6)], 240.0)
# water inside: level drops while the gas blows it out
HW = box("HabWater", HX0 + TH, HX1 - TH, HY0 + 1, HY1 - TH, 0, HZ1 - TH, M_HWATER)
def hw_s(t):
    if t < T_BLOWG: return 1.0
    return max(0.02, 1.0 - 0.98 * ease((t - T_BLOWG) / (cue("gas4") + 0.4 - T_BLOWG)))
bake_scale(HW, lambda t: (1, 1, hw_s(t)))
bake_loc(HW, lambda t: (0, 0, hab_z(t)))
windows(HW, [(0, T_GAS5 + 0.2)])
# welder inside (dry), arc + sparks, warm work light
HW_ARC = Vector((HX, PY - math.sqrt(PR * PR - 49) - 0.3, 62.0))
DV2 = diver("Welder2", (HX - 46.0, -30.0, 10.0), DEG(64), arc_pt=HW_ARC, fins=False)
ARC2W = [(T_WELDER - 0.3, cue("add"))]
ARC2 = obj_from("Arc2", sphere_mesh("Arc2", 1.6, 2), M_ARC, loc=HW_ARC + Vector((0, -0.6, 0)))
bake_scale(ARC2, lambda t, v=flicker(7, 0.6, 1.5): (v[min(FRAMES - 1, int(t * FPS))],) * 3)
windows(ARC2, ARC2W)
ARCL2, ARCLD2 = point("ArcLight2", HW_ARC + Vector((0, -10, 2)), 0.0, (0.70, 0.85, 1.0), radius=1.0)
_fl2 = flicker(8, 0.55, 1.0)
bake_scalar(ARCLD2, "energy", [(4.0e4 * _fl2[i] if iv(TS[i], ARC2W) else 0.0) for i in range(FRAMES)])
SPK2 = obj_from("SparkEmit2", sphere_mesh("SparkEmit2", 1.0, 1), M_ARC, loc=HW_ARC + Vector((0, -1.5, 0)))
pm_spk2 = fx.particles(SPK2, "sparks", F(T_WELDER) - 6, F(cue("add")), count=500)
if pm_spk2:
    ps = pm_spk2.particle_system.settings; ps.normal_factor = 120; ps.lifetime = 14; ps.particle_size = 0.35; ps.effector_weights.gravity = 1.0
    ps.instance_object.data.materials[0] = M_SPARKD
HLIT, HLITD = area("HabLight", (HX, 40, 262), 120, 0.0, (1.0, 0.85, 0.65), (HX, 60, 0))
bake_scalar(HLITD, "energy", [(9.0e4 * ease((t - cue("gas4")) / 0.8) if t >= cue("gas4") else 0.0) for t in TS])
# pressure arrows: cyan from the sea inward, gold from the gas outward (same size)
bm = bmesh.new()
for sx in (-1, 1):
    add_arrow(bm, (HX + sx * 330, 150), (-sx, 0), 120, 26, y=-60)
add_arrow(bm, (HX - 60, 520), (0, -1), 120, 26, y=-60)
ARRP = mesh_obj("SeaArrows", bm, M_ARROWC)
bm = bmesh.new()
for sx in (-1, 1):
    add_arrow(bm, (HX + sx * 30, 150), (sx, 0), 120, 26, y=-60)
add_arrow(bm, (HX + 60, 120), (0, 1), 120, 26, y=-60)
ARRG = mesh_obj("GasArrows", bm, M_ARROWG)
glow(B_ARROWC, pulse(cue("matches") - 0.2, 6.0, hold=1.6)[0:])
glow(B_ARROWG, [(0, 0)] + pulse(cue("matches") - 0.2, 6.0, hold=1.6))
windows(ARRP, [(cue("matches") - 0.3, T_WELDER)])
windows(ARRG, [(cue("matches") - 0.3, T_WELDER)])

# ================= (S3) topside: deck, DC machine, knife switch, gloved hand, cable down =================
TX = -5000.0
ZS = 0.0                                         # sea surface
bm = bmesh.new()
SN = 60
vg = [[bm.verts.new((TX - 3000 + 6000 * i / SN, -1500 + 9000 * j / SN, 0.0)) for j in range(SN + 1)] for i in range(SN + 1)]
for i in range(SN):
    for j in range(SN): bm.faces.new([vg[i][j], vg[i + 1][j], vg[i + 1][j + 1], vg[i][j + 1]])
SURF = mesh_obj("SeaSurface", bm, M_SURF)
dsp = SURF.modifiers.new("Waves", "DISPLACE"); tx_ = bpy.data.textures.new("WaveTex", "CLOUDS"); tx_.noise_scale = 0.9; dsp.texture = tx_; dsp.strength = 14.0
dsp.texture_coords = "GLOBAL"
try: SURF.modifiers.new("Sub", "SUBSURF").levels = 2; SURF.modifiers.move(1, 0)
except Exception: pass
_bs = bsdf_of(M_SURF); _bs.inputs["Metallic"].default_value = 0.0; _bs.inputs["Roughness"].default_value = 0.06
box("Hull", TX - 420, TX + 300, -10, 500, -160, 70, M_HULL)
box("Deck", TX - 430, TX + 310, -20, 510, 70, 82, M_DECK)
for k in range(4):
    xk = TX - 420 + 90 * k; seg_obj(f"RailPost{k}", (xk, -14, 82), (xk, -14, 180), 2.2, M_RAIL)
seg_obj("RailTop", (TX - 420, -14, 180), (TX - 150, -14, 180), 2.6, M_RAIL); seg_obj("RailMid", (TX - 420, -14, 130), (TX - 150, -14, 130), 1.8, M_RAIL)
seg_obj("RailBack", (TX - 420, 500, 180), (TX + 300, 500, 180), 2.6, M_RAIL)
rbox("CableReel", TX + 130, TX + 230, 120, 200, 82, 182, 6.0, M_HOSE)
rbox("WeldMachine", TX - 260, TX - 150, 60, 150, 82, 190, 3.0, M_MACH)
box("MachinePanel", TX - 250, TX - 160, 58, 60, 120, 180, M_PANEL)
for k, xz in enumerate(((TX - 230, 160), (TX - 180, 160))): cyl(f"Dial{k}", 9, 3, "Y", (xz[0], 56.5, xz[1]), M_RAIL, seg=24)
rbox("SwitchPanel", TX - 70, TX + 70, 60, 70, 100, 260, 2.0, M_PANEL)
box("ClipL", TX - 8, TX - 4, 48, 60, 220, 238, M_BLADE); box("ClipR", TX + 4, TX + 8, 48, 60, 220, 238, M_BLADE)
box("HingeL", TX - 8, TX - 4, 48, 60, 128, 142, M_BLADE); box("HingeR", TX + 4, TX + 8, 48, 60, 128, 142, M_BLADE)
BLADE = empty("Blade", (TX, 54, 135))
bl = box("BladeBar", -3.5, 3.5, -1.5, 1.5, 0, 98, M_BLADE); par(bl, BLADE)
kn = cyl("BladeKnob", 5, 26, "Y", (0, -14, 104), M_KNOB, seg=20); par(kn, BLADE)
bkn = seg_obj("BladeArm", (0, 0, 100), (0, -14, 104), 1.6, M_BLADE); par(bkn, BLADE)
def blade_ang(t):
    return DEG(-75) * (1 - ease((t - T_WELD2 + 0.15) / 0.3))     # open (tilted toward the camera) until "welding"
bake_rot(BLADE, lambda t: (blade_ang(t), 0, 0))
glow(B_BLADE, [(0, 0), (T_WELD2, 0), (T_WELD2 + 0.2, 1.5), (T_BUT, 1.5)])
LAMP = cyl("Lamp", 7, 4, "Y", (TX + 45, 58, 245), M_LAMP, seg=24)
colkeys(B_LAMP, [(0, (1.0, 0.15, 0.10)), (T_WELD2 + 0.1, (1.0, 0.15, 0.10)), (T_WELD2 + 0.15, (0.15, 1.0, 0.25))])
# gloved hand (teammate) on the knob: forearm from the right, follows the blade
HANDT = empty("TeamHand", (0, 0, 0))
def knob_world(t):
    a = blade_ang(t); p = Vector((0, -14, 104)); p.rotate(Euler((a, 0, 0)))
    return Vector((TX, 54, 135)) + p
gl_ = obj_from("TeamGlove", sphere_mesh("TeamGlove", 7.5, 3), M_GLOVE); gl_.scale = (1.4, 1.0, 1.0); par(gl_, HANDT)
fa_ = seg_obj("TeamForearm", (6, -2, -3), (90, -60, -70), 7.0, M_COVER); par(fa_, HANDT)
ua_ = seg_obj("TeamUpperArm", (90, -60, -70), (140, -40, -170), 8.5, M_COVER); par(ua_, HANDT)
cuff = seg_obj("TeamCuff", (5, -2, -3), (16, -9, -10), 8.0, M_GLOVE); par(cuff, HANDT)
bake_loc(HANDT, lambda t: tuple(knob_world(t) + Vector((10, -2, 0))))
# cable: machine -> switch -> over the side, into the sea
SCAB, SCAB_P = tube("SurfaceCable", [(TX - 150, 100, 110), (TX - 70, 90, 95), (TX, 50, 112), (TX + 10, 30, 90), (TX + 60, -18, 84), (TX + 90, -40, 60), (TX + 100, -60, -400)], 1.6, M_CABLE, seg=10)
SC_P = Path(SCAB_P)
sb = beads("SwitchBead", SC_P, 10, 2.4, M_CUR, [(T_WELD2 + 0.2, T_BUT)], 160.0)
# sky backdrop (sunset gradient)
_nt = M_SKY.node_tree; _b = bsdf_of(M_SKY)
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _sep = _nt.nodes.new("ShaderNodeSeparateXYZ"); _nt.links.new(_tc.outputs["Object"], _sep.inputs[0])
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = -100; _mr.inputs[2].default_value = 3000; _nt.links.new(_sep.outputs["Z"], _mr.inputs[0])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (1.0, 0.55, 0.28, 1); _cr.color_ramp.elements[1].color = (0.18, 0.24, 0.40, 1)
_nt.links.new(_mr.outputs[0], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Emission Color"]); _b.inputs["Emission Strength"].default_value = 1.0
_b.inputs["Base Color"].default_value = (0, 0, 0, 1)
box("SkyBackdrop", TX - 8000, TX + 8000, 7400, 7500, -500, 6000, M_SKY)
box("Platform", TX + 1200, TX + 2600, 5000, 5600, 0, 900, M_LEG)

# ================= water (volume) =================
def water_vol(name, x0, x1, y0, y1, z0, z1, scat=0.0007, absorb=0.0011):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    va = N.new("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value = (0.25, 0.70, 0.80, 1); va.inputs["Density"].default_value = absorb
    vs = N.new("ShaderNodeVolumeScatter"); vs.inputs["Color"].default_value = (0.20, 0.55, 0.70, 1); vs.inputs["Density"].default_value = scat
    try: vs.inputs["Anisotropy"].default_value = 0.55
    except Exception: pass
    ad = N.new("ShaderNodeAddShader"); L.new(va.outputs[0], ad.inputs[0]); L.new(vs.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs["Volume"])
    o = box(name, x0, x1, y0, y1, z0, z1, m)
    try: o.visible_shadow = True
    except Exception: pass
    return o
WVOL = water_vol("WaterVolume", -3200, 6200, -2000, 3200, -80, 2600)
WVOL3 = water_vol("WaterVolumeTop", TX - 3000, TX + 3000, -1500, 7500, -2500, -2, scat=0.0009, absorb=0.0012)
# the habitat interior is dry after the blow-down: a gas box inside the habitat cancels nothing in Cycles, so keep the interior bright with the work light instead

# ================= world + lights =================
fx.hdri("sunrise", strength=0.35, show_background=False)
try:
    w_ = scene.world.node_tree
    for n in w_.nodes:
        if n.type == "BACKGROUND" and tuple(n.inputs["Color"].default_value)[:3] == (0.02, 0.02, 0.03): n.inputs["Color"].default_value = (0.005, 0.03, 0.045, 1)
except Exception as e: print("world tint skipped", e)
for nm, loc, tgt, en in (("ShaftS0", (60, 250, 1500), (0, 40, 0), 6.0e7), ("ShaftS0b", (-500, 500, 1500), (-450, 300, 0), 3.5e7),
                         ("ShaftS1", (MX + 60, 200, 1300), (MX, 40, 0), 3.0e7), ("ShaftS2", (HX, 250, 1500), (HX, 60, 0), 1.6e8)):
    d_ = bpy.data.lights.new(nm, "SPOT"); d_.energy = en; d_.spot_size = DEG(34); d_.spot_blend = 0.6; d_.color = (0.65, 0.88, 1.0); d_.shadow_soft_size = 40
    o = bpy.data.objects.new(nm, d_); scene.collection.objects.link(o); o.location = loc; aim(o, tgt)
area("DiverFill", (220, -380, 160), 200, 4.0e5, (0.55, 0.80, 1.0), (-20, 0, 70))
area("MacroKey", (MX - 160, -260, 140), 160, 2.4e5, (0.80, 0.90, 1.0), (MX, 0, 10))
area("MacroRim", (MX + 220, 120, 160), 120, 1.2e5, (0.55, 0.85, 1.0), (MX, 0, 30))
area("HabFill", (HX + 300, -700, 300), 300, 5.0e6, (0.55, 0.80, 1.0), (HX, 60, 120))
# Rizky 6 Dec 2026: the habitat beat (52.6-63.5 s) read almost black; a warm work light inside + a front key make the chamber and welder readable
area("HabWork", (HX - 40, -60, 260), 140, 1.2e6, (1.0, 0.85, 0.60), (HX, 40, 90))
area("HabKey", (HX + 120, -420, 220), 220, 2.5e6, (0.85, 0.92, 1.0), (HX, 40, 120))
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.0; sun_d.angle = DEG(3); sun_d.color = (1.0, 0.80, 0.60)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (DEG(62), DEG(0), DEG(-150))
area("DeckKey", (TX + 150, -300, 420), 220, 3.0e5, (1.0, 0.88, 0.75), (TX, 50, 160))
fx.glare(threshold=1.0, strength=0.35, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
SHOTS = [
    (0.0, (110, -190, 98), (-22, 8, 70), 30),                                                  # hook: the diver welding the joint, sparks + bubbles
    (T_ARC2 - 0.01, (104, -165, 92), (-12, 8, 72), 30),
    (T_ARC2, (MX + 45, -235, 42), (MX, 0, 20), 40, "cut"),                                      # macro: the arc inside its gas bubble
    (T_IN - 0.01, (MX + 25, -195, 36), (MX, 0, 20), 40),
    (T_IN, (40, -190, 100), (-24, -10, 80), 34, "cut"),                                            # the diver's hand, holder, rod
    (T_ROD - 0.01, (34, -172, 96), (-22, -8, 78), 34),
    (T_ROD, (MX + 120, -215, 70), (MX, 0, 36), 40, "cut"),                                       # rod section: core, flux, coat
    (T_TOUCH - 0.01, (MX + 95, -200, 64), (MX, 0, 34), 40),
    (T_TOUCH, (MX + 30, -175, 32), (MX, 0, 16), 40, "cut"),                                     # touch, gap, arc
    (T_BOIL, (MX + 30, -200, 36), (MX, 0, 20), 40),
    (T_THE11 - 0.01, (MX + 35, -250, 44), (MX, 0, 22), 40),                                     # bubble grows (pull back)
    (T_THE11, (MX + 14, -230, 26), (MX, 0, 8), 40, "cut"),                                      # melt, bead, slag
    (T_THE14 - 0.01, (MX + 8, -210, 22), (MX, 0, 6), 40),
    (T_THE14, (190, -400, 170), (-60, -40, 120), 28, "cut"),                                      # DC: cable up from the diver
    (T_UP - 0.01, (150, -520, 520), (-150, -120, 480), 28),
    (T_UP, (TX + 140, -250, 210), (TX, 50, 165), 32, "cut"),                                    # topside: knife switch + hand
    (T_BUT - 0.01, (TX + 120, -225, 200), (TX, 50, 165), 32),
    (T_BUT, (MX + 95, -340, 74), (MX + 95, 0, 58), 30, "cut"),                                 # H + O beads up to the flange
    (T_SPARK - 0.01, (MX + 100, -315, 78), (MX + 100, 0, 62), 30),
    (T_SPARK, (MX + 100, -330, 78), (MX + 100, 0, 60), 30),
    (T_H2 - 0.01, (MX + 100, -345, 76), (MX + 100, 0, 58), 30),
    (T_H2, (MX + 4, -160, -2), (MX, 0, -14), 44, "cut"),                                        # bead section: H dots, quench, cracks
    (T_FOR2 - 0.01, (MX + 2, -145, -4), (MX, 0, -14), 44),
    (T_FOR2, (HX + 150, -560, 300), (HX, 60, 190), 28, "cut"),                                  # habitat lowers, seals, water out
    (T_GAS5 - 0.01, (HX + 110, -520, 260), (HX, 60, 165), 28),
    (T_GAS5, (HX, -720, 250), (HX, 60, 200), 28, "cut"),                                        # pressure arrows
    (T_WELDER - 0.01, (HX, -690, 240), (HX, 60, 195), 28),
    (T_WELDER, (HX + 130, -290, 125), (HX - 10, 30, 70), 32, "cut"),                            # welder works dry
    (T_ADD - 0.01, (HX + 115, -270, 118), (HX - 10, 30, 70), 32),
    (T_ADD, (155, -290, 120), (-28, 0, 80), 30, "cut"),                                         # danger montage on the diver
    (cue("commercial") - 0.01, (170, -330, 140), (-28, 0, 84), 30),
    (T_WOULD - 0.01, (240, -520, 300), (-30, 0, 160), 28),
    (T_WOULD, (200, -430, 170), (-20, 0, 90), 28, "cut"),                                       # CTA: wide, bubbles into the light
    (DUR, (240, -560, 210), (-20, 0, 100), 28),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(16.0, 0.04 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False; o_.visible_transmission = False
        except Exception: pass
emitter_off(SPK0, BUB0, SMK, SPKM, SPK2, *SNOW)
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
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 8; scene.cycles.transparent_max_bounces = 24; scene.cycles.volume_bounces = 1
try: scene.cycles.volume_step_rate = 4.0; scene.cycles.volume_max_steps = 256
except Exception: pass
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
else: fx.bake_rigid(max(1, F(T_SPARK) - 6), min(FRAMES, F(T_H2) + 2))
print("[fx] fluid not used: the sea is a volume everywhere; the gas bubble and the habitat water level are shaped meshes (clearer than a 4 s low-res Mantaflow shot)")

# ================= export =================
W2 = DV2["W"]
AP = {"arc": tuple(P_ARC + Vector((0, -2, 0))), "diver": tuple(DV["helmet"] + Vector((0, -6, 8))), "holder": tuple(DV["holder"]), "rod_s0": tuple(P_ARC.lerp(DV["holder"], 0.5)),
      "pipe": (220, PY - PR - 2, PZ + 10), "cable": (-125, -115, 140),
      "bubble": lambda t: (MX - 0.7 * max(4.0, bub_r(t)), -2, 4 + 0.75 * max(4.0, bub_r(t))), "arc_m": (MX, -2, 6),
      "core": lambda t: (MX - 3, -1, rod_tip(t) + 60), "flux": lambda t: (MX - 8.5, -1, rod_tip(t) + 40), "coat": lambda t: (MX + 11.8, -1, rod_tip(t) + 22),
      "steel": (MX - 120, -1, -25), "gap": (MX - 2, -2, 8), "weld": (MX + 12, -1, -12), "slag": (MX + 24, -1, 12), "pool": (MX + 14, -2, 2),
      "h2": lambda t: tuple(HO_P.at(HO_P.L * 0.35)), "o2": lambda t: tuple(HO_P.at(HO_P.L * 0.7)), "pocket": (MX + 160, -2, 100), "crack": (MX + 6, -1, -14),
      "switch": lambda t: tuple(knob_world(t)), "lamp": (TX + 45, 55, 245), "machine": (TX - 205, 58, 185), "scable": (TX + 96, -50, 40),
      "chamber": lambda t: (HX1 - 30, HY0, hab_z(t) + 240), "seal": (HX0 - 6, PY - PR - 4, PZ + 30), "gas_in": (HX - 70, -2, HZ1 + 140), "water_in": (HX - 100, HY0, 120),
      "welder": tuple(DV2["helmet"] + Vector((0, -6, 10))), "habitat": (HX1 - 20, HY0, 200), "seabed": (300, -150, 0)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "arc_s0": [[round(a, 3), round(min(b, DUR), 3)] for a, b in ARC0_WINS],
          "arc_macro": [[round(a, 3), round(min(b, DUR), 3)] for a, b in ARC_M], "arc_hab": [[round(a, 3), round(min(b, DUR), 3)] for a, b in ARC2W],
          "touch": round(T_TOUCH + 0.45, 3), "strike": round(T_ARC3, 3), "boil": round(T_BOIL, 3), "bubble_full": round(T_BACK + 0.4, 3),
          "melt": round(T_MELT, 3), "slag": round(T_CRUST, 3), "switch_on": round(T_WELD2, 3), "gases": round(T_BUT + 0.6, 3),
          "pocket": round(T_TRAP, 3), "blast": round(T_SPARK, 3), "debris_land": round(T_SPARK + 0.7, 3), "hdots": round(T_H2 + 0.6, 3),
          "quench": round(cue("quenches"), 3), "cracks": round(T_BRIT, 3), "hab_land": round(T_SEAL + 1.0, 3), "seals": round(T_PIPE, 3),
          "blow": [round(T_BLOWG, 3), round(cue("gas4") + 0.4, 3)], "shock": round(cue("shock"), 3), "boom": round(cue("explosions"), 3), "bends": round(cue("bends"), 3)}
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
