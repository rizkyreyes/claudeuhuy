# What the third hole in your outlet is for (3d-56): "The round third hole in your outlet has one job: keeping a metal appliance from
# shocking you." One laundry-room wall seen from the room (camera at -y, wall face at y = 0, studs behind it): the drywall is cut open from
# the outlet to the breaker panel, so the outlet box, the three wires (black hot, white neutral, bare copper ground) and the open panel
# (breaker on the bus, neutral bar + ground bar joined by a bonding strap) show. In front: a generic top-load washer, front half cut away
# (tub + water, motor, cord conductors, ground screw on the cabinet). Normal current (cyan) -> loose hot wire touches the cabinet (live, red)
# -> with ground: fault current back to the panel, spikes, breaker trips -> without ground: nothing trips, the case stays live -> snapped
# prong (rigid) -> old-home three-hole outlet with no ground wire + plug-in tester. Illustrative, 1 unit = 1 cm. Generic parts, no brand,
# no text, no people, no hands.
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
# ================= materials (this episode) =================
WHITEHOT = (1.0, 0.92, 0.80)
M_PAINTW, _ = mat("WallPaint", (0.30, 0.34, 0.40), rough=0.75)
M_DRY, _ = mat("Drywall", (0.93, 0.92, 0.89), rough=0.8)
M_DRYCUT, _ = fluffy_mat("DrywallCut", (0.96, 0.95, 0.90), 2.0)
M_STUD, _ = fluffy_mat("Stud", (0.78, 0.60, 0.38), 0.25)
M_OSB, _ = fluffy_mat("Sheathing", (0.62, 0.46, 0.27), 1.2)
M_FLOOR = tiles("FloorTile", (0.30, 0.31, 0.33), (0.26, 0.27, 0.29), 0.025, plane="XY")
M_BASEB, _ = mat("Baseboard", (0.92, 0.92, 0.90), rough=0.5)
M_RECEP, B_RECEP = mat("Receptacle", (0.93, 0.91, 0.84), rough=0.35, emit_rgb=GOLD)
M_HOLE, B_HOLE = mat("SlotDark", (0.015, 0.015, 0.02), rough=0.6, emit_rgb=CYAN)
M_GHOLE, B_GHOLE = mat("GroundHole", (0.015, 0.015, 0.02), rough=0.6, emit_rgb=GOLD)
M_NSLOT, B_NSLOT = mat("NeutralSlot", (0.015, 0.015, 0.02), rough=0.6, emit_rgb=WHITE)
M_YOKE, _ = mat("Yoke", (0.70, 0.72, 0.75), rough=0.3, metallic=0.9)
M_BOX, _ = mat("BoxBlue", (0.10, 0.28, 0.62), rough=0.45)
M_BRASSS, _ = mat("BrassScrew", (0.95, 0.70, 0.30), rough=0.3, metallic=0.9)
M_SILVS, _ = mat("SilverScrew", (0.85, 0.86, 0.88), rough=0.25, metallic=0.9)
M_GREENS, B_GREENS = mat("GreenScrew", (0.10, 0.55, 0.18), rough=0.3, metallic=0.6, emit_rgb=GOLD)
M_HOT, B_HOT = mat("HotWire", (0.03, 0.03, 0.035), rough=0.35, emit_rgb=CYAN)
M_NEU, B_NEU = mat("NeutralWire", (0.92, 0.92, 0.90), rough=0.35, emit_rgb=CYAN)
M_GND, B_GND = mat("GroundCopper", (0.95, 0.52, 0.30), rough=0.25, metallic=0.9, emit_rgb=GOLD)
M_GNDG, B_GNDG = mat("GroundGreen", (0.08, 0.50, 0.16), rough=0.35, emit_rgb=GOLD)
M_PANEL, _ = mat("PanelSteel", (0.55, 0.57, 0.60), rough=0.4, metallic=0.7)
M_PBACK, _ = mat("PanelBack", (0.30, 0.31, 0.33), rough=0.5, metallic=0.4)
M_BUS, _ = mat("BusBar", (0.92, 0.60, 0.35), rough=0.25, metallic=0.9)
M_BRK, _ = mat("Breaker", (0.06, 0.06, 0.07), rough=0.4)
M_OURBRK, B_OURBRK = mat("OurBreaker", (0.06, 0.06, 0.07), rough=0.4, emit_rgb=RED)
M_HANDLE, B_HANDLE = mat("BreakerHandle", (0.12, 0.12, 0.13), rough=0.35, emit_rgb=GREEN)
M_NBAR, B_NBAR = mat("NeutralBar", (0.82, 0.84, 0.86), rough=0.25, metallic=0.9, emit_rgb=GOLD)
M_GBAR, B_GBAR = mat("GroundBar", (0.90, 0.58, 0.36), rough=0.25, metallic=0.9, emit_rgb=GOLD)
M_STRAP, B_STRAP = mat("BondStrap", (0.85, 0.62, 0.25), rough=0.25, metallic=0.9, emit_rgb=GOLD)
M_CAB, B_CAB = mat("WasherCabinet", (0.92, 0.93, 0.94), rough=0.25, metallic=0.15, emit_rgb=(1.0, 0.10, 0.06))
M_CABCUT, B_CABCUT = mat("CabinetCut", (0.62, 0.64, 0.68), rough=0.35, metallic=0.8, emit_rgb=(1.0, 0.10, 0.06))
M_TUB, _ = mat("Tub", (0.78, 0.80, 0.83), rough=0.2, metallic=1.0)
M_CONSOLE, _ = mat("Console", (0.80, 0.82, 0.84), rough=0.3)
M_DARKP, _ = mat("DarkPlastic", (0.08, 0.09, 0.10), rough=0.4)
M_LED, B_LED = mat("ConsoleLED", (0.05, 0.05, 0.05), rough=0.4, emit_rgb=CYAN)
M_MOTOR, _ = mat("Motor", (0.25, 0.27, 0.30), rough=0.4, metallic=0.8)
M_WIND, _ = winding_mat("MotorWinding", (0.85, 0.45, 0.22), 0.8, ORANGE)
M_CORD, B_CORD = mat("Cord", (0.10, 0.10, 0.11), rough=0.5)
M_PLUG, _ = mat("Plug", (0.12, 0.12, 0.13), rough=0.45)
M_PRONG, _ = mat("Prong", (0.85, 0.86, 0.88), rough=0.2, metallic=1.0)
M_PIN, B_PIN = mat("GroundPin", (0.86, 0.87, 0.89), rough=0.2, metallic=1.0, emit_rgb=GOLD)
M_WATER, B_WATER, _ = water_sec("Water")
M_PLASTER, _ = fluffy_mat("OldPlaster", (0.86, 0.80, 0.66), 0.5)
M_LATH, _ = fluffy_mat("Lath", (0.55, 0.38, 0.20), 0.6)
M_OLDBOX, _ = mat("OldMetalBox", (0.42, 0.44, 0.46), rough=0.5, metallic=0.8)
M_CLOTHB, _ = fluffy_mat("ClothBlack", (0.07, 0.06, 0.05), 3.0)
M_CLOTHW, _ = fluffy_mat("ClothWhite", (0.78, 0.74, 0.62), 3.0)
M_TESTER, _ = mat("TesterYellow", (0.98, 0.78, 0.10), rough=0.35)
M_LAMPA, B_LAMPA = mat("LampA", (0.4, 0.25, 0.05), rough=0.2, emit_rgb=(1.0, 0.62, 0.12))
M_LAMPB, B_LAMPB = mat("LampB", (0.4, 0.25, 0.05), rough=0.2, emit_rgb=(1.0, 0.62, 0.12))
M_LAMPC, B_LAMPC = mat("LampC", (0.4, 0.10, 0.05), rough=0.2, emit_rgb=RED)
M_BCYAN, B_BCYAN = emit_mat("BeadCyan", CYAN, 6.0)
M_BRED, B_BRED = emit_mat("BeadRed", RED, 7.0)
M_BRED2, B_BRED2 = emit_mat("BeadRedHot", RED, 7.0)
M_GOLDL, B_GOLDL = emit_mat("GoldLine", GOLD, 4.0)
M_REDR, B_REDR = emit_mat("RedRing", RED, 5.0)
M_GHOSTR, EM_GHOSTR, MX_GHOSTR = ghost_mat("GroundGhost", RED, 0.0)
M_CRUMB, _ = mat("Crumb", (0.90, 0.89, 0.85), rough=0.9)

# ================= the room + the cut-open wall (wall face y = 0, studs behind, room y < 0) =================
WX0, WX1, WZ0, WZ1 = -215.0, 8.0, 55.0, 200.0          # drywall window (cut open from the outlet to the panel)
box("Floor", -400, 330, -420, 12, -3, 0, M_FLOOR)
box("BackSheathing", -330, 300, 10.2, 11.6, 0, 260, M_OSB)
# drywall around the window (4 boxes) + cut edges
for nm, (x0, x1, z0, z1) in {"DryL": (-330, WX0, 0, 260), "DryR": (WX1, 300, 0, 260), "DryB": (WX0, WX1, 0, WZ0), "DryT": (WX0, WX1, WZ1, 260)}.items():
    o = box(nm, x0, x1, 0, 1.3, z0, z1, [M_PAINTW, M_DRYCUT])
    for f in o.data.polygons:
        n = f.normal
        if abs(n.y) < 0.5: f.material_index = 1                      # the cut faces show raw gypsum
box("Baseboard", -330, 300, -1.2, 0, 0, 9, M_BASEB)
box("SideWallL", -335, -330, -420, 12, 0, 260, M_PAINTW)
box("SideWallR", 300, 305, -420, 12, 0, 260, M_PAINTW)
STUD_X = [-1.1 - 40.6 * k for k in range(6)]
for k, x in enumerate(STUD_X):
    box(f"Stud{k}", x, x + 3.8, 1.3, 10.2, 0, 250, M_STUD)
box("FireBlock", WX0, WX1, 1.3, 10.2, 196, 200, M_STUD)
# crumbs of gypsum on the floor below the window (Geometry Nodes scatter)
CRUMBI = obj_from("CrumbInst", sphere_mesh("CrumbMesh", 0.45, 1), M_CRUMB)
CRUMBBED = box("CrumbBed", WX0 + 5, WX1 - 15, -12, -1.5, 0.0, 0.05, M_FLOOR)
fx.scatter(CRUMBBED, CRUMBI, density=0.004, scale_min=0.4, scale_max=1.6, seed=5)

# ================= receptacle (duplex, ground hole down), reused for the old-home set =================
def receptacle(tag, ox, oz, with_ground_screw=True):
    objs = []
    objs.append(rbox(f"{tag}Body", ox - 1.8, ox + 1.8, -0.55, 2.6, oz - 3.4, oz + 3.4, 0.35, M_RECEP))
    objs.append(box(f"{tag}Yoke", ox - 1.3, ox + 1.3, -0.05, 0.15, oz - 6.4, oz + 6.4, M_YOKE))
    for k, zc in enumerate((oz + 1.7, oz - 1.7)):
        objs.append(box(f"{tag}SlotH{k}", ox + 0.52, ox + 0.76, -0.62, -0.4, zc - 0.05, zc + 0.65, M_HOLE))          # hot: narrow slot (right)
        objs.append(box(f"{tag}SlotN{k}", ox - 0.80, ox - 0.46, -0.62, -0.4, zc - 0.05, zc + 0.80, M_NSLOT))         # neutral: wider slot (left)
        g = cyl(f"{tag}GHole{k}", 0.27, 0.22, "Y", (ox, -0.51, zc - 0.85), M_GHOLE, seg=20); objs.append(g)
    objs.append(cyl(f"{tag}ScrewN", 0.42, 0.5, "X", (ox - 2.0, 1.2, oz), M_SILVS, seg=16))
    objs.append(cyl(f"{tag}ScrewH", 0.42, 0.5, "X", (ox + 2.0, 1.2, oz), M_BRASSS, seg=16))
    objs.append(cyl(f"{tag}ScrewG", 0.42, 0.5, "Y", (ox, -0.1, oz - 5.6), M_GREENS, seg=16))
    return objs
OX, OZ = -4.0, 110.0
RECEP = receptacle("Rec", OX, OZ)
open_box("OutletBox", OX - 3.0, OX + 3.0, 0.2, 7.8, OZ - 7.2, OZ + 7.2, 0.3, M_BOX, open_=("front", "left"))
# the plug (upper outlet) + prongs on a pivot (pulled out for "snap")
PLUG_P = empty("PlugPivot")
PLUG = [par(rbox("PlugBody", OX - 2.1, OX + 2.1, -4.2, -0.62, OZ - 0.2, OZ + 4.0, 0.6, M_PLUG), PLUG_P)]
PLUG.append(par(box("BladeH", OX + 0.56, OX + 0.72, -0.62, 1.2, OZ + 1.65, OZ + 2.35, M_PRONG), PLUG_P))
PLUG.append(par(box("BladeN", OX - 0.76, OX - 0.60, -0.62, 1.2, OZ + 1.65, OZ + 2.5, M_PRONG), PLUG_P))
PIN = par(cyl("GroundPin", 0.24, 1.9, "Y", (OX, 0.33, OZ + 0.85), M_PIN, seg=20), PLUG_P)
PLUG.append(PIN)
# wires in the wall: hot (black) y 3.5, neutral (white) y 5.0, ground (bare copper) y 6.8
ZH, ZN, ZG = 152.4, 149.0, 146.0
XP = -124.5                                                    # panel right side (cable entry)
HOT_W = [(-131.0, 6.0, ZH), (XP, 3.5, ZH), (OX + 2.6, 3.5, ZH), (OX + 2.6, 3.5, OZ + 4.0), (OX + 2.2, 1.5, OZ)]
NEU_W = [(-127.5, 6.0, 141.0), (-127.5, 5.0, ZN), (XP, 5.0, ZN), (OX - 2.6, 5.0, ZN), (OX - 2.6, 5.0, OZ + 4.0), (OX - 2.2, 1.5, OZ)]
GND_W = [(-130.0, 6.8, 108.5), (-125.3, 6.8, 108.5), (-125.3, 6.8, ZG), (OX, 6.8, ZG), (OX, 6.8, OZ - 5.6), (OX, 0.4, OZ - 5.6)]
HOTO, _ = tube("WireHot", HOT_W, 0.5, M_HOT, seg=12)
NEUO, _ = tube("WireNeutral", NEU_W, 0.5, M_NEU, seg=12)
GNDO, _ = tube("WireGround", GND_W, 0.45, M_GND, seg=12)
GNDGH, _ = tube("WireGroundGhost", GND_W, 0.6, M_GHOSTR, seg=12)
# ================= the breaker panel (between two studs) =================
PX0, PX1, PZ0, PZ1 = -158.5, -123.5, 100.0, 188.0
open_box("PanelBox", PX0, PX1, 0.6, 10.0, PZ0, PZ1, 0.5, M_PANEL, open_=("front",))
box("PanelBackPlate", PX0 + 0.6, PX1 - 0.6, 8.6, 9.4, PZ0 + 0.6, PZ1 - 0.6, M_PBACK)
box("BusA", -141.8, -140.6, 7.0, 8.6, 114, 178, M_BUS); box("BusB", -139.6, -138.4, 7.0, 8.6, 114, 178, M_BUS)
for i in range(19):
    z = 117.0 + 3.0 * i
    box(f"BrkL{i}", -150.0, -141.9, 4.2, 8.6, z, z + 2.8, M_BRK)
    if abs(z + 1.4 - ZH) > 1.0:
        box(f"BrkR{i}", -138.3, -131.0, 4.2, 8.6, z, z + 2.8, M_BRK)
    else: ZROW = z
for i in range(19):
    z = 117.0 + 3.0 * i
    for side, xx in (("L", -146.0), ("R", -134.6)):
        if side == "R" and abs(z + 1.4 - ZH) <= 1.0: continue
        box(f"Hdl{side}{i}", xx - 0.45, xx + 0.45, 3.0, 4.3, z + 0.7, z + 2.1, M_BRK)
box("MainBreaker", -150.0, -131.0, 3.0, 8.6, 179.5, 186.0, M_BRK)
OURBRK = box("OurBreaker", -138.3, -131.0, 4.2, 8.6, ZH - 1.4, ZH + 1.4, M_OURBRK)
HDL_P = empty("HandlePivot", (-134.6, 4.2, ZH))
OURHDL = par(box("OurHandle", -0.5, 0.5, -1.9, 0.0, -0.75, 0.75, M_HANDLE), HDL_P)
NBAR = box("NeutralBar", -128.6, -126.4, 5.0, 7.4, 112.0, 141.5, M_NBAR)
GBAR = box("GroundBar", -152.0, -129.0, 5.6, 8.0, 107.4, 109.6, M_GBAR)
for k in range(10):
    cyl(f"NScrew{k}", 0.55, 0.6, "Y", (-127.5, 4.8, 114.5 + 2.8 * k), M_SILVS, seg=12)
for k in range(8):
    cyl(f"GScrew{k}", 0.55, 0.6, "Y", (-150.0 + 2.8 * k, 5.4, 108.5), M_SILVS, seg=12)
STRAP, _ = tube("BondStrap", [(-130.2, 5.6, 109.4), (-128.8, 5.4, 110.6), (-127.6, 5.4, 112.4)], 0.55, M_STRAP, seg=10)
# service feed (decor): two fat conductors from the top
for k, xx in enumerate((-144.0, -136.0)):
    tube(f"Service{k}", [(xx, 6.5, 200), (xx, 6.5, 188), (xx + (2 if k else -2), 5.5, 186.0)], 0.9, M_HOT, seg=12)

# ================= the washer (generic top-load, front half cut away at y = -40) =================
WCX, WCY = 46.0, -40.0
YCUT = -40.0
bm = bmesh.new()
add_box(bm, 12.0, 80.0, -72.0, -8.0, 0.0, 0.8)              # bottom
add_box(bm, 12.0, 12.8, -72.0, -8.0, 0.0, 90.0)             # left
add_box(bm, 79.2, 80.0, -72.0, -8.0, 0.0, 90.0)             # right
add_box(bm, 12.0, 80.0, -8.8, -8.0, 0.0, 90.0)              # back
add_box(bm, 12.0, 80.0, -72.0, -71.2, 0.0, 90.0)            # front (removed by the cut)
add_box(bm, 12.0, 80.0, -72.0, -8.0, 89.2, 92.0)            # top / lid
cut_front(bm, YCUT)
CAB = mesh_obj("Cabinet", bm, [M_CAB])
for f in CAB.data.polygons:
    if f.normal.y < -0.9 and abs(f.center.y - YCUT) < 0.05: f.material_index = 1
CAB.data.materials.append(M_CABCUT)
CONS = rbox("Console", 12.0, 80.0, -15.0, -6.0, 92.0, 108.0, 1.2, M_CONSOLE)
box("ConsoleFace", 18.0, 74.0, -15.4, -15.0, 96.0, 104.0, M_DARKP)
LEDS = [cyl(f"Led{k}", 0.7, 0.4, "Y", (24.0 + 7.0 * k, -15.6, 100.0), M_LED, seg=16) for k in range(4)]
TUB = revolve("Tub", [(26.0, 16.0), (27.0, 16.0), (27.0, 86.0), (26.0, 86.0)], M_TUB, ang=HALF, sec_mat=M_TUB, loc=(WCX, WCY, 0)); TUB.rotation_euler = (0, 0, 0)
TUBB = revolve("TubBottom", [(0.0, 15.0), (27.0, 15.0), (27.0, 16.0), (0.0, 16.0)], M_TUB, ang=HALF, sec_mat=M_TUB, loc=(WCX, WCY, 0))
AGI = revolve("Agitator", [(0.0, 16.0), (6.0, 16.0), (4.0, 24.0), (3.0, 70.0), (0.0, 70.0)], M_DARKP, ang=HALF, sec_mat=M_DARKP, loc=(WCX, WCY, 0))
WATER = revolve("TubWater", [(0.0, 16.2), (25.8, 16.2), (25.8, 60.0), (0.0, 60.0)], M_WATER, ang=HALF, sec_mat=M_WATER, loc=(WCX, WCY, 0))
for o in (TUB, TUBB, AGI, WATER): o.rotation_euler = (0, 0, 0)
MOTOR = full_cyl("Motor", 8.0, 46.0, -26.0, 2.0, 13.0, M_MOTOR)
full_cyl("MotorWinding", 8.3, 46.0, -26.0, 5.0, 10.0, M_WIND)
full_cyl("MotorShaft", 1.2, 46.0, -26.0, 13.0, 16.0, M_TUB)
E0 = Vector((38.2, -28.0, 9.0)); EN = Vector((38.6, -22.0, 6.0))
full_cyl("TermHot", 0.6, E0.x, E0.y, E0.z - 0.8, E0.z + 0.8, M_BRASSS); full_cyl("TermNeu", 0.6, EN.x, EN.y, EN.z - 0.8, EN.z + 0.8, M_SILVS)
SG = Vector((13.2, -12.0, 84.0))
cyl("CabGroundScrew", 0.9, 0.8, "X", (SG.x, SG.y, SG.z), M_GREENS, seg=16)
# cord: plug -> console (two versions: plugged / pulled out)
CORD_PTS = [(OX, -4.1, OZ + 1.5), (OX, -7.5, OZ + 0.5), (OX + 4, -9.5, OZ - 4), (8.0, -10.0, 104.0), (14.0, -8.5, 100.0), (14.0, -6.0, 99.0)]
CORD, CORD_S = tube("Cord", CORD_PTS, 0.48, M_CORD, seg=14)
PULL = -6.0
CORD2, _ = tube("CordPulled", [(OX, -4.1 + PULL, OZ + 1.5), (OX + 1, -11.5, OZ - 2), (OX + 5, -12.0, OZ - 7), (8.0, -11.0, 104.0), (14.0, -8.5, 100.0), (14.0, -6.0, 99.0)], 0.48, M_CORD, seg=14)
# conductors inside the washer
ENTRY = Vector((14.0, -9.0, 98.0))
P0 = Vector((22.0, -24.0, 16.0))
IN_HOT = [ENTRY + Vector((0.6, 0, 0)), (15.2, -11.0, 90.0), (15.6, -13.0, 30.0), (19.5, -20.0, 18.0), tuple(P0)]
IN_NEU = [ENTRY + Vector((1.2, 0, 0)), (16.4, -11.0, 90.0), (16.8, -13.0, 30.0), (30.0, -18.0, 8.0), tuple(EN)]
IN_GND = [ENTRY, (13.6, -10.0, 92.0), (13.6, -11.6, 86.0), tuple(SG + Vector((0.4, 0, 0)))]
tube("InHot", IN_HOT, 0.32, M_HOT, seg=10); tube("InNeutral", IN_NEU, 0.32, M_NEU, seg=10); tube("InGround", IN_GND, 0.32, M_GNDG, seg=10)
# loose hot lead: pivot at P0, end at the motor terminal -> swings to touch the cabinet wall
LEAD_L = (E0 - P0).length
TOUCH_T = Vector((12.6, -27.0, 4.0))
E1 = P0 + (TOUCH_T - P0).normalized() * LEAD_L
LEAD_P = empty("LeadPivot", tuple(P0)); LEAD_P.rotation_mode = "QUATERNION"
LEAD = par(cyl("LooseLead", 0.34, LEAD_L, "X", (LEAD_L / 2, 0, 0), M_HOT, seg=10), LEAD_P)
LUG = par(cyl("LeadLug", 0.6, 1.4, "X", (LEAD_L - 0.5, 0, 0), M_BRASSS, seg=10), LEAD_P)
Q0 = Vector((1, 0, 0)).rotation_difference(E0 - P0); Q1 = Vector((1, 0, 0)).rotation_difference(E1 - P0)
def lead_q(t):
    def loose(a, b):
        u = ease((t - a) / (b - a)); wob = 0.08 * math.sin(14 * (t - a)) * (1 - u) if a < t < b else 0.0
        return Q0.slerp(Q1, max(0.0, min(1.0, u + wob)))
    if t < C["works"]: return Q0
    if t < C["the11"]: return loose(C["works"], C["case2"] - 0.1)
    if t < C["without"]: return Q1                               # stays touching until the reset
    if t < C["without"] + 0.3: return Q0                         # reset (cut), then loose again
    if t < C["thats"]: return loose(C["nothing3"] - 0.6, C["spikes2"])
    return Q0
vals = [lead_q(t) for t in TS]
for ax in range(4): bake(LEAD_P, "rotation_quaternion", ax, [q[ax] for q in vals])

# ================= current paths (beads) =================
CORD_C = [Vector(p) for p in CORD_S]
REC_HOT = [Vector((OX + 2.2, 1.5, OZ)), Vector((OX + 0.64, 0.6, OZ + 2.0)), Vector((OX + 0.64, -2.0, OZ + 2.0)), Vector((OX, -4.1, OZ + 1.5))]
REC_NEU = [Vector((OX - 2.2, 1.5, OZ)), Vector((OX - 0.64, 0.6, OZ + 2.0)), Vector((OX - 0.64, -2.0, OZ + 2.0)), Vector((OX, -4.1, OZ + 1.5))]
REC_GND = [Vector((OX, 0.4, OZ - 5.6)), Vector((OX, 0.4, OZ + 0.85)), Vector((OX, -2.0, OZ + 0.85)), Vector((OX, -4.1, OZ + 1.5))]
def V(lst): return [Vector(p) for p in lst]
HOT_PATH = V(HOT_W) + REC_HOT[1:] + CORD_C[1:] + V(IN_HOT) + [E0]
HOT_FAULT = V(HOT_W) + REC_HOT[1:] + CORD_C[1:] + V(IN_HOT) + [E1]
NEU_PATH = [EN] + list(reversed(V(IN_NEU))) + list(reversed(CORD_C))[1:] + list(reversed(REC_NEU))[1:] + list(reversed(V(NEU_W)))
FAULT_PATH = [E1, Vector((13.1, -20.0, 30.0)), Vector((13.1, -13.0, 70.0)), SG + Vector((0.4, 0, 0))] + list(reversed(V(IN_GND)))[1:] + \
             list(reversed(CORD_C))[1:] + list(reversed(REC_GND))[1:] + list(reversed(V(GND_W)))[1:] + \
             [Vector((-130.2, 5.6, 109.4)), Vector((-128.8, 5.4, 110.6)), Vector((-127.6, 5.4, 112.4)), Vector((-127.5, 5.0, 141.0))]
T_SPIKE, T_TRIP = C["spikes"], C["trips"] + 0.08
def spd_normal(t): return 26.0
def spd_fault(t):
    if t < C["almost"]: return 34.0
    if t < T_SPIKE: return 34.0 + 50.0 * ease((t - C["almost"]) / (T_SPIKE - C["almost"]))
    return 260.0 if t < T_TRIP else 0.0
NORM_WIN = [(C["the3"] - 0.1, C["wrong"] + 0.4)]
beads2("BHot", HOT_PATH, 34, 0.85, M_BCYAN, NORM_WIN, integ(spd_normal), smooth=False)
beads2("BNeu", NEU_PATH, 34, 0.85, M_BCYAN, [(C["the5"] - 0.1, C["wrong"] + 0.4)], integ(spd_normal), smooth=False)
FAULT_WIN = [(C["with"] - 0.05, T_TRIP)]
beads2("BFault", FAULT_PATH, 44, 0.9, M_BRED2, FAULT_WIN, integ(spd_fault), smooth=False)
beads2("BHotF", HOT_FAULT, 40, 0.85, M_BRED2, [(C["touches"], C["the11"]), (C["with"] - 0.05, T_TRIP), (C["nothing3"] - 0.2, C["the19"])], integ(spd_fault), smooth=False)
glowc(B_BRED2, [(0, 7.0, RED), (T_SPIKE - 0.05, 7.0, RED), (T_SPIKE + 0.25, 18.0, WHITEHOT)])
# gold run along the ground wire in the hook (receptacle -> panel)
GOLD_PATH = list(reversed(REC_GND))[:1] + list(reversed(V(GND_W)))
beads2("BGold", GOLD_PATH, 26, 0.55, M_GOLDL, [(C["bare"] - 0.1, C["and"] + 0.05)], integ(lambda t: 55.0), smooth=False)

# ================= states / glows =================
T_NOGND = [(C["and"] - 0.05, C["your3"] - 0.05), (C["without"] - 0.05, C["thats"] - 0.05)]
GND_ON = [(0, T_NOGND[0][0]), (T_NOGND[0][1], T_NOGND[1][0]), (T_NOGND[1][1], DUR)]
windows(GNDO, GND_ON)
windows(GNDGH, T_NOGND)
ghost_keys(EM_GHOSTR, MX_GHOSTR, [(0, 0.0, RED), (T_NOGND[0][0], 0.0, RED), (T_NOGND[0][0] + 0.4, 0.55, RED), (T_NOGND[0][1] - 0.1, 0.55, RED),
                                  (T_NOGND[0][1], 0.0, RED), (T_NOGND[1][0], 0.0, RED), (T_NOGND[1][0] + 0.4, 0.55, RED)])
glow(B_GHOLE, [(0, 0.0), (C["round"] - 0.1, 0.0), (C["hole"], 7.0), (C["job"] + 0.6, 4.0), (C["you"] + 0.3, 1.5), (C["behind"], 0.0)] + pulse(C["prong"] - 0.3, 5.0) + pulse(C["through"], 5.0, hold=0.8))
glow(B_NSLOT, [(0, 0.0)] + pulse(C["wider"], 5.0, hold=0.8))
glow(B_HOLE, [(0, 0.0)] + pulse(C["hot"], 4.0, hold=0.8))
glow(B_GND, [(0, 0.0), (C["bare"], 0.0), (C["copper"], 3.0), (C["panel"] + 0.3, 3.0), (C["and"] - 0.1, 0.0)] + pulse(C["ground"], 2.5, hold=0.9) +
     [(C["with"] - 0.05, 0.0), (C["down"], 2.5), (T_TRIP, 2.5), (T_TRIP + 0.4, 0.0)])
colkeys(B_GND, [(0, GOLD), (C["with"] - 0.1, GOLD), (C["with"], RED), (T_TRIP + 0.4, RED), (T_TRIP + 0.5, GOLD)])
glow(B_HOT, [(0, 0.0), (C["hot"] - 0.1, 0.0), (C["hot"] + 0.2, 1.6), (C["wrong"] + 0.3, 1.6), (C["wrong"] + 0.6, 0.0)])
glow(B_NEU, [(0, 0.0), (C["neutral"] - 0.1, 0.0), (C["neutral"] + 0.2, 1.4), (C["wrong"] + 0.3, 1.4), (C["wrong"] + 0.6, 0.0)] + pulse(C["neutral2"] - 0.2, 2.5, hold=0.8))
colkeys(B_NEU, [(0, CYAN), (C["neutral2"] - 0.25, CYAN), (C["neutral2"] - 0.2, GOLD)])
glow(B_STRAP, [(0, 0.0)] + pulse(C["joins"] - 0.15, 8.0, hold=1.0))
glow(B_GBAR, [(0, 0.0)] + pulse(C["ground3"] - 0.1, 3.0, hold=1.4))
glow(B_NBAR, [(0, 0.0)] + pulse(C["neutral2"] - 0.1, 3.0, hold=1.0))
glow(B_PIN, [(0, 0.0)] + pulse(C["prong"] - 0.3, 5.0, hold=0.8) + pulse(C["prong3"] - 0.3, 6.0, hold=0.6))
glow(B_GREENS, [(0, 0.0)] + pulse(C["connected"] - 0.1, 4.0, hold=1.2))
glow(B_GNDG, [(0, 0.0), (C["connected"] - 0.1, 0.0), (C["connected"] + 0.2, 3.0), (C["prong"] + 0.8, 3.0), (C["now"], 0.0)])
# the cabinet: red "live" glow (fault 1), off on the trip; pulsing in the no-ground beat
cab_keys = [(0, 0.0), (C["case2"] - 0.1, 0.0), (C["case2"] + 0.1, 1.2), (C["live"] - 0.1, 1.2), (C["live"] + 0.2, 3.0), (C["with"], 1.8),
            (T_TRIP, 1.8), (T_TRIP + 0.35, 0.0), (C["spikes2"] - 0.1, 0.0)]
tt = C["spikes2"]
while tt < C["thats"] - 0.4:
    cab_keys += [(tt + 0.05, 2.6), (tt + 0.55, 1.0)]; tt += 1.0
cab_keys += [(C["thats"] - 0.05, 0.0)]
glow(B_CAB, hard([(t, v * 1.5) for t, v in cab_keys])); glow(B_CABCUT, hard([(t, v * 2.2) for t, v in cab_keys]))
# console LEDs on while powered
glow(B_LED, hard([(0, 2.0), (T_TRIP, 2.0), (T_TRIP + 0.05, 0.0), (C["without"] - 0.05, 0.0), (C["without"], 2.0)]))
# the breaker: red glow on the spike, handle snaps to tripped
glow(B_OURBRK, [(0, 0.0)] + pulse(C["breaker"] - 0.1, 1.5, hold=0.8) + [(C["senses"], 0.0), (C["far"], 3.0), (T_TRIP, 6.0), (T_TRIP + 0.6, 0.8), (C["without"] - 0.05, 0.0)])
glow(B_HANDLE, [(0, 0.0), (C["the18"], 0.0), (C["senses"], 1.2), (T_TRIP - 0.05, 1.2), (T_TRIP + 0.05, 0.0), (C["nothing4"] - 0.1, 0.0), (C["trips2"], 3.0), (C["the19"] + 0.5, 0.0)])
def hdl_rot(t):
    on, tripped = math.radians(22), math.radians(0)
    if t < T_TRIP or t >= C["without"] - 0.05: return on
    return on + (tripped - on) * ease((t - T_TRIP) / 0.12)
bake_rot(HDL_P, lambda t: (0, 0, hdl_rot(t)))
glow(B_WATER, [(0, 0.15)])
# plug pulled out for "snap", pin snaps off (rigid)
T_PULL = C["thats"]
bake_loc(PLUG_P, lambda t: (0, PULL * ease((t - T_PULL) / 0.5) if T_PULL - 0.05 <= t < C["and6"] else 0.0, 0))
windows(CORD, [(0, T_PULL + 0.25), (C["and6"], DUR)]); windows(CORD2, [(T_PULL + 0.25, C["and6"])])
T_SNAP = C["snap"] + 0.15
windows_r(PIN, [(0, T_SNAP), (C["and6"], DUR)])
PINDROP = cyl("GroundPinDrop", 0.24, 1.9, "Y", (0, 0, 0), M_PIN, seg=20); PIN0 = Vector((OX, 0.33 + PULL, OZ + 0.85)); PINDROP.location = PIN0
FLOOR_COL = box("FloorCollider", -60, 60, -60, 0, -2, 0, None); FLOOR_COL.hide_render = True; FLOOR_COL.display_type = "WIRE"
fx.rigid([PINDROP], passive=[FLOOR_COL], mass=0.02, friction=0.6, bounce=0.35)
windows_r(PINDROP, [(T_SNAP, C["and6"])])
try:
    PINDROP.rigid_body.kinematic = True; PINDROP.rigid_body.keyframe_insert("kinematic", frame=F(T_SNAP) + 2)
    PINDROP.rigid_body.kinematic = False; PINDROP.rigid_body.keyframe_insert("kinematic", frame=F(T_SNAP) + 3)
    scene.rigidbody_world.substeps_per_frame = 20
except Exception as e: print("kinematic keys skipped", e)
bake_loc(PINDROP, lambda t: tuple(PIN0 + Vector((0.0, -0.5 * ease((t - T_SNAP) / 0.08), 0.3 * ease((t - T_SNAP) / 0.08)))))

# ================= particles: sparks at the fault (x2) and at the breaker trip =================
EMITTERS = []
def spark(name, loc, a, b, n):
    e = obj_from(name, sphere_mesh(name + "Mesh", 0.5, 1), None, tuple(loc))
    pm = fx.particles(e, "sparks", F(a), F(b), count=n)
    if pm:
        ps = pm.particle_system.settings; ps.particle_size = 0.18; ps.normal_factor = 60.0; ps.lifetime = 10; ps.factor_random = 1.0
    windows(e, [(a - 0.05, b + 0.6)]); EMITTERS.append(e)
spark("SparkFault1", E1, C["touches"] + 0.1, C["case2"] + 0.5, 140)
spark("SparkFault2", E1, C["spikes2"] - 0.1, C["spikes2"] + 0.5, 90)
spark("SparkTrip", (-134.6, 3.5, ZH), T_TRIP, T_TRIP + 0.25, 80)
spark("SparkSnap", (OX, PULL - 0.3, OZ + 0.85), T_SNAP, T_SNAP + 0.12, 25)
# Mantaflow: water filling the tub at "washer" (one short shot, laptop bake only)
FL_DOM = box("TubDomain", WCX - 25.5, WCX + 25.5, WCY, WCY + 25.5, 16.5, 72.0, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("FillInflow", sphere_mesh("FillInMesh", 2.0), None, (WCX - 14.0, WCY + 12.0, 68.0)); FL_IN.display_type = "WIRE"
T_FL0, T_FL1 = C["washer"] - 0.2, C["washer"] + 2.4
fx.fluid_domain(FL_DOM, FL_IN, eff=[TUB, AGI], res=56, start=F(T_FL0), end=F(T_FL1), cache_dir=os.path.join(HERE, "cache_fluid"))
FLUID_BAKE = "--bake-fluid" in ARGS
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try:
        mw, _, _ = water_sec("FillSimWater"); FL_DOM.data.materials.append(mw); windows(FL_DOM, [(T_FL0, T_FL1)])
        windows(WATER, [(0, T_FL0), (T_FL1, DUR)])
    except Exception as e: print("fluid material skipped", e)
# water swirl (no-bake fallback): the water section bobs slightly while filling
bake_scale(WATER, lambda t: (1, 1, 1.0 - 0.25 * (1 - ease((t - T_FL0) / (T_FL1 - T_FL0))) if T_FL0 <= t < T_FL1 else 1.0))

# ================= old-home set (B10): plaster wall, metal box, two cloth wires, empty ground screw =================
OXO, OZO = 700.0, 110.0
box("OldFloor", 600, 800, -200, 12, -3, 0, M_FLOOR)
for nm, (x0, x1, z0, z1) in {"PlasL": (600, OXO - 5.5, 0, 240), "PlasR": (OXO + 5.5, 800, 0, 240), "PlasB": (OXO - 5.5, OXO + 5.5, 0, OZO - 9.0), "PlasT": (OXO - 5.5, OXO + 5.5, OZO + 9.0, 240)}.items():
    o = box(nm, x0, x1, 0, 2.2, z0, z1, [M_PLASTER, M_LATH])
    for f in o.data.polygons:
        if abs(f.normal.y) < 0.5: f.material_index = 1
box("OldBack", 600, 800, 9.0, 10.5, 0, 240, M_LATH)
box("OldBaseboard", 600, 800, -1.6, 0, 0, 12, M_LATH)
open_box("OldBox", OXO - 3.2, OXO + 3.2, 0.3, 8.0, OZO - 7.4, OZO + 7.4, 0.35, M_OLDBOX, open_=("front", "left"))
OLDREC = receptacle("OldRec", OXO, OZO)
tube("OldHot", [(OXO + 1.0, 5.0, 160.0), (OXO + 1.0, 5.0, OZO + 8.0), (OXO + 2.6, 4.0, OZO + 4.0), (OXO + 2.2, 1.5, OZO)], 0.36, M_CLOTHB, seg=10)
tube("OldNeutral", [(OXO - 1.0, 5.8, 160.0), (OXO - 1.0, 5.8, OZO + 8.0), (OXO - 2.6, 4.0, OZO + 4.0), (OXO - 2.2, 1.5, OZO)], 0.36, M_CLOTHW, seg=10)
OLDRING = torus("EmptyGroundRing", 1.0, 0.16, M_REDR, (OXO, -0.6, OZO - 5.6)); OLDRING.rotation_euler = (math.radians(90), 0, 0)
windows(OLDRING, [(C["no"] - 0.05, C["have"] - 0.05)])
# plug-in tester (generic yellow, three lamps), slides into the lower outlet
TEST_P = empty("TesterPivot")
TST = [par(rbox("TesterBody", OXO - 2.3, OXO + 2.3, -6.8, -0.62, OZO - 4.4, OZO + 0.6, 0.6, M_TESTER), TEST_P)]
for k, (m_, xx) in enumerate(((M_LAMPA, -1.3), (M_LAMPB, 0.0), (M_LAMPC, 1.3))):
    TST.append(par(cyl(f"TesterLamp{k}", 0.45, 0.4, "Y", (OXO + xx, -6.9, OZO - 0.6), m_, seg=16), TEST_P))
TST.append(par(box("TesterBladeH", OXO + 0.56, OXO + 0.72, -0.62, 1.2, OZO - 1.75, OZO - 1.05, M_PRONG), TEST_P))
TST.append(par(box("TesterBladeN", OXO - 0.76, OXO - 0.60, -0.62, 1.2, OZO - 1.75, OZO - 0.9, M_PRONG), TEST_P))
TST.append(par(cyl("TesterPin", 0.24, 1.9, "Y", (OXO, 0.33, OZO - 2.55), M_PRONG, seg=16), TEST_P))
T_TEST = C["plugin"]
bake_loc(TEST_P, lambda t: (0, -14.0 * (1 - ease((t - T_TEST) / 0.45)), 0))
windows(TEST_P, [(T_TEST - 0.1, DUR)])
glow(B_LAMPA, hard([(0, 0.0), (T_TEST + 0.5, 0.0), (T_TEST + 0.55, 6.0)]))
glow(B_LAMPB, hard([(0, 0.0), (T_TEST + 0.5, 0.0), (T_TEST + 0.55, 6.0)]))
glow(B_LAMPC, [(0, 0.0)])                                          # one lamp stays dark (generic: "shows it", no pattern claimed)

# ================= lights + world =================
fx.hdri("interior", strength=0.2, rotation_deg=120.0, show_background=False)       # light only: the bundled plate is never on screen
fx.glare(threshold=1.2, strength=0.35, size=6)
LS = float(arg("--light", "1.0"))
_, KEY = area("Key", (-180, -420, 330), 500, 8.0e5 * LS, (1.0, 0.97, 0.92), (-60, 0, 110))
area("Fill", (120, -300, 160), 300, 1.5e5 * LS, (0.85, 0.92, 1.0), (20, 0, 90))
_, WIN = area("WallBay", (-80, -90, 140), 220, 8.0e4 * LS, (1.0, 0.95, 0.88), (-80, 6, 130))
area("WasherTop", (50, -130, 200), 120, 1.0e5 * LS, (1.0, 0.98, 0.95), (46, -30, 60))
area("WasherInside", (60, -120, 40), 120, 6.0e4 * LS, (0.95, 0.97, 1.0), (40, -25, 20))
_, RL = point("LiveRed", (40, -60, 50), 0.0, RED, 20)
light_keys(RL, hard([(0, 0.0), (C["live"], 0.0), (C["live"] + 0.2, 4.0e4 * LS), (T_TRIP, 4.0e4 * LS), (T_TRIP + 0.3, 0.0),
                    (C["spikes2"], 0.0), (C["spikes2"] + 0.2, 3.0e4 * LS), (C["thats"] - 0.1, 3.0e4 * LS), (C["thats"], 0.0)]))
area("OldKey", (OXO - 80, -260, 240), 300, 4.0e5 * LS, (1.0, 0.93, 0.80), (OXO, 0, 110))
area("OldFill", (OXO + 60, -80, 110), 80, 2.0e4 * LS, (0.85, 0.92, 1.0), (OXO, 0, 108))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 20000
WIDE = ((-40, -400, 140), (-45, 0, 112), 28)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (2, -34, 104), (OX, 0, OZ - 2.4), 45),                                       # hook: the round hole glows
    (C["keeping"], (6, -50, 104), (OX + 6, -6, OZ - 6), 40),                            # pull back: the washer's steel edge
    (C["behind"], (-12, -110, 128), (-12, 5, 128), 34, "cut"),                          # follow the bare copper wire...
    (C["breaker"], (-128, -104, 138), (-138, 5, 140), 34),                              # ... to the panel
    (C["and"], (-60, -330, 140), (-70, 0, 122), 30, "cut"),                             # wide: the wire isn't there
    (C["your3"], (-16, -42, 120), (OX, 3, OZ + 4), 40, "cut"),                          # three wires at the box
    (C["the3"], (-62, -200, 140), (-62, 4, 136), 32, "cut"),                            # hot in
    (C["the5"], (OX, -24, OZ + 2), (OX, 0, OZ + 0.5), 45, "cut"),                       # the wider slot
    (C["back2"], (-70, -190, 140), (-70, 4, 134), 32, "cut"),                           # back to the panel
    (C["the8"], (-24, -110, 124), (-22, 4, 124), 34, "cut"),                            # the ground carries nothing
    (C["in4"], (34, -175, 62), (42, -35, 50), 30, "cut"),                               # the washer
    (C["the9"], (-8, -150, 90), (6, -10, 94), 32, "cut"),                               # metal case -> third prong
    (C["now"], (22, -92, 9), (26, -24, 9), 32, "cut"),                                # the loose hot wire
    (C["the11"], (22, -270, 84), (42, -35, 54), 30, "cut"),                             # the whole case is live
    (C["volts"] + 0.6, (26, -240, 82), (42, -35, 54), 30),
    (C["with"], (-20, -240, 96), (10, -12, 82), 30, "cut"),                             # a short, easy path
    (C["through"], (-14, -42, 116), (OX, -2, OZ + 1), 40, "cut"),                       # through the prong
    (C["down"], (-60, -170, 136), (-60, 4, 138), 32, "cut"),                            # down the bare wire
    (C["where"], (-134, -60, 124), (-134, 6, 122), 38, "cut"),                          # ground joins neutral
    (C["almost"], (-40, -380, 132), (-45, 0, 108), 28, "cut"),                          # the whole loop, spikes
    (C["the18"], (-128, -36, 156), (-135, 5, 152), 40, "cut"),                          # the breaker trips
    (C["power2"], (-40, -360, 130), (-45, 0, 108), 28, "cut"),                          # power off
    (C["without"], (-20, -240, 122), (-20, 0, 112), 30, "cut"),                         # without a ground
    (C["the19"], (30, -210, 82), (42, -35, 58), 30, "cut"),                             # the case just sits there, live
    (C["thats"] - 0.01, (36, -160, 78), (44, -35, 60), 30),
    (C["thats"], (-18, -42, 116), (OX, -6, OZ + 1), 40, "cut"),                         # snap off the third prong
    (C["and6"], (OXO - 10, -70, 118), (OXO, 0, OZO), 35, "cut"),                        # older homes: no ground wire
    (C["a11"], (OXO - 12, -48, 112), (OXO, -3, OZO - 1), 38, "cut"),                    # the plug-in tester
    (C["have"], *WIDE, "cut"),                                                          # CTA
    (DUR, (-35, -470, 150), (-45, 0, 112), 28),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0, min(22.0, 0.12 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("GoldLine", "RedRing", "BeadCyan", "BeadRedHot", "GroundGhost"):
        try: o_.visible_shadow = False
        except Exception: pass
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
else: fx.bake_rigid(max(1, F(T_SNAP) - 10), min(FRAMES, F(C["and6"]) + 5))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
AP = {"hole": (OX, -0.5, OZ - 2.55), "outlet": (OX, -0.5, OZ + 3.6), "slot": (OX - 0.63, -0.5, OZ - 1.3), "hotslot": (OX + 0.64, -0.5, OZ - 1.3),
      "hotwire": (-60.0, 3.5, ZH), "neutralwire": (-60.0, 5.0, ZN), "groundwire": (-60.0, 6.8, ZG), "groundbox": (OX, 6.8, 128.0),
      "panel": (-141.0, 4.0, 186.0), "breaker": (-134.6, 3.0, ZH), "bond": (-128.8, 5.4, 110.6), "nbar": (-127.5, 5.0, 132.0),
      "case": (46.0, -40.0, 88.0), "cabwall": (12.4, -30.0, 40.0), "loose": tuple(E1), "motor": (46.0, -26.0, 13.0), "gscrew": tuple(SG),
      "plug": (OX, -4.2, OZ + 2.0), "pin": (OX, 0.33 + PULL, OZ + 0.85), "cord": (6.0, -10.0, 103.0), "washer": (46.0, -40.0, 95.0),
      "oldhole": (OXO, -0.5, OZO - 5.6), "oldoutlet": (OXO, -0.5, OZO + 3.6), "tester": (OXO, -7.0, OZO - 0.6)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "gold_run": RR(C["bare"], C["and"]), "ground_gone": RR(*T_NOGND[0]),
          "ground_gone2": RR(*T_NOGND[1]), "normal": RR(C["the3"], C["wrong"] + 0.4), "fill": RR(T_FL0, T_FL1), "loose": RR(C["works"], C["case2"] - 0.1),
          "touch": round(C["case2"] - 0.1, 3), "live": round(C["live"], 3), "fault_run": RR(C["with"], T_TRIP), "bond": round(C["joins"], 3),
          "spike": round(T_SPIKE, 3), "trip": round(T_TRIP, 3), "touch2": round(C["spikes2"], 3), "pulse": RR(C["spikes2"], C["thats"]),
          "pull": round(T_PULL, 3), "snap": round(T_SNAP, 3), "pin_land": round(T_SNAP + 0.5, 3), "tester": round(T_TEST + 0.45, 3), "lamps": round(T_TEST + 0.55, 3)}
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
