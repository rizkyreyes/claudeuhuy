# What's inside your outside wall (3d-99): "Your siding is supposed to leak."
# A small house on a lawn; its front-left corner (x 0..2.07 m, y ~0) is the hero wall section, built layer by layer:
# frame (plates + 6 studs, 16 in on center) -> OSB sheathing (a bare twin frame racks in the wind at station K, the sheathed wall does not)
# -> house wrap unrolls (water that gets past a ghost siding runs down it and out the bottom; vapor dots pass out through it, the damp
# sheathing dries) -> lap siding bottom-up -> (inside) insulation batts (fiber macro at station M: trapped air, slow heat) -> vapor retarder
# film -> (without it) shower vapor drifts into a bay, hits the cold sheathing, condenses, runs down, rot spreads, rotten chips fall (rigid)
# -> drywall (gypsum macro at station G: water locked in the crystals) -> fire on the room side: steam off the face, the stud side stays
# cool -> exploded payoff, each layer lights on its word. Generic parts, no brand, no text, no people. 1 unit = 1 m.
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
# ================= wall-layers-3d: house corner wall section built layer by layer =================
# =====================================================================================================
def at(word, after=0.0):
    """time of the first occurrence of word starting after `after` (video time)."""
    for w in WORDS:
        t = round(VO + w["start"], 3)
        if t > after + 0.005 and norm(w["text"]) == norm(word): return t
    raise ValueError(f'cue "{word}" after {after} not found')
EMITTERS = []
GOLD = (0.98, 0.74, 0.27); CYAN = (0.30, 0.92, 1.0); RED = (1.0, 0.30, 0.24); GREEN = (0.35, 1.0, 0.45)
ORANGE = (1.0, 0.45, 0.12); BLUE = (0.30, 0.68, 1.0); WHITE = (1.0, 1.0, 1.0); WARMW = (1.0, 0.80, 0.52)
# ---------- geometry of the hero section ----------
OC, SW, SD = 0.4064, 0.038, 0.089                  # 16 in on center, 2x4 = 1.5 x 3.5 in
NB = 5                                              # bays
WX = NB * OC + SW                                   # 2.07 m section width
HZ = 2.44                                           # 8 ft wall
STUDX = [i * OC for i in range(NB + 1)]
Y_SH0, Y_SH1 = -0.011, 0.0                          # OSB
Y_WR = -0.0118                                      # house wrap face
Y_SD0, Y_SD1 = -0.036, -0.013                       # lap siding (bottom edge out, top edge in)
Y_VR = SD + 0.0006                                  # vapor retarder film
Y_DW0, Y_DW1 = SD + 0.0012, SD + 0.0139             # 1/2 in drywall
HOUSE_X1, HOUSE_Y1 = 7.2, 6.0
# ---------- times ----------
T_GET, T_ROT = at("get"), at("rot")
T_RAIN = at("rain")
T_STRIP = at("starts") - 0.15                       # "It starts as a frame": everything but the frame goes
T_PLATE = at("frame")
T_STUD = [at("wood", T_PLATE) + 0.12 * i for i in range(NB + 1)]
T_TOP = at("studs") + 0.35
T_16 = at("sixteen")
T_SH = [at("sheathing"), at("sheathing") + 0.35]
T_NAIL = at("panels")
T_RACK0, T_RACK1 = at("brace"), at("so", at("frame", at("brace")))
T_WIND0, T_WIND1 = at("wind"), at("then", at("sideways"))
T_WR0, T_WR1 = at("house"), at("wrap") + 0.55
T_REAL = at("real")
T_WATER0, T_WATER1 = at("water"), at("but")
T_VAP0, T_VAP1 = at("lets"), at("then", at("out", at("dry")))
T_DRY0 = at("dry")
T_SD0 = at("siding", at("then", at("dry")))
NCO, EXPO, SH_H = 17, 0.150, 0.185
T_SDC = [T_SD0 + 0.07 * k for k in range(NCO)]
T_SHED = at("sheds")
T_INSIDE = at("now")
T_INS = [at("insulation") - 0.25 + 0.16 * k for k in range(NB)]
T_FIB0, T_FIB1 = at("those"), at("in", at("heat"))
T_SLOW = at("still")
T_VR0, T_VR1 = at("vapor", at("climates")), at("goes", at("retarder")) + 0.4
T_WARM = at("warm")
T_NOVR = at("without")
T_MOIST = at("moist"); T_COLD = at("cold", T_MOIST); T_TURN = at("turns")
T_THATS = at("thats", T_TURN); T_ROT2 = at("rot", T_THATS)
T_LAST = at("last")
T_DW = [at("drywall", T_LAST) - 0.1, at("drywall", T_LAST) + 0.25]
T_GYP0, T_GYP1 = at("its", T_LAST), at("in", at("crystals"))
T_FIRE0, T_FIRE1 = at("in", at("crystals")), at("seven")
T_STEAM, T_COOL = at("boils"), at("keeps")
T_EXP0 = at("seven"); T_HAVE = at("have")
T_WORD = {"wind": at("wind", T_EXP0), "rain": at("rain", T_EXP0), "heat": at("heat", T_EXP0), "moisture": at("moisture"), "fire": at("fire", T_EXP0)}
T_COUNT = [at("layers", T_EXP0) + 0.28 * k for k in range(7)]   # 7 layers light in turn (tracker in timeline.js)
def EXP(t): return ease((t - T_EXP0 - 0.1) / 0.8) * (1 - ease((t - T_HAVE - 0.3) / 0.9))
def HOOKX(t): return ease((t - at("layers") + 0.1) / 0.6) * (1 - ease((t - T_GET + 0.1) / 0.4))     # small explode on "layers" in the hook
def EX(off): return lambda t: off * (EXP(t) + 0.55 * HOOKX(t))
def win_build(t_in, extra=()): return [(0, T_STRIP), (t_in, DUR)] + list(extra)
# ================= materials =================
def rot_mat(name, base_rgb, emit_rgb, keys_rot, grain_axis="Z", grain_scale=6.0, zrange=(0.0, 2.44), wet_rgb=None, keys_wet=None, flakes=False):
    """wood that darkens + rots from the bottom up as the keyed value R goes 0 -> 1 (noise edge); optional wet darkening W."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 8.0
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = grain_axis; wv.inputs["Scale"].default_value = grain_scale
    wv.inputs["Distortion"].default_value = 4.0; L.new(geo.outputs["Position"], wv.inputs["Vector"])
    base = mix_rgb(nt, wv.outputs["Fac"], tuple(c * 0.80 for c in base_rgb), base_rgb)
    if flakes:                                      # OSB strands: voronoi cells, longer than wide
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 16.0
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 3.5)
        L.new(geo.outputs["Position"], mp.inputs["Vector"]); L.new(mp.outputs[0], vo.inputs["Vector"])
        sp = N.new("ShaderNodeSeparateColor"); L.new(vo.outputs["Color"], sp.inputs[0])
        base = mix_rgb(nt, MATH(nt, "MULTIPLY", sp.outputs[0], 0.55), base, (0.48, 0.34, 0.18))
    zn = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", sep.outputs["Z"], zrange[0]), 1.0 / (zrange[1] - zrange[0]))
    v = MATH(nt, "ADD", MATH(nt, "MULTIPLY", nz.outputs["Fac"], 0.30), MATH(nt, "MULTIPLY", zn, 1.5))      # starts at the bottom
    R = VALUE(nt, name + "R", keys_rot)
    fac = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", MATH(nt, "MULTIPLY", R, 1.05), v), 8.0, clamp=True)
    col = base
    if keys_wet:
        Wv = VALUE(nt, name + "W", keys_wet)
        wf = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", MATH(nt, "MULTIPLY", Wv, 1.05), v), 6.0, clamp=True)
        col = mix_rgb(nt, wf, col, wet_rgb or tuple(c * 0.55 for c in base_rgb))
    col = mix_rgb(nt, fac, col, (0.045, 0.05, 0.03))
    L.new(col, b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); L.new(fac, rr.inputs[0]); rr.inputs[3].default_value = 0.7; rr.inputs[4].default_value = 0.95
    L.new(rr.outputs[0], b.inputs["Roughness"])
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1)
    return m, b
def osb_mat(name, keys_rot, keys_wet):
    return rot_mat(name, (0.70, 0.52, 0.30), GOLD, keys_rot, grain_axis="X", grain_scale=2.0, keys_wet=keys_wet, wet_rgb=(0.48, 0.35, 0.21), flakes=True)
R0 = [(0, 0.0)]
ROT_KEYS = [(0, 0.0), (T_GET + 0.3, 0.0), (T_ROT + 0.9, 0.55), (T_STRIP - 0.05, 0.55), (T_STRIP, 0.0),
            (T_THATS - 0.2, 0.0), (T_ROT2 + 0.9, 0.78), (T_LAST - 0.05, 0.78), (T_LAST, 0.0), (DUR, 0.0)]
WET_KEYS = [(0, 0.0), (T_GET, 0.0), (T_GET + 0.6, 0.9), (T_STRIP - 0.05, 0.9), (T_STRIP, 0.0),
            (T_VAP0 - 0.3, 0.0), (T_VAP0, 0.75), (T_DRY0 - 0.1, 0.75), (T_DRY0 + 1.0, 0.0),
            (T_TURN - 0.2, 0.0), (T_TURN + 0.9, 0.95), (T_LAST - 0.05, 0.95), (T_LAST, 0.0), (DUR, 0.0)]
M_STUD, B_STUD = rot_mat("Stud", (0.78, 0.62, 0.40), GOLD, R0, grain_scale=9.0)
M_PLATE, B_PLATE = rot_mat("BottomPlate", (0.78, 0.62, 0.40), GOLD, ROT_KEYS, grain_axis="X", grain_scale=9.0, zrange=(-0.1, 0.4))
M_OSB, B_OSB = osb_mat("Sheathing", ROT_KEYS, WET_KEYS)
M_WRAP, B_WRAP = mat("HouseWrap", (0.90, 0.92, 0.94), rough=0.45, noise=40.0, emit_rgb=CYAN)
M_SIDING, B_SIDING = mat("Siding", (0.62, 0.70, 0.74), rough=0.55, noise=3.0, emit_rgb=CYAN)
M_SIDING2 = mat("SidingHouse", (0.62, 0.70, 0.74), rough=0.55, noise=3.0)[0]
M_INS, B_INS = fluffy_mat("Insulation", (0.95, 0.62, 0.62), scale=24.0)
M_FILM, B_FILM = mat("VaporFilm", (0.85, 0.92, 1.0), rough=0.08, emit_rgb=BLUE)
B_FILM.inputs["Transmission Weight"].default_value = 0.85; B_FILM.inputs["Alpha"].default_value = 0.55
try: M_FILM.blend_method = "BLEND"
except Exception: pass
M_DW, B_DW = mat("Drywall", (0.90, 0.89, 0.86), rough=0.8, noise=30.0, emit_rgb=ORANGE)
M_DWCORE, B_DWCORE = mat("GypsumCore", (0.93, 0.92, 0.88), rough=0.9, noise=60.0, emit_rgb=CYAN)
M_NAIL, B_NAIL = mat("Nails", (0.72, 0.73, 0.75), rough=0.3, metallic=1.0, emit_rgb=GOLD)
M_CONC = mat("Foundation", (0.55, 0.54, 0.52), rough=0.85, noise=12.0)[0]
M_TRIM = mat("Trim", (0.94, 0.94, 0.92), rough=0.45)[0]
M_ROOF = mat("Roof", (0.16, 0.16, 0.17), rough=0.9, noise=40.0)[0]
M_GRASS = mat("Lawn", (0.12, 0.25, 0.07), rough=0.9, noise=6.0)[0]
M_LEAF = mat("Shrub", (0.08, 0.20, 0.06), rough=0.85)[0]
M_FLOOR = mat("RoomFloor", (0.52, 0.36, 0.22), rough=0.45, noise=10.0)[0]
M_PAINT = mat("RoomPaint", (0.86, 0.84, 0.78), rough=0.8)[0]
M_TILE = mat("ShowerTile", (0.88, 0.90, 0.92), rough=0.15)[0]
M_GLASS = glass_mat("ShowerGlass")[0]
M_STREET = mat("Street", (0.12, 0.12, 0.13), rough=0.8, noise=20.0)[0]
M_WIN, B_WIN = mat("WindowGlass", (0.06, 0.08, 0.10), rough=0.05, emit_rgb=WARMW); B_WIN.inputs["Emission Strength"].default_value = 0.6
M_WATER, B_WATER = mat("Drop", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=(0.45, 0.75, 1.0)); B_WATER.inputs["Emission Strength"].default_value = 1.5
M_BLUEG = emit_mat("BeadBlue", (0.12, 0.50, 1.0), 12.0)[0]
M_VAPG = emit_mat("BeadVapor", (0.85, 0.95, 1.0), 4.0)[0]
M_HEATG = emit_mat("BeadHeat", ORANGE, 9.0)[0]
M_REDG, B_REDG = emit_mat("RackGhost", RED, 6.0)
M_CYANG, B_CYANG = emit_mat("DimBar", CYAN, 0.0)
M_WINDG = emit_mat("WindArrow", (0.80, 0.95, 1.0), 5.0)[0]
M_FLAME, B_FLAME = emit_mat("Flame", (1.0, 0.42, 0.08), 0.0)
M_FLAME2, B_FLAME2 = emit_mat("FlameCore", (1.0, 0.85, 0.40), 0.0)
M_HOTF, B_HOTF = emit_mat("HotFace", (1.0, 0.35, 0.06), 0.0)
M_COOLF, B_COOLF = emit_mat("CoolFace", CYAN, 0.0)
M_CRYS, B_CRYS = emit_mat("Crystals", (0.45, 0.85, 1.0), 0.0)
M_FIBER, B_FIBER = mat("GlassFiber", (0.98, 0.80, 0.78), rough=0.35, emit_rgb=(1.0, 0.6, 0.6))
M_AIRG, B_AIRG = emit_mat("AirPocket", CYAN, 0.0)
M_BACKD = mat("StudioBack", (0.02, 0.025, 0.035), rough=0.9)[0]
M_FLOORS = mat("StudioFloor", (0.03, 0.035, 0.045), rough=0.7)[0]
M_HIDE = mat("Collider", (0.5, 0.5, 0.5))[0]
M_CHIP = mat("RotChip", (0.16, 0.11, 0.06), rough=0.95)[0]
# ================= (H) house + yard =================
box("Lawn", -30, 40, -30, -0.06, -0.21, -0.20, M_GRASS)
LAWNB = box("LawnBack", -30, 40, -0.06, 40, -0.21, -0.20, M_GRASS)
box("Street", -30, 40, -14, -8, -0.22, -0.205, M_STREET)
box("Walk", 4.2, 5.4, -8, -0.1, -0.205, -0.19, M_CONC)
box("Foundation", -0.05, HOUSE_X1 + 0.05, -0.05, HOUSE_Y1, -0.6, 0.0, M_CONC)
box("RoomFloor", 0.10, HOUSE_X1 - 0.1, 0.10, HOUSE_Y1 - 0.1, 0.0, 0.02, M_FLOOR)
# finished walls (the rest of the house): front wall right of the section, the other three walls
box("FrontWallRest", WX, HOUSE_X1, Y_SD0, Y_DW1, -0.05, HZ, M_SIDING2)
box("FrontWallRestIn", WX, HOUSE_X1, Y_DW1 - 0.002, Y_DW1, 0.0, HZ, M_PAINT)
box("LeftWall", -0.04, 0.10, 1.2, HOUSE_Y1, -0.05, HZ, M_SIDING2)          # cut back from the corner (cutaway)
box("RightWall", HOUSE_X1 - 0.10, HOUSE_X1 + 0.04, 0.0, HOUSE_Y1, -0.05, HZ, M_SIDING2)
box("BackWall", -0.04, HOUSE_X1 + 0.04, HOUSE_Y1 - 0.10, HOUSE_Y1 + 0.04, -0.05, HZ, M_PAINT)
box("Ceiling", 1.0, HOUSE_X1, 0.0, HOUSE_Y1, HZ, HZ + 0.03, M_PAINT)
for j, wx in enumerate((3.0, 5.6)):
    box(f"WinFrame{j}", wx - 0.05, wx + 0.95, Y_SD0 - 0.012, Y_SD0 + 0.002, 0.85, 2.05, M_TRIM)
    box(f"WinGlass{j}", wx, wx + 0.90, Y_SD0 - 0.016, Y_SD0 - 0.010, 0.90, 2.00, M_WIN)
box("CornerTrim", HOUSE_X1 - 0.02, HOUSE_X1 + 0.06, Y_SD0 - 0.02, 0.0, -0.05, HZ, M_TRIM)
# gable roof over the house (front-to-back ridge along x), cut back at the corner
bm = bmesh.new(); RZ = HZ + 1.6
for (y0, y1, z0, z1) in ((-0.45, HOUSE_Y1 / 2, HZ - 0.05, RZ), (HOUSE_Y1 + 0.45, HOUSE_Y1 / 2, HZ - 0.05, RZ)):
    v = [bm.verts.new(p) for p in ((1.0, y0, z0), (HOUSE_X1 + 0.4, y0, z0), (HOUSE_X1 + 0.4, y1, z1), (1.0, y1, z1))]
    bm.faces.new(v)
ROOF = mesh_obj("Roof", bm, M_ROOF); solidify(ROOF, 0.06)
box("Fascia", 1.0, HOUSE_X1 + 0.4, -0.47, -0.43, HZ - 0.25, HZ - 0.02, M_TRIM)
# interior: shower stall against the front wall, right of the section (the moisture source)
SHX0, SHX1 = WX + 0.25, WX + 1.25
box("ShowerBase", SHX0, SHX1, Y_DW1, Y_DW1 + 0.9, 0.02, 0.10, M_TILE)
box("ShowerTileBack", SHX0 - 0.3, SHX1 + 0.3, Y_DW1, Y_DW1 + 0.01, 0.10, HZ, M_TILE)
box("ShowerGlassSide", SHX0 - 0.01, SHX0, Y_DW1, Y_DW1 + 0.9, 0.10, 2.0, M_GLASS)
box("ShowerHead", SHX0 + 0.45, SHX0 + 0.55, Y_DW1 + 0.01, Y_DW1 + 0.18, 1.85, 1.90, M_NAIL)
# shrubs + far trees (Geometry Nodes scatter on the lawns)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.35); SHRUB = mesh_obj("ShrubInst", bm, M_LEAF)
SHRUB.location = (0, 0, -50)
fx.scatter(LAWNB, SHRUB, density=0.02, scale_min=0.6, scale_max=1.6, seed=5)
bm = bmesh.new(); add_cyl(bm, 1.5, 4.0, "Z", (0, 0, 3.6), seg=10, r2=0.0); add_cyl(bm, 0.15, 1.8, "Z", (0, 0, 0.9), seg=8, mi=1)
TREE = mesh_obj("TreeInst", bm, [M_LEAF, mat("Bark", (0.28, 0.17, 0.09), rough=0.8, noise=12.0)[0]]); TREE.location = (0, 0, -60)
BACKLOT = box("BackLot", -30, 40, 10, 40, -0.20, -0.19, M_GRASS)
fx.scatter(BACKLOT, TREE, density=0.02, scale_min=0.7, scale_max=1.3, seed=9)
# ================= the hero section: layers =================
LAYER = {}                                          # name -> list of objects (for the explode + the payoff glows)
# ---------- frame: bottom plate, studs, double top plate ----------
FRAME = []
PLATE = box("BottomPlate", 0, WX, 0.0, SD, 0.0, SW, M_PLATE)
TOPS = [box("TopPlate1", 0, WX, 0.0, SD, HZ - 2 * SW, HZ - SW, M_STUD), box("TopPlate2", 0, WX, 0.0, SD, HZ - SW, HZ, M_STUD)]
STUDS = [box(f"Stud{i}", x, x + SW, 0.0, SD, SW, HZ - 2 * SW, M_STUD) for i, x in enumerate(STUDX)]
def drop_in(o, t_in, h=1.4, d=0.45, axis=2, extra=None):
    base = Vector(o.location)
    def fn(t):
        p = Vector(base)
        if T_STRIP <= t < t_in + d + 0.05: p[axis] += h * (1 - ease((t - t_in) / d))
        p.y += EX(0.0)(t) if extra is None else extra(t)
        return tuple(p)
    bake_loc(o, fn)
drop_in(PLATE, T_PLATE, h=0.6); windows(PLATE, win_build(T_PLATE))
for i, s in enumerate(STUDS): drop_in(s, T_STUD[i], h=1.8); windows(s, win_build(T_STUD[i]))
for j, s in enumerate(TOPS): drop_in(s, T_TOP + 0.15 * j, h=1.2); windows(s, win_build(T_TOP + 0.15 * j))
FRAME = [PLATE] + STUDS + TOPS
glow(B_STUD, [(0, 0.0), (T_PLATE, 0.0), (T_PLATE + 0.2, 0.25), (T_16 + 0.8, 0.25), (T_16 + 1.2, 0.0)] + pulse(T_COUNT[0], 0.5, up=0.1, hold=0.15, down=0.25) + [(DUR, 0.0)])
glow(B_PLATE, [(0, 0.0), (T_PLATE, 0.0), (T_PLATE + 0.2, 0.25), (T_16 + 0.8, 0.25), (T_16 + 1.2, 0.0), (T_ROT2 - 0.1, 0.0), (T_ROT2 + 0.2, 0.0)] + pulse(T_COUNT[0], 0.5, up=0.1, hold=0.15, down=0.25) + [(DUR, 0.0)])
# 16 in dimension bar between stud 1 and stud 2 (centre to centre), cyan
bm = bmesh.new(); zb = 1.25
add_bar(bm, (STUDX[1] + SW / 2, -0.03, zb), (STUDX[2] + SW / 2, -0.03, zb), 0.012)
for xx in (STUDX[1] + SW / 2, STUDX[2] + SW / 2): add_bar(bm, (xx, -0.03, zb - 0.07), (xx, -0.03, zb + 0.07), 0.010)
DIM = mesh_obj("DimBar16", bm, M_CYANG); windows(DIM, [(T_16 - 0.1, T_SH[0])])
glow(B_CYANG, [(0, 0.0), (T_16 - 0.12, 0.0), (T_16 + 0.1, 6.0), (T_SH[0] - 0.1, 6.0), (T_SH[0], 0.0)])
# ---------- sheathing: two OSB panels slide in from the outside, nail heads pop ----------
SHEETS = []
for j, (x0, x1) in enumerate(((0.0, 1.2192), (1.2192, WX))):
    o = box(f"OSB{j}", x0 + 0.002, x1 - 0.002, Y_SH0, Y_SH1, 0.0, HZ, M_OSB); SHEETS.append(o)
    t_in = T_SH[j]
    bake_loc(o, lambda t, t_in=t_in: (0, (-1.4 * (1 - ease((t - t_in) / 0.45)) if T_STRIP <= t < t_in + 0.5 else 0.0) + EX(-0.16)(t), 0))
    windows(o, win_build(t_in))
glow(B_OSB, [(0, 0.0), (T_SH[0], 0.0), (T_SH[0] + 0.2, 0.18), (T_WIND1, 0.18), (T_WIND1 + 0.3, 0.0)] + pulse(T_COUNT[1], 0.4, up=0.1, hold=0.15, down=0.25)
     + [(T_WORD["wind"] - 0.02, 0.0), (T_WORD["wind"] + 0.12, 0.6), (T_WORD["wind"] + 0.6, 0.6), (T_WORD["wind"] + 0.9, 0.0), (DUR, 0.0)])
glow(B_OSB, [(T_COLD - 0.05, 0.0), (T_COLD + 0.15, 0.35), (T_TURN + 0.6, 0.35), (T_THATS, 0.12), (T_LAST - 0.1, 0.12), (T_LAST, 0.0)])
colkeys(B_OSB, [(0, GOLD), (T_COLD - 0.05, GOLD), (T_COLD + 0.1, CYAN), (T_TURN + 0.6, CYAN), (T_THATS, RED), (T_LAST, GOLD), (DUR, GOLD)])
bm = bmesh.new()
for x in STUDX:
    for k in range(15):
        add_cyl(bm, 0.006, 0.003, "Y", (x + SW / 2, Y_SH0 - 0.0015, 0.08 + k * 0.16), seg=8)
NAILS = mesh_obj("NailHeads", bm, M_NAIL)
bake_loc(NAILS, lambda t: (0, EX(-0.16)(t), 0)); windows(NAILS, win_build(T_NAIL))
glow(B_NAIL, [(0, 0.0), (T_NAIL - 0.02, 0.0), (T_NAIL + 0.1, 3.0), (T_NAIL + 0.7, 0.0), (DUR, 0.0)])
# ---------- house wrap: unrolls left -> right with a vertical roll ----------
WRAP = box("HouseWrap", 0, WX + 0.01, Y_WR - 0.0006, Y_WR, -0.03, HZ, M_WRAP)
WRAP_U = lambda t: 1.0 if (t < T_STRIP) else max(0.001, ease((t - T_WR0) / (T_WR1 - T_WR0)))
bake_loc(WRAP, lambda t: (0, EX(-0.30)(t), 0)); bake_scale(WRAP, lambda t: (WRAP_U(t), 1, 1)); windows(WRAP, win_build(T_WR0))
bm = bmesh.new(); add_cyl(bm, 0.05, HZ + 0.1, "Z", (0, 0, HZ / 2), seg=24); add_cyl(bm, 0.015, HZ + 0.2, "Z", (0, 0, HZ / 2), seg=12)
ROLL = mesh_obj("WrapRoll", bm, M_WRAP)
bake_loc(ROLL, lambda t: (WX * WRAP_U(t), Y_WR - 0.055, 0)); bake_rot(ROLL, lambda t: (0, 0, -WX * WRAP_U(t) / 0.05)); windows(ROLL, [(T_WR0, T_WR1 + 0.1)])
glow(B_WRAP, [(0, 0.0), (T_REAL - 0.05, 0.0), (T_REAL + 0.15, 0.7), (T_REAL + 0.9, 0.7), (T_REAL + 1.3, 0.15), (T_VAP1, 0.15), (T_VAP1 + 0.3, 0.0)]
     + pulse(T_COUNT[2], 0.6, up=0.1, hold=0.15, down=0.25) + [(T_WORD["rain"] - 0.02, 0.0), (T_WORD["rain"] + 0.12, 0.8), (T_WORD["rain"] + 0.55, 0.8), (T_WORD["rain"] + 0.85, 0.0), (DUR, 0.0)])
# ghost siding while the water sneaks past it (before the real siding is on)
gm, gem, gmx = ghost_mat("SidingGhost", (0.85, 0.92, 1.0))
GHOST = box("SidingGhost", 0, WX, Y_SD0, Y_SD1, -0.05, HZ, gm); windows(GHOST, [(T_RAIN, T_GET), (T_WATER0 - 0.2, T_WATER1)])
bake_loc(GHOST, lambda t: (0, EX(-0.46)(t), 0))
ghost_keys(gem, gmx, [(0, 0.08, (0.85, 0.92, 1.0)), (T_GET, 0.08, (0.85, 0.92, 1.0)), (T_GET + 0.05, 0.0, (0.85, 0.92, 1.0)), (T_WATER0 - 0.2, 0.0, (0.85, 0.92, 1.0)), (T_WATER0 + 0.1, 0.08, (0.85, 0.92, 1.0)), (T_WATER1 - 0.2, 0.08, (0.85, 0.92, 1.0)), (T_WATER1, 0.0, (0.85, 0.92, 1.0))])
# ---------- lap siding: courses bottom-up ----------
COURSES = []
for k in range(NCO):
    z0 = -0.05 + EXPO * k; bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((0, Y_SD0, z0), (WX, Y_SD0, z0), (WX, Y_SD1, z0 + SH_H), (0, Y_SD1, z0 + SH_H),
                                   (0, Y_SD0 + 0.012, z0), (WX, Y_SD0 + 0.012, z0), (WX, Y_SD1 + 0.001, z0 + SH_H), (0, Y_SD1 + 0.001, z0 + SH_H))]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)): bm.faces.new([v[i] for i in f])
    o = mesh_obj(f"Siding{k:02d}", bm, M_SIDING); COURSES.append(o)
    t_in = T_SDC[k]
    bake_loc(o, lambda t, t_in=t_in: (0, (-0.5 * (1 - ease((t - t_in) / 0.25)) if T_STRIP <= t < t_in + 0.3 else 0.0) + EX(-0.46)(t), 0))
    windows(o, [(0, T_RAIN), (t_in, DUR)])
glow(B_SIDING, [(0, 0.0)] + pulse(T_COUNT[3], 0.5, up=0.1, hold=0.15, down=0.25) + [(T_WORD["rain"] - 0.02, 0.0), (T_WORD["rain"] + 0.12, 0.5), (T_WORD["rain"] + 0.55, 0.5), (T_WORD["rain"] + 0.85, 0.0), (DUR, 0.0)])
# ---------- insulation batts (slide in from the room side) ----------
BATTS = []
for k in range(NB):
    x0, x1 = STUDX[k] + SW + 0.002, STUDX[k + 1] - 0.002
    o = box(f"Batt{k}", x0, x1, 0.002, SD - 0.002, SW + 0.002, HZ - 2 * SW - 0.002, M_INS); BATTS.append(o)
    t_in = T_INS[k]
    extra = [] if k != 2 else []
    def fn(t, t_in=t_in, k=k):
        y = (0.9 * (1 - ease((t - t_in) / 0.35)) if T_STRIP <= t < t_in + 0.4 else 0.0) + EX(0.07)(t)
        if k == 2: y += 0.9 * ease((t - T_NOVR - 0.3) / 0.4) * (1 - ease((t - T_LAST + 0.5) / 0.4))     # the middle batt steps out for the vapor beat
        return (0, y, 0)
    bake_loc(o, fn)
    if k == 2: windows(o, [(0, T_GET), (t_in, T_NOVR + 0.75), (T_LAST - 0.5, DUR)])
    else: windows(o, [(0, T_GET), (t_in, DUR)])
glow(B_INS, [(0, 0.0)] + pulse(T_COUNT[4], 0.4, up=0.1, hold=0.15, down=0.25) + [(T_WORD["heat"] - 0.02, 0.0), (T_WORD["heat"] + 0.12, 0.45), (T_WORD["heat"] + 0.5, 0.45), (T_WORD["heat"] + 0.8, 0.0), (DUR, 0.0)])
colkeys(B_INS, [(0, (1, 1, 1)), (T_WORD["heat"] - 0.05, (1, 1, 1)), (T_WORD["heat"], ORANGE), (DUR, ORANGE)])
# ---------- vapor retarder film: unrolls over the room face of the studs ----------
FILM = box("VaporFilm", 0, WX, SD + 0.0002, Y_VR, 0.0, HZ, M_FILM)
FILM_U = lambda t: 1.0 if t < T_STRIP else max(0.001, ease((t - T_VR0) / (T_VR1 - T_VR0)))
bake_loc(FILM, lambda t: (0, EX(0.20)(t), 0)); bake_scale(FILM, lambda t: (FILM_U(t), 1, 1))
windows(FILM, [(0, T_GET), (T_VR0, T_NOVR), (T_LAST - 0.5, DUR)])
glow(B_FILM, [(0, 0.0), (T_WARM - 0.05, 0.0), (T_WARM + 0.15, 1.2), (T_NOVR - 0.1, 1.2), (T_NOVR, 0.0)] + pulse(T_COUNT[5], 1.0, up=0.1, hold=0.15, down=0.25)
     + [(T_WORD["moisture"] - 0.02, 0.0), (T_WORD["moisture"] + 0.12, 1.4), (T_WORD["moisture"] + 0.55, 1.4), (T_WORD["moisture"] + 0.85, 0.0), (DUR, 0.0)])
# ---------- drywall: two sheets rise from the floor, + a fire-side hot face and a stud-side cool face ----------
DWS = []
for j, (x0, x1) in enumerate(((0.0, 1.2192), (1.2192, WX))):
    o = box(f"Drywall{j}", x0 + 0.001, x1 - 0.001, Y_DW0, Y_DW1, 0.0, HZ - 0.01, M_DW); DWS.append(o)
    t_in = T_DW[j]
    bake_loc(o, lambda t, t_in=t_in: (0, EX(0.36)(t) + (0.6 * (1 - ease((t - t_in) / 0.4)) if T_STRIP <= t < t_in + 0.45 else 0.0), 0))
    windows(o, [(0, T_GET), (t_in, DUR)])
glow(B_DW, [(0, 0.0), (T_DW[0], 0.0), (T_DW[0] + 0.2, 0.15), (T_GYP0, 0.15), (T_GYP0 + 0.3, 0.0)] + pulse(T_COUNT[6], 0.5, up=0.1, hold=0.15, down=0.25)
     + [(T_WORD["fire"] - 0.02, 0.0), (T_WORD["fire"] + 0.12, 0.9), (T_WORD["fire"] + 0.6, 0.9), (T_WORD["fire"] + 0.9, 0.0), (DUR, 0.0)])
HOTF = box("HotFace", 0.02, WX - 0.02, Y_DW1 + 0.0005, Y_DW1 + 0.0015, 0.05, HZ - 0.05, M_HOTF)
COOLF = box("CoolFace", 0.02, WX - 0.02, Y_DW0 - 0.0015, Y_DW0 - 0.0005, 0.05, HZ - 0.05, M_COOLF)
for o in (HOTF, COOLF): windows(o, [(T_FIRE0, T_FIRE1)])
glow(B_HOTF, [(0, 0.0), (T_FIRE0 + 0.2, 0.0), (T_STEAM, 3.0), (T_FIRE1 - 0.2, 3.0), (T_FIRE1, 0.0)])
glow(B_COOLF, [(0, 0.0), (T_COOL - 0.05, 0.0), (T_COOL + 0.2, 4.0), (T_FIRE1 - 0.2, 4.0), (T_FIRE1, 0.0)])
for nm in ("frame",): LAYER[nm] = FRAME
LAYER.update({"sheathing": SHEETS + [NAILS], "wrap": [WRAP], "siding": COURSES, "insulation": BATTS, "vapor": [FILM], "drywall": DWS})
# ================= (K) racking demo: a bare frame twin at x = -30 racks in the wind =================
KX = 200.0
box("KFloor", KX - 4, KX + 4, -3, 4, -0.02, 0.0, M_FLOORS); box("KBack", KX - 4, KX + 4, 2.5, 2.6, 0.0, 5.0, M_BACKD)
M_KSTUD, B_KSTUD = rot_mat("KStud", (0.78, 0.62, 0.40), RED, R0, grain_scale=9.0)
KP = box("KPlate", KX, KX + WX, 0, SD, 0, SW, M_KSTUD)
RACK = lambda t: 0.16 * ease((t - T_RACK0 - 0.05) / 0.45) * (1 - ease((t - T_RACK1 + 0.25) / 0.3))   # top shift, m
KTOP = box("KTop", 0, WX, 0, SD, HZ - 2 * SW, HZ, M_KSTUD); KTOP.location = (KX, 0, 0)
bake_loc(KTOP, lambda t: (KX + RACK(t), 0, 0))
glow(B_KSTUD, [(0, 0.0), (T_RACK0 + 0.2, 0.0), (T_RACK0 + 0.5, 0.6), (T_RACK1 - 0.1, 0.6), (T_RACK1, 0.0)])
for i, x in enumerate(STUDX):
    bm = bmesh.new(); add_box(bm, 0, SW, 0, SD, 0, HZ - 3 * SW); o = mesh_obj(f"KStud{i}", bm, M_KSTUD); o.location = (KX + x, 0, SW)
    bake_rot(o, lambda t: (0, math.atan2(RACK(t), HZ - 3 * SW), 0))
bm = bmesh.new()
for k, z in enumerate((0.6, 1.2, 1.8)):
    add_arrow(bm, (-0.62, z), (1, 0), 0.5, 0.16, y=-0.05)
KWIND = mesh_obj("KWind", bm, M_WINDG)
bake_loc(KWIND, lambda t: (KX + 0.12 * math.sin(t * 9.0) + 0.1 * RACK(t) / 0.16, 0, 0))
# ================= wind on the sheathed wall (real wall): arrows push, nothing moves =================
bm = bmesh.new()
for z in (0.6, 1.2, 1.8): add_arrow(bm, (-0.85, z), (1, 0), 0.6, 0.16, y=-0.10)
WWIND = mesh_obj("WallWind", bm, M_WINDG)
bake_loc(WWIND, lambda t: (0.12 * math.sin(t * 9.0), 0, 0)); windows(WWIND, [(T_WIND0 - 0.1, T_WIND1)])
for o in [KWIND]: windows(o, [(T_RACK0 - 0.1, T_RACK1)])
# ================= water + vapor beads =================
def wrap_path(x, wig=0.02):
    pts = [(x + wig * math.sin(z * 7.0), Y_WR - 0.004, z) for z in [HZ - 0.1 - 0.1 * i for i in range(int((HZ - 0.05) / 0.1))]]
    pts += [(x, Y_WR - 0.004, -0.04), (x, Y_SD0 - 0.03, -0.07), (x, Y_SD0 - 0.08, -0.22)]
    return Path(pts)
for j, x in enumerate((0.35, 0.9, 1.5)):
    beads(f"WrapRun{j}_", wrap_path(x), 7, 0.016, M_BLUEG, [(T_WATER0 + 0.2, T_WATER1 + 0.4)], speed=1.1 + 0.15 * j)
def face_path(x, y, z_hi):
    pts = [(x + 0.01 * math.sin(z * 9.0), y, z) for z in [z_hi - 0.08 * i for i in range(int((z_hi + 0.04) / 0.08))]]
    pts += [(x, y - 0.03, -0.08), (x, y - 0.06, -0.21)]
    return Path(pts)
for j, x in enumerate((0.25, 0.75, 1.3, 1.8)):
    beads(f"SidingRun{j}_", face_path(x, Y_SD0 - 0.008, HZ - 0.1), 6, 0.010, M_BLUEG, [(0, T_RAIN), (T_SHED - 0.2, T_INSIDE), (T_HAVE, DUR)], speed=1.2 + 0.1 * j)
# vapor through the wrap (edge-on section at x = 0): dots from inside the sheathing out through the wrap, outward
random.seed(21)
for j in range(14):
    x, z = random.uniform(0.04, 0.6), random.uniform(0.8, 1.5)
    pth = Path([(x, Y_WR - 0.001, z), (x + 0.01, Y_WR - 0.06, z + 0.04), (x + 0.02, Y_WR - 0.16, z + 0.12)])
    beads(f"VapOut{j}_", pth, 2, 0.006, M_VAPG, [(T_VAP0 + 0.1 + 0.05 * j, T_VAP1)], speed=0.09 + 0.01 * (j % 4))
# shower vapor into the open middle bay (batt 2 stepped out, no film): drifts from the shower to the sheathing back face
BAYX = (STUDX[2] + STUDX[3] + SW) / 2
for j in range(8):
    z = 0.9 + 0.12 * j; x0 = SHX0 + 0.3 + 0.05 * (j % 3)
    pth = Path([(x0, Y_DW1 + 0.5, 1.9), (x0 - 0.6, 0.55, z + 0.25), (BAYX + 0.25 * math.sin(j), 0.15, z + 0.1), (BAYX + 0.25 * math.sin(j), 0.004, z)])
    beads(f"Vapor{j}_", pth, 3, 0.005, M_VAPG, [(T_MOIST - 0.1, T_TURN + 0.3)], speed=0.55 + 0.04 * j)
for j in range(4):
    x = BAYX - 0.12 + 0.08 * j
    beads(f"Condense{j}_", face_path(x, 0.004, 1.7 - 0.15 * j), 4, 0.007, M_BLUEG, [(T_TURN + 0.1, T_LAST - 0.3)], speed=0.35 + 0.05 * j)
# hook: the water that got behind the siding (siding partly see-through via the hook cut-in) on the wrap
for j, x in enumerate((0.45, 1.25)):
    beads(f"HookRun{j}_", wrap_path(x, 0.015), 6, 0.016, M_BLUEG, [(at("rain") - 0.1, T_GET)], speed=1.0 + 0.2 * j)
# heat beads slowing inside the fiber macro (station M)
MX = 240.0
# ================= (M) fiber macro at x = 40: glass fibers + trapped air pockets + slow heat =================
box("MFloor", MX - 3, MX + 3, -3, 3, -0.62, -0.60, M_FLOORS); box("MBack", MX - 3, MX + 3, 1.2, 1.3, -0.6, 3.0, M_BACKD)
bm = bmesh.new(); random.seed(7)
for k in range(700):
    p0 = Vector((MX + random.uniform(-0.45, 0.45), random.uniform(-0.25, 0.25), random.uniform(-0.45, 0.45)))
    d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.4, 0.4))).normalized() * random.uniform(0.25, 0.6)
    add_seg(bm, p0 - d / 2, p0 + d / 2, 0.0016, seg=5)
FIB = mesh_obj("Fibers", bm, M_FIBER)
bm = bmesh.new()
for k in range(70):
    c = Vector((MX + random.uniform(-0.4, 0.4), random.uniform(-0.2, 0.2), random.uniform(-0.4, 0.4)))
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.012, 0.028), matrix=Matrix.Translation(c))
AIR = mesh_obj("AirPockets", bm, M_AIRG)
glow(B_AIRG, [(0, 0.0), (at("trapped") - 0.05, 0.0), (at("trapped") + 0.2, 0.9), (T_FIB1 - 0.2, 0.9), (T_FIB1, 0.0)])
for j, z in enumerate((-0.25, 0.0, 0.25)):
    pth = Path([(MX - 1.2, -0.05, z), (MX - 0.5, -0.05, z + 0.02), (MX + 0.5, -0.05, z - 0.02), (MX + 1.2, -0.05, z)])
    def heat_scale(t, i, j=j): return 1.0
    me = sphere_mesh(f"Heat{j}", 0.022); me.materials.append(M_HEATG)
    for i in range(4):
        o = obj_from(f"Heat{j}_{i}", me)
        def fn(t, i=i, pth=pth):
            u = max(0.0, t - T_SLOW + 0.3 + 0.35 * i)
            s = min(0.7, 1.6 * u) + max(0.0, 0.10 * (u - 0.7 / 1.6))       # fast in the air outside, crawling inside the fibers
            return tuple(pth.at(s))
        bake_loc(o, fn); windows(o, [(T_SLOW - 0.2, T_FIB1)])
        bake_scale(o, lambda t, i=i: (max(0.35, 1.0 - 0.25 * max(0.0, t - T_SLOW - 0.4 - 0.2 * i)),) * 3)
# ================= (G) gypsum macro at x = 60: a drywall chunk, paper faces + core + glowing water crystals =================
GX = 280.0
box("GFloor", GX - 3, GX + 3, -3, 3, -0.02, 0.0, M_FLOORS); box("GBack", GX - 3, GX + 3, 1.2, 1.3, 0.0, 3.0, M_BACKD)
GT = 0.127 * 2                                      # chunk shown 2x thick (illustrative)
box("GPaperA", GX - 0.6, GX + 0.6, -GT / 2 - 0.006, -GT / 2, 0.2, 1.2, M_DW)
box("GPaperB", GX - 0.6, GX + 0.6, GT / 2, GT / 2 + 0.006, 0.2, 1.2, M_DW)
box("GCore", GX - 0.6, GX + 0.6, -GT / 2, GT / 2, 0.2, 1.2, M_DWCORE)
bm = bmesh.new(); random.seed(3)
for k in range(150):
    p0 = Vector((GX - 0.6 - 0.002, random.uniform(-GT / 2 + 0.01, GT / 2 - 0.01), random.uniform(0.23, 1.17)))
    d = Vector((0, random.uniform(-1, 1), random.uniform(-1, 1))).normalized() * random.uniform(0.02, 0.06)
    add_seg(bm, p0 - d / 2, p0 + d / 2, 0.003, seg=4)
CRYS = mesh_obj("Crystals", bm, M_CRYS)
glow(B_CRYS, [(0, 0.0), (at("water", T_GYP0) - 0.05, 0.0), (at("water", T_GYP0) + 0.2, 5.0), (T_GYP1 - 0.1, 5.0), (T_GYP1, 0.0)])
glow(B_DWCORE, [(0, 0.0), (at("fifth") - 0.05, 0.0), (at("fifth") + 0.15, 0.35), (at("water", T_GYP0), 0.1), (T_GYP1, 0.0), (DUR, 0.0)])
# ================= fire (room side) + steam off the drywall =================
FL = []
random.seed(11)
for k in range(9):
    x = 0.15 + 0.22 * k; h = random.uniform(0.35, 0.7)
    bm = bmesh.new(); add_cyl(bm, 0.09, h, "Z", (0, 0, h / 2), seg=10, r2=0.0); add_cyl(bm, 0.045, h * 0.6, "Z", (0, 0, h * 0.3), seg=8, r2=0.0, mi=1)
    o = mesh_obj(f"Flame{k}", bm, [M_FLAME, M_FLAME2]); o.location = (x, Y_DW1 + 0.25, 0.02)
    ph = random.uniform(0, 6)
    bake_scale(o, lambda t, ph=ph: (1.0, 1.0, (0.75 + 0.25 * math.sin(t * 17 + ph) + 0.1 * math.sin(t * 31 + ph)) * ease((t - T_FIRE0) / 0.4)))
    windows(o, [(T_FIRE0, T_FIRE1)]); FL.append(o)
glow(B_FLAME, [(0, 0.0), (T_FIRE0, 0.0), (T_FIRE0 + 0.2, 14.0), (T_FIRE1 - 0.2, 14.0), (T_FIRE1, 0.0)])
glow(B_FLAME2, [(0, 0.0), (T_FIRE0, 0.0), (T_FIRE0 + 0.2, 22.0), (T_FIRE1 - 0.2, 22.0), (T_FIRE1, 0.0)])
SPARK_E = box("SparkEmitter", 0.1, WX - 0.1, Y_DW1 + 0.15, Y_DW1 + 0.35, 0.3, 0.31, M_HIDE)
pm = fx.particles(SPARK_E, "sparks", F(T_FIRE0), F(T_FIRE1), count=500); particle_mat(pm, M_FLAME2, 0.004, 1.2, 18, -0.3); EMITTERS.append(SPARK_E)
bm = bmesh.new(); v = [bm.verts.new(p) for p in ((0.1, Y_DW1 + 0.004, 2.2), (WX - 0.1, Y_DW1 + 0.004, 2.2), (WX - 0.1, Y_DW1 + 0.004, 0.6), (0.1, Y_DW1 + 0.004, 0.6))]
bm.faces.new(v); STEAM_E = mesh_obj("SteamEmitter", bm, M_HIDE)          # normal +y (into the room)
pm = fx.particles(STEAM_E, "dust", F(T_STEAM), F(T_FIRE1), count=900); particle_mat(pm, M_VAPG, 0.010, 0.25, 30, -0.15); EMITTERS.append(STEAM_E)
# shower steam (room)
bm = bmesh.new(); v = [bm.verts.new(p) for p in ((SHX0 + 0.1, Y_DW1 + 0.15, 1.7), (SHX1 - 0.1, Y_DW1 + 0.15, 1.7), (SHX1 - 0.1, Y_DW1 + 0.75, 1.7), (SHX0 + 0.1, Y_DW1 + 0.75, 1.7))]
bm.faces.new(v); SHW_E = mesh_obj("ShowerSteamEmitter", bm, M_HIDE)     # normal +z
pm = fx.particles(SHW_E, "dust", F(T_MOIST - 0.6), F(T_TURN), count=700); particle_mat(pm, M_VAPG, 0.012, 0.15, 45, -0.05); EMITTERS.append(SHW_E)
# rain (hook, water beat, siding sheds, CTA)
for j, (a, b) in enumerate([(0.0, T_GET), (T_WATER0 - 0.4, T_WATER1), (T_SHED - 0.5, T_INSIDE), (T_HAVE - 0.5, DUR)]):
    e = box(f"RainEmitter{j}", -2.5, 6.0, -4.0, -0.2, HZ + 3.0, HZ + 3.01, M_HIDE)
    pm = fx.particles(e, "rain", max(1, F(a)), F(b), count=1600)
    particle_mat(pm, M_WATER, 0.006, -1.5, 25, 1.0); EMITTERS.append(e); windows(e, [(a, b)])
# rotten chips fall off the bottom plate (rigid body)
CHIPS = []
T_CHIP = T_ROT2 + 0.15
random.seed(5)
for j in range(10):
    bm = bmesh.new(); add_box(bm, -0.012, 0.012, -0.008, 0.008, -0.006, 0.006); o = mesh_obj(f"RotChip{j}", bm, M_CHIP)
    o.location = (BAYX + random.uniform(-0.15, 0.15), random.uniform(0.01, 0.07), SW + 0.01 + random.uniform(0, 0.01))
    o.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3)); CHIPS.append(o)
CHIPCOLL = box("ChipCollider", -0.2, WX + 0.2, -0.3, 1.5, -0.05, 0.0, M_HIDE)
fx.rigid(CHIPS, passive=[CHIPCOLL, PLATE], mass=0.01, friction=0.5, bounce=0.1)
CHIPCOLL.hide_render = True
for j, o in enumerate(CHIPS):
    windows(o, [(T_CHIP, T_LAST - 0.1)])
    try:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=1)
        o.rigid_body.keyframe_insert("kinematic", frame=F(T_CHIP + 0.08 * j) - 1)
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(T_CHIP + 0.08 * j))
    except Exception as e: print("[fx] chip kinematic", e)
# the plate is displaced for the chips: give it a gentle push so they slide off toward the room
# ================= world + lights =================
fx.hdri("forest", strength=0.55, rotation_deg=120.0, show_background=True)
SUN_D = bpy.data.lights.new("Sun", "SUN"); SUN_D.energy = 1.4; SUN_D.color = (1.0, 0.95, 0.90); SUN_D.angle = math.radians(6)
SUN = bpy.data.objects.new("Sun", SUN_D); scene.collection.objects.link(SUN); SUN.rotation_euler = (math.radians(55), 0, math.radians(-35))
light_keys(SUN_D, [(0, 0.8), (T_RAIN, 0.8), (T_GET, 1.4), (T_SHED - 0.5, 1.4), (T_SHED, 0.8), (T_INSIDE, 1.4), (T_HAVE - 0.3, 1.4), (T_HAVE, 0.8), (DUR, 0.8)])
area("ExtKey", (-2.0, -2.5, 2.6), 2.0, 70, (1.0, 0.97, 0.92), target=(0.8, 0.0, 1.0))
area("ExtFill", (3.0, -2.0, 1.2), 2.0, 25, (0.85, 0.92, 1.0), target=(0.8, 0.0, 1.0))
area("EdgeFill", (-0.9, -0.3, 1.4), 0.6, 10, (1.0, 0.96, 0.9), target=(0.0, 0.0, 1.1))
_, ROOM_D = area("RoomKey", (1.6, 2.6, 2.3), 2.0, 120, WARMW, target=(1.0, 0.0, 1.0))
area("RoomFill", (3.5, 1.6, 2.2), 1.5, 50, (1.0, 0.93, 0.85), target=(2.0, 0.0, 1.0))
_, FIRE_D = point("FireLight", (1.0, Y_DW1 + 0.5, 0.5), 0.0, (1.0, 0.45, 0.12), radius=0.4)
light_keys(FIRE_D, [(0, 0.0), (T_FIRE0, 0.0)] + [(T_FIRE0 + 0.2 + 0.1 * k, 180 + 60 * math.sin(k * 2.3)) for k in range(int((T_FIRE1 - T_FIRE0 - 0.4) / 0.1))] + [(T_FIRE1, 0.0)])
area("KKey", (KX - 1.6, -2.4, 2.6), 1.6, 70, (1.0, 0.96, 0.9), target=(KX + 1.0, 0, 1.2))
area("KRim", (KX + 3.0, 1.5, 2.2), 1.2, 40, (0.6, 0.8, 1.0), target=(KX + 1.0, 0, 1.2))
area("MKey", (MX - 1.4, -1.6, 1.2), 1.2, 45, (1.0, 0.95, 0.92), target=(MX, 0, 0))
area("MRim", (MX + 1.6, 1.0, 0.8), 1.0, 30, (0.6, 0.8, 1.0), target=(MX, 0, 0))
area("GKey", (GX - 2.0, -1.4, 1.8), 1.2, 45, (1.0, 0.95, 0.92), target=(GX - 0.6, 0, 0.7))
area("GRim", (GX - 1.2, 1.4, 1.4), 1.0, 25, (0.6, 0.8, 1.0), target=(GX - 0.6, 0, 0.7))
fx.glare(threshold=1.0, strength=0.35, size=7)
# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.01; cam_d.clip_end = 600
T_WATER_END = T_WATER1
SHOTS = [
    (0.0, (1.15, -2.3, 1.35), (1.0, 0.0, 1.2), 30),                                          # hook: siding in the rain
    (T_RAIN - 0.01, (1.05, -1.9, 1.3), (1.0, 0.0, 1.15), 30),
    (T_RAIN, (-1.25, -1.75, 1.45), (0.9, 0.0, 1.05), 30, "cut"),                             # behind the (ghost) siding: water on the wrap
    (T_GET - 0.01, (-1.7, -1.55, 1.6), (0.9, 0.0, 1.05), 28),
    (T_GET, (1.05, 1.55, 1.05), (1.0, 0.0, 0.75), 30, "cut"),                                # inside: wet sheathing, rot from the bottom
    (T_STRIP - 0.01, (1.0, 1.15, 0.55), (1.0, 0.0, 0.35), 30),
    (T_STRIP, (-1.6, -3.1, 1.9), (1.0, 0.0, 1.15), 30, "cut"),                               # the frame goes up
    (T_16 - 0.01, (-1.3, -2.9, 1.8), (1.0, 0.0, 1.2), 30),
    (T_16, (0.62, -1.05, 1.3), (0.62, 0.0, 1.25), 34, "cut"),                                # 16 in on center
    (T_SH[0] - 0.01, (0.62, -0.95, 1.28), (0.62, 0.0, 1.25), 34),
    (T_SH[0], (-1.2, -2.9, 1.6), (1.0, 0.0, 1.2), 30, "cut"),                                # OSB slides on
    (T_RACK0 - 0.01, (-1.0, -2.7, 1.55), (1.0, 0.0, 1.2), 30),
    (T_RACK0, (KX + 0.75, -4.6, 1.3), (KX + 0.75, 0.0, 1.2), 30, "cut"),                       # bare frame racks
    (T_RACK1 - 0.01, (KX + 0.75, -4.4, 1.3), (KX + 0.75, 0.0, 1.2), 30),
    (T_RACK1, (-1.5, -2.8, 1.4), (0.8, 0.0, 1.2), 30, "cut"),                                # sheathed wall: arrows, nothing moves
    (T_WIND1 - 0.01, (-1.4, -2.7, 1.4), (0.8, 0.0, 1.2), 30),
    (T_WIND1, (1.0, -2.9, 1.3), (1.0, 0.0, 1.2), 28, "cut"),                                 # wrap unrolls
    (T_WATER0 - 0.01, (1.0, -2.6, 1.3), (1.0, 0.0, 1.2), 28),
    (T_WATER0, (-0.45, -1.35, 1.25), (0.8, -0.01, 0.85), 30, "cut"),                         # water past the ghost siding, down the wrap
    (T_WATER_END - 0.01, (-0.3, -0.95, 0.35), (0.8, -0.01, 0.08), 30),
    (T_WATER_END, (-0.42, -0.55, 1.25), (0.18, -0.02, 1.12), 36, "cut"),                      # edge-on section: vapor out through the wrap
    (T_VAP1 - 0.01, (-0.36, -0.48, 1.22), (0.18, -0.02, 1.12), 38),
    (T_VAP1, (-0.6, -2.6, 1.2), (1.0, 0.0, 1.1), 30, "cut"),                                 # siding courses go up, rain sheds
    (T_INSIDE - 0.01, (-0.4, -2.5, 1.25), (1.0, 0.0, 1.1), 30),
    (T_INSIDE, (1.0, 2.4, 1.3), (1.0, 0.0, 1.15), 30, "cut"),                                # inside: batts slide in
    (T_FIB0 - 0.01, (1.0, 2.2, 1.3), (1.0, 0.0, 1.15), 30),
    (T_FIB0, (MX - 0.25, -1.45, 0.12), (MX, 0.0, 0.0), 40, "cut"),                           # fiber macro
    (T_FIB1 - 0.01, (MX - 0.1, -1.1, 0.08), (MX, 0.0, 0.0), 42),
    (T_FIB1, (0.9, 1.8, 1.2), (1.0, 0.0, 1.1), 30, "cut"),                                   # vapor retarder film unrolls
    (T_NOVR - 0.01, (0.95, 1.7, 1.2), (1.0, 0.0, 1.1), 30),
    (T_NOVR, (3.7, 2.9, 1.6), (2.0, 0.0, 1.15), 24, "cut"),                                 # film gone, shower vapor drifts in
    (T_COLD - 0.01, (3.5, 2.6, 1.5), (1.9, 0.0, 1.1), 24),
    (T_COLD, (BAYX + 0.35, 0.65, 1.05), (BAYX, 0.0, 0.9), 35, "cut"),                        # cold sheathing, condensation
    (T_THATS - 0.01, (BAYX + 0.32, 0.58, 0.8), (BAYX, 0.0, 0.6), 35),
    (T_THATS, (BAYX + 0.22, 0.80, 0.80), (BAYX, 0.0, 0.38), 32, "cut"),                      # rot + chips at the plate
    (T_LAST - 0.01, (BAYX + 0.20, 0.72, 0.72), (BAYX, 0.0, 0.34), 32),
    (T_LAST, (1.0, 2.4, 1.3), (1.0, 0.0, 1.15), 30, "cut"),                                  # drywall goes up
    (T_GYP0 - 0.01, (1.0, 2.25, 1.3), (1.0, 0.0, 1.15), 30),
    (T_GYP0, (GX - 1.15, -0.62, 0.95), (GX - 0.6, 0.0, 0.7), 45, "cut"),                     # gypsum macro: water in the crystals
    (T_FIRE0 - 0.01, (GX - 1.0, -0.45, 0.85), (GX - 0.6, 0.0, 0.7), 48),
    (T_FIRE0, (-0.2, 1.65, 1.2), (0.9, 0.1, 0.9), 28, "cut"),                                # fire on the room side, steam off the face
    (T_COOL - 0.01, (-0.1, 1.5, 1.15), (0.9, 0.1, 0.9), 28),
    (T_COOL, (-0.45, 0.22, 1.0), (0.0, 0.07, 0.95), 40, "cut"),                              # section: hot face vs cool stud side
    (T_EXP0 - 0.01, (-0.42, 0.2, 0.98), (0.0, 0.07, 0.95), 40),
    (T_EXP0, (-2.4, -0.9, 1.55), (0.6, -0.05, 1.1), 28, "cut"),                              # exploded payoff
    (T_HAVE - 0.01, (-2.5, -0.3, 1.7), (0.6, -0.05, 1.1), 28),
    (T_HAVE, (-2.5, -6.0, 2.2), (2.6, 0.0, 1.3), 28, "cut"),                                 # CTA: the house in the rain, pull back
    (DUR, (-3.6, -8.6, 2.8), (2.6, 0.0, 1.3), 28),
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
bake_scalar(cam_d, "dof.aperture_fstop", [(max(8.0, min(16.0, 6.0 * (cl - ct).length)) if (cl - ct).length < 1.2 else max(4.0, min(16.0, 2.2 * (cl - ct).length))) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False; o_.visible_transmission = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in (CHIPCOLL,): o_.hide_render = True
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
else: fx.bake_rigid(max(1, F(T_CHIP) - 3), min(FRAMES, F(T_LAST) + 2))
print("[fx] fluid not used: water only runs as thin films/beads down the wrap, the siding and the sheathing; rain particles + bead paths show it, see run-log")
# ================= export =================
def L(off, x, y, z): return lambda t: (x, y + EX(off)(t), z)
AP = {"siding": L(-0.46, 1.55, Y_SD0 - 0.004, 1.75), "wrap": L(-0.30, 0.55, Y_WR - 0.002, 1.55), "sheathing": L(-0.16, 1.6, Y_SH0 - 0.002, 0.9),
      "stud": L(0.0, STUDX[1] + SW / 2, -0.005, 1.7), "plate": L(0.0, 1.0, -0.002, 0.03), "topplate": L(0.0, 1.0, -0.002, HZ - 0.04),
      "insulation": L(0.07, (STUDX[3] + STUDX[4] + SW) / 2, SD + 0.002, 1.2), "film": L(0.20, 0.6, Y_VR + 0.002, 1.5), "drywall": L(0.36, 1.5, Y_DW1 + 0.002, 1.6),
      "dim": (STUDX[1] + OC / 2 + SW / 2, -0.03, 1.25), "nails": L(-0.16, STUDX[2] + SW / 2, Y_SH0 - 0.003, 1.36),
      "rack": lambda t: (KX + WX / 2 + RACK(t), 0.0, HZ), "kframe": (KX + 0.2, 0.0, 1.2), "wallwind": (0.2, -0.05, 1.8),
      "wrapedge": (0.0, Y_WR, 1.25), "osbedge": (0.0, -0.005, 0.85), "studedge": (0.0, SD / 2, 0.6),
      "shower": (SHX0 + 0.5, Y_DW1 + 0.4, 1.7), "bay": (BAYX, 0.004, 1.1), "cold": (BAYX - 0.05, 0.003, 0.95), "drops": (BAYX, 0.004, 0.55),
      "rot": (BAYX, 0.003, 0.25), "fiber": (MX + 0.15, -0.2, 0.2), "air": (MX - 0.1, -0.2, -0.1), "heat": (MX - 0.22, -0.05, 0.25),
      "crystals": (GX - 0.6, 0.0, 0.8), "core": (GX - 0.6, 0.0, 0.45), "flames": (1.0, Y_DW1 + 0.25, 0.5),
      "hot": (0.0, Y_DW1, 0.98), "cool": (0.0, Y_DW0 - 0.002, 1.02), "house": (2.6, 0.0, 1.5), "wallsec": (1.0, -0.03, 1.3)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "plate": round(T_PLATE, 3), "studs": [round(t, 3) for t in T_STUD], "top": round(T_TOP, 3),
          "sheets": [round(t, 3) for t in T_SH], "nails": round(T_NAIL, 3), "rack": [round(T_RACK0, 3), round(T_RACK1, 3)], "wind": [round(T_WIND0, 3), round(T_WIND1, 3)],
          "wrap": [round(T_WR0, 3), round(T_WR1, 3)], "water": [round(T_WATER0, 3), round(T_WATER1, 3)], "vapor": [round(T_VAP0, 3), round(T_VAP1, 3)],
          "courses": [round(t, 3) for t in T_SDC], "batts": [round(t, 3) for t in T_INS], "film": [round(T_VR0, 3), round(T_VR1, 3)],
          "novr": round(T_NOVR, 3), "moist": round(T_MOIST, 3), "condense": round(T_TURN, 3), "chips": round(T_CHIP, 3),
          "drywall": [round(t, 3) for t in T_DW], "fire": [round(T_FIRE0, 3), round(T_FIRE1, 3)], "steam": round(T_STEAM, 3),
          "explode": round(T_EXP0, 3), "count": [round(t, 3) for t in T_COUNT], "words": {k: round(v, 3) for k, v in T_WORD.items()}}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # Rizky 5 Dec 2026 retrofit (pbr textures, sun, shake)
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
