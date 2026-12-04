# How two switches control one light (3d-79): "A three-way light switch has no on and no off."
# Three stations, cut between: (H) a hallway at the origin: the wall is an x-ray (ghost drywall) showing studs and the cables:
# the hot cable from the panel into switch 1's box, the 3-wire cable (two travelers + neutral) to switch 2, and the cable up to
# the wall light between two doors. (D) a giant diagram-cutaway of the two 3-way switches at x = DX, laid out vertically for 9:16:
# switch 1 on top, switch 2 below, each a lever pivoting on its dark common screw between two brass traveler screws; the two
# travelers (black + red) run down the right side; the bulb and the white neutral on the left; a four-way switch slides into the
# traveler run for one beat. (P) a breaker panel macro at x = PX (one breaker flips off).
# Logic: switch 1 picks traveler a, switch 2 picks traveler b; the light is on when a == b (a four-way crosses them over).
# Live-but-open wires glow red (voltage, no current); current only flows (gold beads) on a complete path.
# Illustrative, 1 unit = 1 cm (the diagram is not to scale). Generic parts, no brand, no text, no people.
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

# =====================================================================================================
# ================= three-way-switch-3d: hallway x-ray wall, giant switch diagram, panel =================
# =====================================================================================================
DX, PX = 3000.0, -3000.0
ELEC = (1.0, 0.78, 0.22)                      # current (gold)
LIVE = (1.0, 0.20, 0.12)                      # live but open (red)
WARM = (1.0, 0.80, 0.55)
DEG = math.radians

# ---------- the switch logic over time (all from words) ----------
FLIPS_A = [cue("on"), cue("thats") + 0.25, cue("jumps"), cue("either2"), cue("up")]
FLIPS_B = [cue("off"), cue("same"), cue("both3"), cue("any"), cue("changes"), cue("either3")]
T_FOUR_IN, T_CROSS, T_RESET = cue("fourway"), cue("crosses"), cue("and8")
T_BRK, T_CTA = cue("breaker"), cue("does")
T_PLATE = cue("open")
def state(t):
    a = 0; b = 1
    for f in FLIPS_A:
        if t >= f: a ^= 1
    for f in FLIPS_B:
        if t >= f: b ^= 1
    four = T_FOUR_IN - 0.6 <= t < T_RESET
    cross = 1 if (four and t >= T_CROSS) else 0
    if T_RESET <= t < T_CTA: a, b = 0, 1                     # "with the light off": a fresh off state (cut)
    if t >= T_CTA: a, b = 1, 1                               # CTA: light on again
    brk = not (T_BRK + 0.08 <= t < T_CTA)
    k = a ^ cross                                            # the traveler that arrives at switch 2
    on = brk and (k == b)
    return dict(a=a, b=b, four=four, cross=cross, k=k, brk=brk, on=on)
ST = [state(t) for t in TS]
def S(t): return ST[min(FRAMES - 1, max(0, int(round(t * FPS))))]
def live(seg, s):
    """'on' = current flows here (gold), 'live' = voltage but no current (red), None = dead."""
    if not s["brk"]: return None
    a, k, b, on = s["a"], s["k"], s["b"], s["on"]
    path = {"hot": True, "lev1": True, "s1A": a == 0, "s1B": a == 1,
            "tA": (not s["four"]) and a == 0, "tB": (not s["four"]) and a == 1,
            "x1A": s["four"] and a == 0, "x1B": s["four"] and a == 1,
            "inA": s["four"] and not s["cross"] and a == 0, "inB": s["four"] and not s["cross"] and a == 1,
            "cAB": s["four"] and s["cross"] and a == 0, "cBA": s["four"] and s["cross"] and a == 1,
            "x2A": s["four"] and k == 0, "x2B": s["four"] and k == 1,
            "s2A": k == 0, "s2B": k == 1, "lev2": on, "com2": on, "bulb": on, "neutral": on,
            "hcable": True, "tcable": True, "lcable": on}[seg]
    if not path: return None
    return "on" if on else ("live" if seg != "neutral" else None)
def wins_of(fn):
    out = []; cur = None
    for i, t in enumerate(TS):
        v = fn(t)
        if v and cur is None: cur = t
        if not v and cur is not None: out.append((cur, t)); cur = None
    if cur is not None: out.append((cur, DUR + 1))
    return out
def glow_seg(bsdf, seg, on_s=5.0, live_s=3.0, base=0.0):
    """emission keyed per frame change: gold when current flows, red when live, off when dead."""
    s_in, c_in = bsdf.inputs["Emission Strength"], bsdf.inputs["Emission Color"]
    prev = "init"
    for i, t in enumerate(TS):
        v = live(seg, ST[i])
        if v == prev: continue
        val = {"on": (on_s, ELEC), "live": (live_s, LIVE), None: (base, ELEC)}[v]
        fr = i + 1
        if prev != "init" and fr > 1:
            pv = {"on": (on_s, ELEC), "live": (live_s, LIVE), None: (base, ELEC)}[prev]
            s_in.default_value = pv[0]; s_in.keyframe_insert("default_value", frame=fr - 1)
            c_in.default_value = (*pv[1], 1); c_in.keyframe_insert("default_value", frame=fr - 1)
        s_in.default_value = val[0]; s_in.keyframe_insert("default_value", frame=fr)
        c_in.default_value = (*val[1], 1); c_in.keyframe_insert("default_value", frame=fr)
        prev = v

# ================= materials =================
M_FLOOR = mat("Floor", (0.40, 0.27, 0.17), rough=0.45, noise=0.05)[0]
M_WALLP, B_WALLP = mat("WallPaint", (0.78, 0.76, 0.72), rough=0.8)
M_BACKDRY = mat("BackDrywall", (0.36, 0.35, 0.33), rough=0.9)[0]
M_STUD = mat("Stud", (0.80, 0.63, 0.42), rough=0.7, noise=0.3)[0]
M_TRIM = mat("Trim", (0.93, 0.92, 0.89), rough=0.4)[0]
M_DOOR = mat("Door", (0.55, 0.40, 0.27), rough=0.5, noise=0.2)[0]
M_DOORDARK = mat("DoorDark", (0.05, 0.05, 0.06), rough=0.9)[0]
M_CEIL = mat("Ceiling", (0.86, 0.86, 0.84), rough=0.9)[0]
M_BOXB = mat("SwitchBox", (0.10, 0.30, 0.85), rough=0.4)[0]
M_PLATE = mat("CoverPlate", (0.95, 0.95, 0.93), rough=0.3)[0]
M_PADDLE = mat("Toggle", (0.97, 0.97, 0.95), rough=0.3)[0]
M_DEV = mat("SwitchDevice", (0.62, 0.58, 0.50), rough=0.45)[0]
M_YOKE = mat("Yoke", (0.70, 0.71, 0.74), rough=0.3, metallic=1.0)[0]
M_SCONCE = mat("SconceBase", (0.16, 0.15, 0.14), rough=0.35, metallic=0.7)[0]
M_SGLASS, B_SGLASS = mat("SconceGlass", (0.95, 0.93, 0.88), rough=0.25, emit_rgb=WARM)
def cable_mat(name):
    return mat(name, (0.93, 0.88, 0.70), rough=0.55, emit_rgb=ELEC)
# diagram
M_BACKD = mat("Backdrop", (0.03, 0.035, 0.045), rough=0.85)[0]
M_HOUS = mat("Housing", (0.17, 0.18, 0.20), rough=0.45)[0]
M_HCUT, B_HCUT = mat("HousingCut", (0.72, 0.74, 0.78), rough=0.35, emit_rgb=(1, 1, 1)); B_HCUT.inputs["Emission Strength"].default_value = 0.06
M_BRASS = mat("BrassScrew", (0.92, 0.70, 0.30), rough=0.25, metallic=1.0)[0]
M_DARK = mat("CommonScrew", (0.10, 0.09, 0.08), rough=0.3, metallic=1.0)[0]
M_SILV = mat("Contact", (0.86, 0.87, 0.90), rough=0.2, metallic=1.0)[0]
M_ELEC = emit_mat("Electron", ELEC, 10.0)[0]
M_ARROW, B_ARROW = emit_mat("Arrow", ELEC, 6.0)
M_BULBB = mat("BulbBase", (0.75, 0.76, 0.78), rough=0.3, metallic=1.0)[0]
M_BULB, B_BULB = mat("BulbGlass", (0.92, 0.92, 0.90), rough=0.15, emit_rgb=WARM)
M_FOURB = mat("FourWay", (0.17, 0.18, 0.20), rough=0.45)[0]
# panel
M_PSTEEL = mat("PanelSteel", (0.55, 0.57, 0.60), rough=0.35, metallic=0.8)[0]
M_PIN = mat("PanelInside", (0.22, 0.23, 0.25), rough=0.5, metallic=0.5)[0]
M_BRK = mat("Breaker", (0.10, 0.10, 0.11), rough=0.45)[0]
M_OURS, B_OURS = mat("OurBreaker", (0.10, 0.10, 0.11), rough=0.45, emit_rgb=ELEC)
M_PWALL = mat("PanelWall", (0.46, 0.45, 0.43), rough=0.9, noise=0.2)[0]

# ================= (H) the hallway =================
WT = 14.0
HW = 300.0                                    # wall from -HW..HW
box("Floor", -HW - 60, HW + 60, -420, WT, -2, 0, M_FLOOR)
box("Ceiling", -HW - 60, HW + 60, -420, WT, 262, 266, M_CEIL)
box("SideL", -HW - 62, -HW - 60, -420, WT, 0, 266, M_WALLP)
box("SideR", HW + 60, HW + 62, -420, WT, 0, 266, M_WALLP)
box("BackDry", -HW - 60, HW + 60, 12.8, WT, 0, 262, M_BACKDRY)
# x-ray drywall: frosted ghost over the middle, solid painted ends
def xray_mat(name):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (0.80, 0.86, 0.92, 1); b.inputs["Roughness"].default_value = 0.4
    b.inputs["Alpha"].default_value = 0.06
    try: m.surface_render_method = "BLENDED"
    except Exception: pass
    return m, b
M_XRAY, B_XRAY = xray_mat("XrayDrywall")
XR = (-262.0, 262.0)
box("DryXray", XR[0], XR[1], 0, 1.2, 0, 262, M_XRAY)
box("DryL", -HW - 60, XR[0], 0, 1.2, 0, 262, M_WALLP); box("DryR", XR[1], HW + 60, 0, 1.2, 0, 262, M_WALLP)
# frame lines of the x-ray window (cyan edge reads as "see-through")
M_EDGE = emit_mat("XrayEdge", CYAN, 1.5)[0]
for nm, a in (("EdgeL", (XR[0] - 0.4, XR[0] + 0.4, -0.3, 0.1, 0, 262)), ("EdgeR", (XR[1] - 0.4, XR[1] + 0.4, -0.3, 0.1, 0, 262))):
    box(nm, *a, M_EDGE)
# studs (16" = 40.6 cm), plates
box("BottomPlate", -HW - 60, HW + 60, 1.2, 12.8, 0, 3.8, M_STUD)
box("TopPlate", -HW - 60, HW + 60, 1.2, 12.8, 254, 262, M_STUD)
DOORS = (-215.0, 215.0)                       # door centres (82 cm wide openings)
for i in range(-8, 9):
    x = i * 40.6
    if any(abs(x - d) < 47 for d in DOORS): continue
    box(f"Stud{i}", x - 1.9, x + 1.9, 1.2, 12.8, 3.8, 254, M_STUD)
for d in DOORS:                                # king/jack studs + header + the door
    for s in (-1, 1):
        box(f"King{d}{s}", d + s * 43 - 1.9, d + s * 43 + 1.9, 1.2, 12.8, 3.8, 254, M_STUD)
    box(f"Header{d}", d - 45, d + 45, 1.2, 12.8, 206, 220, M_STUD)
    box(f"DoorGap{d}", d - 41, d + 41, -0.6, 13.5, 0, 205, M_DOORDARK)
    for nm, a in (("TrimL", (d - 46, d - 41, -2.2, 0, 0, 210)), ("TrimR", (d + 41, d + 46, -2.2, 0, 0, 210)), ("TrimT", (d - 46, d + 46, -2.2, 0, 205, 210))):
        box(nm + str(d), *a, M_TRIM)
    pass  # no door leaf (it blocked the S1 close-up)
    if False: leaf = box(f"Leaf{d}", 0, 4, -80, 0, 0.5, 204, M_DOOR)   # leaf swung open into the hallway
    if False: leaf.location = (d + (41 if d < 0 else -41), -1, 0); leaf.rotation_euler = (0, 0, DEG(-12 if d < 0 else 12))
box("BaseL", -HW - 60, HW + 60, -1.5, 0, 0, 9, M_TRIM)
# switch boxes, devices, plates, toggles
SW = {"s1": -150.0, "s2": 150.0}; SZ = 115.0
TOG = {}; PLATES = {}
for nm, x in SW.items():
    open_box(nm + "Box", x - 2.9, x + 2.9, 0.0, 8.5, SZ - 3.8, SZ + 3.8, 0.3, M_BOXB) if False else None
    for pn, a in ((nm + "BoxL", (x - 2.9, x - 2.6, 1.2, 8.5, SZ - 3.8, SZ + 3.8)), (nm + "BoxR", (x + 2.6, x + 2.9, 1.2, 8.5, SZ - 3.8, SZ + 3.8)),
                  (nm + "BoxB", (x - 2.9, x + 2.9, 8.2, 8.5, SZ - 3.8, SZ + 3.8)), (nm + "BoxT", (x - 2.9, x + 2.9, 1.2, 8.5, SZ + 3.5, SZ + 3.8)),
                  (nm + "BoxD", (x - 2.9, x + 2.9, 1.2, 8.5, SZ - 3.8, SZ - 3.5))):
        box(pn, *a, M_BOXB)
    box(nm + "Dev", x - 1.6, x + 1.6, -0.2, 4.5, SZ - 3.0, SZ + 3.0, M_DEV)
    box(nm + "Yoke", x - 1.9, x + 1.9, -0.35, -0.15, SZ - 5.0, SZ + 5.0, M_YOKE)
    for k, zz in enumerate((SZ - 1.8, SZ + 1.8)):
        cyl(nm + f"Scr{k}", 0.45, 0.6, "X", (x + (-1.9 if k else 1.9), 2.0, zz), M_BRASS if k else M_DARK, seg=12)
    pl = rbox(nm + "Plate", -3.5, 3.5, -0.75, -0.35, -5.7, 5.7, 0.25, M_PLATE)
    pl.location = (x, 0, SZ); PLATES[nm] = pl
    piv = empty(nm + "TogPiv", (x, -0.6, SZ))
    tg = rbox(nm + "Toggle", -0.6, 0.6, -3.0, 0.0, -1.3, 1.3, 0.3, M_PADDLE); par(tg, piv)
    TOG[nm] = piv
def tog_ang(up): return DEG(-28) if up else DEG(28)
def tog_fn(which):
    ks = FLIPS_A if which == "a" else FLIPS_B
    def f(t):
        s = S(t); up = s[which] == 1
        prev = None                            # animate 0.10 s from the previous position
        for fl in ks + [T_RESET, T_CTA]:
            if fl <= t < fl + 0.10:
                p = (t - fl) / 0.10; s0 = S(fl - 0.02)[which] == 1
                return (lerp_ang := tog_ang(s0) + (tog_ang(up) - tog_ang(s0)) * ease(p))
        return tog_ang(up)
    return f
fa, fb = tog_fn("a"), tog_fn("b")
bake_rot(TOG["s1"], lambda t: (fa(t), 0, 0)); bake_rot(TOG["s2"], lambda t: (fb(t), 0, 0))
# the wall light between the doors
LZ = 200.0
cyl("SconceBase", 6.0, 1.2, "Y", (0, -0.6, LZ), M_SCONCE, seg=32)
cyl("SconceArm", 0.8, 6.0, "Y", (0, -4.0, LZ), M_SCONCE, seg=12)
gl = bpy.data.objects.new("SconceGlass", sphere_mesh("SconceGlassMe", 7.0, 3)); CL.objects.link(gl); gl.data.materials.append(M_SGLASS)
gl.location = (0, -12.0, LZ - 1.0); gl.scale = (1, 1, 1.25)
for nm, a in (("LBoxL", (-5, -4.7, 1.2, 8.5, LZ - 5, LZ + 5)), ("LBoxR", (4.7, 5, 1.2, 8.5, LZ - 5, LZ + 5)),
              ("LBoxT", (-5, 5, 1.2, 8.5, LZ + 4.7, LZ + 5)), ("LBoxD", (-5, 5, 1.2, 8.5, LZ - 5, LZ - 4.7)), ("LBoxB", (-5, 5, 8.2, 8.5, LZ - 5, LZ + 5))):
    box(a and nm, *a, M_BOXB)
ONW = [(t, 1.0 if s["on"] else 0.0) for t, s in zip(TS, ST)]
def on_val(t): return 1.0 if S(t)["on"] else 0.0
glow(B_SGLASS, [(t, 14.0 * v) for t, v in fn_keys(on_val)])
SL_O, SL = point("SconceLight", (0, -16, LZ - 2), 0, WARM, radius=5)
light_keys(SL, [(t, 9.0e4 * v) for t, v in fn_keys(on_val)])
# cables in the wall (yellow-white NM sheath), glowing with the circuit state
CY = 6.5
M_HC, B_HC = cable_mat("HotCable"); M_TC, B_TC = cable_mat("ThreeWireCable"); M_LC, B_LC = cable_mat("LightCable")
HC_PTS = [(-HW - 60, CY, 236), (-155, CY, 236), (-151.5, CY, 226), (-151.5, CY, SZ + 4)]
TC_PTS = [(-148.5, CY, SZ + 4), (-148.5, CY, 238), (-140, CY, 244), (140, CY, 244), (148.5, CY, 238), (148.5, CY, SZ + 4)]
LC_PTS = [(151.5, CY, SZ + 4), (151.5, CY, 214), (140, CY, 222), (12, CY, 222), (2, CY, 214), (2, CY, LZ + 5)]
HCAB = tube("HotCable", HC_PTS, 1.0, M_HC)[0]; TCAB = tube("ThreeWire", TC_PTS, 1.15, M_TC)[0]; LCAB = tube("LightCable", LC_PTS, 1.0, M_LC)[0]
glow_seg(B_HC, "hcable", 3.2, 2.4); glow_seg(B_TC, "tcable", 3.2, 2.4); glow_seg(B_LC, "lcable", 3.2, 2.4)
# current beads along the hallway cables (only when the light is on)
ON_W = wins_of(lambda t: S(t)["on"])
for nm, pts in (("HB", HC_PTS), ("TB", TC_PTS), ("LB", LC_PTS)):
    pth = Path(chaikin([Vector(p) + Vector((0, -1.0, 0)) for p in pts], 3))
    beads(nm, pth, max(4, int(pth.L / 22)), 0.9, M_ELEC, ON_W, 45.0)
# dust in the light (particles) + wood chips on the bottom plate (scatter)
DUSTE = box("DustEmitter", -40, 40, -40, -20, LZ - 30, LZ + 10, M_TRIM); DUSTE.display_type = "WIRE"
EMITTERS = [DUSTE]
pmd = fx.particles(DUSTE, "dust", 1, FRAMES, count=260)
if pmd:
    ps = pmd.particle_system.settings; ps.particle_size = 0.12; ps.normal_factor = 0.4; ps.lifetime = 200; ps.effector_weights.gravity = 0.004
    ps.instance_object.data.materials[0] = emit_mat("DustMote", WARM, 1.2)[0]
CHIPS = box("ChipBed", -HW, HW, 1.4, 12.6, 3.8, 3.85, M_STUD)
CHIP = box("Chip", -0.35, 0.35, -0.2, 0.2, 0, 0.15, M_STUD)
fx.scatter(CHIPS, CHIP, density=0.06, scale_min=0.6, scale_max=1.6, seed=3)
# rigid: switch 2's cover plate comes off ("before you open that box") and drops to the floor
FLOORCOL = box("FloorCollider", -HW, HW, -200, 0, -10, 0, M_FLOOR); FLOORCOL.hide_render = True
PL2 = PLATES["s2"]; PL2.rotation_euler = (DEG(6), 0, 0); PL2.location = (150, -1.0, SZ)
fx.rigid([PL2], passive=[FLOORCOL], mass=0.05, friction=0.5, bounce=0.2)
try:
    PL2.rigid_body.kinematic = True; PL2.rigid_body.keyframe_insert("kinematic", frame=1)
    PL2.rigid_body.keyframe_insert("kinematic", frame=F(T_PLATE) - 1)
    PL2.rigid_body.kinematic = False; PL2.rigid_body.keyframe_insert("kinematic", frame=F(T_PLATE))
except Exception as e: print("[fx] kinematic key failed", e)
windows_r(PL2, [(0, T_CTA)])                  # the CTA shot shows the finished wall (plate back on)
PL2B = rbox("s2PlateCTA", -3.5, 3.5, -0.75, -0.35, -5.7, 5.7, 0.25, M_PLATE); PL2B.location = (150, 0, SZ); windows(PL2B, [(T_CTA, DUR + 1)])

# ================= (D) the giant diagram: two 3-way switches =================
def P(u, v, y=0.0): return Vector((DX + v, y, -u))          # layout (u along the run, v up) -> world (S1 on top)
box("DBack", DX - 260, DX + 260, 30, 32, -400, 400, M_BACKD)
U1, U2, VC = -55.0, 55.0, -12.0                              # switch centres along u, common pivot height v
LEVER, ANG = 19.0, 25.0
def contact(u0, side): return (u0 + side * LEVER * math.sin(DEG(ANG)), VC + LEVER * math.cos(DEG(ANG)))
SIDE = {"s1": {"A": -1, "B": 1}, "s2": {"A": 1, "B": -1}}     # switch 2 is mirrored so the travelers never cross
def wbox(name, u0, u1, v0, v1, y0, y1, m_):
    a, b = P(u0, v0), P(u1, v1); return box(name, a.x, b.x, y0, y1, a.z, b.z, m_)
LEVERS = {}
for nm, u0 in (("s1", U1), ("s2", U2)):
    wbox(nm + "HBack", u0 - 17, u0 + 17, -22, 22, 6, 9, M_HOUS)
    for pn, a in ((nm + "HL", (u0 - 17, u0 - 15, -22, 22)), (nm + "HR", (u0 + 15, u0 + 17, -22, 22)), (nm + "HD", (u0 - 17, u0 + 17, -22, -20)), (nm + "HT", (u0 - 17, u0 + 17, 20, 22))):
        wbox(pn, *a, -4, 6, M_HOUS); wbox(pn + "Cut", *a, -4.3, -4.0, M_HCUT)
    # common screw (dark) at the pivot, traveler screws (brass) at the top
    pc = P(u0, VC - 6); cyl(nm + "Common", 3.0, 3.0, "Y", (pc.x, -2.0, pc.z), M_DARK, seg=24)
    cyl(nm + "CommonHead", 3.6, 0.8, "Y", (pc.x, -3.8, pc.z), M_DARK, seg=24)
    for side_n in ("A", "B"):
        sd = SIDE[nm][side_n]; cu, cv = contact(u0, sd)
        pc_ = P(cu, cv); cyl(nm + "Ct" + side_n, 1.4, 2.5, "Y", (pc_.x, -1.0, pc_.z), M_SILV, seg=16)
        ps_ = P(u0 + sd * 9.0, 15.0); cyl(nm + "Scr" + side_n, 2.6, 2.5, "Y", (ps_.x, -1.5, ps_.z), M_BRASS, seg=24)
        cyl(nm + "ScrH" + side_n, 3.1, 0.8, "Y", (ps_.x, -3.2, ps_.z), M_BRASS, seg=24)
        # brass strip contact -> screw (glows when live)
        m_, b_ = mat(f"Strip{nm}{side_n}", (0.92, 0.70, 0.30), rough=0.25, metallic=1.0, emit_rgb=ELEC)
        tube(nm + "Strip" + side_n, [P(cu, cv, -0.5), P(u0 + sd * 9.0, 15.0, -0.5)], 0.9, m_, seg=10)
        glow_seg(b_, f"{nm}{side_n}" if nm == "s1" else f"s2{side_n}", 2.4, 1.6)
    # the lever: pivots on the common screw (world +X = layout +v at rest)
    piv = empty(nm + "LevPiv", tuple(P(u0, VC, -1.5)))
    m_, b_ = mat(f"Lever{nm}", (0.95, 0.55, 0.32), rough=0.28, metallic=1.0, emit_rgb=ELEC)
    lv = box(nm + "Lever", -1.0, LEVER + 0.8, -1.0, 1.0, -1.3, 1.3, m_); par(lv, piv)
    tip = cyl(nm + "LevTip", 1.6, 2.2, "Y", (LEVER, 0, 0), M_SILV, seg=16); par(tip, piv)
    glow_seg(b_, "lev1" if nm == "s1" else "lev2", 2.6, 1.8)
    LEVERS[nm] = piv
def lever_ang(nm):
    which = "a" if nm == "s1" else "b"; ks = FLIPS_A if nm == "s1" else FLIPS_B
    def side_for(s):
        # layout angle: positive = toward +u. s1: A on -u; s2: A on +u.
        sel = "A" if s[which] == 0 else "B"; return SIDE[nm][sel] * DEG(ANG)
    def f(t):
        s = S(t); target = side_for(s)
        for fl in ks + [T_RESET, T_CTA]:
            if fl <= t < fl + 0.12:
                s0 = side_for(S(fl - 0.02)); return s0 + (target - s0) * ease((t - fl) / 0.12)
        return target
    return f
# layout direction (sin th, cos th) in (u, v) -> world (x, z) = (cos th, -sin th) = R_y(th) applied to +X
for nm in ("s1", "s2"):
    lf = lever_ang(nm); bake_rot(LEVERS[nm], lambda t, lf=lf: (0, lf(t), 0))
# wires: hot in, travelers (direct + via the four-way), common 2 -> bulb, neutral
def wire(name, lay_pts, rgb, seg_name, r=1.25, y=-1.0, on_s=2.6, live_s=2.4):
    m_, b_ = mat("W" + name, rgb, rough=0.62, emit_rgb=ELEC)
    pts = [P(u, v, y) for u, v in lay_pts]
    o, sm = tube("W" + name, pts, r, m_, seg=12)
    glow_seg(b_, seg_name, on_s, live_s); return o, sm
def arc(p0, p1, peak, n=10):
    (u0, v0), (u1, v1) = p0, p1
    return [(u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * i / n + (peak - max(v0, v1)) * 4 * (i / n) * (1 - i / n) * 1.0) for i in range(n + 1)]
BLACK, REDW, WHITE = (0.035, 0.035, 0.04), (0.32, 0.02, 0.02), (0.92, 0.92, 0.90)
sA1 = (U1 + SIDE["s1"]["A"] * 9.0, 15.0); sB1 = (U1 + SIDE["s1"]["B"] * 9.0, 15.0)
sA2 = (U2 + SIDE["s2"]["A"] * 9.0, 15.0); sB2 = (U2 + SIDE["s2"]["B"] * 9.0, 15.0)
HOT_L = [(-118, -40), (-100, -40), (-80, -30), (U1, VC - 6)]
W_HOT, SM_HOT = wire("Hot", HOT_L, BLACK, "hot")
TA_L = [sA1, (sA1[0], 30), (sA1[0] + 12, 50), (sA2[0] - 12, 50), (sA2[0], 30), sA2]
TB_L = [sB1, (sB1[0], 26), (sB1[0] + 10, 37), (sB2[0] - 10, 37), (sB2[0], 26), sB2]
W_TA, SM_TA = wire("TravA", TA_L, BLACK, "tA"); W_TB, SM_TB = wire("TravB", TB_L, REDW, "tB")
FW = (0.0, 44.0)                              # four-way centre (layout)
X1A_L = [sA1, (sA1[0], 30), (sA1[0] + 12, 50), (-14, 50), (-12, 50)]
X1B_L = [sB1, (sB1[0], 26), (sB1[0] + 10, 38), (-14, 38), (-12, 38)]
X2A_L = [(12, 50), (14, 50), (sA2[0] - 12, 50), (sA2[0], 30), sA2]
X2B_L = [(12, 38), (14, 38), (sB2[0] - 10, 38), (sB2[0], 26), sB2]
W_X1A, SM_X1A = wire("X1A", X1A_L, BLACK, "x1A"); W_X1B, SM_X1B = wire("X1B", X1B_L, REDW, "x1B")
W_X2A, SM_X2A = wire("X2A", X2A_L, BLACK, "x2A"); W_X2B, SM_X2B = wire("X2B", X2B_L, REDW, "x2B")
FOUR_W = [(T_FOUR_IN - 0.6, T_RESET)]
def slide(t):                                  # the four-way drops in from +v (world +x)
    return 0.0 if t >= T_FOUR_IN else 60.0 * (1 - ease((t - (T_FOUR_IN - 0.6)) / 0.6))
FOURP = empty("FourPiv", (0, 0, 0))
fb_ = wbox("FourBody", -12, 12, 33, 55, -3, 8, M_FOURB); par(fb_, FOURP)
fbc = wbox("FourRim", -12.5, 12.5, 32.5, 55.5, 7.9, 8.2, M_HCUT); par(fbc, FOURP)
for nm_, lay, seg in (("InA", [(-12, 50), (12, 50)], "inA"), ("InB", [(-12, 38), (12, 38)], "inB"),
                      ("CAB", [(-12, 50), (-6, 50), (6, 38), (12, 38)], "cAB"), ("CBA", [(-12, 38), (-6, 38), (6, 50), (12, 50)], "cBA")):
    o, _ = wire(nm_, lay, (0.92, 0.70, 0.30), seg, r=1.0, y=-4.6); par(o, FOURP)
    if nm_ in ("InA", "InB"): windows(o, [(T_FOUR_IN - 0.6, T_CROSS)])
    else: windows(o, [(T_CROSS, T_RESET)])
for o in (fb_, fbc): windows(o, FOUR_W)
bake_loc(FOURP, lambda t: (slide(t), 0, 0))
for o in (W_X1A, W_X1B, W_X2A, W_X2B): windows(o, FOUR_W)
for o in (W_TA, W_TB): windows(o, [(0, T_FOUR_IN - 0.6), (T_RESET, DUR + 1)])
# switch 2's common -> the bulb, the bulb, the neutral (white) back to the panel side
BU = (0.0, -42.0)
COM2_L = [(U2, VC - 6), (U2 - 16, -32), (BU[0] + 10, BU[1] + 2), (BU[0] + 4.5, BU[1] + 1)]
W_C2, SM_C2 = wire("Com2", COM2_L, BLACK, "com2")
NEU_L = [(BU[0] - 4.5, BU[1] + 1), (BU[0] - 10, BU[1] - 1), (-30, -46), (-90, -48), (-118, -48)]
W_N, SM_N = wire("Neutral", NEU_L, WHITE, "neutral", on_s=1.6)
bc = P(*BU)
bb = cyl("BulbBase", 4.2, 8.0, "X", (bc.x - 4.0, -1.0, bc.z), M_BULBB, seg=24)
BULB = bpy.data.objects.new("Bulb", sphere_mesh("BulbMe", 9.0, 3)); CL.objects.link(BULB); BULB.data.materials.append(M_BULB)
BULB.location = (bc.x - 15.5, -1.0, bc.z); BULB.scale = (1.15, 1, 1)
glow(B_BULB, [(t, 18.0 * v) for t, v in fn_keys(on_val)])
BL_O, BL = point("BulbLight", (bc.x - 15.5, -16.0, bc.z), 0, WARM, radius=4)
light_keys(BL, [(t, 2.5e4 * v) for t, v in fn_keys(on_val)])
# beads on the diagram wires (current only)
def seg_on(seg): return lambda t: live(seg, S(t)) == "on"
for nm_, sm, seg, rev in (("BHot", SM_HOT, "hot", False), ("BTA", SM_TA, "tA", False), ("BTB", SM_TB, "tB", False),
                          ("BX1A", SM_X1A, "x1A", False), ("BX1B", SM_X1B, "x1B", False), ("BX2A", SM_X2A, "x2A", False), ("BX2B", SM_X2B, "x2B", False),
                          ("BC2", SM_C2, "com2", False), ("BN", SM_N, "neutral", False)):
    pth = Path([p + Vector((0, -1.6, 0)) for p in sm])
    beads(nm_, pth, max(4, int(pth.L / 9)), 1.15, M_ELEC, wins_of(seg_on(seg)), 26.0)
# labels need an x-ray of the dark parts: rim lights below

# ================= (P) the breaker panel =================
box("PWall", PX - 200, PX + 200, 2, 4, 0, 300, M_PWALL)
box("PBox", PX - 22, PX + 22, -4, 2, 96, 174, M_PSTEEL)
box("PInside", PX - 18, PX + 18, -4.3, -4.0, 100, 170, M_PIN)
PHANDLE = None
for col, cx in enumerate((-8, 8)):
    for row in range(8):
        z = 104 + row * 8.2
        ours = (col == 1 and row == 4)
        box(f"Brk{col}{row}", PX + cx - 6.5, PX + cx + 6.5, -6.5, -4.3, z, z + 7.4, M_OURS if ours else M_BRK)
        hp = empty(f"BrkPiv{col}{row}", (PX + cx + (-3 if col == 0 else 3), -6.5, z + 3.7))
        hd = box(f"BrkH{col}{row}", -1.0, 1.0, -2.2, 0, -1.6, 1.6, M_BRK); par(hd, hp)
        on_rot = DEG(-25) if col == 1 else DEG(25)            # ON = handle toward the centre
        if ours:
            PHANDLE = hp
            bake_rot(hp, lambda t, on_rot=on_rot: (0, 0, on_rot - (2 * on_rot) * smooth_step(t, T_BRK, 0.10) if t < T_CTA else on_rot))
        else: hp.rotation_euler = (0, 0, on_rot)
glow(B_OURS, [(0, 0.0), (cue("shut") - 0.01, 0.0), (cue("shut") + 0.2, 1.5), (T_BRK + 0.2, 1.5), (T_BRK + 0.6, 0.0)])
PDOOR = box("PDoor", 0, 44, -1.2, 0, 96, 174, M_PSTEEL); PDOOR.location = (PX - 22 - 44 * 0.0, -4.0, 0); PDOOR.rotation_euler = (0, 0, DEG(-115))
PDOOR.location = (PX - 22, -4.0, 0)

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
# ================= world + lights =================
fx.hdri("interior", strength=0.30, rotation_deg=0.0, show_background=False)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "1.0"))
area("HKey", (-200, -380, 240), 300, 3.6e5 * LS, (1.0, 0.90, 0.78), (0, 0, 140))
area("HFill", (260, -300, 120), 250, 2.5e5 * LS, (0.80, 0.86, 1.0), (0, 0, 120))
area("HTop", (0, -150, 255), 200, 1.2e5 * LS, (1.0, 0.95, 0.88), (0, 0, 100))
area("HWallGraze", (0, -60, 300), 300, 6.0e4 * LS, (0.85, 0.92, 1.0), (0, 6, 180))   # lights the studs + cables behind the x-ray
area("DKey", (DX - 150, -260, 150), 220, 3.2e5 * LS, (1.0, 0.95, 0.9), (DX, 0, 0))
area("DFill", (DX + 220, -220, -80), 200, 2.6e5 * LS, (0.75, 0.85, 1.0), (DX, 0, 0))
area("DRim", (DX + 40, -40, 260), 200, 1.0e5 * LS, (0.85, 0.90, 1.0), (DX, 0, 0))
area("PKey", (PX - 60, -120, 200), 80, 3.0e4 * LS, (1.0, 0.95, 0.9), (PX, 0, 135))
area("PFill", (PX + 70, -90, 120), 60, 1.2e4 * LS, (0.75, 0.85, 1.0), (PX, 0, 135))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
D = lambda x, y, z: (DX + x, y, z)
Pp = lambda x, y, z: (PX + x, y, z)
S1C, S2C = P(U1, 0), P(U2, 0)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-292, -72, 135), (40, 0, 160), 21),                                       # hook: the hallway, x-ray wall, both switches + the light
    (cue("each") - 0.01, (-282, -66, 136), (40, 0, 160), 22),
    (cue("each"), D(-6, -275, 0), D(-6, 0, 0), 35, "cut"),                             # the diagram: two levers, two wires
    (cue("thats") - 0.01, D(-6, -250, 0), D(-6, 0, 0), 35),
    (cue("thats"), D(16, -135, -46), D(14, 0, -50), 35, "cut"),                         # stake: the live traveler, light off
    (cue("power") - 0.01, D(14, -110, -50), D(12, 0, -52), 36),
    (cue("power"), (-205, -100, 200), (-165, 5, 175), 28, "cut"),                       # the hot cable from the panel side into box 1
    (cue("first") - 0.2, (-190, -80, 150), (-152, 4, 125), 32),
    (cue("on3"), D(-14, -68, 54), D(-16, 0, 52), 40, "cut"),                            # the dark common screw
    (cue("inside") - 0.01, D(-10, -62, 54), D(-14, 0, 53), 40),
    (cue("inside"), D(2, -88, 55), D(0, 0, 55), 40, "cut"),                             # the lever between the two brass screws
    (cue("brass"), D(10, -78, 55), D(10, 0, 55), 40),
    (cue("from2"), D(30, -215, 0), D(28, 0, 0), 35, "cut"),                             # the two travelers down the run
    (cue("run") - 0.01, D(30, -200, 0), D(28, 0, 0), 35),
    (cue("run"), (-215, -165, 225), (-40, 6, 225), 24, "cut"),                          # in the real wall: the 3-wire cable across
    (cue("second") - 0.01, (-150, -165, 222), (60, 6, 222), 24),
    (cue("second"), D(0, -128, -50), D(-2, 0, -54), 35, "cut"),                        # switch 2: same lever
    (cue("feeds") - 0.01, D(-2, -114, -50), D(-4, 0, -52), 36),
    (cue("feeds"), D(-22, -150, -28), D(-22, 0, -24), 35, "cut"),                       # common 2 -> the bulb
    (cue("the13"), D(-40, -175, 30), D(-40, 0, 26), 35, "cut"),                          # the white neutral skips both
    (cue("now") - 0.01, D(-36, -190, 36), D(-36, 0, 30), 35),
    (cue("now"), D(-6, -275, 0), D(-6, 0, 0), 35, "cut"),                               # flips on the diagram
    (cue("the20") - 0.01, D(-6, -255, 0), D(-6, 0, 0), 35),
    (cue("the20"), (-292, -72, 135), (40, 0, 160), 21, "cut"),                         # hallway: dark
    (cue("any") - 0.01, (-282, -66, 136), (40, 0, 160), 22),
    (cue("any"), (0, -370, 140), (0, 0, 145), 22, "cut"),                               # hallway front: any flip, either end
    (cue("thats2") - 0.01, (0, -340, 140), (0, 0, 145), 22),
    (cue("thats2"), (-150, -32, 120), (-150, 0, 116), 32, "cut"),                       # the toggle: no ON / OFF
    (cue("either3") - 0.25, (-150, -28, 119), (-150, 0, 116), 33),
    (cue("either3") - 0.24, (75, -195, 150), (75, 0, 155), 24, "cut"),                  # switch 2 flips up, the light comes on
    (cue("need") - 0.01, (75, -180, 150), (75, 0, 155), 24),
    (cue("need"), D(-6, -275, 0), D(-6, 0, 0), 35, "cut"),                              # the four-way slides in
    (cue("and8") - 0.01, D(4, -230, 0), D(4, 0, 0), 35),
    (cue("and8"), D(16, -135, -46), D(14, 0, -50), 35, "cut"),                          # the live traveler again
    (cue("so") - 0.01, D(14, -112, -50), D(12, 0, -52), 36),
    (cue("so"), (150, -58, 108), (150, 0, 106), 32, "cut"),                             # switch 2's box: the plate comes off
    (cue("shut") - 0.01, (148, -50, 108), (150, 0, 106), 33),
    (cue("shut"), Pp(14, -92, 142), Pp(4, 0, 138), 40, "cut"),                          # the panel: breaker off
    (cue("does") - 0.01, Pp(12, -80, 140), Pp(5, 0, 138), 40),
    (cue("does"), (210, -110, 135), (-40, 0, 165), 21, "cut"),                          # CTA: the hallway, light on, pull back
    (DUR, (230, -150, 140), (-40, 0, 165), 21),
]
SHOTS.sort(key=lambda s: s[0])
def ev(p, t): return Vector(p(t)) if callable(p) else Vector(p)
cam_loc, cam_tgt, cam_lens = [], [], []
KICKS = FLIPS_A + FLIPS_B + [T_CROSS, T_BRK]
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = ev(SHOTS[k][1], t), ev(SHOTS[k][2], t), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        l0, g0, n0 = l0.lerp(ev(SHOTS[k + 1][1], t), u), g0.lerp(ev(SHOTS[k + 1][2], t), u), n0 + (SHOTS[k + 1][3] - n0) * u
    for ts_ in KICKS:                            # a small kick on each click
        if ts_ <= t < ts_ + 0.2:
            a_ = (1 - (t - ts_) / 0.2) * 0.25 * (l0 - g0).length / 100.0; l0 = l0 + Vector((a_ * math.sin(80 * t), 0, a_ * math.sin(67 * t)))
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
else: fx.bake_rigid(1, min(FRAMES, F(T_PLATE + 2.5)))
print("[fx] fluid not used: no liquid in this story (a fake splash would be decoration); see run-log")

# ================= export cues, events and projected anchors for the typography =================
FOURA = lambda t: tuple(P(0, 44, -4) + Vector((slide(t), 0, 0)))
AP = {"hs1": (-150, -1, 115), "hs2": (150, -1, 115), "hlight": (0, -12, 206), "hcable": (-151.5, 5, 140), "tcable": (-20, 5, 244), "lcable": (60, 5, 222),
      "htog1": (-150, -2.5, 116), "hplate2": (150, -1, 112), "panel": (PX, -6, 172), "pbrk": (PX + 8, -7, 104 + 4 * 8.2 + 3.7),
      "d_s1": tuple(P(U1, 20, -4)), "d_s2": tuple(P(U2, 20, -4)), "common1": tuple(P(U1, VC - 6, -4)), "common2": tuple(P(U2, VC - 6, -4)),
      "lever1": tuple(P(U1, VC + 9, -2)), "lever2": tuple(P(U2, VC + 9, -2)), "brassA1": tuple(P(*sA1, -4)), "brassB1": tuple(P(*sB1, -4)),
      "travA": tuple(P(0, 50, -2)), "travB": tuple(P(0, 37, -2)), "travA2": tuple(P(sA2[0], 30, -2)), "bulb": tuple(Vector((bc.x - 15.5, -10, bc.z))),
      "neutral": tuple(P(-60, -47, -2)), "hotin": tuple(P(-95, -36, -2)), "four": FOURA}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
onw = wins_of(lambda t: S(t)["on"])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "flips_a": [round(x, 3) for x in FLIPS_A], "flips_b": [round(x, 3) for x in FLIPS_B],
          "light_on": [[round(a, 3), round(b, 3)] for a, b in onw], "four_in": round(T_FOUR_IN, 3), "cross": round(T_CROSS, 3), "reset": round(T_RESET, 3),
          "plate": round(T_PLATE, 3), "breaker": round(T_BRK, 3), "cta": round(T_CTA, 3)}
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
