# What the little tank next to the water heater is for (3d-83): "That little tank next to your water heater is there because hot water has nowhere to go."
# Two stations, cut between: (H) a basement corner at the origin: a gas water heater cut open (water warms, burner + flame), the cold
# supply line from the wall with a check valve (pops in on "check"), a pressure gauge and the little expansion tank on its tee (taken away
# for the "without it" beats), hot line up, the T&P relief valve with its discharge pipe dripping into a pan (rigid drips), a utility
# sink with a dripping faucet and a washer with its hoses. (T) a giant expansion tank cut open at x = TX: steel shell, rubber diaphragm
# (shape key: pushed up by the extra water), water below, air dots above (squeezed), air valve on top, gauge on the line.
# Illustrative, not to scale (pipes thicker, tank macro). Generic parts, no brand, no text, no people.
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
# ================= expansion-tank-3d: basement water heater + giant expansion-tank cutaway =================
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

# ---------- events (all from words) ----------
T_GONE = (cue("without"), cue("thats") + 0.7)          # tank removed: the story of the closed system without it
T_GONE2 = (cue("without2"), cue("the24"))
def tank_here(t): return not (T_GONE[0] <= t < T_GONE[1] or T_GONE2[0] <= t < T_GONE2[1])
T_CV = cue("check")                                      # check valve appears
FIRE = [(cue("fires") - 0.1, cue("when") - 0.2), (cue("fires2") - 0.1, cue("thats")), (cue("heating2") - 0.3, cue("cycle") + 0.6)]
def p_house(t):
    """house line pressure (psi, for the needle only: no numbers on the dial)."""
    if cue("spike") - 0.3 <= t < cue("when"): return 50 + 140 * ease((t - cue("spike") + 0.3) / 0.6) - 140 * ease((t - cue("when") + 0.9) / 0.7)
    if cue("fires2") <= t < cue("in3"): return 50 + 55 * ease((t - cue("fires2") - 1.0) / 6.0)
    if cue("in3") <= t < cue("thats"): return 50 + 200 * ease((t - cue("fifty")) / (cue("psi") - cue("fifty") + 0.2))
    if cue("thats") <= t < cue("tank2") + 0.6: return 250 - 200 * ease((t - cue("tank2") + 0.1) / 0.6)
    if cue("heating2") - 0.3 <= t < cue("the24"): return 50 + 100 * math.sin(math.pi * clamp01((t - cue("heating2") + 0.3) / 1.4))
    return 50.0
def dia(t):
    """diaphragm: 0 = resting low (precharge), 1 = pushed up by the extra water"""
    return PW([(0, 0), (cue("extra2"), 0), (cue("only"), 1.0), (cue("cools"), 1.0), (cue("out2") + 0.3, 0.0)])(t)
def p_tank(t): return 50 + 12 * dia(t)

# ================= materials =================
M_FLOOR = concrete_mat("Floor", (0.55, 0.54, 0.52))[0]
M_BLOCK = tiles("Block", (0.40, 0.39, 0.37), (0.36, 0.355, 0.34), 0.025); M_BLOCK = M_BLOCK[0] if isinstance(M_BLOCK, tuple) else M_BLOCK
M_HEAT, B_HEAT = mat("HeaterShell", (0.55, 0.57, 0.60), rough=0.35)
M_HEATIN = mat("HeaterInside", (0.30, 0.31, 0.33), rough=0.5)[0]
M_FOAM = mat("Foam", (0.92, 0.82, 0.45), rough=0.8, noise=0.8)[0]
M_HWAT, B_HWAT = mat("HeaterWater", (0.05, 0.20, 0.55), rough=0.05, emit_rgb=WATC); B_HWAT.inputs["Transmission Weight"].default_value = 0.45
glowc(B_HWAT, [(0, 0.25, WATC), (cue("when"), 0.25, WATC), (cue("expands"), 0.9, HOTC), (cue("but"), 0.6, HOTC), (cue("fires2"), 0.6, HOTC), (cue("trapped"), 1.1, HOTC),
               (cue("thats"), 0.8, HOTC)])
M_CU, B_CU = mat("Copper", CU, rough=0.3, metallic=1.0, emit_rgb=GOLD)
glowc(B_CU, [(0, 0, GOLD), (cue("closed") - 0.05, 0, GOLD), (cue("closed") + 0.2, 1.6, GOLD), (cue("now2") - 0.3, 1.6, GOLD), (cue("now2"), 0, GOLD),
             (cue("climbs") - 0.05, 0, RED), (cue("climbs") + 0.4, 0.8, RED), (cue("psi") + 0.4, 1.6, RED), (cue("thats") + 0.4, 1.6, RED), (cue("tank2") + 0.6, 0, RED)])
M_PIPEIN = mat("PipeInside", (0.22, 0.14, 0.10), rough=0.5)[0]
M_BRASS, B_BRASS = mat("Brass", (0.85, 0.66, 0.30), rough=0.3, metallic=1.0, emit_rgb=RED)
glow(B_BRASS, [(0, 0)] + pulse(cue("never"), 2.0, hold=0.8) + pulse(cue("trapped"), 1.6, hold=1.6))
M_TANK, B_TANK = mat("TankPaint", (0.92, 0.93, 0.94), rough=0.3, emit_rgb=GOLD)
glow(B_TANK, [(0, 0)] + pulse(cue("tank2"), 1.2, hold=0.6))
M_TANKB = mat("TankBand", (0.20, 0.40, 0.75), rough=0.35)[0]
M_DIAL, B_DIAL = mat("DialFace", (0.95, 0.95, 0.93), rough=0.4, emit_rgb=(1, 1, 1)); B_DIAL.inputs["Emission Strength"].default_value = 0.25
M_NEEDLE, B_NEEDLE = emit_mat("Needle", RED, 2.0)
M_TICK = mat("Tick", (0.05, 0.05, 0.05), rough=0.5)[0]
M_RED = emit_mat("RedZone", RED, 1.5)[0]; M_GRN = emit_mat("GreenZone", (0.25, 0.9, 0.4), 1.2)[0]
M_FLAME = emit_mat("Flame", (0.35, 0.60, 1.0), 9.0)[0]
M_WB = emit_mat("WaterBead", WATC, 3.0)[0]; M_HB = emit_mat("HotBead", HOTC, 3.5)[0]
M_DRIP = mat("Drip", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=WATC)[0]; bsdf_of(M_DRIP).inputs["Emission Strength"].default_value = 1.5
M_WASH, B_WASH = mat("Washer", (0.93, 0.93, 0.92), rough=0.3)
M_HOSE, B_HOSE = mat("Hose", (0.08, 0.08, 0.09), rough=0.6, emit_rgb=RED)
glow(B_HOSE, [(0, 0)] + pulse(cue("washer"), 3.0, hold=0.9))
M_CHROME = mat("Chrome", (0.90, 0.91, 0.93), rough=0.08, metallic=1.0)[0]
M_SINK = mat("SinkTub", (0.85, 0.85, 0.82), rough=0.3)[0]
M_DARK = mat("DarkGlass", (0.02, 0.02, 0.03), rough=0.1)[0]
M_BACKD = mat("Backdrop", (0.03, 0.035, 0.045), rough=0.85)[0]
M_RUB, B_RUB = mat("Rubber", (0.04, 0.04, 0.045), rough=0.55, emit_rgb=GOLD)
glow(B_RUB, [(0, 0)] + pulse(cue("rubber"), 1.6, hold=0.9))
M_TWAT, B_TWAT = mat("TankWater", (0.10, 0.35, 0.80), rough=0.05, emit_rgb=WATC); B_TWAT.inputs["Transmission Weight"].default_value = 0.4
glow(B_TWAT, [(0, 0.5)] + pulse(cue("water10"), 2.0, base=0.5, hold=0.6))
M_AIRD, B_AIRD = emit_mat("AirDot", AIRC, 2.0)
glow(B_AIRD, [(0, 2.0), (cue("cushion") - 0.05, 2.0), (cue("cushion") + 0.2, 4.5), (cue("cushion") + 1.0, 2.0), (cue("extra2"), 2.0), (cue("only"), 4.0), (cue("cools"), 4.0),
              (cue("out2") + 0.3, 2.0)])
M_VALVE, B_VALVE = mat("AirValve", (0.85, 0.66, 0.30), rough=0.3, metallic=1.0, emit_rgb=GOLD)
glow(B_VALVE, [(0, 0)] + pulse(cue("air5"), 2.5, hold=1.6))

# ================= (H) the basement corner =================
fx.hdri("interior", strength=0.35, show_background=False)
box("Floor", -320, 320, -400, 70, -3, 0, M_FLOOR)
box("BackWall", -320, 320, 60, 70, 0, 280, M_BLOCK)
box("SideWall", -200, -190, -400, 70, 0, 280, M_BLOCK)
box("Joists", -320, 320, -480, 70, 262, 280, mat("Joist", (0.70, 0.55, 0.36), rough=0.7, noise=0.3)[0])
# water heater, cut open (back half): shell, foam, water, flue, dip tube, burner + flame
HZ0, HZ1, HR = 14.0, 160.0, 28.0
half_rev("HeaterShell", [(HR, HZ0), (HR, HZ1), (HR - 3, HZ1), (HR - 3, HZ0)], M_HEAT, sec=M_FOAM)
half_rev("HeaterTop", [(0, HZ1), (HR, HZ1), (HR, HZ1 + 3), (0, HZ1 + 3)], M_HEAT, sec=M_FOAM)
half_rev("HeaterBase", [(HR - 1, 0), (HR, 0), (HR, HZ0), (HR - 1, HZ0)], M_HEAT, sec=M_HEATIN)
half_rev("HeaterWater", [(0, HZ0 + 8), (HR - 3.2, HZ0 + 8), (HR - 3.2, HZ1 - 2), (0, HZ1 - 2)], M_HWAT, sec=M_HWAT)
half_rev("Flue", [(4.0, HZ0 + 4), (5.0, HZ0 + 4), (5.0, HZ1 + 30), (4.0, HZ1 + 30)], M_HEATIN, sec=M_HEATIN)
box("Burner", -12, 12, 0, 12, HZ0 + 1, HZ0 + 3, mat("BurnerSteel", (0.30, 0.30, 0.32), rough=0.4, metallic=0.8)[0])
FLAMES = []
for k in range(7):
    o = cyl(f"Flame{k}", 1.4, 4.0, "Z", (-9 + 3 * k, 3, HZ0 + 5.5), M_FLAME, seg=10); FLAMES.append(o)
    bake_scale(o, lambda t, k=k: (1, 1, 0.8 + 0.35 * math.sin(t * 23 + k * 1.7)))
    windows(o, FIRE)
FE = box("FlameEmitter", -11, 11, 1, 6, HZ0 + 3.5, HZ0 + 4.0, M_BACKD)
pmf = fx.particles(FE, "sparks", 1, FRAMES, count=500)
if pmf:
    ps = pmf.particle_system.settings; ps.particle_size = 0.45; ps.normal_factor = 14.0; ps.lifetime = 10; ps.effector_weights.gravity = -0.3
    ps.instance_object.data.materials[0] = emit_mat("FlameSpark", (1.0, 0.55, 0.20), 8.0)[0]
windows(FE, FIRE)
EMITTERS = [FE]
# cold supply line: wall -> check valve -> gauge tee -> expansion tank tee -> down into the heater; hot out up into the house
RP = 2.2; ZL = 205.0
COLD = [(-190, 0, ZL), (-12, 0, ZL), (-12, 0, HZ1 + 3)]
pipe("ColdLine", COLD, RP, M_CU, smooth=1)
pipe("DipTube", [(-12, 0, HZ1), (-12, 0, HZ0 + 22)], 1.4, M_HEATIN, smooth=0)
pipe("HotLine", [(12, 0, HZ1 + 3), (12, 0, ZL), (12, 0, 262)], RP, M_CU, smooth=1)
CVX = -140.0
CV = empty("CheckValve", (CVX, 0, ZL))
par(cyl("CVBody", 4.2, 13, "X", (0, 0, 0), M_BRASS, seg=20), CV); par(box("CVBonnet", -3.5, 3.5, -3.5, 3.5, 3, 8, M_BRASS), CV)
for sx in (-7.5, 7.5): par(cyl(f"CVNut{sx}", 3.4, 2.2, "X", (sx, 0, 0), M_BRASS, seg=6), CV)
bake_scale(CV, lambda t: (pop(t, T_CV, 0.3),) * 3)
# gauge (house line)
def gauge(name, loc, r, p_fn, stub=8.0):
    g = empty(name, loc)
    par(cyl(name + "Stub", 1.2, stub, "Z", (0, 0, -stub / 2), M_BRASS, seg=12), g)
    par(cyl(name + "Case", r + 0.8, 2.4, "Y", (0, 0.2, r + 0.6), M_CHROME, seg=32), g)
    par(cyl(name + "Face", r, 0.3, "Y", (0, -1.05, r + 0.6), M_DIAL, seg=32), g)
    bm = bmesh.new()
    for k in range(13):
        a = math.radians(-135 + 270 * k / 12); c, s = math.sin(a), math.cos(a)
        add_bar(bm, (c * r * 0.78, -1.3, r + 0.6 + s * r * 0.78), (c * r * 0.92, -1.3, r + 0.6 + s * r * 0.92), 0.18 * r / 6)
    par(mesh_obj(name + "Ticks", bm, M_TICK), g)
    for nm, a0, a1, m_ in (("Grn", -135, -70, M_GRN), ("Red", 45, 135, M_RED)):
        bm = bmesh.new()
        for k in range(8):
            a, b = math.radians(a0 + (a1 - a0) * k / 8), math.radians(a0 + (a1 - a0) * (k + 1) / 8)
            add_bar(bm, (math.sin(a) * r * 0.86, -1.25, r + 0.6 + math.cos(a) * r * 0.86), (math.sin(b) * r * 0.86, -1.25, r + 0.6 + math.cos(b) * r * 0.86), 0.12 * r)
        par(mesh_obj(name + nm, bm, m_), g)
    hub = empty(name + "Hub", (0, -1.5, r + 0.6)); par(hub, g)
    bm = bmesh.new(); add_bar(bm, (0, 0, -0.12 * r), (0, 0, 0.8 * r), 0.07 * r); nd = mesh_obj(name + "Needle", bm, M_NEEDLE); par(nd, hub)
    bake_rot(hub, lambda t: (0, math.radians(-135 + 270 * max(0.0, min(300.0, p_fn(t))) / 300.0), 0))
    return g
GX = -105.0
gauge("HGauge", (GX, 0, ZL + 2), 6.0, p_house)
# the expansion tank on its tee (small, standing on the line)
EX = -62.0
pipe("TankRiser", [(EX, 0, ZL), (EX, 0, ZL + 10)], 1.3, M_CU, smooth=0)
ET = empty("ExpTank", (EX, 0, ZL + 10))
par(revolve("ETShell", [(0, 0), (3, 0), (5, 2), (11, 6), (12, 10), (12, 28), (11, 33), (6, 37), (2, 38), (0, 38)], M_TANK, seg=48, closed=False), ET)
par(cyl("ETBand", 12.15, 1.6, "Z", (0, 0, 12), M_TANKB, seg=48), ET)
par(cyl("ETValve", 0.9, 3.0, "Z", (0, 0, 39.2), M_BRASS, seg=12), ET)
def et_scale(t):
    s = 1.0
    for a, b in (T_GONE, T_GONE2):
        if a - 0.01 <= t < b + 0.6:
            s = 1.0 - ease((t - a) / 0.3) + (ease((t - b) / 0.35) if t >= b else 0.0)
    return max(0.0, s)
bake_scale(ET, lambda t: (et_scale(t),) * 3)
# relief (T&P) valve + discharge pipe + drain pan; rigid drips on every heating cycle
TPX = HR + 4
box("TPBody", HR - 1, HR + 6, -3, 3, 136, 143, M_BRASS); box("TPLever", HR + 2, HR + 9, -3.5, -2.5, 143, 145, M_BRASS)
pipe("TPDischarge", [(HR + 6, 0, 139), (TPX + 6, 0, 139), (TPX + 6, 0, 14)], 1.6, M_CU, smooth=1)
PAN = open_box("DrainPan", TPX - 8, TPX + 20, -14, 14, 0, 4, 0.6, mat("Pan", (0.35, 0.36, 0.38), rough=0.4, metallic=0.6)[0], open_=("top",))
DRIPS = []; random.seed(4)
DT = [cue("drip") - 0.2 + 0.32 * k for k in range(12)]
dme = sphere_mesh("DripMe", 0.95, 2)
for k, t0 in enumerate(DT):
    o = obj_from(f"Drip{k}", dme, M_DRIP); o.location = (TPX + 6 + random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), 11.8); DRIPS.append(o)
fx.rigid(DRIPS, passive=[PAN], mass=0.001, friction=0.3, bounce=0.2)
for o, t0 in zip(DRIPS, DT):
    try:
        o.rigid_body.collision_shape = "SPHERE"
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=1); o.rigid_body.keyframe_insert("kinematic", frame=F(t0) - 1)
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(t0))
    except Exception as e: print("[fx] kinematic drip", e)
    windows_r(o, [(t0 - 0.05, cue("the24"))])
# utility sink with a dripping faucet, washer with its hoses
SX = 105.0
open_box("UtilSink", SX - 26, SX + 26, 18, 58, 62, 92, 1.5, M_SINK, open_=("top",))
for lx in (SX - 24, SX + 22): box(f"SinkLeg{lx}", lx, lx + 2, 20, 22, 0, 62, M_SINK)
tube("Faucet", [(SX, 59, 108), (SX, 50, 110), (SX, 42, 106), (SX, 42, 100)], 1.3, M_CHROME)
for k in range(4):
    o = obj_from(f"FDrop{k}", sphere_mesh(f"FDropMe{k}", 0.9, 2), M_DRIP)
    t0 = cue("faucets") - 0.1 + 0.42 * k
    bake_loc(o, lambda t, t0=t0: (SX, 42, 99 - 0.5 * 981 * max(0.0, t - t0) ** 2 if t > t0 else 99))
    windows(o, [(t0 - 0.15, t0 + 0.35)])
WX = 185.0
rbox("Washer", WX - 33, WX + 33, -10, 56, 0, 88, 3.0, M_WASH)
cyl("WasherDoor", 17, 1.5, "Y", (WX, -10.5, 48), M_CHROME, seg=40); cyl("WasherGlass", 13.5, 1.6, "Y", (WX, -11, 48), M_DARK, seg=40)
box("WasherPanel", WX - 33, WX + 33, -11, -9, 74, 86, mat("Panel", (0.75, 0.76, 0.78), rough=0.3)[0])
for k, xx in enumerate((WX - 12, WX + 2)):
    tube(f"WHose{k}", [(xx, 56, 70), (xx, 60, 100), (xx, 59, 118)], 1.4, M_HOSE)
    box(f"WValve{k}", xx - 2.5, xx + 2.5, 57, 60, 117, 123, M_BRASS)
# floor dust (scatter)
DUSTO = obj_from("DustSpeck", sphere_mesh("DustMe", 0.35, 1), mat("Dust", (0.40, 0.39, 0.37), rough=0.9)[0], (0, 0, -900))
FLOORF = box("FloorFace", -190, 300, -200, 58, 0.0, 0.05, M_FLOOR)
fx.scatter(FLOORF, DUSTO, density=0.006, scale_min=0.5, scale_max=1.6, seed=5)
# beads in the house line: expansion back to the main (no check valve yet), flow in, blocked, trapped
LINE_IN = Path([Vector((-190, 1.0, ZL)), Vector((-12, 1.0, ZL)), Vector((-12, 1.0, HZ1 + 2))])
LINE_OUT = Path([Vector((-12, 1.0, HZ1 + 2)), Vector((-12, 1.0, ZL)), Vector((-190, 1.0, ZL))])
beads("BackToMain", LINE_OUT, 14, 1.25, M_HB, [(cue("normally") - 0.1, cue("but"))], 70.0)
beads("FlowIn", LINE_IN, 14, 1.25, M_WB, [(cue("lets") - 0.1, cue("never"))], 70.0)
def blocked_fn(i, t0, amp):
    D = 120.0 - i * 2.8
    def f(t):
        s = max(0.0, (t - t0) * 60.0 - i * 9.0); x = -12 - min(s, D)
        if s >= D: x += amp * abs(math.sin((t - t0) * 9 + i))
        return (x, 1.0, ZL)
    return f
for i in range(6):
    o = obj_from(f"Blocked{i}", sphere_mesh(f"BlkMe{i}", 1.25, 2), M_HB)
    bake_loc(o, lambda t, i=i: blocked_fn(i, cue("never") - 0.2, 1.2)(t) if t < cue("now2") else blocked_fn(i, cue("trapped") - 0.8, 2.0)(t))
    windows(o, [(cue("never") - 0.2, cue("now2")), (cue("trapped") - 0.8, cue("so"))])

# ================= (T) the giant expansion tank, cut open =================
box("TBack", TX - 400, TX + 400, 120, 124, -300, 400, M_BACKD)
box("TFloor", TX - 400, TX + 400, -300, 124, -104, -100, M_FLOOR)
RT, ZD = 58.0, 70.0                                  # shell radius, diaphragm rim height
SHELL = [(0, -6), (14, -6), (30, 0), (50, 12), (RT, 30), (RT, 120), (52, 140), (34, 152), (10, 158), (0, 158),
         (0, 154), (10, 154), (33, 148), (50, 137), (RT - 3.5, 119), (RT - 3.5, 31), (48, 15), (29, 3.5), (14, -2), (0, -2)]
half_rev("TShell", SHELL, M_TANK, sec=mat("ShellCut", (0.95, 0.95, 0.96), rough=0.35)[0], loc=(TX, 0, 0))
half_rev("TBandOut", [(RT, 52), (RT + 0.4, 52), (RT + 0.4, 62), (RT, 62)], M_TANKB, loc=(TX, 0, 0))
half_rev("TPort", [(7, -60), (9, -60), (9, -4), (7, -4)], M_CU, sec=M_PIPEIN, loc=(TX, 0, 0))
half_rev("TValve", [(2.0, 156), (4.0, 156), (4.0, 172), (5.0, 172), (5.0, 178), (2.0, 178)], M_VALVE, loc=(TX, 0, 0))
half_rev("TClamp", [(RT - 3.5, ZD - 3), (RT + 0.6, ZD - 3), (RT + 0.6, ZD + 3), (RT - 3.5, ZD + 3)], M_TANKB, loc=(TX, 0, 0))
def dz_rest(r): return ZD - 22 * (1 - (r / (RT - 3.5)) ** 2)
def dz_up(r): return ZD + 44 * (1 - (r / (RT - 3.5)) ** 2)
def dome(name, z_fn, z_fn2, m_, th=1.6, nr=24, seg=48, cap=None):
    """half disc (y >= 0) following z_fn(r), thickness th; shape key Up follows z_fn2."""
    bm = bmesh.new(); rows = []
    for j in range(seg // 2 + 1):
        a = math.pi * j / (seg // 2); rows.append([])
        for i in range(nr + 1):
            r = (RT - 3.5) * i / nr
            rows[-1].append((bm.verts.new((r * math.cos(a), r * math.sin(a), z_fn(r) + th / 2)), bm.verts.new((r * math.cos(a), r * math.sin(a), z_fn(r) - th / 2))))
    for A, B_ in zip(rows, rows[1:]):
        for i in range(nr):
            for s in (0, 1):
                try: bm.faces.new([A[i][s], A[i + 1][s], B_[i + 1][s], B_[i][s]])
                except ValueError: pass
    for R_ in (rows[0], rows[-1]):
        for i in range(nr):
            bm.faces.new([R_[i][0], R_[i + 1][0], R_[i + 1][1], R_[i][1]]).material_index = 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, [m_, cap or m_]); o.location = (TX, 0, 0)
    o.shape_key_add(name="Basis"); sk = o.shape_key_add(name="Up")
    for i, v in enumerate(o.data.vertices):
        r = math.hypot(v.co.x, v.co.y); sk.data[i].co.z = v.co.z + (z_fn2(r) - z_fn(r))
    key_shape(o, "Up", dia)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
dome("Diaphragm", dz_rest, dz_up, M_RUB, th=2.2, cap=mat("RubberCut", (0.12, 0.12, 0.13), rough=0.6)[0])
# water under the diaphragm: lathe from the bottom dome up to the diaphragm, its top follows the diaphragm (shape key)
def water_prof(zf):
    prof = [(0, -1.5), (13.5, -1.5), (28.5, 4.0), (47.5, 15.5), (RT - 4.0, 31.5), (RT - 4.0, ZD - 2.0)]
    for i in range(24, -1, -1):
        r = (RT - 4.0) * i / 24; prof.append((r, zf(r) - 1.2))
    return prof
WAT = half_rev("TWater", water_prof(dz_rest), M_TWAT, sec=M_TWAT, loc=(TX, 0, 0))
WAT.shape_key_add(name="Basis"); skw = WAT.shape_key_add(name="Up")
for i, v in enumerate(WAT.data.vertices):
    r = math.hypot(v.co.x, v.co.y)
    if v.co.z > ZD - 26 and abs(v.co.z - (dz_rest(r) - 1.2)) < 0.05: skw.data[i].co.z = v.co.z + (dz_up(r) - dz_rest(r))
key_shape(WAT, "Up", dia)
half_rev("TPortWater", [(0, -60), (6.8, -60), (6.8, -1.5), (0, -1.5)], M_TWAT, sec=M_TWAT, loc=(TX, 0, 0))
# air dots between the diaphragm and the top dome: squeezed upward as the diaphragm rises
def top_z(r): return 152 - 30 * (r / RT) ** 2 if r < 50 else 119 + (RT - 3.5 - r) * 4
random.seed(17)
dme = sphere_mesh("AirMe", 1.5, 1); dme.materials.append(M_AIRD)
for k in range(90):
    r = (RT - 8) * math.sqrt(random.random()); a = random.uniform(0.15, math.pi - 0.15); u = random.uniform(0.1, 0.9)
    x, y = r * math.cos(a), r * math.sin(a); ph_ = random.uniform(0, 6.28)
    o = obj_from(f"Air{k}", dme)
    def af(t, r=r, x=x, y=y, u=u, ph_=ph_):
        d = dia(t); zb = dz_rest(r) + d * (dz_up(r) - dz_rest(r)) + 3.0; zt = top_z(r) - 3.0
        return (TX + x + 1.2 * math.sin(t * 2 + ph_), y * 0.4 - 2.0, zb + u * max(1.0, zt - zb))
    bake_loc(o, af)
# water beads up the port (expanding in) and back down (cooling out)
PORT_UP = Path([Vector((TX, -3, -58)), Vector((TX, -3, -3)), Vector((TX + 8, -3, 30))])
beads("TIn", PORT_UP, 10, 2.0, M_WB, [(cue("extra2") - 0.2, cue("only"))], 40.0)
PORT_DN = Path([Vector((TX - 8, -3, 30)), Vector((TX, -3, -3)), Vector((TX, -3, -58))])
beads("TOut", PORT_DN, 10, 2.0, M_WB, [(cue("air4") - 0.1, cue("out2") + 0.5)], 40.0)
gauge("TGauge", (TX + 30, 0, -58), 14.0, p_tank, stub=0.5)
pipe("TLine", [(TX - 160, 0, -64), (TX + 160, 0, -64)], 9.0, M_CU, smooth=0)

# ================= lights =================
area("HKey", (-120, -320, 300), 300, 1.3e5, (1.0, 0.94, 0.86), (-30, 0, 150))
area("HFill", (260, -260, 140), 240, 0.6e5, (0.80, 0.88, 1.0), (60, 0, 110))
area("HTop", (-60, -60, 255), 120, 3.0e4, (1.0, 0.96, 0.90), (-60, 0, 205))
area("TKey", (TX - 260, -300, 260), 260, 3.2e5, (1.0, 0.95, 0.9), (TX, 0, 60))
area("TFill", (TX + 280, -240, -20), 220, 1.6e5, (0.75, 0.85, 1.0), (TX, 0, 60))
fx.glare(threshold=1.0, strength=0.35, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
T_ = lambda x, y, z: (TX + x, y, z)
SHOTS = [
    (0.0, (-44, -112, 222), (EX, 0, ZL + 26), 30),                                     # hook: the little tank next to the heater
    (cue("because"), (-46, -98, 220), (EX, 0, ZL + 25), 30),
    (cue("because") + 0.01, (-46, -98, 220), (EX, 0, ZL + 25), 30),
    (cue("without"), (-30, -250, 175), (-30, 0, 160), 28),                              # pull back: heater + line; the tank goes away
    (cue("spike") - 0.35, (GX + 2, -62, ZL + 10), (GX, 0, ZL + 8), 32, "cut"),          # the gauge spikes
    (cue("when") - 0.01, (GX + 2, -56, ZL + 10), (GX, 0, ZL + 8), 32),
    (cue("when"), (-70, -310, 150), (-70, 0, 150), 28, "cut"),                          # heated water expands, back to the main
    (cue("but") - 0.01, (-75, -330, 152), (-75, 0, 152), 28),
    (cue("but"), (CVX + 18, -78, ZL + 8), (CVX + 4, 0, ZL), 32, "cut"),                  # check valve: in, never back out
    (cue("that2") - 0.01, (CVX + 22, -70, ZL + 8), (CVX + 6, 0, ZL), 32),
    (cue("that2"), (10, -420, 150), (10, 0, 140), 26, "cut"),                           # closed system
    (cue("now2"), (8, -110, 40), (0, 0, 40), 30, "cut"),                                # burner fires, water heats
    (cue("but2") - 0.01, (6, -120, 60), (0, 0, 70), 30),
    (cue("but2"), (CVX + 30, -80, ZL + 10), (CVX + 16, 0, ZL), 32, "cut"),              # trapped against the check valve
    (cue("so"), (GX + 2, -62, ZL + 10), (GX, 0, ZL + 8), 32, "cut"),                    # pressure climbs: the gauge
    (cue("in3"), (GX + 1, -46, ZL + 9), (GX, 0, ZL + 8), 32, "cut"),
    (cue("thats") - 0.01, (GX + 1, -40, ZL + 9), (GX, 0, ZL + 8), 32),
    (cue("thats"), (-42, -118, 222), (EX, 0, ZL + 24), 30, "cut"),                      # the little tank comes in
    (cue("inside") - 0.01, (-48, -104, 220), (EX, 0, ZL + 24), 30),
    (cue("inside"), T_(70, -330, 70), T_(0, 0, 60), 30, "cut"),                         # inside: diaphragm, water, air
    (cue("as") - 0.01, T_(50, -300, 72), T_(0, 0, 62), 30),
    (cue("as"), T_(40, -290, 60), T_(0, 0, 55), 30, "cut"),                             # water in, air squeezed, needle barely moves
    (cue("when2") - 0.01, T_(20, -270, 58), T_(0, 0, 52), 30),
    (cue("when2"), T_(-40, -300, 62), T_(0, 0, 55), 30, "cut"),                         # cools: air pushes it back out
    (cue("without2"), (TPX + 20, -175, 85), (TPX + 6, 0, 80), 30, "cut"),               # relief valve drips every heating cycle
    (cue("and5") - 0.01, (TPX + 22, -165, 80), (TPX + 6, 0, 76), 30),
    (cue("and5"), (150, -270, 95), (150, 0, 85), 28, "cut"),                            # faucet, washer hoses
    (cue("the24") - 0.01, (158, -250, 95), (150, 0, 85), 28),
    (cue("the24"), T_(40, -150, 165), T_(0, 0, 150), 30, "cut"),                        # the air valve: set it to your water pressure
    (cue("does") - 0.01, T_(34, -138, 162), T_(0, 0, 150), 30),
    (cue("does"), (-20, -300, 165), (-30, 0, 150), 28, "cut"),                          # CTA: the heater with its little tank
    (DUR, (-20, -380, 170), (-30, 0, 150), 28),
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
else: fx.bake_rigid(max(1, F(DT[0]) - 3), min(FRAMES, F(DT[-1] + 2.0)))
print("[fx] fluid not used: the water moves through closed pipes and a tank whose diaphragm sets the level; keyed water + beads show direction and pressure, a sim cannot; see run-log")

# ================= export =================
AP = {"tank": (EX + 12, -2, ZL + 30), "heater": (HR - 2, -4, 120), "checkvalve": (CVX, -5, ZL + 3), "gauge": (GX, -3, ZL + 14), "main": (-170, -3, ZL),
      "tp": (HR + 6, -4, 140), "drip": (TPX + 6, -2, 10), "faucet": (SX, 40, 100), "hoses": (WX - 5, 50, 100), "flame": (0, 2, HZ0 + 6),
      "diaphragm": (TX + 30, -2, ZD - 8), "twater": (TX - 25, -2, 30), "tair": (TX - 20, -2, 130), "tvalve": (TX + 3, -2, 176), "tgauge": (TX + 30, -3, -30)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "tank_gone": [[round(a, 3), round(b, 3)] for a, b in (T_GONE, T_GONE2)], "check": round(T_CV, 3),
          "fire": [[round(a, 3), round(b, 3)] for a, b in FIRE], "drips": [round(x, 3) for x in DT]}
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
