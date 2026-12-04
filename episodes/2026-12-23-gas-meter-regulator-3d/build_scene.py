# How natural gas gets into your house (3d-89): "The gas main under your street can run at up to sixty psi. Your stove needs about a quarter of one psi."
# Stations: (Y) yard + house section at the origin (street + steel gas main, yellow PE service line under the lawn, riser + meter set on the
# front wall: regulator dome with a screened vent, meter; house line to a basement furnace and a kitchen stove); (R) a giant service
# regulator cut in half at x = RX (inlet, orifice, valve disc on a lever, rubber diaphragm, spring in the bonnet, relief seat, screened vent);
# (M) a giant diaphragm gas meter cut open at x = MX (two flexible chambers that fill and empty in turn, slide valves, crank, dials);
# (O) odorant station at x = OX (clear pipe section, odorant drops, one-in-a-billion pull back, gas-in-air column with the 1/5 line);
# (S) a 1930s brick school at dusk at x = SX (no people, no fireball: a red flash from inside, unscented gas under the floor).
# Illustrative, not to scale. Generic parts, no brand, no numerals on dials, no people. 1 unit = 1 cm.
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
# ================= gas-meter-regulator-3d =================
# =====================================================================================================
EXT = fx.extensions()
RX, MX, OX, SX = 4000.0, -4000.0, 8000.0, -8000.0
DEG = math.radians
GASC = (1.0, 0.82, 0.40)          # gas beads (warm pale gold)
HPC = (1.0, 0.62, 0.20)           # high pressure (street side, orange-gold)
LPC = (0.30, 0.92, 1.0)           # low pressure (house side, cyan)
ODC = (0.40, 1.0, 0.30)           # odorant (green)
PALE = (0.80, 0.84, 0.88)         # unscented gas (pale grey)
FLAMEB = (0.25, 0.50, 1.0); TORCH = (1.0, 0.38, 0.08)
def iv(t, a, b): return a <= t < b
def clamp01(x): return max(0.0, min(1.0, x))
def zrot(o, fn, base=(0.0, 0.0)):
    vals = [fn(t) for t in TS]; o.rotation_mode = "XYZ"; o.rotation_euler = (base[0], base[1], 0)
    bake(o, "rotation_euler", 2, vals)
def yrot(o, fn):
    o.rotation_mode = "XYZ"; bake(o, "rotation_euler", 1, [fn(t) for t in TS])
def emat(name, rgb, s):
    m, b = mat(name, (0.02, 0.02, 0.02), rough=0.5, emit_rgb=rgb); b.inputs["Emission Strength"].default_value = s; return m, b
def helix(name, R, r, z0, z1, turns, m_, seg=10, n=None):
    n = n or int(turns * 24)
    pts = [(R * math.cos(2 * math.pi * turns * i / n), R * math.sin(2 * math.pi * turns * i / n), z0 + (z1 - z0) * i / n) for i in range(n + 1)]
    bm = sweep_bm([Vector(p) for p in pts], [r] * len(pts), seg, cap=True)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o

# ---------- materials ----------
M_SEC = mat("Section", (0.85, 0.30, 0.18), rough=0.5)[0]
M_PIPEIN = mat("PipeInside", (0.10, 0.08, 0.07), rough=0.5)[0]
M_STEEL, B_STEEL = mat("Steel", (0.34, 0.35, 0.37), rough=0.45, metallic=0.9, noise=3.0)
M_MAIN = mat("GasMain", (0.16, 0.16, 0.17), rough=0.6, metallic=0.5, noise=2.0)[0]
M_PE, B_PE = mat("YellowPE", (0.95, 0.70, 0.08), rough=0.45, emit_rgb=GOLD)
M_IRON = mat("BlackIron", (0.06, 0.06, 0.065), rough=0.45, metallic=0.8)[0]
M_PAINT, B_PAINT = mat("RegPaint", (0.55, 0.57, 0.58), rough=0.4, metallic=0.3, emit_rgb=GOLD)
M_METER, B_METER = mat("MeterCase", (0.72, 0.73, 0.72), rough=0.35, metallic=0.5, emit_rgb=GOLD)
M_FACE = mat("DialFace", (0.93, 0.93, 0.90), rough=0.5)[0]
M_HAND = mat("Hand", (0.05, 0.05, 0.05), rough=0.4)[0]
M_SCREEN, B_SCREEN = mat("VentScreen", (0.10, 0.10, 0.11), rough=0.6, metallic=0.6, emit_rgb=RED)
M_SOIL = mat("Soil", (0.30, 0.21, 0.13), rough=0.95, noise=0.6)[0]
M_LAWN = mat("Lawn", (0.16, 0.34, 0.10), rough=0.9, noise=1.5)[0]
M_STREET = mat("Street", (0.10, 0.10, 0.11), rough=0.85, noise=2.0)[0]
M_CURB = mat("Curb", (0.62, 0.61, 0.58), rough=0.8, noise=1.0)[0]
M_SIDING = mat("Siding", (0.80, 0.78, 0.72), rough=0.7)[0]
M_WALLIN = mat("InteriorWall", (0.86, 0.84, 0.80), rough=0.85)[0]
M_BWALL = mat("BasementWall", (0.55, 0.54, 0.52), rough=0.9, noise=1.0)[0]
M_FLOOR = mat("Floor", (0.55, 0.38, 0.22), rough=0.6)[0]
M_SLAB = mat("Slab", (0.58, 0.57, 0.55), rough=0.9, noise=1.2)[0]
M_ROOF = mat("Roof", (0.22, 0.22, 0.24), rough=0.8)[0]
M_STUD = mat("Stud", (0.80, 0.64, 0.42), rough=0.7)[0]
M_WHITE = mat("Appliance", (0.88, 0.88, 0.87), rough=0.3, metallic=0.1)[0]
M_BLACK = mat("BlackGlass", (0.02, 0.02, 0.025), rough=0.12)[0]
M_GRATE = mat("Grate", (0.05, 0.05, 0.05), rough=0.5, metallic=0.6)[0]
M_CAB = mat("Cabinet", (0.42, 0.30, 0.20), rough=0.5)[0]
M_COUNTER = mat("Counter", (0.20, 0.20, 0.22), rough=0.3)[0]
M_FURN, B_FURN = mat("Furnace", (0.62, 0.63, 0.64), rough=0.4, metallic=0.4, emit_rgb=GOLD)
M_RUBBER, B_RUBBER = mat("Rubber", (0.06, 0.05, 0.05), rough=0.8, emit_rgb=GOLD)
M_DISC, B_DISC = mat("ValveDisc", (0.10, 0.08, 0.08), rough=0.6, emit_rgb=GOLD)
M_SPRING, B_SPRING = mat("Spring", (0.75, 0.76, 0.78), rough=0.25, metallic=1.0, emit_rgb=GOLD)
M_LEVER, B_LEVER = mat("Lever", (0.70, 0.55, 0.30), rough=0.3, metallic=0.9, emit_rgb=GOLD)
M_BODY = mat("RegBody", (0.48, 0.50, 0.52), rough=0.35, metallic=0.7, noise=2.0)[0]
M_BODYC = mat("RegCut", (0.80, 0.80, 0.82), rough=0.3, metallic=0.9)[0]
M_PLATE = mat("DiaPlate", (0.70, 0.71, 0.73), rough=0.3, metallic=0.9)[0]
M_BELL, B_BELL = mat("Bellows", (0.35, 0.22, 0.14), rough=0.7, emit_rgb=GOLD)
M_TABLE = mat("Table", (0.08, 0.07, 0.065), rough=0.35)[0]
M_BACK = mat("Backdrop", (0.025, 0.03, 0.04), rough=0.85)[0]
M_GLASS = glass_mat("Glass")[0]
M_BRICK = mat("Brick", (0.45, 0.20, 0.13), rough=0.85, noise=4.0)[0]
M_TRIM = mat("StoneTrim", (0.75, 0.72, 0.65), rough=0.8)[0]
M_DIRT = mat("Dirt", (0.25, 0.19, 0.13), rough=0.95, noise=1.0)[0]
M_GRASS = mat("Grass", (0.18, 0.40, 0.10), rough=0.9)[0]
M_PEB = mat("Pebble", (0.45, 0.43, 0.40), rough=0.9)[0]
M_HP = emat("HighPGas", HPC, 3.5)[0]
M_GB = emat("GasBead", GASC, 3.0)[0]
M_LP = emat("LowPGas", LPC, 3.0)[0]
M_OD = emat("Odorant", ODC, 5.0)[0]
M_PALE = emat("PaleGas", PALE, 0.7)[0]
M_RB = emat("ReliefGas", RED, 4.0)[0]
M_ARROW, B_ARROW = emat("PressureArrow", LPC, 3.0)
M_SARROW, B_SARROW = emat("SpringArrow", GOLD, 0.0)
M_FLAME, B_FLAME = emat("Flame", FLAMEB, 6.0)
M_TORCH, B_TORCH = emat("Torch", (1.0, 0.30, 0.05), 2.6)
M_WIN, B_WIN = emat("SchoolWindow", (1.0, 0.75, 0.40), 1.2)
M_LELR, B_LELR = emat("BurnLine", RED, 2.0)
M_LELG, B_LELG = emat("SmellLine", ODC, 1.0)
M_FILL, B_FILL = emat("GasInAir", (0.85, 0.95, 0.55), 0.9)
M_FILLV = M_FILL

# ---------- pressure / valve model (all from words) ----------
T_FUR, T_DIPS, T_WINS, T_WIDER = cue("furnace"), cue("dips"), cue("wins"), cue("wider")
T_SHUT, T_BUILDS, T_LIFTS, T_CLOSES = cue("shut"), cue("builds"), cue("lifts"), cue("closes2")
T_SPIKE, T_RELIEF, T_VENTS, T_HOLE = cue("spikes"), cue("relief"), cue("vents"), cue("hole")
OPEN = PW([(0.0, 0.45), (T_DIPS, 0.45), (T_WINS - 0.1, 0.55), (T_WIDER + 0.2, 1.0), (T_BUILDS, 0.9), (T_LIFTS, 0.35), (T_CLOSES + 0.15, 0.0),
           (T_HOLE + 0.6, 0.0), (T_HOLE + 1.6, 0.45)])
RELIEF = PW([(0.0, 0.0), (T_SPIKE, 0.0), (T_RELIEF + 0.1, 1.0), (T_HOLE + 0.4, 1.0), (T_HOLE + 1.2, 0.0)])
PRESS = PW([(0.0, 1.0), (T_DIPS - 0.15, 1.0), (T_DIPS + 0.3, 0.55), (T_WIDER, 0.85), (T_SHUT, 0.95), (T_LIFTS, 1.25), (T_SPIKE, 1.25),
            (T_SPIKE + 0.5, 1.6), (T_HOLE + 0.4, 1.6), (T_HOLE + 1.2, 1.0)])
VALVE_THMAX = DEG(12.0); ARM_B = 35.0
def theta(t): return VALVE_THMAX * OPEN(t)
def dz_stem(t): return -ARM_B * math.sin(theta(t))
def dz_dia(t): return dz_stem(t) + 6.0 * RELIEF(t)

rnd0 = random.Random(11)
# ================= (Y) yard + house section =================
ZG, ZB, ZS = 0.0, -260.0, -70.0
XCURB, XHOUSE, XEND = -470.0, 120.0, 900.0
box("Street", -1400, XCURB, 0, 900, -40, ZG - 2, M_STREET)
box("Curb", XCURB, XCURB + 30, 0, 900, -40, ZG + 12, M_CURB)
LAWN = box("Lawn", XCURB + 30, XHOUSE, 0, 900, ZG - 6, ZG, M_LAWN)
box("SoilFront", -556, XHOUSE, 0, 900, -420, -40, M_SOIL); box("SoilFrontA", -1400, -556, 0, 900, -420, -125.2, M_SOIL); box("SoilFrontB", -1400, -556, 0, 900, -94.8, -40, M_SOIL)
box("SoilUpper", XCURB, XHOUSE, 0, 900, -40, ZG - 6, M_SOIL)
box("SoilUnder", XHOUSE, XEND, 0, 900, -420, ZB - 40, M_SOIL)
box("SoilBehind", XEND, XEND + 400, 0, 900, -420, -40, M_SOIL)
box("SoilDeep", -1400, XEND + 400, 0, 900, -1600, -420, M_SOIL)
box("LawnBack", -1400, 4000, 900, 5000, ZG - 6, ZG, M_LAWN)
box("LawnEnd", XEND, XEND + 400, 0, 900, ZG - 6, ZG, M_LAWN)
# gas main under the street (steel, cut open), service tee, yellow PE service line under the lawn, steel riser at the wall
MAINP = pipe("Main", [(-1400, 0, -110), (-560, 0, -110)], 15.0, M_MAIN, smooth=0)
cyl("MainCap", 16, 6, "X", (-557, 0, -110), M_MAIN, seg=32)
XR = 30.0                                                    # riser x (outside the front wall at x = 120)
SVC = [(-600, 0, -110), (-600, 0, -95), (-585, 0, ZS), (XR - 30, 0, ZS), (XR, 0, ZS + 25), (XR, 0, -12)]
pipe("Service", SVC, 4.2, M_PE, smooth=1)
_svp = chaikin([Vector(p) for p in SVC], 1); _cs = cutter("SvcCutter", _svp, [4.4] * len(_svp))
for _o in ("SoilFront", "SoilFrontB", "SoilUpper", "Lawn"): boolean(bpy.data.objects[_o], _cs, "Cut" + _cs.name)
tube("Riser", [(XR, 0, -14), (XR, 0, 56), (XR + 2, 0, 62)], 3.6, M_STEEL, seg=16)
# regulator on the riser: body, dome (bonnet) on top, adjusting cap, vent elbow pointing down with a screen
REG_C = Vector((XR + 14, 0, 62))
cyl("RegBodyS", 7.0, 26, "X", (XR + 13, 0, 62), M_PAINT, seg=28)
DOME = lathe("RegDome", [(0, 0), (14, 0), (14.5, 1.5), (13, 5), (9, 8.5), (3.5, 10), (0, 10)], M_PAINT, ang=2 * math.pi, seg=40, loc=(XR + 13, 0, 66))
cyl("RegFlange", 15, 2.2, "Z", (XR + 13, 0, 66.5), M_PAINT, seg=40)
cyl("RegCap", 3.2, 6, "Z", (XR + 13, 0, 78), M_PAINT, seg=20)
tube("RegVent", [(XR + 26, 0, 71), (XR + 33, 0, 71), (XR + 34, 0, 64)], 2.0, M_PAINT, seg=12)
VSCR = cyl("RegVentScreen", 2.4, 1.2, "Z", (XR + 34, 0, 62.6), M_SCREEN, seg=16)
VENT_PT = Vector((XR + 34, 0, 61.5))
tube("RegOut", [(XR + 26, 0, 62), (84, 0, 62), (84, 0, 101)], 3.0, M_STEEL, seg=14)
# meter: case, swivels on top, outlet to the wall, dial index on the front (-y), 4 small dials (no numerals)
MCASE = rbox("MeterCaseS", 70, 118, -20, 16, 101, 157, 3.0, M_METER)
cyl("MeterTop", 4, 6, "Z", (104, 0, 160), M_METER, seg=16)
tube("MeterOut", [(104, 0, 162), (104, 0, 172), (122, 0, 172)], 3.0, M_STEEL, seg=14)
rbox("IndexPlate", 75, 113, -22, -19.5, 126, 150, 1.0, M_FACE)
DIALS = []
for k, dx in enumerate((80.5, 89.5, 98.5, 107.5)):
    cyl(f"DialRim{k}", 4.0, 0.6, "Y", (dx, -22.3, 140), M_HAND, seg=24); cyl(f"DialIn{k}", 3.5, 0.6, "Y", (dx, -22.5, 140), M_FACE, seg=24)
    h = empty(f"DialHand{k}", (dx, -23.0, 140)); box(f"DialNeedle{k}", -0.35, 0.35, -0.2, 0.2, -0.3, 3.0, M_HAND, parent=h); DIALS.append(h)
box("MeterBracket", 70, 120, 10, 16, 96, 100, M_STEEL)
# house: basement walls + slab, ground floor, walls, roof (section at y = 0, back wall at y = 420)
box("BWallFront", XHOUSE, XHOUSE + 25, 0, 420, ZB, ZG + 20, M_BWALL)
box("BWallBack", XHOUSE, XEND, 400, 420, ZB, ZG + 20, M_BWALL)
box("BWallEnd", XEND - 25, XEND, 0, 420, ZB, ZG + 20, M_BWALL)
SLAB = box("Slab", XHOUSE, XEND, 0, 420, ZB - 15, ZB, M_SLAB)
box("Footing", XHOUSE - 20, XEND + 20, 0, 420, ZB - 40, ZB - 15, M_SLAB)
FLOOR1 = box("Floor1", XHOUSE, XEND, 0, 420, ZG + 20, ZG + 40, M_FLOOR)
for k in range(9): box(f"Joist{k}", XHOUSE + 40 + 90 * k, XHOUSE + 46 + 90 * k, 0, 400, ZG - 5, ZG + 20, M_STUD)
box("WallFrontLo", XHOUSE, XHOUSE + 18, 0, 420, ZG + 40, ZG + 160, M_SIDING)
box("WallFrontHi", XHOUSE, XHOUSE + 18, 0, 420, ZG + 184, ZG + 300, M_SIDING)
box("WallFrontMid", XHOUSE, XHOUSE + 18, 8, 420, ZG + 160, ZG + 184, M_SIDING)
box("WallBack", XHOUSE, XEND, 400, 420, ZG + 40, ZG + 300, M_WALLIN)
box("WallEnd", XEND - 18, XEND, 0, 420, ZG + 40, ZG + 300, M_SIDING)
box("Ceiling", XHOUSE, XEND, 0, 420, ZG + 300, ZG + 312, M_WALLIN)
prism("Roof", [(XHOUSE - 50, ZG + 312), (XEND + 50, ZG + 312), ((XHOUSE + XEND) / 2, ZG + 470)], 0, 420, M_ROOF)
box("KitchenWindow", 420, 520, 398, 401, ZG + 150, ZG + 240, emat("Daylight", (0.75, 0.88, 1.0), 2.0)[0])
# house line (black iron, cut open): through the wall, down to the basement ceiling, to the furnace + up to the stove
XS, XF = 338.0, 560.0
HL = [(122, 0, 172), (160, 0, 172), (160, 0, -20), (XF, 0, -20), (XF, 0, ZB + 160)]
pipe("HouseLine", HL, 2.6, M_IRON, smooth=0)
pipe("StoveDrop", [(XS + 20, 0, -20), (XS + 20, 0, ZG + 70)], 2.0, M_IRON, smooth=0)
# kitchen: counter cabinets, the stove (range), two lit front burners
box("CabL", 200, XS - 40, 40, 110, ZG + 40, ZG + 128, M_CAB); box("TopL", 196, XS - 40, 36, 112, ZG + 128, ZG + 132, M_COUNTER)
box("CabR", XS + 40, 600, 40, 110, ZG + 40, ZG + 128, M_CAB); box("TopR", XS + 40, 604, 36, 112, ZG + 128, ZG + 132, M_COUNTER)
rbox("Stove", XS - 38, XS + 38, 40, 108, ZG + 40, ZG + 131, 1.5, M_WHITE)
box("Cooktop", XS - 38, XS + 38, 40, 108, ZG + 131, ZG + 132.5, M_BLACK)
box("StoveBack", XS - 38, XS + 38, 102, 108, ZG + 132, ZG + 150, M_WHITE)
box("OvenDoor", XS - 32, XS + 32, 39, 40, ZG + 55, ZG + 115, M_BLACK)
for k in range(4): cyl(f"Knob{k}", 2.2, 2.0, "Y", (XS - 24 + 16 * k, 38.5, ZG + 121), M_GRATE, seg=16)
BURN = [(XS - 18, 58), (XS + 18, 58), (XS - 18, 88), (XS + 18, 88)]
FLAMES, TORCHES = [], []
for k, (bx, by) in enumerate(BURN):
    cyl(f"Burner{k}", 6.0, 1.6, "Z", (bx, by, ZG + 133.2), M_GRATE, seg=24)
    for g in range(2): box(f"Grate{k}{g}", bx - 11 if g == 0 else bx - 0.6, bx + 11 if g == 0 else bx + 0.6, by - 0.6 if g == 0 else by - 11, by + 0.6 if g == 0 else by + 11, ZG + 136, ZG + 137.4, M_GRATE)
    if k >= 2: continue
    fb, tb = bmesh.new(), bmesh.new()
    for i in range(14):
        a = 2 * math.pi * i / 14; px, py = bx + 6.3 * math.cos(a), by + 6.3 * math.sin(a)
        add_cyl(fb, 0.9, 3.2, "Z", (px, py, ZG + 135.6), seg=6, r2=0.05)
        add_cyl(tb, 1.8, 30 + 10 * (i % 3), "Z", (bx + (5 + 3 * (i % 2)) * math.cos(a), by + (5 + 3 * (i % 2)) * math.sin(a), ZG + 150 + 5 * (i % 3)), seg=6, r2=0.2)
    FLAMES.append(mesh_obj(f"Flames{k}", fb, M_FLAME)); TORCHES.append(mesh_obj(f"Torch{k}", tb, M_TORCH))
T_TORCH = (cue("without") - 0.05, cue("gas3") - 0.25)
for o in FLAMES: windows(o, [(0, T_TORCH[0]), (T_TORCH[1], T_SHUT + 0.15), (cue("did"), DUR + 1)])
for o in TORCHES: windows(o, [T_TORCH])
# basement furnace with a burner window (flames on from "furnace" to "shut")
rbox("FurnaceBox", XF - 50, XF + 50, 40, 120, ZB, ZB + 150, 2.0, M_FURN)
box("FurnaceWin", XF - 30, XF + 30, 38.5, 40, ZB + 30, ZB + 60, M_BLACK)
tube("Flue", [(XF, 80, ZB + 150), (XF, 80, ZB + 200), (XF + 60, 80, ZB + 220)], 7.0, M_STEEL, seg=16)
fb = bmesh.new()
for i in range(9): add_cyl(fb, 1.6, 9, "Z", (XF - 24 + 6 * i, 37.5, ZB + 38), seg=6, r2=0.1)
FFL = mesh_obj("FurnaceFlames", fb, M_FLAME)
windows(FFL, [(T_FUR + 0.15, T_SHUT + 0.15)])
# lawn life: grass tufts + pebbles
gr = bmesh.new()
for k in range(5):
    a = k * 1.25; add_seg(gr, (0, 0, 0), (1.5 * math.cos(a), 1.5 * math.sin(a), 7), 0.3, seg=4)
GRASS = mesh_obj("GrassTuft", gr, M_GRASS); GRASS.location = (0, 0, -900)
fx.scatter(LAWN, GRASS, density=0.012, scale_min=0.6, scale_max=1.4, seed=3)
PEB = obj_from("Pebble", sphere_mesh("PebbleMe", 2.0, 1), M_PEB, loc=(0, 0, -900))
fx.scatter(SLAB, PEB, density=0.0008, scale_min=0.3, scale_max=0.8, seed=8)
# gas beads: main (packed, fast) -> service -> riser -> regulator -> meter -> house (sparse, cyan)
T_FLOW = [(0.0, cue("your2") - 0.25), (cue("gas3") - 0.3, cue("inside") - 0.2), (cue("did") - 0.3, DUR + 1)]
beads("MainB", Path([(-1400, -1, -110), (-560, -1, -110)]), 70, 3.4, M_HP, T_FLOW, 300.0)
P_SV = Path(chaikin([Vector(p) for p in [(-600, -1, -110), (-600, -1, -95), (-585, -1, ZS), (XR - 30, -1, ZS), (XR, -1, ZS + 25), (XR, -1, 56), (XR + 14, -1, 62)]], 1))
beads("SvcB", P_SV, 34, 2.2, M_HP, [(cue("gas3") - 0.3, cue("inside") - 0.2), (cue("did") - 0.3, DUR + 1)], 150.0)
P_HL = Path([Vector(p) for p in [(122, -1, 172), (160, -1, 172), (160, -1, -20), (XF, -1, -20), (XF, -1, ZB + 160)]])
beads("HouseB", P_HL, 12, 1.6, M_LP, [(cue("gas3") + 1.0, cue("inside") - 0.2), (cue("did") - 0.3, DUR + 1)], 60.0)
P_ST = Path([Vector(p) for p in [(XS + 20, -1, -20), (XS + 20, -1, ZG + 70)]])
beads("StoveB", P_ST, 4, 1.4, M_LP, [(cue("gas3") + 1.0, cue("inside") - 0.2), (cue("did") - 0.3, DUR + 1)], 30.0)
# dials turn while gas flows
for k, h in enumerate(DIALS):
    h.rotation_mode = "XYZ"; bake(h, "rotation_euler", 1, [((-1) ** k) * 2 * math.pi * 0.9 * t / (4 ** k) for t in TS])
# vent puff (relief) at the real regulator: particles under the screen
VE = cyl("VentEmitter", 1.6, 0.6, "Z", tuple(VENT_PT), M_SCREEN, seg=8)
VE.rotation_euler = (DEG(180), 0, 0)
pm_vent = fx.particles(VE, "dust", F(cue("through2") - 0.6), F(T_HOLE + 0.9), count=300)
if pm_vent:
    ps = pm_vent.particle_system.settings; ps.normal_factor = 40; ps.lifetime = 16; ps.particle_size = 1.5; ps.count = 500; ps.effector_weights.gravity = -0.02
    ps.instance_object.data.materials[0] = M_RB
pu_me = sphere_mesh("PuffMe", 0.9, 1); pu_me.materials.append(M_RB)
for i in range(16):
    o = obj_from(f"VentPuff{i}", pu_me); a = rnd0.uniform(0, 6.28); sp = rnd0.uniform(4, 10); ph = rnd0.uniform(0, 1)
    def puf(t, a=a, sp=sp, ph=ph):
        u = ((t - cue("vents")) * 0.9 + ph) % 1.0
        return (VENT_PT.x + sp * u * math.cos(a), VENT_PT.y - 3 + sp * u * math.sin(a) * 0.5, VENT_PT.z - 1 - 14 * u)
    bake_loc(o, puf); windows(o, [(cue("vents") - 0.05, T_HOLE + 0.8)])
glow(B_PAINT, [(cue("dome") - 0.15, 0.0), (cue("dome") + 0.15, 1.6), (cue("without") - 0.2, 1.6), (cue("without"), 0.0),
               (cue("regulator") - 0.15, 0.0), (cue("regulator") + 0.15, 1.6), (cue("inside") + 0.2, 0.0)])
glow(B_METER, [(cue("meter3") - 0.15, 0.0), (cue("meter3") + 0.1, 1.0), (cue("sits"), 1.0), (cue("sits") + 0.3, 0.0)])
glow(B_SCREEN, [(cue("screened") - 0.15, 0.0), (cue("screened") + 0.1, 4.0), (T_HOLE + 0.6, 4.0), (T_HOLE + 0.9, 0.0)])
glow(B_PE, [(cue("service") - 0.15, 0.0), (cue("service") + 0.1, 1.2), (cue("yard") + 0.4, 1.2), (cue("yard") + 0.7, 0.0)])
glow(B_FURN, [(T_FUR - 0.1, 0.0), (T_FUR + 0.15, 0.6), (T_FUR + 0.8, 0.0)])

# ================= (R) giant service regulator cut in half at x = RX =================
studio("RStudio", RX, ztab=-40.0, w=700)
box("RBack2", RX - 1500, RX + 1500, 600, 604, -40, 1500, M_BACK)
box("RTable2", RX - 1500, RX + 1500, -900, 600, -43, -40, M_TABLE)
R_ = lambda x, z, y=0.0: (RX + x, y, z)
# lower body (outlet chamber), flange, bonnet dome + neck, cap
half_rev("RLower", [(70, -14), (82, -14), (82, 52), (92, 52), (92, 62), (70, 62), (70, -6), (0, -6), (0, -14)], M_BODY, sec=M_BODYC, loc=R_(0, 0), seg=72)
half_rev("RBonnet", [(92, 64), (92, 72), (84, 74), (64, 92), (40, 112), (26, 122), (26, 196), (20, 196), (20, 118), (34, 108), (58, 90), (78, 72), (70, 72), (70, 64)],
         M_BODY, sec=M_BODYC, loc=R_(0, 0), seg=72)
half_rev("RCap", [(0, 196), (28, 196), (28, 210), (0, 210)], M_BODY, sec=M_BODYC, loc=R_(0, 0), seg=48)
# inlet (left) + orifice nozzle; outlet (right)
for nm, pts, r_ in (("RInlet", [R_(-260, 20), R_(-80, 20)], 18.0), ("ROutlet", [R_(80, 20), R_(260, 20)], 18.0)):
    bm = sweep_bm([Vector(p) for p in pts], [r_, r_], 32, cap=False); cut_front(bm, 0.0, fill=False)
    o = mesh_obj(nm, bm, M_BODY); solidify(o, 3.0)
NOZ_X = -39.5
bm = sweep_bm([Vector(R_(-82, 20)), Vector(R_(NOZ_X, 20))], [10, 8.5], 32, cap=False); cut_front(bm, 0.0, fill=False)
o = mesh_obj("RNozzle", bm, M_BODYC); solidify(o, 3.2)
for sx in (-1, 1): cyl(f"RNut{sx}", 26, 14, "X", R_(sx * 250, 20), M_BODY, seg=6)
# valve disc on an L lever (pivot below the nozzle); the stem from the lever end up to the diaphragm
PIV = Vector(R_(-35, 0))
LEV = empty("LeverRoot", tuple(PIV))
bm = bmesh.new(); add_bar(bm, (0, 0, 0), (0, 0, 20), 3.2); add_bar(bm, (0, 0, 0), (ARM_B, 0, 0), 3.2)
mesh_obj("Lever", bm, M_LEVER, parent=LEV)
cyl("LeverPin", 2.6, 8, "Y", (0, 0, 0), M_STEEL, parent=LEV, seg=16)
DISC = cyl("ValveDisc", 9.5, 4.0, "X", (-2.0, 0, 20), M_DISC, parent=LEV, seg=32)
yrot(LEV, lambda t: theta(t))
STEM = empty("StemRoot", R_(0, 0))
cyl("Stem", 2.2, 64, "Z", (0, 0, 32), M_STEEL, parent=STEM, seg=16)
RSEAT = cyl("ReliefSeat", 7.5, 2.0, "Z", (0, 0, 63.6), M_DISC, parent=STEM, seg=28)
bake_loc(STEM, lambda t: R_(0, dz_stem(t)))
# diaphragm: flexible rubber ring (shape key "Lift" moves the inner edge), centre plate with a relief hole
bm = bmesh.new(); rings = []
RR = [12, 20, 30, 40, 50, 58, 64, 70, 78, 86]
for i in range(37):
    a = math.pi * i / 36
    rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), 63.0)) for r in RR])
for i in range(36):
    for k in range(len(RR) - 1): bm.faces.new([rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k]])
DIA = mesh_obj("Diaphragm", bm, M_RUBBER); DIA.location = R_(0, 0)
sd_ = solidify(DIA, 1.6); sd_.offset = 0.0
DIA.shape_key_add(name="Basis"); kb = DIA.shape_key_add(name="Lift"); kb.slider_min = -2.0; kb.slider_max = 2.0
for i, v in enumerate(DIA.data.vertices):
    r = math.hypot(v.co.x, v.co.y); w = clamp01((76 - r) / 26.0)
    kb.data[i].co.z = v.co.z + 10.0 * (w * w * (3 - 2 * w))
key_shape(DIA, "Lift", lambda t: dz_dia(t) / 10.0)
PLATE = empty("PlateRoot", R_(0, 0))
half_rev("DiaPlate", [(5.5, 63.8), (34, 63.8), (34, 66.5), (5.5, 66.5)], M_PLATE, sec=M_BODYC, loc=(0, 0, 0), seg=48).parent = PLATE
half_rev("DiaPlateLo", [(5.5, 59.5), (30, 59.5), (30, 62.2), (5.5, 62.2)], M_PLATE, sec=M_BODYC, loc=(0, 0, 0), seg=48).parent = PLATE
bake_loc(PLATE, lambda t: R_(0, dz_dia(t)))
# spring: from the cap (z 194) down to the plate; scaled in z
SPR = empty("SpringRoot", R_(0, 194))
spr = helix("Spring", 15.0, 2.2, 0.0, -127.5, 7.5, M_SPRING); spr.parent = SPR; spr.matrix_parent_inverse = Matrix.Identity(4)
bake_scale(SPR, lambda t: (1.0, 1.0, (194 - (66.5 + dz_dia(t))) / 127.5))
# vent elbow on the bonnet: out to the right, then down, screen at the end
_vp = chaikin([Vector(R_(62, 94)), Vector(R_(118, 94)), Vector(R_(128, 84)), Vector(R_(128, 52))], 2); bm = sweep_bm(_vp, [7] * len(_vp), 24, cap=False); cut_front(bm, 0.0, fill=False)
o = mesh_obj("RVent", bm, M_BODY); solidify(o, 1.6)
RS = empty("RVentScreenRoot", R_(128, 52))
for i in range(-3, 4):
    box(f"RScrA{i}", 2 * i - 0.4, 2 * i + 0.4, 0, 7, -0.5, 0.5, M_SCREEN, parent=RS)
    if i >= 0: box(f"RScrB{i}", -7, 7, 2 * i - 0.4 + 0.5, 2 * i + 0.4 + 0.5, -0.5, 0.5, M_SCREEN, parent=RS)
# pressure arrows under the diaphragm (house pressure, cyan) scale with PRESS; spring arrow (gold) down
ARR = []
for k, ax in enumerate((-60, -18, 24, 56)):
    a_ = empty(f"PArrowRoot{k}", R_(ax, 18, -6))
    bm = bmesh.new(); add_arrow(bm, (0, 0), (0, 1), 30, 9); o = mesh_obj(f"PArrow{k}", bm, M_ARROW, parent=a_)
    bake_scale(a_, lambda t: (0.8 + 0.3 * PRESS(t),) * 2 + (PRESS(t) * 1.0,)); ARR.append(a_)
    windows(a_, [(cue("house") - 0.1, T_HOLE + 1.4)])
SA = empty("SArrowRoot", R_(-48, 150, -8))
bm = bmesh.new(); add_arrow(bm, (0, 0), (0, -1), 38, 11); mesh_obj("SpringArrow", bm, M_SARROW, parent=SA)
windows(SA, [(cue("spring") - 0.1, cue("valve") - 0.2), (cue("spring2") - 0.1, T_WIDER + 0.5)])
glow(B_SARROW, [(cue("spring") - 0.1, 0.0), (cue("spring") + 0.1, 3.0), (T_WIDER + 0.5, 3.0)])
# gas beads: inlet (packed, orange) through the nozzle; outlet (sparse, cyan) - speed follows OPEN
DIST_IN = integ(lambda t: 12.0 + 120.0 * OPEN(t))
DIST_OUT = integ(lambda t: 8.0 + 90.0 * OPEN(t))
R_WIN = [(cue("inside") - 0.3, T_HOLE + 1.6)]
beads2("RInB", [R_(-260, 20, -2), R_(-150, 20, -2), R_(NOZ_X - 1, 20, -2)], 26, 3.4, M_HP, R_WIN, DIST_IN, smooth=False)
beads2("ROutB", [R_(NOZ_X + 6, 26, -2), R_(-10, 38, -2), R_(40, 30, -2), R_(80, 20, -2), R_(260, 20, -2)], 12, 3.0, M_LP, R_WIN, DIST_OUT)
# relief path: up through the plate hole, through the bonnet, out of the vent (red)
P_RL = Path(chaikin([Vector(p) for p in [R_(0, 50, -3), R_(0, 80, -3), R_(40, 92, -3), R_(118, 94, -3), R_(128, 84, -3), R_(128, 40, -3)]], 2))
beads("RRelB", P_RL, 10, 2.6, M_RB, [(T_RELIEF - 0.05, T_HOLE + 0.6)], 120.0)
glow(B_RUBBER, [(cue("diaphragm") - 0.15, 0.0), (cue("diaphragm") + 0.1, 1.2), (cue("spring") - 0.1, 0.2), (cue("diaphragm2") - 0.1, 0.2),
                (cue("diaphragm2") + 0.1, 1.2), (cue("turn"), 0.0), (cue("diaphragm3") - 0.1, 0.0), (cue("diaphragm3") + 0.1, 1.2), (T_CLOSES, 0.0)])
glow(B_SPRING, [(cue("spring") - 0.15, 0.0), (cue("spring") + 0.1, 1.4), (cue("valve") - 0.2, 0.0), (cue("spring2") - 0.1, 0.0), (cue("spring2") + 0.1, 1.4), (T_WIDER, 0.0)])
glow(B_DISC, [(cue("valve") - 0.15, 0.0), (cue("valve") + 0.1, 2.0), (cue("house"), 0.0), (cue("valve2") - 0.1, 0.0), (cue("valve2") + 0.1, 2.0), (T_WIDER + 0.4, 0.0),
              (cue("valve3") - 0.1, 0.0), (cue("valve3") + 0.1, 2.0), (T_CLOSES + 0.6, 0.0), (T_RELIEF - 0.1, 0.0), (T_RELIEF + 0.1, 2.0), (T_VENTS, 0.0)])
glow(B_LEVER, [(cue("valve") - 0.15, 0.0), (cue("valve") + 0.1, 0.8), (cue("house"), 0.0)])
glow(B_ARROW, [(cue("house") - 0.1, 0.0), (cue("house") + 0.15, 3.0), (T_HOLE + 1.4, 3.0)])

# ================= (M) giant diaphragm gas meter cut open at x = MX =================
studio("MStudio", MX, ztab=-112.0, w=760)
box("MBack2", MX - 1500, MX + 1500, 600, 604, -112, 1500, M_BACK)
box("MTable2", MX - 1500, MX + 1500, -900, 600, -115, -112, M_TABLE)
M_ = lambda x, z, y=0.0: (MX + x, y, z)
open_box("MCase", MX - 120, MX + 120, 0, 100, -110, 120, 5, M_METER, open_=("front",))
box("MDeck", MX - 115, MX + 115, 0, 95, 36, 42, M_METER)                       # valve deck between chambers and the top
box("MMid", MX - 4, MX + 4, 0, 95, -105, 36, M_METER)                          # partition between the two chambers
for x0 in (-115, 4):
    box(f"MChBack{x0}", MX + x0, MX + x0 + 111, 92, 95, -105, 36, mat("ChamberWall", (0.22, 0.22, 0.24), rough=0.6)[0])
# two flexible chambers: a diaphragm plate in each, moving in x; the gas volume (glow) fills behind it
PHI0 = cue("then")
def phi(t): return 2 * math.pi * 0.75 * max(0.0, min(t, cue("and6")) - PHI0)
def fillL(t): return 0.5 + 0.5 * math.sin(phi(t))
def fillR(t): return 1.0 - fillL(t)
PL, PRt = empty("MPlateL", M_(-60, -35)), empty("MPlateR", M_(60, -35))
for nm, root in (("L", PL), ("R", PRt)):
    box(f"MDia{nm}", -2, 2, 6, 88, -60, 60, M_BELL, parent=root)
    cyl(f"MDiaDisc{nm}", 30, 5, "X", (0, 30, 0), M_PLATE, parent=root, seg=32)
bake_loc(PL, lambda t: M_(-95 + 80 * fillL(t), -35))
bake_loc(PRt, lambda t: M_(95 - 80 * fillR(t), -35))
GL, GR = empty("MGasL", M_(-112, -35)), empty("MGasR", M_(112, -35))
M_GVOL = ghost_mat("GasVolume", GASC, 0.35)[0]
box("MGasVolL", 0, 1, 8, 86, -64, 64, M_GVOL, parent=GL); box("MGasVolR", -1, 0, 8, 86, -64, 64, M_GVOL, parent=GR)
bake_scale(GL, lambda t: (max(0.5, 15 + 80 * fillL(t) - 3), 1, 1)); bake_scale(GR, lambda t: (max(0.5, 15 + 80 * fillR(t) - 3), 1, 1))
for o in (GL, GR): windows(o, [(cue("gas4") - 0.2, cue("and6") + 0.3)])
M_GB_B = bsdf_of(M_GB)
# crank + slide valves on the deck, flag rods from the plates up to the crank
CR = empty("MCrank", M_(0, 80, 20))
cyl("MCrankDisc", 16, 4, "Y", (0, 0, 0), M_LEVER, parent=CR, seg=32); box("MCrankArm", -2, 2, -3, 3, 0, 15, M_LEVER, parent=CR)
CR.rotation_mode = "XYZ"; bake(CR, "rotation_euler", 1, [phi(t) for t in TS])
SV = []
for k, sx in enumerate((-60, 60)):
    s_ = empty(f"MSlide{k}", M_(sx, 46, 30)); box(f"MSlideV{k}", -18, 18, -10, 10, -4, 4, M_LEVER, parent=s_); SV.append(s_)
bake_loc(SV[0], lambda t: M_(-60 + 14 * math.cos(phi(t)), 46, 30)); bake_loc(SV[1], lambda t: M_(60 - 14 * math.cos(phi(t)), 46, 30))
for k, (root, sgn) in enumerate(((PL, -1), (PRt, 1))):
    rod = empty(f"MRodRoot{k}", (0, 0, 0)); box(f"MRod{k}", -1.2, 1.2, -1.2, 1.2, 0, 1, M_STEEL, parent=rod)
    def rodf(t, k=k):
        p0 = Vector(M_(-95 + 80 * fillL(t), 25, 40)) if k == 0 else Vector(M_(95 - 80 * fillR(t), 25, 40))
        p1 = Vector(M_(15 * math.sin(phi(t)) * 0.0 + (-8 if k == 0 else 8), 80, 22)); return p0, p1
    vals = [rodf(t) for t in TS]
    bake(rod, "location", 0, [a.x for a, b in vals]); bake(rod, "location", 1, [a.y for a, b in vals]); bake(rod, "location", 2, [a.z for a, b in vals])
    rod.rotation_mode = "XYZ"
    bake(rod, "rotation_euler", 1, [math.atan2((b - a).x, (b - a).z) for a, b in vals])
    bake(rod, "scale", 2, [(b - a).length for a, b in vals])
# index on top: dial plate facing -y with 4 dials (no numerals), hands geared 10:1
rbox("MIndex", MX - 70, MX + 70, -6, 0, 128, 172, 2.0, M_FACE)
MHANDS = []
for k in range(4):
    x = MX - 48 + 32 * k
    cyl(f"MDialRim{k}", 13, 1.0, "Y", (x, -6.5, 150), M_HAND, seg=40); cyl(f"MDialIn{k}", 12, 1.0, "Y", (x, -7.0, 150), M_FACE, seg=40)
    for j in range(10):
        tk = box(f"MTick{k}_{j}", -0.4, 0.4, -7.8, -7.4, 9.0, 11.5, M_HAND); tk.location = (x, 0, 150); tk.rotation_euler = (0, 2 * math.pi * j / 10, 0)
    h = empty(f"MHand{k}", (x, -8.2, 150)); box(f"MNeedle{k}", -0.7, 0.7, -0.3, 0.3, -1.5, 10.5, M_HAND, parent=h); MHANDS.append(h)
for k, h in enumerate(MHANDS):
    h.rotation_mode = "XYZ"; bake(h, "rotation_euler", 1, [((-1) ** (3 - k)) * phi(t) / (10 ** (3 - k)) * 1.0 for t in TS])
cyl("MInlet", 9, 30, "Z", M_(-90, 135), M_STEEL, seg=24); cyl("MOutlet", 9, 30, "Z", M_(90, 135), M_STEEL, seg=24)
beads("MInB", Path([Vector(M_(-90, 170, -2)), Vector(M_(-90, 44, -2)), Vector(M_(-60, 38, -2))]), 8, 3.0, M_GB, [(cue("then") - 0.2, cue("and6") + 0.3)], 60.0)
beads("MOutB", Path([Vector(M_(60, 38, -2)), Vector(M_(90, 44, -2)), Vector(M_(90, 170, -2))]), 8, 3.0, M_GB, [(cue("then") - 0.2, cue("and6") + 0.3)], 60.0)
glow(B_BELL, [(cue("chamber") - 0.15, 0.0), (cue("chamber") + 0.1, 0.8), (cue("empties") + 0.4, 0.8), (cue("empties") + 0.8, 0.0)])

# ================= (O) odorant station at x = OX: clear pipe, odorant drops, the gas-in-air column =================
studio("OStudio", OX, ztab=-30.0, w=900)
box("OBack2", OX - 3000, OX + 3000, 600, 604, -30, 1200, M_BACK)
box("OFloor2", OX - 3000, OX + 3000, -600, 600, -33, -30, M_TABLE)
OPIPE = cyl("OPipe", 20, 3600, "X", (OX + 1500, 0, 40), M_GLASS, seg=48)
for k in range(13): cyl(f"OPipeRing{k}", 21.5, 4, "X", (OX - 280 + 300 * k, 0, 40), M_STEEL, seg=48)
P_O = Path([Vector((OX - 300, 0, 40)), Vector((OX + 3300, 0, 40))])
O_WIN = [(cue("and6") - 0.2, cue("by") - 0.1)]
rnd = random.Random(7)
pale_me = sphere_mesh("PaleMe", 2.4, 1); pale_me.materials.append(M_PALE)
for i in range(260):
    o = obj_from(f"Pale{i}", pale_me); y0, z0 = rnd.uniform(-14, 14), rnd.uniform(26, 54); s0 = rnd.uniform(0, P_O.L)
    bake_loc(o, lambda t, s0=s0, y0=y0, z0=z0: (OX - 300 + (s0 + 70 * t) % P_O.L, y0, z0)); windows(o, O_WIN)
# odorizer tank + nozzle above the pipe, drops fall in (rigid), then green beads ride along
ODX = OX - 60
rbox("OdorTank", ODX - 30, ODX + 30, -22, 22, 120, 190, 6, M_STEEL)
tube("OdorLine", [(ODX, 0, 120), (ODX, 0, 68)], 2.0, M_STEEL, seg=12)
DROPS, DT = [], [cue("add") - 0.25 + 0.22 * k for k in range(6)]
dme = sphere_mesh("DropMe", 2.6, 2); dme.materials.append(M_OD)
for k, td in enumerate(DT):
    o = obj_from(f"OdDrop{k}", dme, loc=(ODX + 0.5 * math.sin(k), 0, 66)); DROPS.append(o)
    windows_r(o, [(td, cue("which") - 0.2)])
CATCH = box("OdorCatch", ODX - 14, ODX + 14, -14, 14, 52, 54, M_GLASS)
fx.rigid(DROPS, passive=[CATCH], mass=0.001, friction=0.3, bounce=0.25)
for o, td in zip(DROPS, DT):
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(td)); linearize(o)
    except Exception as e: print("[fx] drop kinematic key skipped", e)
od_me = sphere_mesh("OdMe", 2.6, 2); od_me.materials.append(M_OD)
for i in range(10):
    o = obj_from(f"OdB{i}", od_me); y0, z0 = rnd.uniform(-10, 10), rnd.uniform(30, 50)
    bake_loc(o, lambda t, i=i, y0=y0, z0=z0: (ODX + 20 + 70 * max(0.0, t - cue("add") - 0.2) + 18 * i, y0, z0))
    windows(o, [(cue("add") + 0.3 + 0.12 * i, cue("which") - 0.1)])
ONE = obj_from("OneInABillion", sphere_mesh("OneMe", 5.5, 2), emat("OneGlow", ODC, 12.0)[0])
bake_loc(ONE, lambda t: (OX + 1400 + 70 * (t - cue("which")), 2, 42)); windows(ONE, [(cue("which") - 0.1, cue("by") - 0.1)])
# gas-in-air column: glass tube, fill rises to the 1/5 line (green, smell it), red line at the top (can burn)
GX = OX + 5000
studio("GStudio", GX, ztab=-30.0, w=500)
cyl("GTube", 22, 210, "Z", (GX, 0, 75), M_GLASS, seg=48)
cyl("GBase", 30, 10, "Z", (GX, 0, -25), M_STEEL, seg=48); cyl("GTop", 26, 6, "Z", (GX, 0, 183), M_STEEL, seg=48)
torus("GRed", 24, 1.6, M_LELR, (GX, 0, 170)); torus("GGreen", 24, 1.6, M_LELG, (GX, 0, -20 + 190 * 0.2))
GF = empty("GFillRoot", (GX, 0, -20)); cyl("GFill", 20, 1, "Z", (0, 0, 0.5), M_FILL, parent=GF, seg=48)
bake_scale(GF, lambda t: (1, 1, max(0.05, 190 * 0.2 * ease((t - cue("must")) / (cue("fifth") - cue("must") + 0.2)))))
glow(B_LELG, [(cue("fifth") - 0.1, 1.0), (cue("fifth") + 0.15, 6.0), (cue("level"), 3.0)])
glow(B_LELR, [(cue("burn") - 0.15, 2.0), (cue("burn") + 0.1, 7.0), (cue("that3"), 3.0)])

# ================= (S) a 1930s brick school at dusk at x = SX (no people, no fireball) =================
box("SGround", SX - 2000, SX + 2000, 0, 3000, -6, 0, M_LAWN)
box("SGroundNear", SX - 2000, SX + 2000, -2000, -300, -6, 0, M_LAWN); box("SSoilNear", SX - 2000, SX + 2000, -2000, -300, -300, -6, M_DIRT)
box("SGroundSide", SX - 2000, SX - 420, -300, 0, -6, 0, M_LAWN); box("SGroundSideR", SX + 420, SX + 2000, -300, 0, -6, 0, M_LAWN)
box("SSoilL", SX - 2000, SX - 320, 0, 3000, -300, -6, M_DIRT); box("SSoilR", SX + 320, SX + 2000, 0, 3000, -300, -6, M_DIRT)
box("SSoilB", SX - 320, SX + 320, 340, 3000, -300, -6, M_DIRT); box("SSoilD", SX - 320, SX + 320, 0, 340, -300, -74, M_DIRT)
SC0, SC1 = SX - 320, SX + 320
box("SCrawlBack", SC0, SC1, 330, 340, -70, 0, M_BRICK); box("SCrawlFloor", SC0, SC1, 0, 340, -74, -70, M_DIRT)
box("SFloor", SC0, SC1, 0, 340, 0, 12, M_FLOOR)
box("SFront", SC0, SC1, 0, 14, 12, 380, M_BRICK)
box("SSideL", SC0, SC0 + 14, 0, 340, -70, 380, M_BRICK); box("SSideR", SC1 - 14, SC1, 0, 340, -70, 380, M_BRICK)
box("SFrontBase", SC0, SC1, -2, 14, 0, 12, M_TRIM)
box("SCornice", SC0 - 8, SC1 + 8, -8, 20, 380, 396, M_TRIM); box("SRoof", SC0, SC1, 0, 340, 380, 386, M_ROOF)
box("SEntry", SX - 70, SX + 70, -40, 14, 12, 420, M_BRICK); prism("SPediment", [(SX - 80, 420), (SX + 80, 420), (SX, 470)], -44, 14, M_TRIM)
box("SDoor", SX - 30, SX + 30, -41, -40, 12, 130, M_CAB)
WINS = []
for row, z0 in enumerate((70, 230)):
    for c in range(8):
        x0 = SC0 + 30 + c * 76 if c < 4 else SC0 + 30 + c * 76 + 60
        if x0 + 40 > SC1 - 20: continue
        w_ = box(f"SWin{row}{c}", x0, x0 + 40, -1, 1, z0, z0 + 100, M_WIN); WINS.append(w_)
        box(f"SSill{row}{c}", x0 - 4, x0 + 44, -4, 2, z0 - 6, z0, M_TRIM)
# unscented gas under the floor: pale beads drifting in the crawlspace
for i in range(70):
    o = obj_from(f"SGas{i}", pale_me); x0, y0, z0 = rnd.uniform(SC0 + 20, SC1 - 20), rnd.uniform(20, 320), rnd.uniform(-64, -8); ph = rnd.uniform(0, 6.28)
    bake_loc(o, lambda t, x0=x0, y0=y0, z0=z0, ph=ph: (x0 + 12 * math.sin(0.7 * t + ph), y0, z0 + 3 * math.sin(1.1 * t + ph)))
    windows(o, [(cue("that3") - 0.2, cue("did") - 0.2)])
glowc(B_WIN, [(0.0, 1.2, (1.0, 0.75, 0.40)), (cue("explosion") - 0.1, 1.2, (1.0, 0.75, 0.40)), (cue("explosion") + 0.1, 12.0, (1.0, 0.25, 0.10)),
              (cue("explosion") + 0.8, 3.0, (1.0, 0.20, 0.08)), (cue("caused"), 0.0, (1.0, 0.20, 0.08))])
SRED = point("SRedFlash", (SX, 170, 150), 0.0, RED, radius=120)[1]
light_keys(SRED, [(0.0, 0.0), (cue("explosion") - 0.1, 0.0), (cue("explosion") + 0.1, 4.0e6), (cue("explosion") + 0.9, 6.0e5), (cue("caused"), 0.0)])

# ================= world + lights =================
fx.hdri("sunset", strength=0.5, show_background=False)
M_SKY = new_mat("Sky")[0]
_nt = M_SKY.node_tree; _b = bsdf_of(M_SKY)
_tc = _nt.nodes.new("ShaderNodeTexCoord"); _sep = _nt.nodes.new("ShaderNodeSeparateXYZ"); _nt.links.new(_tc.outputs["Object"], _sep.inputs[0])
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = -100; _mr.inputs[2].default_value = 2500; _nt.links.new(_sep.outputs["Z"], _mr.inputs[0])
_cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.98, 0.80, 0.60, 1); _cr.color_ramp.elements[1].color = (0.30, 0.48, 0.80, 1)
_nt.links.new(_mr.outputs[0], _cr.inputs[0]); _nt.links.new(_cr.outputs[0], _b.inputs["Emission Color"]); _b.inputs["Emission Strength"].default_value = 1.0
_b.inputs["Base Color"].default_value = (0, 0, 0, 1)
box("SkyBackdrop", -3000, 3000, 4900, 5000, -600, 6000, M_SKY)
M_DUSK = new_mat("DuskSky")[0]; _b2 = bsdf_of(M_DUSK); _b2.inputs["Base Color"].default_value = (0, 0, 0, 1)
_b2.inputs["Emission Color"].default_value = (0.22, 0.20, 0.32, 1); _b2.inputs["Emission Strength"].default_value = 1.0
box("DuskBackdrop", SX - 3000, SX + 3000, 3000, 3100, -300, 4000, M_DUSK)
for k_ in range(7):                                              # neighbour houses across the street (far back)
    hx = -1300 + 520 * k_ + random.uniform(-60, 60)
    box(f"NHouse{k_}", hx, hx + 360, 2600, 2900, 0, 260, M_SIDING); prism(f"NRoof{k_}", [(hx - 30, 260), (hx + 390, 260), (hx + 180, 380)], 2580, 2920, M_ROOF)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.0; sun_d.angle = DEG(2.5); sun_d.color = (1.0, 0.90, 0.78)
sun = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun); sun.rotation_euler = (DEG(55), DEG(15), DEG(-30))
area("MainKey", (-820, -420, 40), 300, 1.2e5, (1.0, 0.92, 0.85), (-820, 0, -100))
area("YFill", (300, -900, 300), 900, 6.0e6, (0.85, 0.90, 1.0), (300, 0, -40))
area("KitchenKey", (XS - 60, -200, 260), 200, 2.4e5, (1.0, 0.95, 0.88), (XS, 60, 130))
area("BaseKey", (XF - 60, -250, -120), 220, 2.4e5, (1.0, 0.95, 0.88), (XF, 60, ZB + 60))
area("MeterKey", (-120, -200, 200), 160, 1.4e5, (1.0, 0.95, 0.9), (80, 0, 110))
area("RKey", (RX - 300, -380, 260), 320, 6.0e5, (1.0, 0.95, 0.9), (RX, 0, 80))
area("RFill", (RX + 320, -300, 60), 260, 2.5e5, (0.75, 0.85, 1.0), (RX, 0, 60))
area("RRim", (RX + 60, 320, 260), 240, 1.6e5, (0.6, 0.8, 1.0), (RX, 0, 100))
area("MKey", (MX - 280, -380, 220), 320, 5.5e5, (1.0, 0.95, 0.9), (MX, 0, 20))
area("MFill", (MX + 300, -300, 0), 260, 2.2e5, (0.75, 0.85, 1.0), (MX, 0, 0))
area("OKey", (OX + 200, -400, 300), 500, 7.0e5, (0.9, 0.95, 1.0), (OX + 200, 0, 40))
area("ORim", (OX, 300, 200), 500, 3.0e5, (0.6, 0.8, 1.0), (OX, 0, 40))
area("OKey2", (OX + 1400, -500, 400), 900, 9.0e5, (0.9, 0.95, 1.0), (OX + 1400, 0, 40))
area("GKey", (GX - 200, -300, 220), 260, 2.5e5, (1.0, 0.95, 0.9), (GX, 0, 80))
area("GRim", (GX + 100, 250, 200), 200, 1.2e5, (0.6, 0.8, 1.0), (GX, 0, 80))
area("SCrawl", (SX - 150, -300, 40), 300, 6.0e4, (0.75, 0.80, 1.0), (SX - 120, 150, -40))
area("SMoon", (SX - 500, -900, 900), 900, 9.0e5, (0.55, 0.62, 0.95), (SX, 100, 150))
fx.glare(threshold=1.0, strength=0.35, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
MS = (60, 0, 110)                                                  # meter set centre
SHOTS = [
    (0.0, (-760, -330, 10), (-820, 0, -95), 28),                                         # hook: packed gas racing through the main
    (cue("your2") - 0.36, (-880, -460, 40), (-880, 0, -80), 26),
    (cue("your2") - 0.35, (XS - 30, -150, 230), (XS, 60, 136), 32, "cut"),                # the stove's small blue flames
    (cue("a2") - 0.31, (XS - 20, -125, 215), (XS, 60, 136), 32),
    (cue("a2") - 0.3, (-190, -260, 170), (55, 0, 85), 30, "cut"),                         # the small dome by the meter
    (cue("without") - 0.21, (-90, -150, 120), (45, 0, 72), 34),
    (cue("without") - 0.2, (XS - 40, -160, 240), (XS, 60, 150), 30, "cut"),               # what-if: torches (shake burst)
    (cue("gas3") - 0.31, (XS - 40, -190, 250), (XS, 60, 155), 28),
    (cue("gas3") - 0.3, (-300, -1400, 60), (-250, 0, -60), 24, "cut"),                    # wide: main -> service line -> meter
    (cue("comes") - 0.2, (-120, -1100, 70), (-60, 0, -10), 24),
    (cue("right") - 0.3, (-170, -230, 160), (MS[0], 0, 100), 30, "cut"),                  # meter set: regulator before the meter
    (cue("inside") - 0.31, (-120, -170, 130), (45, 0, 75), 34),
    (cue("inside") - 0.3, (RX + 10, -470, 110), (RX, 0, 80), 28, "cut"),                  # the giant regulator cut in half
    (cue("diaphragm") - 0.2, (RX + 5, -400, 100), (RX - 5, 0, 70), 28),
    (cue("house") - 0.1, (RX - 10, -340, 60), (RX - 10, 0, 45), 30),
    (cue("turn") - 0.25, (XF - 40, -260, ZB + 80), (XF, 40, ZB + 45), 30, "cut"),        # the furnace lights
    (cue("house2") - 0.31, (XF - 30, -240, ZB + 80), (XF, 40, ZB + 45), 30),
    (cue("house2") - 0.3, (RX - 20, -360, 70), (RX - 10, 0, 45), 30, "cut"),               # pressure dips, spring wins, valve opens
    (cue("shut") - 0.31, (RX - 30, -280, 40), (RX - 20, 0, 30), 32),
    (cue("shut") - 0.3, (XS - 20, -140, 220), (XS, 60, 136), 32, "cut"),                  # burners off
    (cue("pressure4") - 0.31, (XS - 10, -130, 215), (XS, 60, 136), 32),
    (cue("pressure4") - 0.3, (RX - 10, -380, 90), (RX - 10, 0, 60), 30, "cut"),            # pressure builds, valve closes
    (cue("if") - 0.31, (RX - 30, -290, 40), (RX - 25, 0, 28), 32),
    (cue("if") - 0.3, (RX + 30, -420, 120), (RX + 30, 0, 90), 28, "cut"),                 # relief: up through the plate, out the vent
    (cue("vents") - 0.31, (RX + 80, -330, 100), (RX + 75, 0, 75), 30),
    (cue("vents") - 0.3, (XR + 5, -150, 40), (XR + 30, 0, 64), 42, "cut"),                 # the real vent: screened hole (shake 0.3)
    (cue("then") - 0.31, (XR + 10, -135, 44), (XR + 32, 0, 63), 44),
    (cue("then") - 0.3, (MX, -560, 40), (MX, 0, 25), 28, "cut"),                           # giant meter: chambers fill and empty
    (cue("every2") - 0.2, (MX - 15, -500, 60), (MX, 0, 35), 28),
    (cue("turns") - 0.2, (MX, -330, 155), (MX, 0, 150), 30),                                # the dials turn
    (cue("and6") - 0.3, (OX - 60, -260, 70), (OX - 40, 0, 40), 30, "cut"),                # clear pipe: gas with no smell
    (cue("utilities") - 0.2, (OX - 70, -280, 110), (ODX, 0, 80), 30),
    (cue("which") - 0.2, (OX + 1400, -260, 60), (OX + 1400, 0, 42), 30, "cut"),           # one green bead among many
    (cue("by") - 0.31, (OX + 1400, -700, 110), (OX + 1400, 0, 42), 24),
    (cue("by") - 0.3, (GX, -420, 90), (GX, 0, 70), 30, "cut"),                             # the column: 1/5 of the burn level
    (cue("that3") - 0.31, (GX - 20, -380, 100), (GX, 0, 80), 30),
    (cue("that3") - 0.3, (SX - 150, -1350, 120), (SX, 100, 170), 26, "cut"),               # 1937: the school at dusk
    (cue("caused") - 0.31, (SX - 60, -1000, 40), (SX, 100, 60), 26),
    (cue("caused") - 0.3, (SX - 200, -460, 90), (SX - 120, 120, -35), 26, "cut"),         # the crawlspace: gas with no smell
    (cue("did") - 0.31, (SX - 160, -400, 70), (SX - 120, 120, -35), 26),
    (cue("did") - 0.3, (250, -1300, 140), (250, 0, 0), 24, "cut"),                         # CTA: the whole path, pull back
    (DUR, (250, -1550, 180), (250, 0, 0), 24),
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
emitter_off(VE)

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
else: fx.bake_rigid(max(1, F(DT[0]) - 3), min(FRAMES, F(cue("which") + 0.5)))
print("[fx] fluid not used: natural gas in closed pipes and a sealed regulator/meter; beads (speed = flow), arrows (= pressure) and the moving diaphragm show it, a liquid sim cannot; vent puff = particles")

# ================= export =================
AP = {"main": (-840, -2, -110), "main2": (-600, -2, -110), "service": (-250, -2, ZS), "riser": (XR, 0, 20), "dome": (XR + 13, 0, 76), "regulator": (XR + 13, 0, 62),
      "meter": (94, -20, 130), "vent": (XR + 34, 0, 62), "stove": (XS, 60, 140), "burner": (XS - 18, 58, 138), "furnace": (XF - 30, 38, ZB + 60),
      "houseline": (160, -2, 100), "r_inlet": R_(-200, 20), "r_outlet": R_(200, 20), "r_valve": (lambda t: R_(-37 + 20 * math.sin(theta(t)), 20)),
      "r_diaphragm": (lambda t: R_(-62, 63 + dz_dia(t) * 0.4)), "r_spring": (lambda t: R_(-15, 130 + dz_dia(t) * 0.5)), "r_vent": R_(128, 50),
      "r_relief": (lambda t: R_(0, 66 + dz_dia(t))), "r_nozzle": R_(NOZ_X - 10, 20), "m_chamber_l": M_(-60, -35), "m_chamber_r": M_(60, -35),
      "m_dials": M_(0, 172, -6), "m_crank": M_(0, 80), "o_odorizer": (ODX, 0, 160), "o_pipe": (OX + 100, 0, 60), "o_one": (lambda t: (OX + 1400 + 70 * (t - cue("which")), 2, 42)),
      "g_red": (GX + 24, 0, 170), "g_green": (GX + 24, 0, 18), "g_fill": (GX, 0, 0), "school": (SX, 0, 300), "crawl": (SX - 120, 150, -40)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "torch": [round(T_TORCH[0], 3), round(T_TORCH[1], 3)], "furnace_on": round(T_FUR + 0.15, 3),
          "burners_off": round(T_SHUT + 0.15, 3), "valve_open": [round(T_WINS, 3), round(T_WIDER + 0.2, 3)], "valve_close": round(T_CLOSES + 0.15, 3),
          "relief": [round(T_RELIEF + 0.1, 3), round(T_HOLE + 0.4, 3)], "meter_strokes": [round(PHI0 + (0.25 + k) / 0.75 / 2, 3) for k in range(int((cue("and6") - PHI0) * 0.75 * 2))],
          "drops": [round(x + 0.12, 3) for x in DT], "flash": round(cue("explosion") + 0.1, 3)}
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
