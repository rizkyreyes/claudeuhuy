# How ancient Persia brought water across the desert with no pumps (3d-120 persian-qanat-3d): "In the Iranian desert, water flows through tunnels underground, and nobody pumps it."
# Sets (1 unit = 1 cm, illustrative, not to scale, no people, no animals, no brands, no text in 3D):
#   MAIN    (x = -7000..7000) desert cross-section cut at y = 0: mountain foot (-x), aquifer, mother well + windlass, gently sloping tunnel,
#           shafts with crater rings, daylight point, field channel, crops, mud-brick village (+x). Front cap only for the sky shots.
#   WHATIF  (x = 20000 / 24000) STEEP tunnel block (fast red water, roof chunks fall) and FLAT block (still grey-green water).
#   DEEP    (x = 40000) tall soil column cut open around the > 300 m Gonabad mother well, for a dive down.
#   PLAIN   (x = 80000) big desert: a long line of crater rings receding to the mountains + many parallel lines.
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
# ---------- word cues, chained: next occurrence after the previous cue ----------
norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())
_last = [-1.0]
def TA(word):
    for w in WORDS:
        t = round(VO + w["start"], 3)
        if t > _last[0] + 0.01 and norm(w["text"]) == norm(word):
            _last[0] = t; return t
    raise ValueError(f'cue "{word}" after {_last[0]} not found')
CUES, _seen = [], {}
for w in WORDS:                                    # every word is a cue: "tunnel", "tunnel2", "tunnel3", ...
    n = norm(w["text"]); _seen[n] = _seen.get(n, 0) + 1
    CUES.append((n if _seen[n] == 1 else f"{n}{_seen[n]}", w["text"]))
C = {}
for name, word in CUES: C[name] = TA(word)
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
CL = coll("PersianQanat")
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
def elbow_pts(corners, rad=4.0):
    P = [Vector(c) for c in corners]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        out += [b + (a - b).normalized() * rad, b + (c - b).normalized() * rad]
    out.append(P[-1]); return chaikin(out, 3)

# ================= materials (this episode) =================
def mask_x_mat(name, rgb, emit_rgb, x_min, val_name, rough=0.6, tex=None):
    """emission keyed by VALUE val_name, only where world X > x_min (e.g. the roof deck over the warm attic)."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    if tex: L.new(tex(nt), b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    msk = MATH(nt, "GREATER_THAN", sep.outputs["X"], x_min); v = VALUE(nt, val_name, [(0, 0.0)])
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); L.new(MATH(nt, "MULTIPLY", msk, v), b.inputs["Emission Strength"])
    return m, v
def shingle_tex(nt):
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); br = N.new("ShaderNodeTexBrick"); L.new(tc.outputs["Object"], br.inputs["Vector"])
    br.inputs["Scale"].default_value = 0.06; br.inputs["Mortar Size"].default_value = 0.03
    br.inputs["Color1"].default_value = (0.16, 0.15, 0.15, 1); br.inputs["Color2"].default_value = (0.22, 0.20, 0.19, 1); br.inputs["Mortar"].default_value = (0.05, 0.05, 0.05, 1)
    return br.outputs["Color"]
def stain_mat(name, base, cx, cz, val_name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    b.inputs["Roughness"].default_value = 0.8
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.05; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    dx = MATH(nt, "SUBTRACT", sep.outputs["X"], cx); dz = MATH(nt, "SUBTRACT", sep.outputs["Z"], cz)
    r = MATH(nt, "ADD", MATH(nt, "SQRT", MATH(nt, "ADD", MATH(nt, "MULTIPLY", dx, dx), MATH(nt, "MULTIPLY", dz, dz))), MATH(nt, "MULTIPLY", nz.outputs["Fac"], 18.0))
    sr = VALUE(nt, val_name, [(0, 0.0)])
    fac = MATH(nt, "MULTIPLY", MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", MATH(nt, "ADD", sr, 9.0), r), 0.1, clamp=True), MATH(nt, "GREATER_THAN", sr, 0.5))
    L.new(mix_rgb(nt, fac, base, (0.38, 0.33, 0.26)), b.inputs["Base Color"])
    return m, sr


# =====================================================================================================
# ================= persian-qanat-3d =================
# =====================================================================================================
EXT = fx.extensions()
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
random.seed(19)
WHITE = (1.0, 1.0, 1.0)
BROWN = (0.36, 0.22, 0.10)
EMITTERS = []
WX, WX2, DX, PX = 20000.0, 24000.0, 40000.0, 200000.0

# ---------- generic helpers (this episode) ----------
def noise_mat(name, c1, c2, scale, rough=0.8, bump=0.0, detail=8.0):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(mix_rgb(nt, nz.outputs["Fac"], c1, c2), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Emission Color"].default_value = (*GOLD, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
def flow_water(name, deep, glow_rgb, strength, axis="Y", speed=60.0, sign=1.0, keys=None):
    """dark glossy water with bright streaks that drift along an axis (Mapping location keyed linear over the whole video)."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    b.inputs["Base Color"].default_value = (*deep, 1); b.inputs["Roughness"].default_value = 0.04
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (0.012, 0.004, 0.012) if axis == "Y" else (0.004, 0.012, 0.012)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7.0; nz.inputs["Detail"].default_value = 8.0; L.new(mp.outputs[0], nz.inputs["Vector"])
    try: nz.inputs["Distortion"].default_value = 1.5
    except Exception: pass
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.60; cr.color_ramp.elements[1].position = 0.70; L.new(nz.outputs["Fac"], cr.inputs[0])
    b.inputs["Emission Color"].default_value = (*glow_rgb, 1)
    sv = N.new("ShaderNodeValue"); sv.outputs[0].default_value = strength
    if keys: keyval(sv.outputs[0], keys)
    L.new(MATH(nt, "MULTIPLY", cr.outputs[0], sv.outputs[0]), b.inputs["Emission Strength"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    loc = mp.inputs["Location"]; i = 1 if axis == "Y" else 0
    prefs.keyframe_new_interpolation_type = "LINEAR"
    for fr, v in ((1, 0.0), (FRAMES, -sign * speed * DUR * (0.004))):
        loc.default_value[i] = v; loc.keyframe_insert("default_value", index=i, frame=fr)
    prefs.keyframe_new_interpolation_type = "BEZIER"
    return m, sv
def ghost(name, rgb, alpha=0.18, strength=2.5):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = strength
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
    L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m, mx
def prism_xz(name, pts, y0, y1, m_):
    """extrude a 2D polygon given in (x, z) along Y from y0 to y1."""
    bm = bmesh.new()
    f0 = [bm.verts.new((x, y0, z)) for x, z in pts]; f1 = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    bm.faces.new(f0[::-1]); bm.faces.new(f1)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((f0[i], f0[j], f1[j], f1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_)
def prism_yz(name, pts, x0, x1, m_):
    bm = bmesh.new()
    f0 = [bm.verts.new((x0, y, z)) for y, z in pts]; f1 = [bm.verts.new((x1, y, z)) for y, z in pts]
    n = len(pts); bm.faces.new(f0[::-1]); bm.faces.new(f1)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((f0[i], f0[j], f1[j], f1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_)
def add_sector(bm, cx, cz, r0, r1, a0, a1, y0, y1, seg=3, axis="Y", mi=0):
    """annular sector (voussoir / arch ring) in the XZ plane (axis Y) or YZ plane (axis X), extruded along the axis."""
    ring_in, ring_out = [], []
    for k in range(seg + 1):
        a = a0 + (a1 - a0) * k / seg
        ring_in.append((cx + r0 * math.cos(a), cz + r0 * math.sin(a))); ring_out.append((cx + r1 * math.cos(a), cz + r1 * math.sin(a)))
    pts = ring_out + ring_in[::-1]
    def V(u, w, d): return bm.verts.new((u, d, w) if axis == "Y" else (d, u, w))
    f0 = [V(u, w, y0) for u, w in pts]; f1 = [V(u, w, y1) for u, w in pts]
    n = len(pts); fs = [bm.faces.new(f0[::-1]), bm.faces.new(f1)]
    for i in range(n):
        j = (i + 1) % n; fs.append(bm.faces.new((f0[i], f0[j], f1[j], f1[i])))
    for f in fs: f.material_index = mi
def gable_roof(name, x0, x1, y0, y1, z0, h, m_, over=30):
    pts = [(x0 - over, z0), (x1 + over, z0), ((x0 + x1) / 2, z0 + h)]
    return prism_xz(name, pts, y0 - over, y1 + over, m_)
def house(name, x0, x1, y0, y1, z0, z1, m_wall, m_roof, m_dark, door=True, win_rows=1):
    w = box(name, x0, x1, y0, y1, z0, z1, m_wall)
    gable_roof(name + "Roof", x0, x1, y0, y1, z1, min(160.0, 0.35 * (x1 - x0)), m_roof)
    if door: box(name + "Door", (x0 + x1) / 2 - 45, (x0 + x1) / 2 + 45, y0 - 2, y0, z0, z0 + 210, m_dark)
    for r_ in range(win_rows):
        zw = z0 + 300 + 260 * r_
        if zw + 90 > z1: break
        for xw in (x0 + 0.22 * (x1 - x0), x1 - 0.22 * (x1 - x0)):
            box(name + f"Win{r_}_{int(xw)}", xw - 30, xw + 30, y0 - 2, y0, zw, zw + 90, m_dark)
    return w
def plane(name, x0, x1, y0, y1, z, m_=None):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]; bm.faces.new(vs)
    return mesh_obj(name, bm, m_)
def appear(o, t0, t1=None):
    windows(o, [(t0, t1 if t1 is not None else DUR + 1)])


# ---------- materials ----------
M_SAND, _ = noise_mat("Sand", (0.78, 0.60, 0.40), (0.70, 0.52, 0.33), 0.003, rough=0.9, bump=0.25)
M_SOILC, _ = noise_mat("SoilCut", (0.56, 0.41, 0.27), (0.43, 0.31, 0.20), 0.012, rough=0.95, bump=0.3)
M_ROCKM, _ = noise_mat("MountainRock", (0.36, 0.25, 0.17), (0.24, 0.17, 0.12), 0.0015, rough=0.9, bump=0.6)
M_MUD, _ = noise_mat("MudBrick", (0.74, 0.56, 0.38), (0.66, 0.49, 0.32), 0.03, rough=0.9, bump=0.2)
M_DARK, _ = mat("OpeningDark", (0.03, 0.025, 0.02), rough=0.9)
M_WOOD, _ = noise_mat("RoughWood", (0.30, 0.19, 0.10), (0.40, 0.27, 0.15), 0.05, rough=0.8)
M_ROPE, _ = mat("Rope", (0.55, 0.45, 0.30), rough=0.9)
M_BUCKET, _ = noise_mat("LeatherBucket", (0.25, 0.15, 0.08), (0.32, 0.20, 0.10), 0.2, rough=0.7)
M_FIELD, _ = noise_mat("WetField", (0.30, 0.22, 0.14), (0.24, 0.18, 0.11), 0.02, rough=0.9)
M_CROP, _ = noise_mat("Crops", (0.22, 0.42, 0.12), (0.32, 0.52, 0.16), 0.05, rough=0.8)
M_PALM, _ = noise_mat("PalmLeaf", (0.12, 0.26, 0.08), (0.20, 0.34, 0.10), 0.05, rough=0.8)
M_TRUNK, _ = noise_mat("PalmTrunk", (0.35, 0.25, 0.15), (0.28, 0.20, 0.12), 0.3, rough=0.9, bump=0.4)
M_ROCK, _ = noise_mat("Rock", (0.50, 0.42, 0.34), (0.40, 0.33, 0.27), 0.05, rough=0.9, bump=0.4)
M_SHRUB, _ = noise_mat("DryShrub", (0.36, 0.34, 0.18), (0.28, 0.26, 0.14), 0.1, rough=0.9)
M_WATER, SV_WATER = flow_water("WaterFlow", (0.035, 0.13, 0.14), CYAN, 1.8, "X", speed=70.0)
M_WFAST, SV_WFAST = flow_water("WaterFast", (0.10, 0.05, 0.04), RED, 2.0, "X", speed=400.0)
M_STAG, _ = mat("StagnantWater", (0.16, 0.20, 0.14), rough=0.08)
M_BEAD, B_BEAD = emit_mat("WaterBead", CYAN, 6.0)
M_RBEAD, _ = emit_mat("RedBead", RED, 6.0)
M_DULL, _ = mat("DullBead", (0.22, 0.26, 0.18), rough=0.2)
M_AIR, _ = emit_mat("AirBead", (0.92, 0.97, 1.0), 4.0)
M_VAP, _ = emit_mat("VapourBead", (1.0, 0.92, 0.85), 2.5)
M_GOLDE, B_GOLDE = emit_mat("GoldGlow", GOLD, 6.0)
M_WHITEE, _ = emit_mat("WhiteLine", WHITE, 4.0)
M_RED, _ = emit_mat("RedLine", RED, 8.0)
def add_glow(name, rgb):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = 0.0
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1, 1, 1, 1); ad = N.new("ShaderNodeAddShader")
    L.new(tr.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m, em.inputs["Strength"]
M_AQ, B_AQ = emit_mat("AquiferGlow", CYAN, 1.5); ST_AQ = B_AQ.inputs["Emission Strength"]
M_REDG, MX_REDG = ghost("GhostRed", RED, 0.45, 2.2)
M_EVAP, MX_EVAP = ghost("SurfaceWater", CYAN, 0.6, 3.0)
M_LAMP, _ = emit_mat("LampFlame", (1.0, 0.62, 0.25), 25.0)

# ---------- MAIN geometry ----------
KF = (1500.0 - 110.0) / 8900.0                     # alluvial fan slope (ground)
KT = 0.03                                          # tunnel slope: much gentler than the ground
H = 100.0                                          # tunnel height
ZB = -1700.0                                       # bottom of the section
YT = 140.0                                         # tunnel depth in y (cut at y = 0)
X0M, X1M = -7000.0, 7000.0
def zg(x):
    if x < -4500: z = 1500.0 + (-4500.0 - x) * 0.55
    elif x <= 4400: z = 1500.0 - (x + 4500.0) * KF
    else: z = 110.0
    return z + 10.0 * math.sin(x * 0.004)
def zt(x): return 100.0 + (4200.0 - x) * KT if x <= 4600 else 88.0 - (x - 4600.0) * 0.004
X_MW = -3600.0; W_MW = 90.0
X_DAY = next(x for x in range(-3000, 4600, 5) if zt(x) + H >= zg(x))   # tunnel roof meets the ground: open cut from here
X_FE = 4600.0                                      # floor meets the field level
SHAFTS = [X_MW + 700.0 * k for k in range(1, 20) if X_MW + 700.0 * k < X_DAY - 250]
W_SH = 60.0
def zwt(x): return min(zg(x) - 150.0, 560.0 + (-2600.0 - x) * 0.12)   # water table
print("X_DAY", X_DAY, "SHAFTS", SHAFTS)

T_AR = cue("around")                                # story restarts: no qanat yet
T_MW0, T_MW1 = cue("sank"), cue("mother") + 0.1    # mother well dug top-down
T_OC0, T_TUN0 = cue("dug"), cue("starting")        # open cut, then the tunnel from the fields back to the well
T_TUN1 = cue("mountains2") + 0.55
T_FLOW = cue("water4") - 0.1
def tdig(x): return T_TUN0 + (T_TUN1 - T_TUN0) * (X_DAY - x) / (X_DAY - X_MW)
def front_x(t): return X_DAY - (X_DAY - X_MW) * lin((t - T_TUN0) / (T_TUN1 - T_TUN0))

def column_cells(xa, xb, voids, top_mat=1):
    """solid z-intervals of one column [xa, xb] in [ZB, zg] minus voids (list of (z0, z1)); returns (z0, z1, is_top)."""
    ztop = zg((xa + xb) / 2); cells, z = [], ZB
    for v0, v1 in sorted(voids):
        v0, v1 = max(ZB, v0), min(ztop, v1)
        if v1 <= v0: continue
        if v0 > z: cells.append((z, v0, False))
        z = max(z, v1)
    if z < ztop: cells.append((z, None, True))
    return cells
def add_col(bm, xa, xb, y0, y1, z0, z1, top):
    """box column; if top, the top follows the ground at both edges (material 1 = sand)."""
    za, zb_ = (zg(xa), zg(xb)) if top else (z1, z1)
    v = [bm.verts.new(p) for p in ((xa, y0, z0), (xb, y0, z0), (xb, y1, z0), (xa, y1, z0), (xa, y0, za), (xb, y0, zb_), (xb, y1, zb_), (xa, y1, za))]
    fs = [bm.faces.new((v[0], v[3], v[2], v[1])), bm.faces.new((v[4], v[5], v[6], v[7])), bm.faces.new((v[0], v[1], v[5], v[4])),
          bm.faces.new((v[1], v[2], v[6], v[5])), bm.faces.new((v[2], v[3], v[7], v[6])), bm.faces.new((v[3], v[0], v[4], v[7]))]
    if top: fs[1].material_index = 1
edges = set(float(x) for x in range(int(X0M), int(X1M) + 1, 50))
for xs in SHAFTS: edges |= {xs - W_SH / 2, xs + W_SH / 2}
edges |= {X_MW - W_MW / 2, X_MW + W_MW / 2, float(X_DAY), X_FE}
EDGES = sorted(edges)
def voids_at(x):
    v = []
    if X_MW - W_MW / 2 <= x <= X_MW + W_MW / 2: v.append((zt(X_MW) - 40, zg(x) + 50))           # mother well
    if X_MW < x < X_DAY: v.append((zt(x), zt(x) + H))                                          # tunnel
    if X_DAY <= x < X_FE: v.append((zt(x), zg(x) + 50))                                         # open cut
    if x >= X_FE: v.append((zt(x), zg(x) + 50))                                                 # field channel (groove)
    for xs in SHAFTS:
        if abs(x - xs) < W_SH / 2: v.append((zt(x) + H - 1, zg(x) + 50))
    return v
bm = bmesh.new()
for xa, xb in zip(EDGES, EDGES[1:]):
    for z0, z1, top in column_cells(xa, xb, voids_at((xa + xb) / 2)): add_col(bm, xa, xb, 0.0, YT, z0, z1, top)
FRONT = mesh_obj("FrontSlab", bm, [M_SOILC, M_SAND])
bm = bmesh.new()
for xa, xb in zip(EDGES, EDGES[1:]):
    vz = [(zt((xa + xb) / 2), zg((xa + xb) / 2) + 50)] if (xa + xb) / 2 >= X_FE else []
    for z0, z1, top in column_cells(xa, xb, vz): add_col(bm, xa, xb, YT, 3200.0, z0, z1, top)
BACK = mesh_obj("BackSlab", bm, [M_SOILC, M_SAND])
# front cap: desert in front of the cut, only for the sky shots
bm = bmesh.new()
for xa, xb in zip(EDGES[::4], EDGES[4::4]):
    add_col(bm, xa, xb, -6000.0, 0.0, ZB, None, True)
CAP = mesh_obj("FrontCap", bm, [M_SOILC, M_SAND])
T_SKY0, T_SKY1 = cue("from") - 0.02, cue("and7") - 0.02
windows(CAP, [(T_SKY0, T_SKY1)])

# plugs (same soil, hidden when dug). Visible from T_AR; before T_AR the finished qanat is shown (hook + wide).
def plug_box(name, xa, xb, z0, z1, top, t_dug):
    bm = bmesh.new(); add_col(bm, xa, xb, 0.0, YT, z0, z1, top); o = mesh_obj(name, bm, [M_SOILC, M_SAND])
    windows(o, [(T_AR, t_dug)]); return o
zmw0, zmw1 = zt(X_MW) - 40, zg(X_MW)
for k in range(8):
    za = zmw1 - (zmw1 - zmw0) * k / 8; zb_ = zmw1 - (zmw1 - zmw0) * (k + 1) / 8
    plug_box(f"PlugMW{k}", X_MW - W_MW / 2, X_MW + W_MW / 2, zb_, za + (60 if k == 0 else 0), k == 0, T_MW0 + (T_MW1 - T_MW0) * (k + 1) / 8)
xs_seg = [x for x in EDGES if X_MW + W_MW / 2 <= x <= X_FE]
for i in range(0, len(xs_seg) - 1, 2):
    xa, xb = xs_seg[i], xs_seg[min(i + 2, len(xs_seg) - 1)]; xm = (xa + xb) / 2
    if xm >= X_DAY: plug_box(f"PlugOC{i}", xa, xb, zt(xm), zg(xm), True, T_OC0 + (T_TUN0 - T_OC0) * (X_FE - xm) / (X_FE - X_DAY))
    else: plug_box(f"PlugT{i}", xa, xb, zt(xm), zt(xm) + H, False, tdig(xm))
for k, xs in enumerate(SHAFTS):
    plug_box(f"PlugSh{k}", xs - W_SH / 2, xs + W_SH / 2, zt(xs) + H - 1, zg(xs), True, tdig(xs) + 0.05)

# water strip on the tunnel floor + field channel (glowing, moving), beads on top
def strip_bm(xa, xb, dz, y0=6.0, y1=YT - 6.0, n=120, zf=zt):
    bm = bmesh.new(); row0, row1 = [], []
    for i in range(n + 1):
        x = xa + (xb - xa) * i / n; z = zf(x) + dz
        row0.append(bm.verts.new((x, y0, z))); row1.append(bm.verts.new((x, y1, z)))
    for i in range(n): bm.faces.new((row0[i], row0[i + 1], row1[i + 1], row1[i]))
    return bm
WATER = mesh_obj("TunnelWater", strip_bm(X_MW - 40, 6900, 14.0), M_WATER)
windows(WATER, [(0, T_AR), (T_FLOW - 0.3, DUR + 1)])
WPATH = Path([Vector((x, 70.0, zt(x) + 18.0)) for x in range(int(X_MW), 6901, 100)])
BEADS = beads("FlowBead", WPATH, 70, 11.0, M_BEAD, [(0, T_AR), (T_FLOW, DUR + 1)], 260.0)
# seep beads dripping in from the aquifer in the collection zone
SEEP = []
for k in range(14):
    x = random.uniform(X_MW + 100, -1100); z1_ = zt(x) + H; z0_ = zt(x) + 16
    pth = Path([Vector((x, random.uniform(20, 120), z1_ - 2)), Vector((x, 70, z0_))])
    SEEP += beads(f"Seep{k}_", pth, 1, 7.0, M_BEAD, [(0, T_AR), (T_FLOW - 1.0, DUR + 1)], 60.0 + 30 * random.random())
# aquifer glow overlay on the cut face (water-bearing ground under the mountain foot)
bm = bmesh.new()                                   # water-bearing ground: glowing cyan hatch lines under the water table
for k in range(1, 15):
    xs_ = [x for x in range(int(X0M), -399, 50)]
    seg_pts = [(x, zwt(x) - 70 * k - 25 * math.sin(x * 0.003 + k)) for x in xs_]
    run = []
    for x, z in seg_pts:
        if z > ZB + 40 and z < zg(x) - 40 and not (X_MW - 60 < x < X_DAY and zt(x) - 30 < z < zt(x) + H + 30): run.append(Vector((x, -2.0, z)))
        else:
            if len(run) > 1: add_poly(bm, run, 3.5, 5)
            run = []
    if len(run) > 1: add_poly(bm, run, 3.5, 5)
AQ = mesh_obj("AquiferGlow", bm, M_AQ)
windows(AQ, [(0, T_AR), (cue("hiding") - 0.1, cue("dug") - 0.05), (cue("could2"), DUR + 1)])
keyval(ST_AQ, [(0, 0.35), (cue("hiding") - 0.1, 0.3), (cue("hiding") + 0.4, 4.0), (cue("so") + 0.8, 4.0), (cue("so") + 1.6, 1.5), (cue("dug"), 1.5), (cue("could2") - 0.1, 0.35)])
WT = poly_obj("WaterTableLine", [Vector((x, -2.5, zwt(x))) for x in range(int(X0M), -399, 100)], 6.0, M_BEAD, seg=6)
windows(WT, [(cue("hiding") - 0.1, cue("but") + 1.0)])

# crater (spoil) rings around every shaft: half ring behind the cut + front half for the sky shots
def ring_bm(cx, cy, cz, R, r, zs=0.45, segU=36, segV=10):
    bm = bmesh.new()
    rings = [[bm.verts.new((cx + (R + r * math.cos(2 * math.pi * k / segV)) * math.cos(2 * math.pi * i / segU),
                            cy + (R + r * math.cos(2 * math.pi * k / segV)) * math.sin(2 * math.pi * i / segU),
                            cz + zs * r * max(-0.2, math.sin(2 * math.pi * k / segV)))) for k in range(segV)] for i in range(segU)]
    for i in range(segU):
        a, b = rings[i], rings[(i + 1) % segU]
        for k in range(segV): bm.faces.new([a[k], a[(k + 1) % segV], b[(k + 1) % segV], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def half(bm, keep_back=True):
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=keep_back, clear_outer=not keep_back)
    return bm
RINGS = []
for k, xs in enumerate(SHAFTS + [X_MW]):
    R_ = 95.0 if xs != X_MW else 115.0; z_ = zg(xs) - 4
    t_on = tdig(xs) + 0.05 if xs != X_MW else T_MW0 + 0.4
    rb = mesh_obj(f"Ring{k}", half(ring_bm(xs, YT / 2, z_, R_, 48.0, zs=0.6)), M_SAND); windows(rb, [(0, T_AR), (t_on, DUR + 1)]); RINGS.append(rb)
    rf = mesh_obj(f"RingF{k}", half(ring_bm(xs, YT / 2, z_, R_, 48.0, zs=0.6), keep_back=False), M_SAND); windows(rf, [(T_SKY0, T_SKY1)])
# gold glow rings on the shafts (shaft beat)
T_SH = cue("shaft")
GRINGS = []
for k, xs in enumerate(SHAFTS):
    g_ = mesh_obj(f"GoldRing{k}", half(ring_bm(xs, YT / 2, zg(xs) + 6, 52.0, 6.0, zs=1.0, segV=6)), M_GOLDE)
    t0 = T_SH - 0.3 + 0.08 * k; windows(g_, [(t0, cue("from") - 0.05)]); GRINGS.append(g_)
    bake_scale(g_, lambda t, t0=t0: (1, 1, 1))
# windlass over the mother well (two posts, crossbar, rope, bucket)
YW0, YW1 = 15.0, YT - 15.0
WL = []
for yy in (YW0, YW1):
    WL.append(box(f"WPost{int(yy)}", X_MW - 85, X_MW - 70, yy - 7, yy + 7, zg(X_MW - 78) - 5, zg(X_MW) + 170, M_WOOD))
    WL.append(box(f"WPost2{int(yy)}", X_MW + 70, X_MW + 85, yy - 7, yy + 7, zg(X_MW + 78) - 5, zg(X_MW) + 170, M_WOOD))
WL.append(cyl("WBar", 9.0, YT + 10, "Y", (X_MW, YT / 2, zg(X_MW) + 165), M_WOOD))
WL.append(box("WTop", X_MW - 90, X_MW + 90, YW0 - 8, YW0 + 8, zg(X_MW) + 165, zg(X_MW) + 178, M_WOOD))
for o in WL: windows(o, [(0, T_AR), (cue("diggers") - 0.05, DUR + 1)])
def bucket(name, m_, mw=None):
    bm = bmesh.new(); add_cyl(bm, 22.0, 34.0, "Z", (0, 0, 0), seg=16, r2=17.0)
    o = mesh_obj(name, bm, m_)
    if mw:
        bw = bmesh.new(); add_cyl(bw, 18.0, 4.0, "Z", (0, 0, 12), seg=16); w = mesh_obj(name + "Water", bw, mw); par(w, o)
    return o
def rope_obj(name):
    bm = bmesh.new(); add_cyl(bm, 2.0, 1.0, "Z", (0, 0, -0.5), seg=6); return mesh_obj(name, bm, M_ROPE)
ZBAR = zg(X_MW) + 158
BK = bucket("Bucket", M_BUCKET); RP = rope_obj("Rope")
def bk_z(t):
    if t < cue("diggers"): return ZBAR - 60
    if t < T_MW1:                                    # bobbing while the well is dug
        dep = zmw1 - (zmw1 - zmw0) * lin((t - T_MW0) / (T_MW1 - T_MW0))
        return ZBAR - 40 - (ZBAR - 40 - dep) * 0.5 * (1 - math.cos(2 * math.pi * max(0.0, t - T_MW0) / 1.1))
    return ZBAR - 60
bake_loc(BK, lambda t: (X_MW, YT / 2, bk_z(t) - 17))
bake_loc(RP, lambda t: (X_MW, YT / 2, ZBAR))
bake_scale(RP, lambda t: (1, 1, max(1.0, ZBAR - bk_z(t))))
for o in (BK, RP): windows(o, [(0, T_AR), (cue("diggers") - 0.05, cue("dug") - 0.05)])
# red ghost bucket lifting water up the well ("instead of lifting the water up")
GB = bucket("GhostBucket", M_REDG, M_REDG); GR = rope_obj("GhostRope"); GR.data.materials[0] = M_REDG
T_LF0, T_LF1 = cue("lifting") - 0.15, cue("they") - 0.05
bake_loc(GB, lambda t: (X_MW, YT / 2, (zt(X_MW) + 10) + (ZBAR - 80 - zt(X_MW) - 10) * ease((t - T_LF0) / (T_LF1 - T_LF0)) - 17))
bake_loc(GR, lambda t: (X_MW, YT / 2, ZBAR))
bake_scale(GR, lambda t: (1, 1, max(1.0, ZBAR - ((zt(X_MW) + 10) + (ZBAR - 80 - zt(X_MW) - 10) * ease((t - T_LF0) / (T_LF1 - T_LF0))))))
for o in (GB, GR): windows(o, [(T_LF0, cue("dug") - 0.05)])
XB = []
for s in (-1, 1):
    XB.append(box(f"RedX{s}", -70, 70, -8, -4, -8, 8, M_RED)); XB[-1].location = (X_MW, 0, (zt(X_MW) + ZBAR) / 2); XB[-1].rotation_euler = (0, math.radians(45 * s), 0)
    windows(XB[-1], [(cue("up") + 0.1, cue("dug") - 0.05)])
# dig front: gold arrow pointing back toward the mountains + a small oil lamp at the face
AR_bm = bmesh.new(); add_arrow(AR_bm, (0, 0, 0), (-1, 0, 0), 260, 46, y=-4.0)
ARW = mesh_obj("DigArrow", AR_bm, M_GOLDE)
bake_loc(ARW, lambda t: (front_x(t) + 330, 0, zt(front_x(t)) + H + 90))
windows(ARW, [(cue("working") - 0.1, T_TUN1)])
LAMP = obj_from("DigLamp", sphere_mesh("LampM", 7.0, 1), M_LAMP)
bake_loc(LAMP, lambda t: (front_x(t) + 40, 110, zt(front_x(t)) + 45))
windows(LAMP, [(T_TUN0, T_TUN1 + 0.2)])
LMP, LMP_D = point("DigLampLight", (0, 0, 0), 2.0e4, (1.0, 0.7, 0.4), 6.0)
bake_loc(LMP, lambda t: (front_x(t) + 60, 80, zt(front_x(t)) + 55))
light_keys(LMP_D, [(0, 0.0), (T_TUN0 - 0.05, 0.0), (T_TUN0, 2.0e4), (T_TUN1 + 0.2, 2.0e4), (T_TUN1 + 0.25, 0.0)])
DIG_E = obj_from("DustDig", sphere_mesh("DustDigM", 30.0, 1), None)
bake_loc(DIG_E, lambda t: (front_x(t) - 20, 70, zt(front_x(t)) + 40))
pmd = fx.particles(DIG_E, "dust", F(T_TUN0), F(T_TUN1), count=300)
if pmd: ps = pmd.particle_system.settings; ps.particle_size = 3.0; ps.normal_factor = 90.0; ps.lifetime = 25; ps.effector_weights.gravity = 0.3
EMITTERS.append(DIG_E)
MW_E = obj_from("DustMW", sphere_mesh("DustMWM", 45.0, 1), None, (X_MW, YT / 2, zg(X_MW) + 20))
pmw = fx.particles(MW_E, "dust", F(T_MW0), F(T_MW1), count=300)
if pmw: ps = pmw.particle_system.settings; ps.particle_size = 4.0; ps.normal_factor = 120.0; ps.lifetime = 35; ps.effector_weights.gravity = 0.2
EMITTERS.append(MW_E)
# slope lines on the cut face: gold = tunnel floor, white dashed = ground
T_SL0, T_SL1 = cue("gently") - 0.1, cue("too") - 0.05
SLG = poly_obj("SlopeGold", [Vector((x, -3.0, zt(x) + 4)) for x in range(int(X_MW), int(X_DAY) + 1, 100)], 9.0, M_GOLDE, seg=6)
windows(SLG, [(T_SL0, T_SL1)])
bm = bmesh.new(); xd = X_MW
while xd < X_DAY:
    add_seg(bm, (xd, -3.0, zg(xd) + 14), (min(X_DAY, xd + 110), -3.0, zg(min(X_DAY, xd + 110)) + 14), 7.0, 6); xd += 190
SLW = mesh_obj("GroundDashed", bm, M_WHITEE); windows(SLW, [(cue("gentler") - 0.05, T_SL1)])
# air beads down a shaft + along the tunnel; dirt bucket up the same shaft (shaft beat)
XS_B = min(SHAFTS, key=lambda s: abs(s - (-100)))
T_AIR = cue("fresh") - 0.1
APATH = Path([Vector((XS_B, YT / 2, zg(XS_B) + 120)), Vector((XS_B, YT / 2, zt(XS_B) + H / 2)), Vector((XS_B - 700, YT / 2, zt(XS_B - 700) + H / 2))])
AIRB = beads("AirBead", APATH, 18, 8.0, M_AIR, [(T_AIR, cue("from") - 0.05)], 330.0)
WL2 = [box(f"SPost{s}", XS_B + 55 * s - 7, XS_B + 55 * s + 7, YW0 - 6, YW0 + 6, zg(XS_B) - 5, zg(XS_B) + 150, M_WOOD) for s in (-1, 1)]
WL2.append(cyl("SBar", 7.0, 130, "X", (XS_B, YW0, zg(XS_B) + 145), M_WOOD))
for o in WL2: windows(o, [(cue("every") - 0.05, DUR + 1)])
T_DB0, T_DB1 = cue("dirt") - 0.2, cue("buckets") + 0.25
DBK = bucket("DirtBucket", M_BUCKET, M_SOILC); DRP = rope_obj("DirtRope")
def dz_(t): return (zt(XS_B) + 12) + (zg(XS_B) + 70 - zt(XS_B) - 12) * ease((t - T_DB0) / (T_DB1 - T_DB0))
bake_loc(DBK, lambda t: (XS_B, YT / 2, dz_(t) - 17)); bake_loc(DRP, lambda t: (XS_B, YT / 2, zg(XS_B) + 140))
bake_scale(DRP, lambda t: (1, 1, max(1.0, zg(XS_B) + 140 - dz_(t))))
for o in (DBK, DRP): windows(o, [(cue("every") - 0.05, cue("from") - 0.05)])
SH_E = obj_from("DustShaft", sphere_mesh("DustShM", 35.0, 1), None, (XS_B + 70, YT / 2 + 30, zg(XS_B) + 30))
pms = fx.particles(SH_E, "dust", F(T_DB1), F(T_DB1 + 1.0), count=200)
if pms: ps = pms.particle_system.settings; ps.particle_size = 4.0; ps.normal_factor = 110.0; ps.lifetime = 30; ps.effector_weights.gravity = 0.3
EMITTERS.append(SH_E)
# evaporation beat: a ghost open channel on the surface dries up, vapour rises
T_EV0, T_EV1 = cue("and7") - 0.05, cue("one") - 0.05
def zs_ev(x): return zg(x) + 9
EVS = mesh_obj("SurfaceChannel", strip_bm(-1400, 1600, 0.0, 520.0, 760.0, 60, zs_ev), M_EVAP)
windows(EVS, [(T_EV0, T_EV1)])
keyval(MX_EVAP.inputs[0], [(T_EV0, 0.65), (cue("sun") - 0.1, 0.65), (cue("steal") + 0.5, 0.0)])
VAP = []
for k in range(26):
    x = random.uniform(-1300, 1500); y = random.uniform(530, 750)
    pth = Path([Vector((x, y, zs_ev(x))), Vector((x + random.uniform(-40, 40), y, zs_ev(x) + 700))])
    VAP += beads(f"Vap{k}_", pth, 1, 9.0, M_VAP, [(cue("sun") - 0.3, T_EV1)], 220.0 + 80 * random.random())
# fields: wet soil patch + crop rows that grow at "fields2", village + palms (red ghosts at "never")
box("FieldSoil", 4750, 6800, 200, 2800, 108, 113, M_FIELD)
bm = bmesh.new()
for row in range(11):
    y = 330 + row * 220
    for k in range(18):
        x = 4800 + k * 110; add_box(bm, x, x + 70, y - 25, y + 25, 0, 45)
CROPS = mesh_obj("Crops", bm, M_CROP); CROPS.location = (0, 0, 112)
T_GR = cue("fields2") - 0.1
bake_scale(CROPS, lambda t: (1, 1, 1.0 if t < T_AR else 0.06 + 0.94 * ease((t - T_GR) / 1.2)))
def village(name, m_wall, m_roof):
    bm = bmesh.new(); random.seed(77)
    for k in range(9):
        x0 = 5200 + (k % 3) * 520 + random.uniform(-60, 60); y0 = 3300 + (k // 3) * 560 + random.uniform(-80, 80)
        w, d, h = random.uniform(260, 380), random.uniform(240, 340), random.uniform(220, 330)
        add_box(bm, x0, x0 + w, y0, y0 + d, 110, 110 + h, 0)
        if k % 2: add_box(bm, x0 - 10, x0 + w + 10, y0 - 10, y0 + d + 10, 110 + h, 110 + h + 14, 1)
    random.seed(19)
    return mesh_obj(name, bm, [m_wall, m_roof])
VIL = village("Village", M_MUD, M_WOOD)
VILG = village("VillageGhost", M_REDG, M_REDG)
DOMES, DOMESG = [], []
random.seed(77)
for k in range(9):
    x0 = 5200 + (k % 3) * 520 + random.uniform(-60, 60); y0 = 3300 + (k // 3) * 560 + random.uniform(-80, 80)
    w, d, h = random.uniform(260, 380), random.uniform(240, 340), random.uniform(220, 330)
    if k % 2 == 0:
        for lst, m_ in ((DOMES, M_MUD), (DOMESG, M_REDG)):
            me = sphere_mesh(f"Dome{k}{m_.name}", 1.0, 3); o = obj_from(f"Dome{k}{m_.name}", me, m_, (x0 + w / 2, y0 + d / 2, 110 + h))
            o.scale = (w * 0.42, d * 0.42, min(w, d) * 0.38); lst.append(o)
random.seed(19)
T_NV0, T_NV1 = cue("never") - 0.1, T_AR - 0.05
for o in [VIL] + DOMES: windows(o, [(0, T_NV0), (T_NV1, DUR + 1)])
for o in [VILG] + DOMESG: windows(o, [(T_NV0, T_NV1)])
FIELDG = box("FieldGhost", 4750, 6800, 200, 2800, 113, 160, M_REDG); windows(FIELDG, [(T_NV0, T_NV1)])
windows(CROPS, [(0, T_NV0), (T_NV1, DUR + 1)])
for k, (x, y) in enumerate([(4650, 400), (4700, 2500), (6900, 1600), (5000, 3000), (6600, 3050), (6950, 600)]):
    tr = poly_obj(f"PalmTrunk{k}", [Vector((x, y, 110)), Vector((x + 30, y, 500)), Vector((x + 70, y, 820))], 14.0, M_TRUNK, seg=8)
    bm = bmesh.new()
    for a in range(7):
        ang = 2 * math.pi * a / 7; d_ = Vector((math.cos(ang), math.sin(ang), 0))
        add_poly(bm, [Vector((x + 70, y, 820)), Vector((x + 70, y, 830)) + d_ * 180 + Vector((0, 0, 40)), Vector((x + 70, y, 760)) + d_ * 330], 18.0, 5)
    mesh_obj(f"PalmLeaves{k}", bm, M_PALM)
# far desert: dunes, mountains, rocks + shrubs scatter
def dune(x, y): return 60.0 * math.sin(x * 0.0009 + y * 0.0004) + 35.0 * math.sin(y * 0.0013 - x * 0.0003)
NXg, NYg = 120, 60
bm = bmesh.new(); grid = []
for j in range(NYg + 1):
    row = []
    for i in range(NXg + 1):
        x = -32000 + 64000 * i / NXg; y = 3150 + 40000 * j / NYg
        xc = max(-6800, min(6800, x)); blend = min(1.0, (y - 3150) / 6000.0)
        row.append(bm.verts.new((x, y, zg(xc) * (1 - 0.6 * blend) + dune(x, y) * blend)))
    grid.append(row)
for j in range(NYg):
    for i in range(NXg): bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
TERRAIN = mesh_obj("DesertFar", bm, M_SAND)
plane("DesertLeft", -60000, -6900, -20000, 3200, -50, M_SAND)
M_PIT, _ = noise_mat("PitFloor", (0.12, 0.09, 0.06), (0.08, 0.06, 0.045), 0.002, rough=0.95)
plane("PitFloor", -60000, 60000, -60000, 0, ZB - 5, M_PIT)
plane("WhatIfFloor", WX - 6000, WX2 + 6000, -8000, 6000, -760, M_PIT)
plane("DesertRight", 6900, 15000, -20000, 3200, 100, M_SAND)
for k in range(9):
    hb = bmesh.new(); bmesh.ops.create_icosphere(hb, subdivisions=4, radius=1.0)
    sx_, sy_, sz_ = random.uniform(5000, 9000), random.uniform(4000, 7000), random.uniform(3500, 6500)
    for v in hb.verts: v.co = Vector((v.co.x * sx_, v.co.y * sy_, max(-0.2, v.co.z) * sz_))
    for v in hb.verts: v.co.x *= 0.55; v.co.y *= 0.7; v.co.z *= 1.0 + 0.12 * math.sin(v.co.x * 0.002 + k) * math.cos(v.co.y * 0.003)
    o = mesh_obj(f"Mountain{k}", hb, M_ROCKM); o.data.shade_smooth(); o.location = (-10500 - k * 3600 + random.uniform(-1200, 1200), 7000 + k * 2600 + random.uniform(-1200, 1200), 400)
rbm = bmesh.new(); bmesh.ops.create_icosphere(rbm, subdivisions=1, radius=35)
ROCKI = mesh_obj("RockI", rbm, M_ROCK); ROCKI.location = (0, -90000, 0)
sbm = bmesh.new(); bmesh.ops.create_cone(sbm, cap_ends=True, segments=7, radius1=45, radius2=8, depth=55)
SHRUBI = mesh_obj("ShrubI", sbm, M_SHRUB); SHRUBI.location = (0, -91000, 0)
fx.scatter(TERRAIN, ROCKI, density=0.0000004, scale_min=0.5, scale_max=1.6, seed=9)

# =====================================================================================================
# WHAT-IF: STEEP (WX) and FLAT (WX2) tunnel blocks
# =====================================================================================================
def tunnel_block(name, cx, tilt_deg, m_water):
    th = math.radians(tilt_deg); ct, st = math.cos(th), math.sin(th)
    def P(x, z): return (cx + x * ct - z * st, x * st + z * ct)    # rotate (x, z) about (cx, 0) in the XZ plane
    LW, ZT0, ZT1 = 1300.0, -60.0, 60.0
    objs = []
    for nm, z0, z1, y0, y1, mm in (("Below", -700, ZT0, 0, YT, M_SOILC), ("Above", ZT1, 500, 0, YT, M_SOILC), ("Back", -700, 500, YT, 600, M_SOILC), ("Top", 500, 520, 0, 600, M_SAND)):
        pts = [P(-LW, z0), P(LW, z0), P(LW, z1), P(-LW, z1)]
        objs.append(prism_xz(f"{name}{nm}", pts, y0, y1, mm))
    bm = bmesh.new()
    vs = [bm.verts.new((px, y, pz)) for (px, pz), y in ((P(-LW, ZT0 + 12), 6), (P(LW, ZT0 + 12), 6), (P(LW, ZT0 + 12), YT - 6), (P(-LW, ZT0 + 12), YT - 6))]
    bm.faces.new(vs); objs.append(mesh_obj(f"{name}Water", bm, m_water))
    return objs, P
STEEP, PS = tunnel_block("Steep", WX, 16.0, M_WFAST)
FLAT, PF = tunnel_block("Flat", WX2, 0.0, M_STAG)
T_ST0, T_FL0 = cue("too") - 0.02, cue("too2") - 0.02
SP = Path([Vector((PS(x, -38)[0], 70, PS(x, -38)[1])) for x in (1300, -1300)])    # steep: water runs down to -x
beads("SteepBead", SP, 26, 10.0, M_RBEAD, [(T_ST0, T_FL0)], 1400.0)
FP = Path([Vector((PF(x, -38)[0], 70, PF(x, -38)[1])) for x in (-1300, 1300)])
for i, o in enumerate(beads("FlatBead", FP, 22, 10.0, M_DULL, [(T_FL0, cue("every") - 0.05)], 0.0)): pass
# roof chunks that fall when the fast water tears the tunnel (rigid body)
T_TEAR = cue("tear") - 0.05
CHUNKS = []
for k in range(7):
    x = -500 + k * 160 + random.uniform(-30, 30); px, pz = PS(x, 60 - 28)
    o = box(f"Chunk{k}", -26, 26, -24, 24, -22, 22, M_SOILC); o.location = (px, random.uniform(40, 100), pz)
    o.rotation_euler = (random.uniform(-0.3, 0.3), math.radians(-16) + random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3))
    windows_r(o, [(T_TEAR, T_FL0)]); CHUNKS.append(o)
def cbox(name, x0, x1, y0, y1, z0, z1):
    o = box(name, -(x1 - x0) / 2, (x1 - x0) / 2, -(y1 - y0) / 2, (y1 - y0) / 2, -(z1 - z0) / 2, (z1 - z0) / 2, None)
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); o.hide_render = True; o.display_type = "WIRE"; return o
fc_x, fc_z = PS(0, -80)
COLF = cbox("SteepFloorCollider", -1300, 1300, -200, 400, -20, 20); COLF.location = (fc_x, 100, fc_z); COLF.rotation_euler = (0, math.radians(-16), 0)
fx.rigid(CHUNKS, [COLF], mass=2.0, friction=0.5, bounce=0.1)
try: COLF.rigid_body.collision_shape = "BOX"
except Exception: pass
ST_E = obj_from("DustSteep", sphere_mesh("DustStM", 50.0, 1), None, (PS(0, 40)[0], 70, PS(0, 40)[1]))
pst = fx.particles(ST_E, "dust", F(T_TEAR), F(T_TEAR + 1.2), count=250)
if pst: ps = pst.particle_system.settings; ps.particle_size = 4.0; ps.normal_factor = 100.0; ps.lifetime = 30; ps.effector_weights.gravity = 0.4
EMITTERS.append(ST_E)

# =====================================================================================================
# DEEP: the > 300 m mother well (Gonabad), cut open for a dive down
# =====================================================================================================
ZD = -31000.0
M_LAYER, _ = noise_mat("SoilLayers", (0.58, 0.42, 0.27), (0.38, 0.28, 0.18), 0.004, rough=0.95, bump=0.3)
_nt = M_LAYER.node_tree; _b = bsdf_of(M_LAYER)
_w = _nt.nodes.new("ShaderNodeTexWave"); _w.wave_type = "BANDS"; _w.bands_direction = "Z"; _w.inputs["Scale"].default_value = 0.0004; _w.inputs["Distortion"].default_value = 6.0
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _nt.links.new(_tc.outputs["Object"], _w.inputs["Vector"])
_mx = _nt.nodes.new("ShaderNodeMix"); _mx.data_type = "RGBA"; _mx.blend_type = "MULTIPLY"; _mx.inputs["Factor"].default_value = 0.55
_nt.links.new(_b.inputs["Base Color"].links[0].from_socket, _mx.inputs["A"]); _nt.links.new(_w.outputs["Color"], _mx.inputs["B"]); _nt.links.new(_mx.outputs["Result"], _b.inputs["Base Color"])
box("DeepLeft", DX - 900, DX - 55, 0, YT, ZD - 400, 0, M_LAYER); box("DeepRight", DX + 55, DX + 900, 0, YT, ZD - 400, 0, M_LAYER)
box("DeepBack", DX - 900, DX + 900, YT, 500, ZD - 400, 0, M_LAYER); box("DeepTop", DX - 3000, DX + 3000, 0, 4000, -10, 0, M_SAND)
box("DeepBottom", DX - 55, DX + 55, 0, YT, ZD - 400, ZD, M_LAYER)
box("DeepWater", DX - 55, DX + 55, 6, YT - 6, ZD, ZD + 120, M_WATER)
bm = bmesh.new(); add_cyl(bm, 2.0, -ZD, "Z", (DX, YT / 2, ZD / 2), seg=6); mesh_obj("DeepRope", bm, M_ROPE)
for k in range(1, 7):
    box(f"DepthTick{k}", DX - 260, DX - 60, -4, -1, -5000 * k - 8, -5000 * k + 8, M_GOLDE)
mesh_obj("DeepRing", half(ring_bm(DX, YT / 2, -4, 110.0, 40.0)), M_SAND)
DW_L, _ = point("DeepWaterLight", (DX, 60, ZD + 300), 4.0e5, (0.5, 0.9, 1.0), 20.0)
DL = [point(f"DeepFill{k}", (DX, -400, -k * 4000), 3.0e6, (1.0, 0.85, 0.65), 200.0) for k in range(9)]

# =====================================================================================================
# PLAIN: Gonabad line of craters + many lines (tens of thousands)
# =====================================================================================================
plane("PlainSand", PX - 70000, PX + 120000, -30000, 260000, 0, M_SAND)
bm = bmesh.new()
for k in range(110):
    y = 1200 + k * 1400 + random.uniform(-80, 80); x = PX + 300 * math.sin(k * 0.12)
    rb = ring_bm(x, y, 0, 240.0, 110.0, segU=20, segV=8); tmp = bpy.data.meshes.new("tmp"); rb.to_mesh(tmp); rb.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    add_cyl(bm, 110.0, 4.0, "Z", (x, y, 2.0), seg=12, mi=1)
GLINE = mesh_obj("GonabadLine", bm, [M_SAND, M_DARK])
bm = bmesh.new(); random.seed(5)
for ln in range(30):
    x0 = PX - 22000 + ln * 1500 + random.uniform(-400, 400); ang = random.uniform(-0.18, 0.18); y0 = random.uniform(-2000, 20000); n = random.randint(25, 45)
    for k in range(n):
        y = y0 + k * 1400; x = x0 + (y - y0) * math.tan(ang)
        rb = ring_bm(x, y, 0, 300.0, 130.0, segU=12, segV=6); tmp = bpy.data.meshes.new("tmp"); rb.to_mesh(tmp); rb.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        add_cyl(bm, 150.0, 4.0, "Z", (x, y, 2.0), seg=8, mi=1)
random.seed(19)
CFIELD = mesh_obj("CraterField", bm, [M_SAND, M_DARK])
T_MANY = cue("iran") - 0.02
windows(CFIELD, [(T_MANY, cue("could2") - 0.02)])
for k in range(10):
    hb = bmesh.new(); bmesh.ops.create_icosphere(hb, subdivisions=4, radius=1.0)
    sx_, sz_ = random.uniform(14000, 26000), random.uniform(6000, 11000)
    for v in hb.verts: v.co = Vector((v.co.x * sx_, v.co.y * 9000, max(-0.2, v.co.z) * sz_ * (1 + 0.15 * math.sin(v.co.x * 7 + k))))
    o = mesh_obj(f"PlainMountain{k}", hb, M_ROCKM); o.location = (PX - 70000 + k * 17000 + random.uniform(-4000, 4000), 175000 + random.uniform(-8000, 8000), 0)
PLAINP = plane("PlainScatterBed", PX - 6000, PX + 6000, -3000, 30000, 1, M_SAND)
fx.scatter(PLAINP, SHRUBI, density=0.00000006, scale_min=0.6, scale_max=1.5, seed=4)

# ================= lights + world =================
fx.hdri("sunset", strength=1.4, rotation_deg=160.0, show_background=False)
def sky_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    u = MATH(nt, "MULTIPLY", sep.outputs["Z"], 1.0 / 60000.0, clamp=True)
    ramp = N.new("ShaderNodeValToRGB"); L.new(u, ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (1.0, 0.66, 0.36, 1); ramp.color_ramp.elements[1].color = (0.22, 0.40, 0.75, 1)
    e = ramp.color_ramp.elements.new(0.10); e.color = (1.0, 0.82, 0.58, 1)
    e = ramp.color_ramp.elements.new(0.45); e.color = (0.52, 0.66, 0.88, 1)
    em = N.new("ShaderNodeEmission"); L.new(ramp.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    L.new(em.outputs[0], out.inputs["Surface"]); return m
SKYM = sky_mat("DesertSky")
for nm, b in (("SkyBack", (-300000, 400000, 60000, 60010, -5000, 150000)), ("SkyBackPlain", (100000, 400000, 300000, 300010, -5000, 200000)),
              ("SkyLeft", (-60000, -59990, -40000, 300000, -5000, 150000)), ("SkyRight", (400000, 400010, -40000, 300000, -5000, 150000))):
    o = box(nm, *b, SKYM)
    try: o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    except Exception: pass
fx.glare(threshold=1.2, strength=0.35, size=6)
LS = float(arg("--light", "1.0"))
sun_d = bpy.data.lights.new("DesertSun", "SUN"); sun_d.energy = 3.2 * LS; sun_d.color = (1.0, 0.84, 0.64); sun_d.angle = math.radians(1.5)
SUN = bpy.data.objects.new("DesertSun", sun_d); scene.collection.objects.link(SUN); SUN.rotation_euler = (math.radians(55), 0, math.radians(-30))
light_keys(sun_d, [(0, 3.2 * LS), (T_EV0, 3.2 * LS), (cue("sun") - 0.1, 3.2 * LS), (cue("sun") + 0.3, 6.0 * LS), (T_EV1 - 0.1, 6.0 * LS), (T_EV1, 3.2 * LS)])
area("CutFillL", (-3000, -3000, 1400), 3500, 3.0e6 * LS, (1.0, 0.92, 0.82), (-3000, 0, 700))
area("CutFillR", (2500, -3000, 900), 3500, 3.0e6 * LS, (1.0, 0.92, 0.82), (2500, 0, 300))
area("WhatIfFill", ((WX + WX2) / 2, -2500, 600), 5000, 3.0e6 * LS, (1.0, 0.92, 0.82), ((WX + WX2) / 2, 0, 0))
point("TunnelGlowA", (-1500, -60, zt(-1500) + 60), 4.0e4 * LS, (0.5, 0.9, 1.0), 30.0)
point("TunnelGlowB", (1800, -60, zt(1800) + 60), 4.0e4 * LS, (0.5, 0.9, 1.0), 30.0)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 600000
fz = lambda x: zt(x)
def dig_cam(t): x = front_x(t); return (x + 650, -950, zt(x) + 300)
def dig_tgt(t): x = front_x(t); return (x - 120, 0, zt(x) + 70)
ZD0, ZD1 = cue("mother2"), cue("it6") - 0.05
def deep_z(t): return 500.0 + (ZD + 900.0 - 500.0) * ease((t - ZD0) / (ZD1 - ZD0))
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (980, -380, zg(600) + 300), (520, 260, zg(600) - 10), 22),                         # hook: low over the sand past a crater ring
    (cue("underground") - 0.2, (760, -900, zg(600) - 60), (480, 0, zt(480) + 70), 22),       # drops to the cut face: glowing tunnel
    (cue("theyre") - 0.01, (300, -820, zt(300) + 200), (-250, 0, zt(-250) + 60), 22),
    (cue("theyre"), (5600, -2900, 1150), (-2200, 0, 150), 20, "cut"),                        # wide: mountains -> tunnel -> fields + village
    (T_AR - 0.01, (5300, -2750, 1050), (-2200, 0, 150), 20),
    (T_AR, (-2300, -2900, 1700), (-3700, 0, 700), 24, "cut"),                                 # mountain foot + aquifer
    (cue("so") - 0.01, (-2700, -2400, 1450), (-3700, 0, 650), 24),
    (cue("so"), (-3250, -1250, zg(X_MW) + 250), (-3600, 0, zg(X_MW) - 250), 24, "cut"),      # mother well dug
    (cue("mother") - 0.2, (-3300, -1700, zg(X_MW) - 50), (-3600, 0, 650), 24),
    (cue("dug") - 0.01, (-3300, -1800, zg(X_MW) - 100), (-3600, 0, 620), 24),
    (cue("dug"), (X_FE + 300, -1400, 700), (X_DAY - 100, 0, 200), 24, "cut"),               # fields end: open cut, then the dig front
    (T_TUN0, dig_cam, dig_tgt, 24),
    (cue("the8") - 0.01, dig_cam, dig_tgt, 24),
    (cue("the8"), (300, -5400, 1300), (0, 0, 650), 24, "cut"),                               # side view: gentle slope vs ground
    (cue("so2") - 0.01, (200, -5100, 1250), (0, 0, 650), 24),
    (cue("so2"), (1500, -2600, 900), (1900, 0, 300), 24, "cut"),                             # water runs downhill
    (cue("surface") - 0.2, (3700, -2200, 800), (4300, 0, 180), 24),
    (cue("fields2") - 0.1, (4600, -2200, 1300), (5700, 1500, 110), 24),
    (cue("too") - 0.01, (4700, -2300, 1350), (5800, 1500, 110), 24),
    (cue("too"), (WX - 200, -2700, 350), (WX, 0, 0), 26, "cut"),                             # what if: too steep
    (cue("too2") - 0.01, (WX + 100, -2500, 300), (WX, 0, 0), 26),
    (cue("too2"), (WX2 - 200, -2700, 300), (WX2, 0, -20), 26, "cut"),                        # too flat
    (cue("every") - 0.01, (WX2 + 100, -2550, 280), (WX2, 0, -20), 26),
    (cue("every"), (-200, -3300, 1500), (-300, 0, 600), 24, "cut"),                          # shafts
    (cue("fresh") - 0.2, (XS_B + 250, -1300, zg(XS_B) + 150), (XS_B - 80, 0, (zg(XS_B) + zt(XS_B)) / 2), 24),
    (cue("from") - 0.01, (XS_B + 200, -1350, zg(XS_B) + 100), (XS_B - 80, 0, (zg(XS_B) + zt(XS_B)) / 2 + 60), 24),
    (cue("from"), (3000, -3200, 3200), (0, 300, 600), 24, "cut"),                         # sky: rise to the line of craters
    (cue("craters") - 0.2, (7000, 500, 5200), (-2500, 200, 600), 24),
    (cue("and7") - 0.01, (7400, 500, 5600), (-2500, 200, 600), 24),
    (cue("and7"), (2200, -2900, 2300), (300, 500, 500), 24, "cut"),                          # sun can't steal it
    (cue("one") - 0.01, (2000, -2700, 2150), (300, 500, 500), 24),
    (cue("one"), (PX + 900, -2400, 900), (PX, 26000, 0), 28, "cut"),                         # Gonabad: long line of craters
    (cue("mother2") - 0.01, (PX + 500, 3200, 650), (PX, 36000, 0), 30),
    (ZD0, lambda t: (DX + 120, -950, deep_z(t) + 250), lambda t: (DX, 0, deep_z(t) - 500), 22, "cut"),   # dive down the mother well
    (ZD1, lambda t: (DX + 120, -950, deep_z(t) + 250), lambda t: (DX, 0, deep_z(t) - 500), 22),
    (cue("it6"), (5000, -1600, 650), (4200, 300, 130), 24, "cut"),                           # still runs today
    (cue("iran") - 0.01, (4800, -1450, 600), (4200, 300, 130), 24),
    (cue("iran"), (PX, -9000, 16000), (PX, 22000, 0), 24, "cut"),              # tens of thousands
    (cue("could2") - 0.01, (PX, -11000, 21000), (PX, 22000, 0), 24),
    (cue("could2"), (5000, -2500, 1000), (-2000, 0, 150), 20, "cut"),                        # CTA pull-out
    (DUR, (6000, -3100, 1250), (-2200, 0, 150), 20),
]
SHOTS.sort(key=lambda s: s[0])
def ev(p, t): return Vector(p(t)) if callable(p) else Vector(p)
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = ev(SHOTS[k][1], t), ev(SHOTS[k][2], t), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut") and not callable(SHOTS[k][1]):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        l0, g0, n0 = l0.lerp(ev(SHOTS[k + 1][1], t), u), g0.lerp(ev(SHOTS[k + 1][2], t), u), n0 + (SHOTS[k + 1][3] - n0) * u
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0, min(22.0, 0.03 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
        if o_.data.type == "POINT":
            try: o_.visible_glossy = False
            except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("WaterBead", "RedBead", "AirBead", "VapourBead", "GoldGlow", "WhiteLine", "RedLine", "GhostRed", "AquiferGlow", "SurfaceWater", "LampFlame"):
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

# ================= simulations =================
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred (--no-rigid-bake)")
else: fx.bake_rigid(F(T_TEAR), min(FRAMES, F(T_FL0) + 5))

# ================= export cues, events and projected anchors for the typography =================
AP = {"tunnel": (480, 0, zt(480) + 50), "village": (6000, 3600, 450), "groundwater": (-3400, 0, zwt(-3400) - 250),
      "motherwell": (X_MW, 0, (zt(X_MW) + zg(X_MW)) / 2), "front": (X_DAY, 0, zt(X_DAY) + 50), "fieldsA": (5000, 600, 150),
      "ground": (900, 0, zg(900) + 10), "slope": (-300, 0, zt(-300) + 5), "outlet": (X_DAY + 150, 0, zt(X_DAY + 150) + 20), "fields": (5600, 1500, 170),
      "shaft": (XS_B, 0, (zg(XS_B) + zt(XS_B)) / 2), "air": (XS_B, 0, zg(XS_B) - 60), "dirtb": (XS_B, 0, zg(XS_B) + 40),
      "gonabad": (PX, 9000, 0), "deep": (DX, 0, ZD + 100), "steep": (WX, 0, 0), "flat": (WX2, 0, -40)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        if k == "front": p_ = (front_x(TS[fr - 1]), 0, zt(front_x(TS[fr - 1])) + 50)
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "village_ghost": RR(T_NV0, T_NV1), "aquifer": round(cue("hiding"), 3),
          "windlass": round(cue("diggers"), 3), "mw_dig": RR(T_MW0, T_MW1), "lift": RR(T_LF0, T_LF1), "lift_x": round(cue("up") + 0.1, 3),
          "open_cut": RR(T_OC0, T_TUN0), "tunnel_dig": RR(T_TUN0, T_TUN1), "shafts_dug": [round(tdig(x) + 0.05, 3) for x in SHAFTS],
          "slope_gold": round(T_SL0, 3), "ground_line": round(cue("gentler") - 0.05, 3), "flow": round(T_FLOW, 3), "crops": round(T_GR, 3),
          "steep": RR(T_ST0, T_FL0), "tear": round(T_TEAR, 3), "flat": RR(T_FL0, cue("every")), "gold_rings": [round(T_SH - 0.3 + 0.08 * k, 3) for k in range(len(SHAFTS))],
          "air": round(T_AIR, 3), "dirt_up": RR(T_DB0, T_DB1), "sky": RR(T_SKY0, T_SKY1), "evap": RR(cue("sun"), cue("steal") + 0.5),
          "dive": RR(ZD0, ZD1), "many": round(T_MANY, 3), "cta": round(cue("could2"), 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # Rizky 5 Dec 2026: PBR textures, sun, shake windows
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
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
