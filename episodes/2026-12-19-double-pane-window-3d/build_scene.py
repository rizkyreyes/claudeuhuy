# Why a window fogs up between the panes (3d-82): "Fog between your window panes can't be wiped off, because it's trapped inside a sealed box of glass."
# Two stations, cut between: (R) a room wall at the origin with two picture windows (A, B), both foggy between the panes; a cloth wipes A
# (the fog stays); later A's sealed glass unit slides out and a new clear one slides in (the frame stays). HDRI forest outside.
# (M) a giant insulated-glass-unit slice at x = MX, cut at x = MX: two thick glass panes, the gap (argon dots), the hollow aluminium spacer
# with holes and desiccant beads (rigid pour), the black primary seal (PIB) and the grey secondary sealant; the sun heats the gas, the panes
# bow out (shape key), at night they pull in; cracks open in the seal (red), humid air sneaks in (blue beads + particles), the desiccant
# fills (beads turn blue), droplets condense on the inner glass (Geometry Nodes scatter).
# Illustrative, not to scale (macro gap and glass drawn much thicker). Generic parts, no brand, no text, no people.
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
# ================= double-pane-window-3d: room with two windows + giant glass-unit slice =================
# =====================================================================================================
MX = 4000.0
ARGC = (0.30, 0.92, 1.0); WARMC = (1.0, 0.55, 0.18); WATC = (0.25, 0.62, 1.0); FOGC = (0.92, 0.95, 1.0)
def wins_of(fn):
    out = []; cur = None
    for t in TS:
        v = fn(t)
        if v and cur is None: cur = t
        if not v and cur is not None: out.append((cur, t)); cur = None
    if cur is not None: out.append((cur, DUR + 1))
    return out
def key_shape(o, kb_name, fn):
    """shape key value from fn(t), keyed only where it changes, linear."""
    kb = o.data.shape_keys.key_blocks[kb_name]
    prefs.keyframe_new_interpolation_type = "LINEAR"
    for t, v in fn_keys(fn):
        kb.value = v; kb.keyframe_insert("value", frame=F(t))
    linearize(o.data.shape_keys)

# ---------- events (all from words) ----------
T_CUT1 = cue("because")                        # room -> macro
T_ROOM2 = cue("thats")                         # macro -> room ("That's the fog")
LIFT, POUR, LIDDOWN = cue("inside2"), cue("desiccant"), cue("beads") + 0.3
T_REPL = cue("replace")
def bow(t):
    """+1 = panes bowed outward (warm), -1 = pulled in (cold)."""
    h, n, ev_, op = cue("heats"), cue("night"), cue("every"), cue("open")
    if t < h: return 0.0
    if t < n: return ease((t - h) / 1.3)
    if t < ev_: return 1.0 - 2.0 * ease((t - cue("cools")) / 1.5)
    if t < op + 0.6:
        env = 1.0 if t < op - 0.3 else 1.0 - ease((t - op + 0.3) / 0.9)
        return -math.cos(2 * math.pi * (t - ev_) / 1.1) * env
    b0, b1 = cue("breathes") - 0.3, cue("the16")
    if t < b0: return 0.0
    if t < b1 + 0.8:
        env = ease((t - b0) / 0.6) * (1.0 if t < b1 else 1.0 - ease((t - b1) / 0.8))
        return 0.45 * math.sin(2 * math.pi * (t - b0) / 2.6) * env
    return 0.0
def fog_A(t):
    d, c = cue("disappears"), cue("comes")
    if t < d: return 1.0
    if t < c: return 1.0 - ease((t - d) / 0.8)
    return ease((t - c) / 0.9)
DAY = (cue("sun") - 0.2, cue("night"))
NIGHT = (cue("night"), cue("every"))
CRACK_W = [(cue("failed"), cue("a2")), (cue("cracks"), DUR + 1)]
FOG_M = [(0, cue("a2")), (cue("condenses"), DUR + 1)]

# ================= materials =================
M_BACK, B_BACK = mat("MBackdrop", (0.025, 0.03, 0.04), rough=0.9, emit_rgb=(0.05, 0.07, 0.12))
glowc(B_BACK, [(0, 0.0, (0.05, 0.07, 0.12)), (DAY[0], 0.0, (0.05, 0.07, 0.12)), (DAY[0] + 0.5, 0.35, (0.30, 0.16, 0.06)), (DAY[1] - 0.2, 0.35, (0.30, 0.16, 0.06)),
               (DAY[1] + 0.4, 0.4, (0.03, 0.06, 0.16)), (NIGHT[1] - 0.2, 0.4, (0.03, 0.06, 0.16)), (NIGHT[1] + 0.3, 0.0, (0.05, 0.07, 0.12))])
M_FLOORM = mat("MFloor", (0.03, 0.035, 0.045), rough=0.25)[0]
def glass2(name, tint, edge):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*tint, 1); b.inputs["Roughness"].default_value = 0.04
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.5
    b.inputs["Emission Color"].default_value = (*edge, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
M_GL, B_GL = glass2("MacroGlass", (0.88, 0.96, 1.0), CYAN)
M_GLEDGE, B_GLEDGE = glass2("MacroGlassEdge", (0.55, 0.85, 0.72), (0.55, 1.0, 0.8)); B_GLEDGE.inputs["Emission Strength"].default_value = 0.08
M_ALU, B_ALU = mat("Aluminium", (0.80, 0.82, 0.85), rough=0.3, metallic=1.0, emit_rgb=GOLD)
M_HOLE = mat("Hole", (0.01, 0.01, 0.01), rough=0.9)[0]
M_PIB, B_PIB = mat("PIB", (0.025, 0.025, 0.03), rough=0.45, emit_rgb=GOLD)
M_SEC2, B_SEC2 = mat("Secondary", (0.20, 0.21, 0.23), rough=0.6, emit_rgb=GOLD)
M_DES, B_DES = mat("Desiccant", (0.93, 0.92, 0.88), rough=0.35, emit_rgb=WATC)
FULLC = (0.30, 0.52, 0.95)
def descol(t0, t1):
    c_in = B_DES.inputs["Base Color"]
    for t, rgb, e in ((0, (0.93, 0.92, 0.88), 0.0), (t0, (0.93, 0.92, 0.88), 0.0), (t1, FULLC, 0.5)):
        c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))
        B_DES.inputs["Emission Strength"].default_value = e; B_DES.inputs["Emission Strength"].keyframe_insert("default_value", frame=F(t))
descol(cue("breathes"), cue("full"))
M_ARG, B_ARG = emit_mat("ArgonDot", ARGC, 2.2)
glowc(B_ARG, [(0, 2.2, ARGC), (cue("heats") - 0.1, 2.2, ARGC), (cue("heats") + 0.6, 3.5, WARMC), (cue("night") - 0.1, 3.5, WARMC), (cue("cools") + 0.4, 1.5, (0.35, 0.55, 1.0)),
              (cue("every") - 0.1, 1.5, (0.35, 0.55, 1.0)), (cue("every") + 0.3, 2.2, ARGC)])
M_HEAT = emit_mat("HeatBead", (1.0, 0.42, 0.10), 6.0)[0]
M_MOIST = emit_mat("MoistBead", WATC, 4.0)[0]
M_CRACK, B_CRACK = emit_mat("Crack", RED, 0.0)
glow(B_CRACK, [(0, 0), (cue("failed") - 0.01, 0), (cue("failed") + 0.25, 7.0), (cue("a2") - 0.1, 7.0), (cue("a2"), 0), (cue("cracks") - 0.01, 0), (cue("cracks") + 0.3, 8.0),
               (cue("thats") - 0.5, 5.0)])
M_SUN = emit_mat("SunDisk", (1.0, 0.72, 0.30), 12.0)[0]
M_MOON = emit_mat("MoonDisk", (0.70, 0.82, 1.0), 4.0)[0]
def clear_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    N = m.node_tree.nodes
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); tr = N.new("ShaderNodeBsdfTransparent")
    m.node_tree.links.new(tr.outputs[0], out.inputs["Surface"]); return m
M_CLEAR = clear_mat("Invisible")
M_DROP, B_DROP = mat("Droplet", (0.92, 0.96, 1.0), rough=0.08, emit_rgb=FOGC); B_DROP.inputs["Transmission Weight"].default_value = 0.55
B_DROP.inputs["Emission Strength"].default_value = 0.35
def fog_mat(name, amt_keys, h):
    """fog between the panes: transparent -> misty white, heavier toward the bottom, blotchy; amount keyed."""
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.06; nz.inputs["Detail"].default_value = 8.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 1.6; nz2.inputs["Detail"].default_value = 2.0; L.new(tc.outputs["Object"], nz2.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    zg = N.new("ShaderNodeMapRange"); L.new(sep.outputs["Z"], zg.inputs[0]); zg.inputs[1].default_value = -h / 2; zg.inputs[2].default_value = h / 2
    zg.inputs[3].default_value = 1.0; zg.inputs[4].default_value = 0.45
    blot = N.new("ShaderNodeMapRange"); L.new(nz.outputs["Fac"], blot.inputs[0]); blot.inputs[1].default_value = 0.35; blot.inputs[2].default_value = 0.65
    blot.inputs[3].default_value = 0.45; blot.inputs[4].default_value = 1.0
    spec = N.new("ShaderNodeMapRange"); L.new(nz2.outputs["Fac"], spec.inputs[0]); spec.inputs[1].default_value = 0.3; spec.inputs[2].default_value = 0.7
    spec.inputs[3].default_value = 0.75; spec.inputs[4].default_value = 1.0
    amt = VALUE(nt, name + "Amt", amt_keys)
    fac = MATH(nt, "MULTIPLY", MATH(nt, "MULTIPLY", MATH(nt, "MULTIPLY", zg.outputs[0], blot.outputs[0]), spec.outputs[0]), amt)
    fac = MATH(nt, "MULTIPLY", fac, 0.92, clamp=True)
    pb = N.new("ShaderNodeBsdfPrincipled"); pb.inputs["Base Color"].default_value = (*FOGC, 1); pb.inputs["Roughness"].default_value = 0.6
    pb.inputs["Emission Color"].default_value = (*FOGC, 1); pb.inputs["Emission Strength"].default_value = 0.12
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(fac, mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(pb.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m

# ================= (M) the glass-unit slice =================
PT, G, A_BOW = 8.0, 22.0, 7.0                  # pane thickness, half gap, bow at mid height
ZB, ZT = -8.0, 308.0                           # unit bottom / top edge
XL = MX - 170.0                                # slice runs x XL..MX, cut face at x = MX (camera side)
box("MBack", MX - 430, MX - 420, -700, 700, -400, 760, M_BACK)
box("MFloor", MX - 420, MX + 500, -700, 700, -64, -60, M_FLOORM)
def bow_pane(name, y_in, y_out, sign, m_list, nz=60, edge_mi=1):
    """slab x XL..MX, y y_in..y_out, z ZB..ZT, nz rings; cut face (x = MX) gets material 1; shape key Bow pushes it sign*A at mid height."""
    bm = bmesh.new(); rings = []
    for i in range(nz + 1):
        z = ZB + (ZT - ZB) * i / nz
        rings.append([bm.verts.new((XL, y_in, z)), bm.verts.new((MX, y_in, z)), bm.verts.new((MX, y_out, z)), bm.verts.new((XL, y_out, z))])
    for a, b in zip(rings, rings[1:]):
        for k in range(4):
            f = bm.faces.new([a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]])
            if k == 1: f.material_index = edge_mi
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m_list)
    o.shape_key_add(name="Basis"); sk = o.shape_key_add(name="Bow"); sk.slider_min = -1.0; sk.slider_max = 1.0
    for i, v in enumerate(o.data.vertices):
        u = (v.co.z - ZB) / (ZT - ZB); sk.data[i].co.y = v.co.y + sign * A_BOW * math.sin(math.pi * u)
    key_shape(o, "Bow", bow)
    return o
PANE1 = bow_pane("PaneRoom", -G - PT, -G, -1, [M_GL, M_GLEDGE])
PANE2 = bow_pane("PaneOut", G, G + PT, +1, [M_GL, M_GLEDGE])
# spacer (bottom + top): hollow aluminium channel, open at the cut; lid with breather holes facing the gap
SY = G - 3.0
SPB = open_box("SpacerBot", XL, MX, -SY, SY, 0, 24, 1.5, M_ALU, open_=("right", "top"))
SPT = open_box("SpacerTop", XL, MX, -SY, SY, ZT - 8 - 24, ZT - 8, 1.5, M_ALU, open_=("right",))
def lid(name, z0, holes_up=True):
    bm = bmesh.new(); add_box(bm, XL, MX, -SY, SY, z0, z0 + 1.5)
    for k in range(26):
        for yy in (-5.0, 5.0):
            add_cyl(bm, 0.9, 0.3, "Z", (MX - 3.5 - 6.4 * k, yy, z0 + (1.6 if holes_up else -0.1)), seg=10, mi=1)
    return mesh_obj(name, bm, [M_ALU, M_HOLE])
LID = lid("SpacerLid", 22.5)
bake_loc(LID, lambda t: (0, 0, PW([(LIFT, 0), (LIFT + 0.5, 70), (LIDDOWN - 0.35, 70), (LIDDOWN, 0)])(t)))
windows(LID, [(0, LIFT + 0.5), (LIDDOWN - 0.36, DUR + 1)])
lid("SpacerTopLid", ZT - 8 - 24 - 0.1, holes_up=False)
glow(B_ALU, [(0, 0)] + pulse(cue("spacer"), 1.4, hold=0.9) + pulse(cue("close"), 1.2, hold=0.4))
# seals: primary (black PIB strips between spacer and glass), secondary (grey sealant under / over the spacer)
for nm, z0, z1 in (("Bot", 1.0, 23.0), ("Top", ZT - 8 - 23, ZT - 8 - 1)):
    box(f"PIB{nm}R", XL, MX, -G, -SY, z0, z1, M_PIB); box(f"PIB{nm}O", XL, MX, SY, G, z0, z1, M_PIB)
box("SecBot", XL, MX, -G, G, ZB, 0, M_SEC2); box("SecTop", XL, MX, -G, G, ZT - 8, ZT, M_SEC2)
glow(B_PIB, [(0, 0)] + pulse(cue("sticky"), 1.2, hold=0.7) + pulse(cue("close"), 1.0, hold=0.4) + pulse(cue("stretched"), 1.0, hold=1.2))
glow(B_SEC2, [(0, 0)] + pulse(cue("second"), 0.5, hold=0.7) + pulse(cue("close"), 0.4, hold=0.4))
# desiccant: static fill (deep part + near part before the pour), the rigid pour near the cut
DR = 2.2
def bead_fill(name, x0, x1, top_z=21.0, sp=4.5, jitter=0.5):
    bm = bmesh.new(); random.seed(hash(name) % 1000)
    x = x0
    while x < x1:
        for yy in [(-SY + 1.5 + DR + j * sp) for j in range(int((2 * SY - 3 - 2 * DR) / sp) + 1)]:
            z = 1.5 + DR
            while z < top_z:
                r_ = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=DR * random.uniform(0.85, 1.0))
                bmesh.ops.translate(bm, verts=r_["verts"], vec=(x + random.uniform(-jitter, jitter), yy + random.uniform(-jitter, jitter), z + random.uniform(-jitter, jitter)))
                z += sp * 0.9
        x += sp
    o = mesh_obj(name, bm, M_DES)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
DES_FAR = bead_fill("DesFar", XL + 3, MX - 42)
DES_NEAR = bead_fill("DesNear", MX - 40, MX - 2.5); windows(DES_NEAR, [(0, LIFT + 0.4)])
bead_fill("DesTop", XL + 3, MX - 2.5).location = (0, 0, ZT - 8 - 24)
WALL_END = box("PourEnd", MX - 0.2, MX + 3, -SY, SY, 0, 120, M_ALU); WALL_END.hide_render = True
WALL_IN = box("PourIn", MX - 43, MX - 41, -SY, SY, 0, 120, M_ALU); WALL_IN.hide_render = True
WALL_SIDE = [box("PourSideR", MX - 43, MX, -SY - 2, -SY + 1.5, 20, 120, M_ALU), box("PourSideO", MX - 43, MX, SY - 1.5, SY + 2, 20, 120, M_ALU)]
for w_ in WALL_SIDE: w_.hide_render = True
RIG = []; random.seed(5)
bme = sphere_mesh("DesMe", DR, 2)
for k in range(110):
    o = obj_from(f"Des{k}", bme, M_DES)
    o.location = (MX - 38 + random.uniform(0, 34), random.uniform(-SY + 4, SY - 4), 32 + k * 0.9 + random.uniform(0, 6)); RIG.append(o)
fx.rigid(RIG, passive=[SPB, WALL_END, WALL_IN] + WALL_SIDE, mass=0.002, friction=0.5, bounce=0.15)
for o in RIG:
    try:
        o.rigid_body.collision_shape = "SPHERE"
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=1); o.rigid_body.keyframe_insert("kinematic", frame=F(POUR) - 1)
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(POUR))
    except Exception as e: print("[fx] kinematic bead", e)
    windows_r(o, [(POUR - 0.05, DUR + 1)])
# argon (gas fill) dots: drift in the gap; faster + orange on the warm day, slower + blue at night
def gas_speed(t):
    if DAY[0] + 2.0 <= t < DAY[1]: return 2.6
    if NIGHT[0] <= t < NIGHT[1]: return 0.45
    return 1.0
PH = integ(gas_speed)
def ph(t): return PH[min(FRAMES - 1, int(round(t * FPS)))]
random.seed(11); ARGON = []
dme = sphere_mesh("ArgMe", 1.3, 1); dme.materials.append(M_ARG)
T_ARG = cue("argon")
for k in range(110):
    p0 = Vector((MX - random.uniform(3, 150), random.uniform(-G + 9, G - 9), random.uniform(30, 278)))
    w = [random.uniform(0.6, 1.4) for _ in range(3)]; f_ = [random.uniform(0, 6.28) for _ in range(3)]
    o = obj_from(f"Ar{k}", dme)
    bake_loc(o, lambda t, p0=p0, w=w, f_=f_: (p0.x + 4 * math.sin(w[0] * ph(t) + f_[0]), p0.y + 2.5 * math.sin(w[1] * ph(t) + f_[1]), p0.z + 5 * math.sin(w[2] * ph(t) + f_[2])))
    ti = T_ARG + 0.004 * k
    bake_scale(o, lambda t, ti=ti: (1.0 if t < cue("a2") else pop(t, ti, 0.3),) * 3)
    windows(o, [(0, cue("a2")), (ti - 0.02, DUR + 1)]); ARGON.append(o)
# gas leaking out through the crack (stake beat)
CRY = G - 1.2
CRACK_PTS = [(MX + 0.25, CRY + 0.6, ZB - 0.2), (MX + 0.25, CRY - 0.4, -4.5), (MX + 0.25, CRY + 0.5, -1.0), (MX + 0.25, CRY - 0.5, 4.0), (MX + 0.25, CRY + 0.3, 9.0),
             (MX + 0.25, CRY - 0.6, 14.0), (MX + 0.25, CRY + 0.4, 19.0), (MX + 0.25, CRY - 0.3, 23.2)]
for ci, dy in enumerate((0.0, -1.1)):
    cr = poly_obj(f"Crack{ci}", [Vector(p) + Vector((0, dy, 0)) for p in CRACK_PTS], 0.42 if ci == 0 else 0.3, M_CRACK, seg=6)
    windows(cr, CRACK_W)
LEAK = Path(chaikin([Vector((MX - 5, G - 7, 34)), Vector((MX + 1.0, CRY, 24))] + [Vector(p) + Vector((0.8, 0, 0)) for p in reversed(CRACK_PTS)] +
                    [Vector((MX + 1.0, CRY + 4, ZB - 8)), Vector((MX + 1.0, CRY + 14, ZB - 30))], 2))
beads("Leak", LEAK, 10, 1.4, M_ARG, [(cue("gas"), cue("a2"))], 22.0)
# heat crossing the panes: fast through glass, slow across the gas
def heat_y(t0):
    ys, y = [], -G - PT - 10
    for t in TS:
        ys.append(y)
        if t >= t0: y += (14.0 if -G < y < G else 75.0) / FPS
    return ys
for k in range(5):
    o = obj_from(f"Heat{k}", sphere_mesh(f"HeatMe{k}", 1.9, 2)); o.data.materials.append(M_HEAT)
    t0 = cue("slows") - 0.2 + 0.28 * k; YS = heat_y(t0)
    bake_loc(o, lambda t, k=k, YS=YS: (MX - 4, YS[min(FRAMES - 1, int(round(t * FPS)))], 120 + 16 * k))
    windows(o, [(t0, LIFT)])
# moisture: a few dots soaked into the spacer holes (desiccant beat), humid air in through the cracks, then condensing on the glass
def hole(k): return Vector((MX - 3.5 - 6.4 * (k % 4), 5.0 if k % 2 else -5.0, 24.5))
random.seed(21)
for k in range(6):
    p0 = Vector((MX - random.uniform(3, 30), random.uniform(-12, 12), random.uniform(45, 95))); p1 = hole(k)
    o = obj_from(f"Soak{k}", sphere_mesh(f"SoakMe{k}", 1.5, 2)); o.data.materials.append(M_MOIST)
    t0 = cue("moisture") - 0.1 + 0.12 * k
    bake_loc(o, lambda t, p0=p0, p1=p1, t0=t0: tuple(p0.lerp(p1, ease((t - t0) / 1.1))))
    windows(o, [(t0, t0 + 1.15)])
IN_PTS = [Vector((MX + 1.0, CRY + 16, ZB - 34)), Vector((MX + 1.0, CRY + 4, ZB - 8))] + [Vector(p) + Vector((0.8, 0, 0)) for p in CRACK_PTS] + [Vector((MX + 1.0, CRY - 4, 28))]
INP = Path(chaikin(IN_PTS + [Vector((MX - 4, 6, 30)), hole(1) + Vector((0, 0, 1))], 2))
beads("Humid", INP, 14, 1.4, M_MOIST, [(cue("sneaks") - 0.2, cue("full"))], 30.0)
random.seed(31)
for k in range(12):
    side = -1 if k % 2 else 1
    tgt = Vector((MX - random.uniform(2, 22), side * (G - 1.4), random.uniform(40, 170)))
    pth = Path(chaikin(IN_PTS + [Vector((MX - 3, side * 6, 45)), tgt], 2))
    o = obj_from(f"Cond{k}", sphere_mesh(f"CondMe{k}", 1.5, 2)); o.data.materials.append(M_MOIST)
    t0 = cue("then2") + 0.15 * k
    bake_loc(o, lambda t, pth=pth, t0=t0: tuple(pth.at(pth.L * ease((t - t0) / 1.9))))
    windows(o, [(t0, cue("condenses") + 0.6)])
# condensation droplets on the inner faces (Geometry Nodes scatter on two bowed host sheets)
DROPO = obj_from("DropletShape", sphere_mesh("DropMe", 1.1, 2), M_DROP, (0, 0, -900)); DROPO.scale = (1.0, 0.35, 1.0)
HOSTS = []
for nm, y0, sign, rot in (("HostRoom", -G + 0.25, -1, 90), ("HostOut", G - 0.25, 1, -90)):
    bm = bmesh.new(); rows = []
    for i in range(41):
        z = 28 + (ZT - 8 - 28 - 26) * i / 40
        rows.append([bm.verts.new((XL + 2, y0, z)), bm.verts.new((MX - 0.5, y0, z))])
    for a, b in zip(rows, rows[1:]): bm.faces.new([a[0], a[1], b[1], b[0]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    h = mesh_obj(nm, bm, M_CLEAR)
    h.shape_key_add(name="Basis"); sk = h.shape_key_add(name="Bow"); sk.slider_min = -1.0
    for i, v in enumerate(h.data.vertices):
        sk.data[i].co.y = v.co.y + sign * A_BOW * math.sin(math.pi * (v.co.z - ZB) / (ZT - ZB))
    key_shape(h, "Bow", bow)
    fx.scatter(h, DROPO, density=0.05, scale_min=0.35, scale_max=1.3, seed=3 if sign > 0 else 8)
    windows(h, FOG_M); HOSTS.append(h)
# humid outside air drifting toward the cracks (particles)
HE = box("HumidEmitter", MX - 50, MX + 4, G - 2, G + 26, -42, -41, M_CLEAR)
pmh = fx.particles(HE, "dust", F(cue("humid") - 0.3), F(cue("full")), count=260)
if pmh:
    ps = pmh.particle_system.settings; ps.particle_size = 0.55; ps.normal_factor = 9.0; ps.lifetime = 75; ps.effector_weights.gravity = -0.01
    ps.instance_object.data.materials[0] = emit_mat("HumidMist", (0.55, 0.80, 1.0), 2.5)[0]
EMITTERS = [HE]
# sun (warm day) and moon (night)
SUNO = obj_from("Sun", sphere_mesh("SunMe", 24, 3), M_SUN, (MX - 330, -175, 300)); windows(SUNO, [DAY])
bake_scale(SUNO, lambda t: (pop(t, DAY[0], 0.35),) * 3)
MOONO = obj_from("Moon", sphere_mesh("MoonMe", 15, 3), M_MOON, (MX - 330, -175, 300)); windows(MOONO, [NIGHT])
bake_scale(MOONO, lambda t: (pop(t, NIGHT[0], 0.35),) * 3)

# ================= (R) the room: two picture windows =================
fx.hdri("forest", strength=1.1, rotation_deg=120.0, show_background=True)
M_WALLP = mat("WallPaint", (0.78, 0.74, 0.68), rough=0.85)[0]
M_VINYL, B_VINYL = mat("Vinyl", (0.93, 0.93, 0.91), rough=0.35, emit_rgb=GOLD)
M_VINYLB = mat("VinylB", (0.93, 0.93, 0.91), rough=0.35)[0]
M_TRIM = mat("Trim", (0.96, 0.96, 0.95), rough=0.4)[0]
M_WOOD = mat("Floor", (0.48, 0.33, 0.20), rough=0.45, noise=0.4)[0]
M_SNOW = mat("Snow", (0.92, 0.94, 0.97), rough=0.6, noise=0.05)[0]
M_RGL = glass2("RoomGlass", (0.97, 0.99, 1.0), CYAN)[0]
M_SPC = mat("SpacerRoom", (0.70, 0.72, 0.75), rough=0.3, metallic=1.0)[0]
M_CLOTH = mat("Cloth", (0.15, 0.42, 0.85), rough=0.95, noise=2.0)[0]
CA, CB, WZ, WW, WH = -65.0, 65.0, 155.0, 90.0, 130.0
Z0, Z1 = WZ - WH / 2, WZ + WH / 2
WT = 13.5                                       # wall thickness (room face at y = 0)
box("Floor", -300, 300, -500, 0, -3, 0, M_WOOD)
box("Ceiling", -300, 300, -500, WT, 280, 284, M_TRIM)
for nm, a in (("WallL", (-300, CA - WW / 2)), ("WallM", (CA + WW / 2, CB - WW / 2)), ("WallR", (CB + WW / 2, 300))):
    box(nm, a[0], a[1], 0, WT, 0, 280, M_WALLP)
for c in (CA, CB):
    box(f"WallBelow{c}", c - WW / 2, c + WW / 2, 0, WT, 0, Z0, M_WALLP); box(f"WallAbove{c}", c - WW / 2, c + WW / 2, 0, WT, Z1, 280, M_WALLP)
box("SideWallL", -300, -296, -500, WT, 0, 280, M_WALLP)
box("Outside", -3000, 3000, WT + 1, 6000, -8, -5, M_SNOW)
def frame(nm, c, m_):
    fw = 6.0; parts = []
    for a in ((c - WW / 2, c + WW / 2, 1, 13, Z0, Z0 + fw), (c - WW / 2, c + WW / 2, 1, 13, Z1 - fw, Z1),
              (c - WW / 2, c - WW / 2 + fw, 1, 13, Z0, Z1), (c + WW / 2 - fw, c + WW / 2, 1, 13, Z0, Z1)):
        parts.append(box(f"{nm}Frame{len(parts)}", *a, m_))
    for a in ((c - WW / 2 - 8, c + WW / 2 + 8, -1.5, 0, Z1, Z1 + 8), (c - WW / 2 - 8, c - WW / 2, -1.5, 0, Z0 - 10, Z1), (c + WW / 2, c + WW / 2 + 8, -1.5, 0, Z0 - 10, Z1)):
        box(f"{nm}Casing{len(parts)}", *a, M_TRIM)
    box(f"{nm}Stool", c - WW / 2 - 10, c + WW / 2 + 10, -12, 1, Z0 - 3.5, Z0, M_TRIM)
    box(f"{nm}Apron", c - WW / 2 - 6, c + WW / 2 + 6, -1.2, 0, Z0 - 14, Z0 - 3.5, M_TRIM)
frame("A", CA, M_VINYL); frame("B", CB, M_VINYLB)
glow(B_VINYL, [(0, 0)] + pulse(cue("whole"), 1.2, hold=0.8))
def unit(nm, c, fog_keys):
    """sealed glass unit (two panes, aluminium spacer ring, fog sheet), parented to an empty at its centre."""
    root = empty(nm, (c, 0, WZ)); gw, gh = WW / 2 - 4.5, WH / 2 - 4.5
    for nm2, y0, y1 in (("In", 7.4, 7.7), ("Out", 9.0, 9.3)):
        par(box(f"{nm}{nm2}", -gw, gw, y0, y1, -gh, gh, M_RGL), root)
    sw = 2.7
    for a in ((-gw, gw, -gh, -gh + sw), (-gw, gw, gh - sw, gh), (-gw, -gw + sw, -gh, gh), (gw - sw, gw, -gh, gh)):
        par(box(f"{nm}Spc{a[0]:.0f}{a[2]:.0f}", a[0], a[1], 7.72, 8.98, a[2], a[3], M_SPC), root)
    if fog_keys:
        par(box(f"{nm}Fog", -gw + sw, gw - sw, 8.3, 8.36, -gh + sw, gh - sw, fog_mat(f"{nm}FogM", fog_keys, 2 * gh)), root)
    return root
UA = unit("UnitA", CA, fn_keys(fog_A)); UB_ = unit("UnitB", CB, [(0, 1.7)]); UN = unit("UnitNew", CA, None)
def slide_out(t):
    a = T_REPL - 0.45
    if t < a: return (CA, 0, WZ)
    u = ease((t - a) / 0.75); return (CA, -70 * u, WZ - 12 * u)
def slide_in(t):
    a = T_REPL + 0.35
    u = 1 - ease((t - a) / 0.9); return (CA, -70 * u, WZ - 12 * u)
bake_loc(UA, slide_out); bake_scale(UA, lambda t: (1.0 - 0.06 * ease((t - T_REPL + 0.6) / 0.15),) * 3)
bake_loc(UN, slide_in); bake_scale(UN, lambda t: (0.94 + 0.06 * ease((t - T_REPL - 1.15) / 0.2),) * 3)
windows(UA, [(0, T_REPL + 0.32)]); windows(UN, [(T_REPL + 0.33, DUR + 1)])
# the cloth that tries to wipe the fog off (hook)
CL_ = rbox("Cloth", -11, 11, -1.4, 1.4, -8, 8, 1.2, M_CLOTH)
CLK = [(0.0, (CA - 22, 5.6, 178)), (0.55, (CA + 22, 5.6, 170)), (1.1, (CA - 20, 5.6, 154)), (1.65, (CA + 22, 5.6, 142)), (2.2, (CA - 4, 5.6, 160)),
       (2.7, (CA + 6, -40, 140)), (3.2, (CA + 70, -90, 110))]
def cloth_loc(t):
    for (t0, p0), (t1, p1) in zip(CLK, CLK[1:]):
        if t <= t1: return tuple(Vector(p0).lerp(Vector(p1), ease((t - t0) / (t1 - t0))))
    return CLK[-1][1]
bake_loc(CL_, cloth_loc); bake_rot(CL_, lambda t: (0, 0.25 * math.sin(t * 5.0), 0)); windows(CL_, [(0, T_CUT1)])
# plant on B's sill (room life), radiator under A
box("PotB", CB + 24, CB + 36, -10, -0.5, Z0, Z0 + 12, mat("Pot", (0.72, 0.42, 0.28), rough=0.7)[0])
obj_from("Leaves", sphere_mesh("LeafMe", 9, 2), mat("Leaves", (0.18, 0.42, 0.18), rough=0.7, noise=0.8)[0], (CB + 30, -5, Z0 + 20))
for i in range(9):
    box(f"Rad{i}", CA - 36 + i * 8, CA - 31 + i * 8, -14, -6, 18, 72, mat("Radiator", (0.90, 0.90, 0.88), rough=0.4)[0] if i == 0 else bpy.data.materials["Radiator"])

# ================= lights =================
area("RRoom", (0, -320, 270), 260, 1.6e5, (1.0, 0.92, 0.82), (0, 0, 140))
area("RFill", (-250, -250, 120), 200, 6.0e4, (0.85, 0.90, 1.0), (CA, 0, 150))
area("RWin", (0, 220, 230), 300, 2.0e5, (0.85, 0.92, 1.0), (0, 0, 150))
area("MKey", (MX + 260, -260, 260), 220, 2.4e5, (1.0, 0.96, 0.92), (MX - 40, 0, 120))
area("MRim", (MX - 220, 260, 220), 200, 1.4e5, (0.70, 0.82, 1.0), (MX - 40, 0, 120))
MLOW, _ = area("MLow", (MX + 160, 40, 30), 80, 2.5e4, (0.9, 0.95, 1.0), (MX, 0, 10)); MLOW.visible_glossy = False
_, LSUN = area("MSunL", (MX - 300, -60, 420), 200, 0.0, (1.0, 0.70, 0.35), (MX - 40, 0, 150))
light_keys(LSUN, [(0, 0), (DAY[0], 0), (DAY[0] + 0.5, 3.2e5), (DAY[1] - 0.2, 3.2e5), (DAY[1] + 0.3, 0)])
_, LNIGHT = area("MNightL", (MX - 300, 120, 420), 200, 0.0, (0.45, 0.60, 1.0), (MX - 40, 0, 150))
light_keys(LNIGHT, [(0, 0), (NIGHT[0], 0), (NIGHT[0] + 0.4, 1.6e5), (NIGHT[1] - 0.2, 1.6e5), (NIGHT[1] + 0.3, 0)])
fx.glare(threshold=1.0, strength=0.35, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
M_ = lambda x, y, z: (MX + x, y, z)
WIDE = (M_(300, -175, 165), M_(-45, 0, 150), 33)
EDGE = (M_(78, -58, 22), M_(-10, 0, 8), 35)
SHOTS = [
    (0.0, (CA + 6, -118, 160), (CA, 8, 158), 30),                                      # hook: the cloth wipes, the fog stays
    (cue("cant"), (CA + 4, -102, 159), (CA, 8, 158), 30),
    (T_CUT1, M_(290, -190, 170), M_(-45, 0, 150), 33, "cut"),                           # sealed box of glass, fog inside
    (cue("it"), M_(230, -150, 150), M_(-40, 0, 140), 33),
    (cue("failed") - 0.9, EDGE[0], EDGE[1], EDGE[2], "cut"),                              # the seal has failed, gas leaks out
    (cue("a2") - 0.01, M_(70, -52, 18), M_(-10, 0, 6), 35),
    (cue("a2"), M_(320, -150, 160), M_(-45, 0, 150), 33, "cut"),                        # two sheets of glass, a gap
    (cue("around") - 0.01, M_(300, -195, 158), M_(-45, 0, 150), 33),
    (cue("around"), M_(95, -70, 34), M_(-12, 0, 12), 35, "cut"),                        # the spacer
    (cue("the6") - 0.01, M_(82, -60, 30), M_(-10, 0, 12), 35),
    (cue("the6"), M_(150, -95, 170), M_(-40, 0, 150), 33, "cut"),                       # gas fill + heat slowed in the gap
    (LIFT - 0.01, M_(135, -85, 165), M_(-40, 0, 148), 33),
    (LIFT, M_(70, -46, 58), M_(-14, 0, 16), 33, "cut"),                                 # the desiccant pour
    (cue("then") - 0.01, M_(62, -40, 48), M_(-12, 0, 14), 33),
    (cue("then"), M_(62, -48, 2), M_(-6, 0, 6), 35, "cut"),                             # seals: sticky rubber + second layer
    (cue("now") - 0.01, M_(56, -44, 4), M_(-6, 0, 6), 35),
    (cue("now"), WIDE[0], WIDE[1], WIDE[2], "cut"),                                     # sun: panes bow out, night: pull in
    (cue("every") - 0.01, M_(330, -190, 170), M_(-45, 0, 150), 32),
    (cue("every"), EDGE[0], EDGE[1], EDGE[2], "cut"),                                   # stretched every day, cracks
    (cue("now2") - 0.01, M_(66, -50, 16), M_(-10, 0, 8), 35),
    (cue("now2"), M_(190, -40, 40), M_(-20, 10, 20), 33, "cut"),                        # the window breathes: humid air in
    (cue("the16") - 0.01, M_(170, -30, 36), M_(-20, 10, 18), 33),
    (cue("the16"), M_(66, -36, 46), M_(-12, 0, 14), 33, "cut"),                         # desiccant full (blue)
    (cue("then2") - 0.01, M_(60, -32, 42), M_(-12, 0, 14), 33),
    (cue("then2"), M_(170, -105, 120), M_(-25, 0, 100), 33, "cut"),                     # nowhere to go: condenses on the glass
    (T_ROOM2 - 0.01, M_(150, -92, 110), M_(-25, 0, 100), 33),
    (T_ROOM2, (CA + 4, -132, 158), (CA, 8, 157), 30, "cut"),                            # that's the fog; comes and goes
    (cue("the21") - 0.01, (CA + 2, -140, 157), (CA, 8, 156), 30),
    (cue("the21"), (CA + 10, -205, 150), (CA, 0, 150), 30, "cut"),                      # replace the sealed glass unit, frame stays
    (cue("do") - 0.01, (CA + 14, -220, 150), (CA, 0, 150), 30),
    (cue("do"), (0, -290, 150), (0, 8, 152), 28, "cut"),                                # CTA: both windows, pull back
    (DUR, (0, -360, 152), (0, 8, 152), 28),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(2.8, min(11.0, 0.035 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
else: fx.bake_rigid(max(1, F(POUR) - 3), min(FRAMES, F(POUR + 3.0)))
print("[fx] fluid not used: there is no liquid in this story (humid air + condensation); droplets are a Geometry Nodes scatter, see run-log")

# ================= export =================
AP = {"glassA": (CA + 20, 7, 185), "frameA": (CA + WW / 2 - 3, 0, WZ - 20), "unitB": (CB - 20, 7, 185),
      "pane1": (MX, -G - PT / 2, 200), "pane2": (MX, G + PT / 2, 200), "gap": (MX, 0, 210), "spacer": (MX, -SY + 0.8, 12), "desiccant": (MX - 2, 0, 9),
      "pib": (MX, SY + 1.5, 12), "secondary": (MX, -8, -4), "crack": (MX, CRY, 4), "holes": (MX - 4, 5, 25), "glassin": (MX - 8, G - 1, 120),
      "sun": (MX - 330, -175, 300)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "pour": round(POUR, 3), "lid": [round(LIFT, 3), round(LIDDOWN, 3)], "day": [round(x, 3) for x in DAY],
          "night": [round(x, 3) for x in NIGHT], "cracks": [[round(a, 3), round(min(b, DUR), 3)] for a, b in CRACK_W], "replace": round(T_REPL, 3),
          "fog_gone": round(cue("disappears"), 3), "fog_back": round(cue("comes"), 3), "condense": round(cue("condenses"), 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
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
