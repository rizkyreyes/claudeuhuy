# What's inside the salt tank in your basement (3d-72): "The salt in your water softener doesn't soften your water."
# Basement corner (cut plane y = 0; camera at -y): the softener's tall resin tank (cut in half: resin bed, centre riser, freeboard,
# control valve on top) and the brine tank (cut in half: salt pile with scattered pellets, brine, brine well), house supply in/out,
# brine line and drain line to a floor drain; plus a macro set (far away at x = 2000) where a few resin beads trade sodium (gold dots)
# for calcium (white) and magnesium (green), and a pipe-section set (x = 3000) where scale grows inside a copper pipe (what-if).
# Flow = beads: hard water down through the bed, soft water up the riser; regeneration: backwash (bed lifts), brine draw (yellow), the
# minerals to the drain (brown), rinse. Salt pellets topped up = rigid body; salt sparkle = particles; drain splash = Mantaflow (laptop).
# Illustrative, 1 unit = 1 cm. Generic unit, no brand, no text, no people.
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

# =====================================================================================================
# ================= water-softener-3d: basement, resin tank, brine tank, macro ion swap =================
# =====================================================================================================
RX, RR_, RZ0, RZ1 = -45.0, 13.0, 2.0, 140.0          # resin tank (centre x, radius, bottom, top)
BED0, BED1 = 8.0, 104.0                              # resin bed
BX, BR_, BZ1 = 45.0, 24.0, 95.0                      # brine tank
SALT_Z1 = 72.0
MX = 2000.0                                           # macro set origin (x)
PX3 = 3000.0                                          # pipe-scale set origin (x)
T_SERV0 = 0.0
T_BW0, T_BW1 = cue("flushes") - 0.1, cue("then") + 0.1        # backwash
T_BD0, T_BD1 = cue("pulls") - 0.1, cue("rinse") - 0.1         # brine draw (+ minerals to drain)
T_RN0, T_RN1 = cue("rinse") - 0.1, cue("thats3") + 0.1        # rinse
REGEN = (T_BW0, T_RN1)
def bed_lift(t):
    if T_BW0 <= t < T_BW1 + 0.4: return 0.12 * ease((t - T_BW0) / 0.6) * (1 - ease((t - T_BW1 + 0.1) / 0.5)) + 0.01 * math.sin(2 * math.pi * 3 * t)
    return 0.0
def salt_level(t):
    if t < cue("salt4") - 0.2: return 1.0
    return 1.0 - 0.28 * ease((t - cue("salt4") + 0.2) / 1.6)

# ================= materials =================
M_FLOOR = concrete_mat("BasementFloor", (0.45, 0.45, 0.44), 0.06)[0]
M_WALL = concrete_mat("BasementWall", (0.55, 0.54, 0.52), 0.04)[0]
M_TANK, B_TANK = mat("ResinTankShell", (0.10, 0.11, 0.13), rough=0.35, emit_rgb=CYAN)
M_TANKCUT = mat("TankCut", (0.85, 0.86, 0.88), rough=0.5)[0]
M_BTANK, B_BTANK = mat("BrineTankShell", (0.16, 0.17, 0.19), rough=0.5, emit_rgb=GOLD)
M_VALVE, B_VALVE = mat("ControlValve", (0.15, 0.16, 0.18), rough=0.3, emit_rgb=CYAN)
M_SCREEN = emit_mat("ValveScreen", (0.30, 0.85, 1.0), 2.0)[0]
M_PVC = mat("PVC", (0.92, 0.93, 0.92), rough=0.3)[0]
M_COPPER = mat("Copper", (0.80, 0.42, 0.22), rough=0.25, metallic=1.0)[0]
M_TUBE = mat("BrineTube", (0.85, 0.85, 0.82), rough=0.35)[0]
M_RISER = mat("Riser", (0.75, 0.78, 0.82), rough=0.25, alpha=1.0)[0]
def resin_mat():
    m, nt, b = new_mat("ResinBed"); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 1.6
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    L.new(mix_rgb(nt, vo.outputs["Distance"], (0.95, 0.55, 0.12), (0.45, 0.20, 0.04)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.25; b.inputs["Coat Weight"].default_value = 0.6
    b.inputs["Emission Color"].default_value = (*GOLD, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
M_RESIN, B_RESIN = resin_mat()
M_WATER, B_WATER = mat("TankWater", (0.10, 0.30, 0.60), rough=0.05, emit_rgb=CYAN); B_WATER.inputs["Emission Strength"].default_value = 0.25
M_BRINE, B_BRINE = mat("Brine", (0.45, 0.42, 0.22), rough=0.05, emit_rgb=GOLD); B_BRINE.inputs["Emission Strength"].default_value = 0.25
M_SALT, B_SALT = mat("SaltPile", (0.90, 0.90, 0.88), rough=0.75, noise=0.8, emit_rgb=GOLD)
M_PELLET = mat("SaltPellet", (0.95, 0.95, 0.93), rough=0.6)[0]
M_HARD = emit_mat("HardWaterBead", (0.95, 0.80, 0.55), 2.5)[0]
M_SOFT = emit_mat("SoftWaterBead", (0.35, 0.85, 1.0), 3.0)[0]
M_BRINEB = emit_mat("BrineBead", (1.0, 0.85, 0.25), 3.5)[0]
M_DRAINB = emit_mat("DrainBead", (0.75, 0.50, 0.25), 2.5)[0]
M_BACKW = emit_mat("BackwashBead", (0.55, 0.85, 1.0), 3.0)[0]
# macro: resin beads + ions
M_MBEAD, B_MBEAD = mat("MacroBead", (0.95, 0.52, 0.10), rough=0.12, emit_rgb=GOLD)
B_MBEAD.inputs["Coat Weight"].default_value = 1.0; B_MBEAD.inputs["Transmission Weight"].default_value = 0.35
M_NA, B_NA = emit_mat("Sodium", (1.0, 0.85, 0.20), 2.5)
M_CA, B_CA = emit_mat("Calcium", (0.92, 0.95, 1.0), 1.6)
M_MG, B_MG = emit_mat("Magnesium", (0.30, 1.0, 0.40), 2.0)
M_MWATER = ghost_mat("MacroWater", (0.25, 0.55, 0.9), alpha=0.06)[0]
# pipe scale set
M_PCOP, B_PCOP = mat("PipeCopper", (0.80, 0.42, 0.22), rough=0.25, metallic=1.0, emit_rgb=RED)
M_SCALE, B_SCALE = mat("Scale", (0.88, 0.86, 0.80), rough=0.9, noise=1.5, emit_rgb=RED)
M_CLEAR = ghost_mat("Clear", (0, 0, 0), alpha=0.0)[0]
M_SPARK = emit_mat("SaltSparkle", (1.0, 0.95, 0.75), 3.0)[0]

# ================= basement =================
box("Floor", -400, 400, -200, 300, -6, 0, M_FLOOR)
box("BackWall", -400, 400, 60, 72, 0, 260, M_WALL)
box("SideWall", -400, -388, -200, 60, 0, 260, M_WALL)
# resin tank: half shell, resin bed (half), riser, water above the bed, dome caps
def hlathe(name, prof, m_, loc, sec=None): return revolve(name, prof, m_, ang=math.pi, seg=48, loc=loc, sec_mat=sec or M_TANKCUT)
hlathe("ResinTank", tube_prof(RR_ - 0.8, RR_, RZ0 + 4, RZ1 - 6), M_TANK, (RX, 0, 0))
hlathe("ResinTankBottom", [(0.0, RZ0), (RR_ - 2.0, RZ0), (RR_, RZ0 + 4), (RR_ - 0.8, RZ0 + 4), (RR_ - 2.6, RZ0 + 0.8), (0.0, RZ0 + 0.8)], M_TANK, (RX, 0, 0))
hlathe("ResinTankTop", [(RR_ - 0.8, RZ1 - 6), (RR_, RZ1 - 6), (RR_ - 2.0, RZ1), (4.0, RZ1 + 1), (4.0, RZ1), (RR_ - 2.6, RZ1 - 1), (0.0, RZ1 - 1)], M_TANK, (RX, 0, 0))
BED = hlathe("ResinBedMesh", [(0.0, 0.0), (RR_ - 0.85, 0.0), (RR_ - 0.85, BED1 - BED0), (0.0, BED1 - BED0)], M_RESIN, (RX, 0, BED0), sec=M_RESIN)
bake_scale(BED, lambda t: (1, 1, 1 + bed_lift(t)))
glow(B_RESIN, pulse(cue("resin") - 0.05, 0.6, hold=1.2, down=0.5) + pulse(cue("coated") - 0.05, 0.5, hold=1.0, down=0.5))
hlathe("TankWaterTop", [(0.0, BED1), (RR_ - 0.85, BED1), (RR_ - 0.85, RZ1 - 7), (0.0, RZ1 - 7)], M_WATER, (RX, 0, 0), sec=M_WATER)
RISER = cyl("Riser", 1.8, RZ1 - RZ0 - 4, "Z", (RX, -0.2, (RZ0 + 2 + RZ1) / 2 + 1), M_RISER, seg=16)
cyl("RiserBasket", 3.0, 4.0, "Z", (RX, -0.2, RZ0 + 4), M_RISER, seg=16)
# control valve head on top + small screen
VALVE = rbox("ControlValve", RX - 15, RX + 15, -12, 12, RZ1 + 1, RZ1 + 22, 3.0, M_VALVE)
box("ValveScreen", RX - 6, RX + 6, -12.3, -11.8, RZ1 + 10, RZ1 + 17, M_SCREEN)
glow(B_VALVE, pulse(cue("valve") - 0.05, 1.2, hold=1.2, down=0.5))
# plumbing: supply in / out (copper from the wall), drain line to a floor drain, brine line to the brine tank
tube("SupplyIn", [(RX - 15, 0, RZ1 + 14), (RX - 40, 0, RZ1 + 14), (RX - 40, 30, RZ1 + 14), (RX - 40, 60, RZ1 + 60)], 1.6, M_COPPER, seg=14)
tube("SupplyOut", [(RX + 15, 0, RZ1 + 14), (RX + 30, 0, RZ1 + 14), (RX + 30, 30, RZ1 + 30), (RX + 30, 60, RZ1 + 60)], 1.6, M_COPPER, seg=14)
DRAIN_PTS = [(RX - 15, -2, RZ1 + 8), (RX - 30, -6, RZ1 + 8), (RX - 70, -8, 60), (RX - 90, -8, 8), (RX - 95, -8, 1)]
tube("DrainLine", DRAIN_PTS, 0.9, M_TUBE, seg=10)
cyl("FloorDrain", 8.0, 1.0, "Z", (RX - 95, -8, 0.2), mat("Grate", (0.25, 0.25, 0.27), rough=0.35, metallic=1.0)[0], seg=32)
BRINE_PTS = [(RX + 10, -6, RZ1 + 6), (RX + 30, -10, RZ1 - 10), (BX + 14, -10, BZ1 + 6), (BX + 14, -6, BZ1 - 4), (BX + 14, -6, 8)]
tube("BrineLine", BRINE_PTS, 0.7, M_TUBE, seg=10)
# brine tank: half shell, brine, salt pile (scattered pellets), brine well
hlathe("BrineTank", tube_prof(BR_ - 1.0, BR_, 0.0, BZ1), M_BTANK, (BX, 0, 0))
hlathe("BrineTankBottom", [(0.0, 0.0), (BR_, 0.0), (BR_, 1.5), (0.0, 1.5)], M_BTANK, (BX, 0, 0))
LID = hlathe("BrineLid", [(0.0, BZ1), (BR_ + 0.6, BZ1), (BR_ + 0.6, BZ1 + 2.5), (0.0, BZ1 + 2.5)], M_BTANK, (BX, 0, 0))
glow(B_BTANK, pulse(cue("second") - 0.05, 0.8, hold=1.0, down=0.5))
WELL = hlathe("BrineWell", tube_prof(3.4, 4.0, 1.5, BZ1 - 2), M_TUBE, (BX + 14, 6, 0))
hlathe("BrineLiquid", [(0.0, 1.5), (BR_ - 1.05, 1.5), (BR_ - 1.05, 26.0), (0.0, 26.0)], M_BRINE, (BX, -0.12, 0), sec=M_BRINE)
glow(B_BRINE, pulse(cue("brine") - 0.05, 1.5, hold=1.0, down=0.5))
SALT = hlathe("SaltPile", [(0.0, 0.0), (BR_ - 1.1, 0.0), (BR_ - 1.1, SALT_Z1 - 14), (BR_ - 6, SALT_Z1 - 4), (0.0, SALT_Z1)], M_SALT, (BX, 0, 0), sec=M_SALT)
bake_scale(SALT, lambda t: (1, 1, salt_level(t)))
glow(B_SALT, pulse(cue("salt") - 0.05, 0.5, hold=1.0, down=0.5) + pulse(cue("salt4") - 0.05, 0.6, hold=1.0, down=0.5))
PEL_ME = bpy.data.meshes.new("PelletSurf"); bm = bmesh.new()
vs = [bm.verts.new(p) for p in ((BX - BR_ + 2, -0.3, 4), (BX + BR_ - 2, -0.3, 4), (BX + BR_ - 2, -0.3, SALT_Z1 - 16), (BX - BR_ + 2, -0.3, SALT_Z1 - 16))]; bm.faces.new(vs)
bm.to_mesh(PEL_ME); bm.free(); PSURF = obj_from("PelletSurface", PEL_ME, M_CLEAR)
bake_scale(PSURF, lambda t: (1, 1, salt_level(t)))
PEL = obj_from("Pellet", sphere_mesh("PelletMesh", 1.5, 1), M_PELLET); PEL.scale = (1.3, 0.7, 0.8); PEL.location = (0, 0, -900)
fx.scatter(PSURF, PEL, density=0.12, scale_min=0.6, scale_max=1.3, seed=12)
# salt pellets topped up into the tank (rigid body) on "it holds the salt"
DROPS = []
random.seed(23)
for k in range(10):
    d_ = rbox(f"SaltDrop{k}", -1.8, 1.8, -1.2, 1.2, -1.0, 1.0, 0.6, M_PELLET, seg=1)
    d_.location = (BX + random.uniform(-14, 8), random.uniform(1, 12), BZ1 + 30 + 4 * k); d_.rotation_euler = (random.random(), random.random(), random.random()); DROPS.append(d_)
SALTC = box("SaltCollider", BX - BR_, BX + BR_, 0, BR_, SALT_Z1 - 10, SALT_Z1 - 6, None); SALTC.hide_render = True; SALTC.display_type = "WIRE"
fx.rigid(DROPS, passive=[SALTC], mass=0.02, friction=0.8, bounce=0.15)
T_RIG0 = cue("holds2") - 0.2
for i, d_ in enumerate(DROPS):
    windows_r(d_, [(T_RIG0, cue("to3") - 0.2)])
    try:
        d_.rigid_body.kinematic = True; d_.rigid_body.keyframe_insert("kinematic", frame=F(T_RIG0 + 0.06 * i) + 1)
        d_.rigid_body.kinematic = False; d_.rigid_body.keyframe_insert("kinematic", frame=F(T_RIG0 + 0.06 * i) + 2)
    except Exception as e: print("kinematic keys skipped", e)
try: scene.rigidbody_world.substeps_per_frame = 20
except Exception: pass
windows(LID, [(0.0, T_RIG0 - 0.3), (cue("to3") - 0.2, DUR)])
# salt dissolving sparkle (particles in the brine)
SPK = box("SparkleEmitter", BX - 18, BX + 18, -0.5, 1.0, 4, 24, M_CLEAR)
pm_k = fx.particles(SPK, "dust", F(cue("dissolving") - 0.3), F(cue("recharge") + 0.5), count=260)
particle_mat(pm_k, M_SPARK, 0.35, 8.0, 40, -0.03)
windows(SPK, [(cue("dissolving") - 0.4, cue("recharge") + 1.0)])
EMITTERS = [SPK]
# flow beads in the big tanks
def vpath(x, z0, z1, y=-0.6): return Path([Vector((x, y, z0)), Vector((x, y, z1))])
SERV = [(0.0, REGEN[0]), (REGEN[1], DUR)]
FLOWB = []
for k, dx in enumerate((-9.0, -5.0, 4.5, 8.5)):
    FLOWB += beads(f"HardDown{k}", vpath(RX + dx, RZ1 - 8, BED0 + 2), 8, 0.9, M_HARD, SERV, 26.0)
FLOWB += beads("SoftUp", vpath(RX, RZ0 + 6, RZ1 + 2, y=-2.0), 10, 1.0, M_SOFT, SERV, 32.0)
SOFT_OUT = Path([Vector((RX + 15, -2.0, RZ1 + 14)), Vector((RX + 30, -2.0, RZ1 + 14)), Vector((RX + 30, 28, RZ1 + 30))])
FLOWB += beads("SoftOut", SOFT_OUT, 5, 1.0, M_SOFT, SERV, 30.0)
# backwash: down the riser, up through the bed, out to the drain
BWW = [(T_BW0, T_BW1 + 0.3)]
beads("BWDown", vpath(RX, RZ1 + 2, RZ0 + 6, y=-2.0), 10, 1.0, M_BACKW, BWW, 40.0)
for k, dx in enumerate((-9.0, -5.0, 4.5, 8.5)):
    beads(f"BWUp{k}", vpath(RX + dx, BED0 + 2, RZ1 - 8), 8, 0.9, M_BACKW, BWW, 34.0)
DRAINP = Path(chaikin([Vector(p) for p in DRAIN_PTS], 2))
beads("BWDrain", DRAINP, 8, 0.8, M_BACKW, BWW, 60.0)
# brine draw: brine tank -> brine line -> down through the bed -> drain (brown = the minerals)
BRP = Path(chaikin([Vector(p) for p in reversed(BRINE_PTS)], 2))
beads("BrineUp", BRP, 10, 0.8, M_BRINEB, [(T_BD0, T_BD1)], 50.0)
for k, dx in enumerate((-9.0, -5.0, 4.5, 8.5)):
    beads(f"BrineDown{k}", vpath(RX + dx, RZ1 - 8, BED0 + 2), 8, 0.9, M_BRINEB, [(T_BD0 + 0.3, T_BD1)], 26.0)
beads("MineralDrain", DRAINP, 9, 0.9, M_DRAINB, [(cue("wash") - 0.3, T_BD1 + 0.3)], 60.0)
for k, dx in enumerate((-9.0, -5.0, 4.5, 8.5)):
    beads(f"RinseDown{k}", vpath(RX + dx, RZ1 - 8, BED0 + 2), 8, 0.9, M_SOFT, [(T_RN0, T_RN1)], 30.0)
beads("RinseDrain", DRAINP, 8, 0.8, M_BACKW, [(T_RN0, T_RN1)], 60.0)
# Mantaflow: discharge into the floor drain (laptop bake)
FL_DOM = box("DrainDomain", RX - 115, RX - 75, -30, 15, -2, 30, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("DrainInflow", sphere_mesh("DrainInMesh", 1.5), None, (RX - 94, -8, 6)); FL_IN.display_type = "WIRE"
fx.fluid_domain(FL_DOM, FL_IN, eff=[bpy.data.objects["Floor"]], res=64, start=F(T_BW0), end=F(T_BW0 + 3.0), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try: FL_DOM.data.materials.append(M_WATER); windows(FL_DOM, [(T_BW0, T_BW0 + 3.3)])
    except Exception as e: print("fluid material skipped", e)

# ================= macro set: resin beads trading ions =================
MB = []   # bead centres
for i, (dx, dz) in enumerate(((-9, 9), (9, 9), (0, 0), (-9, -9), (9, -9))):
    c = Vector((MX + dx, 6.0, dz)); MB.append(c)
    obj_from(f"MacroBead{i}", sphere_mesh(f"MacroBeadMesh{i}", 7.0, 4), M_MBEAD, tuple(c))
box("MacroBack", MX - 200, MX + 200, 60, 61, -200, 200, mat("MacroBackdrop", (0.02, 0.03, 0.05), rough=0.9)[0])
SITES = []
random.seed(51)
for c in MB:
    for k in range(7):
        th = random.uniform(0.3, 2.8); ph = random.uniform(-0.9, 0.9)
        d = Vector((math.cos(ph) * math.sin(th), -math.cos(th) * 0.0 - abs(math.sin(ph)) * 0.0 - 0.75, math.cos(ph) * math.cos(th))).normalized()
        SITES.append((c, c + d * 7.6))
T_CA = cue("stick") - 0.2; T_PUSH = cue("push") - 0.1
T_FULL0, T_FULL1 = cue("fill") - 0.2, cue("stops") + 0.2
T_NA_IN = cue("theres") - 0.1; T_SHOVE = cue("shoves") - 0.1
def site_state(i, t):
    """per site: which ion sits there: 'na' or 'hard', and swap progress."""
    swapped_once = (i % 3 != 2)                 # most sites swap in the first pass, all by "fill"
    if t < T_CA + 0.15 * (i % 7): return "na"
    if t < T_FULL0 and not swapped_once: return "na"
    if t < T_SHOVE + 0.12 * (i % 7): return "hard"
    return "na"
ME_NA = sphere_mesh("NaMesh", 1.3, 2); ME_CA = sphere_mesh("CaMesh", 1.9, 2); ME_MG = sphere_mesh("MgMesh", 1.7, 2)
for i, (c, sp) in enumerate(SITES):
    away_na = sp + Vector((random.uniform(-6, 6), -4, -26))
    src_h = sp + Vector((random.uniform(-8, 8), -7, 14))
    away_h = sp + Vector((random.uniform(-6, 6), -4, -30))
    hard_me = ME_CA if i % 2 == 0 else ME_MG; hard_m = M_CA if i % 2 == 0 else M_MG
    na = obj_from(f"Na{i}", ME_NA, M_NA); hd = obj_from(f"Hard{i}", hard_me, hard_m)
    t_in = T_CA + 0.15 * (i % 7) if (i % 3 != 2) else T_FULL0 + 0.1 * (i % 7)
    t_out = T_SHOVE + 0.12 * (i % 7)
    def na_pos(t, sp=sp, away=away_na, t_in=t_in, t_out=t_out):
        if t < t_in: return sp
        if t < t_out - 0.6: return sp.lerp(away, ease((t - t_in) / 0.8))
        if t < t_out + 0.4: return away.lerp(sp, ease((t - (t_out - 0.6)) / 1.0)) if t >= t_out - 0.6 else away
        return sp
    def hd_pos(t, sp=sp, src=src_h, away=away_h, t_in=t_in, t_out=t_out):
        if t < t_in - 0.8: return src
        if t < t_in: return src.lerp(sp, ease((t - t_in + 0.8) / 0.8))
        if t < t_out: return sp
        return sp.lerp(away, ease((t - t_out) / 0.9))
    bake_loc(na, lambda t, f=na_pos: tuple(f(t))); bake_loc(hd, lambda t, f=hd_pos: tuple(f(t)))
    windows(hd, [(cue("hard2") - 0.2, cue("your5") - 0.1), (cue("every") - 0.2, cue("thats2") - 0.1), (cue("theres") - 0.3, cue("thats3"))])
    windows(na, [(cue("every") - 0.2, cue("thats2") - 0.1), (cue("theres") - 0.3, cue("thats3"))])
# the sodium flood of the brine (extra gold ions drifting down in the regeneration macro)
FLOOD = []
for k in range(26):
    o = obj_from(f"NaFlood{k}", ME_NA, M_NA); x0 = MX + random.uniform(-22, 22); y0 = random.uniform(-4, 4)
    bake_loc(o, lambda t, x0=x0, y0=y0, k=k: (x0, y0, 30 - ((t * 9 + k * 2.3) % 60)))
    windows(o, [(cue("theres") - 0.3, cue("thats3"))]); FLOOD.append(o)
glow(B_NA, pulse(cue("sodium") - 0.05, 5.0, base=2.5, hold=0.8, down=0.5) + pulse(cue("sodium3") - 0.05, 5.0, base=2.5, hold=0.8, down=0.5))
glow(B_CA, pulse(cue("calcium2") - 0.05, 3.5, base=1.6, hold=0.6, down=0.4))
glow(B_MG, pulse(cue("magnesium2") - 0.05, 4.0, base=2.0, hold=0.6, down=0.4))

# ================= pipe-scale set (what-if) =================
def scale_r(t):
    """inner radius of the open pipe bore (scale grows inward)."""
    t0 = cue("scale") - 0.3
    if t < t0: return 4.6
    return 4.6 - 2.6 * ease((t - t0) / 2.2)
PIPE3 = mesh_obj("ScalePipe", sweep_bm([Vector((PX3, -40, 0)), Vector((PX3, 40, 0))], [5.6, 5.6], 48, cap=False), M_PCOP); solidify(PIPE3, 1.0)
SCALE3 = mesh_obj("ScaleRing", sweep_bm([Vector((PX3, -39.5, 0)), Vector((PX3, 40, 0))], [4.58, 4.58], 48, cap=False), M_SCALE)
md_s = solidify(SCALE3, 0.05)
for t_, v_ in thin([(t, 4.6 - scale_r(t)) for t in TS], 1e-3) if "thin" in dir() else [(t, 4.6 - scale_r(t)) for t in TS[::3]]:
    md_s.thickness = max(0.02, v_); md_s.keyframe_insert("thickness", frame=F(t_))
glow(B_SCALE, pulse(cue("scale") - 0.05, 0.2, hold=1.0, down=0.5))
box("ScaleBack", PX3 - 200, PX3 + 200, 60, 61, -200, 200, mat("ScaleBackdrop", (0.03, 0.035, 0.05), rough=0.9)[0])

# ================= lights + world =================
fx.hdri("interior", strength=0.35, rotation_deg=30.0, show_background=False)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "0.6"))
area("Key", (-160, -300, 300), 240, 1.8e5 * LS, (1.0, 0.92, 0.82), (0, 0, 70))
area("Fill", (240, -260, 120), 200, 0.8e5 * LS, (0.78, 0.86, 1.0), (0, 0, 60))
area("Rim", (0, 200, 260), 150, 0.4e5 * LS, (1.0, 0.9, 0.8), (0, 0, 80))
area("MacroKey", (MX - 60, -120, 80), 100, 0.5e5 * LS, (1.0, 0.95, 0.9), (MX, 0, 0))
area("MacroRim", (MX + 80, 80, 60), 80, 0.3e5 * LS, (0.6, 0.8, 1.0), (MX, 0, 0))
area("ScaleKey", (PX3 - 60, -120, 60), 100, 0.4e5 * LS, (1.0, 0.95, 0.9), (PX3, 0, 0))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 50000
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (60, -300, 140), (35, 0, 60), 40),                                       # hook: the salt tank, push in
    (cue("salt") + 0.6, (55, -170, 110), (45, 0, 50), 45),
    (cue("recharges"), (-30, -180, 110), (RX, 0, 70), 45, "cut"),                  # it recharges the bead tank
    (cue("without"), (PX3 + 6, -70, 8), (PX3, 0, 0), 50, "cut"),                   # what-if: scale in a pipe
    (cue("hard2"), (MX + 8, -70, 10), (MX, 0, 0), 50, "cut"),                      # calcium + magnesium (macro)
    (cue("your5"), (0, -330, 120), (0, 0, 75), 38, "cut"),                         # two tanks
    (cue("tall"), (-25, -160, 95), (RX, 0, 60), 45, "cut"),                        # the resin bed
    (cue("every"), (MX + 10, -62, 8), (MX, 0, 0), 50, "cut"),                      # macro: sodium coat, the trade
    (cue("the8"), (-20, -190, 120), (RX, 0, 90), 45, "cut"),                       # minerals stay, soft water up and out
    (cue("but"), (MX + 6, -58, 6), (MX, 0, 0), 50, "cut"),                         # beads fill up (macro)
    (cue("thats2"), (70, -190, 90), (BX, 0, 45), 45, "cut"),                       # the brine tank
    (cue("to3"), (-20, -200, 150), (RX, 0, 130), 45, "cut"),                       # the valve runs a cycle
    (cue("first"), (-25, -200, 80), (RX, 0, 60), 45, "cut"),                       # backwash
    (cue("then"), (10, -320, 110), (0, 0, 70), 38, "cut"),                         # brine draw
    (cue("theres"), (MX + 8, -64, 8), (MX, 0, 0), 50, "cut"),                      # macro: sodium shoves minerals off
    (cue("and8"), (-70, -220, 60), (RX - 60, 0, 40), 42, "cut"),                   # down the drain
    (cue("a5"), (-25, -190, 80), (RX, 0, 60), 45, "cut"),                          # rinse, ready
    (cue("thats3"), (70, -190, 90), (BX, 0, 45), 45, "cut"),                       # salt goes down
    (cue("do2"), (20, -340, 150), (5, 0, 75), 38, "cut"),                          # CTA
    (DUR, (25, -400, 165), (5, 0, 75), 38),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(0.35, min(0.8, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
else: fx.bake_rigid(max(1, F(T_RIG0) - 5), min(FRAMES, F(cue("to3")) + 5))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)




# ================= export cues, events and projected anchors for the typography =================
AP = {"salt": (BX + 8, -0.5, SALT_Z1 - 6), "brinetank": (BX + BR_, -1, 70.0), "resintank": (RX + RR_, -1, 110.0), "bed": (RX + RR_ - 2, -0.5, 60.0),
      "riser": (RX + 1.8, -2.2, 120.0), "valve": (RX + 15, -12, RZ1 + 14), "brine": (BX + 12, -0.5, 18.0), "drain": (RX - 95, -8, 4.0), "brineline": (RX + 30, -10, RZ1 - 10),
      "scale": (PX3 + 3.2, -40.0, 2.0), "bead": (MX + 7.0, -1.0, 7.0), "na": (MX + 12, -2.0, 14.0), "ca": (MX - 12, -2.0, 18.0), "pipeout": (RX + 30, 20, RZ1 + 26)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "scale": round(cue("scale") - 0.3, 3), "swap": RR(T_CA, T_PUSH + 1.0), "full": RR(T_FULL0, T_FULL1),
          "pellets": round(T_RIG0, 3), "backwash": RR(T_BW0, T_BW1), "brine_draw": RR(T_BD0, T_BD1), "shove": round(T_SHOVE, 3), "drain": round(cue("wash"), 3),
          "rinse": RR(T_RN0, T_RN1), "salt_drop": round(cue("salt4") - 0.2, 3)}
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
