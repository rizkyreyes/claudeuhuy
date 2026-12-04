# Inside a carbon monoxide alarm (3d-74): "A carbon monoxide alarm doesn't smell the gas."
# Four stations, cut between: (H) a two-storey house cutaway at night (basement furnace + gas water heater with flues, a generator
# in the yard, a car in the attached garage, an upstairs bedroom and a hallway CO alarm; pink CO haze = the invisible gas);
# (D) a blood vessel macro (red cells carrying cyan O2, CO pairs docking in their place); (B) the alarm opened on a studio table
# (cover lifts, screws fall = rigid, PCB with sensor can, horn, chip, LED; a closed copy flips to show the date label);
# (C) a giant half-cut electrochemical cell: capillary hole, porous membrane, working electrode, acid electrolyte, counter electrode,
# external wire + measuring chip; CO + H2O -> CO2 + H+ + e-; e- through the wire; O2 + H+ + e- -> water.
# Illustrative, 1 unit = 1 cm (cell and blood not to scale). Generic alarm, no brand, no text, no people.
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
# ================= co-alarm-3d: house cutaway, blood macro, opened alarm, electrochemical cell =================
# =====================================================================================================
BX, CX, DX = 6000.0, 12000.0, -6000.0          # stations: alarm table, cell macro, blood vessel (house at the origin)
B2 = Vector((BX + 40.0, 30.0, 0.0))            # closed alarm copy on the table (flips to show its back)
CO_RGB = (1.0, 0.36, 0.46)                     # the "invisible" gas, shown as a pink haze / CO pairs
ELEC = (1.0, 0.82, 0.22)                       # electrons
AL = Vector((80.0, 888.0, 470.0))              # hallway alarm on the upstairs back wall (faces -y)
T_OPEN = cue("the5")                           # cover lifts ("Inside the alarm")
T_REL = T_OPEN + 0.75                          # screws released (rigid)
T_REACT = cue("reacts")
T_FLIP = cue("every") - 0.05

# ================= materials =================
M_SOIL = concrete_mat("Soil", (0.30, 0.22, 0.15), 0.03)[0]
M_SOILCUT = mat("SoilCut", (0.40, 0.29, 0.19), rough=0.95, noise=0.4)[0]
M_GRASS = mat("Grass", (0.14, 0.28, 0.09), rough=0.85)[0]
M_BLADE = mat("GrassBlade", (0.20, 0.38, 0.12), rough=0.7)[0]
M_STONE = mat("Stone", (0.45, 0.44, 0.42), rough=0.8)[0]
M_WALL = mat("Wall", (0.86, 0.84, 0.80), rough=0.8)[0]
M_WALL2 = mat("WallBlue", (0.52, 0.62, 0.72), rough=0.8)[0]
M_FLOOR = mat("WoodFloor", (0.52, 0.36, 0.22), rough=0.45, noise=0.8)[0]
M_CONC = concrete_mat("BasementFloor", (0.50, 0.50, 0.48), 0.05)[0]
M_ROOF = mat("Roof", (0.24, 0.21, 0.21), rough=0.8)[0]
M_FLUE, B_FLUE = mat("Flue", (0.62, 0.64, 0.66), rough=0.35, metallic=0.9, emit_rgb=CO_RGB)
M_FURN, B_FURN = mat("Furnace", (0.55, 0.57, 0.60), rough=0.4, metallic=0.6, emit_rgb=CO_RGB)
M_WH, B_WH = mat("WaterHeater", (0.85, 0.86, 0.86), rough=0.35, emit_rgb=CO_RGB)
M_GEN, B_GEN = mat("Generator", (0.26, 0.33, 0.29), rough=0.5, metallic=0.3, emit_rgb=CO_RGB)
M_CAR, B_CAR = mat("CarPaint", (0.12, 0.25, 0.45), rough=0.25, metallic=0.6, emit_rgb=CO_RGB)
M_CARGL = mat("CarGlass", (0.04, 0.05, 0.06), rough=0.05, metallic=0.2)[0]
M_TAIL = emit_mat("TailLight", (1.0, 0.08, 0.05), 3.0)[0]
M_TIRE = mat("Tire", (0.03, 0.03, 0.03), rough=0.8)[0]
M_FLAME, B_FLAME = emit_mat("BurnerFlame", (0.3, 0.55, 1.0), 4.0)
M_BEDW = mat("BedFrame", (0.40, 0.27, 0.18), rough=0.6)[0]
M_SHEET = fluffy_mat("Sheet", (0.92, 0.92, 0.95))[0]
M_BLANKET = fluffy_mat("Blanket", (0.30, 0.42, 0.62))[0]
M_COUCH = fluffy_mat("Couch", (0.55, 0.45, 0.35))[0]
M_DOOR = mat("DoorWood", (0.62, 0.48, 0.32), rough=0.5)[0]
M_LAMP, B_LAMP = emit_mat("LampShade", (1.0, 0.78, 0.48), 3.0)
M_WIN, B_WIN = emit_mat("WindowGlow", (1.0, 0.80, 0.52), 0.8)
M_PLASTIC, B_PLASTIC = mat("AlarmPlastic", (0.93, 0.93, 0.92), rough=0.35, emit_rgb=CO_RGB)
M_VENT = mat("AlarmVent", (0.10, 0.10, 0.11), rough=0.5)[0]
M_LED, B_LED = emit_mat("AlarmLED", (0.1, 1.0, 0.3), 2.0)
M_PCB = mat("PCB", (0.05, 0.30, 0.16), rough=0.45)[0]
M_CAN, B_CAN = mat("SensorCan", (0.80, 0.81, 0.83), rough=0.2, metallic=1.0, emit_rgb=CYAN)
M_CHIP, B_CHIP = mat("Chip", (0.04, 0.04, 0.05), rough=0.3, emit_rgb=CYAN)
M_PIN = mat("Pins", (0.85, 0.68, 0.30), rough=0.25, metallic=1.0)[0]
M_BRASS, B_BRASS = mat("HornBrass", (0.80, 0.62, 0.32), rough=0.25, metallic=1.0, emit_rgb=RED)
M_CERAMIC = mat("HornCeramic", (0.90, 0.90, 0.88), rough=0.5)[0]
M_BATT = mat("Battery", (0.15, 0.15, 0.17), rough=0.35, metallic=0.4)[0]
M_BATTC = mat("BatteryCap", (0.75, 0.76, 0.78), rough=0.2, metallic=1.0)[0]
M_SCREW = mat("Screw", (0.70, 0.71, 0.73), rough=0.25, metallic=1.0)[0]
M_TABLE = mat("TableTop", (0.10, 0.10, 0.11), rough=0.35)[0]
M_BACK = mat("Backdrop", (0.04, 0.05, 0.07), rough=0.9)[0]
M_LABEL, B_LABEL = mat("DateLabel", (0.97, 0.97, 0.95), rough=0.6, emit_rgb=GOLD)
M_LBAR = mat("LabelLines", (0.30, 0.30, 0.32), rough=0.6)[0]
M_DATEBAR, B_DATEBAR = mat("LabelDate", (0.30, 0.30, 0.32), rough=0.6, emit_rgb=GOLD)
# cell
M_HOUS = mat("CellHousing", (0.30, 0.33, 0.37), rough=0.35)[0]
M_HOUSSEC = mat("CellHousingCut", (0.98, 0.96, 0.90), rough=0.6, emit_rgb=WHITE)[0]
M_MEMB, B_MEMB = mat("Membrane", (0.97, 0.97, 0.97), rough=0.9, noise=2.5, emit_rgb=CYAN)
M_WE, B_WE = mat("WorkingElectrode", (0.22, 0.22, 0.24), rough=0.3, metallic=0.8, noise=3.0, emit_rgb=ELEC)
M_CE, B_CE = mat("CounterElectrode", (0.22, 0.22, 0.24), rough=0.3, metallic=0.8, noise=3.0, emit_rgb=ELEC)
M_ELY, B_ELY, V_ELY = water_sec("Electrolyte", glow_rgb=(1.0, 0.70, 0.25), vol_rgb=(0.85, 0.55, 0.15), dens=0.03)
M_ELYSEC = mat("ElectrolyteCut", (1.0, 0.72, 0.30), rough=0.1, emit_rgb=(1.0, 0.66, 0.22))[0]
bsdf_of(M_ELYSEC).inputs["Emission Strength"].default_value = 0.35
M_WIRE, B_WIRE = mat("Wire", (0.80, 0.42, 0.18), rough=0.3, metallic=1.0, emit_rgb=ELEC)
M_C = mat("AtomC", (0.10, 0.10, 0.11), rough=0.3)[0]
M_O = mat("AtomO", (0.95, 0.18, 0.15), rough=0.3, emit_rgb=RED)[0]
M_H = mat("AtomH", (0.96, 0.96, 0.98), rough=0.3)[0]
M_O2, B_O2 = mat("AtomO2", (0.20, 0.80, 1.0), rough=0.3, emit_rgb=CYAN); B_O2.inputs["Emission Strength"].default_value = 0.6
M_EL, B_EL = emit_mat("Electron", ELEC, 6.0)
M_HP, B_HP = emit_mat("Proton", (1.0, 0.86, 0.90), 2.5)
# blood
M_RBC, B_RBC = mat("RedCell", (0.62, 0.05, 0.06), rough=0.35, emit_rgb=(1.0, 0.2, 0.2))
try: B_RBC.inputs["Subsurface Weight"].default_value = 0.4; B_RBC.inputs["Subsurface Radius"].default_value = (1.0, 0.2, 0.1)
except Exception: pass
M_VES, B_VES = mat("VesselWall", (0.55, 0.12, 0.14), rough=0.5, noise=0.3, emit_rgb=(1.0, 0.3, 0.3))
M_VESSEC = mat("VesselCut", (0.85, 0.45, 0.45), rough=0.6)[0]
M_PLASMA = emit_mat("PlasmaBack", (0.30, 0.03, 0.04), 0.6)[0]
M_HAZE, EM_HAZE, MX_HAZE = ghost_mat("COHaze", CO_RGB, alpha=0.0)
M_CLEAR = ghost_mat("Clear", (0, 0, 0), alpha=0.0)[0]
M_EXH = mat("Exhaust", (0.80, 0.55, 0.60), rough=0.9, emit_rgb=CO_RGB)[0]
bsdf_of(M_EXH).inputs["Emission Strength"].default_value = 0.6

# ================= (H) house cutaway =================
HW, HD = 500.0, 900.0
box("SoilL", -1500, -HW - 10, 0, 1500, -420, 0, M_SOIL).data.materials.append(M_SOILCUT)
box("SoilR", HW + 10, 1500, 0, 1500, -420, 0, M_SOIL)
box("SoilBack", -HW - 10, HW + 10, HD + 10, 1500, -420, 0, M_SOIL)
box("SoilBottom", -HW - 10, HW + 10, 0, HD + 10, -420, -270, M_SOIL)
for nm, x0, x1 in (("SoilCutL", -1500, -HW - 10), ("SoilCutR", HW + 10, 1500), ("SoilCutB", -HW - 10, HW + 10)):
    box(nm, x0, x1, -1.5, 0, -420 if nm != "SoilCutB" else -420, 0 if nm != "SoilCutB" else -270, M_SOILCUT)
YARD = box("Yard", -1500, -HW - 10, 0, 1500, 0, 1.0, M_GRASS)
box("YardBack", -HW - 10, 1100, HD + 10, 1500, 0, 1.0, M_GRASS)
box("YardR", 1010, 1500, 0, 1500, 0, 1.0, M_GRASS)
# slabs, walls
box("BasementFloor", -HW, HW, 0, HD, -270, -260, M_CONC)
box("GroundSlab", -HW - 10, HW + 10, 0, HD + 10, -12, 0, M_FLOOR)
box("UpperSlab", -HW - 10, HW + 10, 0, HD + 10, 270, 282, M_FLOOR)
box("AtticSlab", -HW - 10, HW + 10, 0, HD + 10, 548, 556, M_WALL)
box("BackWall", -HW - 10, HW + 10, HD - 10, HD + 10, -270, 548, M_WALL)
box("SideWallL", -HW - 10, -HW + 10, 0, HD, -270, 548, M_WALL)
box("SideWallR", HW - 10, HW + 10, 0, HD, -270, 548, M_WALL)
box("BedroomBackPaint", -HW + 10, -60, HD - 11, HD - 10, 282, 548, M_WALL2)
# upstairs partition (bedroom | hallway) along y at x = -55 with a door opening near the back
box("PartitionFront", -60, -50, 0, 560, 282, 548, M_WALL)
box("PartitionBack", -60, -50, 680, HD - 10, 282, 548, M_WALL)
box("PartitionHeader", -60, -50, 560, 680, 495, 548, M_WALL)
DOOR = box("BedroomDoor", -58, -52, 0, 112, 0, 210, M_DOOR); DOOR.location = (0, 562, 284); DOOR.rotation_euler = (0, 0, math.radians(-35))
# roof: two sloped slabs + gable fill
RH = 270.0
prism("RoofL", [(-HW - 60, 548), (0, 548 + RH + 30), (0, 548 + RH + 50), (-HW - 60, 568)], -30, HD + 30, M_ROOF)
prism("RoofR", [(HW + 60, 548), (HW + 60, 568), (0, 548 + RH + 50), (0, 548 + RH + 30)], -30, HD + 30, M_ROOF)
prism("Gable", [(-HW + 10, 556), (HW - 10, 556), (0, 548 + RH + 20)], HD - 10, HD + 10, M_WALL)
# windows (warm glow) on the back wall
for nm, x, z in (("WinUpL", -300, 380), ("WinUpR", 300, 380), ("WinDnL", -300, 110), ("WinDnR", 250, 110)):
    box(nm, x - 55, x + 55, HD - 12, HD - 9, z - 50, z + 50, M_WIN)
# bedroom: bed, nightstand + lamp (no person)
box("BedFrame", -440, -170, 520, 880, 282, 320, M_BEDW)
box("Headboard", -440, -170, 868, 886, 282, 400, M_BEDW)
rbox("Mattress", -436, -174, 525, 866, 320, 345, 5, M_SHEET)
rbox("Pillow", -420, -190, 800, 856, 345, 360, 6, M_SHEET)
rbox("Blanket", -440, -170, 520, 780, 340, 352, 5, M_BLANKET)
box("Nightstand", -160, -100, 820, 880, 282, 340, M_BEDW)
cyl("LampBase", 5, 30, "Z", (-130, 850, 355), M_BEDW)
LAMP = cyl("LampShade", 14, 20, "Z", (-130, 850, 378), M_LAMP)
glow(B_LAMP, [(0, 0.0), (cue("that2"), 0.0), (cue("that2") + 0.01, 1.6), (DUR, 1.6)])
# ground floor: couch + table
rbox("Couch", -420, -140, 730, 860, 0, 70, 12, M_COUCH); rbox("CouchBack", -420, -140, 840, 880, 0, 110, 10, M_COUCH)
box("CoffeeTable", -350, -210, 560, 660, 0, 40, M_BEDW)
# basement: furnace (blue burner window), gas water heater, flues joining to one flue up through the roof
FURN = rbox("Furnace", 160, 320, 620, 800, -260, -80, 4, M_FURN)
box("BurnerWindow", 200, 280, 618, 621, -230, -200, M_FLAME)
WH = cyl("WaterHeater", 32, 170, "Z", (400, 760, -175), M_WH, seg=40)
cyl("WHTop", 33, 4, "Z", (400, 760, -88), M_FLUE, seg=40)
FX_ = 240.0
FLUE_TOP = 548 + RH * (1 - FX_ / (HW + 60)) + 110
tube("FurnaceFlue", [(FX_, 710, -80), (FX_, 710, FLUE_TOP)], 9, M_FLUE, seg=16)
tube("HeaterFlue", [(400, 760, -86), (400, 760, -40), (300, 735, -20), (FX_ + 6, 712, -10)], 6, M_FLUE, seg=14)
cyl("FlueCap", 14, 8, "Z", (FX_, 710, FLUE_TOP + 4), M_FLUE)
# attached garage (right) with a car; generator in the left yard
box("GarageSlab", HW + 10, 1010, 0, HD, -10, 0, M_CONC)
box("GarageBack", HW + 10, 1010, HD - 10, HD + 10, 0, 300, M_WALL)
box("GarageSide", 990, 1010, 0, HD, 0, 300, M_WALL)
prism("GarageRoof", [(HW, 300), (1030, 300), (1030, 318), (HW, 340)], -30, HD + 30, M_ROOF)
CAR = []
CAR.append(rbox("CarBody", 655, 845, 230, 700, 28, 105, 14, M_CAR))
CAR.append(rbox("CarCabin", 668, 832, 300, 560, 100, 152, 18, M_CARGL))
for i, (x, y) in enumerate(((655, 320), (845, 320), (655, 610), (845, 610))):
    CAR.append(cyl(f"Wheel{i}", 32, 22, "X", (x, y, 32), M_TIRE, seg=28))
cyl("Tailpipe", 3.5, 20, "Y", (790, 222, 30), M_FLUE, seg=12)
for sx in (-1, 1): box(f"TailLight{sx}", 750 + sx * 82 - 14, 750 + sx * 82 + 14, 227, 231, 78, 96, M_TAIL)
box("RearBumper", 660, 840, 226, 232, 32, 46, M_TIRE)
box("Plate", 728, 772, 225, 229, 52, 68, M_PLASTIC)
GEN = rbox("Generator", -860, -740, 340, 440, 1, 72, 5, M_GEN)
box("GenFrame", -866, -734, 334, 446, 70, 76, M_FLUE)
cyl("GenMuffler", 5, 26, "Y", (-760, 455, 50), M_FLUE, seg=12)
# exhaust puffs (particles): flue top, heater, generator, tailpipe; CO wisps drifting in the hallway (hook)
SMOOTH = obj_from("PuffSphere", sphere_mesh("PuffSphereM", 1.0, 3), M_EXH, (0, 0, -5000))
def smooth_pm(pm):
    try: pm.particle_system.settings.instance_object = SMOOTH
    except Exception as e: print("smooth particle skipped", e)
def emitter(name, c, s):
    return box(name, c[0] - s, c[0] + s, c[1] - s, c[1] + s, c[2] - s, c[2] + s, M_CLEAR)
EMITTERS = []
for nm, c, t0, n in (("ExhFlue", (FX_, 710, FLUE_TOP + 10), cue("furnace"), 220), ("ExhHeater", (400, 760, -80), cue("water"), 120),
                     ("ExhGen", (-760, 470, 50), cue("generator"), 220), ("ExhCar", (790, 206, 30), cue("car"), 260)):
    e_ = emitter(nm, c, 4.0); pm = fx.particles(e_, "dust", F(t0 - 0.1), F(t0 + 2.5), count=n)
    particle_mat(pm, M_EXH, 5.0, 40.0, 70, -0.05); smooth_pm(pm); EMITTERS.append(e_)
WISP = box("WispEmitter", -40, 220, 700, 860, 420, 520, M_CLEAR)
pm_w = fx.particles(WISP, "dust", -60, F(cue("it") + 0.2), count=900); particle_mat(pm_w, M_EXH, 1.3, 4.0, 120, -0.02); smooth_pm(pm_w)
EMITTERS.append(WISP)
# CO haze (invisible gas made visible): upstairs + basement boxes, keyed
HAZE = [box("HazeUp", -HW + 12, HW - 12, 2, HD - 12, 283, 546, M_HAZE), box("HazeBase", -HW + 12, HW - 12, 2, HD - 12, -259, -2, M_HAZE)]
ghost_keys(EM_HAZE, MX_HAZE, [(0, 0.0, CO_RGB), (cue("that2"), 0.0, CO_RGB), (cue("kill") - 0.2, 0.0, CO_RGB),
                              (cue("sleep") + 0.3, 0.08, CO_RGB), (cue("it4") - 0.05, 0.08, CO_RGB), (cue("it4") + 0.05, 0.025, CO_RGB), (cue("when") - 0.1, 0.025, CO_RGB),
                              (cue("is2") - 0.05, 0.0, CO_RGB), (DUR, 0.0, CO_RGB)])
for b_, t0 in ((B_FURN, cue("furnace")), (B_WH, cue("water")), (B_GEN, cue("generator")), (B_CAR, cue("car"))):
    glow(b_, pulse(t0 - 0.05, 0.5, hold=0.6, down=0.4))
glow(B_FLUE, pulse(cue("furnace") - 0.05, 0.4, hold=1.2, down=0.5))
# scatter: grass blades + stones in the yard
BLADE = obj_from("GrassBladeMesh", sphere_mesh("BladeSph", 1.0, 1), M_BLADE); BLADE.scale = (0.5, 0.25, 7.0); BLADE.location = (0, 0, -3000)
fx.scatter(YARD, BLADE, density=0.004, scale_min=0.6, scale_max=1.4, seed=3)
STONE = obj_from("StoneMesh", sphere_mesh("StoneSph", 6.0, 1), M_STONE); STONE.scale = (1.0, 0.8, 0.45); STONE.location = (0, 0, -3100)
fx.scatter(box("StoneBed", -1100, -HW - 30, 100, 700, 0.5, 1.2, M_GRASS), STONE, density=0.00025, scale_min=0.6, scale_max=1.8, seed=9)

# ---------- generic CO alarm (closed): puck on a wall ----------
AL_PROF = [(0.0, 0.0), (6.3, 0.0), (6.5, 0.3), (6.5, 1.7), (6.1, 2.8), (5.0, 3.6), (3.4, 3.9), (0.0, 3.95)]
def vent_ring(name, r, z0, z1, n, m_):
    bm = bmesh.new()
    for k in range(n):
        vs = add_box(bm, -0.18, 0.18, -0.6, 0.6, z0, z1)
        a = 2 * math.pi * k / n
        bmesh.ops.translate(bm, verts=vs, vec=(r, 0, 0)); bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, "Z"))
    return mesh_obj(name, bm, m_)
def closed_alarm(name):
    root = empty(name)
    body = revolve(name + "Body", AL_PROF, M_PLASTIC, seg=64, closed=False); par(body, root)
    par(vent_ring(name + "Vents", 6.3, 1.9, 2.5, 28, M_VENT), root)
    par(cyl(name + "Button", 1.3, 0.4, "Z", (0, 0, 3.98), M_PLASTIC, seg=24), root)
    led = obj_from(name + "LED", sphere_mesh(name + "LEDm", 0.35, 2), M_LED, (0, -2.4, 3.85)); par(led, root)
    return root
HA = closed_alarm("HallAlarm"); HA.location = AL; HA.rotation_euler = (math.radians(90), 0, 0)
cyl("HallAlarmPlate", 6.8, 0.4, "Y", (AL.x, AL.y + 0.2, AL.z), M_PLASTIC, seg=40)

# ================= (D) blood vessel =================
VR, VL = 70.0, 1400.0
VES, _ = tube("Vessel", [(DX - VL / 2, 0, 0), (DX + VL / 2, 0, 0)], VR, M_VES, seg=48, half=True)
solidify(VES, 6.0)
VES.data.materials.append(M_VESSEC)
box("PlasmaBack", DX - 1400, DX + 1400, 400, 410, -900, 900, M_PLASMA)
RBC_PROF = [(0.0, -2.0), (4.0, -2.6), (8.5, -3.6), (12.0, -3.2), (13.6, -1.6), (14.0, 0.0), (13.6, 1.6), (12.0, 3.2), (8.5, 3.6), (4.0, 2.6), (0.0, 2.0)]
RBC_ME = revolve("RBCproto", RBC_PROF, M_RBC, seg=48, closed=False).data
bpy.data.objects.remove(bpy.data.objects["RBCproto"])
C_ME, O_ME, H_ME = sphere_mesh("AtomCm", 2.4, 2), sphere_mesh("AtomOm", 2.1, 2), sphere_mesh("AtomHm", 1.3, 2)
O2_ME = sphere_mesh("AtomO2m", 2.1, 2)
for me_, m_ in ((C_ME, M_C), (O_ME, M_O), (H_ME, M_H), (O2_ME, M_O2)): me_.materials.append(m_)
def molecule(name, atoms, sc=1.0):
    """atoms: [(mesh, (x, y, z))] in local units -> empty with child spheres."""
    root = empty(name)
    for i, (me_, p) in enumerate(atoms):
        a = obj_from(f"{name}_{i}", me_); par(a, root); a.location = p
    root.scale = (sc, sc, sc); return root
CO_ATOMS = [(C_ME, (-1.4, 0, 0)), (O_ME, (1.5, 0, 0))]
O2_ATOMS = [(O2_ME, (-1.4, 0, 0)), (O2_ME, (1.4, 0, 0))]
T_GRAB = cue("grabs")
random.seed(7)
NRBC = 40
V_SPD = 55.0
RBC = []
def rbc_pos(i, t):
    ph = (i * VL / NRBC + V_SPD * t + 37.0 * (i % 3)) % VL
    return Vector((DX - VL / 2 + ph, 22.0 * math.sin(i * 1.7) + 10.0, 30.0 * math.cos(i * 2.3)))
for i in range(NRBC):
    o = obj_from(f"RBC{i}", RBC_ME); RBC.append(o)
    bake_loc(o, lambda t, i=i: tuple(rbc_pos(i, t)))
    if i == 4: bake_rot(o, lambda t: (1.57 + 0.12 * math.sin(0.5 * t), 0.12 * math.cos(0.4 * t), 0.12 * math.sin(0.3 * t)))
    else: bake_rot(o, lambda t, i=i: (1.2 * math.sin(0.4 * t + i), 0.9 + 0.3 * math.cos(0.3 * t + i * 0.7), 0.2 * t + i))
    for k in range(4):
        a = 2 * math.pi * (k + 0.3 * (i % 2)) / 4
        off = Vector((8.5 * math.cos(a), 8.5 * math.sin(a), 4.6))
        o2 = molecule(f"O2_{i}_{k}", O2_ATOMS, 1.0); par(o2, o)
        t_off = T_GRAB + 0.05 + 0.12 * ((i + k) % 6)
        keep = (k == 0 and i % 3 == 0)
        def o2_loc(t, off=off, t_off=t_off, keep=keep):
            if keep or t < t_off: return tuple(off)
            u = min(1.0, (t - t_off) / 0.9); return tuple(off + Vector((0, 0, 14.0 * ease(u))))
        bake_loc(o2, o2_loc)
        windows(o2, [(0, T_GRAB + 1.6 if not keep else DUR)])
        if not keep:
            co = molecule(f"COb_{i}_{k}", CO_ATOMS, 1.0); par(co, o)
            t_in = T_GRAB - 0.15 + 0.12 * ((i + k) % 6)
            def co_loc(t, off=off, t_in=t_in):
                u = ease((t - t_in) / 0.5); return tuple(off + Vector((0, 0, 22.0 * (1 - u))))
            bake_loc(co, co_loc); windows(co, [(t_in, DUR)])
HERO_I = 4
def hero_cell(t): return tuple(rbc_pos(HERO_I, t))
glow(B_RBC, [(0, 0.05), (cue("the3") - 0.05, 0.05), (cue("the3") + 0.2, 0.35), (cue("oxygen") + 0.5, 0.05), (DUR, 0.05)])
glow(B_VES, [(0, 0.15), (cue("less") - 0.05, 0.15), (cue("brain") + 0.4, 0.02), (DUR, 0.02)])

# ================= (B) studio table: the opened alarm =================
box("Table", BX - 300, BX + 300, -200, 200, -4, 0, M_TABLE)
box("TableBack", BX - 400, BX + 400, 200, 204, -200, 300, M_BACK)
BASE_PROF = rrect(0.0, 6.5, 0.0, 1.0, rad=0.3)
ABASE = revolve("AlarmBase", BASE_PROF, M_PLASTIC, seg=64); ABASE.location = (BX, 0, 0)
COV_PROF = [(6.5, 1.0), (6.5, 1.7), (6.1, 2.8), (5.0, 3.6), (3.4, 3.9), (0.0, 3.95), (0.0, 3.65), (3.3, 3.6), (4.8, 3.3), (5.8, 2.6), (6.2, 1.6), (6.2, 1.0)]
COVER = empty("AlarmCover")
par(revolve("AlarmCoverShell", COV_PROF, M_PLASTIC, seg=64), COVER)
par(vent_ring("AlarmCoverVents", 6.32, 1.9, 2.5, 28, M_VENT), COVER)
par(cyl("AlarmCoverButton", 1.3, 0.4, "Z", (0, 0, 3.98), M_PLASTIC, seg=24), COVER)
def cover_lift(t):
    u = ease((t - T_OPEN) / 0.8); return u
bake_loc(COVER, lambda t: (BX - 15.0 * cover_lift(t), 12.0 * cover_lift(t), 8.0 * cover_lift(t)))
bake_rot(COVER, lambda t: (math.radians(-28) * cover_lift(t), math.radians(-38) * cover_lift(t), 0))
PCB = cyl("PCB", 6.0, 0.2, "Z", (BX, 0, 1.1), M_PCB, seg=48)
CANP = Vector((BX + 1.8, -1.6, 1.2))
cyl("SensorCan", 1.15, 1.6, "Z", (CANP.x, CANP.y, CANP.z + 0.8), M_CAN, seg=32)
cyl("SensorCanTop", 0.9, 0.06, "Z", (CANP.x, CANP.y, CANP.z + 1.63), M_CHIP, seg=32)
cyl("SensorHole", 0.12, 0.08, "Z", (CANP.x, CANP.y, CANP.z + 1.67), M_VENT, seg=12)
HORNP = Vector((BX - 2.6, -0.4, 1.2))
HORN = cyl("HornBrass", 2.1, 0.12, "Z", (HORNP.x, HORNP.y, HORNP.z + 0.06), M_BRASS, seg=40)
cyl("HornCeramic", 1.45, 0.1, "Z", (HORNP.x, HORNP.y, HORNP.z + 0.16), M_CERAMIC, seg=40)
CHIPP = Vector((BX + 2.6, 2.0, 1.2))
box("Chip", CHIPP.x - 0.7, CHIPP.x + 0.7, CHIPP.y - 0.7, CHIPP.y + 0.7, 1.2, 1.42, M_CHIP)
for k in range(5):
    for sx in (-1, 1):
        box(f"ChipPin{k}{sx}", CHIPP.x + sx * 0.72, CHIPP.x + sx * 0.9, CHIPP.y - 0.55 + 0.27 * k, CHIPP.y - 0.43 + 0.27 * k, 1.2, 1.28, M_PIN)
for j, y in enumerate((3.6, 4.9)):
    cyl(f"Battery{j}", 0.65, 4.6, "X", (BX - 1.0, y - 0.6, 1.95), M_BATT, seg=24)
    cyl(f"BatteryCap{j}", 0.3, 0.2, "X", (BX + 1.4, y - 0.6, 1.95), M_BATTC, seg=16)
ALED = obj_from("AlarmLEDOpen", sphere_mesh("AlarmLEDm", 0.3, 2), M_LED, (BX, -4.6, 1.45))
glowc(B_LED, [(0, 2.0, (0.1, 1.0, 0.3)), (cue("horn") - 0.05, 2.0, (0.1, 1.0, 0.3)), (cue("horn"), 6.0, (1.0, 0.1, 0.06)),
              (cue("the11") - 0.05, 6.0, (1.0, 0.1, 0.06)), (cue("the11"), 2.0, (0.1, 1.0, 0.3)), (DUR, 2.0, (0.1, 1.0, 0.3))])
glow(B_CAN, pulse(cue("small") - 0.05, 1.2, hold=1.0, down=0.5))
glow(B_CHIP, [(0, 0.0), (cue("chip") - 0.05, 0.0), (cue("chip") + 0.15, 1.0), (cue("climbs"), 1.0), (cue("high"), 2.5), (cue("the11"), 0.0)])
glow(B_BRASS, [(0, 0.0)] + [(cue("horn") + 0.12 * k, 1.2 if k % 2 == 0 else 0.2) for k in range(10)] + [(cue("the11"), 0.0)])
# horn sound rings (ghost toruses expanding)
RINGS = []
for k in range(3):
    m_r, em_r, mx_r = ghost_mat(f"RingMat{k}", RED, alpha=0.0)
    rg = torus(f"HornRing{k}", 1.0, 0.04, m_r, (HORNP.x, HORNP.y, HORNP.z + 0.4), segU=64, segV=8)
    t0 = cue("horn") + 0.33 * k
    bake_scale(rg, lambda t, t0=t0: (max(0.5, 2.0 + 18.0 * lin((t - t0) / 0.9)),) * 2 + (max(0.5, 2.0 + 18.0 * lin((t - t0) / 0.9)),))
    ghost_keys(em_r, mx_r, [(0, 0.0, RED), (t0, 0.0, RED), (t0 + 0.05, 0.8, RED), (t0 + 0.9, 0.0, RED)])
    windows(rg, [(t0, cue("the11"))]); RINGS.append(rg)
# screws (rigid): ride up with the cover, released, fall onto the table and the PCB
SCREWS = []
for k, a in enumerate((90, 210, 330)):
    a = math.radians(a); x, y = 5.0 * math.cos(a), 5.0 * math.sin(a)
    sc_ = cyl(f"Screw{k}", 0.22, 1.1, "Z", (0, 0, 0), M_SCREW, seg=12)
    hd = cyl(f"ScrewHead{k}", 0.42, 0.18, "Z", (0, 0, 0.6), M_SCREW, seg=16)
    bm = bmesh.new(); bm.from_mesh(sc_.data); bm.from_mesh(hd.data); bm.to_mesh(sc_.data); bm.free(); bpy.data.objects.remove(hd)
    sc_.location = (BX + x, y, 1.6)
    SCREWS.append(sc_)
TCOL = box("TableCollider", BX - 300, BX + 300, -200, 200, -1, 0, None); TCOL.hide_render = True; TCOL.display_type = "WIRE"
BCOL = cyl("BaseCollider", 6.5, 1.2, "Z", (BX, 0, 0.6), None, seg=32); BCOL.hide_render = True; BCOL.display_type = "WIRE"
fx.rigid(SCREWS, passive=[TCOL, BCOL], mass=0.02, friction=0.5, bounce=0.35)
T_RIG0 = T_REL
for k, sc_ in enumerate(SCREWS):
    p0 = Vector(sc_.location)
    try:
        sc_.rigid_body.kinematic = True
        for t in (0.0, T_OPEN, T_OPEN + 0.4, T_REL):
            u = ease((t - T_OPEN) / 0.7)
            sc_.location = p0 + Vector((-3.0 * u * (k - 1), -2.0 * u, 5.5 * u)); sc_.rotation_euler = (0.6 * u * (k + 1), 0.4 * u, 0)
            sc_.keyframe_insert("location", frame=F(t)); sc_.keyframe_insert("rotation_euler", frame=F(t))
            sc_.rigid_body.keyframe_insert("kinematic", frame=F(t))
        sc_.rigid_body.kinematic = False; sc_.rigid_body.keyframe_insert("kinematic", frame=F(T_REL) + 1)
    except Exception as e: print("kinematic keys skipped", e)
try: scene.rigidbody_world.substeps_per_frame = 40; scene.rigidbody_world.solver_iterations = 20
except Exception: pass
# closed copy: flips to show the back with the date label
FLIP = closed_alarm("FlipAlarm"); FLIP.location = B2
BACKP = cyl("FlipBackPlate", 6.3, 0.1, "Z", (0, 0, -0.05), M_PLASTIC, seg=48); par(BACKP, FLIP)
LBL = box("DateLabel", -3.2, 3.2, -2.0, 2.0, -0.16, -0.1, M_LABEL); par(LBL, FLIP)
for k in range(3):
    par(box(f"LabelLine{k}", -2.6, 2.6 - 1.4 * (k == 2), 1.2 - 0.55 * k, 1.45 - 0.55 * k, -0.19, -0.15, M_LBAR), FLIP)
DATEBAR = box("LabelDateLine", -2.6, 1.0, -1.35, -0.95, -0.19, -0.15, M_DATEBAR); par(DATEBAR, FLIP)
def flip_rot(t):
    u = ease((t - T_FLIP) / 0.9); return (math.pi * u, 0, math.radians(10) * u)
def flip_loc(t):
    u = ease((t - T_FLIP) / 0.9); return tuple(B2 + Vector((0, 0, 4.0 * math.sin(math.pi * u) + 3.95 * u)))
bake_rot(FLIP, flip_rot); bake_loc(FLIP, flip_loc)
glow(B_DATEBAR, pulse(cue("date") - 0.05, 2.0, hold=1.2, down=0.5) + pulse(cue("check") - 0.05, 2.0, hold=0.8, down=0.4))
glow(B_LABEL, pulse(cue("endoflife") - 0.05, 0.3, hold=1.0, down=0.4))

# ================= (C) the electrochemical cell, giant, half cut (back half kept, y >= 0) =================
def hrev(name, prof, m_, sec, z=0.0):
    return revolve(name, prof, m_, ang=math.pi, seg=96, loc=(CX, 0, z), sec_mat=sec)
hrev("CellWall", rrect(36.0, 42.0, 2.0, 56.0, rad=1.2), M_HOUS, M_HOUSSEC)
hrev("CellCap", rrect(3.2, 42.0, 52.5, 58.5, rad=1.2), M_HOUS, M_HOUSSEC)
hrev("CellBase", rrect(3.2, 42.0, 0.0, 4.0, rad=1.0), M_HOUS, M_HOUSSEC)
MEMB = hrev("Membrane", rrect(0.0, 36.0, 48.0, 51.5, rad=0.4), M_MEMB, M_MEMB)
WE = hrev("WorkingElectrode", rrect(0.0, 36.0, 44.0, 47.0, rad=0.4), M_WE, M_WE)
CE = hrev("CounterElectrode", rrect(0.0, 36.0, 8.0, 11.0, rad=0.4), M_CE, M_CE)
ELY = revolve("Electrolyte", rrect(0.0, 35.8, 0.0, 32.8, rad=0.3), M_ELY, ang=math.pi, seg=96, loc=(CX, 0, 11.1), sec_mat=M_ELYSEC)
def ely_level(t):
    if t < cue("soaked") - 0.1: return 1.0 if t < cue("air") - 0.1 else 0.02
    return max(0.02, ease((t - cue("soaked") + 0.1) / 0.9))
bake_scale(ELY, lambda t: (1, 1, ely_level(t)))
def wear(t): return ease((t - cue("slowly")) / 1.6)
for t_ in (0.0, cue("slowly"), cue("slowly") + 0.8, cue("slowly") + 1.6, cue("so2")):
    V_ELY.inputs["Density"].default_value = 0.03 * (1 - 0.7 * wear(t_)); V_ELY.inputs["Density"].keyframe_insert("default_value", frame=F(t_))
V_ELY.inputs["Density"].default_value = 0.03; V_ELY.inputs["Density"].keyframe_insert("default_value", frame=F(cue("so2")) + 1)

glow(B_MEMB, pulse(cue("porous") - 0.05, 0.5, hold=0.9, down=0.4))
glow(B_WE, [(0, 0.0)] + pulse(cue("electrode") - 0.05, 0.8, hold=0.6, down=0.3)[1:] + pulse(cue("releases") - 0.05, 1.4, hold=0.6, down=0.4)[1:])
glow(B_CE, pulse(cue("electrode2") - 0.05, 0.9, hold=0.6, down=0.3) + pulse(cue("picks") - 0.05, 1.0, hold=0.6, down=0.4))
glow(B_ELY, pulse(cue("acid") - 0.05, 0.6, hold=0.8, down=0.4))
# tabs, external wire, measuring chip
box("WETab", CX + 35, CX + 52, 0.5, 4.5, 45.0, 46.0, M_PIN)
box("CETab", CX + 35, CX + 52, 0.5, 4.5, 9.0, 10.0, M_PIN)
WIRE_PTS = [(CX + 52, 2.5, 45.5), (CX + 66, 2.5, 45.5), (CX + 70, 2.5, 41.0), (CX + 70, 2.5, 14.0), (CX + 66, 2.5, 9.5), (CX + 52, 2.5, 9.5)]
tube("Wire", WIRE_PTS, 1.3, M_WIRE, seg=14)
CHIPC = Vector((CX + 70, 1.0, 27.5))
rbox("CellChip", CHIPC.x - 6, CHIPC.x + 6, -2.0, 4.0, CHIPC.z - 7, CHIPC.z + 7, 0.8, M_CHIP)
for k in range(4):
    for sx in (-1, 1):
        box(f"CellChipPin{k}{sx}", CHIPC.x + sx * 6, CHIPC.x + sx * 7.5, 0.0, 2.0, CHIPC.z - 5 + 3.3 * k, CHIPC.z - 4 + 3.3 * k, M_PIN)
def cur_level(t):
    if t < cue("those"): return 0.0 if t < cue("it") or t > cue("that2") else 1.0
    if t < cue("so"): return 1.0
    if t < cue("the9"): return 1.0 + 1.6 * ease((t - cue("more")) / 1.5)
    if cue("the11") <= t < cue("so2"): return 0.35
    return 0.0
glow(B_WIRE, [(t, 0.25 * cur_level(t)) for t in TS[::6]])
# molecules in front of the cut face (y < 0) so they read over the section
YM = -4.0
LAND = Vector((CX - 8.0, YM, 47.6))
CO_PATH = Path([(CX - 26, YM, 96), (CX - 6, YM, 72), (CX, YM, 61), (CX, YM, 52.5), (CX - 4, YM, 50.0), LAND])
T_CO0, T_CO1 = cue("when2") - 0.1, cue("lands") + 0.15
HCO = molecule("HeroCO", CO_ATOMS, 1.4)
def hco_loc(t):
    if t < T_REACT: return tuple(CO_PATH.at(CO_PATH.L * ease((t - T_CO0) / (T_CO1 - T_CO0))))
    return tuple(LAND)
bake_loc(HCO, hco_loc); bake_rot(HCO, lambda t: (0, 0.3 * math.sin(3 * t), 0.6 * t if t < T_CO1 else 0.6 * T_CO1))
windows(HCO, [(T_CO0, T_REACT + 0.2)])
# water from below: its O joins the C -> CO2; its two H become protons (H+)
HWAT = molecule("HeroWater", [(O_ME, (0, 0, 0)), (H_ME, (-1.9, 0, -1.3)), (H_ME, (1.9, 0, -1.3))], 1.4)
bake_loc(HWAT, lambda t: tuple(LAND + Vector((5.0, 0, -9.0)) * (1 - ease((t - T_REACT + 0.35) / 0.4))))
windows(HWAT, [(cue("there") - 0.1, T_REACT + 0.1)])
HCO2 = molecule("HeroCO2", [(O_ME, (-3.0, 0, 0)), (C_ME, (0, 0, 0)), (O_ME, (3.0, 0, 0))], 1.4)
T_OUT = cue("dioxide") + 0.3
CO2_PATH = Path([LAND, (CX - 3, YM, 51), (CX, YM, 56), (CX + 4, YM, 66), (CX + 22, YM, 92)])
bake_loc(HCO2, lambda t: tuple(CO2_PATH.at(CO2_PATH.L * ease((t - T_OUT) / 2.2))))
bake_scale(HCO2, lambda t: (1.4 * pop(t, T_REACT + 0.05),) * 3)
windows(HCO2, [(T_REACT + 0.05, cue("those") + 0.5)])
# electrons: two hero electrons pop at the landing point, then a stream along electrode -> tab -> wire -> chip -> counter electrode
E_PATH = Path(chaikin([Vector(p) for p in [(LAND.x + 1, -2.0, 45.6), (CX + 35, -2.0, 45.6), (CX + 52, -1.2, 45.5), (CX + 66, -1.2, 45.5),
                                                (CX + 70, -1.2, 41.0), (CX + 70, -1.2, 14.0), (CX + 66, -1.2, 9.5), (CX + 35, -2.0, 9.5), (CX + 4, -2.0, 7.0)]], 2))
T_REL_E = cue("releases")
def e_speed(t):
    if cue("it") <= t < cue("that2"): return 45.0
    if T_REL_E <= t < cue("the9"): return 40.0 + 60.0 * ease((t - cue("more")) / 1.5)
    if cue("the11") <= t < cue("so2"): return 10.0
    return 0.0
E_DIST = integ(e_speed)
EL_ME = sphere_mesh("ElectronM", 1.1, 2); EL_ME.materials.append(M_EL)
for j in range(2):
    he = obj_from(f"HeroElectron{j}", EL_ME)
    def he_loc(t, j=j):
        if t < cue("those"): return tuple(LAND + Vector((1.5 * (2 * j - 1), 2.0, -2.4)) + Vector((0, 0, 1.0 * math.sin(6 * t + j))))
        u = ease((t - cue("those")) / (cue("picks") - cue("those") - 0.1 * j))
        return tuple(E_PATH.at(E_PATH.L * u))
    bake_loc(he, he_loc); bake_scale(he, lambda t: (pop(t, T_REL_E + 0.1),) * 3)
    windows(he, [(T_REL_E, cue("picks") + 0.4)])
beads2("ElectronStream", [tuple(p) for p in E_PATH.p], 26, 0.9, M_EL, [(cue("it"), cue("that2")), (cue("electrons2"), cue("the9")), (cue("the11"), cue("so2"))], E_DIST, smooth=False)
# protons drift down through the electrolyte to the counter electrode
HP_ME = sphere_mesh("ProtonM", 0.8, 1); HP_ME.materials.append(M_HP)
for j in range(8):
    hp = obj_from(f"Proton{j}", HP_ME); x0 = CX - 20 + 5.0 * j
    bake_loc(hp, lambda t, j=j, x0=x0: (x0 + 2.0 * math.sin(2 * t + j), YM + 1.5, 43.0 - ((t * 9.0 + 4.1 * j) % 31.0)))
    windows(hp, [(T_REACT + 0.1, cue("so"))])
# counter electrode: O2 rises from the vent, picks up electrons (+ protons) -> two water molecules
CE_PT = Vector((CX + 4, YM, 6.0))
O2H = molecule("HeroO2", O2_ATOMS, 1.4)
O2_PATH = Path([(CX + 2, YM, -22), (CX, YM, -6), (CX, YM, 2), CE_PT])
bake_loc(O2H, lambda t: tuple(O2_PATH.at(O2_PATH.L * ease((t - cue("where") + 0.2) / 0.8))))
windows(O2H, [(cue("where") - 0.2, cue("into2") - 0.05)])
for j in range(2):
    w = molecule(f"WaterOut{j}", [(O_ME, (0, 0, 0)), (H_ME, (-1.9, 0, 1.3)), (H_ME, (1.9, 0, 1.3))], 1.4)
    bake_loc(w, lambda t, j=j: tuple(CE_PT + Vector(((2 * j - 1) * (3.0 + 6.0 * ease((t - cue("into2")) / 0.8)), 0, -1.5 * ease((t - cue("into2")) / 0.8)))))
    bake_scale(w, lambda t: (1.4 * pop(t, cue("into2") - 0.05),) * 3)
    windows(w, [(cue("into2") - 0.05, cue("so") + 0.2)])
# "the more CO in the air": a stream of CO pairs pouring in through the hole
for j in range(14):
    m_ = molecule(f"COStream{j}", CO_ATOMS, 1.1)
    x0 = CX - 30 + 4.5 * j
    P_ = Path([(x0, YM, 98 + 7 * (j % 3)), (CX + 0.5 * (j - 7), YM, 62), (CX, YM, 54), (CX - 22 + 3.3 * j, YM, 48.0)])
    t0 = cue("so") + 0.12 * j
    bake_loc(m_, lambda t, P_=P_, t0=t0: tuple(P_.at(P_.L * ((t - t0) / 1.3 % 1.0)) if t >= t0 else P_.at(0)))
    bake_rot(m_, lambda t, j=j: (0, 0, 2.0 * t + j))
    windows(m_, [(t0, cue("the9"))])
# Mantaflow (laptop): the electrolyte pours in ("soaked in an acid electrolyte"), half-cell domain behind the cut plane
T_FL0 = cue("soaked") - 0.1
FL_DOM = box("ElectrolyteDomain", CX - 35.5, CX + 35.5, 0.2, 35.5, 11.2, 43.8, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("ElectrolyteInflow", sphere_mesh("ElyInMesh", 3.0), None, (CX + 10, 18, 40)); FL_IN.display_type = "WIRE"
fx.fluid_domain(FL_DOM, FL_IN, eff=[], res=96, start=F(T_FL0), end=F(T_FL0 + 2.0), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try: FL_DOM.data.materials.append(M_ELY); windows(FL_DOM, [(T_FL0, T_FL0 + 2.0)]); windows(ELY, [(0, T_FL0), (T_FL0 + 2.0, DUR)])
    except Exception as e: print("fluid material skipped", e)
box("CellTable", CX - 400, CX + 400, -300, 300, -30, -26, M_TABLE)
box("CellBack", CX - 600, CX + 600, 300, 304, -300, 400, M_BACK)

# ================= lights + world =================
fx.hdri("night", strength=0.5, rotation_deg=40.0, show_background=True)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "0.6"))
# house: moon key from the front-left, warm room lights
area("MoonKey", (-1600, -1800, 1500), 600, 6.0e6 * LS, (0.72, 0.80, 1.0), (0, 400, 100))
area("HouseFill", (900, -1400, 400), 500, 1.5e6 * LS, (0.85, 0.88, 1.0), (0, 400, 200))
area("UpLight", (0, 450, 540), 300, 3.0e5 * LS, (1.0, 0.82, 0.58), (0, 450, 282))
area("DownLight", (0, 450, 262), 300, 2.5e5 * LS, (1.0, 0.84, 0.62), (0, 450, 0))
area("BaseLight", (200, 450, -12), 300, 2.5e5 * LS, (1.0, 0.92, 0.80), (200, 450, -260))
area("GarageLight", (750, 450, 296), 250, 2.0e5 * LS, (0.95, 0.95, 1.0), (750, 450, 0))
area("HallNight", (40, 700, 530), 80, 4.0e4 * LS, (0.80, 0.88, 1.0), tuple(AL))
point("LampBulb", (-130, 850, 378), 2.0e4 * LS, (1.0, 0.75, 0.45), 8.0)
# blood
area("VesselKey", (DX - 300, -500, 400), 500, 4.0e5 * LS, (1.0, 0.85, 0.85), (DX, 0, 0))
area("VesselFill", (DX + 400, -400, -200), 400, 1.5e5 * LS, (1.0, 0.55, 0.55), (DX, 0, 0))
# table
area("TableKey", (BX - 30, -40, 45), 40, 2.4e3 * LS, (1.0, 0.95, 0.9), (BX, 0, 0))
area("TableRim", (BX + 40, 50, 30), 30, 1.4e3 * LS, (0.75, 0.85, 1.0), (BX, 0, 2))
area("TableTop", (BX, 0, 60), 50, 1.2e3 * LS, (1.0, 1.0, 1.0), (BX, 0, 0))
# cell
area("CellKey", (CX - 180, -260, 200), 220, 0.9e5 * LS, (1.0, 0.95, 0.9), (CX, 0, 30))
area("CellFill", (CX + 220, -200, 60), 180, 0.4e5 * LS, (0.75, 0.85, 1.0), (CX + 20, 0, 30))
area("CellTopL", (CX, -60, 180), 120, 0.3e5 * LS, (1.0, 1.0, 1.0), (CX, 0, 40))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
ALF = AL + Vector((0, -2, 0))
HC = lambda dv: (lambda t: tuple(Vector(hero_cell(t)) + Vector(dv)))
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (40, 760, 455), tuple(ALF), 38),                                                  # hook: the hallway alarm, CO wisps drifting
    (cue("smell") - 0.2, (62, 820, 462), tuple(ALF), 45),
    (cue("it"), (CX + 36, -250, 52), (CX + 15, 0, 30), 36, "cut"),                             # teaser: the cell makes electricity
    (cue("that2") - 0.01, (CX + 30, -230, 46), (CX + 15, 0, 30), 36),
    (cue("that2"), (0, -2300, 260), (60, 450, 140), 30, "cut"),                                # the house at night
    (cue("kill") - 0.3, (-200, -1500, 470), (-220, 500, 380), 32),                          # upstairs bedroom, haze
    (cue("it4"), (240, -1100, -60), (260, 660, -170), 32, "cut"),                              # basement: furnace + water heater
    (cue("water") + 0.3, (330, -800, -60), (340, 700, -150), 32),
    (cue("a5"), (-500, -800, 160), (-760, 400, 60), 32, "cut"),                               # generator in the yard
    (cue("a6"), (900, -520, 170), (760, 380, 70), 32, "cut"),                                 # car in the attached garage
    (cue("garage") + 0.4, (870, -420, 150), (770, 380, 60), 34),
    (cue("when"), (DX - 180, -190, 30), (DX - 90, 0, 5), 36, "cut"),                         # blood vessel, cells carry O2
    (cue("grabs") + 0.3, (DX - 80, -170, 25), (DX - 10, 0, 8), 38),
    (cue("the3"), HC((16, -120, 26)), hero_cell, 45, "cut"),                                   # the hero cell (hemoglobin)
    (cue("less") - 0.01, HC((16, -105, 22)), hero_cell, 45),
    (cue("less"), (DX + 150, -520, 80), (DX + 60, 0, 0), 30, "cut"),                           # less oxygen reaches brain + heart
    (cue("and4"), (DX + 260, -420, 50), (DX + 200, 0, 0), 30),
    (cue("inside"), (BX + 16, -24, 22), (BX, 0, 1.5), 50, "cut"),                             # the alarm opened on the table
    (cue("small") - 0.1, (BX + 14, -20, 19), (BX + 0.5, 0, 1.5), 50),
    (cue("small") + 0.2, (CANP.x + 4.5, CANP.y - 9.0, 7.5), (CANP.x, CANP.y, 2.0), 50),         # the sensor can
    (cue("air"), (CX + 45, -170, 85), (CX + 4, 0, 40), 38, "cut"),                                 # the cell: hole + membrane
    (cue("porous"), (CX + 30, -120, 68), (CX - 2, 0, 45), 40),
    (cue("soaked"), (CX + 40, -175, 42), (CX + 2, 0, 28), 38, "cut"),                          # electrolyte pours in
    (cue("when2") - 0.01, (CX + 32, -160, 46), (CX + 2, 0, 30), 38),
    (cue("when2"), (CX + 20, -85, 70), (CX - 6, 0, 56), 40, "cut"),                            # a CO molecule lands
    (cue("lands"), (CX + 14, -62, 56), (CX - 7, 0, 47), 44),
    (cue("and6"), (CX + 16, -66, 54), (CX - 4, 0, 47), 44),
    (cue("those"), (CX + 34, -245, 36), (CX + 15, 0, 28), 34, "cut"),                          # electrons through the wire
    (cue("where") - 0.01, (CX + 30, -230, 32), (CX + 15, 0, 26), 34),
    (cue("where"), (CX + 22, -78, 10), (CX + 3, 0, 6), 42, "cut"),                             # oxygen + electrons -> water
    (cue("so"), (CX + 30, -250, 64), (CX + 12, 0, 42), 32, "cut"),                             # more CO, more current
    (cue("the9") - 0.01, (CX + 46, -225, 56), (CX + 20, 0, 38), 32),
    (cue("the9"), (CHIPP.x + 4.5, CHIPP.y - 8.0, 6.5), (CHIPP.x, CHIPP.y, 1.3), 50, "cut"),     # the chip measures
    (cue("the10") - 0.01, (CHIPP.x + 3.5, CHIPP.y - 7.0, 5.5), (CHIPP.x, CHIPP.y, 1.3), 50),
    (cue("the10"), (BX + 12, -20, 15), (BX - 2.0, 0, 1.5), 46, "cut"),                         # the horn goes off
    (cue("the11"), (CX + 70, -200, 40), (CX + 16, 0, 28), 34, "cut"),                          # the cell wears out
    (cue("so2"), (B2.x + 12, B2.y - 24, 18), tuple(B2 + Vector((0, 0, 3))), 46, "cut"),        # end-of-life date on the back
    (cue("check"), (B2.x + 4, B2.y - 11, 13), tuple(B2 + Vector((0, 0, 4))), 50, "cut"),
    (cue("is2"), (260, -1500, 520), (-60, 600, 430), 30, "cut"),                               # CTA: alarm near the bedroom
    (DUR, (300, -1900, 560), (-40, 600, 420), 30),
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
    if cue("feel") <= t < cue("which") + 1.2:                     # "dizzy": a slow sway
        w_ = math.sin(math.pi * lin((t - cue("feel")) / 2.4))
        g0 = g0 + Vector((14 * w_ * math.sin(2.6 * t), 0, 9 * w_ * math.cos(2.1 * t)))
    if cue("horn") <= t < cue("the11"):                           # the horn shakes the table shot a little
        l0 = l0 + Vector((0.08 * math.sin(70 * t), 0, 0.06 * math.sin(63 * t)))
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
FSTOP = float(arg("--fstop", "0.0012"))
bake_scalar(cam_d, "dof.aperture_fstop", [max(0.3, min(0.8, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
else: fx.bake_rigid(max(1, F(T_RIG0) - 5), min(FRAMES, F(T_RIG0 + 3.0)))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)







# ================= export cues, events and projected anchors for the typography =================
WP = lambda o: (lambda t: tuple(o.matrix_world.translation))
AP = {"alarm": tuple(AL + Vector((0, -4, 0))), "bedroom": (-300, 700, 380), "furnace": (240, 700, -90), "heater": (400, 760, -95),
      "generator": (-800, 390, 78), "car": (790, 712, 34), "hemo": hero_cell, "can": (CANP.x, CANP.y, CANP.z + 1.7),
      "membrane": (CX - 22, -1, 50.0), "electrode": (CX - 24, -1, 45.5), "electrolyte": (CX - 16, -1, 28.0), "counter": (CX - 20, -1, 9.5),
      "wire": (CX + 70, 0, 40.0), "chipc": (CHIPC.x, -2.5, CHIPC.z), "co": WP(HCO), "co2": WP(HCO2), "o2": WP(O2H), "water": (CX + 10, YM, 4.5),
      "chip": (CHIPP.x, CHIPP.y, 1.45), "horn": (HORNP.x, HORNP.y, 1.4), "date": lambda t: tuple(DATEBAR.matrix_world.translation), "hole": (CX, -1, 58.5)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "open": round(T_OPEN, 3), "screws": round(T_REL, 3), "react": round(T_REACT, 3),
          "co_in": RR(T_CO0, T_CO1), "co2_out": round(T_OUT, 3), "flip": round(T_FLIP, 3), "horn": round(cue("horn"), 3)}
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
