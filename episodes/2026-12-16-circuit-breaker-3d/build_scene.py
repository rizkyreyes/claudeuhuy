# Inside a tripped circuit breaker (3d-75): "When your breaker trips, nothing broke."
# Three stations, cut between: (R) a room corner at the origin: back wall cut open (studs + the cable inside it), a 1,500 W space
# heater on outlet 1, a microwave on the counter on outlet 2, and the breaker panel with its door open (one breaker trips; a bigger
# breaker drops = rigid). (B) a giant generic US thermal-magnetic breaker cut in half at x = BX (line stab, fixed + moving contact,
# arm on a pivot, spring, latch + trip bar, coil with plunger, bimetal strip of two metals, load lug, arc chute plates, handle).
# (O) an outlet box macro at x = OX: the loose hot wire touches the bare ground, sparks (the short circuit).
# Illustrative, 1 unit = 1 cm (the breaker and the outlet box not to scale). Generic parts, no brand, no text, no people.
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

# ---------- event times (all from words) ----------
T_PTRIP = cue("trips") + 0.10                 # hook: the panel breaker flips to the middle
T_CONT = cue("contacts")
OPEN_IV = [(cue("bent") - 0.05, cue("power") - 0.04),          # hook teaser: the hot strip bends, contacts snap
           (cue("snaps"), cue("thats") - 0.04),                # overload trip
           (cue("trips2") + 0.25, cue("the7") - 0.04),          # "a big one trips faster"
           (cue("fly"), cue("on2") - 0.04),                    # short circuit trip (arc beat inside)
           (cue("still"), DUR + 1)]                            # trip-free: handle held ON, still trips
T_HOLD = cue("hold")
T_ARC0, T_DRIVE, T_SPLIT, T_SNUFF, T_ARC1 = cue("arc") - 0.12, cue("driven"), cue("splits") - 0.25, cue("snuffs"), cue("out") + 0.15
T_TOUCH = cue("touches")
T_YANK = cue("yanks")
T_DROP = cue("swap") - 0.05
def opened(t):
    v = 0.0
    for a, b in OPEN_IV:
        if a <= t < b: v = max(v, ease((t - a) / 0.10))
    return v
def heat(t):
    """bimetal heat/curl 0..1"""
    if iv(t, cue("a") - 0.3, cue("power") - 0.04): return 0.35 + 0.65 * smooth_step(t, cue("a"), cue("bent") - cue("a"))
    if iv(t, cue("the3") - 0.1, cue("thats") - 0.04):
        h = 0.65 * smooth_step(t, cue("warms"), cue("faster") - cue("warms")) + 0.35 * smooth_step(t, cue("so"), cue("curls") + 0.2 - cue("so"))
        return h
    if iv(t, cue("small") - 0.1, cue("the7") - 0.04):
        return 0.55 * smooth_step(t, cue("small"), cue("a12") - cue("small")) + 0.45 * smooth_step(t, cue("big"), cue("trips2") + 0.25 - cue("big"))
    return 0.0
def plunger(t):
    if iv(t, T_YANK - 0.05, cue("on2") - 0.04): return smooth_step(t, T_YANK, 0.14)
    return 0.0
def bar_off(t):
    """trip bar slides left (-x) when the bent strip or the plunger pushes it."""
    return min(0.0, 0.2 - 6.0 * heat(t), -4.0 * plunger(t))
def handle_ang(t):
    """macro handle: ON -30 deg, tripped (middle) 0. Trip-free beat: held ON by the arrow."""
    if t >= cue("still") - 0.05: return DEG(-30)
    for a, b in OPEN_IV:
        if a <= t < b: return DEG(-30) * (1 - smooth_step(t, a + 0.06, 0.12))
    return DEG(-30)

# ================= materials =================
M_PLAS, B_PLAS = mat("Housing", (0.20, 0.215, 0.24), rough=0.45)
M_CUTF, B_CUTF = mat("HousingCut", (0.78, 0.80, 0.84), rough=0.35, emit_rgb=(1, 1, 1)); B_CUTF.inputs["Emission Strength"].default_value = 0.08
M_CU, B_CU = mat("Copper", (0.95, 0.52, 0.30), rough=0.28, metallic=1.0, emit_rgb=ELEC)
M_AG, B_AG = mat("ContactSilver", (0.86, 0.87, 0.90), rough=0.2, metallic=1.0, emit_rgb=ELEC)
M_STEEL, B_STEEL = mat("Steel", (0.62, 0.64, 0.68), rough=0.32, metallic=1.0, emit_rgb=CYAN)
M_BRASS, B_BRASS = mat("BimetalHigh", (0.88, 0.58, 0.26), rough=0.3, metallic=1.0, emit_rgb=HEAT)
M_INVAR, B_INVAR = mat("BimetalLow", (0.58, 0.60, 0.64), rough=0.3, metallic=1.0, emit_rgb=HEAT)
M_COIL, B_COIL = winding_mat("CoilWire", (0.95, 0.50, 0.26), 2.2, CYAN)
M_PLATE, B_PLATE = mat("ArcPlate", (0.42, 0.43, 0.46), rough=0.4, metallic=1.0, emit_rgb=ARCC)
M_SPRING, B_SPRING = mat("Spring", (0.74, 0.76, 0.80), rough=0.25, metallic=1.0)
M_HANDLE, B_HANDLE = mat("Handle", (0.08, 0.08, 0.09), rough=0.5)
M_LATCH, B_LATCH = mat("Latch", (0.70, 0.72, 0.76), rough=0.3, metallic=1.0, emit_rgb=GOLD)
M_ELEC = emit_mat("Electron", ELEC, 9.0)[0]
M_HOTE = emit_mat("ElectronHot", HOTW, 16.0)[0]
M_ARC, B_ARC = emit_mat("Arc", ARCC, 40.0)
M_FIELD, E_FIELD, X_FIELD = ghost_mat("Field", CYAN, 0.0)
M_ARROW, B_ARROW = emit_mat("Arrow", GOLD, 6.0)
M_BACKD = mat("Backdrop", (0.035, 0.04, 0.05), rough=0.8)[0]
M_DRY, B_DRY = mat("Drywall", (0.70, 0.68, 0.64), rough=0.85)
M_DRYC = mat("DrywallCut", (0.95, 0.94, 0.90), rough=0.9)[0]
M_STUD = mat("Stud", (0.78, 0.62, 0.42), rough=0.7, noise=0.3)[0]
M_FLOOR = mat("Floor", (0.42, 0.30, 0.20), rough=0.5, noise=0.05)[0]
M_CABLE, B_CABLE = mat("Cable", (0.93, 0.83, 0.42), rough=0.55, emit_rgb=HEAT)
M_PANEL = mat("PanelSteel", (0.55, 0.57, 0.60), rough=0.35, metallic=0.8)[0]
M_PANELIN = mat("PanelInside", (0.25, 0.26, 0.28), rough=0.5, metallic=0.5)[0]
M_BRK = mat("BreakerBody", (0.10, 0.10, 0.11), rough=0.45)[0]
M_OURS, B_OURS = mat("OurBreaker", (0.10, 0.10, 0.11), rough=0.45, emit_rgb=GOLD)
M_HEATER = mat("HeaterBody", (0.86, 0.86, 0.84), rough=0.35)[0]
M_GRILL, B_GRILL = mat("HeaterGrill", (0.15, 0.10, 0.08), rough=0.4, emit_rgb=(1.0, 0.36, 0.08))
M_COUNTER = mat("Counter", (0.30, 0.32, 0.35), rough=0.25)[0]
M_CAB = mat("Cabinet", (0.92, 0.91, 0.88), rough=0.5)[0]
M_MW = mat("MicrowaveBody", (0.12, 0.12, 0.13), rough=0.3, metallic=0.6)[0]
M_MWWIN, B_MWWIN = mat("MicrowaveWindow", (0.02, 0.02, 0.02), rough=0.15, emit_rgb=(1.0, 0.78, 0.45))
M_PLATEO = mat("OutletPlate", (0.95, 0.95, 0.93), rough=0.35)[0]
M_CORD = mat("Cord", (0.06, 0.06, 0.06), rough=0.6)[0]
M_BLUEBOX = mat("OutletBox", (0.10, 0.30, 0.85), rough=0.4)[0]
M_BLACKW = mat("HotWire", (0.05, 0.05, 0.05), rough=0.4)[0]
M_WHITEW = mat("NeutralWire", (0.92, 0.92, 0.90), rough=0.4)[0]
M_BARE, B_BARE = mat("BareCopper", (0.95, 0.55, 0.32), rough=0.25, metallic=1.0, emit_rgb=HOTW)
M_SOOT = mat("Soot", (0.03, 0.03, 0.03), rough=0.9)[0]
M_BIG = mat("BigBreaker", (0.10, 0.10, 0.11), rough=0.45)[0]

# ================= (R) the room: back wall cut open, heater, counter + microwave, panel =================
WT = 14.0                                     # wall thickness (front face y = 0, room at y < 0)
box("Floor", -260, 320, -520, WT, -2, 0, M_FLOOR)
box("SideWallL", -262, -250, -520, WT, 0, 300, M_DRY)
HOLE = (-100, 112, 55, 102)                   # x0, x1, z0, z1: drywall removed (the cable inside the wall)
for nm, x0, x1, z0, z1 in (("DryL", -250, HOLE[0], 0, 300), ("DryR", HOLE[1], 320, 0, 300),
                           ("DryB", HOLE[0], HOLE[1], 0, HOLE[2]), ("DryT", HOLE[0], HOLE[1], HOLE[3], 300)):
    if nm == "DryR":                          # leave the panel opening
        box(nm + "a", x0, 122, 0, 1.3, z0, z1, M_DRY); box(nm + "b", 170, x1, 0, 1.3, z0, z1, M_DRY)
        box(nm + "c", 122, 170, 0, 1.3, 0, 108, M_DRY); box(nm + "d", 122, 170, 0, 1.3, 184, 300, M_DRY)
    else: box(nm, x0, x1, 0, 1.3, z0, z1, M_DRY)
box("WallBack", -250, 320, WT - 1.3, WT, 0, 300, M_DRYC)
for k, x in enumerate((-96, -56, -16, 24, 64, 104)):
    box(f"Stud{k}", x - 2, x + 2, 1.3, WT - 1.3, 0, 300, M_STUD)
box("Baseboard", -250, 320, -1.2, 0, 0, 9, M_CAB)
# cable inside the wall (glows with heat), outlets on the drywall
CAB_PTS = [(146, 7, 112), (146, 7, 78), (95, 7, 78), (40, 7, 78), (-70, 7, 78), (-70, 7, 42)]
CABLE, _ = tube("Cable", CAB_PTS, 0.9, M_CABLE, seg=12)
CABLE2, _ = tube("CableB", [(95, 7, 78), (95, 7, 104)], 0.9, M_CABLE, seg=12)
O1, O2 = Vector((-70, 0, 36)), Vector((95, 0, 110))
for nm, o in (("Outlet1", O1), ("Outlet2", O2)):
    rbox(nm, o.x - 3.5, o.x + 3.5, -0.6, 0.2, o.z - 6, o.z + 6, 0.5, M_PLATEO)
# space heater (generic oil-free ceramic box), cord to outlet 1
HX, HY = -62.0, -42.0
rbox("Heater", HX - 18, HX + 18, HY - 10, HY + 10, 2, 56, 3.0, M_HEATER)
for k in range(7):
    box(f"HeaterBar{k}", HX - 13, HX + 13, HY - 10.6, HY - 9.6, 12 + k * 5.2, 14.2 + k * 5.2, M_GRILL)
box("HeaterFeetL", HX - 16, HX - 10, HY - 12, HY + 12, 0, 2, M_CORD); box("HeaterFeetR", HX + 10, HX + 16, HY - 12, HY + 12, 0, 2, M_CORD)
tube("HeaterCord", [(HX + 14, HY + 10, 6), (HX + 18, -14, 1), (-74, -4, 1), (-72, -2, 30), (O1.x, -1.2, O1.z - 2)], 0.45, M_CORD, seg=8)
# counter + microwave, cord to outlet 2
box("Cabinet", 10, 112, -60, -1, 0, 86, M_CAB); box("Countertop", 8, 114, -64, 0, 86, 90, M_COUNTER)
MW = Vector((52, -30, 90))
rbox("Microwave", MW.x - 24, MW.x + 24, MW.y - 17, MW.y + 17, MW.z, MW.z + 30, 1.5, M_MW)
box("MWWindow", MW.x - 20, MW.x + 8, MW.y - 17.4, MW.y - 16.8, MW.z + 5, MW.z + 25, M_MWWIN)
tube("MWCord", [(MW.x + 20, MW.y + 17, MW.z + 4), (90, -2, 92), (O2.x, -1.2, O2.z - 2)], 0.4, M_CORD, seg=8)
# the panel: steel box in the wall, door open, 2 x 6 breakers; ours = right column, row 3
PNL = Vector((146, 0, 146))
box("PanelBack", 124, 168, 10, 11, 108, 184, M_PANELIN)
for nm, a in (("PanelL", (122, 124, 0, 11, 108, 184)), ("PanelR", (168, 170, 0, 11, 108, 184)),
              ("PanelB", (122, 170, 0, 11, 106, 108)), ("PanelT", (122, 170, 0, 11, 184, 186))):
    box(nm, *a, M_PANEL)
box("Deadfront", 122, 170, -0.6, 0.4, 106, 186, M_PANEL)        # trim with the breaker window (gaps faked by the breakers in front)
DOOR = empty("DoorHinge", (122, -0.6, 146))
dr = box("Door", 0, 48, -0.8, 0, -40, 40, M_PANEL); par(dr, DOOR); DOOR.rotation_euler = (0, 0, DEG(-115))
BRK_HANDLES = []
for col, cx in enumerate((136, 156)):
    for row in range(6):
        cz = 172 - row * 11
        ours = (col == 1 and row == 2)
        box(f"Brk{col}{row}", cx - 8, cx + 8, -2.2, 0, cz - 4.5, cz + 4.5, M_OURS if ours else M_BRK)
        hp = empty(f"BrkHandle{col}{row}", (cx, -2.2, cz))
        hb = box(f"BrkLever{col}{row}", -0.9, 0.9, -3.0, 0, -2.6, 2.6, M_HANDLE); par(hb, hp)
        hp.rotation_euler = (0, 0, DEG(-22 if col == 0 else 22))
        if ours: OURS_H = hp
def panel_handle(t):                          # our breaker in the panel: right column, ON = lever toward the centre (-22 deg)
    if t < T_PTRIP: return DEG(-22)
    if t < cue("power"): return DEG(-22) + DEG(22) * smooth_step(t, T_PTRIP, 0.08)
    if t < cue("on2"): return DEG(-22)
    if t < cue("off"): return 0.0
    if t < cue("on3"): return DEG(22) * smooth_step(t, cue("off"), 0.15)
    return DEG(22) - DEG(44) * smooth_step(t, cue("on3"), 0.15)
bake_rot(OURS_H, lambda t: (0, 0, panel_handle(t)))
glow(B_OURS, [(0, 0.0), (cue("on2") - 0.05, 0.0), (cue("on2") + 0.2, 0.6), (cue("you") - 0.05, 0.6), (cue("you"), 0.0)])
# heat in the cable (stake), current to the heater; cyan "protected" glow at the end
glowc(B_CABLE, [(0, 0.0, HEAT), (cue("to") - 0.05, 0.0, HEAT), (cue("to") + 0.6, 2.2, HEAT), (cue("power") - 0.05, 2.2, HEAT), (cue("power"), 0.0, HEAT),
                (cue("add") + 0.3, 0.0, HEAT), (cue("much") + 0.2, 1.6, HEAT), (cue("the3") - 0.05, 1.6, HEAT), (cue("the3"), 0.0, HEAT),
                (cue("protects") - 0.05, 0.0, CYAN), (cue("protects") + 0.4, 1.4, CYAN), (DUR, 1.4, CYAN)])
glow(B_GRILL, [(0, 4.0), (T_PTRIP - 0.03, 4.0), (T_PTRIP + 0.25, 0.0), (cue("fifteenhundredwatt") - 0.05, 0.0), (cue("fifteenhundredwatt") + 0.5, 4.0), (DUR, 4.0)])
glow(B_MWWIN, [(0, 0.0), (cue("microwave") - 0.02, 0.0), (cue("microwave") + 0.15, 3.0), (cue("the3") - 0.05, 3.0), (cue("the3"), 0.0)])
RP = Path([Vector(p) + Vector((0, -2.0, 0)) for p in CAB_PTS])
beads("RoomE", RP, 14, 0.9, M_ELEC, [(cue("fifteenhundredwatt"), cue("add"))], 22.0)
beads("RoomE2", RP, 30, 0.9, M_ELEC, [(cue("add"), cue("the3"))], 60.0)
# the bigger breaker that drops (rigid body)
BIG = rbox("BigBreaker", -14, 14, -8, 8, -20, 20, 1.2, M_BIG); BIG.location = (150, -34, 200); BIG.rotation_euler = (DEG(10), DEG(25), DEG(-15))
bl_ = box("BigLever", -3, 3, -14, -8, -6, 6, M_HANDLE); par(bl_, BIG)
FLOORCOL = box("FloorCollider", -260, 320, -520, 0, -10, 0, None); FLOORCOL.hide_render = True; FLOORCOL.display_type = "WIRE"
WALLCOL = box("WallCollider", -260, 320, 0, 20, 0, 300, None); WALLCOL.hide_render = True; WALLCOL.display_type = "WIRE"
fx.rigid([BIG], passive=[FLOORCOL, WALLCOL], mass=0.3, friction=0.6, bounce=0.25)
windows(BIG, [(T_DROP, cue("has") - 0.05)])
T_RIG0 = T_DROP

# ================= (B) the giant breaker, cut in half (back half kept, parts at y 0..10, camera at -y) =================
def BV(x, z, y=0.0): return Vector((BX + x, y, z))
HB = 10.0                                     # housing depth kept (y 0..HB)
# housing: back plate + walls around the outline (illustrative shape)
box("HousingBack", BX - 44, BX + 44, HB, HB + 2.5, 0, 104, M_PLAS)
for nm, a in (("HWallL", (-44, -41, 0, 104)), ("HWallR", (41, 44, 0, 104)), ("HWallB", (-44, 44, 0, 3)), ("HWallT1", (-44, -8, 101, 104)), ("HWallT2", (8, 44, 101, 104))):
    o = box(nm, BX + a[0], BX + a[1], 0, HB, a[2], a[3], [M_PLAS])
for nm, a in (("HRib1", (-41, -20, 64, 66)), ("HRib2", (22, 41, 64, 66))):
    box(nm, BX + a[0], BX + a[1], 2, HB, a[2], a[3], M_PLAS)
box("CutRimL", BX - 44, BX - 41, -0.15, 0, 0, 104, M_CUTF); box("CutRimR", BX + 41, BX + 44, -0.15, 0, 0, 104, M_CUTF)
box("CutRimB", BX - 44, BX + 44, -0.15, 0, 0, 3, M_CUTF)
box("CutRimT1", BX - 44, BX - 8, -0.15, 0, 101, 104, M_CUTF); box("CutRimT2", BX + 8, BX + 44, -0.15, 0, 101, 104, M_CUTF)
box("Backdrop", BX - 600, BX + 600, 400, 402, -300, 500, M_BACKD)
box("BackFloor", BX - 600, BX + 600, -400, 402, -42, -40, M_BACKD)
# line stab (power in) bottom-left + copper bar up to the fixed contact
box("LineClip", BX - 36, BX - 24, 1, 9, 3, 12, M_CU)
bm = bmesh.new(); add_bar(bm, BV(-29, 11, 5), BV(-29, 36, 5), 2.4); add_bar(bm, BV(-30.2, 36, 5), BV(-19, 36, 5), 2.4); LINEBAR = mesh_obj("LineBar", bm, M_CU)
box("FixedContact", BX - 22, BX - 16.5, 1.8, 8.2, 37.2, 38.6, M_AG)
# moving arm on its pivot (rotation about +Y opens it: the contact end lifts)
PIV = BV(6, 46, 0)
ARM = empty("ArmPivot", tuple(PIV))
bm = bmesh.new(); add_bar(bm, (0, 4, 0), (-25, 4, -6), 2.6); add_cyl(bm, 2.4, 8.0, "Y", (0, 5, 0), seg=20)
arm = mesh_obj("Arm", bm, M_CU); par(arm, ARM)
mc = box("MovingContact", -28, -22.5, 1.8, 8.2, -7.4, -6.0, M_AG); par(mc, ARM)
bake_rot(ARM, lambda t: (0, DEG(28) * opened(t), 0))
# spring: housing anchor -> a point on the arm (stretched helix, rebuilt as a unit spring + per-frame transform)
SP_A = BV(-12, 82, 5)
def helix_bm(turns, r, wire, n=160, h=1.0):
    bm = bmesh.new(); pts = [Vector((r * math.cos(2 * math.pi * turns * i / n), r * math.sin(2 * math.pi * turns * i / n), h * i / n)) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]): add_seg(bm, a, b, wire, 6)
    return bm
SP_L0 = None
SPRING = None
def arm_pt(local, t):
    a = DEG(28) * opened(t); x, z = local
    return PIV + Vector((x * math.cos(a) + z * math.sin(a), 5, -x * math.sin(a) + z * math.cos(a)))
def spring_xf(t):
    p = arm_pt((-9, -2), t); d = SP_A - p
    q = d.to_track_quat("Z", "Y").to_euler()
    return p, q, d.length
vals = [spring_xf(t) for t in TS]
SP_L0 = vals[0][2]
SPRING = mesh_obj("Spring", helix_bm(9, 1.6, 0.35, 180, SP_L0), M_SPRING)
for ax in range(3):
    bake(SPRING, "location", ax, [v[0][ax] for v in vals]); bake(SPRING, "rotation_euler", ax, [v[1][ax] for v in vals])
bake(SPRING, "scale", 0, [1.0] * len(TS)); bake(SPRING, "scale", 1, [1.0] * len(TS)); bake(SPRING, "scale", 2, [v[2] / SP_L0 for v in vals])
# handle on its pivot at the top + link to the latch
HPIV = empty("HandlePivot", tuple(BV(0, 92, 5)))
bm = bmesh.new(); add_box(bm, -3, 3, -4.5, 4.5, 0, 22); add_cyl(bm, 7, 9, "Y", (0, 0, 0), seg=28)
hnd = mesh_obj("Handle", bm, M_HANDLE); par(hnd, HPIV)
bake_rot(HPIV, lambda t: (0, handle_ang(t), 0))
bm = bmesh.new(); add_bar(bm, BV(0, 88, 3), BV(1.5, 63, 3), 1.4); mesh_obj("LinkRod", bm, M_STEEL)
# trip bar (slides along x) + latch (rotates) + cradle stub on the arm
TBAR = empty("TripBar", tuple(BV(0, 0, 0)))
tb = box("TripBarBody", BX + 3, BX + 26.6, 2.0, 8.0, 56, 58.6, M_LATCH); par(tb, TBAR); tb.location = (-BX, 0, 0)
bake_loc(TBAR, lambda t: (BX + bar_off(t), 0, 0))
LPIV = empty("LatchPivot", tuple(BV(1, 62, 0)))
bm = bmesh.new(); add_box(bm, -1.4, 1.4, 2, 8, -7, 3); add_box(bm, -1.4, 4.0, 2, 8, -7, -4.6)
lat = mesh_obj("Latch", bm, M_LATCH); par(lat, LPIV)
bake_rot(LPIV, lambda t: (0, -DEG(25) * clamp01(-bar_off(t) / 3.0), 0))
glow(B_LATCH, [(0, 0.0), (cue("trip") - 0.05, 0.0), (cue("trip") + 0.2, 1.2), (cue("spring") - 0.1, 1.2), (cue("spring") + 0.3, 0.0),
               (cue("hits") - 0.05, 0.0), (cue("hits") + 0.15, 1.2), (cue("fly"), 1.2), (cue("fly") + 0.4, 0.0)])
# braid from the arm to the coil, coil with plunger, strap to the bimetal
tube("Braid", [tuple(BV(8, 47, 5)), tuple(BV(11, 50, 5)), tuple(BV(14, 46, 5)), tuple(BV(14, 43, 5))], 0.9, M_CU, seg=10)
CO = BV(14, 0, 5)
COIL = mesh_obj("Coil", helix_bm(7, 5.0, 0.85, 280, 20.0), M_COIL); COIL.location = (CO.x, CO.y, 22)
COIL.rotation_euler = (0, 0, 0)
# (helix_bm makes z 0..1; scale z = 20 stretches it, the wire stays round enough at 7 turns)
box("CoilFrameL", BX + 6.5, BX + 7.5, 2, 9, 20, 44, M_STEEL); box("CoilFrameR", BX + 20.5, BX + 21.5, 2, 9, 20, 44, M_STEEL)
box("CoilFrameB", BX + 6.5, BX + 21.5, 2, 9, 19, 20.5, M_STEEL)
PLG = cyl("Plunger", 2.6, 22, "Z", (0, 0, 11), M_STEEL, seg=24); PLG.location = (CO.x, CO.y, 24)
bake_loc(PLG, lambda t: (CO.x, CO.y, 24 + 10.0 * plunger(t)))
FIELD = []
for k, (zz, rr) in enumerate(((26, 10), (33, 12), (40, 10))):
    f_ = torus(f"FieldRing{k}", rr, 0.35, M_FIELD, (CO.x, CO.y, zz)); FIELD.append(f_)
    bake_scale(f_, lambda t, k=k: (1.0 + 0.12 * math.sin(9 * t + k),) * 3)
ghost_keys(E_FIELD, X_FIELD, [(0, 0.0, CYAN), (cue("coil") - 0.05, 0.0, CYAN), (cue("magnet") + 0.1, 0.55, CYAN), (cue("fly") + 0.4, 0.55, CYAN), (cue("fly") + 0.8, 0.0, CYAN)])
glowc(B_COIL, [(0, 0.0, CYAN), (cue("coil") - 0.05, 0.0, CYAN), (cue("magnet"), 1.8, CYAN), (cue("fly") + 0.4, 1.8, CYAN), (cue("fly") + 0.8, 0.0, CYAN)])
tube("Strap", [tuple(BV(14, 21, 5)), tuple(BV(20, 16, 5)), tuple(BV(28, 16, 5))], 1.0, M_CU, seg=10)
box("BimetalBase", BX + 24, BX + 32, 1, 9, 12, 19, M_CU)
# the bimetal strip: two bonded layers (high-expansion brass on the +x side), shape key "Curl" bends it toward -x
BM0, BML, BMK = BV(28, 19, 0), 36.0, 0.0094
def strip_layer(name, d0, d1, m_):
    nS, ys = 30, (1.5, 8.5)
    def P(s, d, k):
        if k == 0: return (BM0.x + d, BM0.z + s)
        cx = BM0.x - (1 - math.cos(k * s)) / k; cz = BM0.z + math.sin(k * s) / k
        return (cx + d * math.cos(k * s), cz + d * math.sin(k * s))
    bm = bmesh.new(); grid = []
    for i in range(nS + 1):
        s = BML * i / nS; ring = []
        for d in (d0, d1):
            for y in ys:
                x, z = P(s, d, 0); ring.append(bm.verts.new((x, y, z)))
        grid.append(ring)                      # ring: (d0,y0) (d0,y1) (d1,y0) (d1,y1)
    for i in range(nS):
        a, b = grid[i], grid[i + 1]
        for q in ((0, 1), (1, 3), (3, 2), (2, 0)):
            bm.faces.new([a[q[0]], a[q[1]], b[q[1]], b[q[0]]])
    bm.faces.new([grid[0][0], grid[0][1], grid[0][3], grid[0][2]]); bm.faces.new([grid[-1][0], grid[-1][2], grid[-1][3], grid[-1][1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m_)
    o.shape_key_add(name="Basis"); sk = o.shape_key_add(name="Curl")
    for i in range(nS + 1):
        s = BML * i / nS; j = 0
        for d in (d0, d1):
            for y in ys:
                x, z = P(s, d, BMK); sk.data[i * 4 + j].co = (x, y, z); j += 1
    bake_scalar(o.data.shape_keys, 'key_blocks["Curl"].value', [heat(t) for t in TS])
    return o
BIM_LOW = strip_layer("BimetalLow", -1.3, 0.0, M_INVAR)
BIM_HIGH = strip_layer("BimetalHigh", 0.0, 1.3, M_BRASS)
for b_ in (B_BRASS, B_INVAR):
    glow(b_, [(t, 7.0 * heat(t) ** 1.5) for t in TS[::3]])
# flexible pigtail from the strip tip to the load lug, lug + screw, wire out to the right
tube("Pigtail", [tuple(BV(29.5, 54, 5)), tuple(BV(36, 50, 5)), tuple(BV(37, 30, 5)), tuple(BV(33, 12, 5))], 0.8, M_CU, seg=10)
box("LoadLug", BX + 26, BX + 38, 1, 9, 3, 12, M_CU)
cyl("LugScrew", 2.4, 3, "Y", (BX + 32, -0.4, 7.5), M_STEEL, seg=16)
tube("WireOut", [tuple(BV(36, 7.5, 5)), tuple(BV(46, 7.5, 5)), tuple(BV(70, 2, 5)), tuple(BV(120, -10, 5))], 2.2, M_WHITEW, seg=14)
tube("WireIn", [tuple(BV(-120, -10, 5)), tuple(BV(-70, 2, 5)), tuple(BV(-46, 7.5, 5)), tuple(BV(-36, 7.5, 5))], 2.2, M_BLACKW, seg=14)
# arc chute: stacked steel plates left of the contacts, with soot (scatter)
bm = bmesh.new()
PLATE_Z = [31 + 3.6 * k for k in range(8)]
for z in PLATE_Z: add_box(bm, BX - 40.5, BX - 26.5, 1.0, 9.0, z, z + 1.0)
PLATES = mesh_obj("ArcChute", bm, M_PLATE)
box("ChuteSideL", BX - 41, BX - 40.4, 1, 9, 30, 60, M_PLAS)
SPECK = obj_from("SootSpeck", sphere_mesh("SootSpeckM", 0.16, 1), M_SOOT, (0, 0, -5000))
fx.scatter(PLATES, SPECK, density=0.9, scale_min=0.5, scale_max=1.5, seed=4)
glow(B_PLATE, [(0, 0.0), (T_SPLIT - 0.05, 0.0), (T_SPLIT + 0.2, 0.9), (T_SNUFF, 0.9), (T_ARC1, 0.0)])
# current beads along the conductor path
CUR = [BV(-29, 5, -2.5), BV(-29, 36, -2.5), BV(-19, 37.6, -2.5), BV(-17, 40.5, -2.5), BV(6, 46, -2.5), BV(11, 50, -2.5), BV(14, 44, -2.5)]
for i in range(1, 57):
    a = 2 * math.pi * 7 * i / 56; CUR.append(Vector((CO.x + 5.6 * math.cos(a + math.pi / 2), -2.5 + 0.0, 44 - 22 * i / 56)))
CUR += [BV(20, 16, -2.5), BV(28, 17, -2.5), BV(28, 54, -2.5), BV(36, 50, -2.5), BV(37, 30, -2.5), BV(33, 12, -2.5), BV(46, 7.5, -2.5), BV(90, 0, -2.5)]
CP = Path(CUR)
W_NORM = [(cue("nothing") - 0.05, cue("bent")), (cue("power") - 0.05, cue("snaps") + 0.02), (cue("thats") - 0.05, cue("trips2") + 0.27)]
beads("Cur", CP, 40, 0.75, M_ELEC, W_NORM, 26.0)
beads("CurShort", CP, 90, 0.9, M_HOTE, [(cue("the8") - 0.05, cue("fly") + 0.02)], 150.0)
# the arc: jagged emissive tubes, two flicker variants per stage; split arcs between the plates; sparks
def jag(a, b, bow, n=14, amp=0.9, seed=0):
    rnd = random.Random(seed); a, b = Vector(a), Vector(b); pts = []
    for i in range(n + 1):
        u = i / n; p = a.lerp(b, u) + Vector((-bow * math.sin(math.pi * u), 0, 0))
        if 0 < i < n: p += Vector((rnd.uniform(-amp, amp), rnd.uniform(-0.3, 0.3), rnd.uniform(-amp, amp)))
        pts.append(p)
    return pts
ARC_A = BV(-19, 38.8, 4.5); ARC_B = BV(-19.2, 50.6, 4.5)
ARCS = []
stages = [(T_ARC0, T_DRIVE, 0.0), (T_DRIVE, T_DRIVE + 0.5, 4.0), (T_DRIVE + 0.5, T_DRIVE + 1.0, 8.0), (T_DRIVE + 1.0, T_SPLIT, 12.0)]
for si, (t0, t1, bow) in enumerate(stages):
    for v in range(2):
        bm = bmesh.new(); add_poly(bm, jag(ARC_A, ARC_B, bow, seed=si * 10 + v), 0.42, 6)
        o = mesh_obj(f"Arc{si}{v}", bm, M_ARC)
        wins = []; tt = t0 + v * 2.0 / FPS
        while tt < t1: wins.append((tt, min(t1, tt + 2.0 / FPS))); tt += 4.0 / FPS
        windows(o, wins); ARCS.append(o)
for k, (za, zb) in enumerate(zip(PLATE_Z, PLATE_Z[1:])):
    for v in range(2):
        bm = bmesh.new(); add_poly(bm, jag(BV(-33.5, za + 1.0, 4.5), BV(-33.5, zb, 4.5), 0.0, n=4, amp=0.5, seed=100 + k * 3 + v), 0.3, 6)
        o = mesh_obj(f"ArcSplit{k}{v}", bm, M_ARC)
        wins = []; tt = T_SPLIT + v * 2.0 / FPS
        while tt < T_ARC1: wins.append((tt, min(T_ARC1, tt + 2.0 / FPS))); tt += 4.0 / FPS
        windows(o, wins); ARCS.append(o)
for nm, a, b in (("RunnerArcA", ARC_A, BV(-27, PLATE_Z[0] + 0.5, 4.5)), ("RunnerArcB", ARC_B, BV(-27, PLATE_Z[-1] + 0.5, 4.5))):
    bm = bmesh.new(); add_poly(bm, jag(a, b, 0, n=6, amp=0.5, seed=7), 0.36, 6); o = mesh_obj(nm, bm, M_ARC); windows(o, [(T_SPLIT, T_ARC1)])
glow(B_ARC, [(0, 40.0), (T_SNUFF - 0.05, 40.0), (T_ARC1, 0.0), (T_ARC1 + 0.1, 40.0)])
ARCLIGHT = point("ArcLight", tuple(BV(-24, 44, -8)), 0.0, ARCC, 3.0)
light_keys(ARCLIGHT[1], [(0, 0.0), (T_ARC0 - 0.02, 0.0), (T_ARC0 + 0.05, 6.0e3), (T_SNUFF, 6.0e3), (T_ARC1, 0.0)])
EMITTERS = []
SPK = box("SparkEmitter", BX - 21, BX - 17, -1, 1, 40, 49, None)
pm = fx.particles(SPK, "sparks", F(T_ARC0), F(T_DRIVE + 0.6), count=220)
if pm:
    ps = pm.particle_system.settings; ps.particle_size = 0.22; ps.normal_factor = 60.0; ps.factor_random = 1.0; ps.effector_weights.gravity = 0.15; ps.lifetime = 14
EMITTERS.append(SPK)
# trip-free arrow (holds the handle ON)
bm = bmesh.new(); add_arrow(bm, (0, 0), (-1, -0.3), 16, 5.5); ARROW = mesh_obj("HoldArrow", bm, M_ARROW)
bake_loc(ARROW, lambda t: tuple(BV(11.3 - 4 * smooth_step(t, T_HOLD, 0.3), 117.8 - 1.2 * smooth_step(t, T_HOLD, 0.3), -6)))
windows(ARROW, [(T_HOLD - 0.05, DUR)])

# ================= (O) outlet box macro: the hot wire touches bare ground =================
def OV(x, z, y=0.0): return Vector((OX + x, y, z))
for nm, a in (("ODryL", (-18, -3.3, -16, 16)), ("ODryR", (3.3, 18, -16, 16)), ("ODryB", (-3.3, 3.3, -16, -5.3)), ("ODryT", (-3.3, 3.3, 5.3, 16))):
    box(nm, OX + a[0], OX + a[1], 0, 1.3, a[2], a[3], M_DRY)
for nm, a in (("OBoxBack", (-3.3, 3.3, 6.5, 7.0, -5.3, 5.3)), ("OBoxL", (-3.3, -2.9, 0, 7, -5.3, 5.3)), ("OBoxR", (2.9, 3.3, 0, 7, -5.3, 5.3)),
              ("OBoxB", (-3.3, 3.3, 0, 7, -5.3, -4.9)), ("OBoxT", (-3.3, 3.3, 0, 7, 4.9, 5.3))):
    box(nm, OX + a[0], OX + a[1], a[2], a[3], a[4], a[5], M_BLUEBOX)
box("OBackdrop", OX - 200, OX + 200, 30, 31, -200, 200, M_BACKD)
tube("NeutralW", [tuple(OV(-0.6, 4.6, 6.4)), tuple(OV(-1.4, 2.0, 4.0)), tuple(OV(-2.2, 0.5, 2.0)), tuple(OV(-2.0, -1.5, 1.2))], 0.34, M_WHITEW, seg=10)
GW, _ = tube("GroundW", [tuple(OV(0.6, 4.6, 6.4)), tuple(OV(0.9, 1.5, 4.0)), tuple(OV(-0.4, -1.6, 1.6)), tuple(OV(-0.9, -2.6, -0.1)), tuple(OV(-2.0, -3.6, 0.6))], 0.12, M_BARE, seg=10)
HOTP = empty("HotWirePivot", tuple(OV(-1.5, 4.0, 5.5)))
hw, _ = tube("HotW", [(0, 0, 0), (0.5, -3.0, -1.0), (1.5, -5.0, -3.0), (2.5, -5.4, -4.5)], 0.34, M_BLACKW, seg=10); par(hw, HOTP)
he, _ = tube("HotEnd", [(2.5, -5.4, -4.5), (3.3, -5.6, -5.6)], 0.12, M_BARE, seg=10); par(he, HOTP)
bake_rot(HOTP, lambda t: (0, DEG(25) * smooth_step(t, T_TOUCH, 0.12), 0))
glow(B_BARE, [(0, 0.0), (T_TOUCH + 0.08, 0.0), (T_TOUCH + 0.14, 8.0), (cue("current") + 0.4, 2.0), (cue("the8") - 0.05, 2.0), (cue("the8"), 0.0)])
SPK2 = box("SparkEmitterO", OX - 1.3, OX - 0.5, -0.4, 0.4, -2.9, -2.1, None)
pm2 = fx.particles(SPK2, "sparks", F(T_TOUCH + 0.1), F(T_TOUCH + 1.4), count=160)
if pm2:
    ps = pm2.particle_system.settings; ps.particle_size = 0.05; ps.normal_factor = 12.0; ps.factor_random = 1.0; ps.effector_weights.gravity = 0.25; ps.lifetime = 14
EMITTERS.append(SPK2)
FLASH = point("ShortFlash", tuple(OV(-0.9, -2.5, -3)), 0.0, (1.0, 0.85, 0.6), 0.5)
light_keys(FLASH[1], [(0, 0.0), (T_TOUCH + 0.1, 0.0), (T_TOUCH + 0.15, 400.0), (T_TOUCH + 0.5, 60.0), (cue("the8") - 0.05, 60.0), (cue("the8"), 0.0)])

# ================= lights + world =================
fx.hdri("interior", strength=0.35, rotation_deg=0.0, show_background=False)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "1.0"))
# room
area("RoomKey", (-180, -380, 260), 300, 8.0e5 * LS, (1.0, 0.88, 0.74), (20, 0, 90))
area("RoomFill", (260, -320, 160), 250, 3.0e5 * LS, (0.80, 0.86, 1.0), (60, 0, 90))
area("RoomTop", (40, -150, 290), 250, 2.0e5 * LS, (1.0, 0.95, 0.88), (40, -40, 0))
area("PanelLight", (146, -90, 200), 60, 1.2e4 * LS, (1.0, 0.97, 0.92), tuple(PNL))
# breaker macro
area("BKey", (BX - 160, -260, 190), 220, 7.0e5 * LS, (1.0, 0.95, 0.9), (BX, 0, 50))
area("BFill", (BX + 220, -200, 60), 180, 3.0e5 * LS, (0.75, 0.85, 1.0), (BX, 0, 50))
area("BRim", (BX + 60, 120, 220), 160, 2.5e5 * LS, (0.80, 0.90, 1.0), (BX, 0, 60))
# outlet box
area("OKey", (OX - 30, -50, 40), 40, 1.6e4 * LS, (1.0, 0.95, 0.9), (OX, 0, 0))
area("OFill", (OX + 40, -40, -10), 30, 6.0e3 * LS, (0.75, 0.85, 1.0), (OX, 0, 0))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
B = lambda x, y, z: (BX + x, y, z)
O = lambda x, y, z: (OX + x, y, z)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (156, -150, 150), (146, 0, 146), 40),                                         # hook: the panel, our breaker trips
    (cue("nothing") - 0.01, (152, -118, 148), (146, 0, 146), 42),
    (cue("nothing"), B(4, -215, 54), B(2, 0, 52), 36, "cut"),                         # the breaker, cut open
    (cue("bent") - 0.3, B(16, -125, 46), B(12, 0, 46), 38),
    (cue("to"), (-30, -135, 86), (-45, 0, 78), 34, "cut"),                               # the cable inside the wall, hot
    (cue("power") - 0.01, (-55, -100, 82), (-50, 0, 78), 36),
    (cue("power"), B(-14, -170, 34), B(-14, 0, 32), 36, "cut"),                       # power in: line stab, contacts
    (cue("contacts"), B(-16, -95, 42), B(-17, 0, 40), 40),
    (cue("then"), B(40, -95, 44), B(26, 0, 38), 40, "cut"),                           # the two-metal strip
    (cue("a4") - 0.01, B(36, -80, 40), B(27, 0, 38), 42),
    (cue("a4"), (-10, -210, 50), (-55, -40, 30), 34, "cut"),                           # the space heater
    (cue("add") - 0.01, (-20, -190, 52), (-58, -40, 32), 34),
    (cue("add"), (60, -370, 120), (40, 0, 90), 28, "cut"),                            # heater + microwave + cable + panel
    (cue("the3") - 0.01, (60, -320, 112), (40, 0, 90), 28),
    (cue("the3"), B(52, -90, 44), B(27, 0, 40), 40, "cut"),                           # the strip warms + curls
    (cue("it3") - 0.01, B(46, -80, 46), B(25, 0, 44), 40),
    (cue("it3"), B(14, -120, 58), B(12, 0, 56), 40, "cut"),                            # trip bar, latch
    (cue("spring") - 0.2, B(2, -205, 54), B(0, 0, 52), 36),                            # wide for the snap
    (cue("thats"), B(30, -140, 44), B(18, 0, 42), 38, "cut"),                          # slow side: small vs big overload
    (cue("the7") - 0.01, B(24, -125, 44), B(16, 0, 42), 38),
    (cue("the7"), O(5, -34, 6), O(0, 0, 0), 42, "cut"),                                # the outlet box: the short
    (cue("touches") - 0.1, O(3, -24, 2), O(-0.5, 0, -1), 46),
    (cue("the8"), B(0, -215, 52), B(2, 0, 50), 36, "cut"),                            # a flood of current
    (cue("it4"), B(34, -90, 38), B(14, 0, 36), 40, "cut"),                             # the coil becomes a magnet
    (cue("yanks") - 0.1, B(24, -110, 46), B(10, 0, 46), 40),
    (cue("and6"), B(4, -190, 52), B(0, 0, 50), 36),                                    # contacts fly open
    (cue("but"), B(-8, -85, 46), B(-20, 0, 44), 42, "cut"),                           # the arc
    (cue("driven"), B(-18, -95, 46), B(-26, 0, 45), 42),
    (cue("the13"), B(-30, -70, 46), B(-32, 0, 45), 46, "cut"),                        # the arc chute splits it
    (cue("on2") - 0.01, B(-28, -80, 46), B(-31, 0, 45), 46),
    (cue("on2"), (160, -115, 152), (150, 0, 149), 42, "cut"),                           # the panel: handle in the middle
    (cue("you") - 0.01, (158, -95, 151), (152, 0, 149), 44),
    (cue("you"), B(-6, -215, 60), B(0, 0, 58), 36, "cut"),                            # trip-free
    (cue("so2") - 0.01, B(-4, -180, 62), B(0, 0, 60), 36),
    (cue("so2"), (120, -230, 95), (146, -20, 90), 32, "cut"),                          # never a bigger breaker
    (cue("it11"), (-60, -135, 86), (-45, 0, 78), 34, "cut"),                              # it protects the wire
    (cue("has") - 0.01, (-30, -110, 82), (-40, 0, 78), 36),
    (cue("has"), (40, -330, 115), (20, 0, 80), 28, "cut"),                             # CTA: heater + panel, pull back
    (DUR, (40, -400, 125), (20, 0, 80), 28),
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
    for ts_ in (cue("snaps"), cue("fly"), T_TOUCH, cue("still")):     # a small kick on each snap
        if ts_ <= t < ts_ + 0.3:
            a_ = (1 - (t - ts_) / 0.3) * 0.6; l0 = l0 + Vector((a_ * math.sin(80 * t), 0, a_ * math.sin(67 * t)))
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
FSTOP = float(arg("--fstop", "0.02"))
bake_scalar(cam_d, "dof.aperture_fstop", [max(1.4, min(8.0, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred: cloud stills step the sim frame by frame")
else: fx.bake_rigid(max(1, F(T_RIG0) - 2), min(FRAMES, F(T_RIG0 + 3.5)))
print("[fx] fluid not used: no liquid in this story (a fake splash would be decoration); see run-log")

# ================= export cues, events and projected anchors for the typography =================
WP = lambda o: (lambda t: tuple(o.matrix_world.translation))
AP = {"panel": (146, -2, 160), "ours": (156, -3, 150), "heater": (HX, HY - 10, 40), "microwave": (MW.x, MW.y - 17, MW.z + 22), "cable": (-20, 5, 78),
      "line": tuple(BV(-29, 22, -1)), "contacts": tuple(BV(-19, 38.5, 0)), "bimetal": tuple(BV(28, 40, 0)), "tripbar": tuple(BV(14, 57.3, 0)),
      "latch": tuple(BV(1, 60, 0)), "spring": tuple(BV(-10, 70, 0)), "coil": tuple(BV(19, 32, 0)), "plunger": WP(PLG), "chute": tuple(BV(-33, 44, 0)),
      "handle": tuple(BV(-6, 104, 0)), "load": tuple(BV(32, 8, 0)), "arc": tuple(BV(-22, 44, 0)),
      "hot": tuple(OV(1.5, 1.0, 0)), "ground": tuple(OV(-1.6, -3.2, 0)), "neutral": tuple(OV(-2.2, 0.5, 1.0))}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "panel_trip": round(T_PTRIP, 3), "open": [round(a, 3) for a, b in OPEN_IV],
          "close": [round(b, 3) for a, b in OPEN_IV if b < DUR], "touch": round(T_TOUCH, 3), "yank": round(T_YANK, 3), "arc": [round(T_ARC0, 3), round(T_ARC1, 3)],
          "split": round(T_SPLIT, 3), "drop": round(T_DROP, 3), "hold": round(T_HOLD, 3), "off": round(cue("off"), 3), "on": round(cue("on3"), 3)}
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
