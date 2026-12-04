# What's inside your microwave (3d-90): "The tiny holes in your microwave door are a wall."
# Stations: (K) kitchen at the origin: a countertop microwave with a perforated door window, lit cavity, spinning plate + bowl;
# (X) the same microwave cut open, 5x scale, at x = XX: cavity, turntable, control compartment (HV transformer, capacitor, magnetron with fins),
# waveguide to the cavity, standing-wave hot/cold spots, door with two latch hooks + two interlock switches; (M) a giant magnetron cut in half
# at x = MX (glowing cathode filament, anode ring of vanes/chambers, two ring magnets, cooling fins, antenna, electron spokes);
# (W) water molecules in food at x = WX flipping with the field; (D) the door mesh macro at x = DX (a 12 cm wave bouncing off, light passing).
# Illustrative, not to scale. Generic parts, no brand, no numerals, no people. 1 unit = 1 cm.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--no-rigid-bake]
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
# ================= microwave-magnetron-3d =================
# =====================================================================================================
EXT = fx.extensions()
XX, MX, WX, DX = 3000.0, -3000.0, 6000.0, 9000.0
DEG = math.radians
WAVEC = (0.30, 0.92, 1.0)          # microwaves (cyan)
ELEC = (1.0, 0.80, 0.22)           # power (gold)
ELECTRON = (0.55, 0.75, 1.0)       # electrons (blue-white)
HOTC = (1.0, 0.35, 0.08)
def iv(t, a, b): return a <= t < b
def clamp01(x): return max(0.0, min(1.0, x))
def emat(name, rgb, s):
    m, b = mat(name, (0.02, 0.02, 0.02), rough=0.5, emit_rgb=rgb); b.inputs["Emission Strength"].default_value = s; return m, b
def zrot(o, fn):
    o.rotation_mode = "XYZ"; bake(o, "rotation_euler", 2, [fn(t) for t in TS])
def yrot(o, fn):
    o.rotation_mode = "XYZ"; bake(o, "rotation_euler", 1, [fn(t) for t in TS])
def helix(name, R, r, z0, z1, turns, m_, seg=10):
    n = int(turns * 24)
    pts = [Vector((R * math.cos(2 * math.pi * turns * i / n), R * math.sin(2 * math.pi * turns * i / n), z0 + (z1 - z0) * i / n)) for i in range(n + 1)]
    o = mesh_obj(name, sweep_bm(pts, [r] * len(pts), seg, cap=True), m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def mesh_mat(name, metal_rgb, scale, light_behind=0.0):
    """perforated metal screen: checker mask, holes transparent"""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    b.inputs["Base Color"].default_value = (*metal_rgb, 1); b.inputs["Metallic"].default_value = 0.8; b.inputs["Roughness"].default_value = 0.4
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(mp.outputs[0], sep.inputs[0])
    def holes(a, b_):
        sa = MATH(nt, "SINE", MATH(nt, "MULTIPLY", a, 2 * math.pi)); sb = MATH(nt, "SINE", MATH(nt, "MULTIPLY", b_, 2 * math.pi))
        return MATH(nt, "GREATER_THAN", MATH(nt, "MULTIPLY", MATH(nt, "ABSOLUTE", sa), MATH(nt, "ABSOLUTE", sb)), 0.30)
    hole = holes(sep.outputs["X"], sep.outputs["Z"])
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(hole, mx.inputs[0]); L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "HASHED"
    except Exception: pass
    return m, b

# ---------- materials ----------
M_SEC = mat("Section", (0.85, 0.30, 0.18), rough=0.5)[0]
M_PIPEIN = mat("PipeInside", (0.10, 0.08, 0.07), rough=0.5)[0]
M_CASE, B_CASE = mat("MicroCase", (0.12, 0.12, 0.13), rough=0.35, metallic=0.6, emit_rgb=GOLD)
M_CAVITY = mat("CavityWall", (0.78, 0.79, 0.80), rough=0.35, metallic=0.5, noise=2.0)[0]
M_PANEL = mat("ControlPanel", (0.06, 0.06, 0.07), rough=0.15)[0]
M_BUTTON = mat("Button", (0.25, 0.26, 0.28), rough=0.4)[0]
M_DISPLAY, B_DISPLAY = emat("Display", (0.35, 1.0, 0.55), 1.2)
M_MESH, B_MESH = mesh_mat("DoorMesh", (0.10, 0.10, 0.11), 1.6)
M_MESHBIG, B_MESHBIG = mesh_mat("DoorMeshMacro", (0.55, 0.56, 0.58), 0.10)
M_PLATE = glass_mat("GlassPlate", (0.92, 0.97, 0.95), 0.05)[0]
M_BOWL = mat("Bowl", (0.92, 0.90, 0.85), rough=0.2)[0]
M_SOUP, B_SOUP = mat("Soup", (0.75, 0.32, 0.08), rough=0.25, emit_rgb=HOTC)
M_IRON = mat("IronCore", (0.30, 0.30, 0.32), rough=0.5, metallic=0.8, noise=4.0)[0]
M_COPPER, B_COPPER = mat("CopperCoil", (0.78, 0.42, 0.22), rough=0.3, metallic=1.0, emit_rgb=GOLD)
M_CAP = mat("Capacitor", (0.55, 0.57, 0.60), rough=0.3, metallic=0.8)[0]
M_FIN = mat("CoolingFin", (0.82, 0.83, 0.85), rough=0.3, metallic=0.9)[0]
M_MAGNET, B_MAGNET = mat("Magnet", (0.20, 0.20, 0.22), rough=0.7, emit_rgb=RED)
M_ANODE, B_ANODE = mat("AnodeCopper", (0.80, 0.45, 0.25), rough=0.25, metallic=1.0, emit_rgb=WAVEC)
M_ANODEC = mat("AnodeCut", (0.95, 0.62, 0.42), rough=0.25, metallic=1.0)[0]
M_FILAMENT, B_FILAMENT = emat("Filament", (1.0, 0.55, 0.15), 0.0)
M_CERAMIC = mat("Ceramic", (0.90, 0.88, 0.84), rough=0.4)[0]
M_WG, B_WG = mat("Waveguide", (0.70, 0.71, 0.73), rough=0.35, metallic=0.9, emit_rgb=WAVEC)
M_SWITCH, B_SWITCH = mat("Switch", (0.05, 0.05, 0.05), rough=0.4, emit_rgb=GOLD)
M_HOOK, B_HOOK = mat("LatchHook", (0.88, 0.88, 0.86), rough=0.3, emit_rgb=GOLD)
M_COUNTER = mat("Countertop", (0.30, 0.29, 0.28), rough=0.25, noise=6.0)[0]
M_CAB = mat("Cabinet", (0.86, 0.85, 0.82), rough=0.45)[0]
M_WALLK = mat("KitchenWall", (0.80, 0.82, 0.80), rough=0.8)[0]
M_TILE = mat("Backsplash", (0.92, 0.92, 0.90), rough=0.15)[0]
M_TABLE = mat("Table", (0.08, 0.07, 0.065), rough=0.35)[0]
M_BACK = mat("Backdrop", (0.025, 0.03, 0.04), rough=0.85)[0]
M_OXY = mat("Oxygen", (0.85, 0.12, 0.10), rough=0.3)[0]
M_HYD = mat("Hydrogen", (0.92, 0.92, 0.95), rough=0.3)[0]
M_BROTH, B_BROTH = mat("Broth", (0.20, 0.09, 0.03), rough=0.5, emit_rgb=HOTC)
M_WAVE, B_WAVE = emat("WaveGlow", WAVEC, 4.0)
M_WAVE2, B_WAVE2 = emat("WaveReflect", WAVEC, 2.0)
M_LIGHTW, B_LIGHTW = emat("LightWave", (1.0, 0.85, 0.45), 4.0)
M_EB = emat("ElectronBead", ELECTRON, 5.0)[0]
M_PB = emat("PowerBead", ELEC, 4.0)[0]
M_HOT, B_HOT = emat("HotSpot", HOTC, 0.0)
M_ARROWF, B_ARROWF = emat("FieldArrow", WAVEC, 3.0)
M_RULER, B_RULER = emat("Ruler", GOLD, 3.0)
M_DRIP = mat("Drip", (0.80, 0.90, 1.0), rough=0.05)[0]
M_CRUMB = mat("Crumb", (0.60, 0.55, 0.45), rough=0.8)[0]

# ---------- timing ----------
T_OPEN = cue("opens")                                # door opens, power cut
POWER = lambda t: 0.0 if t >= T_OPEN + 0.05 else 1.0
SPIN = lambda t: 2 * math.pi * 0.1 * t               # turntable: one turn every 10 s (stops when the door opens)
def spin_ang(t): return SPIN(min(t, T_OPEN + 0.05))

# ================= (K) kitchen with the countertop microwave =================
box("CounterTop", -160, 160, -10, 70, -4, 0, M_COUNTER)
CTR = bpy.data.objects["CounterTop"]
box("Cabinets", -160, 160, -6, 66, -92, -4, M_CAB)
box("KitchenWallK", -400, 400, 70, 74, -100, 250, M_WALLK)
box("Backsplash", -160, 160, 68, 70, 0, 60, M_TILE)
box("UpperCab", -160, 160, 35, 70, 110, 190, M_CAB)
def microwave(name, s, loc, door_root_open=None, cut=False):
    """countertop microwave at scale s; returns dict of parts. Body x -28..28, y 0..42, z 0..32 (cm) times s."""
    P = {}
    X0, X1, Y0, Y1, Z0, Z1 = -28 * s, 28 * s, 0, 42 * s, 0, 32 * s
    ox, oy, oz = loc
    if not cut:
        P["body"] = rbox(name + "Body", ox + X0, ox + X1, oy + Y0 + 1 * s, oy + Y1, oz + Z0, oz + Z1, 1.2 * s, M_CASE)
    else:
        open_box(name + "Shell", ox + X0, ox + X1, oy + Y0, oy + Y1, oz + Z0, oz + Z1, 0.8 * s, M_CASE, open_=("front",))
    # cavity (inside, open front): x -25..10, y 2..39, z 3..29
    open_box(name + "Cavity", ox - 25 * s, ox + 10 * s, oy + 2 * s, oy + 39 * s, oz + 3 * s, oz + 29 * s, 0.4 * s, M_CAVITY, open_=("front",))
    TT = empty(name + "TurnRoot", (ox - 7.5 * s, oy + 20 * s, oz + 4.2 * s))
    cyl(name + "Plate", 14 * s, 0.6 * s, "Z", (0, 0, 0), M_PLATE, parent=TT, seg=48)
    lathe(name + "BowlMe", [(0, 0.3 * s), (4 * s, 0.3 * s), (6.5 * s, 4.5 * s), (6.0 * s, 4.5 * s), (3.6 * s, 0.9 * s), (0, 0.9 * s)], M_BOWL, ang=2 * math.pi, seg=40, loc=(3 * s, 0, 0.3 * s)).parent = TT
    cyl(name + "SoupTop", 5.6 * s, 0.4 * s, "Z", (3 * s, 0, 3.6 * s), M_SOUP, parent=TT, seg=40)
    zrot(TT, spin_ang); P["tt"] = TT
    return P
KM = microwave("K", 1.0, (0, 6, 0), cut=True)
zrot(KM["tt"], SPIN)                                  # the kitchen plate keeps turning (the CTA asks about it)
# door on the K microwave: frame + perforated window (light from the lit cavity shows through), control panel on the right
box("KDoorFrameT", -28, 12, 4.4, 6.0, 26, 32, M_CASE); box("KDoorFrameB", -28, 12, 4.4, 6.0, 0, 6, M_CASE)
box("KDoorFrameL", -28, -24, 4.4, 6.0, 6, 26, M_CASE); box("KDoorFrameR", 8, 12, 4.4, 6.0, 6, 26, M_CASE)
KWIN = box("KDoorWindow", -24, 8, 5.0, 5.4, 6, 26, M_MESH)
box("KPanel", 12.5, 28, 4.6, 6.0, 0.5, 31.5, M_PANEL)
box("KDisplay", 14.5, 26, 4.4, 4.7, 25, 28.5, M_DISPLAY)
for r_ in range(4):
    for c_ in range(3): rbox(f"KBtn{r_}{c_}", 14.5 + 4 * c_, 17.5 + 4 * c_, 4.2, 4.8, 8 + 4.2 * r_, 11 + 4.2 * r_, 0.4, M_BUTTON)
KLIGHT = point("KCavityLight", (-7, 26, 27), 0.0, (1.0, 0.85, 0.6), radius=4)[1]
light_keys(KLIGHT, [(0.0, 6000.0), (T_OPEN, 6000.0)])
area("KCavFill", (-7, 20, 27.5), 20, 900.0, (1.0, 0.85, 0.6), (-7, 22, 5))
# steam from the bowl (particles) + condensation drips from the cavity ceiling at the end (rigid)
STE = cyl("SteamEmitter", 4.0, 0.3, "Z", (-4.5, 26, 8.5), M_SOUP, seg=12)
pm_st = fx.particles(STE, "dust", 1, FRAMES, count=260)
if pm_st:
    ps = pm_st.particle_system.settings; ps.normal_factor = 6; ps.lifetime = 50; ps.particle_size = 0.35; ps.effector_weights.gravity = -0.05
    ps.instance_object.data.materials[0] = emat("Steam", (0.95, 0.95, 1.0), 0.6)[0]
DT = [cue("do") + 0.15 + 0.35 * k for k in range(6)]
DROPS = []
dme = sphere_mesh("DripMe", 0.35, 2); dme.materials.append(M_DRIP)
for k, td in enumerate(DT):
    o = obj_from(f"CeilDrip{k}", dme, loc=(-14 + 5 * k, 22 + 2 * (k % 3), 28.3)); DROPS.append(o)
PLATE_K = bpy.data.objects["KPlate"]; CAVK = bpy.data.objects["KCavity"]
fx.rigid(DROPS, passive=[CAVK], mass=0.001, friction=0.3, bounce=0.2)
for o, td in zip(DROPS, DT):
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(td)); linearize(o)
    except Exception as e: print("[fx] drip kinematic key skipped", e)
CRUMB = obj_from("CrumbDot", sphere_mesh("CrumbMe", 0.25, 1), M_CRUMB, loc=(0, 0, -900))
fx.scatter(CTR, CRUMB, density=0.002, scale_min=0.5, scale_max=1.3, seed=5)

# ================= (X) the microwave cut open, 5x, at x = XX =================
S5 = 5.0
box("XStudioTop", XX - 450, XX + 450, -450, 450, -6, -3, M_TABLE)
box("XBack2", XX - 1500, XX + 1500, 700, 704, -3, 1500, M_BACK); box("XTable2", XX - 1500, XX + 1500, -900, 700, -6, -3, M_TABLE)
XM = microwave("X", S5, (XX, 0, 0), cut=True)
X_ = lambda x, y, z: (XX + x * S5, y * S5, z * S5)                   # microwave cm -> X station units
# control compartment (x 11..27): HV transformer (iron core + copper coils), capacitor, magnetron with fins, fan
box("XCoreA", XX + 13 * S5, XX + 23 * S5, 24 * S5, 36 * S5, 3 * S5, 5 * S5, M_IRON); box("XCoreB", XX + 13 * S5, XX + 23 * S5, 24 * S5, 36 * S5, 11 * S5, 13 * S5, M_IRON)
box("XCoreL", XX + 13 * S5, XX + 15 * S5, 24 * S5, 36 * S5, 5 * S5, 11 * S5, M_IRON); box("XCoreR", XX + 21 * S5, XX + 23 * S5, 24 * S5, 36 * S5, 5 * S5, 11 * S5, M_IRON)
cyl("XCoilP", 2.6 * S5, 5.5 * S5, "Z", X_(18, 27, 8), M_COPPER, seg=32); cyl("XCoilS", 2.6 * S5, 5.5 * S5, "Z", X_(18, 33, 8), M_COPPER, seg=32)
cyl("XCapacitor", 2.0 * S5, 7 * S5, "X", X_(18, 16, 6), M_CAP, seg=28)
# magnetron on the waveguide: body box + fins, magnets ring, antenna dome into the waveguide
MAGC = X_(18, 12, 21)
rbox("XMagBody", MAGC[0] - 4 * S5, MAGC[0] + 4 * S5, MAGC[1] - 4 * S5, MAGC[1] + 4 * S5, MAGC[2] - 3 * S5, MAGC[2] + 3 * S5, 0.3 * S5, M_FIN)
for k in range(6): box(f"XFin{k}", MAGC[0] - 5.5 * S5, MAGC[0] + 5.5 * S5, MAGC[1] - 5.5 * S5, MAGC[1] + 5.5 * S5, MAGC[2] - 2.5 * S5 + k * S5, MAGC[2] - 2.2 * S5 + k * S5, M_FIN)
XMAGG = cyl("XMagGlow", 2.2 * S5, 6.2 * S5, "Z", MAGC, M_ANODE, seg=24)
cyl("XAntenna", 0.9 * S5, 3 * S5, "Z", (MAGC[0], MAGC[1], MAGC[2] + 4.5 * S5), M_CERAMIC, seg=20)
# waveguide: rectangular duct from above the magnetron, along the top, into the cavity's right wall
WG_Y0, WG_Y1 = 6 * S5, 18 * S5
box("XWGTop", XX + 9 * S5, XX + 22 * S5, WG_Y0, WG_Y1, 27.6 * S5, 28.2 * S5, M_WG)
box("XWGBack", XX + 9 * S5, XX + 22 * S5, WG_Y1, WG_Y1 + 0.4 * S5, 24.5 * S5, 28.2 * S5, M_WG)
box("XWGBot", XX + 12 * S5, XX + 22 * S5, WG_Y0, WG_Y1, 24.5 * S5, 25.1 * S5, M_WG)
box("XWGEnd", XX + 21.6 * S5, XX + 22.2 * S5, WG_Y0, WG_Y1, 24.5 * S5, 28.2 * S5, M_WG)
box("XWGPort", XX + 9.8 * S5, XX + 10.3 * S5, WG_Y0 + 1 * S5, WG_Y1 - 1 * S5, 25 * S5, 28 * S5, emat("PortGlow", WAVEC, 0.0)[0])
glow(B_WG, [(cue("metal") - 0.15, 0.0), (cue("metal") + 0.1, 0.8), (cue("into3"), 0.8), (cue("into3") + 0.3, 0.0)])
# power path (gold beads): plug side -> transformer -> capacitor -> magnetron
P_PW = Path(chaikin([Vector(p) for p in [X_(27, 38, 4), X_(18, 30, 4), X_(18, 30, 14), X_(18, 20, 14), X_(18, 16, 9), X_(18, 12, 15), X_(18, 12, 18)]], 2))
beads("PowB", P_PW, 18, 0.7 * S5, M_PB, [(cue("transformer") - 0.2, cue("inside") - 0.2)], 140.0)
glow(B_COPPER, [(cue("transformer") - 0.15, 0.0), (cue("transformer") + 0.1, 1.5), (cue("magnetron") - 0.1, 1.5), (cue("magnetron") + 0.4, 0.3), (T_OPEN, 0.3), (T_OPEN + 0.1, 0.0)])
glow(B_ANODE, [(0.0, 0.0), (cue("magnetron") - 0.15, 0.0), (cue("magnetron") + 0.1, 2.5), (cue("inside"), 1.0), (cue("ring2") - 0.1, 1.0), (cue("ring2") + 0.1, 3.5),
               (cue("like"), 1.5), (cue("ringing") - 0.1, 1.5), (cue("ringing") + 0.1, 3.0), (T_OPEN, 2.0), (T_OPEN + 0.08, 0.0)])
# microwave beads: antenna -> waveguide -> port -> bouncing around the cavity
P_WG = Path(chaikin([Vector(p) for p in [(MAGC[0], 12 * S5 - 1, MAGC[2] + 5 * S5), (MAGC[0], 12 * S5 - 1, 26.5 * S5), (XX + 10 * S5, 12 * S5 - 1, 26.5 * S5)]], 1))
WAVE_ON = [(cue("antenna") - 0.1, T_OPEN + 0.05)]
beads("WgB", P_WG, 12, 0.6 * S5, M_WAVE, WAVE_ON, 160.0)
rnd = random.Random(3)
bounce_pts = [Vector(X_(10, 12, 26.5))]
for k in range(16):
    bounce_pts.append(Vector(X_(rnd.choice([-24.3, 9.3]) if k % 2 == 0 else rnd.uniform(-22, 7), rnd.uniform(6, 36), rnd.choice([3.5, 28.3]) if k % 2 else rnd.uniform(6, 26))))
P_BNC = Path(bounce_pts)
beads("BncB", P_BNC, 40, 0.55 * S5, M_WAVE, [(4.4, 10.3), (cue("into3") - 0.2, cue("spots") + 0.6), (cue("thats") - 0.2, cue("in3") - 0.2), (cue("and5") - 0.3, T_OPEN + 0.05)], 260.0)
# standing-wave hot/cold spots at food height: a grid of hot blobs (antinodes) ~ half a wavelength apart (6 cm -> 30 units)
HOTS = []
hme = sphere_mesh("HotMe", 1.0, 2); hme.materials.append(M_HOT)
for i in range(6):
    for j in range(6):
        x, y = -23 + 6 * i, 6 + 6 * j
        if (i + j) % 2: continue
        o = obj_from(f"Hot{i}{j}", hme, loc=X_(x, y, 7.5)); o.scale = (2.6 * S5 / 2.2, 2.6 * S5 / 2.2, 0.9 * S5 / 2.2); HOTS.append(o)
glow(B_HOT, [(0.0, 0.0), (cue("hot2") - 0.15, 0.0), (cue("hot2") + 0.2, 4.0), (cue("cold") - 0.1, 4.0), (cue("cold") + 0.3, 2.0), (cue("in3"), 2.0), (cue("in3") + 0.2, 0.0)])
for o in HOTS: windows(o, [(cue("hot2") - 0.2, cue("in3") + 0.2)])
glow(B_SOUP, [(0.0, 0.0), (cue("plate") - 0.1, 0.0), (cue("plate") + 0.3, 0.6), (cue("in3"), 0.6), (cue("in3") + 0.2, 0.0)])
# door (separate, only for the interlock beat): hinged at the left front edge, two latch hooks on the right edge; two switches in the frame
DOOR = empty("XDoorHinge", X_(-28, -0.2, 0))
box("XDoorPanel", 0, 40 * S5, -1.6 * S5, 0, 0.5 * S5, 31.5 * S5, M_CASE, parent=DOOR)
box("XDoorWin", 4 * S5, 36 * S5, -1.7 * S5, -1.5 * S5, 6 * S5, 26 * S5, M_MESH, parent=DOOR)
HOOKS = []
for k, zh in enumerate((8.0, 23.0)):
    hb = bmesh.new(); add_box(hb, 39 * S5, 43.5 * S5, -0.6 * S5, 0.6 * S5, zh * S5, (zh + 1.2) * S5); add_box(hb, 42.3 * S5, 43.5 * S5, -0.6 * S5, 0.6 * S5, (zh - 1.2) * S5, zh * S5)
    HOOKS.append(mesh_obj(f"XHook{k}", hb, M_HOOK, parent=DOOR))
windows(DOOR, [(cue("and5") - 0.35, DUR + 1)])
yrot(DOOR, lambda t: 0.0) ; zrot(DOOR, lambda t: -DEG(75) * ease((t - T_OPEN) / 0.6))
SWS, PLUNG = [], []
for k, zh in enumerate((8.0, 23.0)):
    rbox(f"XSwitch{k}", XX + 13.5 * S5, XX + 17 * S5, 1.0 * S5, 4.5 * S5, (zh - 2.4) * S5, (zh + 0.6) * S5, 0.2 * S5, M_SWITCH)
    pl = empty(f"XPlungerRoot{k}", X_(13.5, 2.5, zh - 0.9)); box(f"XPlunger{k}", -0.8 * S5, 0, -0.4 * S5, 0.4 * S5, -0.4 * S5, 0.4 * S5, M_HOOK, parent=pl)
    bake_loc(pl, lambda t, zh=zh: X_(13.5 - 1.0 * ease((t - T_OPEN - 0.15) / 0.12), 2.5, zh - 0.9)); PLUNG.append(pl)
glow(B_SWITCH, [(cue("switches") - 0.15, 0.0), (cue("switches") + 0.1, 1.5), (T_OPEN + 0.1, 1.5), (T_OPEN + 0.3, 0.0)])
glow(B_HOOK, [(cue("switches") - 0.15, 0.0), (cue("switches") + 0.1, 1.2), (T_OPEN + 0.3, 1.2), (T_OPEN + 0.6, 0.0)])

# ================= (M) giant magnetron cut in half at x = MX =================
studio("MStudio", MX, ztab=-110.0, w=800)
box("MBack2", MX - 1500, MX + 1500, 600, 604, -110, 1500, M_BACK); box("MTable2", MX - 1500, MX + 1500, -900, 600, -113, -110, M_TABLE)
M_ = lambda x, z, y=0.0: (MX + x, y, z)
# anode: outer ring + 8 vanes (the chambers are the gaps between vanes), half (y >= 0)
half_rev("MAnodeRing", [(56, -16), (68, -16), (68, 16), (56, 16)], M_ANODE, sec=M_ANODEC, loc=M_(0, 0), seg=72)
VANES = []
for k in range(8):
    a = math.pi * (k + 0.5) / 8 * 2
    if math.sin(a) < -0.05: continue
    vb = bmesh.new(); add_box(vb, 20, 57, -2.6, 2.6, -16, 16); vo_ = mesh_obj(f"MVane{k}", vb, M_ANODE); vo_.location = M_(0, 0); vo_.rotation_euler = (0, 0, a)
    VANES.append(vo_)
for k in range(8):                                    # keyhole chamber backs (round) at r = 50 between vanes
    a = 2 * math.pi * k / 8
    if math.sin(a) < 0.05: continue
    cyl(f"MChamberBack{k}", 6.5, 32.5, "Z", (MX + 50 * math.cos(a), 50 * math.sin(a), 0), mat(f"ChamberDark{k}", (0.12, 0.06, 0.04), rough=0.5)[0], seg=24)
# cathode filament (glowing helix) + end hats
helix("MFilament", 5.0, 1.0, -18, 18, 7, M_FILAMENT).location = M_(0, 0)
for zh in (-20, 20): cyl(f"MEndHat{zh}", 9, 2.5, "Z", M_(0, zh), M_FIN, seg=32)
glow(B_FILAMENT, [(0.0, 0.0), (cue("hot") - 0.15, 0.0), (cue("hot") + 0.3, 8.0), (T_OPEN, 8.0), (T_OPEN + 0.2, 0.0)])
# two ring magnets above and below, pole pieces
for nm, z0 in (("Top", 56), ("Bot", -78)):
    half_rev(f"MMagnet{nm}", [(26, z0), (78, z0), (78, z0 + 22), (26, z0 + 22)], M_MAGNET, sec=M_MAGNET, loc=M_(0, 0), seg=72)
glow(B_MAGNET, [(cue("two") - 0.15, 0.0), (cue("two") + 0.1, 1.5), (cue("spirals") + 0.3, 1.5), (cue("spirals") + 0.7, 0.0)])
# cooling fins (left and right, outside the anode), antenna up through the top magnet with a ceramic dome
for k in range(9):
    z = -34 + 8.5 * k
    for sx in (-1, 1): box(f"MFin{k}{sx}", MX + sx * 70, MX + sx * 150, 0, 70, z - 0.8, z + 0.8, M_FIN)
cyl("MAntenna", 2.2, 92, "Z", M_(48, 50), M_ANODE, seg=16)
lathe("MDome", [(0, 0), (14, 0), (14, 12), (9, 20), (0, 22)], M_CERAMIC, ang=2 * math.pi, seg=40, loc=M_(48, 88))
# electrons: straight out at first ("throws off electrons"), then 4 rotating spiral spokes ("bend them into spirals")
eme = sphere_mesh("EMe", 1.6, 1); eme.materials.append(M_EB)
T_E, T_SP = cue("electrons"), cue("bend")
for s_ in range(4):
    for i in range(10):
        o = obj_from(f"Elec{s_}_{i}", eme)
        def ef(t, s_=s_, i=i):
            u = ((t * 0.9 + i / 10.0) % 1.0)
            r = 7 + 45 * u
            curl = 2.6 * u * ease((t - T_SP) / 1.2)
            spin = 1.6 * max(0.0, t - T_SP)
            a = 2 * math.pi * s_ / 4 + math.pi / 4 + curl + spin
            return (MX + r * math.cos(a), r * math.sin(a), 0.0)
        bake_loc(o, ef)
        windows(o, [(T_E - 0.1, cue("an") - 0.1)])
# the "ring": cyan pulse rings expanding from the antenna dome on "ringing"/"microwave"
RINGS = []
for k in range(4):
    rr = torus(f"MWaveRing{k}", 10, 0.8, M_WAVE, M_(48, 112)); RINGS.append(rr)
    bake_scale(rr, lambda t, k=k: (1 + 4 * (((t - cue("ringing")) * 0.8 + k / 4) % 1.0),) * 2 + (1,))
    windows(rr, [(cue("ringing") - 0.1, cue("an") - 0.1)])

# ================= (W) water molecules in food at x = WX =================
studio("WStudio", WX, ztab=-80.0, w=700)
box("WBack2", WX - 1500, WX + 1500, 600, 604, -80, 1500, M_BACK)
box("WBroth", WX - 160, WX + 160, 10, 60, -60, 140, M_BROTH)
glow(B_BROTH, [(0.0, 0.0), (cue("jostling") - 0.2, 0.0), (cue("heat") + 0.3, 2.5), (cue("now"), 2.5)])
MOLS = []
rw = random.Random(17)
for i in range(7):
    for j in range(6):
        root = empty(f"Mol{i}{j}", (WX - 120 + 40 * i + rw.uniform(-6, 6), 2, -40 + 32 * j + rw.uniform(-5, 5)))
        obj_from(f"MolO{i}{j}", sphere_mesh(f"MolOMe{i}{j}", 5.0, 2), M_OXY).parent = root
        for sgn in (-1, 1):
            a = DEG(90 + sgn * 52.25)
            h = obj_from(f"MolH{i}{j}{sgn}", sphere_mesh(f"MolHMe{i}{j}{sgn}", 3.2, 2), M_HYD); h.parent = root; h.location = (6.5 * math.cos(a), 0, 6.5 * math.sin(a))
        ph = rw.uniform(-0.25, 0.25); base = rw.uniform(-0.6, 0.6)
        def molr(t, ph=ph, base=base):
            on = clamp01((t - cue("flip") + 0.2) / 0.3)
            f = 1.4 if t < cue("billions") else 2.6
            return base * (1 - on) + on * (DEG(80) * math.sin(2 * math.pi * f * t + ph) + 0.4 * math.sin(7 * t + ph * 9) * ease((t - cue("jostling")) / 0.5))
        root.rotation_mode = "XYZ"; bake(root, "rotation_euler", 1, [molr(t) for t in TS]); MOLS.append(root)
# field arrows left/right alternating with the wave
FA = []
for k, zz in enumerate((150, -70)):
    a_ = empty(f"FieldArrow{k}", (WX, -10, zz)); bm = bmesh.new(); add_arrow(bm, (-60, 0), (1, 0), 120, 22); mesh_obj(f"FArrow{k}", bm, M_ARROWF, parent=a_)
    bake_scale(a_, lambda t: (1.0 if math.sin(2 * math.pi * (1.4 if t < cue("billions") else 2.6) * t) >= 0 else -1.0, 1, 1)); FA.append(a_)
    windows(a_, [(cue("wave") - 0.1, cue("jostling"))])

# ================= (D) the door mesh macro at x = DX =================
box("DStudioTop", DX - 450, DX + 450, -450, 450, -153, -150, M_TABLE)
box("DBack2", DX - 1500, DX + 1500, 900, 904, -150, 1500, M_BACK); box("DTable2", DX - 1500, DX + 1500, -900, 900, -153, -150, M_TABLE)
MESHP = box("DMeshPlate", DX - 160, DX + 160, -1.2, 1.2, -120, 200, M_MESHBIG)
box("DFrameT", DX - 172, DX + 172, -4, 4, 200, 212, M_CASE); box("DFrameB", DX - 172, DX + 172, -4, 4, -132, -120, M_CASE)
# the microwave: a cyan ribbon (wavelength 120 = "12 cm" shown 10x) coming from the cavity side (y > 0), hitting the plate, bouncing back
LAM, AMP = 120.0, 28.0
def wave_ribbon(name, m_, y0, y1, x, z, lam, amp, speed, sign, wins, t_phase=0.0):
    n = 80; ro = []
    me_ = sphere_mesh(name + "Me", 2.4, 1); me_.materials.append(m_)
    for i in range(n):
        o = obj_from(f"{name}{i}", me_)
        def f(t, i=i):
            y = y0 + (y1 - y0) * i / (n - 1)
            return (x, y, z + amp * math.sin(2 * math.pi * (y / lam) - sign * 2 * math.pi * speed * t / lam))
        bake_loc(o, f); windows(o, wins); ro.append(o)
    return ro
D_IN = [(cue("theyre") - 0.3, cue("so") - 0.2), (cue("each2") - 0.3, cue("and5") - 0.3)]
wave_ribbon("DWaveIn", M_WAVE, 360, 4, DX - 40, 60, LAM, AMP, 90.0, -1, D_IN)
wave_ribbon("DWaveBack", M_WAVE2, 4, 360, DX + 40, 60, LAM, AMP * 0.9, 90.0, 1, [(cue("theyre") + 0.4, cue("so") - 0.2), (cue("bounce2") - 0.2, cue("and5") - 0.3)])
wave_ribbon("DLight", M_LIGHTW, 300, -300, DX + 0, 130, 14.0, 4.0, 80.0, -1, [(cue("light") - 0.15, cue("and5") - 0.3)])
# ruler bracket over one wavelength (gold)
RUL = empty("DRuler", (DX - 40, 0, 0))
for (y0, y1, z0, z1) in ((120, 240, 112, 114), (120, 122, 100, 118), (238, 240, 100, 118)):
    box(f"DRul{y0}{z0}", -1.5, 1.5, y0, y1, z0, z1, M_RULER, parent=RUL)
windows(RUL, [(cue("twelve") - 0.15, cue("the15"))])

# ================= world + lights =================
fx.hdri("interior", strength=0.6, show_background=False)
area("KKey", (-60, -160, 120), 120, 2.5e4, (1.0, 0.95, 0.9), (0, 20, 15))
area("KFill", (120, -120, 60), 100, 1.0e4, (0.8, 0.88, 1.0), (0, 20, 15))
area("KTop", (0, 20, 220), 200, 3.0e4, (1.0, 0.97, 0.92), (0, 20, 0))
area("XKey", (XX - 300, -500, 350), 400, 7.0e5, (1.0, 0.95, 0.9), (XX, 100, 70))
area("XFill", (XX + 400, -300, 120), 300, 3.0e5, (0.75, 0.85, 1.0), (XX, 100, 70))
area("XComp", (XX + 150, -250, 100), 200, 1.5e5, (1.0, 0.95, 0.9), (XX + 95, 100, 60))
area("XTop", (XX, 100, 450), 400, 3.0e5, (1.0, 0.97, 0.92), (XX, 100, 0))
area("MKey", (MX - 250, -350, 300), 350, 5.0e5, (1.0, 0.95, 0.9), (MX, 0, 0))
area("MFill", (MX + 300, -250, 50), 260, 2.0e5, (0.75, 0.85, 1.0), (MX, 0, 0))
area("WKey", (WX - 200, -400, 250), 350, 4.0e5, (1.0, 0.95, 0.9), (WX, 0, 50))
area("DKey", (DX + 400, -300, 350), 500, 6.0e5, (1.0, 0.95, 0.9), (DX, 100, 60))
area("DRim", (DX - 400, 400, 200), 400, 2.5e5, (0.6, 0.8, 1.0), (DX, 100, 60))
area("DBackKey", (DX + 250, 520, 320), 450, 5.0e5, (1.0, 0.95, 0.9), (DX, 0, 60))
fx.glare(threshold=1.0, strength=0.35, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
SHOTS = [
    (0.0, (-4, -52, 19), (-8, 20, 15), 40),                                               # hook: the door holes, the lit bowl behind
    (cue("theyre") - 0.31, (-5, -70, 20), (-8, 20, 15), 36),
    (cue("theyre") - 0.3, (DX + 430, 470, 160), (DX, 120, 60), 30, "cut"),               # the wave bounces off the mesh
    (cue("so") - 0.31, (DX + 400, 440, 150), (DX, 120, 60), 30),
    (cue("so") - 0.3, (XX - 20, -470, 130), (XX - 30, 100, 75), 30, "cut"),               # the cut-open microwave, waves trapped in the box
    (cue("behind") - 0.31, (XX - 10, -520, 150), (XX - 10, 100, 75), 30),
    (cue("behind") - 0.3, (XX + 160, -300, 100), (XX + 95, 110, 55), 30, "cut"),           # control compartment: transformer
    (cue("magnetron") - 0.3, (XX + 150, -280, 160), (XX + 90, 60, 105), 32),
    (cue("inside") - 0.3, (MX, -250, 250), (MX, 15, 0), 30, "cut"),                       # giant magnetron from above-front
    (cue("bend"), (MX, -215, 215), (MX, 15, 0), 30),
    (cue("that2") - 0.2, (MX + 40, -430, 170), (MX + 30, 0, 50), 28),
    (cue("an") - 0.3, (XX + 90, -400, 270), (XX + 60, 60, 128), 30, "cut"),               # antenna -> waveguide -> box
    (cue("the10") - 0.31, (XX + 30, -420, 250), (XX + 10, 60, 120), 30),
    (cue("the10") - 0.3, (XX - 40, -340, 175), (XX - 40, 100, 35), 28, "cut"),            # waves bounce, hot and cold spots
    (cue("thats") - 0.31, (XX - 40, -300, 200), (XX - 40, 100, 30), 28),
    (cue("thats") - 0.3, (XX - 38, -120, 270), (XX - 38, 100, 22), 30, "cut"),            # the plate spins through the spots
    (cue("in3") - 0.31, (XX - 38, -110, 260), (XX - 38, 100, 22), 30),
    (cue("in3") - 0.3, (WX, -440, 50), (WX, 0, 50), 30, "cut"),                           # water molecules flip with the wave
    (cue("now") - 0.31, (WX, -330, 50), (WX, 0, 50), 30),
    (cue("now") - 0.3, (-6, -80, 18), (-8, 6, 16), 34, "cut"),                             # back to the door
    (cue("each2") - 0.31, (-7, -62, 17), (-8, 6, 16), 36),
    (cue("each2") - 0.3, (DX + 330, 380, 120), (DX - 40, 180, 70), 30, "cut"),                  # one wave = 12 cm (ruler)
    (cue("the15") - 0.31, (DX + 300, 360, 115), (DX - 40, 180, 70), 30),
    (cue("the15") - 0.3, (DX - 40, -170, 75), (DX - 40, 0, 72), 40, "cut"),               # the holes, far smaller
    (cue("so2") - 0.31, (DX - 40, -140, 74), (DX - 40, 0, 72), 42),
    (cue("so2") - 0.3, (DX + 430, 470, 170), (DX, 100, 80), 30, "cut"),                     # waves bounce back, light passes
    (cue("and5") - 0.31, (DX + 400, 440, 160), (DX, 90, 85), 30),
    (cue("and5") - 0.3, (XX + 120, -260, 130), (XX + 75, 15, 80), 32, "cut"),              # two switches, the door opens
    (cue("do") - 0.31, (XX + 100, -300, 140), (XX + 60, 15, 80), 32),
    (cue("do") - 0.3, (22, -105, 34), (0, 20, 15), 30, "cut"),                            # CTA: the kitchen, food spinning
    (DUR, (35, -150, 45), (0, 20, 15), 30),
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
    if o_.type == "LIGHT" and o_.name != "KCavityLight":
        try: o_.visible_camera = False; o_.visible_transmission = False
        except Exception: pass
emitter_off(STE)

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
else: fx.bake_rigid(max(1, F(DT[0]) - 3), FRAMES)
print("[fx] fluid not used: no liquid motion in the story (waves, electrons and molecules are shown with keyed beads and models); steam = particles")

# ================= export =================
AP = {"k_door": (-8, 4.5, 16), "k_bowl": (-4.5, 26, 8), "x_transformer": X_(18, 30, 8), "x_capacitor": X_(18, 16, 6), "x_magnetron": MAGC,
      "x_waveguide": X_(16, 12, 28.2), "x_cavity": X_(-8, 20, 20), "x_plate": X_(-7.5, 8, 4.5), "x_hotspot": X_(-17, 12, 8), "x_switch": X_(15, 2.5, 23),
      "x_switch2": X_(15, 2.5, 8), "m_filament": M_(0, 18), "m_magnet": M_(60, 78), "m_chambers": M_(-35, 0, 35), "m_antenna": M_(48, 104), "m_electrons": M_(25, 0, 10),
      "w_molecule": (WX - 0, 2, 24), "w_field": (WX + 60, -10, 150), "d_mesh": (DX - 40, -1.5, 150), "d_wave": (DX - 40, 300, 60), "d_ruler": (DX - 40, 180, 114),
      "d_light": (DX, -150, 130), "d_holes": (DX - 40, -1.5, 72)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "power_on": round(cue("transformer"), 3), "filament": round(cue("hot") + 0.1, 3),
          "door_open": round(T_OPEN, 3), "plungers": round(T_OPEN + 0.2, 3), "drips": [round(x + 0.25, 3) for x in DT]}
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
