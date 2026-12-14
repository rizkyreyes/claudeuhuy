# Why retaining walls fall over (3d-105): "A retaining wall's worst enemy isn't the dirt behind it. It's the rain."
# One yard section at y = 0 (camera at -y): upper yard with the house, lower yard with a patio. Wall A = a solid concrete wall with
# clay backfill and no drainage (hook: rain, wet front, red push arrows, it leans, cracks and tips over; then the lesson: gold soil
# arrows longer with depth, rain, blue water arrows + a trapped-water pocket). Wall B = a segmental block wall with setback, a levelling
# pad, ~1 ft of clean gravel, a 4 in perforated pipe in a fabric sock, an outlet to daylight, rows glowing bottom-up for the batter,
# three geogrid layers sliding into the soil + a "one heavy block" ghost, a 4-ft mark. (G) macro: soil grains with water filling the
# gaps and pushing a wall. (W) a solid concrete wall with weep holes spilling water. Illustrative, not to scale (pipe + gravel drawn
# bigger). Generic, no brand, no text, no people. 1 unit = 1 cm.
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


# =====================================================================================================
# ================= retaining-wall-3d =================
# =====================================================================================================
EXT = fx.extensions()
DEG = math.radians
GOLD = (0.98, 0.74, 0.27); CYAN = (0.30, 0.92, 1.0); RED = (1.0, 0.30, 0.24); WATC = (0.25, 0.62, 1.0); WHITE = (1.0, 1.0, 1.0)
GX, WX = 4000.0, -5000.0                       # stations: soil-grain macro, weep-hole wall
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
# ---------- materials ----------
M_PIPEIN = mat("PipeInside", (0.10, 0.10, 0.10), rough=0.5)[0]
M_TABLE = mat("Table", (0.30, 0.18, 0.10), rough=0.45, noise=3.0)[0]
M_BACK = mat("Backdrop", (0.025, 0.03, 0.04), rough=0.85)[0]
M_SOIL = mat("Soil", (0.30, 0.21, 0.13), rough=0.95, noise=0.6)[0]
M_CLAY = mat("ClayBackfill", (0.36, 0.25, 0.15), rough=0.95, noise=0.9)[0]
M_BACKF = mat("Backfill", (0.33, 0.24, 0.15), rough=0.95, noise=0.8)[0]
M_LAWN = mat("Lawn", (0.16, 0.34, 0.10), rough=0.9, noise=1.5)[0]
M_CONC, B_CONC = concrete_mat("ConcreteWall", (0.60, 0.59, 0.56)) if "concrete_mat" in globals() else mat("ConcreteWall", (0.60, 0.59, 0.56), rough=0.8, noise=1.0)
M_FOOT = mat("Footing", (0.50, 0.49, 0.47), rough=0.9, noise=1.2)[0]
M_BLOCK, B_BLOCK = mat("WallBlock", (0.56, 0.52, 0.46), rough=0.85, noise=2.0, emit_rgb=GOLD)
M_CAP = mat("CapBlock", (0.50, 0.47, 0.42), rough=0.8, noise=2.0)[0]
M_GRAV = mat("Gravel", (0.40, 0.39, 0.36), rough=0.8, noise=6.0)[0]
M_STONE = mat("Stone", (0.36, 0.35, 0.33), rough=0.7, noise=8.0)[0]
M_STONE2 = mat("Stone2", (0.27, 0.26, 0.24), rough=0.75, noise=8.0)[0]
M_FAB, B_FAB = mat("FilterFabric", (0.22, 0.22, 0.24), rough=0.9, noise=12.0, emit_rgb=GOLD)
M_PIPE, B_PIPE = mat("DrainPipe", (0.08, 0.08, 0.09), rough=0.45, emit_rgb=GOLD)
M_SOCK, B_SOCK = mat("PipeSock", (0.75, 0.74, 0.70), rough=0.95, noise=14.0, emit_rgb=GOLD)
M_SOLID = mat("OutletPipe", (0.85, 0.85, 0.83), rough=0.4)[0]
M_GRID, B_GRID = mat("Geogrid", (0.12, 0.12, 0.13), rough=0.6, emit_rgb=GOLD)
M_PAVER = mat("Pavers", (0.62, 0.58, 0.52), rough=0.7, noise=3.0)[0]
M_SIDING = mat("Siding", (0.82, 0.80, 0.74), rough=0.7)[0]
M_ROOF = mat("Roof", (0.22, 0.22, 0.24), rough=0.8)[0]
M_WIN = emit_mat("HouseWindow", (1.0, 0.82, 0.55), 1.2)[0]
M_SHRUB = mat("Shrub", (0.12, 0.28, 0.08), rough=0.9, noise=3.0)[0]
M_GRASS = mat("Grass", (0.18, 0.40, 0.10), rough=0.9)[0]
M_GRAIN = mat("SoilGrain", (0.42, 0.30, 0.18), rough=0.85, noise=10.0)[0]
M_ARROWG, B_ARROWG = emit_mat("SoilArrow", GOLD, 1.3)
M_ARROWB, B_ARROWB = emit_mat("WaterArrow", WATC, 1.4)
M_ARROWR, B_ARROWR = emit_mat("PushArrow", RED, 1.5)
M_DIM, B_DIM = emit_mat("Dimension", CYAN, 3.0)
M_LINE, B_LINE = emit_mat("BatterLine", GOLD, 4.0)
M_WB = emit_mat("WaterBead", WATC, 3.0)[0]
M_DRIP = mat("Drip", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=WATC)[0]; bsdf_of(M_DRIP).inputs["Emission Strength"].default_value = 1.0
M_WET, F_WET = wet_mat("WetFront", (0.07, 0.05, 0.04), 0.3)
M_POCKET, F_POCKET = wet_mat("WaterPocket", (0.10, 0.30, 0.62), 0.08, emis=0.35)
M_MASS, E_MASS, X_MASS = ghost_mat("HeavyBlockGhost", GOLD, 0.0)
M_SKYD = new_mat("Sky")[0]

# ---------- events (all from words) ----------
T_SO = cue("so")                                                  # wall A (solid concrete) before, block wall B from here
T_TIPS, T_DRY = cue("tips"), cue("dry")
RAIN = [(0.0, T_DRY), (cue("now"), T_SO), (cue("water4"), cue("solid"))]
def raining(t): return any(a <= t < b for a, b in RAIN)
def is_A(t): return t < T_SO
# ================= the yard section (y = 0 cut, camera at -y) =================
YD = 900.0
ZU, ZL = 0.0, -130.0                                              # upper yard / lower yard grade
ZPAD0, ZPAD1 = -190.0, -172.0                                     # gravel levelling pad (block wall) / footing (wall A)
def lower_z(x): return ZL if x < 520 else ZL - 120.0 * ease((x - 520) / 760.0)
XG = -42.0                                                        # back of the gravel zone (block wall B)
# upper soil (always), filler soil between XG and the wall (wall A only)
box("SoilUpper", -2400, XG, 0, YD, -520, ZU - 6, M_SOIL)
box("LawnUpper", -2400, XG, 0, YD, ZU - 6, ZU, M_LAWN)
FILL_A = box("SoilFillA", XG, 0, 0, YD, ZPAD1, ZU - 6, M_CLAY); windows(FILL_A, [(0, T_SO)])
LAWN_A = box("LawnFillA", XG, 0, 0, YD, ZU - 6, ZU, M_LAWN); windows(LAWN_A, [(0, T_SO)])
box("SoilBelow", -2400, 2400, 0, YD, -2500, -520, M_SOIL)
box("SoilUnderWall", XG, 70, 0, YD, -520, ZPAD0, M_SOIL)
# lower yard: soil + lawn, flat patio then sloping down to daylight (outlet)
box("SoilLowerNear", 70, 520, 0, YD, -520, ZL - 6, M_SOIL)
box("SoilToe", 30.5, 70, 0, YD, ZPAD1, ZL - 6, M_SOIL)
for _o in (box("SoilToeA", 25, 30.5, 0, YD, ZPAD1, ZL - 6, M_SOIL), box("LawnToeA", 25, 30.5, 0, YD, ZL - 6, ZL, M_LAWN), box("SoilUnderFootA", XG, -20, 0, YD, ZPAD0, ZPAD1, M_SOIL)): windows(_o, [(0, T_SO)])
box("LawnLowerNear", 30, 520, 0, YD, ZL - 6, ZL, M_LAWN)
for k in range(40):
    xa, xb = 520 + 19.0 * k, 520 + 19.0 * (k + 1)
    zt = min(lower_z(xa), lower_z(xb))
    box(f"SoilL{k}", xa, xb + 0.5, 0, YD, -520, zt - 6, M_SOIL)
    box(f"LawnL{k}", xa, xb + 0.5, 0, YD, zt - 6, zt, M_LAWN)
box("SoilLowerFar", 1280, 2400, 0, YD, -520, lower_z(1280) - 6, M_SOIL)
box("LawnLowerFar", 1280, 2400, 0, YD, lower_z(1280) - 6, lower_z(1280), M_LAWN)
box("LawnBack", -2400, 2400, YD, 6000, ZL - 6, ZL, M_LAWN)
# patio pavers on the lower yard (life + scale)
for k in range(5):
    for j in range(4):
        rbox(f"Paver{k}_{j}", 140 + 62 * k, 199 + 62 * k, 120 + 62 * j, 179 + 62 * j, ZL, ZL + 3, 0.8, M_PAVER, seg=2)
# the house up the slope, neighbours, shrubs
box("House", -1050, -520, 260, 820, ZU, ZU + 290, M_SIDING); prism("HouseRoof", [(-1090, ZU + 290), (-480, ZU + 290), (-785, ZU + 450)], 240, 840, M_ROOF)
for k, wx in enumerate((-990, -860, -700, -600)):
    box(f"HWin{k}", wx, wx + 60, 258, 260, ZU + 120 if k % 2 else ZU + 60, (ZU + 120 if k % 2 else ZU + 60) + 80, M_WIN)
random.seed(3)
SHRUB_ME = sphere_mesh("ShrubMe", 1.0, 2)
for k, (sx, sy, s) in enumerate(((-260, 160, 38), (-200, 520, 46), (380, 330, 34), (460, 560, 42), (-1300, 400, 60), (900, 500, 50))):
    for j in range(3):
        o = obj_from(f"Shrub{k}_{j}", SHRUB_ME, M_SHRUB, loc=(sx + random.uniform(-s, s) * 0.5, sy + random.uniform(-s, s) * 0.5, (ZU if sx < 0 else lower_z(sx)) + s * 0.55))
        o.scale = (s * random.uniform(0.7, 1.0),) * 2 + (s * 0.7,)

# ================= wall A: solid concrete, clay backfill, no drainage (hook + the pressure lesson) =================
TOE = Vector((62.0, 0.0, ZPAD1 - 18))                              # tipping pivot: outer bottom corner of the footing
WA = empty("WallA", tuple(TOE))
wa_wall = box("WallAStem", -TOE.x, 25 - TOE.x, 0, YD, ZPAD1 - TOE.z, ZU + 8 - TOE.z, M_CONC); par(wa_wall, WA)
wa_foot = box("WallAFooting", -20 - TOE.x, 0, 0, YD, 0, 18, M_FOOT); par(wa_foot, WA)
for k, zc in enumerate((-60, -95)):                                # hairline cracks on the section face (glow when it leans)
    bm = bmesh.new(); add_poly(bm, [(-TOE.x + 0.5, -0.6, zc - TOE.z), (-TOE.x + 9, -0.6, zc - 6 - TOE.z), (-TOE.x + 16, -0.6, zc - 2 - TOE.z), (25 - TOE.x - 0.5, -0.6, zc - 9 - TOE.z)], 0.8, 6)
    par(mesh_obj(f"WallACrack{k}", bm, emit_mat(f"CrackMat{k}", RED, 0.0)[0]), WA)
for k in range(2):
    glow(bsdf_of(bpy.data.materials[f"CrackMat{k}"]), [(cue("leans") - 0.1, 0.0), (cue("bulges"), 5.0), (T_DRY - 0.05, 5.0), (T_DRY, 0.0)])
def tilt_A(t):
    if t >= T_DRY: return 0.0
    if t < cue("leans"): return DEG(1.5) * ease(t / cue("leans"))
    if t < T_TIPS: return DEG(1.5) + DEG(5.0) * ease((t - cue("leans")) / (T_TIPS - cue("leans")))
    p = lin((t - T_TIPS) / 0.95); return DEG(6.5) + DEG(70.0) * p * p      # accelerating fall
bake(WA, "rotation_euler", 1, [tilt_A(t) for t in TS])
windows(WA, [(0, T_SO)])
# slumping mud wedge that follows the falling wall (reads as the soil spilling over)
FILLP = empty("FillPivot", tuple(TOE))                           # the wet clay behind the wall slides out with it
for _o in (FILL_A, LAWN_A):
    par(_o, FILLP); _o.location = tuple(-TOE)
for _o in (box("VoidFillFoot", XG, 75, 30, YD, -205, -168, M_CLAY), box("VoidFillWall", XG, 40, 30, YD, -172, ZU - 2, M_CLAY)): windows(_o, [(T_TIPS, T_DRY)])
bake(FILLP, "rotation_euler", 1, [tilt_A(t) * 0.55 if T_TIPS <= t < T_DRY else 0.0 for t in TS])
# soil chunks that tumble onto the lower yard when it tips (rigid, kinematic until "tips")
CHUNKS = []
random.seed(7)
for k in range(14):
    o = obj_from(f"Chunk{k}", sphere_mesh(f"ChunkMe{k}", random.uniform(4, 8), 1), M_CLAY, loc=(random.uniform(32, 95), random.uniform(-4, 30), random.uniform(-25, ZU + 15)))
    o.scale = (1.0, 1.0, random.uniform(0.6, 0.9)); CHUNKS.append(o); windows_r(o, [(T_TIPS, T_DRY)])
CHUNK_FLOOR = box("ChunkFloor", 26, 700, -40, 120, ZL - 10, ZL, M_LAWN); CHUNK_FLOOR.hide_render = True
fx.rigid(CHUNKS, passive=[CHUNK_FLOOR], mass=0.4, friction=0.8, bounce=0.05)
# dust burst where it lands
DUSTE = box("DustEmitter", 60, 260, -20, 40, ZL + 2, ZL + 3, M_CLAY)
pm_dust = fx.particles(DUSTE, "dust", F(T_TIPS + 0.6), F(T_TIPS + 1.2), count=500)

# ---------- pressure arrows on the back of wall A (grow with depth): soil (gold), water (blue), total push (red, hook) ----------
ARR = {"g": [], "b": [], "r": []}
for k in range(6):
    z = -18 - 27 * k; depth = ZU - z; L_ = 12 + 0.32 * depth
    for kind, m_, wscale, dz, yy in (("g", M_ARROWG, 1.0, 4.0, -1.5), ("b", M_ARROWB, 1.0, -4.5, -1.8), ("r", M_ARROWR, 1.0, 0.0, -2.1)):
        Lk = L_ * (2.1 if kind == "r" else (0.9 if kind == "b" else 1.0))
        bm = bmesh.new(); add_arrow(bm, (0, 0), (1, 0), Lk, 6.0 if kind != "r" else 8.0, y=0.0)
        a = mesh_obj(f"Arrow{kind}{k}", bm, m_); a.location = (-2 - Lk, yy, z + dz); ARR[kind].append(a)
for k, a in enumerate(ARR["r"]):                                  # hook: total push, grows x3-ish on "triple"
    a.location.x = -2.0
    bm_ = a.data
    windows(a, [(0, T_TIPS)])
    bake_scale(a, lambda t, k=k: ((0.45 + 0.55 * ease((t - cue("triple")) / 0.7)) * (1.0 + 0.06 * math.sin(7 * t + k)), 1.0, 1.0))
for a in ARR["r"]:                                                 # origin at the tip side so scaling grows to the left
    for v in a.data.vertices: v.co.x -= 0.0
for k, a in enumerate(ARR["g"]): windows(a, [(cue("pushes") - 0.1 + 0.08 * k, T_SO)])
for k, a in enumerate(ARR["b"]): windows(a, [(cue("presses") - 0.1 + 0.08 * k, T_SO)])
# rebuild the red arrows with their tip at the local origin (so x-scale grows them away from the wall)
for k, a in enumerate(ARR["r"]):
    me = a.data; xs = [v.co.x for v in me.vertices]; mx = max(xs)
    for v in me.vertices: v.co.x -= mx
# wet front overlay on the soil behind wall A (descending dark wet sheet, z threshold keyed)
box("WetFrontUpper", -2400, 0, -0.9, -0.6, -500, ZU - 6, M_WET)
def wet_depth(t):
    if t < T_DRY: return 1.0
    if cue("now") <= t < T_SO: return min(1.0, ease((t - cue("rains")) / 3.0))
    if cue("water4") <= t: return 0.0                               # block wall: the beads tell it
    return 0.0
nt = M_WET.node_tree; N_, L_ = nt.nodes, nt.links
geo = N_.new("ShaderNodeNewGeometry"); sep = N_.new("ShaderNodeSeparateXYZ"); L_.new(geo.outputs["Position"], sep.inputs[0])
thr = N_.new("ShaderNodeValue"); keyval(thr.outputs[0], [(TS[i], -10.0 - 200.0 * wet_depth(TS[i])) for i in range(0, len(TS), 5)])
cmp_ = MATH(nt, "GREATER_THAN", sep.outputs["Z"], thr.outputs[0])
fac_v = N_.new("ShaderNodeValue"); keyval(fac_v.outputs[0], [(0.0, 0.42), (T_DRY - 0.05, 0.42), (T_DRY, 0.0), (cue("rains"), 0.0), (cue("rains") + 0.5, 0.42), (T_SO - 0.05, 0.42), (T_SO, 0.0)])
L_.new(MATH(nt, "MULTIPLY", cmp_, fac_v.outputs[0]), F_WET)
# trapped-water pocket against the back of wall A (hook + hydrostatic beat)
POCK = box_at("WaterPocket", XG + 4, -1, -1.3, -1.0, ZPAD1, ZU - 30, M_POCKET)
def pocket_h(t):
    if t < T_DRY: return 0.85
    if cue("presses") - 0.6 <= t < T_SO: return 0.15 + 0.7 * ease((t - cue("presses") + 0.6) / 1.6)
    return 0.0
bake(POCK, "scale", 2, [max(0.001, pocket_h(t)) for t in TS])
keyval(F_POCKET, [(0.0, 0.55), (T_TIPS + 0.3, 0.55), (T_TIPS + 0.6, 0.0), (cue("presses") - 0.7, 0.0), (cue("presses") - 0.2, 0.55), (T_SO - 0.05, 0.55), (T_SO, 0.0)])

# ================= wall B: segmental block wall with setback, gravel, perforated pipe in a sock, outlet =================
ROWS, RH, BD, SB = 9, 20.0, 30.0, 2.2                             # rows, row height, block depth (x), setback per row
ZB0 = ZPAD0 + 18                                                   # bottom of the first row (on the levelling pad)
def row_x(k): return 30.0 - SB * k                                 # front face x of row k
BLOCKS = []
for k in range(ROWS):
    z0 = ZB0 + RH * k; xf = row_x(k); off = 0.0 if k % 2 == 0 else 22.5
    row = []
    for j in range(-1, 20):
        y0, y1 = max(0.0, off + 45 * j + 0.5), min(YD, off + 45 * (j + 1) - 0.5)
        if y1 - y0 < 4: continue
        b_ = rbox(f"Block{k}_{j}", xf - BD, xf, y0, y1, z0 + 0.3, z0 + RH - 0.3, 1.2, M_BLOCK if k < ROWS - 1 else M_CAP, seg=2)
        row.append(b_)
    BLOCKS.append(row)
PAD = box("LevellingPad", XG, 62, 0, YD, ZPAD0, ZB0, M_GRAV)
# gravel zone (clean stone, ~1 ft behind the blocks), grows from the bottom on "gravel"
ZGT = ZU - 22.0
GRAV = prism("GravelZone", [(XG, ZB0), (row_x(0) - BD + 0.2, ZB0), (row_x(ROWS - 1) - BD + 0.2, ZGT), (XG, ZGT)], -0.2, YD, M_GRAV)
GRAV.location.z = 0
def grav_h(t):
    if t < T_SO: return 0.0
    if t < cue("gravel") - 0.3: return 0.001
    return max(0.001, ease((t - cue("gravel") + 0.3) / 1.6))
for v in GRAV.data.vertices: v.co.z -= ZB0
GRAV.location.z = ZB0
bake(GRAV, "scale", 2, [grav_h(t) for t in TS])
CAP = box("SoilCapB", XG, row_x(ROWS - 1) - BD, 0, YD, ZGT, ZU - 6, M_BACKF); LAWNB = box("LawnCapB", XG, row_x(ROWS - 1) - BD, 0, YD, ZU - 6, ZU, M_LAWN)
for o in (CAP, LAWNB): windows(o, [(cue("thick"), DUR + 1)])
FABL = box_at("FabricBack", XG - 1.2, XG, -0.3, YD, ZB0, ZGT + 2, M_FAB)
bake(FABL, "scale", 2, [max(0.001, grav_h(t)) for t in TS])
# stones scattered on the gravel section face
STN = obj_from("StoneInst", sphere_mesh("StoneMe", 1.6, 1), M_STONE, loc=(0, 0, -3000))
STN2 = obj_from("StoneInst2", sphere_mesh("StoneMe2", 1.2, 1), M_STONE2, loc=(0, 0, -3000))
bm = bmesh.new(); add_box(bm, XG + 1, -19.0, -0.4, 0.0, ZB0 + 8.5 + 6.0 + 3 - ZB0, ZGT - ZB0 - 1)
GFACE = mesh_obj("GravelFace", bm, M_GRAV); GFACE.location.z = ZB0
bake(GFACE, "scale", 2, [grav_h(t) for t in TS])
fx.scatter(GFACE, STN, density=0.04, scale_min=0.6, scale_max=1.3, seed=11)
fx.scatter(GFACE, STN2, density=0.03, scale_min=0.6, scale_max=1.2, seed=12)
# poured stones (rigid, kinematic until "gravel")
STONES = []
random.seed(5)
for k in range(24):
    o = obj_from(f"Pour{k}", sphere_mesh(f"PourMe{k}", random.uniform(1.8, 2.8), 1), M_STONE if k % 2 else M_STONE2,
                 loc=(random.uniform(XG + 5, -BD - 6), random.uniform(-3, 3), ZU + 30 + 8 * k))
    STONES.append(o); windows_r(o, [(cue("gravel") - 0.2, cue("water4"))])
SFLOOR = box("StoneFloor", XG, -BD, -12, 30, ZB0 - 2, ZB0, M_GRAV); SFLOOR.hide_render = True
fx.rigid(STONES, passive=[SFLOOR], mass=0.05, friction=0.7, bounce=0.1)
for o in STONES + CHUNKS:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F((cue("gravel") - 0.1) if o in STONES else T_TIPS + 0.1))
        linearize(o)
    except Exception as e: print("[fx] kinematic key skipped", e)
# perforated drain pipe (4 in, drawn a bit bigger) along the base, in a fabric sock; drops in on "out"
XC, ZPC, RP = -22.0, ZB0 + 8.5, 6.0
PIPEG = empty("PipeRoot", (XC, 0, ZPC))
bm = sweep_bm([Vector((0, 0, 0)), Vector((0, YD, -8))], [RP, RP], 36, cap=False); cut_front(bm, 0.0, fill=False)
po = mesh_obj("DrainPipeMesh", bm, M_PIPE, parent=PIPEG); solidify(po, 0.6)
bm = sweep_bm([Vector((0, 0, 0)), Vector((0, YD, -8))], [RP + 0.9, RP + 0.9], 36, cap=False); cut_front(bm, 0.0, fill=False)
SOCK = mesh_obj("PipeSockMesh", bm, M_SOCK, parent=PIPEG)
for k in range(8):
    for a in (DEG(-60), DEG(-120)):
        h = cyl(f"Hole{k}_{a:.1f}", 1.0, 1.6, "Y", (0, 0, 0), M_PIPEIN, parent=PIPEG, seg=10)
        h.location = (RP * math.cos(a) * 1.02, 6 + 18 * k, RP * math.sin(a) * 1.02)
        h.rotation_euler = (DEG(90), 0, a - DEG(90))
bake_loc(PIPEG, lambda t: (XC, 0, ZPC + drop(t, cue("out") - 0.2, h=140.0, d=0.6)))
windows(PIPEG, [(cue("out") - 0.25, DUR + 1)])
windows(SOCK, [(cue("wrapped"), DUR + 1)])
bake(SOCK, "scale", 1, [max(0.001, ease((t - cue("wrapped")) / 0.8)) for t in TS])
glow(B_PIPE, [(cue("four") - 0.1, 0.0), (cue("four") + 0.2, 1.0), (cue("wrapped"), 0.0)])
glow(B_SOCK, [(cue("fabric") - 0.1, 0.0), (cue("fabric") + 0.2, 0.9), (cue("the13"), 0.0)])
glow(B_FAB, [(cue("fabric") - 0.1, 0.0), (cue("fabric") + 0.2, 0.7), (cue("the13"), 0.0)])
PCUT = cutter("PipeCut", [Vector((XC, -20, ZPC)), Vector((XC, YD + 20, ZPC - 8))], [RP + 1.6, RP + 1.6]); boolean(GRAV, PCUT)
# 1-foot bracket across the gravel (cyan)
def hbracket(name, x0, x1, z):
    bm = bmesh.new()
    for p0, p1 in (((x0, -2.5, z), (x1, -2.5, z)), ((x0, -2.5, z - 5), (x0, -2.5, z + 5)), ((x1, -2.5, z - 5), (x1, -2.5, z + 5))): add_seg(bm, p0, p1, 0.8, 6)
    return mesh_obj(name, bm, M_DIM)
def vbracket(name, x, z0, z1):
    bm = bmesh.new()
    for p0, p1 in (((x, -3, z0), (x, -3, z1)), ((x - 6, -3, z0), (x + 6, -3, z0)), ((x - 6, -3, z1), (x + 6, -3, z1))): add_seg(bm, p0, p1, 1.0, 6)
    return mesh_obj(name, bm, M_DIM)
DIM1 = hbracket("Dim1ft", XG, -BD - 1, ZB0 + 95); windows(DIM1, [(cue("foot") - 0.1, cue("water4"))])
# outlet: solid pipe from the drain under the lower yard to daylight on the slope
OUT_PTS = [(XC, 0, ZPC - 2), (40, 0, ZPC - 6), (400, 0, ZPC - 12), (800, 0, lower_z(800) - 24), (1080, 0, lower_z(1080) + 3)]
OUTP = tube_full("Outlet", OUT_PTS, 4.5, M_SOLID); windows(OUTP, [(cue("out"), DUR + 1)])
cyl("OutletGrate", 6.5, 3, "X", (1083, 0, lower_z(1080) + 3), M_SOLID, seg=24)
OEM = cyl("OutletEmitter", 2.0, 1.0, "X", (1086, -2, lower_z(1080) + 3), M_WB, seg=8)
pm_out = fx.particles(OEM, "rain", F(cue("runs") - 0.2), F(cue("solid")), count=320)
if pm_out:
    ps = pm_out.particle_system.settings; ps.normal_factor = 45; ps.lifetime = 14; ps.particle_size = 1.0; ps.instance_object.data.materials[0] = M_DRIP
# water beads: through the soil (slow) -> gravel (fast) -> into the pipe from below -> outlet to daylight
def soil_path(x0):
    return Path([Vector((x0, -2.6, ZU - 6)), Vector((x0 + 12, -2.6, -60)), Vector((XG - 6, -2.6, -110)), Vector((XG + 6, -2.6, -125)),
                 Vector((XC - 4, -2.6, ZB0 + 1)), Vector((XC, -2.6, ZPC - RP - 1)), Vector((XC, -2.6, ZPC))])
def bead_dist(x0):
    """distance along the path: slow through soil (8 cm/s), fast in gravel (60 cm/s)"""
    P = soil_path(x0); s_g = 0.0
    for i in range(len(P.p) - 1):
        if P.p[i + 1].x >= XG: s_g = P.s[i] + (XG - P.p[i].x) / max(1e-3, (P.p[i + 1].x - P.p[i].x)) * (P.s[i + 1] - P.s[i]); break
    out, s = [], 0.0
    for t in TS:
        out.append(s % P.L); s += (8.0 if (s % P.L) < s_g else 60.0) / FPS
    return P, out
for k, x0 in enumerate((-330, -260, -200, -150, -110, -80)):
    P, dist = bead_dist(x0)
    me = sphere_mesh(f"SoilB{k}", 2.2); me.materials.append(M_WB)
    for i in range(6):
        o = obj_from(f"SoilB{k}_{i}", me)
        off = i * P.L / 6 + 13 * k
        bake_loc(o, lambda t, P=P, dist=dist, off=off: tuple(P.at((off + dist[min(FRAMES - 1, int(round(t * FPS)))]) % P.L)))
        windows(o, [(cue("water4"), cue("solid"))])
beads("OutB", Path([Vector((p[0], -5.2, p[2])) for p in OUT_PTS]), 24, 2.4, M_WB, [(cue("rises") - 0.2, cue("solid"))], 140.0)
# setback: rows glow bottom-up on "each ... below"; a gold batter line along the front faces + a white plumb line
T_ROW0, T_ROW1 = cue("each"), cue("below")
for k in range(ROWS):
    m_k, b_k = mat(f"RowGlow{k}", (0.56, 0.52, 0.46), rough=0.85, noise=2.0, emit_rgb=GOLD)
    for b_ in BLOCKS[k]: b_.data.materials[0] = m_k
    tk = T_ROW0 + (T_ROW1 - T_ROW0) * k / (ROWS - 1)
    glow(b_k, [(tk - 0.05, 0.0), (tk + 0.12, 1.4), (tk + 0.7, 0.35), (cue("taller"), 0.35), (cue("taller") + 0.3, 0.0)])
BATTER = mesh_obj("BatterLine", (lambda bm: (add_seg(bm, (row_x(0) + 1.5, -3, ZB0), (row_x(ROWS - 1) + 1.5, -3, ZB0 + RH * ROWS), 1.0, 6), bm)[1])(bmesh.new()), M_LINE)
PLUMB = mesh_obj("PlumbLine", (lambda bm: (add_seg(bm, (row_x(0) + 1.5, -3, ZB0), (row_x(0) + 1.5, -3, ZB0 + RH * ROWS), 0.6, 6), bm)[1])(bmesh.new()), emit_mat("Plumb", WHITE, 2.0)[0])
for o in (BATTER, PLUMB): windows(o, [(cue("lean") - 0.1, cue("taller"))])
# geogrid: three mesh layers between rows, sliding back into the soil on "geogrid"
GRIDS = []
for g, k in enumerate((2, 4, 6)):
    z = ZB0 + RH * k
    bm = bmesh.new()
    for i in range(24):                                            # ribs along x (mesh look on the section face) + one sheet
        add_box(bm, -6.0 * i - 3, -6.0 * i - 1.6, -1.6, YD, -0.9, 0.9)
    add_box(bm, -145, 0, -1.2, YD, -0.5, 0.5)
    o = mesh_obj(f"Geogrid{g}", bm, M_GRID); o.location = (row_x(k) - 4, 0, z); GRIDS.append(o)
    tg = cue("geogrid") + 0.25 * g
    bake(o, "scale", 0, [max(0.001, ease((t - tg) / 0.9)) for t in TS])
    windows(o, [(tg - 0.05, DUR + 1)])
glow(B_GRID, [(cue("mesh") - 0.1, 0.0), (cue("mesh") + 0.2, 1.4), (cue("so3"), 0.6), (cue("in4"), 0.0)])
MASS = box("HeavyBlockGhost", row_x(6) - 155, row_x(0), -0.75, -0.55, ZB0, ZU, M_MASS)
ghost_keys(E_MASS, X_MASS, [(0, 0.0, GOLD), (cue("becomes") - 0.1, 0.0, GOLD), (cue("becomes") + 0.3, 0.16, GOLD), (cue("block2") + 0.3, 0.2, GOLD), (cue("in4") - 0.2, 0.0, GOLD)])
# 4-ft height mark (bottom of the pad up 122 cm) on "four feet"
DIM4 = vbracket("Dim4ft", row_x(0) + 22, ZPAD0, ZPAD0 + 122.0); windows(DIM4, [(cue("four2") - 0.15, cue("follow"))])
M_TOPL = emit_mat("FourFtLine", GOLD, 3.0)[0]
TOPL = mesh_obj("FourFtLine", (lambda bm: (add_seg(bm, (row_x(0) - 40, -3.2, ZPAD0 + 122), (row_x(0) + 30, -3.2, ZPAD0 + 122), 0.6, 6), bm)[1])(bmesh.new()), M_TOPL)
windows(TOPL, [(cue("four2") - 0.15, cue("follow"))])
for row in BLOCKS:
    for b_ in row: windows(b_, [(T_SO, DUR + 1)])
windows(PAD, [(T_SO, DUR + 1)])

# ================= (G) macro: soil grains, water filling every gap and pushing on a wall =================
studio("GStudio", GX, ztab=-60.0, w=420)
random.seed(21)
GR = sphere_mesh("GrainMe", 1.0, 2)
for k in range(90):
    gx, gz = GX - 100 + (k % 15) * 13 + random.uniform(-2.5, 2.5), -55 + (k // 15) * 12 + random.uniform(-2, 2)
    o = obj_from(f"Grain{k}", GR, M_GRAIN, loc=(gx, random.uniform(2, 12), gz))
    s_ = random.uniform(5.2, 7.2); o.scale = (s_, s_ * random.uniform(0.8, 1.1), s_ * random.uniform(0.75, 1.0))
    o.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3))
box("GWall", GX + 98, GX + 118, -20, 60, -60, 30, M_CONC)
M_GW, F_GW = wet_mat("GrainWater", (0.10, 0.30, 0.62), 0.08, emis=0.35); F_GW.default_value = 0.5
GWATER = box_at("GWater", GX - 108, GX + 97, -1, 16, -60, 10, M_GW)
bake(GWATER, "scale", 2, [max(0.001, ease((t - cue("fills")) / 1.6)) for t in TS])
for k in range(4):
    bm = bmesh.new(); add_arrow(bm, (GX + 55, -12 - 0.0 + 0 * k), (1, 0), 38, 7.0, y=-14.0)
    a = mesh_obj(f"GArrow{k}", bm, M_ARROWB); a.location.z = -48 + 20 * k - (-12)
    windows(a, [(cue("nowhere") + 0.06 * k, cue("presses") + 0.3)])
GDROP = beads("GDrop", Path([Vector((GX - 90 + 30 * i, -8, 60)) for i in range(2)] + [Vector((GX - 40, -8, 20)), Vector((GX - 30, -8, -20))]), 6, 2.0, M_WB, [(cue("water2") - 0.2, cue("grains"))], 60.0)
area("GKey", (GX - 160, -240, 160), 220, 1.6e5, (1.0, 0.95, 0.9), (GX, 0, -10))
area("GFill", (GX + 200, -160, 40), 180, 0.7e5, (0.75, 0.85, 1.0), (GX, 0, -10))

# ================= (W) a solid concrete wall with weep holes =================
WG = 0.0
box("WSoil", WX - 900, WX - 32, 0, 2500, -80, 160, M_SOIL); box("WGround", WX - 900, WX + 900, 0, 2500, -600, -80, M_SOIL)
box("WLawnUp", WX - 900, WX - 32, 0, 2500, 160, 166, M_LAWN)
box("WGravel", WX - 32, WX, 0, 2500, -50, 150, M_GRAV)
bm = bmesh.new(); add_box(bm, WX - 31, WX - 1, -0.4, 0.0, 0, 199); WGF = mesh_obj("WGravelFace", bm, M_GRAV); WGF.location.z = -50
fx.scatter(WGF, STN, density=0.04, scale_min=0.6, scale_max=1.3, seed=31)
WWALL = box("WStem", WX, WX + 28, 0, 2500, -50, 170, M_CONC)
box("WFooting", WX - 40, WX + 90, 0, 2500, -80, -50, M_FOOT)
box("WSoilLow", WX + 90, WX + 900, 0, 2500, -80, 2, M_SOIL); box("WSoilToe", WX + 28, WX + 90, 0, 2500, -50, 2, M_SOIL); box("WLawnLow", WX + 28, WX + 900, 0, 2500, 2, 8, M_LAWN)
WEEPS = []
for k, wy in enumerate((0.0, 120.0, 240.0, 360.0)):
    bm = bmesh.new(); add_cyl(bm, 3.2, 36, "X", (WX + 14, wy, 22), seg=20)
    if wy == 0.0: cut_front(bm, 0.0, fill=False)
    o = mesh_obj(f"Weep{k}", bm, M_SOLID); WEEPS.append(o)
    em = cyl(f"WeepEm{k}", 1.4, 1.0, "X", (WX + 33, wy - (1.8 if wy == 0 else 0), 22), M_WB, seg=8)
    pm = fx.particles(em, "rain", F(cue("weep")), F(cue("then")), count=400)
    if pm:
        ps = pm.particle_system.settings; ps.normal_factor = 60; ps.lifetime = 12; ps.particle_size = 1.4; ps.instance_object.data.materials[0] = M_DRIP
    em.show_instancer_for_render = False; em.show_instancer_for_viewport = False
beads("WeepB", Path([Vector((WX - 120, -2.5, 150)), Vector((WX - 60, -2.5, 80)), Vector((WX - 20, -2.5, 40)), Vector((WX - 6, -2.5, 23)), Vector((WX + 36, -2.5, 22))]), 10, 2.2, M_WB, [(cue("holes") - 0.3, cue("then"))], 70.0)
area("WKey", (WX + 200, -300, 260), 300, 2.4e5, (1.0, 0.95, 0.88), (WX, 0, 60))

EMITTERS = [OEM, DUSTE]
# ================= world + lights =================
fx.hdri("forest", strength=0.5, show_background=False)
_nt = M_SKYD.node_tree; _b = bsdf_of(M_SKYD)
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _sep = _nt.nodes.new("ShaderNodeSeparateXYZ"); _nt.links.new(_tc.outputs["Object"], _sep.inputs[0])
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = -400; _mr.inputs[2].default_value = 2500; _nt.links.new(_sep.outputs["Z"], _mr.inputs[0])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.62, 0.66, 0.70, 1); _cr.color_ramp.elements[1].color = (0.30, 0.36, 0.46, 1)
_nt.links.new(_mr.outputs[0], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Emission Color"]); _b.inputs["Emission Strength"].default_value = 1.0
_b.inputs["Base Color"].default_value = (0, 0, 0, 1)
box("SkyBackdrop", -30000, 30000, 5900, 6000, -900, 6000, M_SKYD)
random.seed(4)
for k_ in range(6):
    hx = -2600 + 900 * k_ + random.uniform(-80, 80); hz = ZU if hx < 0 else ZL
    box(f"NHouse{k_}", hx, hx + 380, 3200, 3500, hz, hz + 260, M_SIDING); prism(f"NRoof{k_}", [(hx - 30, hz + 260), (hx + 410, hz + 260), (hx + 190, hz + 380)], 3180, 3520, M_ROOF)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 2.0; sun_d.angle = DEG(6); sun_d.color = (0.92, 0.95, 1.0)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (DEG(50), DEG(20), DEG(-30))
light_keys(sun_d, [(0, 1.2), (T_DRY - 0.05, 1.2), (T_DRY, 2.4), (cue("now") - 0.05, 2.4), (cue("now") + 0.3, 1.2), (T_SO - 0.05, 1.2), (T_SO, 2.4), (cue("water4") - 0.05, 2.4), (cue("water4") + 0.3, 1.2), (cue("solid") - 0.05, 1.2), (cue("solid"), 2.6)])
area("YFill", (-100, -900, 200), 900, 5.0e6, (0.85, 0.90, 1.0), (-50, 0, -100))
area("WallKey", (-140, -300, 40), 240, 2.6e5, (1.0, 0.95, 0.88), (-20, 0, -100))
area("FrontKey", (260, -320, -20), 240, 2.2e5, (1.0, 0.93, 0.85), (30, 0, -110))
fx.glare(threshold=1.0, strength=0.3, size=7)
# rain
RAINE = box("RainEmitter", -1400, 1400, -500, 600, 600, 601, M_WB)
pm_rain = fx.particles(RAINE, "rain", 1, FRAMES, count=7000)
if pm_rain:
    ps = pm_rain.particle_system.settings; ps.instance_object.data.materials[0] = M_DRIP; ps.particle_size = 0.6; ps.lifetime = 30
    windows(ps.instance_object, RAIN)
EMITTERS.append(RAINE)
# lawn tufts
gr = bmesh.new()
for k in range(5):
    a = k * 1.25; add_seg(gr, (0, 0, 0), (1.5 * math.cos(a), 1.5 * math.sin(a), 7), 0.3, seg=4)
GRASS = mesh_obj("GrassTuft", gr, M_GRASS); GRASS.location = (0, 0, -3000)
for nm in ("LawnUpper", "LawnLowerNear", "LawnCapB") + tuple(f"LawnL{k}" for k in range(0, 40, 5)):
    o = bpy.data.objects.get(nm)
    if o: fx.scatter(o, GRASS, density=0.008, scale_min=0.6, scale_max=1.4, seed=len(nm))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
def S(loc, tgt, k=0.62):
    l, g = Vector(loc), Vector(tgt); return tuple(g + (l - g) * k)
SHOTS = [
    (0.0, S((-30, -520, -20), (-10, 0, -75)), (-10, 0, -75), 28),                                         # hook: wall A in the rain, red push arrows, starts to lean
    (T_TIPS - 0.01, S((-10, -560, -10), (10, 0, -75)), (10, 0, -75), 28),
    (T_TIPS, S((160, -720, 10), (110, 0, -120)), (110, 0, -120), 26, "cut"),                                # it tips into the yard
    (T_DRY - 0.01, S((170, -760, 20), (110, 0, -120)), (110, 0, -120), 26),
    (T_DRY, S((-90, -430, -60), (-60, 0, -95)), (-60, 0, -95), 30, "cut"),                                 # dry soil already pushes, harder deeper (gold)
    (cue("now") - 0.01, S((-80, -400, -70), (-55, 0, -95)), (-55, 0, -95), 30),
    (cue("now"), S((-160, -620, -10), (-90, 0, -90)), (-90, 0, -90), 28, "cut"),                           # now it rains: wet front sinks
    (cue("water2") - 0.01, S((-150, -580, -20), (-85, 0, -90)), (-85, 0, -90), 28),
    (cue("water2"), (GX + 10, -160, -10), (GX, 0, -28), 32, "cut"),                  # macro: water fills every gap, pushes the wall
    (cue("presses") - 0.01, (GX + 30, -140, -14), (GX + 20, 0, -28), 32),
    (cue("presses"), S((-80, -400, -60), (-40, 0, -95)), (-40, 0, -95), 30, "cut"),                        # back: blue arrows on top of gold
    (T_SO - 0.01, S((-60, -360, -70), (-30, 0, -100)), (-30, 0, -100), 30),
    (T_SO, S((60, -560, -20), (-10, 0, -100)), (-10, 0, -100), 28, "cut"),                                  # the good wall: block wall, pipe drops, gravel
    (cue("water4") - 0.01, S((40, -470, -40), (-20, 0, -100)), (-20, 0, -100), 28),
    (cue("water4"), S((-170, -640, -20), (-110, 0, -100)), (-110, 0, -100), 27, "cut"),                      # rain again: beads slow in soil, fast in gravel
    (cue("at") - 0.01, S((-150, -580, -30), (-100, 0, -105)), (-100, 0, -105), 27),
    (cue("at"), S((-5, -230, ZPC + 30), (XC, 0, ZPC + 4)), (XC, 0, ZPC + 4), 34, "cut"),                      # the perforated pipe in its sock
    (cue("runs") - 0.01, (0, -210, ZPC + 26), (XC, 0, ZPC + 4), 34),
    (cue("runs"), (950, -420, lower_z(1000) + 60), (1060, 0, lower_z(1060)), 30, "cut"), # out to daylight
    (cue("solid") - 0.01, (980, -380, lower_z(1000) + 50), (1070, 0, lower_z(1070)), 30),
    (cue("solid"), (WX + 230, -270, 95), (WX + 26, 140, 30), 28, "cut"),                # weep holes in a solid wall
    (cue("then") - 0.01, (WX + 210, -240, 85), (WX + 26, 140, 30), 28),
    (cue("then"), S((330, -480, -40), (20, 80, -95)), (20, 80, -95), 28, "cut"),                           # the wall fights back: setback rows glow
    (cue("taller") - 0.01, S((300, -440, -50), (20, 80, -95)), (20, 80, -95), 28),
    (cue("taller"), S((-80, -620, -20), (-60, 0, -95)), (-60, 0, -95), 27, "cut"),                         # geogrid + one heavy block
    (cue("in4") - 0.01, S((-70, -580, -25), (-55, 0, -95)), (-55, 0, -95), 27),
    (cue("in4"), S((120, -560, -40), (40, 0, -100)), (40, 0, -100), 28, "cut"),                            # over 4 ft: permit (and often an engineer)
    (cue("follow") - 0.01, (110, -600, -30), (40, 0, -100), 28),
    (cue("follow"), (-120, -820, 330), (-120, 120, -100), 24, "cut"),                         # CTA: the whole yard, house up the slope
    (DUR, (-140, -980, 400), (-140, 120, -100), 24),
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
else: fx.bake_rigid(max(1, F(T_TIPS) - 6), min(FRAMES, F(cue("water4"))))
print("[fx] fluid not used: water in the wall moves through soil and gravel (porous flow); wet-front shader, pocket ghost and beads show it; outlet + weep spills = particles")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
AP = {"wall": (12, -2, -90), "soil": (-95, -2, -55), "gravel": (-36, -2, -60), "pipe": (XC + 4, -2, ZPC + 2), "sock": (XC - 4, -2, ZPC + RP + 1),
      "blocks": (row_x(3) - 6, -2, ZB0 + RH * 3.5), "outlet": (1080, -4, lower_z(1080) + 8), "pad": (15, -2, (ZPAD0 + ZB0) / 2),
      "geogrid": (-90, -2, ZB0 + RH * 4), "weep": (WX + 30, -3, 22), "grains": (GX - 30, -12, -10), "water": (GX + 40, -12, 0),
      "pocket": (-20, -2, -120), "fabric": (XG, -2, -110)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "rain": [[round(a, 3), round(min(b, DUR), 3)] for a, b in RAIN],
          "tips": round(T_TIPS, 3), "fall_land": round(T_TIPS + 0.95, 3), "wallB": round(T_SO, 3), "pipe_land": round(cue("out") + 0.4, 3),
          "gravel": round(cue("gravel") - 0.3, 3), "rows": [round(T_ROW0 + (T_ROW1 - T_ROW0) * k / (ROWS - 1), 3) for k in range(ROWS)],
          "grids": [round(cue("geogrid") + 0.25 * g, 3) for g in range(3)]}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
fx.upgrade(os.path.join(os.path.dirname(os.path.abspath(__file__)), "upgrade.json"))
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
