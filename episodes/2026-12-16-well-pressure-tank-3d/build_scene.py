# Why a house on a well has a big tank (3d-76): "The big tank next to a well pump is a spring made of air."
# Stations, cut between: (H) a basement corner at the origin: two bladder pressure tanks cut in half (A healthy, B = the failure copy,
# shown from "Now the failure"), each with a tank tee, pressure switch and gauge; the line to the house; a utility sink faucet.
# Air = white dots above the bladder that squeeze together / spread out; water = cyan inside the bladder.
# (W) the well at x = WX: ground section, casing, submersible pump + drop pipe (beads + motor glow while it runs).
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
# ================= well-pressure-tank-3d: basement + two bladder tanks, the well pump =================
# =====================================================================================================
WX = -2500.0                                   # the well station (basement at the origin)
TBX = 90.0                                     # tank B (failure copy) x
WATERC = (0.30, 0.85, 1.0)
AIRC = (0.92, 0.96, 1.0)
DEG = math.radians
def iv(t, a, b): return a <= t < b
def sst(t, t0, d): return ease((t - t0) / d) if d > 0 else (1.0 if t >= t0 else 0.0)
def lerp(a, b, u): return a + (b - a) * u

# ---------- story state (all from words) ----------
FLICK0 = (cue("pump2") + 0.3, cue("the3") - 0.1)            # "Without it, the pump would switch on every time ..."
RUN1 = (cue("when") - 0.05, cue("psi"))                    # pump fills the tank, stops at 60
RUN2 = (cue("starts"), cue("now2") - 0.3)                  # refill after the 40 psi click
FLICK1 = (cue("clicks2") - 0.1, cue("quick") - 0.1)        # short cycling
T_TEAR = cue("tears")
T_FILLB = (cue("tank3") - 0.2, cue("with3") - 0.2)          # tank B air space fills with water
T_CRASH = cue("crashes")
T_CAP = cue("quick") + 0.25
T_PUFF = cue("air7") - 0.05
T_SQUIRT = cue("water5") - 0.05
T_BURN = cue("thats2")
def flick(t, a, b, per=0.55):
    return iv(t, a, b) and ((t - a) % per) < per * 0.5
def pump_on(t):
    if flick(t, *FLICK0, per=0.8) or flick(t, *FLICK1): return 1.0
    if iv(t, *RUN1) or iv(t, *RUN2): return 1.0
    return 0.0
def faucet_on(t):
    return 1.0 if (t < cue("without") or iv(t, cue("faucet2"), cue("forty") + 0.2) or iv(t, cue("tap") - 0.1, cue("the20") + 0.1)) else 0.0
def fill_A(t):
    """bladder fill 0..1 (tank A)"""
    if t < cue("the3"): return 0.9 - 0.12 * lin(t / 4.0)
    if t < cue("water2"): return 0.0
    if t < cue("now"): return sst(t, cue("water2"), cue("psi") - cue("water2"))
    if t < cue("starts"): return 1.0 - 0.75 * sst(t, cue("the7"), cue("forty") - cue("the7"))
    return 0.25 + 0.75 * sst(t, cue("starts"), RUN2[1] - cue("starts") - 0.4)
def psi_A(t):
    if t < cue("the3"): return 56 - 4 * lin(t / 4.0)
    if t < cue("around"): return 0.0
    if t < cue("water2"): return 38 * sst(t, cue("pumped"), cue("when") - cue("pumped"))
    if t < cue("now"): return 38 + 22 * sst(t, cue("water2"), cue("psi") - cue("water2"))
    if t < cue("starts"): return 60 - 20 * sst(t, cue("the7"), cue("forty") - cue("the7"))
    return 40 + 20 * sst(t, cue("starts"), RUN2[1] - cue("starts") - 0.4)
def psi_B(t):
    if t < T_CRASH: return 60.0
    if t < FLICK1[0]: return 60 - 20 * sst(t, T_CRASH, 0.35)
    if t < FLICK1[1]: return 60 if flick(t, *FLICK1) else 40
    return 40.0
def waterB(t):                                   # water level in tank B's air space, 0..1
    return sst(t, T_FILLB[0], T_FILLB[1] - T_FILLB[0]) if t >= cue("tears") else 0.0
def air_in(t):                                   # precharge: air dots appear during "Around it, air is pumped in first"
    return 0.0 if iv(t, cue("the3"), cue("pumped")) else 1.0

# ================= materials =================
M_TANK, B_TANK = mat("TankBlue", (0.10, 0.30, 0.75), rough=0.3, metallic=0.6)
M_TANKC = mat("TankCut", (0.82, 0.84, 0.88), rough=0.3, metallic=0.8)[0]
M_RUB, B_RUB = mat("Bladder", (0.08, 0.08, 0.09), rough=0.6, emit_rgb=(1.0, 0.2, 0.1))
M_RUBC = mat("BladderCut", (0.16, 0.16, 0.17), rough=0.6)[0]
M_WAT, B_WAT = mat("Water", (0.10, 0.45, 0.75), rough=0.12, emit_rgb=WATERC); B_WAT.inputs["Emission Strength"].default_value = 0.35
M_WATC, B_WATC = mat("WaterCut", (0.16, 0.62, 0.95), rough=0.15, emit_rgb=WATERC); B_WATC.inputs["Emission Strength"].default_value = 0.6
M_AIR = emit_mat("AirDot", AIRC, 3.0)[0]
M_WBEAD = emit_mat("WaterBead", WATERC, 7.0)[0]
M_PIPE = mat("CopperPipe", (0.92, 0.55, 0.34), rough=0.3, metallic=1.0)[0]
M_PVC = mat("PVC", (0.88, 0.88, 0.86), rough=0.4)[0]
M_BRASS = mat("Brass", (0.85, 0.65, 0.30), rough=0.25, metallic=1.0)[0]
M_GREY = mat("SwitchGrey", (0.45, 0.47, 0.50), rough=0.4, metallic=0.3)[0]
M_DIAL = mat("Dial", (0.95, 0.95, 0.93), rough=0.3)[0]
M_NEEDLE, B_NEEDLE = mat("Needle", (0.9, 0.1, 0.08), rough=0.3, emit_rgb=(1, 0.2, 0.1)); B_NEEDLE.inputs["Emission Strength"].default_value = 0.6
M_TICK = mat("Ticks", (0.05, 0.05, 0.05), rough=0.4)[0]
M_LEDA, B_LEDA = mat("LedA", (0.05, 0.2, 0.05), rough=0.3, emit_rgb=(0.2, 1.0, 0.3))
M_LEDB, B_LEDB = mat("LedB", (0.05, 0.2, 0.05), rough=0.3, emit_rgb=(0.2, 1.0, 0.3))
M_CONC = concrete_mat("Concrete", (0.48, 0.47, 0.45), 0.05)[0]
M_WALL = concrete_mat("BlockWall", (0.58, 0.57, 0.54), 0.03)[0]
M_SINK = mat("Sink", (0.90, 0.90, 0.88), rough=0.3)[0]
M_CHROME = mat("Chrome", (0.85, 0.86, 0.88), rough=0.1, metallic=1.0)[0]
M_STREAM, B_STREAM = mat("Stream", (0.6, 0.85, 1.0), rough=0.05, emit_rgb=WATERC); B_STREAM.inputs["Emission Strength"].default_value = 1.2
M_DIRT = concrete_mat("Dirt", (0.36, 0.26, 0.17), 0.02)[0]
M_DIRTC = mat("DirtCut", (0.42, 0.31, 0.20), rough=0.9, noise=0.2)[0]
M_ROCK = mat("Rock", (0.45, 0.43, 0.40), rough=0.8)[0]
M_CASING = mat("Casing", (0.30, 0.31, 0.33), rough=0.4, metallic=0.8)[0]
M_PUMP, B_PUMP = mat("PumpBody", (0.75, 0.77, 0.80), rough=0.25, metallic=1.0)
M_MOTOR, B_MOTOR = mat("PumpMotor", (0.55, 0.57, 0.60), rough=0.3, metallic=1.0, emit_rgb=(1.0, 0.35, 0.08))
M_GWATER, B_GWATER = mat("GroundWater", (0.05, 0.14, 0.24), rough=0.35, emit_rgb=WATERC); B_GWATER.inputs["Emission Strength"].default_value = 0.04
M_ARROW = emit_mat("Arrow", GOLD, 6.0)[0]
M_TEAR, B_TEAR = emit_mat("Tear", (1.0, 0.25, 0.15), 0.0)
M_CAP = mat("ValveCap", (0.05, 0.05, 0.05), rough=0.5)[0]
M_SKY = mat("SoilTop", (0.30, 0.45, 0.20), rough=0.9)[0]

# ================= (H) the basement =================
box("Floor", -320, 320, -420, 80, -4, 0, M_CONC)
box("BackWall", -320, 320, 60, 80, 0, 260, M_WALL)
box("SideWall", -330, -310, -420, 80, 0, 260, M_WALL)
box("Ceiling", -330, 320, -420, 80, 260, 268, M_WALL)
for k in range(7): box(f"Joist{k}", -320, 320, -400 + k * 70, -392 + k * 70, 236, 260, mat(f"Joist{k}M", (0.70, 0.55, 0.38), rough=0.7)[0])

def tank_profiles(R=27.5, th=0.9, z0=10.0, zc0=17.0, zc1=112.0, zt=124.0, n=10):
    """outer + inner curve of the shell (bottom dome, cylinder, top dome); closed thin profile"""
    out = [(0.0, z0)]
    for k in range(1, n + 1):
        a = (math.pi / 2) * k / n; out.append((R * math.sin(a), zc0 - (zc0 - z0) * math.cos(a)))
    for k in range(0, n + 1):
        a = (math.pi / 2) * k / n; out.append((R * math.cos(a), zc1 + (zt - zc1) * math.sin(a)))
    out[-1] = (0.0, zt)
    inn = [(max(0.0, r - th) if 0 < r else 0.0, z + (th if z <= zc0 else (-th if z >= zc1 else 0))) for r, z in out]
    return out + inn[::-1]
def bladder_prof(f, inset=0.0, n=22, z0=12.0):
    Hb = lerp(7.0, 84.0, f) - 2 * inset; rmax = lerp(19.0, 25.6, f) - inset; z0 = z0 + inset
    pts = [(0.0, z0), (3.5, z0)]
    for j in range(1, n + 1):
        u = j / n
        sb = min(1.0, (u / 0.16)) ** 0.5
        st = math.sqrt(max(0.0, 1 - ((u - 0.82) / 0.18) ** 2)) if u > 0.82 else 1.0
        pts.append((max(0.3, rmax * sb * st), z0 + Hb * u))
    pts.append((0.0, z0 + Hb))
    return pts
def rev_keys(name, prof_fn, keyfn, m_, sec, loc):
    """half revolve (y >= 0) with a shape key 'Full' (prof_fn(0) -> prof_fn(1)) driven by keyfn(t)"""
    p0, p1 = prof_fn(0.0), prof_fn(1.0)
    o = revolve(name, p0, m_, ang=math.pi, seg=64, loc=loc, sec_mat=sec)
    n = len(p0); steps = 32
    o.shape_key_add(name="Basis"); sk = o.shape_key_add(name="Full")
    for i in range(steps + 1):
        a = math.pi * i / steps
        for k, (r, z) in enumerate(p1): sk.data[i * n + k].co = (r * math.cos(a), r * math.sin(a), z)
    bake_scalar(o.data.shape_keys, 'key_blocks["Full"].value', [keyfn(t) for t in TS])
    return o

AIRDOTS = {}
def build_tank(tag, tx, fill_fn, psi_fn, led_b, wins, air_vis_fn, water_fn=None):
    shell = revolve(f"Tank{tag}", tank_profiles(), M_TANK, ang=math.pi, seg=72, loc=(tx, 0, 0), sec_mat=M_TANKC)
    for k, a in enumerate((40, 140)):
        x, y = 20 * math.cos(DEG(a)), 20 * math.sin(DEG(a)); box(f"Leg{tag}{k}", tx + x - 1.5, tx + x + 1.5, y - 1.5, y + 1.5, 0, 12, M_TANK)
    box(f"Ring{tag}", tx - 24, tx + 24, 0, 2, 0, 1.5, M_TANK)
    bl = rev_keys(f"Bladder{tag}", lambda f: bladder_prof(f), fill_fn, M_RUB, M_RUBC, (tx, 0, 0))
    wt = rev_keys(f"BladderWater{tag}", lambda f: bladder_prof(f, inset=0.9), fill_fn, M_WAT, M_WATC, (tx, -0.08, 0))
    # air dots above the bladder: z between the bladder top and the dome, squeezed / spread with the fill
    me = sphere_mesh(f"AirDotM{tag}", 0.85, 1); me.materials.append(M_AIR)
    rnd = random.Random(7 if tag == "A" else 9); dots = []
    for k in range(70):
        u = rnd.random(); rr = 22.0 * math.sqrt(rnd.random()); a = DEG(rnd.uniform(15, 165)); x, y = rr * math.cos(a), rr * math.sin(a) * 0.6 + 1.5
        o = obj_from(f"Air{tag}{k}", me)
        def fn(t, u=u, x=x, y=y):
            zb = 12.0 + lerp(7.0, 84.0, fill_fn(t)) + 1.5; ztop = 121.0 - 2.0 * (abs(x) / 22.0) ** 2
            return (tx + x, y, zb + u * max(0.5, ztop - zb))
        bake_loc(o, fn); dots.append((o, u))
        dw = []
        for a0, b0 in wins:
            dw.append((a0, b0))
        # hide while the precharge has not reached it yet, and once water covers it (tank B)
        t_on = cue("pumped") + 0.2 + 1.8 * (k / 70.0)
        def vis_fn(t, u=u, k=k, t_on=t_on):
            if not any(a <= t < b for a, b in wins): return False
            if iv(t, cue("the3"), t_on): return False
            if water_fn and water_fn(t) > u * 0.98 and water_fn(t) > 0: return False
            return air_vis_fn(t)
        # convert vis_fn into windows (frame steps)
        on = False; w_ = []; st = 0
        for fr, t in enumerate(TS):
            v = vis_fn(t)
            if v and not on: st = t; on = True
            if not v and on: w_.append((st, t)); on = False
        if on: w_.append((st, DUR + 1))
        windows(o, w_)
    AIRDOTS[tag] = dots
    # Schrader valve on top
    cyl(f"ValveStem{tag}", 0.9, 4.0, "Z", (tx, 2.0, 125.5), M_BRASS, seg=16)
    # tank port, tee, switch + gauge riser, inlet from the well line, line to the house
    gx = tx - 32.0
    tube(f"Inlet{tag}", [(gx - 30, 8, 0), (gx - 30, 8, 6), (gx, 8, 6), (tx, 8, 6), (tx, 8, 10)], 1.6, M_PIPE, seg=12)
    tube(f"Riser{tag}", [(gx, 8, 6), (gx, 8, 22)], 1.3, M_PIPE, seg=12)
    sw = rbox(f"Switch{tag}", gx - 5, gx + 5, 2, 10, 22, 32, 0.6, M_GREY)
    led = box(f"Led{tag}", gx - 1.2, gx + 1.2, 1.6, 2.1, 29, 30.6, M_LEDA if tag == "A" else M_LEDB)
    tube(f"GaugeStem{tag}", [(gx, 6, 32), (gx, 6, 35)], 0.6, M_BRASS, seg=10)
    cyl(f"GaugeBody{tag}", 4.6, 2.2, "Y", (gx, 5.0, 40), M_CHROME, seg=32)
    cyl(f"GaugeFace{tag}", 4.1, 0.3, "Y", (gx, 3.8, 40), M_DIAL, seg=32)
    bm = bmesh.new()
    for k in range(11):
        a = DEG(135 - 27 * k); add_bar(bm, (gx + 3.2 * math.sin(a), 3.5, 40 + 3.2 * math.cos(a)), (gx + 3.8 * math.sin(a), 3.5, 40 + 3.8 * math.cos(a)), 0.22)
    mesh_obj(f"GaugeTicks{tag}", bm, M_TICK)
    NP = empty(f"NeedlePivot{tag}", (gx, 3.3, 40))
    bm = bmesh.new(); add_bar(bm, (0, 0, -0.6), (0, 0, 3.4), 0.3); nd = mesh_obj(f"Needle{tag}", bm, M_NEEDLE); par(nd, NP)
    bake_rot(NP, lambda t: (0, DEG(-135 + 2.7 * psi_fn(t)), 0))
    glow(led_b, [(t, 4.0 * pump_on(t)) for t in TS[::2]])
    tube(f"House{tag}", [(tx + 10, 8, 6), (tx + 40, 8, 6), (tx + 40, 40, 6), (tx + 40, 40, 236)], 1.6, M_PIPE, seg=12)
    for o_ in [shell, bl, wt, sw, led]: windows(o_, wins)
    return shell, (gx, 40)

WIN_A = [(0, DUR + 1)]
WIN_B = [(cue("now2") - 0.05, cue("is5") - 0.05)]
SHELL_A, GA = build_tank("A", 0.0, fill_A, psi_A, B_LEDA, WIN_A, air_in)
fill_B = lambda t: 1.0
SHELL_B, GB = build_tank("B", TBX, fill_B, psi_B, B_LEDB, WIN_B, lambda t: True, water_fn=waterB)
for nm in [o.name for o in CL.objects if o.name.endswith("B") and o.name[:-1] in ("Inlet", "Riser", "GaugeStem", "GaugeBody", "GaugeFace", "GaugeTicks", "House", "ValveStem")] + ["NeedleB", "LegB0", "LegB1", "RingB"]:
    windows(bpy.data.objects[nm], WIN_B)
# tank B: the tear (red glow patch) and the water rising in the air space
TEAR = torus("TearB", 3.0, 0.6, M_TEAR, (TBX - 6, 2.0, 12.0 + 84.0 - 3.0)); TEAR.rotation_euler = (DEG(90), 0, 0)
windows(TEAR, WIN_B); glow(B_TEAR, [(0, 0.0), (T_TEAR - 0.05, 0.0), (T_TEAR + 0.2, 8.0), (cue("tank3"), 8.0), (cue("tank3") + 0.6, 2.0)])
WB = revolve("AirSpaceWaterB", [(0, 97.0), (26.4, 97.0), (26.4, 113.0), (0, 113.0)], M_WAT, ang=math.pi, seg=64, loc=(TBX, 0.1, 0), sec_mat=M_WATC)
def wb_scale(t):
    w = waterB(t); return (1, 1, max(0.001, w * 1.45))
WB.location = (TBX, 0.1, 97.0)
for v in WB.data.vertices: v.co.z -= 97.0
bake_scale(WB, wb_scale); windows(WB, [(T_FILLB[0], WIN_B[0][1])])
# air leaking out of B's valve, air charge going in on A, water beads in the pipes
VP = lambda tx: Path([Vector((tx, 2.0, 140)), Vector((tx, 2.0, 127)), Vector((tx, 2.0, 118))])
beads("AirInA", VP(0.0), 8, 0.8, M_AIR, [(cue("air2") - 0.1, cue("when") - 0.1)], 30.0)
beads("AirOutB", Path([Vector((TBX, 2.0, 118)), Vector((TBX, 2.0, 127)), Vector((TBX + 6, 2.0, 150))]), 8, 0.8, M_AIR, [(cue("or"), cue("tank3"))], 30.0)
INP = Path([Vector((-62, 4, 0)), Vector((-62, 4, 6)), Vector((0, 4, 6)), Vector((0, 4, 12))])
OUTP = Path([Vector((10, 4, 6)), Vector((40, 4, 6)), Vector((40, 36, 6)), Vector((40, 36, 236))])
beads("InA", INP, 10, 0.9, M_WBEAD, [w for w in [RUN1, RUN2]], 40.0)
beads("OutA", OUTP, 16, 0.9, M_WBEAD, [(0, cue("without")), (cue("faucet2"), cue("forty") + 0.2)], 60.0)
# the utility sink + faucet on the back wall (fed from the house line)
box("SinkBasin", -170, -100, 20, 58, 70, 92, M_SINK)
for k, (x0, x1) in enumerate(((-170, -166), (-104, -100))): box(f"SinkLeg{k}", x0, x1, 20, 24, 0, 70, M_SINK)
tube("Faucet", [(-135, 58, 100), (-135, 50, 106), (-135, 40, 104), (-135, 38, 98)], 1.3, M_CHROME, seg=12)
STREAM = cyl("Stream", 1.3, 14, "Z", (0, 0, -7), M_STREAM, seg=12); STREAM.location = (-135, 38, 97)
bake_scale(STREAM, lambda t: (1, 1, max(0.001, faucet_on(t))))
tube("SinkFeed", [(-135, 59, 100), (-135, 59, 236)], 1.3, M_PIPE, seg=10)
# valve cap on tank A falls off for the test (rigid body)
CAPA = cyl("ValveCapA", 1.3, 2.4, "Z", (0, 0, 0), M_CAP, seg=16); CAPA.location = (0.6, 2.0, 128.8)
CAPCOL = SHELL_A
FLOORCOL = box("FloorCollider", -320, 320, -420, 80, -10, 0, None); FLOORCOL.hide_render = True; FLOORCOL.display_type = "WIRE"
fx.rigid([CAPA], passive=[SHELL_A, FLOORCOL], mass=0.01, friction=0.5, bounce=0.3)
T_RIG0 = T_CAP
# the press arrow
bm = bmesh.new(); add_arrow(bm, (0, 0), (0, -1), 12, 4.5); ARROW = mesh_obj("PressArrow", bm, M_ARROW)
bake_loc(ARROW, lambda t: (0.0 if t < cue("water5") - 0.1 else TBX, -2.0, 142 - 3.0 * sst(t, cue("press"), 0.2) - (3.0 * sst(t, T_SQUIRT - 0.2, 0.2) if t >= cue("water5") - 0.1 else 0)))
windows(ARROW, [(cue("press") - 0.05, cue("is5") - 0.05)])
# particles: air puff (A), water droplets (B), motor smoke (well)
PUFF = box("PuffEmitter", -1, 1, 1, 3, 127, 129, None)
pm = fx.particles(PUFF, "dust", F(T_PUFF), F(T_PUFF + 0.8), count=160)
if pm:
    ps = pm.particle_system.settings; ps.particle_size = 0.5; ps.normal_factor = 60.0; ps.factor_random = 1.0; ps.effector_weights.gravity = 0.0; ps.lifetime = 22
    ps.instance_object.data.materials[0] = M_AIR
SQ = box("SquirtEmitter", TBX - 1, TBX + 1, 1, 3, 127, 129, None)
pm2 = fx.particles(SQ, "rain", F(T_SQUIRT), F(T_SQUIRT + 1.5), count=260)
if pm2:
    ps = pm2.particle_system.settings; ps.particle_size = 0.45; ps.normal_factor = 120.0; ps.factor_random = 0.6; ps.effector_weights.gravity = 0.6; ps.lifetime = 24
    ps.instance_object.data.materials[0] = M_WBEAD
EMITTERS = [PUFF, SQ]
# Mantaflow: the water squirt from B's valve (2 s, res 64, baked on the laptop)
FL_DOM = box("SquirtDomain", TBX - 25, TBX + 25, -10, 30, 95, 160, None); FL_DOM.display_type = "WIRE"
FL_IN = cyl("SquirtInflow", 0.8, 1.5, "Z", (TBX, 2.0, 129.5), None, seg=12)
fx.fluid_domain(FL_DOM, FL_IN, eff=[SHELL_B], res=64, start=F(T_SQUIRT), end=F(T_SQUIRT + 2.0), cache_dir=os.path.join(HERE, "cache_fluid"))
FL_IN.hide_render = True
if not FLUID_BAKE: FL_DOM.hide_render = True
else:
    try: FL_DOM.data.materials.append(M_WAT); windows(FL_DOM, [(T_SQUIRT, T_SQUIRT + 2.0)])
    except Exception as e: print("fluid material skipped", e)

# ================= (W) the well =================
GZ = 0.0
box("GroundL", WX - 160, WX - 9, 0, 120, -460, GZ, M_DIRT); box("GroundR", WX + 9, WX + 160, 0, 120, -460, GZ, M_DIRT)
box("GroundCutL", WX - 160, WX - 9, -0.2, 0, -460, GZ, M_DIRTC); box("GroundCutR", WX + 9, WX + 160, -0.2, 0, -460, GZ, M_DIRTC)
box("GroundBelow", WX - 9, WX + 9, 8.5, 120, -460, GZ, M_DIRT)
box("Grass", WX - 160, WX + 160, -200, 120, GZ, GZ + 1.5, M_SKY)
box("WellBackdrop", WX - 900, WX + 900, 400, 402, -900, 600, mat("Night", (0.03, 0.04, 0.06), rough=0.9)[0])
half_cyl("Casing", 8.5, WX, 0.0, 0.0, -440, GZ + 40, M_CASING)
cyl("WellCap", 9.5, 6, "Z", (WX, 4, GZ + 43), M_CASING, seg=28)
box("WaterInCasing", WX - 7.6, WX + 7.6, 0.5, 7.6, -440, -230, M_GWATER)
box("WaterTableL", WX - 160, WX - 9, -0.45, -0.25, -460, -230, M_GWATER); box("WaterTableR", WX + 9, WX + 160, -0.45, -0.25, -460, -230, M_GWATER)
PUMPG = empty("PumpGroup", (WX, 3.0, -400))
for nm, a, m_ in (("PumpEnd", (0, 0, 0, 30), M_PUMP), ("PumpMotorBody", (0, 0, -34, 0), M_MOTOR)):
    o = cyl(nm, 5.2, a[3] - a[2], "Z", (0, 0, (a[2] + a[3]) / 2), m_, seg=28); par(o, PUMPG)
o = cyl("PumpIntake", 5.4, 3.0, "Z", (0, 0, 1.5), M_CASING, seg=28); par(o, PUMPG)
bake_loc(PUMPG, lambda t: (WX + 0.25 * pump_on(t) * math.sin(90 * t), 3.0, -400))
tube("DropPipe", [(WX, 3, -370), (WX, 3, GZ + 30), (WX + 30, 3, GZ + 30), (WX + 30, 3, -30), (WX + 160, 3, -30)], 1.5, M_PVC, seg=12)
DP = Path([Vector((WX, -3, -370)), Vector((WX, -3, GZ + 30)), Vector((WX + 30, -3, GZ + 30)), Vector((WX + 30, -3, -30)), Vector((WX + 170, -3, -30))])
pon = []; on = False
for t in TS:
    v = pump_on(t) > 0
    if v and not on: st = t; on = True
    if not v and on: pon.append((st, t)); on = False
if on: pon.append((st, DUR + 1))
beads("Lift", DP, 26, 1.3, M_WBEAD, pon, 90.0)
glowc(B_MOTOR, [(t, (0.6 * pump_on(t) + 6.0 * sst(t, T_BURN - 0.5, 3.0) * (1 if t >= FLICK1[0] else 0)), (1.0, 0.35, 0.08)) for t in TS[::2]])
SMOKE = box("SmokeEmitter", WX - 4, WX + 4, -2, 2, -440, -436, None)
pm3 = fx.particles(SMOKE, "dust", F(T_BURN + 0.8), F(cue("quick")), count=140)
if pm3:
    ps = pm3.particle_system.settings; ps.particle_size = 1.4; ps.normal_factor = 25.0; ps.effector_weights.gravity = -0.03; ps.lifetime = 40
EMITTERS.append(SMOKE)
PEB = obj_from("Pebble", sphere_mesh("PebbleM", 1.0, 2), M_ROCK, (0, 0, -5000))
fx.scatter(bpy.data.objects["GroundCutL"], PEB, density=0.012, scale_min=0.4, scale_max=1.6, seed=3)
fx.scatter(bpy.data.objects["GroundCutR"], PEB, density=0.012, scale_min=0.4, scale_max=1.6, seed=5)

# ================= lights + world =================
fx.hdri("interior", strength=0.3, rotation_deg=0.0, show_background=False)
fx.glare(threshold=1.0, strength=0.4, size=7)
LS = float(arg("--light", "1.0"))
area("BaseKey", (-200, -330, 230), 260, 7.0e5 * LS, (1.0, 0.92, 0.82), (20, 0, 70))
area("BaseFill", (250, -300, 120), 220, 2.5e5 * LS, (0.80, 0.88, 1.0), (40, 0, 70))
area("BaseBulb", (0, -60, 250), 80, 1.2e5 * LS, (1.0, 0.85, 0.62), (0, 0, 60))
area("WellKey", (WX - 200, -400, 100), 300, 7.0e5 * LS, (0.85, 0.90, 1.0), (WX, 0, -250))
area("WellFill", (WX + 250, -300, -350), 200, 2.5e5 * LS, (1.0, 0.85, 0.7), (WX, 0, -380))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
W_ = lambda x, y, z: (WX + x, y, z)
gxA, gxB = GA[0], GB[0]
SHOTS = [
    (0.0, (-30, -175, 82), (0, 0, 66), 32),                                               # hook: tank A, faucet running, the air spring
    (cue("without") - 0.01, (-18, -150, 78), (0, 0, 66), 34),
    (cue("without"), W_(40, -120, -360), W_(0, 0, -380), 34, "cut"),                     # the pump down the well, start-stop
    (cue("the3") - 0.01, W_(30, -220, -260), W_(0, 0, -250), 30),
    (cue("the3"), (25, -140, 46), (0, 0, 44), 34, "cut"),                                # steel tank + rubber bladder (empty)
    (cue("around") - 0.01, (18, -125, 48), (0, 0, 46), 34),
    (cue("around"), (14, -85, 112), (0, 0, 104), 38, "cut"),                             # air pumped in through the valve
    (cue("when") - 0.01, (10, -130, 96), (0, 0, 86), 34),
    (cue("when"), W_(45, -150, -360), W_(0, 0, -368), 32, "cut"),                        # the pump runs
    (cue("water2"), (-24, -175, 72), (0, 0, 64), 32, "cut"),                             # water fills the bladder, air squeezes
    (cue("a5") - 0.01, (-14, -155, 70), (0, 0, 64), 32),
    (cue("a5"), (gxA + 12, -48, 36), (gxA, 0, 33), 40, "cut"),                           # pressure switch + gauge
    (cue("now") - 0.01, (gxA + 10, -40, 38), (gxA, 0, 36), 42),
    (cue("now"), (-110, -90, 104), (-135, 40, 96), 36, "cut"),                           # open a faucet
    (cue("the7"), (-45, -195, 76), (-10, 0, 64), 30, "cut"),                             # the air pushes back
    (cue("the9") - 0.01, (-35, -180, 74), (-8, 0, 64), 30),
    (cue("the9"), (gxA + 8, -34, 41), (gxA, 0, 40), 44, "cut"),                          # the needle drops to 40, the switch clicks
    (cue("the11") - 0.01, (gxA + 10, -42, 36), (gxA, 0, 34), 42),
    (cue("the11"), W_(35, -130, -340), W_(0, 0, -345), 34, "cut"),                       # the pump starts again
    (cue("so"), (-60, -280, 98), (-25, 0, 66), 28, "cut"),                               # long runs: wide basement
    (cue("now2") - 0.01, (-50, -260, 96), (-20, 0, 66), 28),
    (cue("now2"), (45, -275, 80), (45, 0, 64), 30, "cut"),                               # healthy vs waterlogged
    (cue("if"), (TBX + 14, -105, 100), (TBX, 0, 94), 36, "cut"),                         # the tear, air leaks out
    (cue("the17"), (TBX + 20, -175, 76), (TBX, 0, 68), 32, "cut"),                       # the tank fills with water
    (cue("with3"), (gxB + 10, -44, 40), (gxB, 0, 38), 42, "cut"),                        # pressure crashes
    (cue("the20"), W_(30, -110, -350), W_(0, 0, -360), 34, "cut"),                       # on, off, on, off
    (cue("thats2"), W_(14, -62, -392), W_(0, 0, -395), 40),                              # it can burn out the pump
    (cue("quick"), (14, -75, 136), (0, 0, 128), 38, "cut"),                              # the valve test on A: air
    (cue("water5"), (TBX + 16, -90, 136), (TBX, 0, 128), 38, "cut"),                     # on B: water
    (cue("is5"), (-40, -250, 92), (-20, 0, 66), 28, "cut"),                              # CTA
    (DUR, (-45, -310, 98), (-20, 0, 66), 28),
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
    if iv(t, *FLICK1) and flick(t, *FLICK1):                    # the short cycling shakes the shot a little
        l0 = l0 + Vector((0.15 * math.sin(70 * t), 0, 0.1 * math.sin(61 * t)))
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
FSTOP = float(arg("--fstop", "0.02"))
bake_scalar(cam_d, "dof.aperture_fstop", [max(1.4, min(8.0, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred: cloud stills step the sim frame by frame")
else: fx.bake_rigid(max(1, F(T_RIG0) - 2), min(FRAMES, F(T_RIG0 + 3.0)))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
WP = lambda o: (lambda t: tuple(o.matrix_world.translation))
def air_c(t): return (0.0, 2.0, 12.0 + lerp(7.0, 84.0, fill_A(t)) + 0.5 * (121 - 12.0 - lerp(7.0, 84.0, fill_A(t))))
AP = {"tank": (24, 0, 80), "bladder": (lambda t: (12.0, 0.0, 12.0 + 0.6 * lerp(7.0, 84.0, fill_A(t)))), "air": air_c, "valve": (0, 2, 127),
      "switch": (gxA, 2, 27), "gauge": (gxA, 3, 40), "faucet": (-135, 38, 100), "pump": (WX, 0, -385), "motor": (WX, 0, -418),
      "tankB": (TBX + 24, 0, 80), "tear": (TBX - 6, 1, 93), "gaugeB": (gxB, 3, 40), "valveB": (TBX, 2, 127), "tankA": (24, 0, 80)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "pump_runs": [[round(a, 3), round(b, 3)] for a, b in pon],
          "switch_off": round(RUN1[1], 3), "switch_on": round(cue("clicks"), 3), "tear": round(T_TEAR, 3), "crash": round(T_CRASH, 3),
          "cap": round(T_CAP, 3), "puff": round(T_PUFF, 3), "squirt": round(T_SQUIRT, 3), "burn": round(T_BURN, 3), "flick": [round(FLICK1[0], 3), round(FLICK1[1], 3)]}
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
