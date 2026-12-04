# Why one dead bulb doesn't kill the whole string (3d-58): "Every bulb on a classic string of Christmas lights hides a second wire."
# A cozy living room at night: a 2 m Christmas tree wrapped in one incandescent mini-light string of 100 bulbs = two series sections of 50
# (A = lower half, B = upper half). In front of the tree floats the hero: a giant mini bulb cut in half at its own section plane (y = GY):
# glass envelope, plastic base, two lead wires, glass bead, coiled filament, and the shunt = a few turns of wire wound around both leads just
# below the filament, inside an amber insulating coating. Current = gold beads; once the filament snaps the full line voltage lands on that
# bulb (red leads), the coating burns through (sparks, Mantaflow drip on the laptop), the shunt welds and the current bypasses the break
# (cyan beads). The rest of the string stays lit (a bit brighter); a pulled bulb takes its shunt with it, so its whole section goes dark.
# Illustrative, 1 unit = 1 cm. Generic parts, no brand, no text, no people.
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

# ---------- materials ----------
M_FLOOR = tiles("Planks", (0.42, 0.26, 0.14), (0.36, 0.22, 0.12), 0.012, plane="XY")
M_WALL, _ = concrete_mat("WallPaint", (0.07, 0.17, 0.16), 0.01)
M_TRIM, _ = mat("Trim", (0.85, 0.83, 0.78), rough=0.5)
M_WIN, B_WIN = mat("NightWindow", (0.05, 0.08, 0.16), rough=0.2, emit_rgb=(0.16, 0.26, 0.55)); B_WIN.inputs["Emission Strength"].default_value = 1.1
M_RUG, _ = fluffy_mat("Rug", (0.55, 0.12, 0.10), 0.08)
M_SKIRT, _ = fluffy_mat("TreeSkirt", (0.85, 0.80, 0.72), 0.2)
M_TRUNK, _ = fluffy_mat("Trunk", (0.30, 0.18, 0.09), 0.3)
M_NEEDLE, _ = fluffy_mat("Needles", (0.05, 0.20, 0.08), 0.4)
M_TUFT, _ = fluffy_mat("Tufts", (0.07, 0.27, 0.10), 0.6)
M_BAUBR, _ = mat("BaubleRed", (0.70, 0.04, 0.05), rough=0.15, metallic=0.8)
M_BAUBG, _ = mat("BaubleGold", (0.95, 0.68, 0.25), rough=0.2, metallic=1.0)
M_GIFT1, _ = mat("GiftRed", (0.60, 0.05, 0.06), rough=0.5)
M_GIFT2, _ = mat("GiftGreen", (0.05, 0.32, 0.18), rough=0.5)
M_GIFT3, _ = mat("GiftCream", (0.90, 0.86, 0.76), rough=0.5)
M_RIBBON, _ = mat("Ribbon", (0.95, 0.70, 0.25), rough=0.25, metallic=0.7)
M_GARL, B_GARL = emit_mat("GarlandLight", WARMW, 9.0)
M_GSTRIP, _ = mat("GarlandStrip", (0.04, 0.12, 0.05), rough=0.8)
M_WIRE, B_WIRE = mat("StringWire", (0.03, 0.14, 0.05), rough=0.4, emit_rgb=GOLD)
M_WIREB, B_WIREB = mat("StringWireB", (0.03, 0.14, 0.05), rough=0.4, emit_rgb=GOLD)
M_BASE, _ = mat("BulbBase", (0.05, 0.25, 0.08), rough=0.3)
M_BEAD, B_BEADG = emit_mat("BeadGold", GOLD, 3.0)
M_BEADC, _ = emit_mat("BeadCyan", CYAN, 4.0)
# giant bulb
M_GGLASS, B_GGLASS = glass_mat("GiantGlass")
M_GCUT, B_GCUT = mat("GlassCut", (0.80, 0.92, 0.98), rough=0.1, emit_rgb=(0.75, 0.92, 1.0)); B_GCUT.inputs["Emission Strength"].default_value = 0.6
M_GBASE, _ = mat("GiantBase", (0.06, 0.30, 0.10), rough=0.35)
M_GBASECUT, B_GBC = mat("GiantBaseCut", (0.10, 0.45, 0.16), rough=0.5, emit_rgb=(0.2, 0.7, 0.3)); B_GBC.inputs["Emission Strength"].default_value = 0.25
M_LEAD, B_LEAD = mat("LeadWire", (0.90, 0.62, 0.40), rough=0.25, metallic=1.0, emit_rgb=RED)
M_GLBEAD, _ = mat("GlassBead", (0.92, 0.92, 0.90), rough=0.35)
M_FIL, B_FIL = mat("Filament", (0.20, 0.20, 0.22), rough=0.3, metallic=1.0, emit_rgb=(1.0, 0.78, 0.48))
M_SHUNT, B_SHUNT = mat("ShuntWire", (0.80, 0.82, 0.85), rough=0.2, metallic=1.0, emit_rgb=CYAN)
M_COAT, B_COAT = mat("ShuntCoating", (0.95, 0.62, 0.22), rough=0.3, emit_rgb=(1.0, 0.50, 0.10), alpha=0.55)
M_COATDRIP, _ = mat("CoatingDrip", (0.95, 0.55, 0.15), rough=0.2, emit_rgb=(1.0, 0.5, 0.1))

# ================= room =================
box("Floor", -900, 900, -900, 215, -3, 0, M_FLOOR)
cyl("Rug", 150, 1.0, "Z", (0, -10, 0.5), M_RUG, seg=64)
box("Wall", -900, 900, 215, 230, 0, 520, M_WALL)
box("Baseboard", -900, 900, 211, 215, 0, 14, M_TRIM)
box("Window", -260, -120, 213.5, 214.5, 95, 265, M_WIN)
for nm, (x0, x1, z0, z1) in {"WinFrameL": (-266, -260, 89, 271), "WinFrameR": (-120, -114, 89, 271), "WinFrameT": (-266, -114, 265, 271),
                             "WinFrameB": (-270, -110, 83, 89), "WinMull": (-193, -187, 95, 265), "WinBar": (-260, -120, 177, 182)}.items():
    box(nm, x0, x1, 208, 214, z0, z1, M_TRIM)
# wall garland with warm lights (GN scatter of glowing dots on a thin strip -> bokeh behind the tree)
GSTRIP = poly_obj("GarlandStrip", sag_pts((-600, 207, 330), (600, 207, 330), 26, 40), 2.2, M_GSTRIP, seg=8)
GLI = obj_from("GarlandLightInst", sphere_mesh("GarlandLightMesh", 1.3, 1), M_GARL)
fx.scatter(GSTRIP, GLI, density=0.08, scale_min=0.7, scale_max=1.3, seed=21)
# tree stand, trunk, cones
TZ0, TH, TR0 = 30.0, 178.0, 74.0
cyl("Skirt", 58, 4, "Z", (0, 0, 2), M_SKIRT, seg=48)
cyl("Stand", 22, 22, "Z", (0, 0, 12), M_GIFT1, seg=32)
cyl("Trunk", 5, 40, "Z", (0, 0, 30), M_TRUNK, seg=16)
TIERS = []
bm = bmesh.new()
for k in range(7):
    zb = TZ0 + 4 + k * 23.0; h = 52.0 - k * 2.5; rb = TR0 * (1 - (zb - TZ0) / (TH + 8)) + 10
    add_cyl(bm, rb, h, "Z", (0, 0, zb + h / 2), 40, r2=0.0); TIERS.append((zb, h, rb))
CONES = mesh_obj("TreeCones", bm, M_NEEDLE)
def surf_r(z):
    r = 0.0
    for zb, h, rb in TIERS:
        if zb <= z <= zb + h: r = max(r, rb * (1 - (z - zb) / h))
    return r
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0); bmesh.ops.scale(bm, vec=(3.4, 1.2, 1.0), verts=bm.verts)
TUFTI = mesh_obj("TuftInst", bm, M_TUFT)
fx.scatter(CONES, TUFTI, density=0.05, scale_min=0.6, scale_max=1.3, seed=5)
BAUBI = obj_from("BaubleRedInst", sphere_mesh("BaubleRedMesh", 3.4, 2), M_BAUBR)
BAUGI = obj_from("BaubleGoldInst", sphere_mesh("BaubleGoldMesh", 3.0, 2), M_BAUBG)
TREE2 = mesh_obj("TreeCones2", bmesh.new(), M_NEEDLE)
TREE2.data = CONES.data.copy(); TREE2.scale = (1.06, 1.06, 1.0); TREE2.hide_viewport = False
TREE2.visible_camera = True
fx.scatter(TREE2, BAUBI, density=0.0007, scale_min=0.8, scale_max=1.2, seed=9)
TREE3 = mesh_obj("TreeCones3", bmesh.new(), M_NEEDLE); TREE3.data = CONES.data.copy(); TREE3.scale = (1.06, 1.06, 1.0)
fx.scatter(TREE3, BAUGI, density=0.0009, scale_min=0.8, scale_max=1.2, seed=13)
for o in (TREE2, TREE3):                         # only the baubles render, not the second cone shells
    try:
        md = o.modifiers[-1]; ng = md.node_group; N_ = ng.nodes
        jn = next(n for n in N_ if n.bl_idname == "GeometryNodeJoinGeometry"); gi = next(n for n in N_ if n.bl_idname == "NodeGroupInput")
        for l in list(ng.links):
            if l.from_node == gi and l.to_node == jn: ng.links.remove(l)
    except Exception as e: print("bauble shell skipped", e)
# gifts under the tree
for nm, (x, y, w, d, h, m_) in {"Gift1": (-80, -60, 34, 30, 26, M_GIFT1), "Gift2": (75, -45, 28, 28, 34, M_GIFT2), "Gift3": (-30, -95, 24, 22, 18, M_GIFT3), "Gift4": (120, 20, 40, 34, 22, M_GIFT1)}.items():
    rbox(nm, x - w / 2, x + w / 2, y - d / 2, y + d / 2, 0, h, 1.2, m_)
    box(nm + "RibV", x - 2, x + 2, y - d / 2 - 0.3, y + d / 2 + 0.3, 0, h + 0.3, M_RIBBON); box(nm + "RibH", x - w / 2 - 0.3, x + w / 2 + 0.3, y - 2, y + 2, 0, h + 0.3, M_RIBBON)

# ================= the light string: 100 bulbs = section A (0-49, lower) + section B (50-99, upper) =================
NB, TURNS, SZ0, SZ1 = 100, 7.0, 40.0, 186.0
uB = lambda i: (i + 0.5) / NB
DA, PB, BRK, TINY = 17, 60, 3, 18
TH0 = -math.pi / 2 - 2 * math.pi * TURNS * uB(DA)
def spos(u, off=4.5):
    z = SZ0 + (SZ1 - SZ0) * u; th = TH0 + 2 * math.pi * TURNS * u; r = surf_r(z) + off
    return Vector((r * math.cos(th), r * math.sin(th), z)), Vector((math.cos(th), math.sin(th), 0))
WPTS = {sec: [spos(sec * 0.5 + 0.5 * k / 260)[0] for k in range(261)] for sec in (0, 1)}
WIRE_A = poly_obj("WireA", WPTS[0], 0.32, M_WIRE, seg=8); WIRE_B = poly_obj("WireB", WPTS[1], 0.32, M_WIREB, seg=8)
BULB_MESH = {}
def bulb_mesh(mkey, m_glass):
    if mkey in BULB_MESH: return BULB_MESH[mkey]
    bm = bmesh.new(); add_cyl(bm, 0.72, 1.7, "Z", (0, 0, 0.85), 14, mi=0)
    prof = [(0.0, 1.75), (0.62, 1.8), (0.70, 2.4), (0.66, 3.4), (0.45, 4.2), (0.0, 4.6)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    es = [bm.edges.new((a, b_)) for a, b_ in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=16, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    for f in bm.faces:
        if f.calc_center_median().z > 1.72: f.material_index = 1
    me = bpy.data.meshes.new("BulbMesh_" + mkey); bm.to_mesh(me); bm.free(); me.materials.append(M_BASE); me.materials.append(m_glass)
    try: me.shade_smooth()
    except Exception: pass
    BULB_MESH[mkey] = me; return me
BMAT = {}
for sec in (0, 1):
    for c in CORDER:
        BMAT[(sec, c)] = mat(f"Bulb{'AB'[sec]}_{c}", tuple(0.5 + 0.5 * x for x in COLS[c]), rough=0.15, emit_rgb=COLS[c])
BMAT["dead"] = mat("Bulb_dead", tuple(0.5 + 0.5 * x for x in COLS[CORDER[DA % 5]]), rough=0.15, emit_rgb=COLS[CORDER[DA % 5]])
BMAT["pulled"] = mat("Bulb_pulled", tuple(0.5 + 0.5 * x for x in COLS[CORDER[PB % 5]]), rough=0.15, emit_rgb=COLS[CORDER[PB % 5]])
BULBS, BPOS, BOUT = [], [], []
for i in range(NB):
    p, o_ = spos(uB(i)); sec = 0 if i < 50 else 1; c = CORDER[i % 5]
    bkey = "dead" if i == DA else "pulled" if i == PB else (sec, c)
    me = bulb_mesh(f"{bkey}", BMAT[bkey][0])
    ob = obj_from(f"Bulb{i:03d}", me, None, tuple(p))
    up = (o_ * 0.62 + Vector((0, 0, 0.78))).normalized()
    ob.rotation_euler = up.to_track_quat("Z", "Y").to_euler(); ob.scale = (1.8, 1.8, 1.8)
    BULBS.append(ob); BPOS.append(p); BOUT.append(o_)
# brightness per section (1 = normal); whole string dark in the what-if, at "dark", section B after "opens"; brighter after "more"
def lvl(t, sec):
    if C["black"] - 0.02 <= t < C["each"] - 0.1: return 0.0
    if C["dark"] - 0.02 <= t < C["inside"] - 0.05: return 0.0
    if sec == 1 and t >= C["opens"]: return 0.0
    b = 1.0 + 0.75 * ease((t - C["more"] + 0.2) / 1.0) if t < C["and6"] else 1.35
    return b
EMIT = 11.0
for (sec, c), (m_, b_) in [(k, v) for k, v in BMAT.items() if isinstance(k, tuple)]:
    glow(b_, fn_keys(lambda t, s=sec: EMIT * lvl(t, s)))
glow(BMAT["dead"][1], fn_keys(lambda t: 0.0 if (C["one"] - 0.05 <= t < C["without"] - 0.05 or t >= C["snaps"]) else EMIT * lvl(t, 0)))
glow(BMAT["pulled"][1], fn_keys(lambda t: 0.0 if t >= C["pull"] - 0.05 else EMIT * lvl(t, 1)))
glow(B_WIRE, [(0, 0.0)] + pulse(C["loop"] - 0.1, 2.5, hold=1.4) + pulse(C["series"] - 0.1, 1.6, hold=0.8))
glow(B_WIREB, [(0, 0.0)] + pulse(C["series"] - 0.1, 1.6, hold=0.8))
SECL = []
for sec, z in ((0, 75.0), (1, 145.0)):
    o_, d_ = point(f"SectionLight{'AB'[sec]}", (0, -30, z), 1.0, (1.0, 0.72, 0.42), radius=30)
    light_keys(d_, fn_keys(lambda t, s=sec: 1.4e4 * lvl(t, s))); SECL.append(o_)
# current beads along each section of the string
TREE_WIN = {0: [(C["the4"] - 0.02, C["break"] + 0.12), (C["rest"], C["theres"]), (C["pull"], DUR)],
            1: [(C["the4"] - 0.02, C["break"] + 0.12), (C["rest"], C["theres"]), (C["pull"], C["opens"])]}
d_tree = integ(lambda t: 55.0)
for sec in (0, 1):
    beads2(f"TreeBead{'AB'[sec]}", [spos(sec * 0.5 + 0.5 * k / 260, 5.2)[0] for k in range(261)], 46, 0.95, M_BEAD, TREE_WIN[sec], d_tree, smooth=False)
# the pulled bulb: rises out of its socket, then falls to the rug (rigid body, kinematic until released)
PBO = BULBS[PB]; P0 = Vector(PBO.location); OUTV = BOUT[PB]
T_PULL, T_DROP = C["pull"], C["out3"] + 0.15
for t, v in [(0, P0), (T_PULL, P0), (T_PULL + 0.45, P0 + OUTV * 5.5 + Vector((0, 0, 2.5))), (T_DROP, P0 + OUTV * 6.5 + Vector((0, 0, 3.0)))]:
    PBO.location = v; PBO.keyframe_insert("location", frame=F(t))
FLOORCOL = box("FloorCollider", -300, 300, -300, 200, -6, 0.6, None); FLOORCOL.hide_render = True; FLOORCOL.display_type = "WIRE"

# ================= the giant cut-open mini bulb (section plane y = GY) =================
GX, GY, GZ = 0.0, -270.0, 72.0
gp = lambda x, z, y=0.0: (GX + x, GY + y, GZ + z)
GLASS_PROF = [(6.4, 18.0), (8.4, 23.0), (9.0, 32.0), (8.9, 44.0), (7.8, 54.0), (5.6, 61.0), (2.4, 65.8), (0.05, 67.2),
              (0.05, 66.4), (2.1, 65.0), (5.0, 60.4), (7.1, 53.6), (8.2, 44.0), (8.3, 32.0), (7.7, 23.4), (5.8, 18.6)]
GGLASS = revolve("GiantGlass", GLASS_PROF, M_GGLASS, ang=HALF, loc=gp(0, 0), sec_mat=M_GCUT)
GBASE = revolve("GiantBase", [(0.05, 0.0), (6.0, 0.0), (6.8, 2.0), (6.8, 16.0), (7.6, 18.5), (7.6, 21.0), (0.05, 21.0)], M_GBASE, ang=HALF, loc=gp(0, 0), sec_mat=M_GBASECUT)
LX, LZ_TOP = 3.6, 44.0
GLEADS = [poly_obj(f"Lead{s}", [gp(s * LX, 1.0), gp(s * LX, 27.0), gp(s * LX * 1.0, LZ_TOP)], 0.42, M_LEAD, seg=12) for s in (-1, 1)]
GLBEAD = obj_from("GlassBeadG", sphere_mesh("GlassBeadMesh", 1.0, 3), M_GLBEAD, gp(0, 29.5)); GLBEAD.scale = (5.2, 2.2, 2.0)
def coil_pts(x0, x1, z, turns, rc, n_per=14):
    n = int(turns * n_per); out = []
    for k in range(n + 1):
        u = k / n; a = 2 * math.pi * turns * u
        out.append(Vector(gp(x0 + (x1 - x0) * u, z + rc * math.sin(a), -rc * math.cos(a))))
    return out
def tube_from(name, pts, r, m_, seg=10):
    o = mesh_obj(name, sweep_bm(pts, [r] * len(pts), seg, cap=True), m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
FIL_L = tube_from("FilamentL", [Vector(gp(-LX, LZ_TOP))] + coil_pts(-3.0, -0.18, LZ_TOP, 7, 0.55), 0.16, M_FIL)
FIL_R = tube_from("FilamentR", coil_pts(0.18, 3.0, LZ_TOP, 7, 0.55) + [Vector(gp(LX, LZ_TOP))], 0.16, M_FIL)
for o in (FIL_L, FIL_R):                          # origin at the piece centre (rigid body)
    c_ = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
    o.data.transform(Matrix.Translation(-c_)); o.location = c_
SH_Z0, SH_Z1, SH_A, SH_B, SH_TURNS = 34.5, 38.5, 3.95, 1.35, 3.5
def shunt_pts(n_per=40, ry=0.0):
    n = int(SH_TURNS * n_per); out = []
    for k in range(n + 1):
        u = k / n; a = math.pi + 2 * math.pi * SH_TURNS * u
        out.append(Vector(gp(SH_A * math.cos(a), SH_Z0 + (SH_Z1 - SH_Z0) * u, SH_B * math.sin(a) - ry)))
    return out
SHPTS = shunt_pts()
SHUNT = tube_from("Shunt", SHPTS, 0.30, M_SHUNT, seg=10)
COAT = tube_from("ShuntCoating", SHPTS, 0.62, M_COAT, seg=12)
GIANT = [GGLASS, GBASE, GLBEAD, SHUNT] + GLEADS
G_WIN = [(0, C["one"] - 0.02), (C["inside"] - 0.02, C["the15"] - 0.02), (C["and6"] - 0.02, C["pull"] - 0.02)]
for o in GIANT: windows(o, G_WIN)
T_BURN = C["coating"] + 0.65
windows(COAT, [(w0, min(w1, T_BURN)) for w0, w1 in G_WIN if w0 < T_BURN])
# glows: filament on until the snap; leads red with the full voltage; coating amber -> burning; shunt cyan flashes, white-hot weld, cyan after
T_SNAP = C["snaps"] + 0.05
glow(B_FIL, [(0, 32.0), (T_SNAP - 0.02, 32.0), (T_SNAP + 0.06, 60.0), (T_SNAP + 0.2, 0.0)])
glow(B_LEAD, [(0, 0.0), (C["now"] + 0.3, 0.0), (C["volts3"], 4.0), (C["welds"] - 0.05, 4.0), (C["welds"] + 0.3, 0.0)])
glowc(B_COAT, [(0, 0.0, (1.0, 0.5, 0.1)), (C["coated"] - 0.05, 0.0, (1.0, 0.5, 0.1)), (C["coated"] + 0.15, 2.5, (1.0, 0.5, 0.1)), (C["so2"], 0.3, (1.0, 0.5, 0.1)),
               (C["volts3"], 0.3, (1.0, 0.25, 0.1)), (C["volts3"] + 0.3, 3.0, (1.0, 0.25, 0.1)), (C["burns"], 3.0, (1.0, 0.25, 0.1)), (C["burns"] + 0.4, 12.0, (1.0, 0.55, 0.1)), (T_BURN, 16.0, (1.0, 0.7, 0.3))])
SCY = (0.05, 0.70, 1.0)
glowc(B_SHUNT, [(0, 0.0, SCY), (C["second"] - 0.05, 0.0, SCY), (C["second"] + 0.15, 3.0, SCY), (C["one"] - 0.1, 3.0, SCY), (C["one"], 0.0, SCY),
                (C["shunt"] - 0.05, 0.0, SCY), (C["shunt"] + 0.15, 3.0, SCY), (C["shunt"] + 1.0, 3.0, SCY), (C["shunt"] + 1.4, 0.0, SCY),
                (C["volts3"], 0.0, RED), (C["volts3"] + 0.3, 3.0, RED), (C["welds"] - 0.05, 3.0, RED), (C["welds"] + 0.05, 10.0, WHITE), (C["welds"] + 0.5, 10.0, WHITE),
                (C["flows"] - 0.1, 2.5, SCY), (DUR, 2.5, SCY)])
# current beads in the giant bulb: through the filament (gold), later through the shunt (cyan)
YB_ = -0.95
P_INTACT = [gp(-LX, 3.0, YB_), gp(-LX, LZ_TOP, YB_), gp(LX, LZ_TOP, YB_), gp(LX, 3.0, YB_)]
P_BYPASS = [gp(-LX, 3.0, YB_), gp(-LX, SH_Z0 - 0.2, YB_)] + [tuple(v) for v in shunt_pts(20, 0.9)] + [gp(LX, SH_Z1 + 0.2, YB_), gp(LX, 3.0, YB_)]
GB_GOLD = [(0, C["one"] - 0.02), (C["inside"] - 0.02, T_SNAP)]
GB_CYAN = [(C["flows"] - 0.1, C["the15"] - 0.02), (C["and6"] - 0.02, C["pull"] - 0.02)]
d_g = integ(lambda t: 26.0)
beads2("GBeadGold", P_INTACT, 24, 0.72, M_BEAD, GB_GOLD, d_g, smooth=False)
beads2("GBeadCyan", P_BYPASS, 40, 0.72, M_BEADC, GB_CYAN, d_g, smooth=False)
# red "full voltage" flicker across the gap after the snap
ARC = poly_obj("GapArc", [gp(-0.4, LZ_TOP + 0.2, -0.3), gp(-0.1, LZ_TOP + 0.9, -0.3), gp(0.15, LZ_TOP - 0.3, -0.3), gp(0.4, LZ_TOP + 0.4, -0.3)], 0.12, emit_mat("ArcRed", (1.0, 0.25, 0.2), 30.0)[0], seg=6)
windows(ARC, [(C["volts3"] - 0.1, C["volts3"] + 0.25), (C["dead2"], C["dead2"] + 0.2), (C["that2"] + 0.1, C["that2"] + 0.3)])

# ================= simulations: rigid (filament halves drop, pulled bulb falls), particles (sparks), Mantaflow (molten coating drip) =================
COIL_COL = box("CoilCollider", GX - 4.6, GX + 4.6, GY - 2.0, GY + 2.0, GZ + SH_Z0, GZ + SH_Z1 + 0.6, None); COIL_COL.hide_render = True; COIL_COL.display_type = "WIRE"
fx.rigid([FIL_L, FIL_R, PBO], passive=[COIL_COL, FLOORCOL], mass=0.05, friction=0.8, bounce=0.15)
for o in (FIL_L, FIL_R): windows_r(o, G_WIN)
try:
    for o, t_rel in [(FIL_L, T_SNAP), (FIL_R, T_SNAP), (PBO, T_DROP)]:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(t_rel) + 1)
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(t_rel) + 2)
    scene.rigidbody_world.substeps_per_frame = 20
except Exception as e: print("kinematic keys skipped", e)
EMITTERS = []
def sparks_at(name, loc, t0, t1, count, size=0.25, vel=18.0, life=14):
    e = obj_from(name, sphere_mesh(name + "Mesh", 0.6, 1), None, loc)
    pm = fx.particles(e, "sparks", F(t0), F(t1), count=count)
    if pm:
        ps = pm.particle_system.settings; ps.particle_size = size; ps.normal_factor = vel; ps.lifetime = life; ps.factor_random = 1.0; ps.effector_weights.gravity = 0.4
    windows(e, [(t0 - 0.05, t1 + life / FPS + 0.3)]); EMITTERS.append(e); return e
sparks_at("SnapSparks", gp(0, LZ_TOP, -0.4), T_SNAP, T_SNAP + 0.35, 140)
sparks_at("BurnSparks", gp(-2.5, 36.5, -1.4), C["burns"], C["coating"] + 0.6, 220, size=0.2, vel=12.0)
sparks_at("WeldSparks", gp(2.5, 37.0, -1.4), C["welds"], C["welds"] + 0.25, 120, size=0.2, vel=14.0)
BK = BPOS[BRK] + BOUT[BRK] * 1.0
sparks_at("BreakSparks", tuple(BK), C["break"], C["break"] + 0.3, 160, size=0.35, vel=30.0)
FL_DOM = box("DripDomain", GX - 6, GX + 6, GY - 3.5, GY + 3.5, GZ + 22, GZ + 40, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("DripInflow", sphere_mesh("DripInMesh", 0.7), None, gp(0, 37.0, -1.3)); FL_IN.display_type = "WIRE"
T_FL0, T_FL1 = C["burns"], C["welds"] + 0.3
fx.fluid_domain(FL_DOM, FL_IN, eff=[GLBEAD], res=64, start=F(T_FL0), end=F(T_FL1), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try: FL_DOM.data.materials.append(M_COATDRIP); windows(FL_DOM, [(T_FL0, T_FL1 + 0.5)])
    except Exception as e: print("fluid material skipped", e)

# ================= lights + world =================
fx.hdri("interior", strength=0.22, rotation_deg=40.0, show_background=False)       # light only: the bundled plate is never on screen
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "1.0"))
area("Key", (-320, -560, 360), 400, 4.5e5 * LS, (1.0, 0.86, 0.68), (0, 0, 100))
area("Fill", (380, -420, 160), 300, 1.2e5 * LS, (0.70, 0.80, 1.0), (0, 0, 90))
area("Rim", (120, 190, 300), 200, 1.0e5 * LS, (1.0, 0.75, 0.45), (0, 0, 120))
area("GiantKey", (GX - 70, GY - 120, GZ + 75), 70, 2.2e4 * LS, (1.0, 0.94, 0.86), gp(0, 36))
area("GiantRim", (GX + 60, GY + 70, GZ + 60), 50, 1.2e4 * LS, (0.75, 0.88, 1.0), gp(0, 36))
FILL_IN = point("FilamentLight", gp(0, LZ_TOP, -1.0), 1.0, (1.0, 0.78, 0.5), radius=1.5)[1]
light_keys(FILL_IN, [(0, 450.0), (T_SNAP, 450.0), (T_SNAP + 0.2, 0.0)])

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 30000
def near(i, dist, dz=3.0, side=0.0):
    p, o_ = BPOS[i], BOUT[i]; s_ = Vector((-o_.y, o_.x, 0))
    return tuple(p + o_ * dist + s_ * side + Vector((0, 0, dz))), tuple(p)
WIDE = ((0, -470, 108), (0, 0, 108), 50)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, gp(12, 42, -112), gp(0, 37, 0), 50),                                        # hook: the giant bulb, push to the shunt
    (C["second"] - 0.1, gp(4, 38, -78), gp(0, 37, 0), 50),
    (C["one"], *near(DA, 95, 6, 10), 50, "cut"),                                       # one dead bulb, the rest lit
    (C["without"] - 0.05, *near(DA, 135, 10, 14), 50),
    (C["without"], (0, -430, 104), (0, 0, 104), 50, "cut"),                           # what-if: whole string dark
    (C["each"] - 0.01, (0, -400, 104), (0, 0, 104), 50),
    (C["each"], *near(TINY, 30, 2, 4), 50, "cut"),                                    # one tiny bulb, 2.5 V
    (C["so"], *near(TINY, 42, 3, 6), 50),
    (C["thats"], (0, -455, 108), (0, 0, 108), 50),                                    # fifty share 120 V in one loop
    (C["the4"], (-10, -205, 56), (0, 0, 58), 50, "cut"),                              # one path, break it
    (C["inside"] - 0.01, (15, -195, 58), (0, 0, 58), 50),
    (C["inside"], gp(0, 34, -150), gp(0, 34, 0), 50, "cut"),                          # inside each bulb
    (C["wrapped"] - 0.01, gp(-6, 33, -105), gp(-1.5, 32, 0), 50),
    (C["wrapped"], gp(3, 39, -70), gp(0, 36.5, 0), 50, "cut"),                        # the shunt + coating
    (C["so2"] - 0.01, gp(-2, 38, -60), gp(0, 36.5, 0), 50),
    (C["so2"], gp(0, 34, -125), gp(0, 34, 0), 50, "cut"),                             # current ignores it
    (C["then"], gp(1, 44, -52), gp(0, 43, 0), 50, "cut"),                             # the filament snaps
    (C["now"], gp(0, 33, -128), gp(0, 34, 0), 50, "cut"),                             # 120 V on the dead bulb
    (C["that2"] - 0.01, gp(0, 34, -108), gp(0, 34, 0), 50),
    (C["that2"], gp(-3, 38, -58), gp(0, 36.5, 0), 50, "cut"),                         # burns through, welds
    (C["and4"], gp(-1, 37, -64), gp(0, 36, 0), 50),
    (C["flows"], gp(0, 31, -118), gp(0, 30, 0), 50),                                  # current past the break
    (C["the15"], *near(DA, 110, 8, 12), 50, "cut"),                                   # dead bulb dark, the rest lit
    (C["theres"] - 0.01, *near(DA, 140, 10, 14), 50),
    (C["theres"], (-20, -280, 82), (0, 0, 84), 50, "cut"),                            # the catch: brighter
    (C["and6"] - 0.01, (-10, -245, 84), (0, 0, 84), 50),
    (C["and6"], gp(0, 36, -110), gp(0, 35, 0), 50, "cut"),                            # the shunt lives inside the bulb
    (C["pull"], *near(PB, 55, 3, 6), 50, "cut"),                                      # pull a bulb out
    (C["the19"] - 0.01, *near(PB, 75, -10, 10), 50),
    (C["the19"], (0, -450, 110), (0, 0, 110), 50, "cut"),                             # the whole section goes dark
    (C["when"], (0, -470, 108), (0, 0, 108), 50, "cut"),                              # CTA
    (DUR, (0, -560, 112), (0, 0, 110), 50),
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
FSTOP = float(arg("--fstop", "0.00022"))                 # 1 unit = 1 cm but Blender treats it as 1 m: tiny f-stops give real bokeh
bake_scalar(cam_d, "dof.aperture_fstop", [max(0.012, min(0.6, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("BeadGold", "BeadCyan", "GarlandLight", "ArcRed"):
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
else: fx.bake_rigid(max(1, F(T_SNAP) - 5), min(FRAMES, F(C["opens"])))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
AP = {"shunt": gp(SH_A, 36.5, -SH_B), "coating": gp(-SH_A, 37.5, -SH_B), "filament": gp(1.6, LZ_TOP, -0.6), "leads": gp(-LX, 24.0, -0.4),
      "glass": gp(8.6, 50.0, 0), "gap": gp(0, LZ_TOP, -0.5), "deadbulb": tuple(BPOS[DA] + Vector((0, 0, 3))), "tinybulb": tuple(BPOS[TINY] + Vector((0, 0, 3))),
      "pulled": tuple(BPOS[PB] + Vector((0, 0, 3))), "breakpt": tuple(BK), "sectionA": (0, -55, 70), "sectionB": (0, -35, 150), "tree": (0, -40, 120)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "dead_off": round(C["one"], 3), "all_dark": RR(C["black"], C["each"]), "loop_glow": round(C["loop"], 3),
          "tree_beads": RR(C["the4"], C["break"]), "break": round(C["break"], 3), "dark": RR(C["dark"], C["inside"]), "shunt_flash": round(C["shunt"], 3),
          "coat_glow": round(C["coated"], 3), "snap": round(T_SNAP, 3), "full_volts": round(C["volts3"], 3), "burn": RR(C["burns"], T_BURN), "weld": round(C["welds"], 3),
          "bypass": round(C["flows"], 3), "brighter": RR(C["more"], C["glows"] + 0.5), "pull": round(T_PULL, 3), "drop": round(T_DROP, 3),
          "land": round(T_DROP + 0.75, 3), "section_dark": round(C["opens"], 3)}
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
