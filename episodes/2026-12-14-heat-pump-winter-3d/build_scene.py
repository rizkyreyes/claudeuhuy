# How a heat pump pulls heat out of freezing air (3d-71): "Your heat pump warms your house with heat it pulls out of freezing air."
# House cut in section (plane y = 0; camera at -y) on a snowy lot: exterior wall, an indoor air handler (A-coil + blower) with a supply
# register, two copper refrigerant lines through the wall, and the outdoor unit on its pad, cut open (front panel removed): coil + fins
# on the back, fan on top, compressor, reversing valve, expansion valve. Refrigerant = beads along the loop, blue (cold) / red (hot);
# heating: compressor -> indoor coil (red) -> liquid line -> expansion valve -> outdoor coil (blue) -> compressor. Frost builds on the
# fins (white mask), the reversing valve flips: the flow runs backwards (outdoor coil red), the fan stops, the frost melts, steam rises
# (particles), ice flakes drop (rigid body), melt water drips (Mantaflow on the laptop), then heating resumes.
# Illustrative, 1 unit = 1 cm. Generic unit, no brand, no text, no people.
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

# =====================================================================================================

# =====================================================================================================
# ================= heat-pump-winter-3d: house section, outdoor unit, refrigerant loop =================
# =====================================================================================================
# modes: "heat" (normal), "defrost" (reversed); preview in the hook (frost + steam)
T_PREV_F0, T_PREV_F1 = cue("and") - 0.1, cue("ice") + 0.2          # preview: frost grows on the fins
T_PREV_S0, T_PREV_S1 = cue("ice") + 0.2, cue("a") - 0.2            # preview: steam + fan stops
T_FROST0, T_FROST1 = cue("moisture") - 0.1, cue("airflow") + 0.2
T_FLIP = cue("reversing") - 0.05
T_DEF0, T_DEF1 = T_FLIP + 0.3, cue("flips2") + 0.1
T_MELT0, T_MELT1 = cue("ice2") - 0.2, cue("steams") + 0.6
T_FANSTOP = cue("stops") - 0.2
def defrost(t): return T_DEF0 <= t < T_DEF1
def frost(t):
    if T_PREV_F0 <= t < T_PREV_S0: return ease((t - T_PREV_F0) / (T_PREV_S0 - T_PREV_F0 - 0.2))
    if T_PREV_S0 <= t < T_PREV_S1: return 1.0 - ease((t - T_PREV_S0) / 1.6)
    if t < T_FROST0: return 0.0
    if t < T_MELT0: return 0.15 + 0.85 * ease((t - T_FROST0) / (T_FROST1 - T_FROST0))
    if t < T_MELT1: return 1.0 - ease((t - T_MELT0) / (T_MELT1 - T_MELT0))
    return 0.0
def fan_on(t):
    if T_PREV_S0 <= t < T_PREV_S1: return 0.0
    if T_FANSTOP <= t < T_DEF1: return 0.0
    return 1.0
FAN_ROT = integ(lambda t: 14.0 * fan_on(t))
STEAM_WINS = [(T_PREV_S0, T_PREV_S1), (T_MELT0 + 0.3, T_DEF1 + 0.6)]

# ================= materials =================
M_SIDING = mat("Siding", (0.62, 0.66, 0.70), rough=0.6)[0]
M_WALLCUT = mat("WallCut", (0.88, 0.82, 0.62), rough=0.9)[0]
M_DRYW = mat("Drywall", (0.86, 0.84, 0.80), rough=0.8)[0]
M_FLOOR = tiles("Planks", (0.42, 0.28, 0.16), (0.36, 0.24, 0.13), 0.012, plane="XY")
M_SNOW = mat("Snow", (0.92, 0.94, 0.98), rough=0.6, noise=0.3)[0]
M_PAD = concrete_mat("Pad", (0.55, 0.55, 0.53), 0.08)[0]
M_CASE, B_CASE = mat("UnitCase", (0.72, 0.74, 0.74), rough=0.35, metallic=0.4, emit_rgb=CYAN)
M_CASECUT = mat("CaseCut", (0.90, 0.90, 0.90), rough=0.4)[0]
M_DARK = mat("UnitDark", (0.05, 0.05, 0.06), rough=0.4)[0]
M_COMP, B_COMP = mat("Compressor", (0.13, 0.14, 0.15), rough=0.3, metallic=0.6, emit_rgb=(1.0, 0.35, 0.15))
M_COPPER, B_COPPER = mat("Copper", (0.80, 0.42, 0.22), rough=0.25, metallic=1.0, emit_rgb=GOLD)
M_BRASS, B_BRASS = mat("Brass", (0.85, 0.62, 0.28), rough=0.25, metallic=1.0, emit_rgb=GOLD)
M_EV, B_EV = mat("ExpansionValve", (0.85, 0.62, 0.28), rough=0.25, metallic=1.0, emit_rgb=CYAN)
M_RV, B_RV = mat("ReversingValve", (0.85, 0.62, 0.28), rough=0.25, metallic=1.0, emit_rgb=GOLD)
M_FANB, B_FANB = mat("FanBlade", (0.10, 0.10, 0.11), rough=0.4, emit_rgb=CYAN)
M_GRILLE = mat("Grille", (0.15, 0.15, 0.16), rough=0.4, metallic=0.5)[0]
M_HANDLER = mat("AirHandler", (0.80, 0.80, 0.78), rough=0.4, metallic=0.2)[0]
M_BLOWER, B_BLOWER = mat("Blower", (0.25, 0.26, 0.28), rough=0.35, metallic=0.6, emit_rgb=ORANGE)
M_DUCT = mat("Duct", (0.70, 0.71, 0.72), rough=0.3, metallic=0.8)[0]
M_ICE, B_ICE = mat("IceFlake", (0.85, 0.92, 1.0), rough=0.15, emit_rgb=(0.85, 0.95, 1.0)); B_ICE.inputs["Emission Strength"].default_value = 0.3
M_STEAMD = ghost_mat("SteamPuff", (0.95, 0.97, 1.0), alpha=0.10)[0]
STEAM_DOT = obj_from("SteamDot", sphere_mesh("SteamDotMesh", 1.0, 3), M_STEAMD); STEAM_DOT.location = (0, 0, -2000)
M_SNOWF, B_SNOWF = mat("Snowflake", (1, 1, 1), rough=0.5, emit_rgb=(1, 1, 1)); B_SNOWF.inputs["Emission Strength"].default_value = 0.8
M_WARM, B_WARM = emit_mat("WarmAir", ORANGE, 3.0)
M_CLEAR = ghost_mat("Clear", (0, 0, 0), alpha=0.0)[0]
M_COLD, B_COLD = emit_mat("RefCold", (0.25, 0.65, 1.0), 4.0)
M_HOT, B_HOT = emit_mat("RefHot", (1.0, 0.25, 0.10), 4.5)
M_WARMLIQ, B_WARMLIQ = emit_mat("RefWarmLiquid", (1.0, 0.62, 0.20), 3.5)
def fin_mat():
    """outdoor coil fins: thin vertical bands (aluminium) with a frost mask keyed 0..1."""
    m, nt, b = new_mat("CoilFins"); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 2.2
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    base = mix_rgb(nt, wv.outputs["Fac"], (0.35, 0.37, 0.40), (0.72, 0.74, 0.76))
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.045; nz.inputs["Detail"].default_value = 6.0; nz.inputs["Roughness"].default_value = 0.65; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    Fr = VALUE(nt, "FrostAmt", thin_keys([(t, frost(t)) for t in TS]))
    # frost covers where noise < frost level (patchy growth), full at 1
    edge = N.new("ShaderNodeMapRange"); L.new(MATH(nt, "SUBTRACT", MATH(nt, "ADD", MATH(nt, "MULTIPLY", Fr, 0.8), 0.15), nz.outputs["Fac"]), edge.inputs[0])
    edge.inputs[1].default_value = -0.04; edge.inputs[2].default_value = 0.08; edge.inputs[3].default_value = 0.0; edge.inputs[4].default_value = 1.0
    amt = MATH(nt, "MULTIPLY", edge.outputs[0], MATH(nt, "MINIMUM", MATH(nt, "MULTIPLY", Fr, 2.5), 0.92))
    L.new(mix_rgb(nt, amt, base, (0.93, 0.96, 1.0)), b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); L.new(amt, rr.inputs[0]); rr.inputs[3].default_value = 0.3; rr.inputs[4].default_value = 0.75; L.new(rr.outputs[0], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 0.6
    b.inputs["Emission Color"].default_value = (0.85, 0.95, 1.0, 1); L.new(MATH(nt, "MULTIPLY", amt, 0.25), b.inputs["Emission Strength"])
    return m, b
def thin_keys(keys, eps=1e-3):
    out = []
    for i, (t, v) in enumerate(keys):
        if i == 0 or i == len(keys) - 1 or abs(v - keys[i - 1][1]) > eps or abs(v - keys[i + 1][1]) > eps: out.append((t, v))
    return out
M_FINS, B_FINS = fin_mat()

# ================= the set: lot, house section, room =================
box("Ground", -600, 900, -400, 900, -60, 0, M_SNOW)
snow_ground = box("SnowTop", 0, 900, -400, 900, 0, 2.5, M_SNOW)
# house: exterior wall cut at y = 0 (section), interior room, floor, ceiling, back wall
box("ExtWall", -28, 0, 0, 400, 0, 290, M_SIDING).data.materials.append(M_WALLCUT)
box("WallInside", -30, -28, 0, 400, 0, 290, M_DRYW)
box("RoomFloor", -400, -28, -60, 400, -8, 0, M_FLOOR)
box("RoomBack", -400, -28, 300, 312, 0, 290, M_DRYW)
box("Ceiling", -400, 0, -60, 400, 290, 300, M_DRYW)
box("Roof", -420, 20, -80, 420, 300, 312, M_SIDING)
# indoor air handler (closet unit) cut open: case, A-coil, blower, supply duct + register
AH_X0, AH_X1, AH_Z0, AH_Z1 = -190.0, -110.0, 8.0, 170.0
open_box("AirHandler", AH_X0, AH_X1, -30, 30, AH_Z0, AH_Z1, 1.2, M_HANDLER, open_=("front",))
A_L = rbox("ACoilL", -168, -150, -2, 26, 92, 150, 0.6, M_FINS); A_L.rotation_euler = (0, math.radians(-18), 0)
A_R = rbox("ACoilR", -150, -132, -2, 26, 92, 150, 0.6, M_FINS); A_R.rotation_euler = (0, math.radians(18), 0)
BLOW = cyl("BlowerWheel", 16, 30, "Y", (0, 0, 0), M_BLOWER, seg=24); BLOW.location = (AH_X0 + 40, 12, 45)
bake_rot(BLOW, lambda t: (0, 10.0 * t, 0))
box("SupplyDuct", AH_X0 + 15, AH_X1 - 15, 0, 26, AH_Z1, 285, M_DUCT)
box("SupplyRun", AH_X1 - 15, -40, 0, 26, 262, 285, M_DUCT)
REG = box("Register", -60, -40, -2, 26, 258, 262, M_GRILLE)
# warm air beads out of the register into the room (heating), stop in defrost
WARM_PATH = Path([Vector((-50, -2, 255)), Vector((-60, -10, 220)), Vector((-110, -20, 190)), Vector((-200, -24, 160)), Vector((-300, -28, 130))])
WARM = beads("WarmAir", WARM_PATH, 10, 2.2, M_WARM, [(0.0, T_FLIP), (T_DEF1, DUR)], 70.0)
# ================= outdoor unit (cut open, front panel removed) =================
UX0, UX1, UY0, UY1, UZ0, UZ1 = 60.0, 170.0, -55.0, 55.0, 12.0, 112.0
box("UnitPad", UX0 - 10, UX1 + 10, UY0 - 10, UY1 + 10, 0, 12, M_PAD)
open_box("UnitCase", UX0, UX1, UY0, UY1, UZ0, UZ1, 1.2, M_CASE, open_=("front", "top"))
COIL = box("OutdoorCoil", UX0 + 3, UX1 - 3, 38, 50, UZ0 + 6, UZ1 - 8, M_FINS)
COIL_L = box("OutdoorCoilSide", UX0 + 2, UX0 + 12, -40, 38, UZ0 + 6, UZ1 - 8, M_FINS)
# fan on top (grille ring + 3 blades)
FANC = (115.0, 0.0, UZ1 + 4.0)
revolve("FanShroud", tube_prof(40, 44, UZ1 - 1, UZ1 + 9), M_GRILLE, ang=2 * math.pi, seg=48, loc=(FANC[0], FANC[1], 0))
FAN = empty("Fan"); FAN.location = FANC
for k in range(3):
    bl = rbox(f"FanBlade{k}", 4, 37, -6, 6, -0.8, 0.8, 1.5, M_FANB); bl.parent = FAN; bl.matrix_parent_inverse = Matrix.Identity(4)
    bl.rotation_euler = (math.radians(14), 0, math.radians(120 * k))
cyl("FanHub", 6, 6, "Z", FANC, M_DARK, seg=24)
bake_rot(FAN, lambda t: (0, 0, FAN_ROT[min(FRAMES - 1, int(round(t * FPS)))]))
glow(B_FANB, pulse(cue("fan") - 0.05, 1.5, hold=0.8, down=0.5) + pulse(cue("fan2") - 0.05, 1.5, hold=0.6, down=0.5))
# compressor, reversing valve, expansion valve
COMP = lathe("Compressor", [(0.0, UZ0), (15.0, UZ0), (16.0, UZ0 + 6), (16.0, UZ0 + 40), (12.0, UZ0 + 48), (0.0, UZ0 + 50)], M_COMP, ang=2 * math.pi, seg=40, loc=(88, 8, 0))
glow(B_COMP, pulse(cue("compressor") - 0.05, 0.12, hold=1.5, down=0.6))
RV = cyl("ReversingValve", 3.2, 16, "X", (132, -4, 64), M_RV, seg=20)
glow(B_RV, pulse(cue("reversing") - 0.1, 3.5, hold=1.0, down=0.6) + pulse(cue("flips2") - 0.1, 2.5, hold=0.6, down=0.5))
RV_SLIDE = cyl("RVSlide", 2.0, 6, "X", (0, 0, 0), M_STEEL if "M_STEEL" in dir() else M_BRASS, seg=16)
bake_loc(RV_SLIDE, lambda t: (128.0 + (8.0 if defrost(t) else 0.0), -7.4, 64))
EV = cyl("ExpansionValve", 2.4, 6, "Z", (158, -4, 30), M_EV, seg=16)
glow(B_EV, pulse(cue("tiny") - 0.05, 3.0, hold=1.2, down=0.5))
# ================= refrigerant loop (copper lines + beads) =================
P = lambda x, y, z: Vector((x, y, z))
CI = P(88, -4, 60); CO = P(96, -4, 56)                 # compressor in / out (top)
LOOP = {   # heating-direction polylines
    "dis": [P(96, -4, 60), P(96, -4, 74), P(124, -4, 74), P(124, -4, 64)],                       # compressor -> reversing valve
    "gas": [P(140, -4, 64), P(150, -4, 84), P(150, -4, 92), P(40, -4, 92), P(-30, -4, 92), P(-100, -4, 92), P(-120, -4, 150)],   # RV -> indoor coil
    "icoil": [P(-120, -4, 150), P(-160, -4, 140), P(-122, -4, 130), P(-160, -4, 120), P(-122, -4, 110), P(-160, -4, 100), P(-140, -4, 95)],
    "liq": [P(-140, -4, 95), P(-140, -4, 60), P(-30, -4, 40), P(40, -4, 40), P(158, -4, 40), P(158, -4, 33)],                    # liquid line -> EV
    "ocoil": [P(158, -4, 27), P(158, -4, 20), P(70, -4, 24), P(158, -4, 40), P(70, -4, 52), P(158, -4, 66), P(70, -4, 80), P(158, -4, 94), P(132, -4, 100)],
    "suc": [P(132, -4, 100), P(132, -4, 72), P(108, -4, 72), P(108, -4, 66), P(88, -4, 66), P(88, -4, 60)],                       # -> RV -> compressor in
}
# the outdoor coil serpentine sits in front of the fins (y = 34), the others in front of the wall section (y = -4)
LOOP["ocoil"] = [Vector((p.x, 34.0, p.z)) for p in LOOP["ocoil"]]
LOOP["ocoil"][0] = P(158, -4, 27); LOOP["ocoil"][-1] = P(132, -4, 100)
LINES = {}
for k_, pts in LOOP.items():
    o, cp = tube(f"Line_{k_}", pts, 1.6 if k_ in ("gas", "suc") else 1.2, M_COPPER, seg=14); LINES[k_] = cp
glow(B_COPPER, pulse(cue("loop") - 0.1, 0.9, hold=1.5, down=0.6))
HEAT_COL = {"dis": M_HOT, "gas": M_HOT, "icoil": M_HOT, "liq": M_WARMLIQ, "ocoil": M_COLD, "suc": M_COLD}
DEF_COL = {"dis": M_HOT, "gas": M_COLD, "icoil": M_COLD, "liq": M_WARMLIQ, "ocoil": M_HOT, "suc": M_HOT}
HEAT_WINS = [(0.0, T_FLIP), (T_DEF1, DUR)]
DEF_WINS = [(T_DEF0, T_DEF1)]
REF_BEADS = []
for k_, pts in LINES.items():
    pth = Path(pts); n = max(3, int(pth.L / 9))
    REF_BEADS += beads(f"RefH_{k_}", pth, n, 1.5, HEAT_COL[k_], HEAT_WINS, 34.0)
    # defrost: reversed direction except the compressor discharge (always out of the compressor)
    REF_BEADS += beads(f"RefD_{k_}", pth, n, 1.5, DEF_COL[k_], DEF_WINS, 34.0 if k_ == "dis" else -34.0)
glow(B_COLD, [(0, 4.0), (cue("colder") - 0.05, 4.0), (cue("colder") + 0.2, 8.0), (cue("air2") + 0.6, 4.0)])
glow(B_HOT, [(0, 4.5), (cue("hot") - 0.05, 4.5), (cue("hot") + 0.2, 9.0), (cue("hot") + 0.9, 4.5)])
# heat arrows: outdoor air -> coil (cyan wisps), indoor coil -> blower air (orange)
AIR_IN = Path([Vector((190, -60, 70)), Vector((175, -20, 66)), Vector((150, 20, 62)), Vector((115, 30, 80)), Vector((115, 0, UZ1 + 30)), Vector((115, 0, UZ1 + 90))])
M_AIRB, B_AIRB = emit_mat("OutdoorAir", (0.6, 0.85, 1.0), 2.0)
AIRB = beads("OutdoorAirflow", AIR_IN, 12, 1.4, M_AIRB, [(0.0, T_PREV_S0), (T_PREV_S1, T_FANSTOP), (T_DEF1, DUR)], 110.0)
# ================= frost: ice flakes (rigid), steam (particles), melt water (Mantaflow on the laptop), snow =================
FLAKES = []
random.seed(17)
for k in range(9):
    x = UX0 + 15 + 9 * k
    f_ = rbox(f"IceFlake{k}", -2.0, 2.0, -0.5, 0.5, -1.2, 1.2, 0.3, M_ICE, seg=1); f_.location = (x, 36.0, UZ0 + 20 + 7 * (k % 4))
    f_.rotation_euler = (random.random(), random.random(), random.random()); FLAKES.append(f_)
PADC = box("PadCollider", UX0, UX1, -50, 50, UZ0 - 0.5, UZ0, None); PADC.hide_render = True; PADC.display_type = "WIRE"
fx.rigid(FLAKES, passive=[PADC], mass=0.01, friction=0.6, bounce=0.1)
T_RIG0 = T_MELT0 + 0.4
for i, f_ in enumerate(FLAKES):
    windows_r(f_, [(T_FROST1 - 0.5, T_DEF1)])
    try:
        f_.rigid_body.kinematic = True; f_.rigid_body.keyframe_insert("kinematic", frame=F(T_RIG0 + 0.12 * i) + 1)
        f_.rigid_body.kinematic = False; f_.rigid_body.keyframe_insert("kinematic", frame=F(T_RIG0 + 0.12 * i) + 2)
    except Exception as e: print("kinematic keys skipped", e)
try: scene.rigidbody_world.substeps_per_frame = 20
except Exception: pass
STEAM_E = box("SteamEmitter", UX0 + 6, UX1 - 6, -20, 45, UZ1 - 4, UZ1 - 2, M_CLEAR)
pm_s = fx.particles(STEAM_E, "dust", F(T_PREV_S0), F(T_DEF1 + 0.6), count=1800)
particle_mat(pm_s, M_STEAMD, 8.0, 60.0, 80, -0.06)
for pm_ in (pm_s,):
    try: pm_.particle_system.settings.instance_object = STEAM_DOT; pm_.particle_system.settings.size_random = 0.7
    except Exception as e: print("steam dot skipped", e)
windows(STEAM_E, STEAM_WINS)
STEAM_E2 = box("SteamEmitterSide", UX0 + 2, UX0 + 6, -40, 40, UZ0 + 10, UZ1 - 10, M_CLEAR)
pm_s2 = fx.particles(STEAM_E2, "dust", F(T_PREV_S0), F(T_DEF1 + 0.6), count=600)
particle_mat(pm_s2, M_STEAMD, 6.0, 30.0, 60, -0.05)
try: pm_s2.particle_system.settings.instance_object = STEAM_DOT; pm_s2.particle_system.settings.size_random = 0.7
except Exception as e: print("steam dot skipped", e)
windows(STEAM_E2, STEAM_WINS)
SNOWE = box("SnowEmitter", -500, 700, -400, 300, 420, 421, M_CLEAR)
pm_n = fx.particles(SNOWE, "rain", -240, FRAMES, count=2400)
particle_mat(pm_n, M_SNOWF, 0.55, -25.0, 260, 0.06)
EMITTERS = [STEAM_E, STEAM_E2, SNOWE]
# snow clumps on the lot (Geometry Nodes scatter)
CLUMP = obj_from("SnowClump", sphere_mesh("ClumpMesh", 4.0, 2), M_SNOW); CLUMP.scale = (1.0, 1.0, 0.45); CLUMP.location = (0, 0, -900)
fx.scatter(snow_ground, CLUMP, density=0.0009, scale_min=0.5, scale_max=1.6, seed=8)
FL_DOM = box("MeltDomain", UX0, UX1, -40, 52, UZ0 - 2, UZ0 + 40, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("MeltInflow", sphere_mesh("MeltInMesh", 2.5), None, (115.0, 40.0, UZ0 + 32)); FL_IN.display_type = "WIRE"
fx.fluid_domain(FL_DOM, FL_IN, eff=[PADC], res=64, start=F(T_MELT0), end=F(min(T_MELT0 + 3.0, T_DEF1)), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try: FL_DOM.data.materials.append(M_ICE); windows(FL_DOM, [(T_MELT0, T_DEF1)])
    except Exception as e: print("fluid material skipped", e)

# ================= lights + world =================
fx.hdri("sunrise", strength=0.5, rotation_deg=200.0, show_background=True)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "0.6"))
area("Key", (-200, -420, 380), 300, 2.4e5 * LS, (0.82, 0.88, 1.0), (60, 0, 60))
area("Fill", (420, -360, 80), 220, 1.0e5 * LS, (0.78, 0.86, 1.0), (110, 0, 60))
area("RoomLamp", (-200, -120, 260), 150, 0.8e5 * LS, (1.0, 0.82, 0.58), (-150, 0, 100))
area("UnitTop", (115, -140, 260), 120, 0.5e5 * LS, (1.0, 0.96, 0.9), (115, 0, 80))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 50000
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-10, -700, 210), (-10, 0, 100), 35),                                     # hook: snowy house + unit, heat flowing in
    (cue("and") - 0.05, (130, -250, 120), (115, 10, 62), 45, "cut"),               # frost grows on the fins (preview)
    (cue("thats"), (140, -300, 150), (115, 10, 80), 45),                            # steam, not smoke
    (cue("a"), (-10, -720, 190), (-10, 0, 100), 34, "cut"),                         # the whole loop
    (cue("first"), (175, -80, 44), (158, -4, 33), 50, "cut"),                       # expansion valve
    (cue("air2") + 0.3, (170, -100, 50), (150, 0, 38), 50),
    (cue("even"), (120, -210, 75), (112, 25, 60), 45, "cut"),                       # outdoor coil soaks heat up
    (cue("so"), (130, -240, 190), (115, 10, 95), 45, "cut"),                        # fan pulls air across
    (cue("the6") - 0.1, (120, -200, 70), (112, 25, 58), 45, "cut"),                 # refrigerant boils
    (cue("compressor") - 0.15, (112, -165, 62), (92, 0, 42), 50, "cut"),             # compressor squeezes, hot
    (cue("it8"), (-120, -230, 130), (-140, 0, 115), 45, "cut"),                     # indoor coil + blower
    (cue("rooms") - 0.2, (-150, -330, 190), (-170, 0, 170), 40),                    # warm air into the room
    (cue("then2"), (-10, -720, 190), (-10, 0, 100), 34, "cut"),                     # the loop repeats
    (cue("but"), (125, -170, 78), (112, 30, 60), 45, "cut"),                        # frost on the fins
    (cue("block") - 0.2, (140, -230, 110), (115, 20, 62), 45),
    (cue("so3"), (145, -80, 72), (132, -4, 64), 50, "cut"),                         # reversing valve flips
    (cue("for"), (120, -330, 120), (112, 0, 62), 42, "cut"),                        # defrost: hot gas outside
    (cue("the17"), (130, -230, 190), (115, 10, 100), 45, "cut"),                    # fan stops, ice melts, steam
    (cue("then3"), (-10, -700, 210), (-10, 0, 100), 35, "cut"),                      # back to heating
    (cue("have"), (-10, -720, 220), (-10, 0, 100), 34, "cut"),                       # CTA
    (DUR, (-10, -820, 240), (-10, 0, 100), 34),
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
else: fx.bake_rigid(max(1, F(T_RIG0) - 5), min(FRAMES, F(T_DEF1) + 5))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)




# ================= export cues, events and projected anchors for the typography =================
AP = {"unit": (UX0 + 8.0, UY0, 95.0), "coil": (150.0, 34.0, 88.0), "ev": (158.0, -4.0, 36.0), "rv": (138.0, -4.0, 68.0), "comp": (102.0, 0.0, 48.0),
      "fan": (FANC[0] + 42.0, 0.0, UZ1 + 9.0), "icoil": (-122.0, -4.0, 148.0), "blower": (AH_X0 + 52.0, -2.0, 80.0), "register": (-50.0, 0.0, 257.0),
      "lines": (20.0, -4.0, 92.0), "frost": (100.0, 34.0, 60.0), "steam": (115.0, 0.0, UZ1 + 45.0), "house": (-200.0, 0.0, 200.0), "outair": (180.0, -40.0, 68.0)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "preview_frost": RR(T_PREV_F0, T_PREV_S0), "preview_steam": RR(T_PREV_S0, T_PREV_S1),
          "frost": RR(T_FROST0, T_FROST1), "flip": round(T_FLIP, 3), "defrost": RR(T_DEF0, T_DEF1), "fan_stop": round(T_FANSTOP, 3), "melt": RR(T_MELT0, T_MELT1),
          "flakes": round(T_RIG0, 3), "flip_back": round(cue("flips2"), 3), "fan_restart": round(T_DEF1, 3)}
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
