# How the Inca built bridges out of grass (3d-121 inca-rope-bridge-3d): "In Peru, people still cross a river gorge on a bridge made of grass."
# Sets (1 unit = 1 cm, illustrative, NOT to scale, no people, no animals, no brands, no text in 3D):
#   GORGE  (x = -9000..9000) river gorge, stone bases, 6 grass cables (4 floor + 2 handrails, each split in halves so it can break),
#          side weaving cords, deck cords, four villages, distant snow peaks. Cut-and-drop + 2021 collapse states.
#   ROAD   (x = 200000) mountains with Inca road lines; gold bridges pop on ("hundreds").
#   ARCH   (x = 30000) what-if: stone arch needs centering that has nothing to stand on -> stones fall (rigid); a rope just hangs.
#   STUDIO (x = 50000) ichu clump -> bundle pounded with a stone (dust) -> a two-strand cord grows longer than 200 ft (70 m).
#   EXPLODE(x = 70000) 7 cords -> rope (helix) -> 3 ropes braided into a cable -> six cables.
#   STRENGTH (x = 90000) one blade snaps; fibre end face lights up; cable holds a hanging stone block (~4,000 lb, Ochsendorf test).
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
CL = coll("IncaRopeBridge")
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
# ================= inca-rope-bridge-3d =================
# =====================================================================================================
EXT = fx.extensions()
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
random.seed(27)
WHITE = (1.0, 1.0, 1.0)
EMITTERS = []
AX, PX, SX, EX, EX2 = 30000.0, 200000.0, 50000.0, 70000.0, 90000.0
from mathutils import noise as MN
def sm(p): p = max(0.0, min(1.0, p)); return p * p * (3 - 2 * p)
def lerpv(a, b, u): return [Vector(p).lerp(Vector(q), u) for p, q in zip(a, b)]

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
def rope_mat(name, c1, c2, emit_rgb=GOLD):
    """straw rope: fibre streaks along X + diagonal twist bands; Age value (0 fresh .. 1 old grey) + emission (Glow) keyed."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (0.08, 1.2, 1.2)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4.0; nz.inputs["Detail"].default_value = 10.0; L.new(mp.outputs[0], nz.inputs["Vector"])
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "DIAGONAL"; wv.inputs["Scale"].default_value = 0.35
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    f = MATH(nt, "MULTIPLY", MATH(nt, "ADD", nz.outputs["Fac"], MATH(nt, "MULTIPLY", wv.outputs["Fac"], 0.5)), 0.66)
    fresh = mix_rgb(nt, f, c1, c2)
    age = N.new("ShaderNodeValue"); age.name = "Age"; age.outputs[0].default_value = 0.0
    oldc = mix_rgb(nt, f, (0.20, 0.18, 0.15), (0.32, 0.29, 0.24))
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(age.outputs[0], mx.inputs["Factor"]); L.new(fresh, mx.inputs["A"]); L.new(oldc, mx.inputs["B"])
    L.new(mx.outputs["Result"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; L.new(MATH(nt, "ADD", nz.outputs["Fac"], wv.outputs["Fac"]), bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); b.inputs["Emission Strength"].default_value = 0.0
    try: b.inputs["Sheen Weight"].default_value = 0.3
    except Exception: pass
    return m, b, age.outputs[0]
def slope_mat(name, rock, grass):
    """index 0 rock / index 1 grass is chosen per face; this one is the grass with a dry-gold mix."""
    return noise_mat(name, rock, grass, 0.004, rough=0.9, bump=0.3)
M_ROCK, _ = noise_mat("RockCliff", (0.34, 0.31, 0.27), (0.22, 0.20, 0.18), 0.006, rough=0.9, bump=0.7)
M_GRASS, _ = noise_mat("PunaGrass", (0.56, 0.47, 0.22), (0.40, 0.42, 0.18), 0.002, rough=0.95, bump=0.2)
M_STONE, _ = noise_mat("StoneBase", (0.45, 0.42, 0.37), (0.30, 0.28, 0.25), 0.05, rough=0.85, bump=0.6)
M_ADOBE, _ = noise_mat("Adobe", (0.62, 0.45, 0.32), (0.52, 0.37, 0.26), 0.03, rough=0.9, bump=0.2)
M_THATCH, _ = noise_mat("Thatch", (0.55, 0.46, 0.25), (0.42, 0.34, 0.18), 0.08, rough=0.95, bump=0.4)
M_DARK, _ = mat("Dark", (0.03, 0.025, 0.02), rough=0.9)
M_ROPE, B_ROPE, AGE_ROPE = rope_mat("GrassRope", (0.66, 0.54, 0.28), (0.50, 0.40, 0.20))
M_ROPE2, B_ROPE2, _ = rope_mat("GrassRopeStudio", (0.70, 0.58, 0.30), (0.52, 0.42, 0.21))
M_ROPE3, B_ROPE3, _ = rope_mat("GrassRopeStudioB", (0.60, 0.50, 0.26), (0.46, 0.37, 0.19))
M_BLADE, B_BLADE = noise_mat("IchuBlade", (0.62, 0.56, 0.26), (0.46, 0.50, 0.22), 0.2, rough=0.7)
M_SOIL, _ = noise_mat("Soil", (0.24, 0.17, 0.11), (0.18, 0.13, 0.09), 0.05, rough=0.95, bump=0.4)
M_PSTONE, _ = noise_mat("PoundStone", (0.20, 0.19, 0.17), (0.12, 0.11, 0.10), 0.08, rough=0.8, bump=0.8)
M_TABLE, _ = noise_mat("StudioTable", (0.16, 0.13, 0.10), (0.11, 0.09, 0.07), 0.02, rough=0.7, bump=0.2)
M_BACK, _ = mat("StudioBack", (0.012, 0.012, 0.014), rough=0.9)
M_WATER, SV_WATER = flow_water("RiverWater", (0.04, 0.09, 0.08), (0.85, 0.95, 1.0), 0.6, "Y", speed=120.0)
M_GOLDE, B_GOLDE = emit_mat("GoldGlow", GOLD, 6.0)
M_CYANE, _ = emit_mat("CyanGlow", CYAN, 6.0)
M_REDE, _ = emit_mat("RedGlow", RED, 6.0)
M_WHITEE, _ = emit_mat("WhiteGlow", WHITE, 3.0)
M_REDG, MX_REDG = ghost("GhostRed", RED, 0.35, 2.5)
M_SPLASH, _ = emit_mat("Splash", (0.9, 0.97, 1.0), 2.0)
M_WOOD, _ = noise_mat("CenteringWood", (0.36, 0.24, 0.14), (0.28, 0.18, 0.10), 0.06, rough=0.8)

def ring_bm(cx, cy, cz, R, r, zs=0.45, segU=36, segV=10):
    bm = bmesh.new()
    rings = [[bm.verts.new((cx + (R + r * math.cos(2 * math.pi * k / segV)) * math.cos(2 * math.pi * i / segU),
                            cy + (R + r * math.cos(2 * math.pi * k / segV)) * math.sin(2 * math.pi * i / segU),
                            cz + zs * r * math.sin(2 * math.pi * k / segV))) for k in range(segV)] for i in range(segU)]
    for i in range(segU):
        a, b = rings[i], rings[(i + 1) % segU]
        for k in range(segV): bm.faces.new([a[k], a[(k + 1) % segV], b[(k + 1) % segV], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
# ---------- curve helpers (cables are POLY curves with a bevel; points baked per frame) ----------
def curve_obj(name, pts, r, m_, res=3):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (q[0], q[1], q[2], 1.0)
    o = bpy.data.objects.new(name, cu); CL.objects.link(o); cu.materials.append(m_); return o
def bake_curve(o, fn, frames=None):
    """fn(t) -> list of points; baked as linear keys on every frame of `frames` (default all)."""
    cu = o.data; sp = cu.splines[0]; n = len(sp.points)
    frs = frames if frames is not None else list(range(1, FRAMES + 1))
    vals = [fn(TS[f - 1]) for f in frs]
    for i in range(n):
        path = f"splines[0].points[{i}].co"
        for ax in range(3):
            cu.keyframe_insert(path, index=ax, frame=frs[0])
            ad = cu.animation_data; act = ad.action
            try: fcs = act.fcurves
            except AttributeError:
                from bpy_extras import anim_utils
                fcs = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves
            fc = fcs.find(path, index=ax); fc.keyframe_points.clear(); fc.keyframe_points.add(len(frs))
            co = []
            for f, v in zip(frs, vals): co += [f, v[i][ax]]
            fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(frs)); fc.update()
def cvis(o, wins):
    windows(o, wins)
def helix(x0, x1, r, pitch, phase, n=None, cy=0.0, cz=0.0):
    n = n or max(16, int((x1 - x0) / pitch * 24))
    return [(x0 + (x1 - x0) * k / n, cy + r * math.cos(phase + 2 * math.pi * (x0 + (x1 - x0) * k / n - x0) / pitch),
             cz + r * math.sin(phase + 2 * math.pi * (x0 + (x1 - x0) * k / n - x0) / pitch)) for k in range(n + 1)]
def keyed(sock_owner, attr, keys):
    for t, v in keys:
        setattr(sock_owner, attr, v); sock_owner.keyframe_insert(attr, frame=F(t))

# =====================================================================================================
# GORGE (x = -9000..9000, y = -7000..14000): Apurimac-style river gorge, bridge at y = 0
# =====================================================================================================
ZR = -2580.0                                     # river surface
def xc(y): return 260.0 * math.sin(y / 2600.0) - 260.0 * math.sin(0.0)
def hfun(x, y):
    d = abs(x - xc(y))
    n1 = MN.noise(Vector((x / 2600.0, y / 2600.0, 0.3))); n2 = MN.noise(Vector((x / 700.0, y / 700.0, 1.7)))
    if d < 520: return ZR - 60 + 30 * n2
    if d < 1500:
        u = (d - 520) / 980.0
        return ZR + (0.0 - ZR) * (u ** 0.55) + 120 * n2 * (1 - u) + 60 * n2
    far = d - 1500
    return far * 0.10 + 900 * max(0.0, far / 7000.0) ** 1.6 * 4 + 260 * n1 + 25 * n2 + (0 if far > 40 else 0)
def terrain(name_rock, name_grass, x0, x1, y0, y1):
    xs = sorted(set([x0 + (x1 - x0) * i / 90 for i in range(91)] + [s * (480 + 22 * k) for s in (-1, 1) for k in range(60)] + [xc(0) + s * 1500 for s in (-1, 1)]))
    ys = [y0 + (y1 - y0) * j / 110 for j in range(111)]
    bm = bmesh.new()
    V = [[bm.verts.new((x, y, hfun(x, y))) for x in xs] for y in ys]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    bm.normal_update()
    for f in bm.faces: f.material_index = 1 if f.normal.z > 0.80 and f.calc_center_median().z > -400 else 0
    for f in bm.faces: f.smooth = True
    o = mesh_obj(name_rock, bm, [M_ROCK, M_GRASS]); return o
TERR = terrain("Gorge", "GorgeGrass", -9000, 9000, -7000, 14000)
GRASSBED = []
for s in (-1, 1):   # flat beds on the plateaus for the tuft scatter (just above the terrain, invisible)
    bm = bmesh.new()
    xs = [s * (1650 + 120 * i) for i in range(40)]; ys = [-6000 + 200 * j for j in range(95)]
    V = [[bm.verts.new((x, y, hfun(x, y) + 2)) for x in xs] for y in ys]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            a, b_, c_, d_ = V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]
            bm.faces.new((a, b_, c_, d_) if s > 0 else (a, d_, c_, b_))
    g = mesh_obj(f"GrassBed{s}", bm, M_GRASS); g.hide_render = True; GRASSBED.append(g)
# ichu tuft instance for the scatter (thin blades)
def tuft_bm(n=26, h=55.0, spread=14.0, seed=0):
    rnd = random.Random(seed); bm = bmesh.new()
    for k in range(n):
        a = rnd.uniform(0, 2 * math.pi); lean = rnd.uniform(0.15, 0.55); hh = h * rnd.uniform(0.7, 1.15); w = 0.9
        base = Vector((math.cos(a) * rnd.uniform(0, 3), math.sin(a) * rnd.uniform(0, 3), 0))
        prev = None
        for s in range(5):
            u = s / 4; p = base + Vector((math.cos(a) * spread * lean * u * u * 2, math.sin(a) * spread * lean * u * u * 2, hh * u))
            ww = w * (1 - 0.85 * u); side = Vector((-math.sin(a), math.cos(a), 0)) * ww
            v1 = bm.verts.new(p - side); v2 = bm.verts.new(p + side)
            if prev: bm.faces.new((prev[0], prev[1], v2, v1))
            prev = (v1, v2)
    return bm
TUFT = mesh_obj("IchuTuft", tuft_bm(seed=3), M_BLADE); TUFT.location = (0, -90000, 0)
for g in GRASSBED: fx.scatter(g, TUFT, density=0.0000045, scale_min=0.7, scale_max=1.6, seed=7)
# river
bm = bmesh.new()
ys = [-7000 + 200 * j for j in range(106)]
V = [(bm.verts.new((xc(y) - 560, y, ZR)), bm.verts.new((xc(y) + 560, y, ZR))) for y in ys]
for a, b_ in zip(V, V[1:]): bm.faces.new((a[0], a[1], b_[1], b_[0]))
RIVER = mesh_obj("River", bm, M_WATER)
bm = bmesh.new()
for k in range(60):   # white water rocks in the river
    y = random.uniform(-6500, 13000); x = xc(y) + random.uniform(-430, 430)
    rb = bmesh.new(); bmesh.ops.create_icosphere(rb, subdivisions=2, radius=1.0)
    s_ = random.uniform(40, 120)
    for v in rb.verts: v.co = Vector((x + v.co.x * s_ * 1.3, y + v.co.y * s_, ZR - 20 + v.co.z * s_ * 0.6 + MN.noise(v.co * 3) * 10))
    tmp = bpy.data.meshes.new("tmp"); rb.to_mesh(tmp); rb.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
mesh_obj("RiverRocks", bm, M_ROCK)
# stone bases (old Inca abutments) on both sides
XB = 1560.0
for s in (-1, 1):
    bm = bmesh.new()
    for row in range(5):
        for col in range(5):
            w = random.uniform(55, 80); h = 34; xx = s * (XB + 20 + col * 70 + random.uniform(-4, 4)); yy = -150 + (row % 2) * 30
            for k in range(4):
                y0 = yy + k * 80 + random.uniform(-3, 3)
                add_box(bm, xx - w / 2, xx + w / 2, y0, y0 + 74, -10 + row * h, -10 + row * h + h - 3)
    o = mesh_obj(f"StoneBase{'L' if s < 0 else 'R'}", bm, M_STONE)
    bev = o.modifiers.new("Bevel", "BEVEL"); bev.width = 4.0; bev.segments = 2
# villages (four communities), small adobe houses with thatch roofs on the plateaus
VILL = [(-4200, 3200), (-5600, -2600), (4600, 2400), (5200, -3800)]
VGLOW = []
for vi, (vx, vy) in enumerate(VILL):
    for k in range(7):
        hx = vx + random.uniform(-700, 700); hy = vy + random.uniform(-600, 600); z0 = hfun(hx, hy) - 10
        w, d = random.uniform(300, 420), random.uniform(240, 320); rot = random.uniform(0, math.pi)
        hb = box(f"House{vi}_{k}", -w / 2, w / 2, -d / 2, d / 2, 0, 230, M_ADOBE); hb.location = (hx, hy, z0); hb.rotation_euler = (0, 0, rot)
        rf = prism_xz(f"Roof{vi}_{k}", [(-w / 2 - 25, 230), (w / 2 + 25, 230), (0, 380)], -d / 2 - 25, d / 2 + 25, M_THATCH); rf.location = (hx, hy, z0); rf.rotation_euler = (0, 0, rot)
    gl, gd = point(f"VillageGlow{vi}", (vx, vy, hfun(vx, vy) + 600), 0.0, GOLD, 120.0); VGLOW.append(gd)

# ---------- the bridge: 6 cables, each = left half + right half curve (so it can break in the middle) ----------
NP = 24                                            # points per half
XA = 1640.0                                        # anchor x (on the stone bases)
ZA = 150.0                                         # anchor height (top of the bases)
FLOOR_Y = (-45.0, -15.0, 15.0, 45.0); RAIL_Y = (-62.0, 62.0)
SAG_F, SAG_R, RAIL_DZ = 360.0, 330.0, 105.0
CABLES = [("F", y) for y in FLOOR_Y] + [("R", y) for y in RAIL_Y]
def final_full(kind, y):
    z0 = ZA if kind == "F" else ZA + RAIL_DZ; sag = SAG_F if kind == "F" else SAG_R
    return [Vector((-XA + 2 * XA * k / (2 * NP), y, z0 - 4 * sag * (k / (2 * NP)) * (1 - k / (2 * NP)))) for k in range(2 * NP + 1)]
def floor_z(x): u = (x + XA) / (2 * XA); return ZA - 4 * SAG_F * u * (1 - u)
def rail_z(x): u = (x + XA) / (2 * XA); return ZA + RAIL_DZ - 4 * SAG_R * u * (1 - u)
T_DRAG0, T_DRAG1, T_TIE = cue("drag") - 0.1, cue("hand") + 0.25, cue("tie")
T_FL0, T_FL1 = cue("lower") - 0.05, cue("floor") + 0.2
T_RL0, T_RL1 = cue("upper") - 0.05, cue("handrails") + 0.25
T_W0, T_W1 = cue("start"), cue("middle") + 0.1
T_AGE0, T_AGE1 = cue("but"), cue("last2") + 0.2
T_CUT, T_DROP = cue("cut"), cue("dropped")
T_GONE = cue("in4") - 0.02
T_OLD = cue("in4") - 0.02
T_COL0, T_COL1 = cue("the19") - 0.05, cue("collapsed") + 0.25
T_CTA = cue("across2") - 0.02
LOOSE = 1100.0
def drag_full(kind, y, t, i):
    """cables pulled across from the left base: lead end travels to the right base, hanging loose."""
    t0 = T_DRAG0 + 0.12 * i; t1 = T_DRAG1 - 0.12 * (5 - i)
    u = sm((t - t0) / (t1 - t0)); xe = -XA + 2 * XA * u
    z0 = ZA if kind == "F" else ZA + RAIL_DZ
    pts = []
    for k in range(2 * NP + 1):
        xk = -XA + 2 * XA * k / (2 * NP)
        if xe <= -XA + 1: pts.append(Vector((-XA - 40 + 2 * k, y, z0 - 2 * k))); continue
        if xk <= xe:
            v = (xk + XA) / (xe + XA); span = xe + XA
            pts.append(Vector((xk, y, z0 - 4 * LOOSE * (span / (2 * XA)) * v * (1 - v))))
        else: pts.append(Vector((xe, y, z0)))
    return pts
def loose_full(kind, y):
    z0 = ZA if kind == "F" else ZA + RAIL_DZ
    return [Vector((-XA + 2 * XA * k / (2 * NP), y, z0 - 4 * LOOSE * (k / (2 * NP)) * (1 - k / (2 * NP)))) for k in range(2 * NP + 1)]
def d_surf(z):
    """distance from the river axis to the cliff surface at height z (from hfun, noise ignored)."""
    if z <= ZR: return 520.0
    if z >= 0: return 1500.0
    return 520.0 + 980.0 * ((z - ZR) / (-ZR)) ** (1 / 0.55)
def hang_pt(side, s, z0):
    """point at distance s along a cable that hangs from the anchor on `side` and lies on the cliff face."""
    if s <= 220: return Vector((side * (XA - 0.65 * s), 0, z0 - 0.75 * s))
    z = z0 - 165 - (s - 220) * 0.92
    if z < ZR + 10:
        over = ZR + 10 - z; return Vector((side * max(0.0, d_surf(ZR) - 60 - over * 0.9), 0, ZR + 10))
    return Vector((side * (d_surf(z) - 70), 0, z))
def hang_right(kind, y):
    """whole cable hanging from the right anchor down the right cliff (left end cut loose)."""
    z0 = ZA if kind == "F" else ZA + RAIL_DZ; pts = []
    L = 2 * XA * 1.08; n = 2 * NP
    for k in range(n + 1):
        s = (n - k) / n * L                       # distance from the right anchor
        q = hang_pt(1, s, z0); pts.append(Vector((q.x, y, q.z)))
    return pts
def in_river(kind, y, t):
    pts = hang_right(kind, y); dy = 900.0 * max(0.0, t - (T_DROP + 0.9))
    return [Vector((min(p.x, XA - 300) * 0.7, y * 3 + dy, ZR + 12)) for p in pts]
def hang_half(kind, y, side):
    """broken in the middle: each half hangs from its own anchor (2021 collapse)."""
    z0 = ZA if kind == "F" else ZA + RAIL_DZ; L = XA * 1.04; pts = []
    for k in range(NP + 1):
        s = k / NP * L; q = hang_pt(side, s, z0)
        pts.append(Vector((q.x, y + side * 6 * math.sin(k), q.z)))
    return pts if side < 0 else pts[::-1]
def full_at(kind, y, t, i):
    if t < T_DRAG0: return final_full(kind, y)
    if t < T_DRAG1 + 0.01: return drag_full(kind, y, t, i)
    if kind == "F" and t < T_FL1: return lerpv(loose_full(kind, y), final_full(kind, y), sm((t - T_FL0) / (T_FL1 - T_FL0)))
    if kind == "R" and t < T_RL1: return lerpv(loose_full(kind, y), final_full(kind, y), sm((t - T_RL0) / (T_RL1 - T_RL0)))
    if t < T_CUT: return final_full(kind, y)
    if t < T_DROP: return lerpv(final_full(kind, y), hang_right(kind, y), min(1.0, ease((t - T_CUT) / 0.75)))
    if t < T_GONE: return lerpv(hang_right(kind, y), in_river(kind, y, t), min(1.0, ease((t - T_DROP) / 0.8)))
    return final_full(kind, y)
def halves_at(kind, y, t, i, side):
    if T_COL0 <= t < T_CTA:
        ff = final_full(kind, y); h0 = ff[:NP + 1] if side < 0 else ff[NP:]
        u = min(1.0, ease((t - T_COL0 - 0.08 * i) / 0.9)) if t >= T_COL0 + 0.08 * i else 0.0
        # extra sag before the snap (old, weak)
        return lerpv(h0, hang_half(kind, y, side), u)
    if T_OLD <= t < T_COL0:
        ff = final_full(kind, y); extra = 120.0 * sm((t - cue("march")) / 1.5)
        ff = [p - Vector((0, 0, 4 * extra * (k / (2 * NP)) * (1 - k / (2 * NP)))) for k, p in enumerate(ff)]
        return ff[:NP + 1] if side < 0 else ff[NP:]
    ff = full_at(kind, y, t, i)
    return ff[:NP + 1] if side < 0 else ff[NP:]
CAB = []
ANIM_FR = sorted(set(list(range(F(T_DRAG0) - 1, F(T_RL1) + 2)) + list(range(F(T_CUT) - 1, F(T_GONE) + 2)) +
                     list(range(F(cue("march")) - 1, F(T_CTA) + 2)) + [1, FRAMES]))
for i, (kind, y) in enumerate(CABLES):
    for side in (-1, 1):
        o = curve_obj(f"Cable{kind}{i}{'L' if side < 0 else 'R'}", halves_at(kind, y, 0, i, side), 7.5 if kind == "F" else 6.0, M_ROPE)
        bake_curve(o, lambda t, kind=kind, y=y, i=i, side=side: halves_at(kind, y, t, i, side), ANIM_FR)
        windows(o, [(0, T_GONE + 0.0), (T_OLD + 0.02, DUR + 1)])
        CAB.append(o)
# side weaving: thin vertical cords handrail -> outer floor cable, every 38 cm, both sides
CORD_ME = bpy.data.meshes.new("SideCordM"); _b = bmesh.new(); add_cyl(_b, 1.6, 1.0, "Z", (0, 0, 0.5), seg=6); _b.to_mesh(CORD_ME); _b.free(); CORD_ME.materials.append(M_ROPE)
CORDS = []
def t_weave(x):   # the two fronts start at the ends and meet in the middle
    return T_W0 + (T_W1 - T_W0) * (1 - abs(x) / XA)
xs_c = [(-XA + 60) + 38 * k for k in range(int((2 * XA - 120) / 38) + 1)]
for s, (yf, yr) in ((-1, (-45.0, -62.0)), (1, (45.0, 62.0))):
    for x in xs_c:
        zb, zt_ = floor_z(x), rail_z(x)
        o = obj_from(f"SideCord{s}_{int(x)}", CORD_ME); o.location = (x, yf, zb); o.scale = (1, 1, zt_ - zb)
        o.rotation_euler = (math.atan2(-(yr - yf), zt_ - zb) * 1.0, 0, 0)
        windows(o, [(0, T_DRAG0), (t_weave(x), T_CUT + 0.05), (T_OLD + 0.02, T_COL0 + 0.5), (T_CTA, DUR + 1)])
        CORDS.append(o)
# zig-zag mat cords between the floor cables (the deck), appear with the floor
DECK_ME = bpy.data.meshes.new("DeckCordM"); _b = bmesh.new(); add_cyl(_b, 2.2, 1.0, "Y", (0, 0, 0), seg=6); _b.to_mesh(DECK_ME); _b.free(); DECK_ME.materials.append(M_ROPE)
for x in [(-XA + 40) + 22 * k for k in range(int((2 * XA - 80) / 22) + 1)]:
    o = obj_from(f"DeckCord{int(x)}", DECK_ME); o.location = (x, 0, floor_z(x) + 7); o.scale = (1, 100, 1)
    windows(o, [(0, T_DRAG0), (T_FL1, T_CUT + 0.05), (T_OLD + 0.02, T_COL0 + 0.3), (T_CTA, DUR + 1)])
# builders' fronts: two gold glow markers that run from the ends to the middle (no people shown)
FRONTS = []
for s in (-1, 1):
    o = obj_from(f"Front{s}", sphere_mesh(f"FrontM{s}", 16.0, 2), M_GOLDE)
    bake_loc(o, lambda t, s=s: (s * XA * (1 - sm((t - T_W0) / (T_W1 - T_W0))), 0, floor_z(s * XA * (1 - sm((t - T_W0) / (T_W1 - T_W0)))) + 70))
    windows(o, [(T_W0 - 0.05, T_W1 + 0.5)]); FRONTS.append(o)
# tie flashes at both bases
TIE = []
for s in (-1, 1):
    o = mesh_obj(f"TieRing{s}", ring_bm(0, 0, 0, 95.0, 10.0, zs=1.0, segU=40, segV=8), M_GOLDE)
    o.rotation_euler = (0, math.radians(90), 0); o.location = (s * XA, 0, ZA + 10)
    t_on = cue("tie") if s < 0 else cue("both")
    windows(o, [(t_on, t_on + 1.4)]); TIE.append(o)
# red flash on the cut (left base) and the pandemic-year skip
CUTF = obj_from("CutFlash", sphere_mesh("CutFlashM", 60.0, 2), M_REDE); CUTF.location = (-XA, 0, ZA + 40); windows(CUTF, [(T_CUT, T_CUT + 0.45)])
# rope material keys: age, red warning pulse ("falls"), gold pulse ("cable" hero moments)
keyval(AGE_ROPE, [(0, 0.0), (T_AGE0, 0.0), (T_AGE1, 0.75), (T_GONE - 0.02, 0.75), (T_OLD, 1.0), (T_CTA - 0.02, 1.0), (T_CTA, 0.0)])
B_ROPE.inputs["Emission Color"].default_value = (*RED, 1)
keyval(B_ROPE.inputs["Emission Strength"], [(0, 0.0), (cue("falls") - 0.05, 0.0), (cue("falls") + 0.12, 1.6), (cue("falls") + 0.7, 0.0)])
for gd, (vx, vy) in zip(VGLOW, VILL):
    pass
for k, gd in enumerate(VGLOW):
    t0 = cue("four2") + 0.12 * k
    light_keys(gd, [(0, 0.0), (t0 - 0.02, 0.0), (t0 + 0.2, 2.5e6), (cue("days") + 0.5, 2.5e6), (cue("but") - 0.05, 0.0)])
# splash when the old bridge hits the river (particles)
SPL = obj_from("SplashEmitter", sphere_mesh("SplashM", 220.0, 1), None, (300, 0, ZR + 5))
psp = fx.particles(SPL, "rain", F(T_DROP + 0.75), F(T_DROP + 1.3), count=420)
if psp:
    ps = psp.particle_system.settings; ps.particle_size = 7.0; ps.normal_factor = 520.0; ps.lifetime = 28; ps.effector_weights.gravity = 1.0
    try: ps.instance_object.data.materials[0] = M_SPLASH
    except Exception: pass
EMITTERS.append(SPL)
BRK = obj_from("BreakDust", sphere_mesh("BreakDustM", 60.0, 1), None, (0, 0, floor_z(0) + 20))
pbk = fx.particles(BRK, "dust", F(T_COL0 + 0.05), F(T_COL0 + 0.6), count=260)
if pbk: ps = pbk.particle_system.settings; ps.particle_size = 3.0; ps.normal_factor = 160.0; ps.lifetime = 40; ps.effector_weights.gravity = 0.6
EMITTERS.append(BRK)

# =====================================================================================================
# ROAD (PX): Inca road over the mountains, hundreds of bridges (gold arcs pop on)
# =====================================================================================================
def hroad(x, y):
    return 2600 * math.sin((x - PX) / 3400.0) * math.cos(y / 4700.0) + 1600 * MN.noise(Vector((x / 6000.0, y / 6000.0, 4.1))) + 400 * MN.noise(Vector((x / 1500.0, y / 1500.0, 2.2)))
bm = bmesh.new()
xs = [PX - 40000 + 400 * i for i in range(201)]; ys = [-20000 + 400 * j for j in range(201)]
V = [[bm.verts.new((x, y, hroad(x, y))) for x in xs] for y in ys]
for j in range(len(ys) - 1):
    for i in range(len(xs) - 1): bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
bm.normal_update()
for f in bm.faces: f.smooth = True
def slope_shader(name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.002; nz.inputs["Detail"].default_value = 10.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    fac = MATH(nt, "ADD", sep.outputs["Z"], MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", nz.outputs["Fac"], 0.5), 0.25))
    ramp = N.new("ShaderNodeValToRGB"); L.new(fac, ramp.inputs[0])
    ramp.color_ramp.elements[0].position = 0.70; ramp.color_ramp.elements[0].color = (0.26, 0.23, 0.20, 1)
    ramp.color_ramp.elements[1].position = 0.86; ramp.color_ramp.elements[1].color = (0.36, 0.33, 0.16, 1)
    L.new(ramp.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.92
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    return m
mesh_obj("RoadTerrain", bm, slope_shader("RoadSlope"))
ROADB = []
M_ROADL, _ = emit_mat("RoadLine", (1.0, 0.95, 0.85), 1.2)
M_GOLDB, _ = emit_mat("RoadBridgeGold", GOLD, 2.2)
random.seed(11)
for rk, (yb, amp, ph) in enumerate(((-6000, 3000, 0.0), (2000, 2600, 1.3), (11000, 3400, 2.4), (-14000, 2200, 0.7), (-2000, 4200, 3.3), (7000, 3800, 4.6), (15000, 2400, 5.2), (-10000, 3600, 1.9))):
    pts = [Vector((x, yb + amp * math.sin((x - PX) / 9000.0 + ph), 0)) for x in range(int(PX - 38000), int(PX + 38000), 400)]
    for p in pts: p.z = hroad(p.x, p.y) + 40
    run, k = [], 0
    while k < len(pts):
        p = pts[k]
        if p.z > -500: run.append(p); k += 1; continue
        # valley: hang a bridge from the last high point to the next one
        j = k
        while j < len(pts) and pts[j].z <= -500: j += 1
        if run and j < len(pts):
            a, b_ = run[-1], pts[j]
            br = poly_obj(f"RoadBridge{rk}_{k}", sag_pts(a + Vector((0, 0, 120)), b_ + Vector((0, 0, 120)), 0.025 * (b_ - a).length, 12), 110.0, M_GOLDB, seg=6); ROADB.append(br)
        if len(run) > 1: poly_obj(f"Road{rk}_{k}", run, 26.0, M_ROADL, seg=5)
        run = []; k = j
    if len(run) > 1: poly_obj(f"Road{rk}_end", run, 26.0, M_ROADL, seg=5)
random.shuffle(ROADB)
T_HUN = cue("hundreds") - 0.05
for k, o in enumerate(ROADB):
    windows(o, [(T_HUN + 0.9 * k / max(1, len(ROADB)), cue("a3"))])
print("road bridges:", len(ROADB))

# =====================================================================================================
# ARCH what-if (AX): a stone arch needs support while you build it; a rope just hangs
# =====================================================================================================
for s in (-1, 1):
    o = box(f"ArchCliff{s}", AX + 620 if s > 0 else AX - 2800, AX + 2800 if s > 0 else AX - 620, -900, 900, -6000, 0, M_ROCK)
box("ArchVoidFloor", AX - 6000, AX + 6000, -6000, 6000, -6100, -6000, M_BACK)
VOUS = []
NV = 15; R0, R1 = 560.0, 660.0
order = []
for k in range(NV): order.append(k)
order = sorted(range(NV), key=lambda k: min(k, NV - 1 - k))
T_ST, T_AR_ = cue("stone"), cue("needs")
for k in range(NV):
    bm = bmesh.new(); a0 = math.pi - math.pi * k / NV; a1 = math.pi - math.pi * (k + 1) / NV
    add_sector(bm, 0, 0, R0, R1, a1 + 0.004, a0 - 0.004, -110, 110, seg=3)
    o = mesh_obj(f"Voussoir{k}", bm, M_STONE)
    # recentre the mesh on its own origin so the rigid body rotates around the stone
    cen = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
    for v in o.data.vertices: v.co -= cen
    o.location = (AX + cen.x, cen.y, 40 + cen.z)
    rank = order.index(k)
    if rank >= 11: bpy.data.objects.remove(o); continue          # never placed: the arch is still incomplete
    windows_r(o, [(T_ST + 0.09 * rank, cue("a4") + 0.4)]); VOUS.append(o)
fx.rigid(VOUS, [], mass=4.0, friction=0.6, bounce=0.05)
for o in VOUS:
    try: o.rigid_body.collision_shape = "CONVEX_HULL"
    except Exception: pass
T_AFALL = cue("it3") + 0.08
# centering: red ghost frame with posts that reach down into the void (nothing to stand on)
bm = bmesh.new()
for k in range(13):
    a = math.pi * k / 12; add_seg(bm, (AX + R0 * math.cos(a) * 0.98, -90, 40 + R0 * math.sin(a) * 0.98), (AX + R0 * math.cos(a) * 0.98, 90, 40 + R0 * math.sin(a) * 0.98), 9, 6)
for x in (-420, -140, 140, 420):
    zt0 = 40 + math.sqrt(max(0.0, R0 * R0 - x * x)) * 0.98
    for yy in (-80, 80): add_seg(bm, (AX + x, yy, zt0), (AX + x, yy, -6000), 14, 6)
CENT = mesh_obj("Centering", bm, M_REDG)
windows(CENT, [(cue("support") - 0.05, T_AFALL - 0.05)])
# the rope that just hangs
def arch_rope(t):
    u = sm((t - cue("rope2")) / 0.9)
    a, b_ = Vector((AX - 640, 0, 20)), Vector((AX + 640, 0, 20))
    return [a.lerp(b_, k / 30) - Vector((0, 0, 4 * (40 + 380 * u) * (k / 30) * (1 - k / 30))) for k in range(31)]
AROPE = curve_obj("ArchRope", arch_rope(0), 9.0, M_ROPE2)
bake_curve(AROPE, arch_rope, list(range(F(cue("rope2")) - 1, F(cue("rope2") + 1.0) + 2)) + [1, FRAMES])
windows(AROPE, [(cue("rope2") - 0.02, cue("it4"))])
AROPE_G = curve_obj("ArchRopeGlow", arch_rope(0), 11.0, M_GOLDE)
bake_curve(AROPE_G, arch_rope, list(range(F(cue("rope2")) - 1, F(cue("rope2") + 1.0) + 2)) + [1, FRAMES])
windows(AROPE_G, [(cue("hangs") - 0.02, cue("hangs") + 0.45)])

# =====================================================================================================
# STUDIO (SX): ichu grass -> pounded -> twisted into a thin cord longer than 200 ft
# =====================================================================================================
box("StudioFloor", SX - 3000, SX + 12000, -3000, 3000, -6, 0, M_TABLE)
box("StudioBackWall", SX - 3000, SX + 12000, 900, 910, -6, 3000, M_BACK)
mound = bmesh.new(); bmesh.ops.create_icosphere(mound, subdivisions=3, radius=1.0)
for v in mound.verts: v.co = Vector((v.co.x * 34, v.co.y * 34, max(0.0, v.co.z) * 12 + MN.noise(v.co * 4) * 2))
MOUND = mesh_obj("SoilMound", mound, M_SOIL); MOUND.location = (SX, 0, 0)
CLUMP = mesh_obj("IchuClump", tuft_bm(n=70, h=62.0, spread=24.0, seed=9), M_BLADE); CLUMP.location = (SX, 0, 8)
T_FAM = cue("families") - 0.05
windows(MOUND, [(0, T_FAM)]); windows(CLUMP, [(0, T_FAM)])
# harvested bundle lying on a flat stone
FST = box("FlatStone", SX - 120, SX + 120, -70, 70, 0, 14, M_PSTONE)
bm = bmesh.new()
for k in range(90):
    yy = random.uniform(-22, 22); zz = random.uniform(0, 6); L_ = random.uniform(150, 190); x0 = SX - 95 + random.uniform(-8, 8)
    add_box(bm, x0, x0 + L_, yy - 0.5, yy + 0.5, 14 + zz, 14 + zz + 0.35)
BUNDLE = mesh_obj("Bundle", bm, M_BLADE)
windows(BUNDLE, [(T_FAM, cue("the3"))]); windows(FST, [(T_FAM, cue("the3"))])
HITS = [cue("pound"), cue("stones"), cue("soften")]
bake_scale(BUNDLE, lambda t: (1, 1, 1.0 - 0.18 * sum(1 for h in HITS if t > h + 0.08)))
BUNDLE.location = (0, 0, 0)
ps_ = bmesh.new(); bmesh.ops.create_icosphere(ps_, subdivisions=3, radius=1.0)
for v in ps_.verts: v.co = Vector((v.co.x * 34, v.co.y * 26, v.co.z * 22 + MN.noise(v.co * 3) * 3))
PST = mesh_obj("PoundingStone", ps_, M_PSTONE)
def pst_z(t):
    z = 120.0
    for h in HITS:
        if h - 0.35 < t < h + 0.30:
            u = (t - (h - 0.35)) / 0.35
            z = 120.0 - 90.0 * min(1.0, u * u) if t < h else 30.0 + 90.0 * sm((t - h) / 0.3)
    return z
bake_loc(PST, lambda t: (SX + 10, 0, pst_z(t)))
windows(PST, [(T_FAM, cue("then") + 0.2)])
DUSTS = obj_from("PoundDust", sphere_mesh("PoundDustM", 30.0, 1), None, (SX + 10, 0, 22))
pdu = fx.particles(DUSTS, "dust", F(HITS[0]), F(HITS[-1] + 0.3), count=200)
if pdu: ps = pdu.particle_system.settings; ps.particle_size = 1.2; ps.normal_factor = 60.0; ps.lifetime = 30; ps.effector_weights.gravity = 0.2
EMITTERS.append(DUSTS)
# the cord: two strands twisted around each other, grows out of the bundle (bevel_factor_end keyed)
LC = 7000.0
CORDO = []
for ph in (0.0, math.pi):
    o = curve_obj(f"ThinCord{int(ph)}", helix(SX + 95, SX + 95 + LC, 1.1, 9.0, ph, n=int(LC / 9 * 10), cz=20.0), 1.25, M_ROPE2 if ph == 0 else M_ROPE3, res=1)
    cu = o.data; cu.bevel_factor_mapping_end = "SPLINE"
    keyed(cu, "bevel_factor_end", [(0, 0.0), (cue("twist") - 0.02, 0.0), (cue("each") - 0.05, 0.02), (cue("feet") + 0.2, 1.0)])
    windows(o, [(cue("twist") - 0.05, cue("the3"))]); CORDO.append(o)
def cord_head(t):
    v = 0.0
    if t > cue("twist"): v = 0.02 * sm((t - cue("twist")) / (cue("each") - 0.05 - cue("twist")))
    if t > cue("each") - 0.05: v = 0.02 + 0.98 * sm((t - cue("each") + 0.05) / (cue("feet") + 0.25 - cue("each")))
    return SX + 95 + LC * v
HEAD = obj_from("CordHead", sphere_mesh("CordHeadM", 3.0, 1), M_GOLDE); bake_loc(HEAD, lambda t: (cord_head(t), 0, 20)); windows(HEAD, [(cue("twist"), cue("the3"))])
for k in range(1, 8):   # gold distance ticks every 10 m
    tk = box(f"CordTick{k}", SX + 95 + 1000 * k - 6, SX + 95 + 1000 * k + 6, -60, 60, 0, 2, M_GOLDE)
    windows(tk, [(cue("each") + (cue("feet") - cue("each")) * k / 7.5, cue("the3"))])

# =====================================================================================================
# EXPLODE (EX): cords -> rope -> three ropes braided into a cable -> six cables
# =====================================================================================================
box("ExFloor", EX - 3000, EX + 3000, -3000, 3000, -86, -80, M_TABLE)
box("ExBack", EX - 3000, EX + 3000, 1400, 1410, -86, 3000, M_BACK)
LR = 520.0; RC = 3.2
T_C0, T_RP, T_BR0, T_CB, T_SIX = cue("cords2"), cue("ropes"), cue("braided"), cue("six"), cue("six") + 0.35
T_END_EX = cue("one")
# A: seven straight cords converge into a bundle that turns (twist)
ROPE_E = empty("RopeSpin", (EX, 0, 0))
SPOKES = []
for k in range(7):
    a = 2 * math.pi * k / 7
    o = curve_obj(f"ExCord{k}", [(0, 0, 0), (LR, 0, 0)], RC, M_ROPE2 if k % 2 else M_ROPE3, res=2)
    par(o, ROPE_E)
    bake_loc(o, lambda t, a=a, k=k: (0, (7.2 + 40 * (1 - sm((t - cue("twisted")) / (T_RP - cue("twisted"))))) * math.cos(a) if k else 0,
                                (7.2 + 40 * (1 - sm((t - cue("twisted")) / (T_RP - cue("twisted"))))) * math.sin(a) if k else 0))
    windows(o, [(T_C0 - 0.05, T_RP)]); SPOKES.append(o)
bake_rot(ROPE_E, lambda t: (2.4 * sm((t - cue("twisted")) / (T_RP - cue("twisted") + 0.4)) * math.pi, 0, 0))
# helical rope = 1 core + 6 helical cords
def rope_curves(name, cx, cy, cz, wins, x0=0.0, x1=LR, pitch=140.0):
    objs = []
    o = curve_obj(f"{name}Core", [(cx + x0, cy, cz), (cx + x1, cy, cz)], RC, M_ROPE3, res=2); windows(o, wins); objs.append(o)
    for k in range(6):
        o = curve_obj(f"{name}H{k}", helix(cx + x0, cx + x1, 6.6, pitch, 2 * math.pi * k / 6, n=80, cy=cy, cz=cz), RC, M_ROPE2 if k % 2 else M_ROPE3, res=2)
        windows(o, wins); objs.append(o)
    return objs
R1 = rope_curves("Rope1", EX, 0, 0, [(T_RP, T_BR0)])
R2 = rope_curves("Rope2", EX, 0, 0, [(cue("ropes2") - 0.05, T_BR0)])
R3 = rope_curves("Rope3", EX, 0, 0, [(cue("ropes2") + 0.05, T_BR0)])
for objs, (dy, dz) in ((R2, (95, 0)), (R3, (-95, 0))):
    E_ = empty(objs[0].name + "Move", (0, 0, 0))
    for o in objs: par(o, E_)
    bake_loc(E_, lambda t, dy=dy: (0, dy * (1 + 2.0 * (1 - sm((t - cue("ropes2") + 0.05) / 0.5))), 0))
# B: three ropes converge onto the cable axis while turning, then the braided cable mesh (3 helical ropes x 7 cords)
BR_E = empty("BraidSpin", (EX, 0, 0))
BRAIDS = []
for j in range(3):
    a = 2 * math.pi * j / 3
    E_ = empty(f"BraidRope{j}", (0, 0, 0)); par(E_, BR_E)
    for o in rope_curves(f"BrR{j}", 0, 0, 0, [(T_BR0, T_CB)]): par(o, E_); BRAIDS.append(o)
    bake_loc(E_, lambda t, a=a: (0, (17 + 80 * (1 - sm((t - T_BR0) / (T_CB - T_BR0)))) * math.cos(a), (17 + 80 * (1 - sm((t - T_BR0) / (T_CB - T_BR0)))) * math.sin(a)))
bake_rot(BR_E, lambda t: (-1.6 * math.pi * sm((t - T_BR0) / (T_CB - T_BR0 + 0.3)), 0, 0))
def cable_curves(name, cx, cy, cz, wins, x0=0.0, x1=LR):
    objs = []; pitch_c = 260.0
    for j in range(3):
        ph = 2 * math.pi * j / 3; n = 120
        cen = [(cx + x0 + (x1 - x0) * k / n, cy + 17 * math.cos(ph + 2 * math.pi * ((x1 - x0) * k / n) / pitch_c), cz + 17 * math.sin(ph + 2 * math.pi * ((x1 - x0) * k / n) / pitch_c)) for k in range(n + 1)]
        o = curve_obj(f"{name}R{j}c", cen, RC, M_ROPE3, res=1); windows(o, wins); objs.append(o)
        for k in range(6):
            pts = []
            for q, c in enumerate(cen):
                aa = 2 * math.pi * k / 6 + 2 * math.pi * (c[0] - cx - x0) / 140.0
                pts.append((c[0], c[1] + 6.6 * math.cos(aa), c[2] + 6.6 * math.sin(aa)))
            o = curve_obj(f"{name}R{j}h{k}", pts, RC, M_ROPE2 if (k + j) % 2 else M_ROPE3, res=1); windows(o, wins); objs.append(o)
    return objs
CABLE0 = cable_curves("Cab0", EX, 0, 0, [(T_CB, T_END_EX)])
CAB_RING = mesh_obj("CableEndRing", ring_bm(0, 0, 0, 34.0, 1.6, zs=1.0, segU=48, segV=6), M_CYANE)
CAB_RING.rotation_euler = (0, math.radians(90), 0); CAB_RING.location = (EX + LR + 2, 0, 0); windows(CAB_RING, [(T_CB, T_END_EX)])
SIXC = []
for k in range(1, 6):
    yy = 115.0 * k
    objs = cable_curves(f"Cab{k}", EX, yy, 0, [(T_SIX + 0.12 * k, T_END_EX)]); SIXC += objs

# =====================================================================================================
# STRENGTH (EX2): one blade snaps; thousands share the load; the cable holds ~4,000 lb
# =====================================================================================================
box("St2Floor", EX2 - 3000, EX2 + 9000, -3000, 3000, -406, -400, M_TABLE)
box("St2Back", EX2 - 3000, EX2 + 9000, 1600, 1610, -406, 3000, M_BACK)
for s in (-1, 1): box(f"Peg{s}", EX2 + s * 42 - 4, EX2 + s * 42 + 4, -4, 4, -40, 6, M_WOOD)
T_SNAP = cue("weak") + 0.05
HALVES = []
for s in (-1, 1):
    E_ = empty(f"BladePivot{s}", (EX2 + s * 40, 0, 4))
    o = box(f"BladeHalf{s}", -40 * s if s > 0 else 0, 0 if s > 0 else 40, -1.6, 1.6, -0.4, 0.4, M_BLADE)
    o.data.transform(Matrix.Translation((0, 0, 0)))
    par(o, E_); HALVES.append(o)
    bake_rot(E_, lambda t, s=s: (0, s * -1.25 * min(1.0, ((t - T_SNAP) / 0.35) ** 2) if t > T_SNAP else 0, 0))
    windows(o, [(cue("one") - 0.05, cue("thousands"))])
WEIGHT = box("TinyWeight", -5, 5, -5, 5, -10, 0, M_PSTONE)
bake_loc(WEIGHT, lambda t: (EX2, 0, -14 - (0 if t < T_SNAP else min(400.0, 0.5 * 981 * (t - T_SNAP) ** 2))))
THREAD = box("TinyThread", -0.3, 0.3, -0.3, 0.3, -14, 0, M_WHITEE); par(THREAD, WEIGHT); THREAD.location = (0, 0, 14)
windows(WEIGHT, [(cue("one") - 0.05, cue("thousands"))])
SNAPF = obj_from("SnapFlash", sphere_mesh("SnapM", 4.0, 2), M_REDE); SNAPF.location = (EX2, 0, 4); windows(SNAPF, [(T_SNAP, T_SNAP + 0.35)])
# end face of a cable: thousands of fibre dots light up gold from the centre outward
XF = EX2 + 3000
def fibre_face(name, r):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 0.9
    try: vo.feature = "DISTANCE_TO_EDGE"
    except Exception: pass
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    dots = MATH(nt, "LESS_THAN", vo.outputs["Distance"], 0.14)
    b.inputs["Base Color"].default_value = (0.42, 0.34, 0.17, 1); b.inputs["Roughness"].default_value = 0.8
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(tc.outputs["Object"], ln.inputs[0])
    rad = N.new("ShaderNodeValue"); rad.name = "LitRadius"; rad.outputs[0].default_value = 0.0
    lit = MATH(nt, "LESS_THAN", ln.outputs["Value"], rad.outputs[0])
    st = MATH(nt, "MULTIPLY", MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", 1.0, dots), lit), 4.0)
    b.inputs["Emission Color"].default_value = (*GOLD, 1); L.new(st, b.inputs["Emission Strength"])
    return m, rad.outputs[0]
M_FACE, RAD_FACE = fibre_face("FibreFace", 60.0)
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=60.0)
FACE = mesh_obj("CableFace", bm, M_FACE); FACE.rotation_euler = (0, math.radians(90), 0); FACE.location = (XF, 0, 0)
bm = bmesh.new(); add_cyl(bm, 60.0, 900.0, "X", (XF - 451, 0, 0), seg=64)
mesh_obj("CableStub", bm, M_ROPE2)
keyval(RAD_FACE, [(0, 0.0), (cue("thousands") - 0.02, 0.0), (cue("load") + 0.2, 62.0), (DUR, 62.0)])
# side view: cable between two stone posts, a big stone block hangs from it and lowers its weight in
XL = EX2 + 6000
for s in (-1, 1): box(f"Post{s}", XL + s * 900 - 70, XL + s * 900 + 70, -90, 90, -400, 120, M_STONE)
T_LOAD = cue("hold") - 0.1
def load_cable(t):
    sag = 40 + 90 * sm((t - T_LOAD) / 0.7)
    a, b_ = Vector((XL - 900, 0, 110)), Vector((XL + 900, 0, 110))
    return [a.lerp(b_, k / 30) - Vector((0, 0, 4 * sag * (k / 30) * (1 - k / 30))) for k in range(31)]
LCAB = curve_obj("LoadCable", load_cable(0), 22.0, M_ROPE2)
bake_curve(LCAB, load_cable, list(range(F(T_LOAD) - 1, F(T_LOAD + 0.8) + 2)) + [1, FRAMES])
BLOCK = rbox("LoadBlock", -110, 110, -90, 90, -180, 0, 8.0, M_PSTONE)
def blk_z(t): return 110 - 40 - 90 * sm((t - T_LOAD) / 0.7) - 160 - 60 * (1 - sm((t - (T_LOAD - 0.6)) / 0.6))
bake_loc(BLOCK, lambda t: (XL, 0, blk_z(t)))
HANG = box("HangRope", -4, 4, -4, 4, 0, 160, M_ROPE2); par(HANG, BLOCK); HANG.location = (0, 0, 0)

# ================= lights + world =================
fx.hdri("sunrise", strength=1.2, rotation_deg=120.0, show_background=False)
def sky_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    u = MATH(nt, "MULTIPLY", sep.outputs["Z"], 1.0 / 40000.0, clamp=True)
    ramp = N.new("ShaderNodeValToRGB"); L.new(u, ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (0.95, 0.80, 0.62, 1); ramp.color_ramp.elements[1].color = (0.16, 0.34, 0.70, 1)
    e = ramp.color_ramp.elements.new(0.15); e.color = (0.78, 0.82, 0.90, 1)
    em = N.new("ShaderNodeEmission"); L.new(ramp.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    L.new(em.outputs[0], out.inputs["Surface"]); return m
SKYM = sky_mat("AndesSky")
_st = box("SkyTop", -60000, 60000, -60000, 60000, 80000, 80010, SKYM)
try: _st.visible_shadow = False; _st.visible_diffuse = False; _st.visible_glossy = False
except Exception: pass
for nm, b in (("SkyBack", (-60000, 60000, 60000, 60010, -8000, 80000)), ("SkyLeft", (-40000, -39990, -40000, 60000, -8000, 80000)),
              ("SkyRight", (40000, 40010, -40000, 60000, -8000, 80000)), ("SkyRoad", (PX - 90000, PX + 90000, 60000, 60010, -8000, 90000))):
    o = box(nm, *b, SKYM)
    try: o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    except Exception: pass
# distant Andes peaks behind the gorge (snow caps from a white top)
M_SNOW, _ = noise_mat("Snow", (0.92, 0.93, 0.96), (0.80, 0.82, 0.88), 0.002, rough=0.6)
for k in range(9):
    hb = bmesh.new(); bmesh.ops.create_icosphere(hb, subdivisions=4, radius=1.0)
    sx_, sz_ = random.uniform(9000, 16000), random.uniform(7000, 13000)
    for v in hb.verts: v.co = Vector((v.co.x * sx_, v.co.y * 7000, max(-0.2, v.co.z) * sz_ * (1 + 0.25 * MN.noise(v.co * 3))))
    for f in hb.faces: f.material_index = 1 if f.calc_center_median().z > sz_ * 0.72 else 0
    o = mesh_obj(f"Peak{k}", hb, [M_ROCK, M_SNOW]); o.location = (-36000 + k * 9000 + random.uniform(-2500, 2500), 42000 + random.uniform(-6000, 6000), 0)
fx.glare(threshold=1.2, strength=0.35, size=6)
LS = float(arg("--light", "1.0"))
sun_d = bpy.data.lights.new("AndesSun", "SUN"); sun_d.energy = 3.4 * LS; sun_d.color = (1.0, 0.88, 0.70); sun_d.angle = math.radians(1.2)
SUN = bpy.data.objects.new("AndesSun", sun_d); scene.collection.objects.link(SUN); SUN.rotation_euler = (math.radians(50), 0, math.radians(35))
light_keys(sun_d, [(0, 3.4 * LS), (T_OLD - 0.02, 3.4 * LS), (T_OLD, 1.8 * LS), (T_CTA - 0.02, 1.8 * LS), (T_CTA, 3.6 * LS)])
area("GorgeFill", (0, -6000, 1500), 6000, 2.5e7 * LS, (0.85, 0.90, 1.0), (0, 0, -1200))
area("StudioKey", (SX + 200, -500, 600), 600, 6.0e5 * LS, (1.0, 0.86, 0.66), (SX, 0, 20))
area("StudioRim", (SX - 300, 600, 300), 400, 2.5e5 * LS, (0.7, 0.85, 1.0), (SX, 0, 20))
area("StudioFar", (SX + 4000, -2500, 2500), 4000, 1.2e7 * LS, (1.0, 0.9, 0.75), (SX + 3500, 0, 0))
area("ExKey", (EX + 400, -700, 700), 800, 8.0e5 * LS, (1.0, 0.86, 0.66), (EX + 260, 200, 0))
area("ExRim", (EX + 260, 900, 400), 600, 3.0e5 * LS, (0.7, 0.85, 1.0), (EX + 260, 0, 0))
area("St2Key", (EX2 + 150, -500, 400), 500, 3.0e5 * LS, (1.0, 0.86, 0.66), (EX2, 0, 0))
area("St2FaceKey", (XF + 500, -500, 400), 500, 3.0e5 * LS, (1.0, 0.86, 0.66), (XF, 0, 0))
area("St2Load", (XL, -2200, 900), 2000, 2.5e6 * LS, (1.0, 0.88, 0.7), (XL, 0, -100))
area("ArchFill", (AX, -3500, 800), 3000, 1.2e7 * LS, (1.0, 0.9, 0.8), (AX, 0, 0))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 400000
fz0 = floor_z(0)
def head_cam(t): h = cord_head(t); return (h + 40, -150, 70)
def head_tgt(t): h = cord_head(t); return (h - 60, 0, 18)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-1420, -18, ZA + 75), (300, 0, fz0 - 60), 18),                                     # hook: standing on the deck, looking across
    (cue("river") - 0.3, (-1100, -420, ZA + 40), (200, 0, fz0 - 300), 18),
    (cue("grass") + 0.2, (-2800, -3900, 700), (0, 0, -1000), 18),                             # reveal: gorge + river far below
    (cue("its") - 0.01, (-2900, -4000, 650), (0, 0, -1000), 18),
    (cue("its"), (xc(-1700), -1700, ZR + 160), (0, 0, fz0), 16, "cut"),                            # from the river, looking up
    (cue("and") - 0.01, (xc(-1500) + 150, -1500, ZR + 330), (0, 0, fz0), 16),
    (cue("and"), (900, -3800, 900), (0, 0, -500), 20, "cut"),                                # side wide: if nobody rebuilds it, it falls
    (cue("the2") - 0.01, (700, -3400, 700), (0, 0, -500), 20),
    (cue("the2"), (PX - 3000, -30000, 15000), (PX, 0, -1000), 24, "cut"),                         # the Inca road: hundreds of bridges
    (cue("a3") - 0.01, (PX - 1000, -26000, 12500), (PX, 0, -1000), 24),
    (cue("a3"), (AX + 700, -2300, 380), (AX, 0, 120), 24, "cut"),                           # arch what-if
    (cue("it4") - 0.01, (AX + 400, -2600, 200), (AX, 0, -250), 24),
    (cue("it4"), (SX + 110, -190, 60), (SX, 0, 32), 40, "cut"),                               # ichu grass
    (T_FAM - 0.01, (SX + 120, -240, 60), (SX, 0, 30), 40),
    (T_FAM, (SX + 110, -330, 160), (SX + 10, 0, 20), 35, "cut"),                              # pounding
    (cue("twist") - 0.01, (SX + 130, -300, 140), (SX + 30, 0, 20), 35),
    (cue("twist"), head_cam, head_tgt, 40, "cut"),                                            # cord grows
    (cue("each") - 0.01, head_cam, head_tgt, 40),
    (cue("each"), (SX - 260, -380, 120), (SX + 2500, 0, 0), 24, "cut"),                        # longer than 200 ft: cord recedes
    (cue("the3") - 0.01, (SX - 300, -500, 260), (SX + 3500, 0, 0), 24),
    (cue("the3"), (EX + 760, -330, 120), (EX + 330, 0, 0), 32, "cut"),                        # cords -> rope
    (T_BR0, (EX + 820, -420, 160), (EX + 300, 0, 0), 32),
    (T_CB, (EX + 840, -440, 170), (EX + 300, 0, 0), 32),
    (T_SIX, (EX + 700, -700, 420), (EX + 260, 290, 0), 26),                                 # six cables
    (cue("one") - 0.01, (EX + 760, -760, 460), (EX + 260, 290, 0), 26),
    (cue("one"), (EX2 + 8, -125, 14), (EX2, 0, -4), 45, "cut"),                              # one blade
    (cue("thousands") - 0.01, (EX2 + 10, -190, 30), (EX2, 0, -20), 45),
    (cue("thousands"), (XF + 300, -200, 70), (XF, 0, 0), 40, "cut"),                          # thousands share the load
    (cue("make") - 0.01, (XF + 260, -170, 60), (XF, 0, 0), 40),
    (cue("make"), (XL + 150, -2600, 60), (XL, 0, -120), 30, "cut"),                           # holds ~4,000 lb
    (cue("villagers") - 0.01, (XL + 50, -2400, 40), (XL, 0, -120), 30),
    (cue("villagers"), (0, -4600, 1100), (0, 0, -350), 20, "cut"),                             # cables dragged across
    (T_TIE - 0.01, (300, -4400, 1000), (0, 0, -350), 20),
    (T_TIE, (-1250, -900, 520), (-XA, 0, ZA), 24, "cut"),                                      # tied to the stone bases
    (cue("both") - 0.05, (-1000, -1100, 500), (-XA, 0, ZA), 24),
    (cue("both"), (1250, -900, 520), (XA, 0, ZA), 24, "cut"),
    (cue("the7") - 0.01, (1000, -1100, 500), (XA, 0, ZA), 24),
    (cue("the7"), (1500, -2500, 950), (0, 0, -150), 22, "cut"),                               # floor + handrails
    (cue("two2") - 0.01, (-300, -2500, 850), (0, 0, -150), 22),
    (cue("two2"), (0, -1700, 1500), (0, 0, fz0), 18, "cut"),                                  # fronts meet in the middle
    (cue("middle") - 0.2, (0, -900, 520), (0, 0, fz0), 20),
    (cue("four2"), (4200, -10500, 5200), (0, 1500, -200), 24, "cut"),                          # four communities, three days
    (cue("but") - 0.01, (3500, -10000, 4700), (0, 1500, -200), 24),
    (cue("but"), (260, -330, fz0 + 140), (0, 0, fz0 + 30), 35, "cut"),                         # grass doesn't last
    (T_CUT - 0.01, (200, -300, fz0 + 130), (0, 0, fz0 + 30), 35),
    (T_CUT, (-1350, -2300, 250), (1100, 0, -1100), 20, "cut"),                                   # cut loose, dropped into the river
    (T_GONE - 0.01, (-1300, -2400, 150), (900, 300, -1700), 20),
    (T_GONE, (-2700, -3400, 800), (0, 0, -400), 22, "cut"),                                    # 2020: no rebuild, old grey bridge
    (T_COL0 - 0.01, (-2300, -3100, 700), (0, 0, -400), 22),
    (T_COL0, (0, -2500, 350), (0, 0, -900), 18, "cut"),                                       # collapsed
    (T_CTA - 0.01, (0, -2700, 250), (0, 0, -1000), 18),
    (T_CTA, (-1700, -2700, 420), (0, 0, -260), 22, "cut"),                                     # CTA pull-out, rebuilt bridge
    (DUR, (-3300, -4900, 1300), (0, 0, -400), 22),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(22.0, 0.03 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
        if o_.data.type == "POINT":
            try: o_.visible_glossy = False
            except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type in ("MESH", "CURVE") and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("GoldGlow", "CyanGlow", "RedGlow", "WhiteGlow", "GhostRed", "Splash"):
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
else: fx.bake_rigid(F(T_AFALL), min(FRAMES, F(cue("a4") + 0.5)))

# ================= export cues, events and projected anchors for the typography =================
AP = {"bridge": (0, 0, fz0), "river": (0, -200, ZR + 20), "baseL": (-XA - 40, -150, 70), "baseR": (XA + 40, -150, 70),
      "floor": (-700, -45, floor_z(-700)), "handrail": (700, -62, rail_z(700)), "middle": (0, 0, fz0 + 40),
      "arch": (AX, -110, 700.0), "rope": (AX, 0, 20 - 420), "ichu": (SX, 0, 60), "bundle": (SX + 40, 0, 20), "cordhead": (SX, 0, 20),
      "cord": (EX + 300, -20, 0), "rope3": (EX + 300, -20, 0), "cable": (EX + 300, -20, 0), "blade": (EX2 + 20, 0, 4), "face": (XF, 0, 0),
      "block": (XL, -90, -200), "villages": (VILL[2][0], VILL[2][1], hfun(*VILL[2]) + 300), "road": (PX, 0, 0)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        if k == "cordhead": p_ = (cord_head(TS[fr - 1]), 0, 20)
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "falls": round(cue("falls"), 3), "road_bridges": RR(T_HUN, T_HUN + 0.9),
          "stones": [round(T_ST + 0.09 * k, 3) for k in range(11)], "centering": round(cue("support"), 3), "arch_fall": round(T_AFALL, 3),
          "rope_hang": round(cue("rope2"), 3), "hits": [round(h, 3) for h in HITS], "twist": round(cue("twist"), 3), "cord_run": RR(cue("each"), cue("feet") + 0.2),
          "cords_in": round(cue("twisted"), 3), "rope_done": round(T_RP, 3), "braid": RR(T_BR0, T_CB), "six": round(T_SIX, 3),
          "snap": round(T_SNAP, 3), "fibres": RR(cue("thousands"), cue("load") + 0.2), "load": round(T_LOAD, 3),
          "drag": RR(T_DRAG0, T_DRAG1), "tieL": round(cue("tie"), 3), "tieR": round(cue("both"), 3), "floor": RR(T_FL0, T_FL1), "rails": RR(T_RL0, T_RL1),
          "weave": RR(T_W0, T_W1), "villages": round(cue("four2"), 3), "age": RR(T_AGE0, T_AGE1), "cut": round(T_CUT, 3), "drop": round(T_DROP, 3),
          "splash": round(T_DROP + 0.75, 3), "old": round(T_OLD, 3), "collapse": RR(T_COL0, T_COL1), "cta": round(T_CTA, 3)}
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
