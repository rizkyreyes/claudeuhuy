# How your water meter catches a hidden leak (3d-86): "A tiny triangle on your water meter can catch a leak hiding inside your walls."
# Stations: (Y) yard + house section at the origin (street + water main, service line under the lawn, meter pit by the curb, house with
# basement: main shutoff, a pipe in a wall with a pinhole leak, toilet, sink, washer); (M) a giant residential meter cut in half at x = MX:
# brass body, measuring chamber, nutating disc (wobbles, never spins), drive magnet, sealed dry register above a solid wall (follower
# magnet, gear train, odometer wheels, sweep hand, red leak triangle); (K) a coin settling on a table at x = KX (the "coin" simile).
# Illustrative, not to scale (meter macro, pipes thicker). Generic parts, no brand, no text on dials, no people. 1 unit = 1 cm.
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
# ================= water-meter-leak-3d =================
# =====================================================================================================
EXT = fx.extensions()
MX, KX = 4000.0, -4000.0
WATC = (0.25, 0.62, 1.0); BRASS = (0.72, 0.52, 0.24); CU = (0.78, 0.45, 0.28); MAGR = (0.85, 0.12, 0.10); MAGB = (0.12, 0.25, 0.85)
DEG = math.radians
def qrot(o, fn):
    """bake rotation_quaternion from fn(t) -> Quaternion"""
    o.rotation_mode = "QUATERNION"; vals = [fn(t) for t in TS]
    for ax in range(4): bake(o, "rotation_quaternion", ax, [q[ax] for q in vals])
def zrot(o, fn, base=(0.0, 0.0)):
    vals = [fn(t) for t in TS]; o.rotation_euler = (base[0], base[1], 0)
    bake(o, "rotation_euler", 2, vals)

# ---------- materials ----------
M_SEC = mat("Section", (0.85, 0.30, 0.18), rough=0.5)[0]
M_PIPEIN = mat("PipeInside", (0.18, 0.12, 0.09), rough=0.5)[0]
M_CU = mat("Copper", CU, rough=0.3, metallic=1.0, noise=2.0)[0]
M_PVC = mat("ServicePipe", (0.12, 0.30, 0.70), rough=0.4)[0]           # blue PE service line
M_MAIN = mat("WaterMain", (0.20, 0.20, 0.22), rough=0.6, metallic=0.4)[0]
M_SOIL = mat("Soil", (0.30, 0.21, 0.13), rough=0.95, noise=0.6)[0]
M_SOILD = mat("SoilDeep", (0.24, 0.17, 0.11), rough=0.95, noise=0.5)[0]
M_LAWN = mat("Lawn", (0.16, 0.34, 0.10), rough=0.9, noise=1.5)[0]
M_STREET = mat("Street", (0.10, 0.10, 0.11), rough=0.85, noise=2.0)[0]
M_CURB = mat("Curb", (0.62, 0.61, 0.58), rough=0.8, noise=1.0)[0]
M_SIDING = mat("Siding", (0.82, 0.80, 0.74), rough=0.7)[0]
M_WALLIN = mat("InteriorWall", (0.86, 0.84, 0.80), rough=0.85)[0]
M_BWALL = mat("BasementWall", (0.55, 0.54, 0.52), rough=0.9, noise=1.0)[0]
M_FLOOR = mat("Floor", (0.55, 0.38, 0.22), rough=0.6)[0]
M_SLAB = mat("Slab", (0.58, 0.57, 0.55), rough=0.9, noise=1.2)[0]
M_ROOF = mat("Roof", (0.22, 0.22, 0.24), rough=0.8)[0]
M_STUD = mat("Stud", (0.80, 0.64, 0.42), rough=0.7)[0]
M_PIT = mat("MeterPit", (0.40, 0.40, 0.40), rough=0.8)[0]
M_LID = mat("PitLid", (0.15, 0.15, 0.16), rough=0.5, metallic=0.6)[0]
M_BRASS, B_BRASS = mat("Brass", BRASS, rough=0.28, metallic=1.0, noise=3.0, emit_rgb=(1.0, 0.74, 0.27))
M_BRASSC = mat("BrassCut", (0.80, 0.60, 0.30), rough=0.4, metallic=0.8)[0]
M_DISC, B_DISC = mat("Disc", (0.10, 0.10, 0.11), rough=0.35, emit_rgb=(1.0, 0.74, 0.27))
M_CHAMB, B_CHAMB = mat("Chamber", (0.18, 0.18, 0.20), rough=0.35, emit_rgb=(0.30, 0.92, 1.0))
M_WALLP, B_WALLP = mat("SealWall", (0.55, 0.42, 0.20), rough=0.3, metallic=0.9, emit_rgb=(0.30, 0.92, 1.0))
M_MAGR, B_MAGR = mat("MagnetRed", MAGR, rough=0.35, emit_rgb=MAGR)
M_MAGB, B_MAGB = mat("MagnetBlue", MAGB, rough=0.35, emit_rgb=(0.3, 0.5, 1.0))
M_FIELD, B_FIELD = emit_mat("FieldLines", (0.30, 0.92, 1.0), 0.0)
M_GEAR, B_GEAR = mat("Gears", (0.85, 0.86, 0.88), rough=0.3, metallic=0.2, emit_rgb=(1.0, 0.74, 0.27))
M_FACE = mat("DialFace", (0.92, 0.92, 0.90), rough=0.5)[0]
M_TICK = mat("Tick", (0.05, 0.05, 0.05), rough=0.5)[0]
M_WHEEL, B_WHEEL = mat("Wheel", (0.08, 0.08, 0.09), rough=0.4, emit_rgb=(1.0, 0.74, 0.27))
M_WTICK = emit_mat("WheelTick", (1.0, 1.0, 1.0), 0.6)[0]
M_HAND = mat("Hand", (0.05, 0.05, 0.05), rough=0.4)[0]
M_TRI, B_TRI = mat("Triangle", (0.90, 0.08, 0.05), rough=0.35, emit_rgb=(1.0, 0.15, 0.08))
M_LENS = glass_mat("Lens")[0]
M_BLACK = mat("BlackPlastic", (0.03, 0.03, 0.035), rough=0.5)[0]
_ws = water_sec("WaterSec"); M_WSEC = _ws[0] if isinstance(_ws, tuple) else _ws
M_WB = emit_mat("WaterBead", WATC, 3.0)[0]
M_LB = emit_mat("LeakBead", (1.0, 0.25, 0.15), 4.0)[0]
M_DRIP = mat("Drip", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=WATC)[0]; bsdf_of(M_DRIP).inputs["Emission Strength"].default_value = 1.2
M_PORC = mat("Porcelain", (0.93, 0.93, 0.91), rough=0.15)[0]
M_FLAP, B_FLAP = mat("Flapper", (0.10, 0.10, 0.10), rough=0.6, emit_rgb=(1.0, 0.15, 0.08))
M_CHROME = mat("Chrome", (0.90, 0.91, 0.93), rough=0.08, metallic=1.0)[0]
M_HANDLE = mat("ValveHandle", (0.85, 0.10, 0.08), rough=0.4)[0]
M_WASH = mat("Washer", (0.90, 0.90, 0.92), rough=0.3)[0]
M_TABLE = mat("Table", (0.08, 0.07, 0.065), rough=0.35)[0]
M_BACK = mat("Backdrop", (0.025, 0.03, 0.04), rough=0.85)[0]
M_COIN = mat("Coin", (0.80, 0.62, 0.30), rough=0.22, metallic=1.0, noise=6.0)[0]
M_GRASS = mat("Grass", (0.18, 0.40, 0.10), rough=0.9)[0]
M_PEB = mat("Pebble", (0.45, 0.43, 0.40), rough=0.9)[0]
M_WET, B_WET = mat("WetSoil", (0.10, 0.07, 0.045), rough=0.5, emit_rgb=(0.25, 0.55, 1.0))

# ---------- flow + disc motion (all from words) ----------
def iv(t, a, b): return a <= t < b
LEAKF = 0.12                                                    # slow trickle (leak only)
T_OFF = cue("shut")                                             # everything off
def flow(t):
    """flow through the meter: 1 = normal use, LEAKF = a hidden leak only."""
    if t < cue("leaks"): return LEAKF                            # hook: nobody uses water, triangle creeps anyway
    if t < cue("now"): return 1.0                                # house in use (explainers)
    if t < cue("slow"): return 0.6
    if t < T_OFF + 0.6: return 0.6 - 0.48 * ease((t - T_OFF) / 0.6) if t >= T_OFF else 0.6
    if t < cue("close") + 0.8: return LEAKF                      # only the leak (toilet flapper + underground)
    if t < cue("still2"): return LEAKF * (1 - 0.5 * ease((t - cue("close") - 0.8) / 0.5))   # flapper isolated, underground keeps it moving
    return LEAKF * 0.5
FLOW_I = [0.0]
for t in TS[1:]: FLOW_I.append(FLOW_I[-1] + flow(t) / FPS)
def turns(t):                                                   # disc cycles (revolutions of the wobble) until t
    i = min(len(FLOW_I) - 1, max(0, int(round(t * FPS)))); return FLOW_I[i] * 1.6
TILT = DEG(14)
def disc_q(t):
    ph = 2 * math.pi * turns(t)
    n = Vector((math.sin(TILT) * math.cos(ph), math.sin(TILT) * math.sin(ph), math.cos(TILT)))
    return Vector((0, 0, 1)).rotation_difference(n)

# ================= (Y) yard + house section =================
ZG, ZB, ZS = 0.0, -260.0, -110.0                                # ground, basement floor, service line depth
XSTREET, XCURB, XPIT, XHOUSE, XEND = -700.0, -470.0, -380.0, 120.0, 900.0
box("Street", -1400, XCURB, 0, 900, -40, ZG - 2, M_STREET)
box("Curb", XCURB, XCURB + 30, 0, 900, -40, ZG + 12, M_CURB)
LAWN = box("Lawn", XCURB + 30, XHOUSE, 0, 900, ZG - 6, ZG, M_LAWN)
box("SoilFront", -1400, XHOUSE, 0, 900, -420, -40, M_SOIL)                         # section face at y = 0 (outside the house)
box("SoilUnder", XHOUSE, XEND, 0, 900, -420, ZB - 40, M_SOIL)
box("SoilBehind", XEND, XEND + 400, 0, 900, -420, -40, M_SOIL)
box("LawnBack", -1400, 4000, 900, 5000, ZG - 6, ZG, M_LAWN)
box("LawnEnd", XEND, XEND + 400, 0, 900, ZG - 6, ZG, M_LAWN)
box("SoilUpper", XCURB, XHOUSE, 0, 900, -40, ZG - 6, M_SOIL)
box("SoilDeep", -1400, XEND + 400, 0, 900, -1600, -420, M_SOIL)
# water main under the street + service line to the meter pit, on to the house
pipe("Main", [(-1400, 0, -170), (-560, 0, -170)], 22.0, M_MAIN, smooth=0)
cyl("MainCap", 23, 8, "X", (-556, 0, -170), M_MAIN, seg=32)
SVC1 = [(-600, 0, -170), (-560, 0, -150), (-520, 0, ZS), (XPIT - 20, 0, ZS), (XPIT, 0, ZS + 30), (XPIT, 0, -70)]
SVC2 = [(XPIT + 40, 0, -70), (XPIT + 60, 0, ZS + 20), (XPIT + 100, 0, ZS), (XHOUSE - 30, 0, ZS), (XHOUSE + 30, 0, ZS)]
pipe("Service1", SVC1, 7.5, M_PVC, smooth=1); pipe("Service2", SVC2, 7.5, M_PVC, smooth=1)
# meter pit by the curb (concrete ring, lid at grade), small meter inside
open_box("Pit", XPIT - 45, XPIT + 85, 0, 120, -95, ZG + 2, 6, M_PIT, open_=("front", "top"))
LID = box("PitLid", XPIT - 45, XPIT + 85, 0, 120, ZG + 2, ZG + 5, M_LID)
def small_meter(name, x, z, scale=1.0):
    root = empty(name, (x, 0, z))
    b = cyl(name + "Body", 14 * scale, 28 * scale, "X", (x + 20 * scale, 0, z), M_BRASS, seg=32)
    r_ = cyl(name + "Reg", 11 * scale, 10 * scale, "Z", (x + 20 * scale, 0, z + 17 * scale), M_BLACK, seg=32)
    l_ = cyl(name + "Lens", 9 * scale, 1.5 * scale, "Z", (x + 20 * scale, 0, z + 22.5 * scale), M_FACE, seg=32)
    t_ = prism(name + "Tri", [(-2.2 * scale, 0), (2.2 * scale, 0), (0, 3.6 * scale)], -0.8, 0.8, M_TRI)
    t_.rotation_euler = (DEG(90), 0, 0); t_.location = (x + 23 * scale, 0, z + 23.6 * scale)
    return t_, [b, r_, l_, t_]
PITTRI, PITM = small_meter("PitMeter", XPIT, -70)
# ghost meter in the basement ("or down in the basement")
BMT, BMTS = small_meter("BaseMeter", XHOUSE + 40, ZS + 22)
for o in BMTS: windows(o, [(cue("basement") - 0.15, cue("inside2"))])
# the house: basement walls + slab, ground floor, walls, roof (section at y = 0, back wall at y = 420)
box("BWallFront", XHOUSE, XHOUSE + 25, 0, 420, ZB, ZG + 20, M_BWALL)
box("BWallBack", XHOUSE, XEND, 400, 420, ZB, ZG + 20, M_BWALL)
box("BWallEnd", XEND - 25, XEND, 0, 420, ZB, ZG + 20, M_BWALL)
SLAB = box("Slab", XHOUSE, XEND, 0, 420, ZB - 15, ZB, M_SLAB)
box("Footing", XHOUSE - 20, XEND + 20, 0, 420, ZB - 40, ZB - 15, M_SLAB)
FLOOR1 = box("Floor1", XHOUSE, XEND, 0, 420, ZG + 20, ZG + 40, M_FLOOR)
for k in range(9): box(f"Joist{k}", XHOUSE + 40 + 90 * k, XHOUSE + 46 + 90 * k, 0, 400, ZG - 5, ZG + 20, M_STUD)
box("WallFront", XHOUSE, XHOUSE + 18, 0, 420, ZG + 40, ZG + 300, M_SIDING)
box("WallBack", XHOUSE, XEND, 400, 420, ZG + 40, ZG + 300, M_WALLIN)
box("WallEnd", XEND - 18, XEND, 0, 420, ZG + 40, ZG + 300, M_SIDING)
box("Ceiling", XHOUSE, XEND, 0, 420, ZG + 300, ZG + 312, M_WALLIN)
prism("Roof", [(XHOUSE - 50, ZG + 312), (XEND + 50, ZG + 312), ((XHOUSE + XEND) / 2, ZG + 470)], 0, 420, M_ROOF)
# interior partition wall at x = WX with a copper pipe inside and a pinhole leak
WX = 560.0
WY = 392.0                                                       # pipe inside the back-wall cavity, behind the drywall
for sx_ in (-42, 42): box(f"WStud{sx_}", WX + sx_ - 2.5, WX + sx_ + 2.5, WY - 6, 400, ZG + 40, ZG + 300, M_STUD)
box("DryL", XHOUSE + 18, WX - 40, 385, 388, ZG + 40, ZG + 300, M_WALLIN)
box("DryR", WX + 40, XEND - 18, 385, 388, ZG + 40, ZG + 300, M_WALLIN)
box("DryTop", WX - 40, WX + 40, 385, 388, ZG + 250, ZG + 300, M_WALLIN)
box("DryBot", WX - 40, WX + 40, 385, 388, ZG + 40, ZG + 70, M_WALLIN)
for zz in (ZG + 70, ZG + 250):                                   # cut edges of the x-ray window
    box(f"DryEdge{zz}", WX - 40, WX + 40, 385, 388.5, zz - 0.6, zz + 0.6, M_SEC)
box("WallPlate", XHOUSE + 18, XEND - 18, WY - 6, 400, ZG + 40, ZG + 44, M_STUD)
pipe("WallPipe", [(WX, WY, ZS + 20), (WX, WY, ZG + 290)], 2.4, M_CU, smooth=0)
LEAKP = Vector((WX - 1.0, WY - 2.6, ZG + 160))
# service into the basement: house shutoff valve, then a manifold up to the fixtures
VX = XHOUSE + 90
pipe("HouseLine", [(XHOUSE + 30, 0, ZS), (VX - 10, 0, ZS), (VX + 10, 0, ZS), (WX, 0, ZS), (WX, 0, ZS + 20)], 3.0, M_CU, smooth=0)
cyl("ValveBody", 5.5, 16, "X", (VX, 0, ZS), M_BRASS, seg=24)
VH = empty("ValveHandleRoot", (VX, -1, ZS + 6))
VHL = box("ValveLever", -1.5, 1.5, -1.5, 1.5, 0, 16, M_HANDLE, parent=VH)
# fixtures on the ground floor: toilet (x 640), sink (x 760); washer in the basement (x 780)
TX_, SX_ = 650.0, 790.0
pipe("ToRise", [(WX, 0, ZS + 20), (WX + 30, 0, ZS + 20), (TX_ + 25, 0, ZS + 20), (TX_ + 25, 0, ZG + 60)], 2.0, M_CU, smooth=0)
pipe("SinkRise", [(TX_ + 25, 0, ZS + 20), (SX_, 0, ZS + 20), (SX_, 0, ZG + 110)], 2.0, M_CU, smooth=0)
# toilet: bowl (lathe), tank (open box, cut front), flush valve, flapper (tilts open a crack), water in the tank
TZ = ZG + 40
lathe("Bowl", [(0, 0), (16, 0), (18, 10), (22, 30), (24, 40), (20, 40), (17, 32), (6, 18), (0, 18)], M_PORC, a0=0, ang=math.pi, seg=40, loc=(TX_, 18, TZ))
open_box("Tank", TX_ + 4, TX_ + 46, 2, 22, TZ + 42, TZ + 80, 1.2, M_PORC, open_=("front", "top"))
box("TankLid", TX_ + 2, TX_ + 48, 2, 24, TZ + 80, TZ + 83, M_PORC)
TW = box("TankWater", TX_ + 5.5, TX_ + 44.5, 3, 21, TZ + 43.5, TZ + 72, M_WSEC)
cyl("FlushValve", 3.5, 6, "Z", (TX_ + 18, 12, TZ + 45), M_BLACK, seg=24)
FLAPR = empty("FlapperHinge", (TX_ + 14, 12, TZ + 48.2))
FLAP = cyl("Flapper", 4.6, 1.2, "Z", (TX_ + 18, 12, TZ + 48.8), M_FLAP, seg=28)
FLAP.parent = FLAPR; FLAP.location = (4, 0, 0.6); FLAP.matrix_parent_inverse = Matrix.Identity(4)
pipe("TankFill", [(TX_ + 25, 0, ZG + 60), (TX_ + 25, 10, TZ + 46)], 1.0, M_CU, smooth=0)
# sink + faucet
box("Vanity", SX_ - 30, SX_ + 30, 4, 50, ZG + 40, ZG + 120, M_WALLIN)
lathe("Basin", [(0, 0), (14, 0), (16, 10), (12, 10), (0, 3)], M_PORC, ang=math.pi, seg=32, loc=(SX_, 26, ZG + 120))
FAU = pipe("Faucet", [(SX_, 40, ZG + 122), (SX_, 40, ZG + 142), (SX_, 30, ZG + 145)], 1.4, M_CHROME, smooth=1)
FH = empty("FaucetHandleRoot", (SX_ + 5, 40, ZG + 140))
box("FaucetHandle", 0, 8, -1, 1, -1, 1, M_CHROME, parent=FH)
# washer in the basement
rbox("WasherBox", 720, 840, 60, 160, ZB, ZB + 110, 4, M_WASH)
cyl("WasherDoor", 28, 2, "Y", (780, 59, ZB + 55), M_CHROME, seg=40)
WH = empty("WasherKnobRoot", (810, 59, ZB + 100)); cyl("WasherKnob", 4, 3, "Y", (0, 0, 0), M_BLACK, parent=WH)
# underground leak on the service line between the meter and the house
XLK = -60.0
LEAKG = Vector((XLK, 2, ZS + 5))
# lawn life: grass tufts + pebbles scattered on the lawn
gr = bmesh.new()
for k in range(5):
    a = k * 1.25; add_seg(gr, (0, 0, 0), (1.5 * math.cos(a), 1.5 * math.sin(a), 7), 0.3, seg=4)
GRASS = mesh_obj("GrassTuft", gr, M_GRASS); GRASS.location = (0, 0, -900)
fx.scatter(LAWN, GRASS, density=0.012, scale_min=0.6, scale_max=1.4, seed=3)
PEB = obj_from("Pebble", sphere_mesh("PebbleMe", 2.0, 1), M_PEB, loc=(0, 0, -900))
fx.scatter(SLAB, PEB, density=0.0008, scale_min=0.3, scale_max=0.8, seed=8)
# flowing water beads: main -> service -> meter -> house -> fixtures (only while water is used)
USE = [(cue("the2"), cue("inside2"))]
P_IN = Path(chaikin([Vector(p) for p in SVC1 + SVC2[1:]], 1))
beads("SvcB", P_IN, 30, 4.6, M_WB, USE, 160.0)
# leak trickle beads (slow): along the service line during the "still moves" / underground beats
P_LK = Path([Vector((XPIT + 60, -1, ZS + 3)), Vector((XLK, -1, ZS + 3))])
beads("LkB", P_LK, 6, 2.6, M_LB, [(cue("underground") - 0.3, cue("have"))], 40.0)
# leak spray at the crack (particles) + wet soil glow
LKE = cyl("LeakEmitter", 1.2, 1.0, "Y", tuple(LEAKG), M_LB, seg=8)
pm_leak = fx.particles(LKE, "rain", F(cue("underground") - 0.4), F(cue("have")), count=400)
if pm_leak:
    ps = pm_leak.particle_system.settings; ps.normal_factor = 90; ps.lifetime = 10; ps.particle_size = 1.3; ps.count = 900
    ps.instance_object.data.materials[0] = M_DRIP
# pinhole leak in the wall: rigid drips fall onto the ground floor, red glow on the pipe
DT = [cue("leak") + 0.15 + 0.32 * k for k in range(10)]
DRIPS = []
dme = sphere_mesh("DripMe", 1.1, 2); dme.materials.append(M_DRIP)
for k, td in enumerate(DT):
    o = obj_from(f"Drip{k}", dme, loc=(LEAKP.x + 0.6 * math.sin(k), LEAKP.y - 1.5, LEAKP.z - 2))
    DRIPS.append(o); windows_r(o, [(td, cue("leaks") + 0.6)])
    o.location.z = LEAKP.z - 2 + 0.0
PLATE = bpy.data.objects["WallPlate"]
fx.rigid(DRIPS, passive=[PLATE, FLOOR1], mass=0.001, friction=0.3, bounce=0.15)
for k, (o, td) in enumerate(zip(DRIPS, DT)):                     # hold each drip at the hole until its time (kinematic until td)
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(td))
        linearize(o)
    except Exception as e: print("[fx] drip kinematic key skipped", e)
LKG, B_LKG = emit_mat("PinholeGlow", (1.0, 0.25, 0.15), 0.0)
PH = obj_from("Pinhole", sphere_mesh("PinholeMe", 1.6, 2), LKG, loc=tuple(LEAKP))
glow(B_LKG, [(cue("leak") - 0.1, 0.0), (cue("leak") + 0.2, 8.0), (cue("leaks") + 0.5, 8.0), (cue("leaks") + 0.9, 0.0)])

# ================= (M) giant meter cut in half at x = MX =================
studio("MStudio", MX, ztab=-62.0, w=700)
MZ = 0.0                                                         # chamber centre height
# body: brass housing (half lathe), inlet/outlet spuds along X
half_rev("MBody", [(0, -60), (62, -60), (66, -54), (66, 42), (62, 48), (0, 48)], M_BRASS, sec=M_BRASSC, loc=(MX, 0, MZ), seg=72)
for sx in (-1, 1):
    bm = sweep_bm([Vector((MX + sx * 60, 0, MZ - 20)), Vector((MX + sx * 150, 0, MZ - 20))], [22, 22], 32, cap=False); cut_front(bm, 0.0, fill=False)
    o = mesh_obj(f"MSpud{sx}", bm, M_BRASS); solidify(o, 3.0)
    cyl(f"MNut{sx}", 27, 14, "X", (MX + sx * 140, 0, MZ - 20), M_BRASS, seg=6).scale = (1, 1, 1)
# measuring chamber: inner cavity (dark), partition plate, the nutating disc on its ball
half_rev("MChamber", [(40, -38), (46, -38), (46, 30), (40, 30)], M_CHAMB, sec=M_CHAMB, loc=(MX, 0, MZ), seg=72)
CHW = half_rev("MChamberWater", [(0, -36), (40, -36), (40, 28), (0, 28)], M_WSEC, sec=M_WSEC, loc=(MX, 0, MZ), seg=72)
box("MPartition", MX - 46, MX - 4, -1, 1, MZ - 36, MZ + 28, M_CHAMB)          # the radial partition stops the disc spinning
DISC = empty("DiscRoot", (MX, 0, MZ - 4))
bmd = bmesh.new(); bmesh.ops.create_cone(bmd, cap_ends=True, segments=64, radius1=38, radius2=38, depth=2.4)
dsk = mesh_obj("Disc", bmd, M_DISC, parent=DISC)
ball = obj_from("DiscBall", sphere_mesh("DiscBallMe", 9, 3), M_DISC); ball.parent = DISC; ball.matrix_parent_inverse = Matrix.Identity(4)
spin_ = cyl("DiscSpindle", 2.2, 20, "Z", (0, 0, 12), M_GEAR, parent=DISC)
bm = bmesh.new(); add_box(bm, -3, 3, -38, -30, -1.4, 1.4); slot = mesh_obj("DiscSlot", bm, M_TICK, parent=DISC)   # slot riding the partition
qrot(DISC, disc_q)
# pocket of water that moves with every wobble (glows on "same")
POCK = empty("PocketRoot", (MX, 0, MZ - 4))
prof = [(12, -16), (38, -16), (38, -2), (12, -2)]
pk = lathe("Pocket", prof, emit_mat("PocketGlow", (0.30, 0.92, 1.0), 2.5)[0], a0=0, ang=DEG(100), seg=16, loc=(0, 0, 0))
pk.parent = POCK; pk.matrix_parent_inverse = Matrix.Identity(4)
zrot(POCK, lambda t: 2 * math.pi * turns(t) - DEG(50))
windows(POCK, [(cue("every2"), cue("so") + 0.2), (cue("counts") - 0.3, cue("heres"))])
# beads in -> chamber -> out
P_MIN = Path(chaikin([Vector((MX - 150, -2, MZ - 20)), Vector((MX - 60, -2, MZ - 20)), Vector((MX - 30, -2, MZ - 30)),
                      Vector((MX + 10, -2, MZ - 30)), Vector((MX + 30, -2, MZ + 10)), Vector((MX + 60, -2, MZ - 20)), Vector((MX + 150, -2, MZ - 20))], 2))
MUSE = [(cue("inside2") - 0.3, cue("heres")), (cue("every3") - 0.2, cue("now"))]
beads("MB", P_MIN, 22, 3.4, M_WB, MUSE, 70.0)
beads("MBslow", P_MIN, 8, 3.0, M_LB, [(cue("even"), cue("so3") + 0.5)], 12.0)
# drive magnet on the spindle top (inside the wet chamber) + solid wall + sealed dry register above
ZW = MZ + 52                                                       # the solid wall (top of the body)
DM = empty("DriveMag", (MX, 0, ZW - 9))
box("DriveMagR", -14, 0, -4, 4, -3, 3, M_MAGR, parent=DM); box("DriveMagB", 0, 14, -4, 4, -3, 3, M_MAGB, parent=DM)
zrot(DM, lambda t: 2 * math.pi * turns(t))
WALLP = half_rev("SealWall", [(0, ZW - 3), (60, ZW - 3), (60, ZW + 3), (0, ZW + 3)], M_WALLP, sec=M_WALLP, loc=(MX, 0, 0), seg=72)
FM = empty("FollowMag", (MX, 0, ZW + 10))
box("FollowMagR", -14, 0, -4, 4, -3, 3, M_MAGR, parent=FM); box("FollowMagB", 0, 14, -4, 4, -3, 3, M_MAGB, parent=FM)
zrot(FM, lambda t: 2 * math.pi * turns(t))
# field lines between the magnets, through the wall (rotate with them)
FL = empty("FieldRoot", (MX, 0, ZW))
for k, (rx, rz) in enumerate(((16, 10), (21, 13), (26, 16))):
    for sgn in (-1, 1):
        pts = [Vector((sgn * (7 + 0.0), 0, -9))]
        for i in range(1, 15):
            a = math.pi * i / 14
            pts.append(Vector((sgn * (7 + rx * math.sin(a)), 0, -9 + 19 * (1 - math.cos(a)) / 2 + 0.0)))
        fo = poly_obj(f"Field{k}{sgn}", [tuple(p) for p in pts], 0.6, M_FIELD, seg=6); fo.parent = FL; fo.matrix_parent_inverse = Matrix.Identity(4)
zrot(FL, lambda t: 2 * math.pi * turns(t))
glow(B_FIELD, [(cue("magnet") - 0.1, 0.0), (cue("magnet") + 0.2, 4.0), (cue("gears") + 0.3, 4.0), (cue("every3"), 0.0)])
# register (sealed capsule): body, gear train, odometer wheels, dial face, sweep hand, red triangle, glass lens
ZR = ZW + 6
half_rev("RegBody", [(0, ZR), (58, ZR), (60, ZR + 4), (60, ZR + 46), (0, ZR + 46)], M_BLACK, sec=mat("RegCut", (0.12, 0.12, 0.13), rough=0.5)[0], loc=(MX, 0, 0), seg=72)
REGRIM = half_rev("RegRim", [(56, ZR + 46), (62, ZR + 46), (62, ZR + 62), (56, ZR + 62)], M_BRASS, sec=M_BRASSC, loc=(MX, 0, 0), seg=72)
GEARS = []
for k, (gx, gr_, ratio) in enumerate(((0, 9, 1.0), (16, 6, -1.5), (28, 9, 1.0), (-16, 7, -1.3), (-30, 9, 0.9))):
    g = empty(f"GearRoot{k}", (MX + gx, 4, ZR + 20 + 4 * (k % 2)))
    nt_ = 14 if gr_ > 7 else 10
    gm = cyl(f"Gear{k}", gr_, 3, "Y", (0, 0, 0), M_GEAR, parent=g, seg=nt_ * 2)
    for i in range(nt_):
        a = 2 * math.pi * i / nt_
        tb = box(f"GearT{k}_{i}", -1.0, 1.0, -1.5, 1.5, gr_ - 0.5, gr_ + 2.0, M_GEAR, parent=g); tb.rotation_euler = (0, a, 0)
    g.rotation_mode = "XYZ"
    bake(g, "rotation_euler", 1, [2 * math.pi * turns(t) * ratio * 0.5 for t in TS]); GEARS.append(g)
# dial face + odometer window (wheels show ticks, no numerals)
ZF = ZR + 46.5
half_rev("DialFace", [(0, ZF), (55, ZF), (55, ZF + 1), (0, ZF + 1)], M_FACE, sec=M_FACE, loc=(MX, 0, 0), seg=72)
for i in range(60):
    a = math.pi * i / 59
    if i % 5: continue
    bm = bmesh.new(); add_box(bm, -0.5, 0.5, 44, 51, ZF + 1, ZF + 1.6); o = mesh_obj(f"DTick{i}", bm, M_TICK); o.location = (MX, 0, 0); o.rotation_euler = (0, 0, a - math.pi / 2)
WHEELS = []
for k in range(5):
    w = empty(f"WheelRoot{k}", (MX - 26 + 11 * k, 30, ZF + 6))
    cyl(f"Wheel{k}", 5, 9, "X", (0, 0, 0), M_WHEEL, parent=w, seg=20)
    for j in range(10):
        tb = box(f"WTick{k}_{j}", -3.0, 3.0, -0.4, 0.4, 5.0, 5.4, M_WTICK, parent=w); tb.rotation_euler = (2 * math.pi * j / 10, 0, 0)
    w.rotation_mode = "XYZ"; WHEELS.append(w)
# odometer: the right wheel turns with the disc (slowly), each wheel 10x slower than the one on its right; snap per tenth
for k, w in enumerate(WHEELS):
    div = 10 ** (4 - k)
    def wf(t, div=div):
        v = turns(t) * 0.35 / div * 10
        return -2 * math.pi * (v / 10.0) if div == 1 else -2 * math.pi * (math.floor(v) + ease(v - math.floor(v)) ** 8) / 10.0
    bake(w, "rotation_euler", 0, [wf(t) for t in TS])
glow(B_WHEEL, [(cue("numbers") - 0.2, 0.0), (cue("numbers"), 1.5), (cue("now"), 0.0)])
# sweep hand (slow) + the red leak triangle (fast)
SH = empty("SweepRoot", (MX - 12, 8, ZF + 1.6))
box("SweepHand", -0.8, 0.8, -0.3, 0.3, 0, 1, M_HAND, parent=SH)
bm = bmesh.new(); add_box(bm, -0.8, 0.8, -1, 34, 0, 0.6); sh_ = mesh_obj("SweepNeedle", bm, M_HAND, parent=SH)
zrot(SH, lambda t: -2 * math.pi * turns(t) * 0.06)
TRI = empty("TriRoot", (MX + 26, 8, ZF + 1.8))
tri = prism("LeakTri", [(-6, 0), (6, 0), (0, 10.4)], -0.6, 0.6, M_TRI); tri.parent = TRI; tri.matrix_parent_inverse = Matrix.Identity(4)
tri.rotation_euler = (DEG(90), 0, 0); tri.location = (0, 0, 0.8)
cyl("TriHub", 1.6, 2, "Z", (0, 0, 0.5), M_BLACK, parent=TRI)
zrot(TRI, lambda t: -2 * math.pi * turns(t) * 0.9)
glow(B_TRI, [(0.0, 2.0), (cue("leaks"), 2.0), (cue("leaks") + 0.4, 0.0), (cue("now") - 0.1, 0.0), (cue("triangle2"), 3.0), (cue("so3"), 1.0),
             (cue("triangle3"), 4.0), (cue("water5"), 4.0), (cue("the19"), 1.0), (cue("turns2") - 0.2, 1.0), (cue("turns2"), 4.0), (cue("the21") + 0.4, 1.0)])
lens = half_rev("Lens", [(0, ZR + 60), (58, ZR + 60), (58, ZR + 62), (0, ZR + 65)], M_LENS, sec=M_LENS, loc=(MX, 0, 0), seg=72)
glow(B_WALLP, [(cue("wall") - 0.15, 0.0), (cue("wall") + 0.15, 3.0), (cue("and3") + 0.5, 0.0)])
glow(B_BRASS, [(cue("sealed") - 0.1, 0.0), (cue("sealed") + 0.15, 0.8), (cue("dry") + 0.6, 0.8), (cue("dry") + 1.0, 0.0)])
glow(B_DISC, [(cue("disc") - 0.1, 0.0), (cue("disc") + 0.2, 1.6), (cue("middle") + 0.6, 0.4), (cue("wobbles") - 0.1, 0.4), (cue("wobbles") + 0.2, 1.6), (cue("like"), 0.3),
              (cue("disc3") - 0.1, 0.3), (cue("disc3") + 0.2, 1.4), (cue("drags"), 0.3)])
glow(B_CHAMB, [(cue("chamber") - 0.1, 0.0), (cue("chamber") + 0.2, 1.2), (cue("with") + 0.4, 0.0)])
glow(B_MAGR, [(cue("magnet") - 0.1, 0.0), (cue("magnet") + 0.2, 2.0), (cue("gears"), 2.0), (cue("every3"), 0.0)])
glow(B_MAGB, [(cue("magnet") - 0.1, 0.0), (cue("magnet") + 0.2, 2.0), (cue("gears"), 2.0), (cue("every3"), 0.0)])
glow(B_GEAR, [(cue("gears") - 0.2, 0.0), (cue("gears"), 1.0), (cue("every3") + 0.3, 0.0)])
glow(B_FLAP, [(cue("flapper") - 0.1, 0.0), (cue("flapper") + 0.2, 2.5), (cue("close") - 0.2, 2.5), (cue("close"), 0.0)])

# ================= (K) a coin settling on a table at x = KX =================
studio("KStudio", KX, ztab=0.0, w=200)
COIN = empty("CoinRoot", (KX, 0, 0))
coin = cyl("Coin", 6.0, 0.9, "Z", (0, 0, 0), M_COIN, parent=COIN, seg=64)
def coin_q(t):
    t0 = cue("like") - 0.25; u = max(0.0, t - t0)
    tilt = DEG(28) * math.exp(-0.9 * u); ph = 2 * math.pi * (1.2 * u + 0.45 * u * u)      # Euler's disk: tilt falls, wobble speeds up
    n = Vector((math.sin(tilt) * math.cos(ph), math.sin(tilt) * math.sin(ph), math.cos(tilt)))
    return Vector((0, 0, 1)).rotation_difference(n)
qrot(COIN, coin_q)
bake_loc(COIN, lambda t: (KX, 0, 6.0 * math.sin(DEG(28) * math.exp(-0.9 * max(0.0, t - cue("like") + 0.25))) + 0.45))

# ================= events: everything off, valve closes, flapper leaks =================
def tap_angle(t): return -DEG(60) * (1 - ease((t - cue("tap")) / 0.4))
bake(FH, "rotation_euler", 1, [tap_angle(t) for t in TS])
WH.rotation_mode = "XYZ"; bake(WH, "rotation_euler", 1, [DEG(120) * (1 - ease((t - cue("appliance")) / 0.4)) for t in TS])
VH.rotation_mode = "XYZ"; bake(VH, "rotation_euler", 1, [DEG(90) * ease((t - cue("close") - 0.1) / 0.5) for t in TS])
FLAPR.rotation_mode = "XYZ"; bake(FLAPR, "rotation_euler", 1, [-DEG(5) if cue("the19") - 0.5 <= t < cue("close") + 0.6 else 0.0 for t in TS])
P_FL = Path([Vector((TX_ + 23, 11, TZ + 49)), Vector((TX_ + 24, 11, TZ + 44)), Vector((TX_ + 18, 11, TZ + 38)), Vector((TX_ + 8, 14, TZ + 28))])
beads("FlapB", P_FL, 7, 0.9, M_WB, [(cue("leaking") - 0.3, cue("close") + 0.4)], 9.0)
# fixture beads while the house uses water, stop at "shut off"
P_FIX = Path(chaikin([Vector((XHOUSE + 30, -1, ZS)), Vector((WX, -1, ZS)), Vector((WX, -1, ZS + 20)), Vector((TX_ + 25, -1, ZS + 20)), Vector((SX_, -1, ZS + 20)), Vector((SX_, -1, ZG + 110))], 1))
beads("FixB", P_FIX, 18, 2.2, M_WB, [(cue("the2"), cue("inside2")), (cue("so3") - 0.3, cue("tap") + 0.4)], 110.0)
EMITTERS = [LKE]
zrot(PITTRI, lambda t: -2 * math.pi * turns(t) * 0.9, base=(DEG(90), 0))

# ================= world + lights =================
fx.hdri("forest", strength=0.55, show_background=False)
M_SKY, B_SKY = new_mat("Sky")[0], None
_m = M_SKY; _nt = _m.node_tree; _b = bsdf_of(_m)
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _sep = _nt.nodes.new("ShaderNodeSeparateXYZ"); _nt.links.new(_tc.outputs["Object"], _sep.inputs[0])
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = -100; _mr.inputs[2].default_value = 2500; _nt.links.new(_sep.outputs["Z"], _mr.inputs[0])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.85, 0.88, 0.90, 1); _cr.color_ramp.elements[1].color = (0.32, 0.55, 0.88, 1)
_nt.links.new(_mr.outputs[0], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Emission Color"]); _b.inputs["Emission Strength"].default_value = 1.0
_b.inputs["Base Color"].default_value = (0, 0, 0, 1)
SKY = box("SkyBackdrop", -6000, 6000, 4900, 5000, -600, 6000, M_SKY)
for k_ in range(7):                                              # neighbour houses on the far lawn
    hx = -1300 + 520 * k_ + random.uniform(-60, 60)
    box(f"NHouse{k_}", hx, hx + 360, 2600, 2900, 0, 260, M_SIDING); prism(f"NRoof{k_}", [(hx - 30, 260), (hx + 390, 260), (hx + 180, 380)], 2580, 2920, M_ROOF)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.2; sun_d.angle = DEG(2.5); sun_d.color = (1.0, 0.95, 0.88)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (DEG(52), DEG(18), DEG(-35))
area("YFill", (300, -900, 300), 900, 6.0e6, (0.85, 0.90, 1.0), (300, 0, -40))
area("HouseKey", (600, -260, 150), 260, 3.0e5, (1.0, 0.95, 0.88), (600, 100, 60))
area("BaseKey", (400, -250, -150), 260, 2.6e5, (1.0, 0.95, 0.88), (400, 100, -180))
area("MKey", (MX - 260, -320, 200), 300, 4.5e5, (1.0, 0.95, 0.9), (MX, 0, 30))
area("MFill", (MX + 300, -260, 20), 240, 2.0e5, (0.75, 0.85, 1.0), (MX, 0, 30))
area("MTop", (MX + 40, -60, 330), 180, 1.6e5, (1.0, 0.97, 0.92), (MX, 0, 110))
area("MRim", (MX + 80, 300, 160), 200, 1.2e5, (0.6, 0.8, 1.0), (MX, 0, 40))
area("KKey", (KX - 60, -90, 80), 80, 2.2e4, (1.0, 0.95, 0.88), (KX, 0, 0))
area("KRim", (KX + 40, 80, 40), 60, 1.2e4, (1.0, 0.85, 0.6), (KX, 0, 0))
fx.glare(threshold=1.0, strength=0.35, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
M_ = lambda x, y, z: (MX + x, y, z)
TRIW = (MX + 26, 8, ZF + 2)
SHOTS = [
    (0.0, M_(30, -48, ZF + 48), TRIW, 40),                                  # hook: the red triangle creeping on the giant dial
    (cue("hiding") - 0.36, M_(28, -40, ZF + 42), TRIW, 40),
    (cue("hiding") - 0.35, (WX + 10, 220, ZG + 175), (WX, WY, ZG + 150), 34, "cut"),     # the pinhole in the wall
    (cue("leaks") - 0.01, (WX + 6, 245, ZG + 168), (WX, WY, ZG + 140), 34),
    (cue("leaks"), (520, -760, 80), (520, 0, 20), 26, "cut"),                             # house section, drips on the floor
    (cue("the"), (520, -700, 80), (520, 0, 20), 26),
    (cue("the"), M_(-8, -62, ZF + 60), (MX - 10, 25, ZF), 40, "cut"),                    # the numbers on the bill
    (cue("the2") - 0.01, M_(-6, -56, ZF + 56), (MX - 10, 25, ZF), 40),
    (cue("the2"), (-250, -1450, 20), (-220, 0, -120), 24, "cut"),                          # yard: the one pipe that feeds the house
    (cue("out") - 0.01, (-270, -1300, 10), (-240, 0, -120), 24),
    (cue("out"), (XPIT + 40, -260, -10), (XPIT + 20, 0, -60), 28, "cut"),                # meter pit by the curb
    (cue("down") - 0.01, (XPIT + 50, -240, -20), (XPIT + 20, 0, -60), 28),
    (cue("down"), (XHOUSE + 80, -300, ZS + 40), (XHOUSE + 60, 0, ZS + 10), 28, "cut"),   # or in the basement
    (cue("inside2") - 0.01, (XHOUSE + 90, -280, ZS + 40), (XHOUSE + 60, 0, ZS + 10), 28),
    (cue("inside2"), M_(60, -360, 100), (MX, 0, 20), 28, "cut"),                          # the giant meter, cut open
    (cue("disc") - 0.3, M_(30, -300, 70), (MX, 0, 0), 30),
    (cue("the8"), M_(10, -190, 95), (MX, 0, -4), 32, "cut"),                             # the disc: doesn't spin, wobbles
    (cue("coin") - 0.21, M_(-10, -175, 85), (MX, 0, -4), 32),
    (cue("coin") - 0.2, (KX + 8, -48, 30), (KX, 0, 1), 60, "cut"),                       # a coin settling on a table
    (cue("every2") - 0.01, (KX + 5, -42, 26), (KX, 0, 1), 60),
    (cue("every2"), M_(30, -200, 70), (MX, 0, -8), 32, "cut"),                           # the same pocket every wobble
    (cue("so") - 0.01, M_(10, -185, 68), (MX, 0, -8), 32),
    (cue("so"), M_(50, -440, 110), (MX, 0, 25), 28, "cut"),                              # it just counts wobbles
    (cue("heres") - 0.01, M_(40, -400, 140), (MX, 0, 50), 28),
    (cue("heres"), M_(60, -330, 210), (MX, 0, ZR + 20), 30, "cut"),                      # the register on top
    (cue("magnet") - 0.3, M_(30, -230, ZR + 60), (MX, 0, ZR + 20), 32),
    (cue("magnet") - 0.29, M_(20, -120, ZW + 15), (MX, 0, ZW), 36, "cut"),               # magnets through the solid wall
    (cue("and3") - 0.01, M_(10, -105, ZW + 12), (MX, 0, ZW + 2), 36),
    (cue("and3"), M_(0, -95, ZR + 30), (MX, 4, ZR + 22), 36, "cut"),                     # the gears
    (cue("every3") - 0.01, M_(4, -88, ZR + 32), (MX, 4, ZR + 22), 36),
    (cue("every3"), M_(-12, -30, ZF + 75), (MX - 4, 28, ZF + 4), 40, "cut"),             # the numbers roll
    (cue("now") - 0.01, M_(-10, -26, ZF + 70), (MX - 4, 28, ZF + 4), 40),
    (cue("now"), M_(28, -30, ZF + 60), (MX + 26, 8, ZF + 2), 42, "cut"),                 # the triangle: geared fast
    (cue("so3") - 0.01, M_(27, -22, ZF + 52), (MX + 26, 8, ZF + 2), 42),
    (cue("so3"), (700, -420, -10), (690, 0, -60), 26, "cut"),                            # every tap and appliance off
    (cue("then") - 0.01, (700, -400, -20), (690, 0, -60), 26),
    (cue("then"), M_(28, -32, ZF + 62), (MX + 26, 8, ZF + 2), 42, "cut"),                # watch it: it still creeps
    (cue("water5") - 0.01, M_(27, -24, ZF + 55), (MX + 26, 8, ZF + 2), 42),
    (cue("water5"), (480, -1000, 40), (480, 0, -30), 26, "cut"),                         # water is leaving your house somewhere
    (cue("the19") - 0.01, (480, -940, 40), (480, 0, -30), 26),
    (cue("the19"), (TX_ + 30, -120, TZ + 60), (TX_ + 22, 12, TZ + 42), 34, "cut"),       # the toilet flapper
    (cue("close") - 0.01, (TX_ + 26, -88, TZ + 58), (TX_ + 20, 12, TZ + 47), 34),
    (cue("close"), (VX + 10, -75, ZS + 18), (VX, 0, ZS + 6), 34, "cut"),                 # close the main shutoff
    (cue("if2") - 0.01, (VX + 8, -68, ZS + 16), (VX, 0, ZS + 6), 34),
    (cue("if2"), M_(28, -30, ZF + 60), (MX + 26, 8, ZF + 2), 42, "cut"),                 # still turns
    (cue("underground") - 0.01, M_(27, -24, ZF + 54), (MX + 26, 8, ZF + 2), 42),
    (cue("underground"), (XLK + 30, -230, ZS + 50), (XLK, 0, ZS + 5), 30, "cut"),        # the underground leak
    (cue("between") - 0.01, (XLK + 20, -260, ZS + 50), (XLK, 0, ZS + 5), 30),
    (cue("between"), (-130, -800, -10), (-130, 0, -70), 26, "cut"),                      # between the meter and the house
    (cue("have") - 0.01, (-130, -860, 0), (-130, 0, -70), 26),
    (cue("have"), (60, -1250, 120), (40, 0, -30), 24, "cut"),                           # CTA: the whole yard + house
    (DUR, (60, -1450, 140), (40, 0, -30), 24),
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
else: fx.bake_rigid(max(1, F(DT[0]) - 3), min(FRAMES, F(cue("leaks") + 1.0)))
print("[fx] fluid not used: the water runs inside closed pipes and a sealed meter chamber; keyed beads + the wobbling disc show flow, a sim cannot; leak spray = particles")

# ================= export =================
AP = {"triangle": TRIW, "dial": (MX - 10, 25, ZF + 2), "disc": (MX + 30, -2, MZ - 4), "chamber": (MX - 44, -2, MZ + 20), "drivemag": (MX + 12, -2, ZW - 9),
      "followmag": (MX + 12, -2, ZW + 10), "wall": (MX + 50, -2, ZW), "gears": (MX + 16, 2, ZR + 22), "wheels": (MX - 4, 30, ZF + 8),
      "inlet": (MX - 120, -2, MZ - 20), "outlet": (MX + 120, -2, MZ - 20), "pit": (XPIT + 20, -2, -50), "service": (-150, -2, ZS), "main": (-900, -2, -170),
      "curb": (XCURB + 15, -2, ZG + 12), "basement": (XHOUSE + 60, -2, ZS + 30), "wallleak": tuple(LEAKP), "shutoff": (VX, -2, ZS + 8),
      "flapper": (TX_ + 18, 10, TZ + 49), "toilet": (TX_ + 20, 10, TZ + 60), "faucet": (SX_, 30, ZG + 145), "washer": (780, 59, ZB + 80),
      "leak": (XLK, -2, ZS + 8), "house": (XHOUSE + 300, -2, ZG + 200), "coin": (KX, 0, 2)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "drips": [round(x, 3) for x in DT], "tap_off": round(cue("tap"), 3),
          "appliance_off": round(cue("appliance"), 3), "valve_close": round(cue("close") + 0.1, 3), "flapper_leak": [round(cue("the19") - 0.5, 3), round(cue("close") + 0.6, 3)],
          "leak_spray": [round(cue("underground") - 0.4, 3), round(cue("have"), 3)], "coin": round(cue("like") - 0.25, 3)}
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
