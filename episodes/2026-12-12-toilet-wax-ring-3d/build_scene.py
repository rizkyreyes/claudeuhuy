# The ring of wax under your toilet (3d-59): "Under every toilet sits a squashed ring of wax, and it's the only seal between your floor and the sewer."
# Bathroom floor cut in section through the toilet's outlet (plane y = 0, through both closet bolts; everything kept is y >= 0, camera at -y):
# tile, plywood subfloor, joists (cut ends), drywall ceiling of the room below, 3-inch drain rising between two joists into the closet flange
# (on top of the finished floor, screwed down), two closet bolts, the wax ring, and the toilet (half lathe: pedestal shell, foot + boss, bowl,
# outlet channel ending in the horn; tank, seat and lid behind the cut). The toilet lifts away and lands: the horn squashes the wax
# (wax height follows the toilet), nuts snug down; flush = blue beads (Mantaflow horn shot on the laptop); sewer gas = green beads stopped
# by the seal. Then the toilet rocks on its base edges, the wax stays squashed (does not spring back), a gap opens (red), each flush sends seep
# beads sideways into the subfloor (wet -> rot mask), drips fall in the joist bay (particles), rotten chunks drop (rigid), a stain spreads on the
# ceiling below. Fix: new ring, shims, bolts snug (crank = crack what-if), fresh subfloor.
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

# ---------- materials ----------
M_FLOOR = tiles("Planks", (0.42, 0.26, 0.14), (0.36, 0.22, 0.12), 0.012, plane="XY")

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

# ================= materials =================
M_PORC, B_PORC = mat("Porcelain", (0.92, 0.93, 0.95), rough=0.12, emit_rgb=RED)
M_PCUT, B_PCUT = mat("PorcelainCut", (0.80, 0.82, 0.86), rough=0.5, emit_rgb=(1, 1, 1)); B_PCUT.inputs["Emission Strength"].default_value = 0.12
M_SEATM, _ = mat("SeatPlastic", (0.88, 0.88, 0.86), rough=0.3)
M_CHROME, _ = mat("Chrome", (0.9, 0.9, 0.92), rough=0.08, metallic=1.0)
M_WAX, B_WAX = mat("Wax", (0.93, 0.66, 0.25), rough=0.45, emit_rgb=GOLD)
M_WAXCUT, B_WAXCUT = mat("WaxCut", (0.98, 0.76, 0.36), rough=0.6, emit_rgb=GOLD); B_WAXCUT.inputs["Emission Strength"].default_value = 0.08
M_FLG, B_FLG = mat("FlangeABS", (0.10, 0.10, 0.11), rough=0.35, emit_rgb=CYAN)
M_FLGCUT, B_FLGCUT = mat("FlangeCut", (0.26, 0.26, 0.28), rough=0.5, emit_rgb=CYAN)
M_PIPE, B_PIPE = mat("DrainPVC", (0.80, 0.80, 0.77), rough=0.3, emit_rgb=CYAN)
M_PIPECUT, _ = mat("DrainCut", (0.92, 0.92, 0.90), rough=0.5)
M_BRASS, B_BRASS = mat("Brass", (0.85, 0.62, 0.28), rough=0.25, metallic=1.0, emit_rgb=CYAN)
M_SCREW, _ = mat("Screw", (0.7, 0.7, 0.72), rough=0.3, metallic=1.0)
M_TILE = tiles("FloorTile", (0.86, 0.86, 0.84), (0.82, 0.82, 0.80), 0.033, plane="XY")
M_TILECUT, _ = mat("TileCut", (0.72, 0.70, 0.66), rough=0.6)
M_WALLT = tiles("WallTile", (0.62, 0.78, 0.80), (0.58, 0.74, 0.77), 0.05, plane="XZ")
M_BACKD, B_BACKD = mat("Backdrop", (0.02, 0.03, 0.05), rough=0.9, emit_rgb=(0.05, 0.12, 0.18)); B_BACKD.inputs["Emission Strength"].default_value = 0.6
M_BELOW, _ = mat("BelowWall", (0.30, 0.33, 0.36), rough=0.8)
M_SEAL_GLOW, B_SG = emit_mat("SealGlow", CYAN, 0.0)
M_GAPGLOW, B_GAP = emit_mat("GapGlow", RED, 0.0)
M_BEADW, _ = emit_mat("BeadWater", BLUE, 1.3)
M_BEADL, _ = emit_mat("BeadLeak", BLUE, 1.6)
M_BEADG, _ = emit_mat("BeadGas", GAS, 1.6)
M_DRIP, _ = emit_mat("Drip", BLUE, 2.5)
M_SHIM, _ = mat("Shim", (0.92, 0.92, 0.88), rough=0.4)
M_CRACK, B_CRACK = emit_mat("CrackRed", RED, 0.0)
M_ROTSPECK, _ = mat("RotSpeck", (0.03, 0.025, 0.02), rough=0.95)
M_CHUNK, _ = mat("RotChunk", (0.10, 0.07, 0.04), rough=0.95)
M_CLEAR = ghost_mat("Clear", (0, 0, 0), alpha=0.0)[0]
M_WATER, B_WATER = mat("BowlWater", (0.55, 0.80, 0.95), rough=0.03, emit_rgb=BLUE)
B_WATER.inputs["Transmission Weight"].default_value = 0.85; B_WATER.inputs["IOR"].default_value = 1.33
M_GASG, GAS_EM, GAS_MX = ghost_mat("GasGhost", GAS, alpha=0.0)

# ================= timing =================
T_LIFT, T_LOW0, T_LAND = cue("drainpipe"), cue("lower"), cue("flat") - 0.15
T_FIX, T_NEW, T_FIXLAND = cue("fix"), cue("new"), cue("shims") + 0.15
T_ROCK0, T_ROCK1 = cue("rock"), cue("gap2") - 0.3
T_FAIL0 = cue("fails") - 0.1            # B2 flash-forward (what-if)
def H(t):
    """toilet lift (cm)."""
    if t < T_LIFT: return 0.0
    if t < T_LOW0: return 70.0
    if t < T_LAND: return PW([(T_LOW0, 70.0), (cue("squashes") - 0.25, 3.0), (T_LAND, 0.0)])(t)
    if t < T_FIX: return 0.0
    if t < T_FIXLAND + 0.7: return PW([(T_FIX, 0.0), (T_FIX + 0.6, 34.0), (T_FIXLAND, 34.0), (T_FIXLAND + 0.7, 0.0)])(t)
    return 0.0
def ROCKA(t):
    """tilt angle (rad), +: pivot on the right edge (left side lifts)."""
    def env(t0, t1, A, per):
        if t < t0 or t > t1: return 0.0
        e = ease((t - t0) / 0.35) * ease((t1 - t) / 0.35)
        return A * e * math.sin(2 * math.pi * (t - t0) / per)
    return env(T_ROCK0, T_ROCK1, math.radians(3.2), 1.15) + env(cue("rocked") - 0.2, cue("rocked") + 1.0, math.radians(1.6), 1.2)
PIV = 13.4
def toilet_xf(t):
    a = ROCKA(t); px = PIV if a > 0 else -PIV
    # rotation about Y by phi: lifts the side away from the pivot
    phi = a if a > 0 else a
    c, s = math.cos(phi), math.sin(phi)
    # R*( -P ) + P with P = (px, 0, 0)
    lx = px + (-px) * c; lz = -(-px) * s
    return (lx, 0.0, lz + H(t)), phi
def toilet_pt(t, p):
    (lx, ly, lz), phi = toilet_xf(t); c, s = math.cos(phi), math.sin(phi)
    x, y, z = p
    return (lx + x * c + z * s, ly + y, lz - x * s + z * c)
def PERM(t):
    """extra permanent compression of the old ring (wax doesn't spring back): 1 = none."""
    if T_FAIL0 <= t < T_LIFT: return 0.32 / 0.42
    if t < T_ROCK0: return 1.0
    return 1.0 - (1.0 - 0.32 / 0.42) * clamp01((t - T_ROCK0) / (T_ROCK1 - T_ROCK0))
def WAXZ(t, side, perm=True):
    """ring height scale (1 = 5 cm, 0.42 = squashed under the boss) for one side (-1 left, +1 right)."""
    bz = toilet_pt(t, (side * 5.6, 0, 2.8))[2]          # boss underside above this side of the ring
    sz = min(1.0, max(0.2, (bz - 0.7) / 5.0))
    if perm: sz = min(sz, 0.42 * PERM(t) if (T_FAIL0 <= t < T_LIFT or t >= T_ROCK0) else sz)
    return sz

# ================= room + floor section (finished floor top z = 0) =================
XL, XR = -95, 95
box("Backdrop", -2000, 2000, 600, 610, -1500, 1500, M_BACKD)
box("WallTile", XL, XR, 40, 44, 0, 230, M_WALLT)
box("Baseboard", XL, XR, 38.8, 40, 0, 9, M_PCUT)
TILE = box("Tile", XL, XR, 0, 40, -1.0, 0.0, M_TILE); TILE.data.materials.append(M_TILECUT)
WET_KEYS = hard([(0, -5.0), (T_FAIL0 + 0.6, -5.0), (cue("drop") + 0.3, 34.0), (T_LIFT - 0.02, 34.0), (T_LIFT, -5.0),
                 (cue("flush3") - 0.1, -5.0), (cue("sideways"), 26.0), (cue("over"), 40.0), (cue("by"), 44.0), (cue("replaced") - 0.3, 44.0), (cue("replaced") + 0.4, -5.0)])
ROT_KEYS = hard([(0, -9.0), (cue("by") - 0.2, -9.0), (cue("rotting") + 0.6, 22.0), (cue("replaced") - 0.3, 22.0), (cue("replaced") + 0.4, -9.0)])
M_PLY, B_PLY = stain_mat("Plywood", (0.72, 0.53, 0.30), (0.30, 0.19, 0.09), (0.07, 0.05, 0.03), (0, 0, -2), (1, 0.6, 1), WET_KEYS, ROT_KEYS, grain=("Z", 0.9))
M_JOIST, B_JOIST = stain_mat("Joist", (0.78, 0.60, 0.36), (0.36, 0.23, 0.11), (0.08, 0.06, 0.03), (0, 0, -3), (1, 0.6, 1.4),
                             [(t, v - 10) for t, v in WET_KEYS], [(t, v - 6) for t, v in ROT_KEYS], grain=("X", 0.25))
CEIL_KEYS = hard([(0, -6.0), (cue("stain") - 0.1, -6.0), (cue("below") + 0.5, 36.0), (T_FIX, 36.0), (T_FIX + 0.05, -6.0)])
M_DRY, B_DRY = stain_mat("Drywall", (0.88, 0.87, 0.84), (0.62, 0.48, 0.28), (0.40, 0.28, 0.14), (12, 18, -28), (1, 1, 0.2), CEIL_KEYS,
                         [(t, v - 7) for t, v in CEIL_KEYS], noise_amp=6.0)
# subfloor with the drain hole (two boxes + a back plate around the hole: hole r 5.6 at x = 0)
SUB = box("Subfloor", XL, XR, 0, 150, -3.0, -1.0, M_PLY)
HOLE = cyl("HoleCut", 5.6, 10, "Z", (0, 0, -2), None, seg=48); HOLE.hide_render = True; HOLE.display_type = "WIRE"
boolean(SUB, HOLE); boolean(TILE, HOLE)
JX = [-62.6, -22.0, 22.0, 62.6]
for i, jx in enumerate(JX): box(f"Joist{i}", jx - 1.9, jx + 1.9, 0, 150, -26.5, -3.0, M_JOIST)
DRY = box("Drywall", XL, XR, 0, 150, -28.0, -26.5, M_DRY)
box("BelowWall", XL - 200, XR + 200, 150, 154, -300, -28, M_BELOW)
# drain: up between the joists into the flange hub; bends back (+y) under the floor
DR_PTS = chaikin([Vector(p) for p in [(0, 0, -0.6), (0, 0, -11.0), (0, 1.5, -17.5), (0, 8.0, -20.0), (0, 20, -20.0), (0, 150, -20.0)]], 3)
DRAIN = half_pipe("Drain", DR_PTS, [4.45] * len(DR_PTS), M_PIPE, seg=40); solidify(DRAIN, 0.55)
DRAIN.data.materials.append(M_PIPECUT)
GASPIPE = half_rev("GasInPipe", [(0, -16), (3.7, -16), (3.7, -1.2), (0, -1.2)], M_GASG, sec=M_GASG, seg=32)
ghost_keys(GAS_EM, GAS_MX, [(0, 0.0, GAS), (cue("sewer") - 0.1, 0.0, GAS), (cue("sewer") + 0.2, 0.35, GAS), (cue("when") - 0.1, 0.35, GAS), (cue("when") + 0.3, 0.0, GAS),
                            (cue("sewer2") - 0.2, 0.0, GAS), (cue("gas") + 0.1, 0.4, GAS), (cue("heres") - 0.2, 0.4, GAS), (cue("heres"), 0.0, GAS)])

# ================= flange, screws, bolts =================
FLANGE = half_rev("Flange", [(4.45, -7.0), (5.25, -7.0), (5.25, 0.0), (10.0, 0.0), (10.0, 0.7), (4.45, 0.7)], M_FLG, sec=M_FLGCUT)
SCREWS = []
for k, a in enumerate((math.radians(45), math.radians(135))):
    sx, sy = 7.2 * math.cos(a), 7.2 * math.sin(a)
    s_ = revolve(f"Screw{k}", [(0.0, 0.7), (0.65, 0.7), (0.65, 0.95), (0.0, 1.05)], M_SCREW, seg=16, loc=(sx, sy, 0))
    SCREWS.append(s_)
BOLTS = []
for k, bx in enumerate((-8.6, 8.6)):
    b_ = half_rev(f"Bolt{k}", [(0.0, 0.1), (0.95, 0.1), (0.95, 0.5), (0.42, 0.5), (0.42, 9.0), (0.0, 9.0)], M_BRASS, sec=M_BRASS, seg=24, loc=(bx, -0.05, 0))
    BOLTS.append(b_)

# ================= wax ring (old: left/right quarters; new: one half ring) =================
WAXP = rrect(4.2, 6.6, 0.0, 5.0, rad=0.9)
WAXL = quarter_rev("WaxOldL", WAXP, M_WAX, math.pi / 2, sec=M_WAXCUT); WAXL.location = (0, -0.02, 0.7)
WAXR = quarter_rev("WaxOldR", WAXP, M_WAX, 0.0, sec=M_WAXCUT); WAXR.location = (0, -0.02, 0.7)
WAXN = half_rev("WaxNew", WAXP, M_WAX, sec=M_WAXCUT, seg=72); WAXN.location = (0, -0.02, 0.7)
def wax_scale(sz): return (1 + 0.12 * clamp01((1 - sz) / 0.58),) * 2 + (sz,)
T_WAXDROP = cue("wax2")
for o_, side in ((WAXL, -1), (WAXR, 1)):
    bake_scale(o_, lambda t, s=side: wax_scale(WAXZ(t, s)))
    bake_loc(o_, lambda t: (0, -0.02, 0.7 + (drop(t, T_WAXDROP, h=14.0, d=0.5) if T_LIFT <= t < T_FIX else 0.0)))
    windows(o_, [(0, T_LIFT), (T_WAXDROP, T_FIX + 0.45)])
bake_scale(WAXN, lambda t: wax_scale(min(1.0, max(0.2, (toilet_pt(t, (5.6, 0, 2.8))[2] - 0.7) / 5.0))))
bake_loc(WAXN, lambda t: (0, -0.02, 0.7 + drop(t, T_NEW, h=16.0, d=0.5)))
windows(WAXN, [(T_NEW, DUR)])
# the gap: red sliver between the torn wax and the boss (both sides)
GAPR = half_rev("GapGlow", [(4.0, 2.42), (7.6, 2.42), (7.6, 2.70), (4.0, 2.70)], M_GAPGLOW, sec=M_GAPGLOW, seg=48); GAPR.location = (0, -0.06, 0)
windows(GAPR, [(T_FAIL0 + 0.4, T_LIFT), (cue("gap2"), T_FIX)])
glow(B_GAP, hard([(0, 0.0), (T_FAIL0 + 0.4, 6.0), (T_LIFT - 0.1, 6.0), (cue("gap2") - 0.05, 0.0), (cue("gap2") + 0.25, 14.0), (cue("every5"), 6.0), (T_FIX, 6.0)]))
# seal glow (cyan rim on the squashed wax: "fills every gap", "no way out")
glow(B_WAX, pulse(cue("wax"), 1.2) + pulse(cue("fills"), 1.6, hold=0.8) + pulse(cue("out"), 1.4, hold=0.5))
glow(B_WAXCUT, [(0, 0.08)] + pulse(cue("squashed"), 1.0, base=0.08) + pulse(cue("spring"), 0.9, base=0.08))
glow(B_FLG, pulse(cue("flange"), 1.6))
glow(B_PIPE, pulse(cue("drainpipe") + 0.1, 0.8, hold=0.7))
glow(B_BRASS, pulse(cue("bolts"), 0.7) + pulse(cue("snug"), 0.7) + pulse(cue("snug2"), 0.7))

# ================= the toilet (half lathe around the outlet axis x = 0, kept y >= 0) =================
TROOT = empty("ToiletRoot")
SHELL = [(13.5, 0.0), (12.0, 8.0), (10.8, 16.0), (12.5, 24.0), (16.0, 31.0), (18.8, 36.0), (19.5, 38.5), (19.0, 40.0), (16.8, 40.2),
         (16.0, 38.0), (14.5, 33.0), (11.0, 28.0), (7.0, 24.0), (4.5, 21.0), (3.0, 19.8), (3.9, 18.8), (6.0, 20.4), (9.0, 22.4), (11.3, 23.6),
         (10.0, 16.0), (11.2, 8.0), (12.5, 0.0)]
BOWL = half_rev("ToiletBowl", SHELL, M_PORC, sec=M_PCUT, seg=96)
HORN = half_rev("Horn", [(3.0, -1.2), (3.9, -1.2), (3.9, 19.0), (3.0, 19.8)], M_PORC, sec=M_PCUT, seg=48)
FOOT = half_rev("FootBoss", [(3.9, 2.8), (7.8, 2.8), (7.8, 0.9), (10.3, 0.9), (10.3, 0.0), (12.8, 0.0), (12.2, 4.5), (3.9, 4.5)], M_PORC, sec=M_PCUT, seg=72)
WATERB = half_rev("BowlWater", [(0.0, 11.0), (2.95, 11.0), (2.95, 19.8), (4.5, 21.05), (7.0, 24.05), (10.0, 26.9), (0.0, 26.9)], M_WATER, sec=M_WATER, seg=48)
SEAT = half_rev("Seat", rrect(12.6, 19.4, 40.3, 42.3, rad=0.8), M_SEATM, sec=M_PCUT, seg=72)
TANK = rbox("Tank", -21, 21, 15, 33, 37.5, 74, 2.2, M_PORC)
TLID = rbox("TankLid", -22, 22, 14, 34, 74, 77, 1.4, M_PORC)
SLID = rbox("SeatLid", -17.5, 17.5, 12.0, 13.8, 42.5, 79, 3.5, M_SEATM)
NECK = rbox("BowlNeck", -10, 10, 6, 17, 28, 39.5, 2.0, M_PORC)
HANDLE = rbox("Handle", -18.5, -12.5, 13.2, 14.4, 67.5, 69.0, 0.5, M_CHROME)
for o_ in (BOWL, HORN, FOOT, WATERB, SEAT, TANK, TLID, SLID, NECK, HANDLE): par(o_, TROOT)
SUPPLY, _ = tube("Supply", [(-15, 40, 16), (-15, 36, 16), (-15, 27, 24), (-15, 25, 37.6)], 0.5, M_CHROME, seg=10)
cyl("ShutOff", 1.4, 4.0, "Y", (-15, 38.5, 16), M_CHROME, seg=16)
def troot_loc(t): return toilet_xf(t)[0]
bake_loc(TROOT, troot_loc)
bake_rot(TROOT, lambda t: (0.0, toilet_xf(t)[1], 0.0))
# nuts + washers (ride the foot; loosen while it rocks; spin down on "snug")
NUTS = []
for k, bx in enumerate((-8.6, 8.6)):
    wsh = half_rev(f"Washer{k}", [(0.45, 0.0), (1.5, 0.0), (1.5, 0.25), (0.45, 0.25)], M_BRASS, sec=M_BRASS, seg=32)
    nut = half_rev(f"Nut{k}", [(0.45, 0.25), (1.15, 0.25), (1.15, 1.25), (0.45, 1.25)], M_BRASS, sec=M_BRASS, seg=6)
    NUTS.append((nut, wsh, bx))
def nut_z(t):
    """height of the nut above the foot top (0 = snug)."""
    up = 0.0
    if T_LIFT <= t < cue("snug") + 0.8: up = 7.0 * (1 - ease((t - cue("snug")) / 0.8)) if t >= cue("snug") else 7.0
    if T_ROCK0 <= t < T_FIX: up = 0.5 * clamp01((t - T_ROCK0) / 2.0)
    if t >= T_FIX: up = 7.0 * (1 - ease((t - cue("bolts4")) / 0.7)) if t >= cue("bolts4") else 7.0
    return up
for nut, wsh, bx in NUTS:
    for o_ in (nut, wsh):
        bake_loc(o_, lambda t, bx=bx: (bx, -0.07, toilet_pt(t, (bx, 0, 4.5))[2] + nut_z(t)))
        bake_rot(o_, lambda t: (0.0, 0.0, 0.0))
    windows(nut, [(0, T_LIFT), (cue("snug") - 0.05, T_FIX + 0.5), (cue("bolts4") - 0.05, DUR)])
    windows(wsh, [(0, T_LIFT), (cue("snug") - 0.05, T_FIX + 0.5), (cue("bolts4") - 0.05, DUR)])
# drop-ins of the floor parts (B3)
bake_loc(FLANGE, lambda t: (0, 0, drop(t, cue("collar"), h=12.0) if t >= T_LIFT else 0.0))
windows(FLANGE, [(0, T_LIFT), (cue("collar"), DUR)])
for s_ in SCREWS:
    x0, y0 = s_.location.x, s_.location.y
    bake_loc(s_, lambda t, x0=x0, y0=y0: (x0, y0, (2.5 * (1 - ease((t - cue("screwed")) / 0.5)) if t >= cue("screwed") else 2.5) if t >= T_LIFT else 0.0))
    bake_rot(s_, lambda t: (0, 0, (6 * math.pi * ease((t - cue("screwed")) / 0.5)) if t >= T_LIFT else 0.0))
    windows(s_, [(0, T_LIFT), (cue("screwed"), DUR)])
for b_ in BOLTS:
    bx = b_.location.x
    bake_loc(b_, lambda t, bx=bx: (bx, -0.05, (-9.0 * (1 - ease((t - cue("two")) / 0.45)) if t >= cue("two") else -9.0) if t >= T_LIFT else 0.0))
    windows(b_, [(0, T_LIFT), (cue("two"), DUR)])
# porcelain crack what-if ("or the porcelain can crack")
CRK = poly_obj("Crack", [(9.8, -0.12, 4.5), (10.4, -0.12, 3.4), (9.9, -0.12, 2.4), (10.8, -0.12, 1.3), (10.5, -0.12, 0.3)], 0.12, M_CRACK, seg=6)
par(CRK, TROOT)
windows(CRK, [(cue("crack") - 0.1, cue("soft2") - 0.1)])
glow(B_CRACK, hard([(0, 0.0), (cue("crack") - 0.15, 0.0), (cue("crack"), 18.0), (cue("soft2") - 0.15, 8.0)]))
# shims
SHIMS = []
for k, sx in enumerate((-1, 1)):
    sh = prism(f"Shim{k}", [(0, 0), (6.0, 0), (6.0, 0.55), (0, 0.12)], -3.0, 3.0, M_SHIM)
    if sx < 0: sh.scale = (-1, 1, 1)
    bake_loc(sh, lambda t, sx=sx: (sx * (13.0 + 20.0 * (1 - ease((t - cue("shims")) / 0.5))), 0, 0.0))
    windows(sh, [(cue("shims"), DUR)]); SHIMS.append(sh)

# ================= water / gas beads =================
FLUSH_PTS = [(-11, 1.5, 26.5), (-6, 1.5, 23.5), (-1.5, 1.5, 20.5), (0, 1.5, 18), (0, 1.5, 0), (0, 1.5, -11), (0, 3.5, -17), (0, 10, -19.8), (0, 70, -20)]
def dist_from(v, wins): return integ(lambda t: v if any(a <= t <= b for a, b in wins) else 0.0)
FW = [(cue("flush") - 0.1, cue("drop") + 0.4), (cue("flush2") - 0.05, cue("heres")), (cue("flush3") - 0.05, cue("over"))]
beads2("Flush", FLUSH_PTS, 40, 0.8, M_BEADW, FW, dist_from(55.0, FW))
GW = [(cue("sewer") - 0.2, cue("when") + 0.2), (cue("sewer2") - 0.1, cue("heres") - 0.1)]
GAS_PTS = [(0, 70, -20), (0, 10, -19.8), (0, 3.5, -17), (0, 1.5, -11), (0, 1.5, -2.0)]
beads2("Gas", GAS_PTS, 26, 0.7, M_BEADG, GW, dist_from(14.0, GW))
LW = [(T_FAIL0 + 1.0, T_LIFT - 0.05), (cue("flush3") + 0.3, cue("by") + 0.5)]
for sd in (-1, 1):
    LEAK = [(sd * 4.7, -0.4, 2.55), (sd * 7.4, -0.4, 2.0), (sd * 9.8, -0.4, 0.9), (sd * 10.3, -0.4, 0.05), (sd * 10.4, -0.4, -0.8),
            (sd * 10.6, -0.4, -1.9), (sd * 18, -0.4, -2.0), (sd * 44, -0.4, -2.1)]
    beads2(f"Leak{'LR'[sd > 0]}", LEAK, 12, 0.3, M_BEADL, LW, dist_from(7.5, LW), smooth=False)

# ================= simulations: particles (drips, sewer smell), rigid (rotten chunks), Mantaflow (flush through the horn), scatter (rot specks) =================
EMITTERS = []
DRIPE = box("DripEmitter", 7, 19, 2, 30, -3.15, -3.05, None)
pm = fx.particles(DRIPE, "rain", F(cue("soaks")), F(cue("rotting") + 0.5), count=70)
if pm:
    ps = pm.particle_system.settings; ps.particle_size = 0.32; ps.normal_factor = -4.0; ps.lifetime = 30; ps.effector_weights.gravity = 0.25
    ps.instance_object.data.materials[0] = M_DRIP
windows(DRIPE, [(cue("soaks") - 0.1, cue("fix"))]); EMITTERS.append(DRIPE)
SMELL = half_rev("SmellRing", [(13.6, 0.2), (14.6, 0.2), (14.6, 0.6), (13.6, 0.6)], None, seg=24)
pm2 = fx.particles(SMELL, "dust", F(cue("smells") - 0.2), F(cue("stain")), count=160)
if pm2:
    ps = pm2.particle_system.settings; ps.particle_size = 0.45; ps.normal_factor = 2.0; ps.lifetime = 50; ps.effector_weights.gravity = -0.012
    mg = ps.instance_object.data.materials[0]; bg = bsdf_of(mg); bg.inputs["Emission Color"].default_value = (*GAS, 1); bg.inputs["Emission Strength"].default_value = 2.5
    bg.inputs["Base Color"].default_value = (*GAS, 1)
windows(SMELL, [(cue("smells") - 0.25, cue("stain"))]); EMITTERS.append(SMELL)
# rotten chunks break off the subfloor underside and fall onto the drywall (rigid body)
random.seed(7); CHUNKS = []
for k in range(6):
    cx, cy = 8.0 + 2.0 * k + random.uniform(-0.5, 0.5), 1.2 + random.uniform(0, 3.0)
    ch = rbox(f"Chunk{k}", -0.9, 0.9, -0.7, 0.7, -0.45, 0.45, 0.2, M_CHUNK, seg=1); ch.location = (cx, cy, -3.6 - 0.2 * k)
    ch.rotation_euler = (random.uniform(0, 1), random.uniform(0, 1), random.uniform(0, 1)); CHUNKS.append(ch)
CEILCOL = box("CeilCollider", -21, 21, 0, 40, -27.0, -26.5, None); CEILCOL.hide_render = True; CEILCOL.display_type = "WIRE"
fx.rigid(CHUNKS, passive=[CEILCOL], mass=0.05, friction=0.8, bounce=0.2)
T_CRUMB = cue("rotting") - 0.1
for i, ch in enumerate(CHUNKS):
    windows_r(ch, [(cue("by") - 0.1, T_FIX)])
    try:
        ch.rigid_body.kinematic = True; ch.rigid_body.keyframe_insert("kinematic", frame=F(T_CRUMB + 0.12 * i) + 1)
        ch.rigid_body.kinematic = False; ch.rigid_body.keyframe_insert("kinematic", frame=F(T_CRUMB + 0.12 * i) + 2)
    except Exception as e: print("kinematic keys skipped", e)
try: scene.rigidbody_world.substeps_per_frame = 20
except Exception: pass
# rot specks: Geometry Nodes scatter on an invisible plane at the subfloor cut face
SPECKP = bpy.data.meshes.new("SpeckPlane")
bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((5.8, -0.05, -2.9), (34, -0.05, -2.9), (34, -0.05, -1.1), (5.8, -0.05, -1.1))]; bm.faces.new(vs)
vs2 = [bm.verts.new(p) for p in ((-34, -0.05, -2.9), (-5.8, -0.05, -2.9), (-5.8, -0.05, -1.1), (-34, -0.05, -1.1))]; bm.faces.new(vs2)
bm.to_mesh(SPECKP); bm.free(); SPECK_SURF = obj_from("SpeckSurface", SPECKP, M_CLEAR)
SPECK = obj_from("Speck", sphere_mesh("SpeckMesh", 0.28, 1), M_ROTSPECK); SPECK.scale = (1.0, 0.35, 0.7)
fx.scatter(SPECK_SURF, SPECK, density=0.9, scale_min=0.5, scale_max=1.4, seed=3)
windows(SPECK_SURF, [(cue("rotting") - 0.3, cue("replaced") + 0.2)])
# Mantaflow: the flush pouring through the horn into the drain (one ~2.5 s shot, laptop bake; hidden in cloud stills)
FLUID_BAKE = "--bake-fluid" in ARGS
FL_DOM = box("FlushDomain", -6, 6, 0, 7, -18, 22, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("FlushInflow", sphere_mesh("FlushInMesh", 1.6), None, (0, 3.0, 19.0)); FL_IN.display_type = "WIRE"
T_FL0, T_FL1 = cue("rush") - 0.3, cue("rush") + 2.2
fx.fluid_domain(FL_DOM, FL_IN, eff=[HORN, DRAIN], res=64, start=F(T_FL0), end=F(T_FL1), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try: FL_DOM.data.materials.append(M_BEADW); windows(FL_DOM, [(T_FL0, T_FL1 + 0.3)])
    except Exception as e: print("fluid material skipped", e)

# ================= lights + world =================
fx.hdri("interior", strength=0.25, rotation_deg=-30.0, show_background=False)      # light only: painted backdrop on screen
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "1.0"))
area("Key", (-160, -230, 170), 200, 1.6e5 * LS, (1.0, 0.92, 0.82), (0, 0, 10))
area("Fill", (170, -200, 40), 160, 0.7e5 * LS, (0.75, 0.85, 1.0), (0, 0, 0))
area("Rim", (60, 120, 160), 120, 0.5e5 * LS, (1.0, 0.85, 0.65), (0, 0, 30))
area("Low", (0, -120, -60), 120, 0.45e5 * LS, (0.95, 0.95, 1.0), (0, 0, -12))
area("Below", (10, 60, -110), 160, 0.35e5 * LS, (1.0, 0.92, 0.80), (10, 30, -28))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 30000
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-36, -305, 84), (0, 0, 33), 50),                                           # hook: toilet over the cut floor, push down to the ring
    (cue("squashed") - 0.2, (-6, -70, 10), (0, 0, 2.5), 50),
    (cue("wax"), (4, -44, 5), (0, 0, 2.2), 50),
    (cue("seal") - 0.1, (6, -60, 4), (0, 0, 0), 50),
    (cue("sewer"), (10, -110, -16), (0, 0, -9), 50),                                  # down the drain: the sewer below
    (cue("fails"), (28, -135, 6), (8, 0, -4), 50, "cut"),                             # what-if: every flush soaks the wood
    (cue("tile") - 0.1, (36, -118, 22), (12, 0, -2), 50),
    (cue("drop") + 0.6, (34, -112, 26), (12, 0, -2), 50),
    (cue("drainpipe"), (0, -140, -16), (0, 0, -14), 50, "cut"),                       # the drainpipe between the joists
    (cue("collar") - 0.05, (0, -118, -6), (0, 0, -7), 50),
    (cue("collar"), (10, -60, 22), (0, 6, 0), 50, "cut"),                             # flange, screws
    (cue("two") - 0.1, (6, -62, 19), (0, 5, 1), 50),
    (cue("wax2") - 0.1, (0, -64, 17), (0, 4, 2), 50),                                 # bolts, the ring drops on top
    (cue("lower"), (0, -110, 30), (0, 0, 14), 50, "cut"),                             # the toilet comes down
    (cue("horn") - 0.3, (3, -52, 8), (0, 0, 3), 50),
    (cue("flat") + 0.3, (2, -40, 5), (0, 0, 2.5), 50),
    (cue("snug"), (16, -44, 9), (8.6, 0, 4.5), 50, "cut"),                            # nuts snug down
    (cue("fills") - 0.1, (0, -40, 5), (0, 0, 2.2), 50, "cut"),                        # wax fills every gap
    (cue("now"), (0, -165, 22), (0, 0, 6), 50, "cut"),                                # flush: 1.6 gallons rush down
    (cue("rush") - 0.1, (0, -120, 8), (0, 0, 0), 50),
    (cue("sewer2") - 0.1, (0, -95, -8), (0, 0, -8), 50, "cut"),                       # sewer gas stopped by the seal
    (cue("heres") - 0.05, (0, -80, -4), (0, 0, -5), 50),
    (cue("heres"), (-2, -38, 4), (0, 0, 2.2), 50, "cut"),                             # wax doesn't spring back
    (cue("let") - 0.05, (2, -32, 3.5), (0, 0, 2.2), 50),
    (cue("let"), (-20, -190, 40), (0, 0, 22), 50, "cut"),                             # the toilet rocks
    (cue("wobble") - 0.2, (-10, -150, 30), (0, 0, 16), 50),
    (cue("wobble"), (0, -52, 6), (0, 0, 2.5), 50, "cut"),                             # every wobble tears the seal
    (cue("gap2") - 0.05, (4, -40, 4), (2, 0, 2.4), 50),
    (cue("gap2"), (3, -50, 5.0), (5.0, 0, 2.0), 50, "cut"),                             # a gap opens
    (cue("every5") - 0.05, (4, -44, 4.5), (5.0, 0, 2.0), 50),
    (cue("every5"), (14, -70, 4), (12, 0, -1.5), 50, "cut"),                           # seep into the subfloor
    (cue("sideways"), (26, -62, -1), (20, 0, -2.0), 50),
    (cue("over"), (30, -160, 22), (8, 0, 2), 50, "cut"),                              # soft floor, smell
    (cue("smells") - 0.1, (-8, -150, 18), (0, 0, 10), 50),
    (cue("stain"), (14, -100, -105), (12, 45, -27), 35, "cut"),                       # stain on the ceiling below
    (cue("by") - 0.05, (12, -90, -100), (12, 45, -27), 35),
    (cue("by"), (18, -52, -10), (14, 0, -10), 50, "cut"),                             # the wood rots, chunks fall
    (cue("fix") - 0.05, (16, -46, -9), (14, 0, -9), 50),
    (cue("fix"), (0, -120, 24), (0, 0, 10), 50, "cut"),                               # fix: lift, new ring, shims
    (cue("shims") - 0.1, (-6, -100, 14), (-4, 0, 6), 50),
    (cue("bolts4"), (16, -46, 9), (8.6, 0, 4.5), 50, "cut"),                          # bolts snug, not cranked, crack
    (cue("crack") + 0.4, (14, -40, 7), (9.5, 0, 3.5), 50),
    (cue("soft2"), (22, -112, -1), (12, 0, -3), 50, "cut"),                           # new subfloor
    (cue("has"), (-20, -240, 48), (0, 0, 22), 50, "cut"),                             # CTA
    (DUR, (-26, -300, 56), (0, 0, 24), 50),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(0.02, min(0.8, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("BeadWater", "BeadLeak", "BeadGas", "GapGlow", "CrackRed", "Drip", "GasGhost"):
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
else: fx.bake_rigid(max(1, F(T_CRUMB) - 5), min(FRAMES, F(T_FIX) + 2))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
AP = {"ring": lambda t: (6.9, -0.1, 0.7 + 2.5 * WAXZ(t, 1)), "ringL": lambda t: (-6.9, -0.1, 0.7 + 2.5 * WAXZ(t, -1)),
      "flange": (10.0, 0, 0.35), "boltR": lambda t: (8.6, 0, BOLTS[1].location.z + 8.0), "boltL": lambda t: (-8.6, 0, BOLTS[0].location.z + 8.0),
      "horn": lambda t: toilet_pt(t, (-3.9, 0, -0.5)), "drain": (-4.45, 0, -12.0), "joistL": (-22.0, 0, -14.0), "joistR": (22.0, 0, -14.0),
      "subfloor": (30.0, 0, -2.0), "tile": (30.0, 0, -0.4), "gap": (7.2, 0, 2.55), "ceiling": (12.0, 18.0, -28.0), "shimL": (-14.5, 0, 0.4),
      "nutR": lambda t: toilet_pt(t, (8.6, 0, 5.8 + nut_z(t))), "toilet": lambda t: toilet_pt(t, (0, 0, 44.0)), "porcelain": lambda t: toilet_pt(t, (10.6, 0, 3.0)),
      "seal": lambda t: (5.4, -0.1, 0.7 + 2.0 * WAXZ(t, 1)), "gas": (0, 0, -6.0), "base": lambda t: toilet_pt(t, (13.5, 0, 0.5))}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "whatif": RR(T_FAIL0, T_LIFT), "lift": round(T_LIFT, 3), "flange_drop": round(cue("collar") + 0.55, 3),
          "screws": round(cue("screwed"), 3), "bolts_up": round(cue("two"), 3), "wax_drop": round(T_WAXDROP + 0.5, 3), "lower": round(T_LOW0, 3),
          "squash": round(cue("squashes"), 3), "land": round(T_LAND, 3), "nuts": round(cue("snug"), 3), "flush1": RR(cue("flush2"), cue("heres")),
          "gas": RR(cue("sewer2"), cue("out")), "rock": RR(T_ROCK0, T_ROCK1), "rock_taps": [round(T_ROCK0 + 0.2875 + 0.575 * i, 3) for i in range(8) if T_ROCK0 + 0.2875 + 0.575 * i < T_ROCK1],
          "gap": round(cue("gap2"), 3), "flush2": RR(cue("flush3"), cue("over")), "seep": RR(cue("flush3") + 0.3, cue("by") + 0.5), "drips": RR(cue("soaks"), cue("rotting") + 0.5),
          "smell": RR(cue("smells"), cue("stain")), "stain": round(cue("stain"), 3), "rot": round(cue("rotting"), 3), "chunks": RR(T_CRUMB, T_CRUMB + 1.2),
          "fix_lift": round(T_FIX, 3), "new_ring": round(T_NEW + 0.5, 3), "shims": round(cue("shims") + 0.45, 3), "fix_land": round(T_FIXLAND + 0.7, 3),
          "nuts2": round(cue("bolts4"), 3), "crack": round(cue("crack"), 3), "new_subfloor": round(cue("replaced"), 3), "cta_rock": round(cue("rocked"), 3)}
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
