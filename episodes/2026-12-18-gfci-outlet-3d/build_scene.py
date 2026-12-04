# How the outlet by your sink knows to cut the power (3d-80): "The outlet by your sink counts the electricity going out and coming back."
# Two stations, cut between: (B) a bathroom vanity at the origin: tiled wall with an x-ray strip (studs, the supply cable into the
# GFCI box, the LOAD cable to a second outlet with a night light), counter + basin full of water, a hair dryer on the counter plugged
# into the GFCI (it slips into the sink: Mantaflow splash, laptop bake; a red leak path through the water to the metal drain = ground).
# (G) a giant GFCI cutaway at x = GX, laid out vertically for 9:16: hot (black) and neutral (white) bars run down through a sensing
# ring (toroid wound with copper), field rings around each bar, a small circuit board, the solenoid + plunger, a latch, two pairs of
# spring-loaded contacts, the TEST button with its resistor wire around the ring, the RESET button.
# Illustrative, 1 unit = 1 cm (the GFCI macro not to scale). Generic parts, no brand, no text, no people.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--bake-fluid]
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

# =====================================================================================================
# ================= gfci-outlet-3d: bathroom vanity + giant GFCI cutaway =================
# =====================================================================================================
GX = 3000.0
ELEC = (1.0, 0.78, 0.22); LEAK = (1.0, 0.22, 0.12); WARM = (1.0, 0.80, 0.55); LEDG = (0.25, 1.0, 0.35)
DEG = math.radians
FLUID_BAKE = "--bake-fluid" in ARGS
# ---------- events (all from words) ----------
TRIPS = [  # (solenoid fires, plunger yanks, contacts open, contacts close)
    (cue("cuts") - 0.35, cue("cuts") - 0.12, cue("cuts") + 0.05, cue("power2")),
    (cue("fires"), cue("yanks"), cue("snap"), cue("thats")),
    (cue("trip") - 0.35, cue("trip") - 0.15, cue("trip"), cue("closes")),
    (cue("test2") - 0.05, cue("test2") + 0.05, cue("test2") + 0.15, cue("and5")),
    (cue("dead") - 0.30, cue("dead") - 0.15, cue("dead"), cue("has2")),
]
T_SLIP, T_SPLASH, T_BACK = cue("slips"), cue("slips") + 0.55, cue("thats")
T_TESTP, T_RESETP = cue("test"), cue("reset")
def powered(t): return not any(o <= t < c for s, p, o, c in TRIPS)
def leak(t):
    """0..1 ground-fault leak (current that does not come back)."""
    if cue("missing") - 0.2 <= t < cue("power2"): return smooth_step(t, cue("missing") - 0.2, 0.5)
    if T_SPLASH <= t < T_BACK: return smooth_step(t, T_SPLASH, 0.4)
    return 0.0
def testleak(t): return 1.0 if (T_TESTP + 0.2 <= t < cue("reset") and powered(t)) or (cue("test2") <= t < cue("test2") + 0.15) else 0.0
def imbalance(t): return powered(t) * max(leak(t), testleak(t))
def sol_glow(t):
    for s, p, o, c in TRIPS:
        if s <= t < o + 0.15: return 1.0
    return 0.0
def plunger(t):
    for s, p, o, c in TRIPS:
        if p - 0.02 <= t < c: return smooth_step(t, p, 0.10)
    return 0.0
def contacts_open(t):
    for s, p, o, c in TRIPS:
        if o <= t < c: return smooth_step(t, o, 0.08)
    return 0.0
def in_sink(t): return T_SLIP <= t < T_BACK
DRY_REST, DRY_SINK = Vector((-38, -24, 93.5)), Vector((0, -26, 80.5))
def dryer_loc(t):
    if t < T_SLIP or t >= T_BACK: return DRY_REST
    p = (t - T_SLIP) / 0.55
    if p >= 1: return DRY_SINK + Vector((0, 0, 0.4 * math.sin(6 * (t - T_SPLASH)) * math.exp(-2 * (t - T_SPLASH))))
    pe = ease(p); v = DRY_REST.lerp(DRY_SINK, pe); v.z += 8 * math.sin(math.pi * pe) * (1 - pe); return v
def dryer_rot(t):
    if t < T_SLIP or t >= T_BACK: return (0, 0, DEG(-20))
    p = ease((t - T_SLIP) / 0.55); return (DEG(35) * p, DEG(-25) * p, DEG(-20) + DEG(30) * p)
ST_P = [powered(t) for t in TS]
def wins_of(fn):
    out = []; cur = None
    for t in TS:
        v = fn(t)
        if v and cur is None: cur = t
        if not v and cur is not None: out.append((cur, t)); cur = None
    if cur is not None: out.append((cur, DUR + 1))
    return out
def keys_from(fn, scale=1.0):
    return [(t, v * scale) for t, v in fn_keys(lambda t: float(fn(t)))]

# ================= materials =================
M_TILE = tiles("WallTile", (0.86, 0.88, 0.88), (0.72, 0.74, 0.75), 0.11)
M_TILE = M_TILE[0] if isinstance(M_TILE, tuple) else M_TILE
M_FLOOR = mat("FloorTile", (0.30, 0.30, 0.32), rough=0.35, noise=0.04)[0]
M_COUNTER = mat("Counter", (0.88, 0.87, 0.84), rough=0.15, noise=0.08)[0]
M_CAB = mat("Vanity", (0.18, 0.24, 0.30), rough=0.45)[0]
M_PORC = mat("Porcelain", (0.95, 0.95, 0.94), rough=0.12)[0]
M_CHROME = mat("Chrome", (0.90, 0.91, 0.93), rough=0.08, metallic=1.0)[0]
M_DRAIN, B_DRAIN = mat("DrainMetal", (0.75, 0.76, 0.78), rough=0.2, metallic=1.0, emit_rgb=LEAK)
M_WAT, B_WAT, _va = water_sec("SinkWater", glow_rgb=LEAK)
M_STUD = mat("Stud", (0.80, 0.63, 0.42), rough=0.7, noise=0.3)[0]
M_BACKDRY = mat("BackDrywall", (0.30, 0.30, 0.29), rough=0.9)[0]
def xray_mat(name):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (0.80, 0.88, 0.94, 1); b.inputs["Roughness"].default_value = 0.4; b.inputs["Alpha"].default_value = 0.07
    try: m.surface_render_method = "BLENDED"
    except Exception: pass
    return m
M_XRAY = xray_mat("XrayWall")
M_EDGE = emit_mat("XrayEdge", CYAN, 1.5)[0]
M_BOXB = mat("OutletBox", (0.10, 0.30, 0.85), rough=0.4)[0]
M_PLATE = mat("CoverPlate", (0.95, 0.95, 0.93), rough=0.3)[0]
M_SLOT = mat("Slot", (0.03, 0.03, 0.03), rough=0.6)[0]
M_TESTB = mat("TestButton", (0.20, 0.20, 0.22), rough=0.4)[0]
M_RESETB = mat("ResetButton", (0.97, 0.97, 0.95), rough=0.35)[0]
M_LED, B_LED = mat("GfciLed", (0.05, 0.1, 0.05), rough=0.3, emit_rgb=LEDG)
M_DRYB = mat("DryerBody", (0.10, 0.11, 0.13), rough=0.35)[0]
M_DRYN, B_DRYN = mat("DryerNozzle", (0.08, 0.08, 0.09), rough=0.5, emit_rgb=(1.0, 0.40, 0.10))
M_CORD = mat("Cord", (0.04, 0.04, 0.04), rough=0.6)[0]
M_NL, B_NL = mat("NightLight", (0.95, 0.94, 0.90), rough=0.3, emit_rgb=WARM)
def cable_mat(name): return mat(name, (0.93, 0.88, 0.70), rough=0.55, emit_rgb=ELEC)
M_LEAKB = emit_mat("LeakBead", LEAK, 10.0)[0]
M_ELEC = emit_mat("Electron", ELEC, 10.0)[0]
M_BACKD = mat("Backdrop", (0.03, 0.035, 0.045), rough=0.85)[0]
M_HOUS = mat("Housing", (0.17, 0.18, 0.20), rough=0.45)[0]
M_HCUT, B_HCUT = mat("HousingCut", (0.72, 0.74, 0.78), rough=0.35, emit_rgb=(1, 1, 1)); B_HCUT.inputs["Emission Strength"].default_value = 0.06
M_CORE, B_CORE = mat("RingGlow", (0.0, 0.0, 0.0), rough=0.35, emit_rgb=CYAN, alpha=0.0)
try: M_CORE.surface_render_method = "BLENDED"
except Exception: pass
M_WIND, B_WIND = winding_mat("RingWinding", (0.95, 0.50, 0.26), 3.0, CYAN)
M_PCB = mat("Board", (0.05, 0.30, 0.15), rough=0.45)[0]
M_CHIP, B_CHIP = mat("Chip", (0.04, 0.04, 0.05), rough=0.35, emit_rgb=CYAN)
M_SOLC, B_SOLC = winding_mat("SolenoidWire", (0.95, 0.50, 0.26), 2.2, CYAN)
M_STEEL, B_STEEL = mat("Steel", (0.62, 0.64, 0.68), rough=0.3, metallic=1.0, emit_rgb=GOLD)
M_SILV = mat("Contact", (0.86, 0.87, 0.90), rough=0.2, metallic=1.0)[0]
M_SPRING = mat("Spring", (0.74, 0.76, 0.80), rough=0.25, metallic=1.0)[0]
M_RES, B_RES = mat("TestWire", (0.90, 0.70, 0.30), rough=0.3, metallic=1.0, emit_rgb=LEAK)

# ================= (B) the bathroom =================
WT = 14.0
box("Floor", -220, 220, -260, WT, -2, 0, M_FLOOR)
box("BackDry", -220, 220, 12.8, WT, 0, 260, M_BACKDRY)
XR = (-120.0, 62.0)                                # x-ray strip of the wall (outlet 2 .. GFCI .. supply)
XZ = (95.0, 200.0)
for nm, a in (("TileL", (-220, XR[0], 0, 260)), ("TileR", (XR[1], 220, 0, 260)), ("TileB", (XR[0], XR[1], 0, XZ[0])), ("TileT", (XR[0], XR[1], XZ[1], 260))):
    box(nm, a[0], a[1], 0, 1.2, a[2], a[3], M_TILE)
box("Xray", XR[0], XR[1], 0, 1.2, XZ[0], XZ[1], M_XRAY)
for nm, a in (("EdgeL", (XR[0] - 0.3, XR[0] + 0.3, XZ[0], XZ[1])), ("EdgeR", (XR[1] - 0.3, XR[1] + 0.3, XZ[0], XZ[1])),
              ("EdgeB", (XR[0], XR[1], XZ[0] - 0.3, XZ[0] + 0.3)), ("EdgeT", (XR[0], XR[1], XZ[1] - 0.3, XZ[1] + 0.3))):
    box(nm, a[0], a[1], -0.3, 0.1, a[2], a[3], M_EDGE)
for i in range(-6, 6):
    x = i * 40.6 + 10
    box(f"Stud{i}", x - 1.9, x + 1.9, 1.2, 12.8, 0, 260, M_STUD)
# vanity + counter + basin
for nm, a in (("VanL", (-70, -68, -56, 0, 0, 84)), ("VanR", (68, 70, -56, 0, 0, 84)), ("VanBot", (-70, 70, -56, 0, 0, 8)), ("VanBack", (-70, 70, -2, 0, 0, 84))):
    box(nm, *a, M_CAB)
box("VanFront", -68, 68, -56, -55.4, 8, 84, M_XRAY)
for nm, a in (("VanEdgeT", (-68, 68, 83.6, 84)), ("VanEdgeB", (-68, 68, 8, 8.4))): box(nm, a[0], a[1], -56.3, -55.9, a[2], a[3], M_EDGE)
CT = box("Counter", -72, 72, -58, 0, 84, 88, M_COUNTER)
HOLE = cyl("BasinHole", 21, 20, "Z", (0, -26, 86), None, seg=48); HOLE.scale = (1.35, 1.0, 1.0); HOLE.hide_render = True; HOLE.display_type = "WIRE"
boolean(CT, HOLE, "BasinCut")
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=20.5)
bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_outer=True)
BASIN = mesh_obj("Basin", bm, M_PORC); BASIN.location = (0, -26, 86); BASIN.scale = (1.35, 1.0, 0.72); solidify(BASIN, 1.2)
try: BASIN.data.shade_smooth()
except Exception: pass
WATER = cyl("Water", 25.5, 7.0, "Z", (0, -26, 80.0), M_WAT, seg=48); WATER.scale = (1.3, 0.97, 1.0)
cyl("DrainRing", 2.6, 0.6, "Z", (0, -26, 71.6), M_DRAIN, seg=24)
DRAINP = tube("DrainPipe", [(0, -26, 71), (0, -26, 60), (0, -20, 52), (0, -8, 50), (0, 4, 50)], 2.0, M_DRAIN)[0]
glow(B_WAT, [(0, 0), (T_SPLASH + 0.3, 0), (T_SPLASH + 0.8, 0.8), (cue("snap") + 0.02, 0.8), (cue("snap") + 0.1, 0)])
glow(B_DRAIN, [(0, 0), (T_SPLASH + 0.3, 0), (T_SPLASH + 0.8, 2.5), (cue("snap") + 0.02, 2.5), (cue("snap") + 0.1, 0)])
# faucet
cyl("FaucetBase", 3.0, 4.0, "Z", (0, -4, 90), M_CHROME, seg=24)
tube("FaucetSpout", [(0, -4, 92), (0, -4, 104), (0, -10, 108), (0, -16, 104)], 1.4, M_CHROME)
# outlets: the GFCI (right of the basin) and outlet 2 (left, downstream on LOAD)
GF = Vector((44, 0, 112)); O2 = Vector((-100, 0, 112))
for nm, c in (("G", GF), ("O", O2)):
    for pn, a in ((nm + "BoxL", (-2.9, -2.6, 1.2, 8.5, -3.8, 3.8)), (nm + "BoxR", (2.6, 2.9, 1.2, 8.5, -3.8, 3.8)), (nm + "BoxB", (-2.9, 2.9, 8.2, 8.5, -3.8, 3.8)),
                  (nm + "BoxT", (-2.9, 2.9, 1.2, 8.5, 3.5, 3.8)), (nm + "BoxD", (-2.9, 2.9, 1.2, 8.5, -3.8, -3.5))):
        box(pn, c.x + a[0], c.x + a[1], a[2], a[3], c.z + a[4], c.z + a[5], M_BOXB)
    rbox(nm + "Plate", c.x - 3.5, c.x + 3.5, -0.75, -0.3, c.z - 5.7, c.z + 5.7, 0.25, M_PLATE)
    for k, dz in enumerate((3.0, -3.0)):
        for sx, sw in ((-0.65, 0.22), (0.65, 0.28)):
            box(f"{nm}Slot{k}{sx}", c.x + sx - sw / 2, c.x + sx + sw / 2, -0.95, -0.7, c.z + dz - 0.55, c.z + dz + 0.55, M_SLOT)
TESTP = empty("TestBtnPiv", (GF.x, -0.8, GF.z + 0.55)); tb = rbox("TestBtn", -1.1, 1.1, -0.6, 0.0, -0.32, 0.32, 0.12, M_TESTB); par(tb, TESTP)
RESETP = empty("ResetBtnPiv", (GF.x, -0.8, GF.z - 0.55)); rb_ = rbox("ResetBtn", -1.1, 1.1, -0.6, 0.0, -0.32, 0.32, 0.12, M_RESETB); par(rb_, RESETP)
def press(t, t0, d=0.35): return 0.45 * (1.0 if t0 <= t < t0 + d else 0.0) * min(1.0, (t - t0) / 0.05) if t >= t0 else 0.0
bake_loc(TESTP, lambda t: (GF.x, -0.8 + press(t, T_TESTP) + press(t, cue("test2")), GF.z + 0.55))
bake_loc(RESETP, lambda t: (GF.x, -0.8 + press(t, T_RESETP) + press(t, cue("thats") + 0.1) * 0, GF.z - 0.55))
cyl("GfciLedObj", 0.25, 0.3, "Y", (GF.x + 2.6, -0.85, GF.z), M_LED, seg=12)
glow(B_LED, keys_from(powered, 6.0))
# night light in outlet 2 (shows the downstream outlet losing power)
rbox("NightLight", O2.x - 2.4, O2.x + 2.4, -3.2, -0.8, O2.z - 4.5, O2.z + 1.5, 0.6, M_NL)
glow(B_NL, keys_from(powered, 5.0))
NL_O, NL = point("NightLightL", (O2.x, -6, O2.z - 1), 0, WARM, radius=2)
light_keys(NL, keys_from(powered, 600.0))
# cables in the wall: supply (from above) into the GFCI LINE, LOAD from the GFCI to outlet 2
CY = 6.5
M_SC, B_SC = cable_mat("SupplyCable"); M_LC, B_LC = cable_mat("LoadCable")
SUP = [(GF.x + 1.5, CY, 240), (GF.x + 1.5, CY, GF.z + 4)]
LOADP = [(GF.x - 1.5, CY, GF.z + 4), (GF.x - 1.5, CY, 160), (GF.x - 10, CY, 168), (O2.x + 10, CY, 168), (O2.x + 1, CY, 160), (O2.x + 1, CY, O2.z + 4)]
tube("Supply", SUP, 1.0, M_SC); tube("Load", LOADP, 1.0, M_LC)
glow(B_SC, [(0, 2.4)])
glow(B_LC, [(t, (2.4 * v) if t < cue("guard") - 0.1 or t > cue("has2") + 0.1 else 0) for t, v in keys_from(powered)] if False else keys_from(powered, 2.4))
M_LCC, B_LCC = emit_mat("LoadHighlight", CYAN, 0.0)
LH = tube("LoadHighlight", [Vector(p) + Vector((0, -1.2, 0)) for p in LOADP], 1.25, M_LCC)[0]
windows(LH, [(cue("guard") - 0.1, cue("has2"))]); glow(B_LCC, [(cue("guard") - 0.1, 0), (cue("guard") + 0.3, 4.0)])
# the hair dryer (pivot at its body centre), plugged into the GFCI's top receptacle
DRY = empty("DryerPiv", tuple(DRY_REST))
for o in (cyl("DryerBody", 4.6, 17.0, "X", (0, 0, 0), M_DRYB, seg=32), cyl("DryerBack", 4.2, 1.0, "X", (-9.0, 0, 0), M_CHROME, seg=32),
          cyl("DryerNoz", 3.0, 7.0, "X", (11.5, 0, 0), M_DRYB, seg=24), cyl("DryerNozIn", 2.5, 0.4, "X", (15.1, 0, 0), M_DRYN, seg=24),
          box("DryerHandle", -4.0, 0.5, -2.0, 2.0, -18.0, -3.0, M_DRYB)):
    par(o, DRY)
DRY.rotation_euler = dryer_rot(0)
bake_loc(DRY, lambda t: tuple(dryer_loc(t))); bake_rot(DRY, dryer_rot)
glow(B_DRYN, keys_from(lambda t: powered(t) and not in_sink(t), 8.0))
# cord: a poly curve whose points follow the dryer handle (keyed every 2 frames while it moves)
cd = bpy.data.curves.new("CordCurve", "CURVE"); cd.dimensions = "3D"; cd.bevel_depth = 0.45; cd.bevel_resolution = 3
spl = cd.splines.new("POLY"); NCP = 10; spl.points.add(NCP - 1)
CORD = bpy.data.objects.new("Cord", cd); CL.objects.link(CORD); cd.materials.append(M_CORD)
PLUG = Vector((GF.x, -2.5, GF.z + 3.0))
def cord_pts(t):
    M = Matrix.Translation(dryer_loc(t)) @ Euler(dryer_rot(t)).to_matrix().to_4x4()
    h = M @ Vector((-1.8, 0, -18.0))
    a, b = PLUG + Vector((0, -2, 0)), h
    out = []
    for i in range(NCP):
        u = i / (NCP - 1); p = a.lerp(b, u); p.z -= 14 * math.sin(math.pi * u) if p.z > 88 + 1 else 0; p.z = max(p.z, 88.6) if u > 0.2 and abs(p.x) > 30 else p.z
        out.append(p)
    return out
rbox("Plug", GF.x - 1.6, GF.x + 1.6, -4.5, -0.8, GF.z + 1.2, GF.z + 4.8, 0.4, M_CORD)
key_ts = sorted(set([0.0, T_SLIP - 0.04] + [T_SLIP + k / 15 for k in range(0, 12)] + [T_BACK - 0.04, T_BACK, DUR]))
for t in key_ts:
    for i, p in enumerate(cord_pts(t)):
        spl.points[i].co = (p.x, p.y, p.z, 1.0); spl.points[i].keyframe_insert("co", frame=F(t))
# warm air out of the dryer (particles) while it runs on the counter
AIRE = box("AirEmitter", 14.8, 15.2, -2.0, 2.0, -2.0, 2.0, M_SLOT); par(AIRE, DRY); AIRE.display_type = "WIRE"
pma = fx.particles(AIRE, "dust", 1, F(T_SLIP), count=500)
if pma:
    ps = pma.particle_system.settings; ps.particle_size = 0.18; ps.normal_factor = 60.0; ps.lifetime = 14; ps.effector_weights.gravity = 0.0
    ps.instance_object.data.materials[0] = emit_mat("AirMote", (1.0, 0.70, 0.45), 1.2)[0]
# splash droplets when it hits the water
SPE = cyl("SplashEmitter", 9.0, 0.4, "Z", (0, -26, 83.5), M_SLOT); SPE.display_type = "WIRE"
pms = fx.particles(SPE, "rain", F(T_SPLASH), F(T_SPLASH + 0.25), count=500)
if pms:
    ps = pms.particle_system.settings; ps.particle_size = 0.35; ps.normal_factor = 140.0; ps.factor_random = 0.9; ps.lifetime = 22; ps.effector_weights.gravity = 1.0
EMITTERS = [AIRE, SPE]
# Mantaflow: the splash in the basin (laptop bake, res 64); the static water disc stands in for cloud stills
FL_DOM = box("SplashDomain", -30, 30, -48, -4, 66, 104, None); FL_DOM.display_type = "WIRE"
FL_W = cyl("SplashWater", 24.0, 8.0, "Z", (0, -26, 79.5), None, seg=32); FL_W.scale = (1.25, 0.9, 1.0); FL_W.hide_render = True
fx.fluid_domain(FL_DOM, FL_W, eff=[BASIN, bpy.data.objects["DryerBody"], bpy.data.objects["DryerNoz"]], res=64, start=F(T_SLIP), end=F(T_SLIP + 2.5),
                cache_dir=os.path.join(HERE, "cache_fluid"))
try: FL_W.modifiers["fx_flow"].flow_settings.flow_behavior = "GEOMETRY"
except Exception as e: print("[fx] flow behavior", e)
if not FLUID_BAKE: FL_DOM.hide_render = True
else:
    FL_DOM.data.materials.append(M_WAT); windows(FL_DOM, [(T_SLIP, T_SLIP + 2.5)]); windows(WATER, [(0, T_SLIP), (T_SLIP + 2.5, DUR + 1)])
# rigid: the soap bottle next to the dryer gets knocked over the edge as the dryer slides in
M_SOAP = mat("SoapBottle", (0.30, 0.65, 0.80), rough=0.2)[0]
SOAP = cyl("Soap", 3.0, 14.0, "Z", (0, 0, 0), M_SOAP, seg=24); SOAP.location = (-14, -45, 95.1)
CTCOL = box("CounterCollider", -72, -27, -58, 0, 84, 88, M_COUNTER); CTCOL.hide_render = True
FLCOL = box("FloorCollider", -150, 150, -200, 0, -10, 0, M_FLOOR); FLCOL.hide_render = True
fx.rigid([SOAP], passive=[CTCOL, FLCOL, bpy.data.objects["DryerBody"]], mass=0.4, friction=0.5, bounce=0.2)
try:
    db_ = bpy.data.objects["DryerBody"].rigid_body; db_.kinematic = True; db_.collision_shape = "CYLINDER"
except Exception as e: print("[fx] kinematic dryer", e)
# current beads: along the cord + supply when powered; red leak beads dryer -> water -> drain while it leaks
def cord_path_static(): return Path(chaikin([Vector(p) for p in cord_pts(0)], 2))
beads("CordB", cord_path_static(), 9, 0.55, M_ELEC, [(a, min(b, T_SLIP)) for a, b in wins_of(powered) if a < T_SLIP], 30.0)
beads("SupB", Path([Vector(p) + Vector((0, -1.3, 0)) for p in SUP]), 6, 0.8, M_ELEC, wins_of(powered), 35.0)
beads("LoadB", Path(chaikin([Vector(p) + Vector((0, -1.3, 0)) for p in LOADP], 3)), 12, 0.8, M_ELEC, wins_of(powered), 35.0)
LEAKP = Path(chaikin([DRY_SINK + Vector((4, -2, 1)), Vector((5, -24, 76)), Vector((2, -26, 73)), Vector((0, -26, 71)), Vector((0, -26, 60)), Vector((0, -20, 52)), Vector((0, -8, 50)), Vector((0, 4, 50))], 2))
beads("LeakB", LEAKP, 14, 0.75, M_LEAKB, [(T_SPLASH + 0.3, cue("snap"))], 28.0)

# ================= (G) the giant GFCI cutaway =================
G = lambda x, z, y=0.0: Vector((GX + x, y, z))
box("GBack", GX - 260, GX + 260, 40, 42, -400, 400, M_BACKD)
box("GHousB", GX - 52, GX + 52, 30, 33, -118, 112, M_HOUS)
for nm, a in (("GHL", (-52, -49, -118, 112)), ("GHR", (49, 52, -118, 112)), ("GHT", (-52, 52, 109, 112)), ("GHD", (-52, 52, -118, -115))):
    box(nm, GX + a[0], GX + a[1], -6, 30, a[2], a[3], M_HOUS); box(nm + "Cut", GX + a[0], GX + a[1], -6.3, -6.0, a[2], a[3], M_HCUT)
HX, NX = -10.0, 10.0                                    # hot + neutral bar x
ZR, ZC = 40.0, -36.0                                   # sensing ring height, contact gap height
M_CU, B_CU = mat("CopperBar", (0.95, 0.52, 0.30), rough=0.28, metallic=1.0)
M_INSH = mat("HotSleeve", (0.04, 0.04, 0.045), rough=0.5)[0]; M_INSN = mat("NeutralSleeve", (0.92, 0.92, 0.90), rough=0.5)[0]
for nm, x, sl in (("Hot", HX, M_INSH), ("Neu", NX, M_INSN)):
    box(nm + "Upper", GX + x - 1.6, GX + x + 1.6, -1.6, 1.6, ZC + 1.0, 112, M_CU)
    box(nm + "SleeveTop", GX + x - 2.2, GX + x + 2.2, -2.2, 2.2, 78, 112, sl)
    box(nm + "SleeveBot", GX + x - 2.2, GX + x + 2.2, -2.2, 2.2, -118, -70, sl)
    cyl(nm + "FixedCt", 2.4, 1.6, "Z", (GX + x, 0, ZC + 0.8), M_SILV, seg=16)
# the moving contact carrier (both lower bars hang from it; springs pull it down when the latch lets go)
CAR = empty("Carrier", (GX, 0, 0))
for nm, x in (("Hot", HX), ("Neu", NX)):
    par(box(nm + "Lower", GX + x - 1.6, GX + x + 1.6, -1.6, 1.6, -118, ZC - 1.0, M_CU), CAR)
    par(cyl(nm + "MoveCt", 2.4, 1.6, "Z", (GX + x, 0, ZC - 0.8), M_SILV, seg=16), CAR)
par(box("CarrierBar", GX - 18, GX + 22, -2.6, 2.6, ZC - 9, ZC - 5, M_HOUS), CAR)
bake_loc(CAR, lambda t: (0, 0, -7.0 * contacts_open(t)))
def helix(name, x, z0, z1, r=2.2, turns=7):
    pts = [(GX + x + r * math.cos(2 * math.pi * turns * u), r * math.sin(2 * math.pi * turns * u), z0 + (z1 - z0) * u) for u in [i / 140 for i in range(141)]]
    bm = bmesh.new(); add_poly(bm, pts, 0.35, 6); return mesh_obj(name, bm, M_SPRING)
SPRS = []
for k, x in enumerate((-16, 20)):
    sp = helix(f"Spring{k}", x, -80, ZC - 9); SPRS.append(sp)
    bake_scale(sp, lambda t: (1, 1, 1.0)); sp.location = (0, 0, 0)
# springs stretch/compress with the carrier: scale about their bottom end
for sp in SPRS:
    for v in sp.data.vertices: v.co.z -= -80
    sp.location = (0, 0, -80)
    bake_scale(sp, lambda t: (1, 1, ((ZC - 9 - 7.0 * contacts_open(t)) - (-80)) / ((ZC - 9) - (-80))))
# the sensing ring around both bars (cut in half: back half only, so the bars read inside it)
RING = torus("SenseRing", 20.0, 5.0, M_WIND, (GX, 0, ZR), segU=64, segV=20)
GLOWR = torus("SenseGlow", 20.0, 5.6, M_CORE, (GX, 0, ZR), segU=64, segV=16)
try: GLOWR.visible_shadow = False
except Exception: pass
RINGC = None
glow(B_CORE, keys_from(imbalance, 2.2)); glow(B_WIND, keys_from(imbalance, 1.5))
keyval(B_CORE.inputs["Alpha"], [(t, 0.22 * v) for t, v in keys_from(imbalance)])
# field rings around each bar just above the sensing ring (opposite spin = they cancel)
M_FH, B_FH = emit_mat("FieldHot", CYAN, 3.0); M_FN, B_FN = emit_mat("FieldNeu", (0.65, 0.55, 1.0), 3.0)
FR = []
for nm, x, m_, sgn in (("FH", HX, M_FH, 1), ("FN", NX, M_FN, -1)):
    for k, zz in enumerate((54, 62)):
        piv = empty(f"{nm}{k}Piv", (GX + x, 0, zz))
        tr = torus(f"{nm}{k}", 5.5 + 1.5 * k, 0.35, m_, (0, 0, 0), segU=40, segV=8); par(tr, piv)
        for a in range(3):                                   # arrow ticks show the spin direction
            ang = 2 * math.pi * a / 3; R_ = 5.5 + 1.5 * k
            bm = bmesh.new(); add_bar(bm, (R_ * math.cos(ang), R_ * math.sin(ang), 0), (R_ * math.cos(ang + sgn * 0.5), R_ * math.sin(ang + sgn * 0.5), 1.4), 0.6)
            par(mesh_obj(f"{nm}{k}Tick{a}", bm, m_), piv)
        bake_rot(piv, lambda t, sgn=sgn: (DEG(-62), 0, sgn * 2.2 * t))
        FR.append((nm, piv))
glow(B_FH, keys_from(powered, 3.0))
glow(B_FN, [(t, 3.0 * float(powered(t)) * (1 - 0.85 * max(leak(t), testleak(t)))) for t in TS[::3]])
# the circuit board + the solenoid + the latch
PCBO = box("PCB", GX + 26, GX + 46, -1.0, 1.0, 22, 58, M_PCB)
M_SMD = mat("SmdPart", (0.12, 0.11, 0.10), rough=0.4)[0]
SMD = box("Smd", -0.6, 0.6, -0.4, 0.0, -0.3, 0.3, M_SMD)
PCBF = box("PCBFace", GX + 27, GX + 45, -1.05, -1.0, 23, 57, M_PCB)
fx.scatter(PCBF, SMD, density=0.15, scale_min=0.7, scale_max=1.6, seed=5)     # small parts on the circuit board
CHIP = box("ChipU", GX + 30, GX + 42, -2.4, -1.0, 34, 46, M_CHIP)
glow(B_CHIP, [(t, 1.4 * imbalance(t)) for t in TS[::3]])
tube("SenseLead", [(GX + 20, -2.5, ZR + 2), (GX + 24, -2.5, ZR + 2), (GX + 28, -2.5, 40)], 0.5, M_CU)
SOL = cyl("Solenoid", 6.0, 16.0, "X", (GX + 36, 0, 0), M_SOLC, seg=32)
glow(B_SOLC, keys_from(sol_glow, 4.0))
PLG = cyl("Plunger", 2.2, 20.0, "X", (0, 0, 0), M_STEEL, seg=20); PLG.location = (GX + 30, -0.5, 0)
bake_loc(PLG, lambda t: (GX + 30 - 8.0 * plunger(t), -0.5, 0))
glow(B_STEEL, keys_from(lambda t: plunger(t) > 0.5 and not contacts_open(t) > 0.9, 2.0))
LAT = empty("LatchPiv", (GX + 18, 0, -18))
par(box("Latch", -2.0, 2.0, -1.5, 1.5, -15.0, 2.0, M_STEEL), LAT)
bake_rot(LAT, lambda t: (0, DEG(25) * plunger(t), 0))
# the TEST button + its resistor wire (hot below the ring -> around the outside -> neutral above the ring)
TB = empty("GTestPiv", (GX - 30, 0, 104)); par(rbox("GTest", -7, 7, -3, 3, 0, 6, 1.0, M_TESTB), TB)
bake_loc(TB, lambda t: (GX - 30, 0, 104 - 3.0 * (1.0 if (T_TESTP <= t < T_TESTP + 0.5) else 0.0)))
RB = empty("GResetPiv", (GX + 30, 0, 104)); par(rbox("GReset", -7, 7, -3, 3, 0, 6, 1.0, M_RESETB), RB)
bake_loc(RB, lambda t: (GX + 30, 0, 104 - 3.0 * (1.0 if (T_RESETP <= t < T_RESETP + 0.5) else 0.0)))
TW = [(GX + HX, -2.0, 14), (GX - 34, -2.0, 14), (GX - 34, -2.0, 96), (GX - 22, -2.0, 96)]
TW2 = [(GX - 22, -2.0, 92), (GX + NX, -2.0, 92)]
tube("TestWireA", TW, 0.7, M_RES); tube("TestWireB", TW2, 0.7, M_RES)
glow(B_RES, keys_from(testleak, 4.0))
# beads: hot down, neutral up (half the neutral beads go missing while current leaks)
HOTP = Path([G(HX, 112, -2.4), G(HX, -118, -2.4)]); NEUP = Path([G(NX, -118, -2.4), G(NX, 112, -2.4)])
PWW = wins_of(powered)
beads("HotB", HOTP, 18, 1.2, M_ELEC, PWW, 40.0)
beads("NeuB", NEUP, 9, 1.2, M_ELEC, PWW, 40.0)
NG = Path([G(NX, -118 + 230 / 18, -2.4), G(NX, 112 + 230 / 18, -2.4)])
beads("NeuB2", Path([G(NX, -118, -2.4), G(NX, 112, -2.4)]), 9, 1.2, M_ELEC, wins_of(lambda t: powered(t) and max(leak(t), testleak(t)) < 0.3), 40.0) if False else None
for i in range(9):                                     # the second half, offset by half a gap
    o = obj_from(f"NeuC{i}", sphere_mesh(f"NeuCMe{i}", 1.2)); o.data.materials.append(M_ELEC)
    bake_loc(o, lambda t, i=i: tuple(NEUP.at(((i + 0.5) * NEUP.L / 9 + 40.0 * t) % NEUP.L)))
    windows(o, wins_of(lambda t: powered(t) and max(leak(t), testleak(t)) < 0.3))
beads("TestB", Path([Vector(p) + Vector((0, -1.0, 0)) for p in TW + [(GX - 22, -2.0, 92)] + TW2[1:]]), 10, 0.8, M_LEAKB, wins_of(lambda t: testleak(t) > 0), 30.0)

# ================= world + lights =================
fx.hdri("interior", strength=0.30, rotation_deg=0.0, show_background=False)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "1.0"))
area("BKey", (-120, -260, 220), 240, 2.6e5 * LS, (1.0, 0.92, 0.82), (0, 0, 100))
area("BFill", (180, -200, 120), 200, 1.2e5 * LS, (0.80, 0.88, 1.0), (0, 0, 100))
area("BTop", (0, -60, 250), 160, 6.0e4 * LS, (1.0, 0.96, 0.9), (0, -20, 90))
area("GKey", (GX - 150, -260, 150), 220, 3.2e5 * LS, (1.0, 0.95, 0.9), (GX, 0, 0))
area("GFill", (GX + 220, -220, -80), 200, 2.0e5 * LS, (0.75, 0.85, 1.0), (GX, 0, 0))
area("GRim", (GX + 40, -40, 260), 200, 8.0e4 * LS, (0.85, 0.90, 1.0), (GX, 0, 0))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
D = lambda x, y, z: (GX + x, y, z)
SHOTS = [
    (0.0, (8, -152, 126), (4, -12, 103), 26),                                         # hook: the outlet by the sink, the dryer running
    (cue("counts") - 0.01, (8, -140, 124), (4, -12, 103), 26),
    (cue("counts"), D(0, -300, 0), D(0, 0, 0), 35, "cut"),                            # inside: out on hot, back on neutral
    (cue("if") - 0.01, D(0, -280, 0), D(0, 0, 0), 35),
    (cue("if"), D(4, -175, 52), D(4, 0, 30), 35, "cut"),                              # a tiny bit goes missing
    (cue("it") - 0.01, D(4, -160, 48), D(4, 0, 28), 35),
    (cue("it"), D(4, -125, -28), D(4, 0, -38), 35, "cut"),                            # contacts snap: cut the power
    (cue("power2") - 0.01, D(4, -115, -28), D(4, 0, -38), 36),
    (cue("power2"), (-8, -215, 128), (-8, 0, 118), 28, "cut"),                       # the bathroom wall x-ray: supply, GFCI, load
    (cue("runs") - 0.01, (-8, -200, 126), (-8, 0, 118), 28),
    (cue("runs"), (-66, -82, 108), (-34, -24, 95), 32, "cut"),                         # the dryer running
    (cue("and2") - 0.01, (-62, -76, 106), (-34, -24, 95), 32),
    (cue("and2"), D(10, -225, 10), D(10, 0, 10), 35, "cut"),                           # back on the neutral
    (cue("inside") - 0.01, D(0, -260, 5), D(0, 0, 5), 35),
    (cue("inside"), D(0, -100, 88), D(0, 0, 40), 35, "cut"),                           # the sensing ring
    (cue("the7") - 0.01, D(0, -92, 82), D(0, 0, 42), 35),
    (cue("the7"), D(0, -82, 80), D(0, 0, 58), 38, "cut"),                              # opposite fields cancel
    (cue("now") - 0.01, D(0, -76, 78), D(0, 0, 56), 38),
    (cue("now"), (48, -112, 126), (-10, -26, 88), 30, "cut"),                          # the dryer slips into the sink
    (cue("some") - 0.01, (44, -104, 122), (-8, -26, 88), 30),
    (cue("some"), (30, -112, 84), (0, -24, 68), 30, "cut"),                            # leak: water -> drain -> ground
    (cue("it2") - 0.01, (26, -100, 80), (0, -22, 66), 31),
    (cue("it2"), D(10, -210, 20), D(10, 0, 20), 35, "cut"),                            # the neutral comes back short
    (cue("the12"), D(0, -100, 88), D(0, 0, 40), 35, "cut"),                            # the ring picks up the difference
    (cue("about") - 0.01, D(0, -92, 84), D(0, 0, 42), 35),
    (cue("about"), D(30, -95, 38), D(34, 0, 38), 38, "cut"),                           # the circuit board
    (cue("it3"), D(14, -160, -14), D(12, 0, -16), 35, "cut"),                          # solenoid, latch, contacts
    (cue("the16") - 0.01, D(12, -145, -16), D(12, 0, -18), 35),
    (cue("the16"), (62, -132, 120), (5, -15, 100), 26, "cut"),                         # the power is gone
    (cue("thats"), (54, -27, 114), (44, 0, 112), 35, "cut"),                           # the two buttons
    (cue("test") - 0.01, (52, -24, 113), (44, 0, 112), 36),
    (cue("test"), D(-8, -215, 52), D(-6, 0, 48), 35, "cut"),                           # TEST: a fake leak around the ring
    (cue("reset"), D(0, -265, 34), D(0, 0, 30), 35, "cut"),                            # RESET: contacts close
    (cue("press") - 0.01, D(0, -250, 32), D(0, 0, 28), 35),
    (cue("press"), (54, -27, 114), (44, 0, 112), 35, "cut"),                           # press test once a month
    (cue("and5") - 0.01, (52, -24, 113), (44, 0, 112), 36),
    (cue("and5"), (-30, -205, 132), (-30, 0, 124), 26, "cut"),                         # the other outlet is dead: LOAD
    (cue("has2") - 0.01, (-30, -190, 130), (-30, 0, 124), 26),
    (cue("has2"), (82, -168, 134), (0, -12, 104), 26, "cut"),                          # CTA
    (DUR, (102, -218, 140), (0, -12, 104), 26),
]
SHOTS.sort(key=lambda s: s[0])
def ev(p, t): return Vector(p(t)) if callable(p) else Vector(p)
cam_loc, cam_tgt, cam_lens = [], [], []
KICKS = [o for s, p, o, c in TRIPS] + [T_SPLASH]
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = ev(SHOTS[k][1], t), ev(SHOTS[k][2], t), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        l0, g0, n0 = l0.lerp(ev(SHOTS[k + 1][1], t), u), g0.lerp(ev(SHOTS[k + 1][2], t), u), n0 + (SHOTS[k + 1][3] - n0) * u
    for ts_ in KICKS:
        if ts_ <= t < ts_ + 0.25:
            a_ = (1 - (t - ts_) / 0.25) * 0.3 * (l0 - g0).length / 100.0; l0 = l0 + Vector((a_ * math.sin(80 * t), 0, a_ * math.sin(67 * t)))
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
FSTOP = float(arg("--fstop", "0.03"))
bake_scalar(cam_d, "dof.aperture_fstop", [max(2.0, min(11.0, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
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
linearize_all()
# ================= simulations =================
fx.bake_rigid(max(1, F(T_SLIP) - 5), min(FRAMES, F(T_SLIP + 3.0)))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)
else: print("[fx] bake_fluid deferred to the laptop (--bake-fluid), cloud stills use the static water disc")

# ================= export cues, events and projected anchors =================
AP = {"gfci": (GF.x + 3.8, -1, GF.z + 2), "testbtn": (GF.x - 1.2, -1.5, GF.z + 0.55), "resetbtn": (GF.x - 1.2, -1.5, GF.z - 0.55), "led": (GF.x + 2.6, -1, GF.z),
      "dryer": lambda t: tuple(dryer_loc(t) + Vector((0, 0, 4))), "water": (12, -30, 84), "drain": (0, -20, 52), "outlet2": (O2.x + 3.6, -1, O2.z + 2),
      "loadcable": (-30, 5, 168), "supply": (GF.x + 1.5, 5, 160),
      "hot": tuple(G(HX, 70, -3)), "neutral": tuple(G(NX, 72, -3)), "ring": tuple(G(-21, ZR, -3)), "fields": tuple(G(HX, 62, -3)), "chip": tuple(G(36, 46, -3)),
      "solenoid": tuple(G(36, 6, -6)), "latch": tuple(G(18, -28, -3)), "contacts": tuple(G(HX, ZC, -3)), "springs": tuple(G(-16, -62, -3)),
      "testG": tuple(G(-30, 108, -4)), "resetG": tuple(G(30, 108, -4)), "testwire": tuple(G(-34, 60, -3)), "load": tuple(G(0, -100, -3))}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "trips": [[round(x, 3) for x in tr] for tr in TRIPS], "slip": round(T_SLIP, 3), "splash": round(T_SPLASH, 3),
          "back": round(T_BACK, 3), "test_press": round(T_TESTP, 3), "reset_press": round(T_RESETP, 3), "test2": round(cue("test2"), 3)}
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
