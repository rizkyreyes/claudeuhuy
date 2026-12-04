# What actually keeps rain out of your roof (3d-85): "Every shingle on your roof is nailed straight through, and rain still never finds the holes."
# Two stations, cut between: (R) a small house at the origin under an overcast sky, its roof slope (6:12) built layer by layer in a local roof
# frame (y up the slope, z normal): rafters -> two deck sheets (wet + drip in the "bare wood" beat) -> ice and water shield at the eave (rolls out,
# seals around a nail) -> 3 underlayment rows rolled bottom-up, lapped -> 19 shingle courses (each tilted, covering the nails of the course below,
# staggered seams, sealant strip) -> step flashing woven up the tall wall at x = +2; the cut face at x = -2 shows the stack edge-on, exploded
# in the payoff. (D) a dark studio lap demo: two boards lapped right (water runs over) and backwards (water runs under, drips red); the same
# boards tilt flat (water backs up) and to 2:12 with a rise/run triangle. Illustrative, not to scale (laps and nails oversized). Generic parts,
# no brand, no text, no people. 1 unit = 1 m.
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
scene.gravity = (0.0, 0.0, -9.81)                # 1 unit = 1 m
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
# ================= roof-layers-3d: house roof built layer by layer (R), lap demo studio (D) =================
# =====================================================================================================
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
EMITTERS = []
TH = math.atan2(6, 12)                              # 6:12 roof
H = 2.6                                             # wall height (eave)
COS, SIN = math.cos(TH), math.sin(TH)
def L2W(x, y, z): return Vector((x, y * COS - z * SIN, H + y * SIN + z * COS))
RF = empty("RoofFrame", (0, 0, H)); RF.rotation_euler = (TH, 0, 0)
X0, X1, YT = -2.0, 2.0, 3.0                         # roof plane: x along the ridge, y up the slope (eave 0 -> ridge 3)
# ---------- times ----------
T_STRIP = cue("first")                              # everything but the rafters goes away, then the build starts
T_DECK = [cue("wood") + 0.1, cue("sheets") + 0.25]
T_WET0, T_WET1 = cue("bare") + 0.2, cue("in") - 0.1
T_ICE0, T_ICE1 = cue("sticky"), cue("shield") + 0.3
T_SEAL = cue("seals")
T_UL = [cue("rolled"), cue("from") + 0.1, cue("up")]
T_SH0 = cue("shingles")
NCO, EXPO, SH_H, SH_T = 19, 0.143, 0.33, 0.005
T_CO = [T_SH0 + 0.15 + 0.72 * k for k in range(8)] + [cue("seams") + 0.25 * (k - 7) for k in range(8, NCO)]
T_FL = [cue("step") + 0.2 * k for k in range(NCO)]
T_EXP0, T_EXP1, T_EXP2 = cue("layers") - 0.1, cue("lapped") + 0.2, cue("have") - 0.2
def EXP(t):
    a = ease((t - cue("every2") + 0.2) / 0.5) * (1 - ease((t - cue("so") + 0.5) / 0.4))          # the overview: "every layer laps over the one below"
    return max(a, ease((t - T_EXP0) / 0.6) * (1 - ease((t - T_EXP1) / 0.8)))
def build_win(t_in): return [(0, T_STRIP), (t_in, DUR)]       # finished in the hook + the lap overview, built again from "first"
# ================= materials =================
M_WOODD, B_WOODD = mat("Deck", (0.62, 0.46, 0.28), rough=0.75, noise=18.0, emit_rgb=GOLD)
M_RAFT = mat("Rafter", (0.55, 0.40, 0.24), rough=0.7, noise=14.0)[0]
M_ICE, B_ICE = mat("IceShield", (0.05, 0.06, 0.08), rough=0.55, emit_rgb=CYAN)
M_UL, B_UL = mat("Underlayment", (0.30, 0.42, 0.55), rough=0.6, emit_rgb=CYAN)
M_SH, B_SH = mat("ShingleField", (0.09, 0.09, 0.10), rough=0.92, noise=60.0, emit_rgb=GOLD)
M_SH2 = mat("ShingleField2", (0.12, 0.11, 0.11), rough=0.92, noise=55.0)[0]
M_PEEL, B_PEEL = mat("ShinglePeel", (0.10, 0.10, 0.11), rough=0.92, noise=60.0, emit_rgb=GOLD)
M_NAIL, B_NAIL = mat("Nails", (0.75, 0.76, 0.78), rough=0.3, metallic=1.0, emit_rgb=GOLD)
M_SEAL, B_SEAL = mat("Sealant", (0.10, 0.08, 0.05), rough=0.3, emit_rgb=(1.0, 0.55, 0.15))
M_SEAM, B_SEAM = emit_mat("SeamGlow", GOLD, 0.0)
M_FLASH, B_FLASH = mat("StepFlashing", (0.70, 0.72, 0.74), rough=0.25, metallic=1.0, emit_rgb=GOLD)
M_SIDING = mat("Siding", (0.80, 0.77, 0.70), rough=0.6, noise=2.0)[0]
M_WALL2 = mat("MainWall", (0.42, 0.40, 0.38), rough=0.7, noise=3.0)[0]
M_TRIM = mat("Trim", (0.92, 0.92, 0.90), rough=0.5)[0]
M_ATTIC = mat("AtticFloor", (0.80, 0.70, 0.50), rough=0.95, noise=9.0)[0]
M_GRASS = mat("Grass", (0.10, 0.22, 0.06), rough=0.85, noise=6.0)[0]
M_LEAF = mat("Leaves", (0.09, 0.20, 0.07), rough=0.85)[0]
M_LEAF2 = mat("LeafFall", (0.55, 0.30, 0.08), rough=0.7)[0]
M_BARK = mat("Bark", (0.28, 0.17, 0.09), rough=0.8, noise=12.0)[0]
M_WATER, B_WATER = mat("Drop", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=(0.45, 0.75, 1.0)); B_WATER.inputs["Emission Strength"].default_value = 1.5
M_BLUEG = emit_mat("BeadBlue", (0.35, 0.75, 1.0), 8.0)[0]
M_REDG = emit_mat("BeadRed", RED, 9.0)[0]
M_GREENG = emit_mat("BeadGreen", GREEN, 8.0)[0]
M_BACKD = mat("StudioBack", (0.02, 0.025, 0.035), rough=0.9)[0]
M_FLOORS = mat("StudioFloor", (0.03, 0.035, 0.045), rough=0.7)[0]
M_BOARD, B_BOARD = mat("DemoBoard", (0.42, 0.55, 0.68), rough=0.55, emit_rgb=GREEN)
M_BOARD2, B_BOARD2 = mat("DemoBoardTop", (0.20, 0.20, 0.22), rough=0.8, emit_rgb=GREEN)
M_TRI, B_TRI = emit_mat("SlopeTriangle", GOLD, 0.0)
M_HIDE = mat("Collider", (0.5, 0.5, 0.5))[0]
# ================= (R) the house =================
box("Lawn", -40, 40, -12, 60, -0.05, 0.0, M_GRASS)
box("FrontWall", X0, X1, 0.35, 0.50, 0.0, H, M_SIDING)
box("BackWall", X0, X1, 4.88, 5.03, 0.0, H, M_SIDING)
box("AtticFloor", X0, X1 - 0.02, 0.50, 4.88, H - 0.12, H, M_ATTIC)
box("FrontFascia", X0, X1, -0.03, 0.0, H - 0.20, H + 0.02, M_TRIM)
MAINW = box("MainHouseWall", X1, X1 + 0.35, -1.2, 7.0, 0.0, H + 4.2, M_WALL2)     # the tall wall the roof meets (two-story main house)
box("MainHouseFront", X1, X1 + 6.0, -1.2, -0.9, 0.0, H + 4.2, M_WALL2)
for j, wx in enumerate((-1.2, 0.3)):
    box(f"Window{j}", wx, wx + 0.9, 0.34, 0.36, 0.9, 1.9, M_TRIM)
# back slope (finished, it never changes)
bm = bmesh.new(); RID = L2W(0, YT, 0)
v = [bm.verts.new(p) for p in ((X0, RID.y, RID.z + 0.06), (X1, RID.y, RID.z + 0.06), (X1, 2 * RID.y + 0.0, H - 0.0), (X0, 2 * RID.y, H))]
bm.faces.new(v); mesh_obj("BackSlope", bm, M_SH2)
solidify(bpy.data.objects["BackSlope"], 0.04)
# far trees (Geometry Nodes scatter) + a neighbour wall
BACKG = box("BackLot", -40, 40, 14, 60, 0.0, 0.01, M_GRASS)
bm = bmesh.new(); add_cyl(bm, 1.6, 4.5, "Z", (0, 0, 4.0), seg=10, r2=0.0); add_cyl(bm, 0.18, 2.0, "Z", (0, 0, 1.0), seg=8, mi=1)
TREE = mesh_obj("TreeInst", bm, [M_LEAF, M_BARK])
fx.scatter(BACKG, TREE, density=0.03, scale_min=0.7, scale_max=1.4, seed=11)
# ---------- rafters (always there) ----------
bm = bmesh.new()
for x in (-1.95, -1.35, -0.75, -0.15, 0.45, 1.05, 1.65):
    add_box(bm, x, x + 0.05, -0.45, YT, -0.19, 0.0)
mesh_obj("Rafters", bm, M_RAFT, parent=RF)
# ---------- deck: two sheet rows, dropped in ----------
DECK = []
for j, (ya, yb) in enumerate(((0.0, 1.5), (1.5, YT))):
    bm = bmesh.new(); add_box(bm, X0, -0.003, ya, yb - 0.003, 0.0, 0.018); add_box(bm, 0.003, X1, ya, yb - 0.003, 0.0, 0.018)
    o = mesh_obj(f"Deck{j}", bm, M_WOODD, parent=RF); DECK.append(o)
    t_in = T_DECK[j]
    bake_loc(o, lambda t, t_in=t_in: (0, 0, (drop(t, t_in, 0.5, 0.45) if t >= T_STRIP else 0.0) + 0.0 * EXP(t)))
    windows(o, build_win(t_in))
# wet deck in the "bare wood would soak" beat: darker + a little gloss
inp = B_WOODD.inputs["Base Color"]
for t, c in [(0, (0.62, 0.46, 0.28)), (T_WET0, (0.62, 0.46, 0.28)), (T_WET0 + 0.8, (0.30, 0.20, 0.11)), (T_WET1, (0.30, 0.20, 0.11)), (T_WET1 + 0.6, (0.62, 0.46, 0.28))]:
    inp.default_value = (*c, 1); inp.keyframe_insert("default_value", frame=F(t))
# ---------- ice and water shield at the eave: rolls out along x from the cut end ----------
def roll_obj(name, y0, y1, z0, z1, m_, t0, t1):
    bm = bmesh.new(); add_box(bm, 0.0, X1 - X0, y0, y1, z0, z1)
    o = mesh_obj(name, bm, m_, parent=RF)
    bake_loc(o, lambda t: (X0, 0, 0)); bake_scale(o, lambda t: (max(0.001, ease((t - t0) / (t1 - t0))) if t >= T_STRIP else 1.0, 1, 1))
    windows(o, build_win(t0))
    rl = cyl(name + "Roll", 0.045, y1 - y0, "Y", (0, (y0 + y1) / 2, z1 + 0.045), m_, parent=RF)
    bake_loc(rl, lambda t: (X0 + (X1 - X0) * ease((t - t0) / (t1 - t0)), 0, 0)); windows(rl, [(t0, t1 + 0.05)])
    return o
ICE = roll_obj("IceShield", -0.02, 0.95, 0.018, 0.021, M_ICE, T_ICE0, T_ICE1)
glow(B_ICE, [(0, 0.0), (cue("ice") - 0.05, 0.0), (cue("ice") + 0.2, 0.2), (cue("it3"), 0.2), (cue("it3") + 0.4, 0.0), (DUR, 0.0)])
# the demo nail driven through the shield + the seal ring around it
NX, NY = -1.55, 0.45
bm = bmesh.new(); add_cyl(bm, 0.004, 0.07, "Z", (0, 0, -0.035), seg=10); add_cyl(bm, 0.011, 0.003, "Z", (0, 0, 0.0015), seg=16)
DNAIL = mesh_obj("DemoNail", bm, M_NAIL, parent=RF)
bake_loc(DNAIL, lambda t: (NX, NY, 0.021 + 0.08 * (1 - ease((t - T_SEAL + 0.6) / 0.35))))
windows(DNAIL, [(T_SEAL - 0.6, cue("then"))])
SRING = torus("SealRing", 0.012, 0.004, emit_mat("SealRingGlow", CYAN, 6.0)[0], (0, 0, 0)); par(SRING, RF); SRING.location = (NX, NY, 0.0215)
bake_scale(SRING, lambda t: (pop(t, T_SEAL + 0.1, 0.3),) * 3); windows(SRING, [(T_SEAL + 0.05, cue("then"))])
# ---------- underlayment: 3 rows, bottom up, each lapping the one below ----------
UL = []
UROW = [(0.80, 1.65), (1.50, 2.35), (2.20, YT + 0.02)]
for k, (ya, yb) in enumerate(UROW):
    z0 = 0.0215 + 0.0014 * k
    o = roll_obj(f"Underlayment{k}", ya, yb, z0, z0 + 0.0012, M_UL, T_UL[k], T_UL[k] + 0.75); UL.append(o)
M_LAPG, B_LAPG = emit_mat("LapEdgeGlow", CYAN, 0.0)
for k in (1, 2):
    ya = UROW[k][0]; z1 = 0.0215 + 0.0014 * k + 0.0012
    o = box(f"LapEdge{k}", X0 + 0.01, X1 - 0.01, ya, ya + 0.012, z1, z1 + 0.002, M_LAPG); par(o, RF)
    windows(o, [(cue("overlaps") - 0.1, cue("then2"))])
glow(B_LAPG, [(0, 0.0), (cue("overlaps") - 0.05, 0.0), (cue("overlaps") + 0.2, 6.0), (cue("inches") + 0.6, 6.0), (cue("inches") + 1.0, 1.5), (DUR, 1.5)])
# ---------- shingles: 19 tilted courses, staggered seams, nails + sealant per course ----------
ZS = 0.0215 + 0.0014 * 3 + 0.001
def course_bm(k, skip=None):
    y0 = EXPO * k; bm = bmesh.new(); off = (0.37 * k) % 1.0
    xs = [X0 - off + 1.0 * j for j in range(6)]
    for a in xs:
        b = a + 1.0 - 0.006
        a2, b2 = max(a, X0), min(b, X1 - 0.005)
        if b2 - a2 < 0.02: continue
        if skip and abs(a2 - skip[0]) < 0.01: continue
        vs = add_box(bm, a2, b2, y0, y0 + SH_H, ZS, ZS + SH_T)
        for v_ in vs: v_.co.z += 2.6 * SH_T * (y0 + SH_H - v_.co.y) / SH_H        # bottom edge sits on the course below
    return bm, xs, off
def zsurf(k, y): return ZS + SH_T + 2.6 * SH_T * (EXPO * k + SH_H - y) / SH_H
PEEL_K, PEEL_X = 6, None
COURSES, NAILS, SEALS, SEAMS = [], [], [], []
for k in range(NCO):
    bm0, xs, off = course_bm(k)
    if k == PEEL_K:
        PEEL_X = (max(xs[1], X0), min(xs[1] + 0.994, X1 - 0.005))
        bm0.free(); bm0, xs, off = course_bm(k, skip=PEEL_X)
    o = mesh_obj(f"Course{k:02d}", bm0, M_SH if k % 2 == 0 else M_SH2, parent=RF); COURSES.append(o)
    t_in = T_CO[k]
    bake_loc(o, lambda t, t_in=t_in: (0, 0, (drop(t, t_in, 0.25, 0.3) if t >= T_STRIP else 0.0) + 0.21 * EXP(t)))
    windows(o, build_win(t_in))
    # nails: 4 per shingle, 0.175 above the bottom edge (the next course starts at 0.143 and hides them)
    bm = bmesh.new(); y_n = EXPO * k + 0.175
    for a in xs:
        for f_ in (0.08, 0.36, 0.64, 0.92):
            xn = a + f_ * 0.994
            if X0 + 0.02 < xn < X1 - 0.03: add_cyl(bm, 0.009, 0.004, "Z", (xn, y_n, zsurf(k, y_n) + 0.001), seg=12)
    nl = mesh_obj(f"Nails{k:02d}", bm, M_NAIL, parent=RF); NAILS.append(nl)
    bake_loc(nl, lambda t, t_in=t_in: (0, 0, 0.21 * EXP(t) + (0.0 if t > t_in + 0.4 or t < T_STRIP else 0.03)))
    windows(nl, build_win(t_in + 0.35))
    # sealant strip just above the exposure line (the next course's bottom edge lands on it)
    bm = bmesh.new(); ys0, ys1 = EXPO * k + 0.147, EXPO * k + 0.163
    vs = add_box(bm, X0 + 0.01, X1 - 0.01, ys0, ys1, 0, 0.0015)
    for v_ in vs: v_.co.z += zsurf(k, (ys0 + ys1) / 2)
    sl = mesh_obj(f"Sealant{k:02d}", bm, M_SEAL, parent=RF); SEALS.append(sl)
    bake_loc(sl, lambda t: (0, 0, 0.21 * EXP(t))); windows(sl, build_win(t_in + 0.2))
    # seam markers on the exposed part (only for the "staggered" beat)
    bm = bmesh.new()
    for a in xs:
        sx = a + 0.997
        if X0 + 0.02 < sx < X1 - 0.02: add_box(bm, sx - 0.006, sx + 0.006, EXPO * k + 0.005, EXPO * k + EXPO - 0.005, zsurf(k, EXPO * k + 0.07), zsurf(k, EXPO * k + 0.07) + 0.002)
    sm = mesh_obj(f"Seams{k:02d}", bm, M_SEAM, parent=RF); SEAMS.append(sm)
    windows(sm, [(max(cue("staggered") - 0.1, t_in + 0.3), cue("a2") - 0.1)])
glow(B_SEAM, [(0, 0.0), (cue("staggered") - 0.1, 0.0), (cue("staggered") + 0.2, 6.0), (cue("a2") - 0.3, 6.0), (cue("a2") - 0.1, 0.0)])
# the peel shingle (course 6, second shingle): lifts in the hook (shows the nails under it) and in the sealant beat (shows the strip), glues down
y0p = EXPO * PEEL_K
PIV = empty("PeelPivot", (0, 0, 0), parent=RF)
bm = bmesh.new(); vs = add_box(bm, PEEL_X[0], PEEL_X[1], -SH_H, 0.0, ZS, ZS + SH_T)
for v_ in vs: v_.co.z += 2.6 * SH_T * (0.0 - v_.co.y) / SH_H
PEEL = mesh_obj("PeelShingle", bm, M_PEEL, parent=PIV)
T_LIFT = [(cue("nailed") - 0.1, cue("holes") + 0.3), (cue("sealant") - 0.4, cue("glues"))]
def peel_ang(t):
    a = 0.0
    for t0, t1 in T_LIFT: a = max(a, ease((t - t0) / 0.5) * (1 - ease((t - t1) / 0.35)))
    if cue("wind") < t < cue("lift") + 0.6: a = 0.03 * math.sin((t - cue("wind")) * 40) * (1 - ease((t - cue("wind")) / 0.9))   # a shiver, it stays down
    return a
bake_loc(PIV, lambda t: (0, y0p + SH_H, (drop(t, T_CO[PEEL_K], 0.25, 0.3) if t >= T_STRIP else 0.0) + 0.21 * EXP(t)))
bake_rot(PIV, lambda t: (-math.radians(34) * peel_ang(t), 0, 0))
windows(PEEL, build_win(T_CO[PEEL_K]))
glow(B_NAIL, [(0, 0.0), (cue("nailed") - 0.05, 0.0), (cue("nailed") + 0.25, 5.0), (cue("holes") + 0.3, 5.0), (cue("holes") + 0.6, 0.0),
              (cue("covers") - 0.05, 0.0), (cue("covers") + 0.2, 4.0), (cue("hides") + 0.6, 4.0), (cue("hides") + 1.0, 0.0), (DUR, 0.0)])
glow(B_SEAL, [(0, 0.0), (cue("sealant") - 0.05, 0.0), (cue("sealant") + 0.25, 3.0), (cue("softens"), 3.0), (cue("sun"), 7.0), (cue("glues") + 0.3, 7.0), (cue("glues") + 0.8, 0.0), (DUR, 0.0)])
glow(B_PEEL, [(0, 0.0), (cue("glues") - 0.05, 0.0), (cue("glues") + 0.15, 1.2), (cue("down") + 0.4, 0.0), (DUR, 0.0)])
# ---------- step flashing: one bent piece per course against the tall wall (x = +2), woven between the courses ----------
FLASH = []
for k in range(NCO):
    y0 = EXPO * k; bm = bmesh.new()
    zb = zsurf(k, y0 + 0.17) + 0.0005
    add_box(bm, X1 - 0.13, X1 - 0.002, y0 + 0.02, y0 + 0.26, zb, zb + 0.0012)          # roof leg, lies on course k under course k+1
    add_box(bm, X1 - 0.006, X1 - 0.001, y0 + 0.02, y0 + 0.26, zb, zb + 0.14)          # wall leg
    o = mesh_obj(f"StepFlash{k:02d}", bm, M_FLASH, parent=RF); FLASH.append(o)
    t_in = T_FL[k]
    bake_loc(o, lambda t, t_in=t_in: (-0.25 * (1 - ease((t - t_in) / 0.25)) if t >= T_STRIP else 0.0, 0, 0.21 * EXP(t)))
    windows(o, build_win(t_in))
glow(B_FLASH, [(0, 0.0), (cue("step") - 0.05, 0.0), (cue("step") + 0.2, 0.9), (cue("shingles2") + 0.6, 0.9), (cue("thats") - 0.1, 0.0), (DUR, 0.0)])
# exploded payoff: the other layers move apart too (rafters stay)
for o, dz in [(ICE, 0.07), (UL[0], 0.14), (UL[1], 0.14), (UL[2], 0.14)]:
    bake_loc(o, lambda t, dz=dz: (X0, 0, dz * EXP(t)))
for j, o in enumerate(DECK):
    t_in = T_DECK[j]
    bake_loc(o, lambda t, t_in=t_in: (0, 0, (drop(t, t_in, 0.5, 0.45) if t >= T_STRIP else 0.0)))
glow(B_WOODD, [(0, 0.0), (cue("wood") - 0.05, 0.0), (cue("wood") + 0.2, 0.08), (cue("bare") - 0.1, 0.08), (cue("bare") + 0.2, 0.0), (DUR, 0.0)])
# ---------- water: beads that run down the finished roof / the layers, the drip through the bare deck ----------
def surf_path(x, top_fn, y_hi, y_lo, n=40):
    pts = []
    for i in range(n + 1):
        y = y_hi + (y_lo - y_hi) * i / n; pts.append(tuple(L2W(x, y, top_fn(y) + 0.008)))
    pts.append(tuple(L2W(x, y_lo - 0.05, top_fn(y_lo) - 0.05))); pts.append(tuple(L2W(x, y_lo - 0.12, top_fn(y_lo) - 0.35)))
    return Path(pts)
def top_sh(y):
    k = max(0, min(NCO - 1, int(y / EXPO))); return zsurf(k, y)
def top_ul(y):
    z = 0.021
    for k, (ya, yb) in enumerate(UROW):
        if ya <= y <= yb: z = 0.0215 + 0.0014 * k + 0.0012
    return z
for j, x in enumerate((-1.45, -0.55, 0.65)):
    beads(f"RainRun{j}_", surf_path(x, top_sh, 2.8, 0.0), 5, 0.012, M_BLUEG, [(cue("rain") - 0.3, cue("the2") - 0.05), (cue("have"), DUR)], speed=0.9)
    beads(f"ULRun{j}_", surf_path(x, top_ul, 2.95, 0.0), 5, 0.012, M_BLUEG, [(cue("falling") - 0.1, cue("then2") - 0.05)], speed=0.8)
# bare deck: water soaks in and drips through the sheet seam into the attic
SEAMP = [tuple(L2W(0.0, 1.2 - 0.25 * i, 0.019)) for i in range(4)]
SEAMP += [tuple(L2W(0.0, 0.45, -0.05)), (0.0, L2W(0.0, 0.45, 0).y, H + 0.02)]
for j in range(2): beads(f"SoakDrip{j}_", Path(SEAMP), 4, 0.012, M_REDG, [(T_WET0 + 0.4, T_WET1)], speed=0.9 + 0.2 * j)
# rain particles (one emitter per window)
for j, (a, b) in enumerate([(0.0, cue("the2")), (T_WET0 - 0.5, T_WET1), (cue("falling") - 0.6, cue("then2")), (cue("have") - 0.6, DUR)]):
    e = box(f"RainEmitter{j}", X0 - 1, X1, -2.0, 4.0, H + 4.2, H + 4.21, M_WATER)
    pm = fx.particles(e, "rain", max(1, F(a)), F(b), count=1400)
    particle_mat(pm, M_WATER, 0.006, -1.5, 25, 1.0); EMITTERS.append(e); windows(e, [(a, b)])
# wind across the glued shingle (dust particles blowing sideways)
bm = bmesh.new(); wv = [bm.verts.new(p) for p in ((-2.6, 0.5, H + 0.35), (-2.6, 1.2, H + 0.35), (-2.6, 1.2, H + 0.65), (-2.6, 0.5, H + 0.65))]
bm.faces.new(wv); WIND_E = mesh_obj("WindEmitter", bm, M_WATER)                 # one quad facing +x: the dust blows along the roof
pmw = fx.particles(WIND_E, "dust", F(cue("so5")), F(cue("where")), count=260)
particle_mat(pmw, M_ATTIC, 0.006, 2.6, 40, 0.0); EMITTERS.append(WIND_E)
# leaves blown onto the roof at the end slide off (rigid body on a hidden collider that matches the shingle surface)
bm = bmesh.new(); add_box(bm, X0 + 0.05, X1 - 0.15, -0.1, YT, -0.03, ZS + 3.6 * SH_T)
bmesh.ops.transform(bm, matrix=RF.matrix_basis, verts=bm.verts)
COLL = mesh_obj("RoofCollider", bm, M_HIDE)
LEAVES = []
T_LEAF = cue("have") + 0.2
for j in range(8):
    bm = bmesh.new(); add_box(bm, -0.05, 0.05, -0.03, 0.03, -0.003, 0.003)
    o = mesh_obj(f"Leaf{j}", bm, M_LEAF2)
    o.location = L2W(random.uniform(-1.6, 1.2), random.uniform(1.6, 2.8), 0.6)
    o.rotation_euler = (random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), random.uniform(0, 3))
    LEAVES.append(o)
fx.rigid(LEAVES, passive=[COLL], mass=0.01, friction=0.15, bounce=0.05)
COLL.hide_render = True
for o in LEAVES: windows(o, [(T_LEAF, DUR)])
for j, o in enumerate(LEAVES):
    try:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=1)
        o.rigid_body.keyframe_insert("kinematic", frame=F(T_LEAF + 0.1 * j) - 1)
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(T_LEAF + 0.1 * j))
    except Exception as e: print("[fx] leaf kinematic", e)
# ================= (D) the lap demo studio at x = 100 =================
DX = 100.0
box("DStudioFloor", DX - 6, DX + 6, -4, 6, -0.02, 0.0, M_FLOORS)
box("DStudioBack", DX - 6, DX + 6, 3.0, 3.1, 0.0, 6.0, M_BACKD)
DF = empty("DemoFrame", (DX, 0.0, 0.9))
T_D1, T_D2, T_D3 = cue("so"), cue("lap"), cue("thats")
def tilt(t):
    if t < T_D3 + 0.6: return TH
    a = TH + (math.radians(3) - TH) * ease((t - T_D3 - 0.6) / 0.8)                   # flatten
    a += (math.radians(9.46) - math.radians(3)) * ease((t - cue("code")) / 0.7)        # 2:12
    a += (TH - math.radians(9.46)) * ease((t - cue("water5") + 0.1) / 0.6)            # back up
    return a
bake_rot(DF, lambda t: (tilt(t), 0, 0))
BW = 0.45
def board(name, y0, y1, z0, z1, m_, wins):
    bm = bmesh.new(); add_box(bm, -BW, BW, y0, y1, z0, z1); o = mesh_obj(name, bm, m_, parent=DF); windows(o, wins); return o
W_OK = [(T_D1, T_D2), (T_D3, DUR)]
board("BoardLow", 0.0, 0.70, 0.0, 0.025, M_BOARD, [(T_D1, cue("first")), (T_D3, cue("so6"))])
board("BoardUpOK", 0.52, 1.25, 0.026, 0.051, M_BOARD2, [(T_D1, T_D2), (T_D3, cue("so6"))])
board("BoardUpBad", 0.52, 1.25, -0.026, -0.001, M_BOARD2, [(T_D2, cue("first"))])
glow(B_BOARD, [(0, 0.0), (T_D1 + 0.3, 0.0), (T_D1 + 0.6, 0.6), (T_D2 - 0.1, 0.6), (T_D2, 0.0), (DUR, 0.0)])
def dpath(pts): return Path([Vector(p) for p in pts])
OKP = dpath([(-0.38, 1.22, 0.056), (-0.38, 0.53, 0.056), (-0.38, 0.50, 0.031), (-0.38, 0.02, 0.031), (-0.38, -0.06, -0.05), (-0.38, -0.10, -0.6)])
BADP = dpath([(-0.38, 1.22, 0.004), (-0.38, 0.70, 0.004), (-0.38, 0.62, -0.0005), (-0.38, 0.53, -0.002), (-0.38, 0.52, -0.08), (-0.38, 0.50, -0.7)])
CREEP = dpath([(-0.38, 0.40, 0.031), (-0.38, 0.51, 0.030), (-0.38, 0.60, 0.027)])
for nm, pth, m_, wins, sp in [("OkRun", OKP, M_GREENG, [(T_D1 + 0.4, T_D2)], 0.7), ("BadRun", BADP, M_REDG, [(T_D2 + 1.0, cue("first"))], 0.6),
                               ("Creep", CREEP, M_REDG, [(cue("slope") - 0.2, cue("code") + 0.4)], 0.08), ("OkRun2", OKP, M_GREENG, [(cue("downhill") - 0.2, cue("so6"))], 0.8)]:
    for o in beads(nm, pth, 5, 0.014, m_, wins, sp): par(o, DF)
# rise/run triangle for 2:12 (world aligned, in front of the boards, only while the boards sit at 2:12)
bm = bmesh.new(); RUN, RISE = 0.72, 0.12
p0 = Vector((DX - BW - 0.06, 0.0, 0.9)); add_bar(bm, (p0.x, p0.y - 0.005, p0.z), (p0.x, p0.y + RUN, p0.z), 0.012)
add_bar(bm, (p0.x, p0.y + RUN, p0.z), (p0.x, p0.y + RUN, p0.z + RISE), 0.012)
TRI = mesh_obj("SlopeTriangle", bm, M_TRI)
windows(TRI, [(cue("two2") - 0.1, cue("water5") - 0.1)])
glow(B_TRI, [(0, 0.0), (cue("two2") - 0.1, 0.0), (cue("two2") + 0.15, 6.0), (cue("water5") - 0.2, 6.0), (cue("water5") - 0.1, 0.0)])
def D2W(t, x, y, z):
    a = tilt(t); return Vector((DX + x, y * math.cos(a) - z * math.sin(a), 0.9 + y * math.sin(a) + z * math.cos(a)))
# ================= world + lights =================
fx.hdri("forest", strength=0.45, rotation_deg=40.0, show_background=True)
SUN_D = bpy.data.lights.new("Sun", "SUN"); SUN_D.energy = 1.1; SUN_D.color = (1.0, 0.95, 0.88); SUN_D.angle = math.radians(4)
SUN = bpy.data.objects.new("Sun", SUN_D); scene.collection.objects.link(SUN); SUN.rotation_euler = (math.radians(50), 0, math.radians(-30))
light_keys(SUN_D, [(0, 1.1), (cue("softens") - 0.05, 1.1), (cue("sun"), 3.0), (cue("glues") + 0.5, 3.0), (cue("so5"), 1.1), (DUR, 1.1)])
area("RoofFill", tuple(L2W(-1.0, 0.8, 2.2)), 2.5, 35, (0.92, 0.95, 1.0), target=tuple(L2W(-1.0, 1.0, 0)))
area("CutFill", tuple(L2W(-3.2, 1.0, 0.6)), 1.2, 18, (1.0, 0.95, 0.9), target=tuple(L2W(-2.0, 1.0, 0)))
area("AtticFill", (-1.2, 1.8, H + 0.25), 1.0, 8, (1.0, 0.85, 0.65), target=(0.0, 1.0, H + 0.6))
area("DKey", (DX - 1.6, -1.4, 2.6), 1.5, 60, (1.0, 0.96, 0.9), target=(DX, 0.4, 1.0))
area("DRim", (DX + 1.8, 1.6, 2.0), 1.2, 40, (0.6, 0.8, 1.0), target=(DX, 0.4, 1.0))
fx.glare(threshold=1.0, strength=0.35, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.01; cam_d.clip_end = 600
W = lambda x, y, z: tuple(L2W(x, y, z))
PX_ = (PEEL_X[0] + PEEL_X[1]) / 2
SHOTS = [
    (0.0, (-5.5, -7.5, 3.2), W(0, 1.5, 0), 30),                                          # hook: the house in the rain
    (cue("nailed") - 0.01, (-3.6, -5.0, 3.6), W(-0.3, 1.2, 0), 30),
    (cue("nailed"), W(PX_ - 0.15, 0.05, 0.55), W(PX_, 0.95, 0.02), 40, "cut"),            # the shingle lifts: nails right under it
    (cue("the2") - 0.01, W(PX_ - 0.05, 0.15, 0.5), W(PX_, 0.95, 0.02), 40),
    (cue("the2"), W(-2.75, 0.55, 0.45), W(-2.0, 0.95, 0.08), 45, "cut"),                   # the cut face: the layer stack, edge on
    (cue("so") - 0.01, W(-2.7, 0.7, 0.42), W(-2.0, 1.05, 0.08), 45),
    (cue("so"), (DX - 1.6, -1.0, 1.6), (DX, 0.45, 1.05), 40, "cut"),                      # lap demo: right way
    (cue("lap") - 0.01, (DX - 1.45, -0.8, 1.5), (DX, 0.45, 1.05), 40),
    (cue("lap"), (DX - 1.3, -0.55, 1.25), (DX, 0.55, 0.95), 40, "cut"),                   # backwards: under, into the attic
    (cue("first") - 0.01, (DX - 1.2, -0.45, 1.2), (DX, 0.55, 0.92), 40),
    (cue("first"), (-3.8, -4.2, 4.6), W(0, 1.4, 0), 30, "cut"),                           # the rafters, deck sheets drop in
    (cue("bare") - 0.01, (-3.5, -3.8, 4.5), W(0, 1.4, 0), 30),
    (cue("bare"), (-3.0, 1.6, H + 0.35), (0.0, L2W(0, 0.8, 0).y, H + 0.5), 26, "cut"),   # in the attic: drips through the seam
    (cue("in") - 0.01, (-2.85, 1.5, H + 0.38), (0.0, L2W(0, 0.8, 0).y, H + 0.5), 26),
    (cue("in"), W(-1.0, -0.9, 0.9), W(-0.5, 0.45, 0.0), 32, "cut"),                       # the eave: ice and water shield rolls out
    (cue("it3") - 0.01, W(-0.9, -0.75, 0.85), W(-0.5, 0.45, 0.0), 32),
    (cue("it3"), W(NX + 0.12, NY - 0.18, 0.16), W(NX, NY, 0.02), 60, "cut"),             # the nail seal
    (cue("then") - 0.01, W(NX + 0.10, NY - 0.15, 0.13), W(NX, NY, 0.02), 60),
    (cue("then"), W(-0.3, -1.6, 2.0), W(-0.3, 1.6, 0), 30, "cut"),                        # underlayment rows climb
    (cue("each") - 0.01, W(-0.3, -1.4, 2.1), W(-0.3, 1.8, 0), 30),
    (cue("each"), W(-1.3, 0.75, 0.8), W(-1.2, 1.6, 0.02), 34, "cut"),                   # the lap at the cut face
    (cue("falling") - 0.01, W(-1.25, 0.85, 0.78), W(-1.15, 1.65, 0.02), 34),
    (cue("falling"), W(-1.8, -0.6, 1.0), W(-0.6, 1.4, 0.0), 32, "cut"),                   # water over the laps
    (cue("then2") - 0.01, W(-1.7, -0.5, 0.95), W(-0.6, 1.4, 0.0), 32),
    (cue("then2"), W(-2.6, -0.4, 0.6), W(-1.6, 0.55, 0.03), 38, "cut"),                   # shingles + nails, course by course
    (cue("seams") - 0.01, W(-2.45, -0.1, 0.62), W(-1.5, 0.75, 0.03), 38),
    (cue("seams"), W(-0.2, 0.9, 2.4), W(-0.2, 1.3, 0.0), 30, "cut"),                      # staggered seams, from above
    (cue("a2") - 0.01, W(-0.2, 1.0, 2.3), W(-0.2, 1.4, 0.0), 30),
    (cue("a2"), W(PX_ - 0.1, 0.20, 0.35), W(PX_, 0.88, 0.01), 50, "cut"),                # the sealant strip, the shingle glues down
    (cue("where") - 0.01, W(PX_ - 0.05, 0.28, 0.32), W(PX_, 0.88, 0.01), 50),
    (cue("where"), W(1.3, -0.15, 0.5), W(1.97, 0.55, 0.06), 42, "cut"),                      # step flashing up the wall
    (cue("thats") - 0.01, W(1.3, 1.6, 0.6), W(1.97, 2.4, 0.06), 42),
    (cue("thats"), (DX - 1.6, -1.0, 1.6), (DX, 0.45, 1.05), 40, "cut"),                   # slope demo
    (cue("so6") - 0.01, (DX - 1.7, -1.1, 1.55), (DX, 0.45, 1.0), 40),
    (cue("so6"), W(-2.9, 0.6, 0.45), W(-2.0, 1.1, 0.08), 45, "cut"),                       # exploded stack
    (cue("have") - 0.01, W(-2.85, 0.7, 0.45), W(-2.0, 1.15, 0.08), 45),
    (cue("have"), (-4.8, -6.6, 3.4), W(0, 1.4, 0), 30, "cut"),                            # CTA: the house in the rain, pull back
    (DUR, (-6.0, -8.5, 3.6), W(0, 1.4, 0), 30),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(4.0, min(16.0, 2.2 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
else: fx.bake_rigid(max(1, F(T_LEAF) - 3), FRAMES)
print("[fx] fluid not used: water only runs in thin films/beads over the layers; rain particles + bead paths show the direction, see run-log")


# ================= export =================
y_n2 = EXPO * 2 + 0.175
AP = {"rafters": W(-1.95, 1.0, -0.12), "deck": W(-2.0, 1.25, 0.009), "deckseam": W(0.0, 1.0, 0.02), "attic": (0.0, L2W(0, 0.45, 0).y, H + 0.05),
      "ice": W(-1.0, 0.5, 0.022), "nailseal": W(NX, NY, 0.025), "ul": W(-1.0, 2.0, 0.026), "lap": W(-2.0, 1.58, 0.024),
      "shingle": W(-1.5, 0.45, top_sh(0.45)), "nails": W(-1.2, y_n2, zsurf(2, y_n2) + 0.003), "sealant": W(PX_, EXPO * 5 + 0.155, zsurf(5, EXPO * 5 + 0.155)),
      "flash": W(1.99, 1.3, 0.09), "wall": W(2.0, 0.7, 0.35), "seam": W(-0.6, EXPO * 9 + 0.07, zsurf(9, EXPO * 9 + 0.07)),
      "stackS": W(-2.0, 1.2, 0.06), "stackU": W(-2.0, 1.2, 0.03), "stackI": W(-2.0, 0.6, 0.02),
      "boardTop": lambda t: tuple(D2W(t, -0.45, 0.9, 0.05)), "boardLow": lambda t: tuple(D2W(t, -0.45, 0.3, 0.025)),
      "lapD": lambda t: tuple(D2W(t, -0.45, 0.6, 0.03)), "tri": (DX - BW - 0.06, 0.72, 0.96), "house": (0.0, 0.4, 1.4)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "deck": [round(t, 3) for t in T_DECK], "ice": [round(T_ICE0, 3), round(T_ICE1, 3)],
          "seal": round(T_SEAL, 3), "ul": [round(t, 3) for t in T_UL], "courses": [round(t, 3) for t in T_CO], "flash": [round(t, 3) for t in T_FL],
          "lift": [[round(a, 3), round(b, 3)] for a, b in T_LIFT], "leaves": round(T_LEAF, 3), "explode": [round(T_EXP0, 3), round(T_EXP1, 3)],
          "wet": [round(T_WET0, 3), round(T_WET1, 3)]}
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
