# Why your shower doesn't scald you when someone flushes (3d-88): "Someone flushes, and your shower barely changes, because a little piston inside the wall just moved."
# Stations: (B) a bathroom at the origin, the shower wall cut open (x-ray window in the tile): hot (red) + cold (blue) copper lines from under
# the floor to the valve behind the handle, riser to the showerhead, spray coloured by temperature; the toilet next to it on the SAME cold
# line (refill beads); the handle with its limit stop. (V) a giant pressure-balancing valve cut in half at x = VX: brass body, hot + cold
# chambers, the spool (piston) sliding between them, hot/cold openings that narrow, pressure arrows. Generic, no brand, no text, no people.
# Illustrative, not to scale. 1 unit = 1 cm. Run from the episode folder:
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
# ================= shower-scald-valve-3d =================
# =====================================================================================================
EXT = fx.extensions()
VX = 4000.0
DEG = math.radians
HOTC, COLDC, MIXC, SCALD = (1.0, 0.30, 0.12), (0.25, 0.55, 1.0), (0.85, 0.92, 1.0), (1.0, 0.22, 0.08)
def zrot(o, fn, base=(0.0, 0.0)):
    vals = [fn(t) for t in TS]; o.rotation_euler = (base[0], base[1], 0); bake(o, "rotation_euler", 2, vals)
def colkeys(bsdf, keys):
    c_in = bsdf.inputs["Emission Color"]
    for t, rgb in keys: c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))
def tube_full(name, pts, r, m_, smooth=1):
    P = chaikin([Vector(p) for p in pts], smooth)
    o = mesh_obj(name, sweep_bm(P, [r] * len(P), 24, cap=True), m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def lerp3(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))

# ---------- materials ----------
M_SEC = mat("Section", (0.85, 0.30, 0.18), rough=0.5)[0]
M_PIPEIN = mat("PipeInside", (0.18, 0.12, 0.09), rough=0.5)[0]
M_HOT, B_HOT = mat("HotPipe", (0.80, 0.40, 0.25), rough=0.3, metallic=1.0, emit_rgb=HOTC)
M_COLD, B_COLD = mat("ColdPipe", (0.78, 0.45, 0.28), rough=0.3, metallic=1.0, emit_rgb=COLDC)
M_CU = mat("Copper", (0.78, 0.45, 0.28), rough=0.3, metallic=1.0, noise=2.0)[0]
M_TILE = tiles("Tile", (0.86, 0.86, 0.84), (0.80, 0.80, 0.78), 0.05); M_TILE = M_TILE[0] if isinstance(M_TILE, tuple) else M_TILE
M_DRY = mat("Drywall", (0.84, 0.83, 0.80), rough=0.85)[0]
M_STUD = mat("Stud", (0.80, 0.64, 0.42), rough=0.7)[0]
M_FLOOR = mat("FloorTile", (0.55, 0.55, 0.53), rough=0.4, noise=3.0)[0]
M_SUB = mat("Subfloor", (0.62, 0.48, 0.30), rough=0.8)[0]
M_PORC = mat("Porcelain", (0.93, 0.93, 0.91), rough=0.15)[0]
M_CHROME, B_CHROME = mat("Chrome", (0.90, 0.91, 0.93), rough=0.08, metallic=1.0, emit_rgb=(1.0, 0.74, 0.27))
M_BRASS, B_BRASS = mat("Brass", (0.72, 0.52, 0.24), rough=0.28, metallic=1.0, noise=3.0, emit_rgb=(1.0, 0.74, 0.27))
M_BRASSC = mat("BrassCut", (0.80, 0.60, 0.30), rough=0.4, metallic=0.8)[0]
M_SPOOL, B_SPOOL = mat("Spool", (0.86, 0.87, 0.90), rough=0.15, metallic=1.0, emit_rgb=(1.0, 0.74, 0.27))
M_SLEEVE = mat("Sleeve", (0.20, 0.20, 0.22), rough=0.35)[0]
M_HOTW, B_HOTW = mat("HotWater", (0.9, 0.35, 0.2), rough=0.1, emit_rgb=HOTC)
M_COLDW, B_COLDW = mat("ColdWater", (0.2, 0.45, 0.9), rough=0.1, emit_rgb=COLDC)
for b_ in (B_HOTW, B_COLDW): b_.inputs["Emission Strength"].default_value = 1.2; b_.inputs["Alpha"].default_value = 0.55
M_HB = emit_mat("HotBead", HOTC, 3.0)[0]; M_CB = emit_mat("ColdBead", COLDC, 3.0)[0]
M_SPRAY, B_SPRAY = emit_mat("Spray", MIXC, 2.0)
M_ARROWH, B_ARROWH = emit_mat("ArrowHot", HOTC, 3.0); M_ARROWC, B_ARROWC = emit_mat("ArrowCold", COLDC, 3.0)
M_GAP, B_GAP = emit_mat("HotGap", HOTC, 0.0)
M_STOP, B_STOP = emit_mat("LimitStop", (1.0, 0.74, 0.27), 0.0)
M_DIAPH = ghost_mat("Diaphragm", (0.30, 0.30, 0.32), 0.0)
_ws = water_sec("WaterSec"); M_WSEC = _ws[0] if isinstance(_ws, tuple) else _ws
M_TABLE = mat("Table", (0.08, 0.07, 0.065), rough=0.35)[0]
M_BACK = mat("Backdrop", (0.025, 0.03, 0.04), rough=0.85)[0]
M_STEAM = emit_mat("Steam", (1.0, 0.85, 0.75), 0.6)[0]

# ---------- story curves (all from words) ----------
def iv(t, a, b): return a <= t < b
WHATIF = [(cue("without"), cue("heres")), (cue("hot2"), cue("so2"))]          # scalding mix (no valve)
def scald(t):
    for a, b in WHATIF:
        if a <= t < b: return ease((t - a) / 0.8) * (1 - ease((t - b + 0.4) / 0.4))
    return 0.0
REFILLS = [(0.62, 4.6), (cue("when"), cue("hot2")), (cue("now"), cue("you")), (cue("flushes2"), cue("is"))]
def refill(t): return any(a <= t < b for a, b in REFILLS)
def p_cold(t):
    """cold pressure at the shower (1 = full)"""
    for a, b in REFILLS:
        if a <= t < b: return 1.0 - 0.45 * ease((t - a) / 0.5) * (1 - ease((t - b + 0.4) / 0.4))
    return 1.0
def spool_x(t):
    """spool offset toward the cold side (0 = middle, 1 = fully shifted). Valve absent in the what-if beats."""
    if iv(t, cue("now"), cue("you")):
        return ease((t - cue("piston4") + 0.1) / 0.9) * (1 - ease((t - cue("you") + 0.4) / 0.4))
    if iv(t, cue("standard") - 0.1, cue("thats")):                       # one second to react: two quick snaps
        u = (t - cue("one2") + 0.4)
        return ease(u / 0.35) * (1 - ease((u - 0.9) / 0.35)) if 0 <= u < 1.6 else 0.0
    if iv(t, 0.62, cue("without")):
        return ease((t - cue("piston")) / 0.6) * (1 - ease((t - cue("without") + 0.5) / 0.4))
    if iv(t, cue("flushes2"), cue("is")): return 0.8 * ease((t - cue("flushes2") - 0.3) / 0.6) * (1 - ease((t - cue("is") + 0.4) / 0.4))
    return 0.0
def p_hot_out(t):                                                          # hot pressure after the valve (matches cold once the spool moves)
    if iv(t, cue("cold5"), cue("so3")): return 1.0
    if iv(t, cue("so3"), cue("until")): return 1.0
    return min(1.0, p_cold(t) + (1 - spool_x(t)) * (1 - p_cold(t))) if spool_x(t) > 0.05 else (1.0 if p_cold(t) < 0.99 else 1.0)
def flow_scale(t):                                                         # spray volume: less water for a moment
    if iv(t, cue("you"), cue("the16")) or iv(t, cue("listen"), cue("is")): return 0.5
    return 1.0

# ================= (B) the bathroom =================
ZF = 0.0
box("BackWall", -260, 300, 18, 30, ZF - 40, 260, M_DRY)
box("FloorTop", -260, 300, -200, 30, ZF - 2, ZF, M_FLOOR)
box("Subfloor", -260, 300, -200, 30, ZF - 6, ZF - 2, M_SUB)
for k in range(7): box(f"FJoist{k}", -240 + 80 * k, -234 + 80 * k, 0, 30, ZF - 40, ZF - 6, M_STUD)   # section: joists only behind the cut
box("FloorCut", -260, 300, -200.5, -199.5, ZF - 6.2, ZF + 0.2, M_SEC)
box("UnderFloorBack", -260, 300, 25, 30, ZF - 110, ZF - 6, M_DRY)
box("Basement", -400, 450, -200, 600, ZF - 160, ZF - 110, M_DRY)
box("FarBack", -600, 700, 300, 320, ZF - 200, 400, mat("FarBack", (0.06, 0.065, 0.075), rough=0.9)[0])
# shower: tiled wall with an x-ray window around the valve, tray
box("TileL", -95, -45, 0, 3, ZF, 240, M_TILE); box("TileR", 45, 95, 0, 3, ZF, 240, M_TILE)
box("TileTop", -45, 45, 0, 3, 175, 240, M_TILE); box("TileBot", -45, 45, 0, 3, ZF, 65, M_TILE)
for x0, x1, z0, z1 in ((-45, -44, 65, 175), (44, 45, 65, 175), (-45, 45, 65, 66), (-45, 45, 174, 175)): box(f"TileCut{x0}{z0}", x0, x1, -0.3, 3.2, z0, z1, M_SEC)
for xs in (-40, 40): box(f"WStud{xs}", xs - 2.5, xs + 2.5, 4, 18, ZF, 240, M_STUD)
box("ShowerTray", -95, 95, -95, 3, ZF, ZF + 6, M_PORC)
box("TileSide", 95, 98, -95, 3, ZF, 240, M_TILE)
# supply lines: hot (left) and cold (right) from under the floor up to the valve, cold branch to the toilet
VZ = 115.0
HOT_PTS = [(-260, 10, -55), (-25, 10, -55), (-25, 10, VZ - 4), (-6, 10, VZ - 4)]
COLD_PTS = [(-260, 13, -68), (25, 13, -68), (25, 13, VZ - 4), (6, 13, VZ - 4)]
TOI_PTS = [(25, 13, -68), (205, 13, -68), (205, 13, 18), (205, 4, 22)]
RISE_PTS = [(0, 10, VZ + 6), (0, 10, 196), (0, -2, 200), (0, -20, 200)]
HOTP = tube_full("HotLine", HOT_PTS, 1.6, M_HOT); COLDP = tube_full("ColdLine", COLD_PTS, 1.6, M_COLD)
tube_full("ToiletBranch", TOI_PTS, 1.3, M_COLD); tube_full("Riser", RISE_PTS, 1.6, M_CU)
VBODY = cyl("ValveBody", 6.5, 16, "X", (0, 10, VZ), M_BRASS, seg=24)
cyl("ValveBonnet", 4, 10, "Y", (0, 2, VZ), M_BRASS, seg=20)
# handle: trim plate + lever on a stem through the window, with the limit stop
cyl("TrimPlate", 13, 1.2, "Y", (0, -0.8, VZ), M_CHROME, seg=40)
HR_ = empty("HandleRoot", (0, -3, VZ)); HR_.rotation_mode = "XYZ"
cyl("HandleHub", 3.4, 4, "Y", (0, 0, 0), M_CHROME, parent=HR_, seg=20)
box("HandleLever", -1.8, 1.8, -5.5, -2.0, 0, 16, M_CHROME, parent=HR_)
for k_, (aa, cc) in enumerate(((DEG(150), HOTC), (DEG(30), COLDC))):
    d_ = cyl(f"TrimDot{k_}", 1.4, 0.6, "Y", (10.5 * math.cos(aa), -1.8, VZ + 10.5 * math.sin(aa)), emit_mat(f"TrimDotM{k_}", cc, 2.5)[0], seg=12)
STOP = cyl("LimitStop", 1.2, 2.2, "Y", (0, -2.2, 0), M_STOP, seg=12); STOP.location = (-8.5, -2.2, VZ + 8.5)
def handle_ang(t):
    a0 = DEG(-40)                                                            # comfortable setting
    if iv(t, cue("with"), cue("next")): return a0 + (DEG(-120) - a0) * ease((t - cue("limit") + 0.2) / 0.8)   # turned to max: stops at the limit
    return a0
bake(HR_, "rotation_euler", 1, [handle_ang(t) for t in TS])
glow(B_STOP, [(cue("limit") - 0.1, 0.0), (cue("limit") + 0.6, 5.0), (cue("next") - 0.2, 5.0), (cue("next"), 0.0)])
# showerhead + spray (beads coloured by temperature; count scales with flow)
cyl("ShowerHead", 7, 4, "Y", (0, -22, 198), M_CHROME, seg=32).rotation_euler = (DEG(-30), 0, 0)
random.seed(4)
SPRAY = []
sme = sphere_mesh("SprayMe", 1.0, 1); sme.materials.append(M_SPRAY)
for k in range(90):
    o = obj_from(f"Spray{k}", sme)
    ox, oy, ph = random.uniform(-6, 6), random.uniform(-6, 2), random.random()
    def sf(t, ox=ox, oy=oy, ph=ph, k=k):
        u = (t * 1.3 + ph) % 1.0
        on = 1.0 if (k / 90.0) < flow_scale(t) else 0.0
        return (ox * (1 + 2.2 * u), -24 + oy * (1 + 1.5 * u) - 18 * u, 195 - 190 * u if on else -500)
    bake_loc(o, sf); SPRAY.append(o)
colkeys(B_SPRAY, [(t, lerp3(MIXC, SCALD, scald(t))) for t in TS[::3]])
glow(B_SPRAY, [(t, 2.0 + 3.0 * scald(t)) for t in TS[::3]])
# steam in the what-if (particles, white glow)
STE = box("SteamEmitter", -40, 40, -60, -10, 10, 11, M_STEAM)
pm_st = fx.particles(STE, "dust", F(cue("scalding") - 0.4), F(cue("heres")), count=300)
if pm_st:
    ps = pm_st.particle_system.settings; ps.instance_object.data.materials[0] = M_STEAM; ps.normal_factor = 30; ps.effector_weights.gravity = -0.05; ps.lifetime = 50; ps.particle_size = 3.0
# the toilet next to the shower (same cold line): bowl, tank, fill valve, tank water level drops on the flush and refills
TX_, TZ = 205.0, ZF
lathe("Bowl", [(0, 0), (16, 0), (18, 10), (22, 30), (24, 40), (20, 40), (17, 32), (6, 18), (0, 18)], M_PORC, a0=0, ang=math.pi, seg=40, loc=(TX_, -30, TZ))
open_box("Tank", TX_ - 22, TX_ + 22, -12, 14, TZ + 42, TZ + 80, 1.2, M_PORC, open_=("front", "top"))
box("TankLid", TX_ - 24, TX_ + 24, -14, 16, TZ + 80, TZ + 83, M_PORC)
cyl("FillValve", 1.6, 30, "Z", (TX_ + 10, 4, TZ + 58), M_SLEEVE, seg=12)
TW = mesh_obj("TankWater", (lambda bm: (add_box(bm, TX_ - 20.5, TX_ + 20.5, -10.5, 12.5, 0, 1), bm)[1])(bmesh.new()), M_WSEC); TW.location.z = TZ + 43.5
def tank_level(t):
    for a, b in REFILLS:
        if a <= t < b: return 0.15 + 0.85 * ease((t - a - 0.6) / (b - a - 0.8))
    return 1.0
bake(TW, "scale", 2, [28.0 * max(0.05, tank_level(t)) for t in TS])
# beads: hot (always), cold (to the shower, slowed while the tank refills), toilet branch (during refills), mixed up the riser
def bead_line(name, pts, n, r, m_, wins, speed_fn):
    P = Path([Vector((p[0], p[1] - 3.5, p[2])) for p in pts])
    me = sphere_mesh(name, r); me.materials.append(m_)
    S_ = [0.0]
    for t in TS[1:]: S_.append(S_[-1] + speed_fn(t) / FPS)
    for i in range(n):
        o = obj_from(f"{name}{i}", me)
        vals = [tuple(P.at((i * P.L / n + s) % P.L)) for s in S_]
        for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
        windows(o, wins)
ALL = [(0, DUR + 1)]
bead_line("HotB", HOT_PTS, 16, 1.3, M_HB, ALL, lambda t: 70.0)
bead_line("ColdB", COLD_PTS, 16, 1.3, M_CB, ALL, lambda t: 70.0 * p_cold(t))
bead_line("ToiB", TOI_PTS, 10, 1.1, M_CB, [(a, b) for a, b in REFILLS], lambda t: 80.0)
glow(B_COLD, [(cue("same") - 0.1, 0.0), (cue("same") + 0.2, 1.5), (cue("line") + 0.6, 1.5), (cue("when"), 0.0)])
glow(B_HOT, [(cue("full") - 0.1, 0.0), (cue("full") + 0.2, 1.5), (cue("so2") - 0.2, 1.5), (cue("so2"), 0.0)])
glow(B_BRASS, [(cue("valve") - 0.3, 0.0), (cue("valve"), 1.2), (cue("hot4"), 0.0)])

# condensation droplets on the tile (scatter) + a few drops falling from the head onto the tray (rigid)
DRP = obj_from("Droplet", sphere_mesh("DropletMe", 0.35, 1), mat("DropletM", (0.75, 0.85, 0.95), rough=0.02)[0], loc=(0, 0, -900))
for nm in ("TileL", "TileR", "TileTop"): fx.scatter(bpy.data.objects[nm], DRP, density=0.02, scale_min=0.5, scale_max=1.4, seed=len(nm))
RDROPS = []
rdm = sphere_mesh("RDropMe", 0.9, 2); rdm.materials.append(M_SPRAY)
DT_ = [0.35 + 0.28 * k for k in range(9)]
for k, td in enumerate(DT_):
    o = obj_from(f"RDrop{k}", rdm, loc=(random.uniform(-5, 5), -24 + random.uniform(-4, 2), 180)); RDROPS.append(o)
    windows_r(o, [(td, cue("because") - 0.05)])
TRAYC = bpy.data.objects["ShowerTray"]
fx.rigid(RDROPS, passive=[TRAYC], mass=0.001, friction=0.3, bounce=0.25)
for o, td in zip(RDROPS, DT_):
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(td))
        linearize(o)
    except Exception as e: print("[fx] drop kinematic key skipped", e)
# bathroom extras: mirror/vanity hint + towel bar (life)
box("Vanity", -250, -140, -40, 18, ZF, 85, mat("VanityWood", (0.45, 0.30, 0.18), rough=0.5)[0])
lathe("Basin", [(0, 0), (16, 0), (18, 10), (14, 10), (0, 3)], M_PORC, ang=math.pi, seg=32, loc=(-195, -10, 85))
box("Mirror", -245, -145, 15, 17, 110, 190, mat("Mirror", (0.9, 0.92, 0.95), rough=0.02, metallic=1.0)[0])
cyl("TowelBar", 1.0, 60, "X", (140, 14, 120), M_CHROME, seg=12)
box("Towel", 118, 162, 12, 15, 80, 121, mat("Towel", (0.25, 0.45, 0.55), rough=0.95, noise=6.0)[0])

# ================= (V) giant pressure-balancing valve cut in half at x = VX =================
studio("VStudio", VX, ztab=-75.0, w=640)
def xtube(name, x0, x1, r_out, r_in, m_, z=0.0, cut=True):
    bm = sweep_bm([Vector((x0, 0, z)), Vector((x1, 0, z))], [r_out, r_out], 48, cap=False)
    if cut: cut_front(bm, 0.0, fill=False)
    o = mesh_obj(name, bm, m_); solidify(o, r_out - r_in)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
xtube("VBody", VX - 110, VX + 110, 42, 34, M_BRASS)
for sx in (-1, 1): box(f"VCap{sx}", VX + sx * 110 - (8 if sx > 0 else 0) + (0 if sx > 0 else 0), VX + sx * 110 + (8 if sx < 0 else 0), 0, 42, -42, 42, M_BRASSC).scale = (1, 1, 1)
xtube("VSleeve", VX - 60, VX + 60, 27, 24.5, M_SLEEVE)
# chamber water (half cylinders): hot left, cold right
def xwater(name, x0, x1, r, m_):
    bm = sweep_bm([Vector((x0, 0, 0)), Vector((x1, 0, 0))], [r, r], 40, cap=True); cut_front(bm, 0.0, fill=True); return mesh_obj(name, bm, m_)
xwater("HotChamber", VX - 105, VX - 60, 33, M_HOTW); xwater("ColdChamber", VX + 60, VX + 105, 33, M_COLDW)
# inlets from below, outlet on top
tube_full("VHotIn", [(VX - 82, 0, -140), (VX - 82, 0, -36)], 12, M_HOT, smooth=0)
tube_full("VColdIn", [(VX + 82, 0, -140), (VX + 82, 0, -36)], 12, M_COLD, smooth=0)
tube_full("VOut", [(VX, 0, 36), (VX, 0, 140)], 12, M_CU, smooth=0)
# openings (slots on the sleeve top): hot slot narrows as the spool moves toward cold
SLOT_H = box_at("HotSlot", VX - 30, VX - 10, -2, 2, 24, 30, M_GAP) if False else None
def slot(name, x0, x1, m_):
    bm = bmesh.new(); add_box(bm, 0, x1 - x0, -3, 3, 0, 5); o = mesh_obj(name, bm, m_); o.location = (x0, 0, 25); return o
HSLOT = slot("HotSlot", VX - 32, VX - 10, M_GAP); CSLOT = slot("ColdSlot", VX + 10, VX + 32, emit_mat("ColdGap", COLDC, 1.5)[0])
bake(HSLOT, "scale", 0, [max(0.05, 1.0 - 0.85 * spool_x(t)) for t in TS])
glow(B_GAP, [(0.0, 1.5), (cue("narrows") - 0.2, 1.5), (cue("narrows"), 5.0), (cue("you") - 0.2, 5.0), (cue("you"), 1.5)])
# the spool: two lands + stem, slides along x
SP = empty("SpoolRoot", (VX, 0, 0))
cyl("LandHot", 23.5, 26, "X", (-30, 0, 0), M_SPOOL, parent=SP, seg=48)
cyl("LandCold", 23.5, 26, "X", (30, 0, 0), M_SPOOL, parent=SP, seg=48)
cyl("SpoolStem", 7, 40, "X", (0, 0, 0), M_SPOOL, parent=SP, seg=32)
bake_loc(SP, lambda t: (VX + 24 * spool_x(t), 0, 0))
glow(B_SPOOL, [(cue("piston2") - 0.1, 0.0), (cue("piston2") + 0.2, 1.4), (cue("sometimes"), 0.2), (cue("piston3") - 0.1, 0.2), (cue("piston3") + 0.2, 1.2),
               (cue("and5"), 0.2), (cue("slides") - 0.1, 0.2), (cue("slides") + 0.2, 1.4), (cue("that2") + 0.2, 0.2)])
DIA = cyl("DiaphragmGhost", 23, 2, "X", (0, 0, 0), M_DIAPH[0], parent=SP, seg=40)
ghost_keys(M_DIAPH[1], M_DIAPH[2], [(0.0, 0.0, (0.3, 0.3, 0.32)), (cue("rubber") - 0.2, 0.0, (0.3, 0.3, 0.32)), (cue("rubber"), 0.85, (0.95, 0.74, 0.27)),
                                     (cue("and4") - 0.1, 0.85, (0.95, 0.74, 0.27)), (cue("and4") + 0.3, 0.0, (0.3, 0.3, 0.32))])
# pressure arrows on the spool ends (hot from the left, cold from the right), length ~ pressure
def p_hot_spool(t):
    if iv(t, cue("until"), cue("you")): return p_cold(t)
    return 1.0
ARW = []
for nm, side, m_, pf in (("ArrowHot", -1, M_ARROWH, p_hot_spool), ("ArrowCold", 1, M_ARROWC, p_cold)):
    bm = bmesh.new(); add_arrow(bm, (0, 0), (1, 0), 40, 14, y=-30); a = mesh_obj(nm, bm, m_)
    a.location = (VX + side * 100, 0, 0); a.rotation_euler = (0, 0, 0 if side < 0 else math.pi)
    a.location.y = 0
    bake(a, "scale", 0, [pf(t) for t in TS])
    bake_loc(a, lambda t, side=side: (VX + side * (100 - 0 * spool_x(t)) + 24 * spool_x(t) * (1 if side < 0 else 1) * 0, -30 if side < 0 else 30, 0))
    windows(a, [(cue("hot4") - 0.1, cue("as") + 0.2), (cue("cold5") - 0.1, cue("you"))]); ARW.append(a)
# beads through the valve: in from below, through the slots, out the top (hot speed ~ opening)
def vbeads(name, pts, n, m_, speed_fn, wins):
    P = Path([Vector(p) for p in pts]); me = sphere_mesh(name, 2.6); me.materials.append(m_)
    S_ = [0.0]
    for t in TS[1:]: S_.append(S_[-1] + speed_fn(t) / FPS)
    for i in range(n):
        o = obj_from(f"{name}{i}", me); vals = [tuple(P.at((i * P.L / n + s) % P.L)) for s in S_]
        for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
        windows(o, wins)
VW = [(cue("because") - 0.1, cue("without")), (cue("valve") - 0.3, cue("now")), (cue("cold5") - 0.1, cue("you")), (cue("standard") - 0.1, cue("thats"))]
vbeads("VHotB", [(VX - 82, -14, -140), (VX - 82, -14, -10), (VX - 21, -14, 20), (VX - 21, -14, 30), (VX - 4, -14, 40), (VX - 4, -14, 140)], 14, M_HB,
       lambda t: 70.0 * max(0.15, 1 - 0.85 * spool_x(t)), VW)
vbeads("VColdB", [(VX + 82, -14, -140), (VX + 82, -14, -10), (VX + 21, -14, 20), (VX + 21, -14, 30), (VX + 4, -14, 40), (VX + 4, -14, 140)], 14, M_CB,
       lambda t: 70.0 * p_cold(t), VW)
EMITTERS = [STE]

# ================= world + lights =================
fx.hdri("interior", strength=0.6, show_background=False)
world_bg = scene.world
area("BKey", (60, -380, 260), 300, 2.4e5, (1.0, 0.96, 0.90), (60, 0, 110))
area("BFill", (320, -260, 120), 220, 1.0e5, (0.80, 0.88, 1.0), (150, 0, 80))
area("BUnder", (40, -200, -30), 200, 0.8e5, (1.0, 0.94, 0.86), (0, 15, -55))
area("VKey", (VX - 260, -340, 220), 320, 4.0e5, (1.0, 0.95, 0.9), (VX, 0, 0))
area("VFill", (VX + 300, -260, 0), 240, 2.0e5, (0.75, 0.85, 1.0), (VX, 0, 0))
area("VRim", (VX, 300, 200), 260, 1.5e5, (0.6, 0.8, 1.0), (VX, 0, 0))
box("BathCeilingLight", -40, 40, -80, -60, 258, 260, emit_mat("CeilLight", (1.0, 0.96, 0.9), 6.0)[0])
fx.glare(threshold=1.0, strength=0.3, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
V_ = lambda x, y, z: (VX + x, y, z)
SHOTS = [
    (0.0, (100, -360, 120), (100, 0, 85), 26),                                      # someone flushes, the shower barely changes
    (cue("because") - 0.01, (95, -330, 118), (95, 0, 85), 26),
    (cue("because"), V_(30, -330, 40), V_(0, 0, 0), 30, "cut"),                       # the little piston moves
    (cue("without") - 0.01, V_(20, -290, 35), V_(0, 0, 0), 30),
    (cue("without"), (10, -230, 150), (0, -20, 110), 28, "cut"),                      # what-if: scalding spray + steam
    (cue("heres") - 0.01, (8, -200, 140), (0, -20, 110), 28),
    (cue("heres"), (90, -430, -10), (90, 0, -20), 26, "cut"),                         # x-ray: shared cold line
    (cue("when") - 0.01, (100, -400, -12), (95, 0, -22), 26),
    (cue("when"), (170, -260, -10), (160, 0, -5), 28, "cut"),                           # the tank refills, cold pressure drops
    (cue("hot2") - 0.01, (160, -240, -12), (150, 0, -8), 28),
    (cue("hot2"), (-70, -210, -38), (-45, 0, -52), 30, "cut"),                          # hot at full pressure
    (cue("so"), (10, -220, 150), (0, -20, 110), 28, "cut"),                           # the mix swings hot
    (cue("so2"), (0, -140, VZ + 10), (0, 10, VZ), 32, "cut"),                         # behind the handle
    (cue("valve") - 0.01, (0, -70, VZ + 4), (0, 10, VZ), 34),
    (cue("valve"), V_(40, -380, 40), V_(0, 0, 0), 28, "cut"),                         # the giant valve
    (cue("as") - 0.01, V_(30, -340, 35), V_(0, 0, 0), 28),
    (cue("as"), V_(10, -260, 20), V_(0, 0, 10), 30, "cut"),                           # balanced: spool in the middle
    (cue("now") - 0.01, V_(6, -240, 18), V_(0, 0, 10), 30),
    (cue("now"), (215, -200, 70), (205, 0, 58), 30, "cut"),                           # the toilet refills
    (cue("cold5") - 0.01, (212, -185, 68), (205, 0, 58), 30),
    (cue("cold5"), V_(30, -330, 30), V_(10, 0, 0), 28, "cut"),                        # cold drops, hot wins, the spool slides
    (cue("that2") - 0.01, V_(30, -300, 30), V_(10, 0, 0), 28),
    (cue("that2"), V_(-20, -150, 55), V_(-20, 0, 25), 34, "cut"),                     # the hot opening narrows
    (cue("until") - 0.01, V_(-20, -140, 52), V_(-20, 0, 25), 34),
    (cue("until"), V_(20, -330, 30), V_(0, 0, 0), 28, "cut"),                         # both pressures match again
    (cue("you") - 0.01, V_(15, -310, 28), V_(0, 0, 0), 28),
    (cue("you"), (10, -240, 140), (0, -20, 105), 28, "cut"),                          # less water, same temperature
    (cue("the16") - 0.01, (8, -220, 135), (0, -20, 105), 28),
    (cue("the16"), V_(0, -280, 20), V_(0, 0, 5), 30, "cut"),                          # one second to react
    (cue("thats") - 0.01, V_(0, -260, 18), V_(0, 0, 5), 30),
    (cue("thats"), (20, -95, VZ + 10), (0, -2, VZ + 2), 38, "cut"),                   # code + the limit stop on the handle
    (cue("next") - 0.01, (16, -85, VZ + 8), (0, -2, VZ + 2), 38),
    (cue("next"), (100, -360, 120), (100, 0, 85), 26, "cut"),                         # next time someone flushes
    (cue("is") - 0.01, (100, -350, 118), (100, 0, 85), 26),
    (cue("is"), (90, -520, 140), (90, 0, 100), 26, "cut"),                            # CTA
    (DUR, (90, -600, 150), (90, 0, 100), 26),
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
else: fx.bake_rigid(1, min(FRAMES, F(cue("because") + 0.2)))
print("[fx] fluid not used: the story is pressure + temperature inside closed pipes and a valve; beads (speed = pressure), slot widths, arrows and spray colour show it, a sim cannot")

# ================= export =================
AP = {"valve": (0, 2, VZ + 8), "handle": (0, -6, VZ + 10), "stop": (-8.5, -3.5, VZ + 8.5), "hotline": (-90, 6, -55), "coldline": (25, 9, 40), "branch": (130, 9, -68),
      "toilet": (TX_, -12, TZ + 70), "tank": (TX_ - 10, -11, TZ + 60), "spray": (0, -30, 140), "head": (0, -24, 200),
      "spool": lambda t: (VX + 24 * spool_x(t), -24, 18), "hotslot": (VX - 21, -3, 31), "coldslot": (VX + 21, -3, 31), "hotin": (VX - 82, -13, -90), "coldin": (VX + 82, -13, -90),
      "hotarrow": (VX - 85, -31, 14), "coldarrow": (VX + 85, 29, 14), "out": (VX, -13, 100)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "refills": [[round(a, 3), round(b, 3)] for a, b in REFILLS], "whatif": [[round(a, 3), round(b, 3)] for a, b in WHATIF],
          "limit": round(cue("limit") + 0.6, 3), "slide": round(cue("slides"), 3), "snap": round(cue("one2") - 0.4, 3)}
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
