# How a dishwasher cleans without scrubbing (3d-77): "Your dishwasher never fills up with water."
# Stations, cut between: (K) a kitchen run at the origin: the dishwasher built in under the counter with its front cut away
# (tub, lower + upper racks with plates and cups, three spray arms, sump with filter, heater ring, pump, inlet valve, drain hose
# with a high loop to the sink in the cut-open right cabinet); (D) the door's inner face with the detergent cup at x = DX;
# (E) an enzyme macro on a plate surface at x = EX; (J) gallon jugs at x = JX.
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




# ================= this episode =================
GOLD = (0.98, 0.74, 0.27)
CYAN = (0.30, 0.92, 1.0)
RED = (1.0, 0.30, 0.24)
GREEN = (0.35, 1.0, 0.45)
ORANGE = (1.0, 0.45, 0.12)
BROWN = (0.62, 0.36, 0.12)
WHITE = (1.0, 1.0, 1.0)
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
def iv(t, a, b): return a <= t < b
def sst(t, t0, d): return ease((t - t0) / d) if d > 0 else (1.0 if t >= t0 else 0.0)
def lerp(a, b, u): return a + (b - a) * u
def in_any(t, wins): return any(a <= t < b for a, b in wins)
def colkeys_hard(bsdf, wins, on_rgb, off_rgb, s_on, s_off):
    k = [(0.0, s_off, off_rgb)]
    for a, b in wins:
        if a <= 0: k = [(0.0, s_on, on_rgb)]
        else: k += [(a - 1.0 / FPS, s_off, off_rgb), (a, s_on, on_rgb)]
        if b < DUR: k += [(b - 1.0 / FPS, s_on, on_rgb), (b, s_off, off_rgb)]
    glowc(bsdf, k)
def jet_bm(bm, base, d, L, r0, r1, mi=0):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r0, radius2=r1, depth=L); vs = res["verts"]
    d = Vector(d).normalized()
    M = Matrix.Translation(Vector(base) + d * (L / 2)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=vs)
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
def arrow3d_bm(bm, p0, p1, r, mi=0):
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0); L = d.length; dn = d.normalized()
    hl = min(L * 0.4, r * 4.0)
    add_seg(bm, p0, p1 - dn * hl, r, 10, mi)
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=r * 2.6, radius2=0.0, depth=hl); vs = res["verts"]
    M = Matrix.Translation(p1 - dn * hl / 2) @ dn.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=vs)
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi

# ---------- times (all from word cues) ----------
T_HOOK_END = cue("heres")                     # 11.66: cut to the empty machine
T_FILL0, T_FILL1 = cue("water2"), cue("called")
T_HEAT = cue("heater")
T_FIRES = cue("fires")
T_SPIN1 = cue("spray")
T_DRAIN0, T_DRAIN1 = cue("then2"), cue("fresh") - 0.5
T_REFILL0, T_REFILL1 = cue("fresh"), cue("rinses") - 0.2
T_SPIN2 = cue("rinses")
T_POPS = cue("pops")
T_TWIST = cue("twist")
T_RINSE = cue("rinse2")
SPIN = [(0.0, T_HOOK_END), (T_SPIN1, T_DRAIN0), (T_SPIN2, DUR + 1)]
MURKY = [(cue("and2"), T_HOOK_END), (T_DRAIN0, T_DRAIN1 + 0.4), (cue("now"), T_TWIST)]
BITS = [(cue("it2"), T_HOOK_END), (cue("slip"), T_TWIST)]           # food bits ride the jets back up
SPECKS_PLATE = [(cue("onto"), T_HOOK_END), (cue("land"), cue("so3"))]
CLOG = [(cue("hidden"), T_HOOK_END), (cue("now"), T_RINSE)]
def omega(t):
    for a, b in SPIN:
        if a <= t < b:
            up = 1.0 if a <= 0 else sst(t, a, 0.6)
            return up
        if b <= t < b + 0.5 and b < DUR: return 1.0 - sst(t, b, 0.5)
    return 0.0
def level(t):
    if t < T_HOOK_END: return 1.0
    if t < T_FILL0: return 0.0
    if t < T_DRAIN0: return sst(t, T_FILL0, T_FILL1 - T_FILL0)
    if t < T_REFILL0: return 1.0 - sst(t, T_DRAIN0, T_DRAIN1 - T_DRAIN0)
    return sst(t, T_REFILL0, T_REFILL1 - T_REFILL0)
ANG1 = integ(lambda t: 4.2 * omega(t)); ANG2 = integ(lambda t: -5.0 * omega(t)); ANG3 = integ(lambda t: 6.0 * omega(t))
AT = lambda arr, t: arr[min(FRAMES - 1, int(round(t * FPS)))]

# ================= materials =================
M_TUB, B_TUB = mat("Tub", (0.72, 0.74, 0.77), rough=0.28, metallic=1.0, noise=0.4)
M_RACK, _ = mat("Rack", (0.80, 0.82, 0.86), rough=0.3, metallic=0.6)
M_PLATE, B_PLATE = mat("Plate", (0.93, 0.93, 0.91), rough=0.12)
M_CUP, _ = mat("Cup", (0.55, 0.70, 0.85), rough=0.15)
M_BOWL, _ = mat("Bowl", (0.85, 0.55, 0.35), rough=0.2)
M_ARM, B_ARM = mat("ArmPlastic", (0.30, 0.32, 0.36), rough=0.35, emit_rgb=CYAN)
M_BASE, _ = mat("BasePlastic", (0.10, 0.10, 0.11), rough=0.6)
M_PUMP, B_PUMP = mat("Pump", (0.20, 0.22, 0.26), rough=0.4, emit_rgb=CYAN)
M_MOTOR, B_MOTOR = mat("Motor", (0.45, 0.30, 0.18), rough=0.35, metallic=0.8, emit_rgb=GOLD)
M_HEAT, B_HEAT = mat("Heater", (0.35, 0.33, 0.30), rough=0.3, metallic=1.0, emit_rgb=ORANGE)
M_HOSE, B_HOSE = mat("Hose", (0.55, 0.56, 0.58), rough=0.5, emit_rgb=BROWN)
M_PVC, _ = mat("Supply", (0.72, 0.45, 0.25), rough=0.3, metallic=1.0)
M_VALVE, B_VALVE = mat("Valve", (0.15, 0.30, 0.55), rough=0.4, emit_rgb=CYAN)
M_CAB, _ = mat("Cabinet", (0.88, 0.86, 0.80), rough=0.5)
M_CABIN, _ = mat("CabinetInside", (0.50, 0.45, 0.40), rough=0.8)
M_COUNTER, _ = mat("Counter", (0.20, 0.21, 0.23), rough=0.25, noise=2.0)
M_WALL = tiles("Backsplash", (0.86, 0.88, 0.90), (0.82, 0.84, 0.87), 0.12)
M_FLOOR = tiles("Floor", (0.42, 0.31, 0.22), (0.38, 0.28, 0.20), 0.06, plane="XY")
M_SINK, _ = mat("Sink", (0.70, 0.72, 0.75), rough=0.2, metallic=1.0)
M_FAUC, _ = mat("Faucet", (0.85, 0.86, 0.88), rough=0.08, metallic=1.0)
M_FILT, B_FILT = mat("FilterMesh", (0.82, 0.84, 0.88), rough=0.3, metallic=0.8, emit_rgb=CYAN)
M_FOOD, _ = mat("Food", (0.45, 0.24, 0.08), rough=0.7)
M_SEC, B_SEC = mat("CutFace", (0.95, 0.95, 0.97), rough=0.3, emit_rgb=(1.0, 1.0, 1.0)); B_SEC.inputs["Emission Strength"].default_value = 0.35
M_WAT, B_WAT, V_WAT = water_sec("Pool")
M_BEAD, _ = emit_mat("BeadCyan", CYAN, 6.0)
M_DIRTY, _ = emit_mat("BeadBrown", (0.85, 0.45, 0.12), 5.0)
M_GOLDA, _ = emit_mat("ArrowGold", GOLD, 5.0)
M_JET, E_JET, X_JET = ghost_mat("Jet", CYAN, 0.42)
M_JET2, E_JET2, X_JET2 = ghost_mat("Jet2", CYAN, 0.42)
M_TAB, _ = mat("Tablet", (0.25, 0.45, 0.95), rough=0.4)
M_TABW, _ = mat("TabletWhite", (0.95, 0.95, 0.97), rough=0.5)
M_STARCH, B_STARCH = mat("Starch", GOLD, rough=0.3, emit_rgb=GOLD); B_STARCH.inputs["Emission Strength"].default_value = 0.8
M_PROT, B_PROT = mat("Protein", (0.95, 0.35, 0.30), rough=0.3, emit_rgb=RED); B_PROT.inputs["Emission Strength"].default_value = 0.8
M_AMY, _ = emit_mat("Amylase", CYAN, 3.0)
M_PROTEASE, _ = emit_mat("Protease", GREEN, 3.0)
M_LINK, _ = mat("Link", (0.9, 0.9, 0.9), rough=0.3)
M_JUG, _ = mat("Jug", (0.45, 0.75, 0.95), rough=0.08)
M_JUGCAP, _ = mat("JugCap", (0.15, 0.35, 0.85), rough=0.4)
M_TABLE, _ = mat("StudioTop", (0.12, 0.13, 0.15), rough=0.5)
M_BACK, _ = mat("StudioBack", (0.04, 0.05, 0.08), rough=0.9)
glowc(B_WAT, [(t, 0.25 + 0.9 * omega(t), (BROWN if in_any(t, MURKY) else CYAN)) for t in TS[::3]])
ghost_keys(E_JET, X_JET, [(t, 0.42, (BROWN if in_any(t, BITS) else CYAN)) for t in TS[::3]])
ghost_keys(E_JET2, X_JET2, [(t, 0.42, (BROWN if in_any(t, BITS) else CYAN)) for t in TS[::3]])

# ================= (K) kitchen + dishwasher =================
box("Floor", -400, 400, -400, 200, -2, 0, M_FLOOR)
box("Wall", -400, 400, 62, 64, 0, 260, M_WALL)
# left cabinet (closed), right cabinet (front cut away, dark inside: the drain hose + sink drain live here)
box("CabL", -150, -31, 0, 60, 10, 86, M_CAB); box("CabLDoorGap", -91, -90, -0.4, 0, 12, 84, M_BASE)
box("ToeL", -150, -31, 6, 60, 0, 10, M_BASE)
box("CabRBack", 31, 150, 58, 60, 10, 86, M_CABIN); box("CabRBottom", 31, 150, 0, 60, 8, 10, M_CABIN)
box("CabRSideL", 31, 33, 0, 60, 10, 86, M_CABIN); box("CabRSideR", 148, 150, 0, 60, 10, 86, M_CAB)
box("ToeR", 31, 150, 6, 60, 0, 8, M_BASE)
for nm, x0, x1, y0, y1 in (("CabRCutL", 31, 33, -0.2, 0.0), ("CabRCutB", 31, 150, -0.2, 0.0)):
    pass
box("CabRSecL", 31, 33, -0.3, 0, 10, 86, M_SEC); box("CabRSecBot", 31, 150, -0.3, 0, 8, 10, M_SEC)
# counter with a sink opening x 48..82, y 8..50
for nm, a in (("CounterL", (-150, 48, -3, 62)), ("CounterR", (82, 150, -3, 62)), ("CounterF", (48, 82, -3, 8)), ("CounterB", (48, 82, 50, 62))):
    box(nm, a[0], a[1], a[2], a[3], 86, 90, M_COUNTER)
box("SinkBottom", 48, 82, 8, 50, 66, 67, M_SINK)
box("SinkWallL", 48, 49, 8, 50, 66, 87, M_SINK); box("SinkWallR", 81, 82, 8, 50, 66, 87, M_SINK)
box("SinkWallB", 48, 82, 49, 50, 66, 87, M_SINK); box("SinkWallF", 48, 82, 8, 9, 66, 87, M_SINK)
tube("SinkTail", [(65, 30, 66), (65, 30, 40), (65, 46, 34), (65, 58, 34)], 2.0, M_PVC, seg=14)
FAU, _ = tube("Faucet", [(65, 56, 90), (65, 56, 122), (65, 50, 128), (65, 42, 124), (65, 40, 116)], 1.4, M_FAUC, seg=14)
cyl("FaucetBase", 3, 3, "Z", (65, 56, 91.5), M_FAUC, seg=20)
# --- dishwasher tub (front open: cutaway), x -28..28, y 2..58, z 10..81 ---
box("TubBack", -28, 28, 56, 58, 10, 81, M_TUB)
box("TubL", -28, -27, 2, 56, 10, 81, M_TUB); box("TubR", 27, 28, 2, 56, 10, 81, M_TUB)
box("TubTop", -28, 28, 2, 58, 80, 81, M_TUB)
box("TubFloorF", -28, 28, 16, 21, 9, 10, M_TUB); box("TubFloorB", -28, 28, 35, 58, 9, 10, M_TUB)
box("TubFloorL", -28, -7, 21, 35, 9, 10, M_TUB); box("TubFloorR", 7, 28, 21, 35, 9, 10, M_TUB)
for nm, a in (("SecL", (-28, -27, 1.7, 2, 10, 81)), ("SecR", (27, 28, 1.7, 2, 10, 81)), ("SecTop", (-28, 28, 1.7, 2, 80, 81)), ("SecFloor", (-28, 28, 15.7, 16, 9, 10))):
    box(nm, *a, M_SEC)
box("TrimTop", -30, 30, 0, 4, 81, 86, M_BASE)                              # control strip under the counter
box("BaseBack", -28, 28, 50, 58, 0, 9, M_BASE); box("BaseL", -28, -26, 10, 58, 0, 9, M_BASE); box("BaseR", 26, 28, 10, 58, 0, 9, M_BASE)
# sump (half cylinder, front cut at y 24) + pool water (sump + a thin film on the floor)
SUMP = lathe("Sump", [(0.0, 1.2), (7.6, 1.2), (7.6, 10.0), (7.0, 10.0), (7.0, 2.0), (0.0, 2.0)], M_TUB, a0=0.0, ang=math.pi, seg=40, loc=(0, 28, 0))
SUMPIN = lathe("SumpInner", [(0.0, 2.01), (6.98, 2.01), (6.98, 9.9), (6.9, 9.9), (6.9, 2.05), (0.0, 2.05)], mat("SumpDark", (0.35, 0.37, 0.40), rough=0.4, metallic=0.6)[0], a0=0.0, ang=math.pi, seg=40, loc=(0, 28, 0))
POOLG = empty("PoolGroup", (0, 0, 0))
SW = half_cyl("SumpWater", 6.3, 0, 28, 23.4, 0.0, 7.4, M_WAT, seg=32); SW.location = (0, 28, 2.6)
FILM = box("FloorFilm", -26.8, 26.8, 21.2, 55.8, 10.0, 10.9, M_WAT)
bake_scale(SW, lambda t: (1, 1, max(0.02, min(1.0, level(t) / 0.85))))
windows(FILM, [(a, b) for a, b in [(0.0, T_HOOK_END), (T_FILL0 + 0.85 * (T_FILL1 - T_FILL0), T_DRAIN0 + 0.15 * (T_DRAIN1 - T_DRAIN0)),
                                    (T_REFILL0 + 0.85 * (T_REFILL1 - T_REFILL0), DUR + 1)]])
# filter (twists out at the end)
FG = empty("FilterGroup", (0, 28, 2.4))
bm = bmesh.new(); add_cyl(bm, 4.6, 9.0, "Z", (0, 0, 4.5), seg=24); FMESH = mesh_obj("FilterMesh", bm, M_FILT, FG)
wf = FMESH.modifiers.new("Wire", "WIREFRAME"); wf.thickness = 0.22
sub = FMESH.modifiers.new("Sub", "SUBDIVIDE" if False else "SUBSURF"); FMESH.modifiers.remove(sub)
bm = bmesh.new(); add_cyl(bm, 4.6, 9.0, "Z", (0, 0, 4.5), seg=24)
for e in list(bm.edges): pass
FIN = mesh_obj("FilterFine", bm, mat("FilterFine", (0.6, 0.65, 0.7), rough=0.4, alpha=1.0)[0], FG); FIN.scale = (0.96, 0.96, 1.0)
cyl("FilterRim", 5.4, 1.4, "Z", (0, 0, 9.4), M_ARM, FG, seg=28)
bm = bmesh.new(); add_box(bm, -0.8, 0.8, -4.2, 4.2, 10.0, 12.0); mesh_obj("FilterHandle", bm, M_ARM, FG)
CLOGC = cyl("ClogCarrier", 4.75, 8.4, "Z", (0, 0, 4.6), None, FG, seg=24)
CLOGC.data.materials.append(mat("ClogBase", (0.4, 0.3, 0.2), rough=0.9, alpha=0.0)[0])
try: CLOGC.data.materials[0].blend_method = "BLEND"
except Exception: pass
FOODBIT = obj_from("FoodBit", sphere_mesh("FoodBitM", 0.55, 1), M_FOOD, (0, 0, -5000))
fx.scatter(CLOGC, FOODBIT, density=1.8, scale_min=0.5, scale_max=1.5, seed=7)
windows(CLOGC, CLOG)
def filt_loc(t):
    lift = 16.0 * sst(t, T_TWIST + 0.25, 0.6) if iv(t, T_TWIST, cue("did")) else 0.0
    return (0.0, 28.0, 2.4 + lift)
bake_loc(FG, filt_loc)
bake_rot(FG, lambda t: (0, 0, 4 * math.pi * sst(t, T_TWIST, 0.8) if iv(t, T_TWIST, cue("did")) else 0.0))
windows(FG, [(0.0, T_RINSE), (cue("did"), DUR + 1)])
# heater ring on the floor around the sump
HEAT = torus("Heater", 10.5, 0.65, M_HEAT, (0, 28, 11.2), segU=56)
glowc(B_HEAT, [(0, 0.0, ORANGE), (T_HEAT - 0.05, 0.0, ORANGE), (T_HEAT + 0.3, 9.0, ORANGE), (cue("then") + 0.2, 9.0, ORANGE), (cue("then") + 0.8, 1.2, ORANGE),
               (T_DRAIN0, 1.2, ORANGE), (T_DRAIN0 + 0.5, 0.0, ORANGE)])
# pump + motor under the tub, feed tube up the back wall to the middle + top arms
PUMPG = empty("PumpGroup", (16, 40, 4.6))
cyl("PumpBody", 3.6, 8, "X", (0, 0, 0), M_PUMP, PUMPG, seg=24); cyl("PumpMotor", 3.0, 8, "X", (8, 0, 0), M_MOTOR, PUMPG, seg=24)
glowc(B_MOTOR, [(t, 1.5 * omega(t) + (1.5 if iv(t, T_DRAIN0, T_DRAIN1) else 0.0), GOLD) for t in TS[::3]])
tube("SumpToPump", [(0, 33, 3), (6, 40, 3), (12, 40, 4.6)], 1.6, M_PUMP, seg=12)
tube("PumpToHub", [(14, 38, 6), (8, 32, 8), (0, 28, 9.5), (0, 28, 12.5)], 1.6, M_PUMP, seg=12)
tube("PumpToBack", [(16, 44, 7), (16, 52, 8), (0, 54, 9), (0, 54, 14)], 1.6, M_PUMP, seg=12)
tube("FeedUp", [(0, 54, 12), (0, 54, 47), (0, 50, 47.5), (0, 28, 47.5)], 1.8, M_ARM, seg=14)
tube("FeedTop", [(0, 54, 47), (0, 54, 77.5), (0, 50, 78), (0, 28, 78)], 1.4, M_ARM, seg=14)
# drain hose: pump -> right cabinet -> high loop -> sink drain
DRAINPTS = [(20, 44, 4), (27, 40, 5), (34, 30, 14), (38, 28, 40), (40, 28, 78), (46, 28, 82), (52, 28, 76), (63, 30, 58)]
tube("DrainHose", DRAINPTS, 1.5, M_HOSE, seg=14)
# inlet: supply line from the left cabinet -> inlet valve -> into the tub at the bottom
INPTS = [(-90, 50, 4), (-40, 50, 4), (-24, 24, 4), (-24, 14, 5), (-24, 12, 10), (-24, 12, 11.5)]
tube("Supply", INPTS[:3], 0.9, M_PVC, seg=10)
VALVE = rbox("InletValve", -27, -21, 20, 28, 1.5, 7, 0.8, M_VALVE)
tube("InletElbow", INPTS[3:], 1.0, M_PUMP, seg=10)
glowc(B_VALVE, [(0, 0.0, CYAN)] + [(t, 4.0 if (iv(t, T_FILL0, T_FILL1) or iv(t, T_REFILL0, T_REFILL1)) else 0.0, CYAN) for t in TS[::3]])

# ---------- racks + dishes ----------
def rack(name, z, y0=4, y1=54, x0=-25, x1=25):
    bm = bmesh.new()
    for x in range(x0, x1 + 1, 5): add_seg(bm, (x, y0, z), (x, y1, z), 0.28, 6)
    for y in range(y0, y1 + 1, 5): add_seg(bm, (x0, y, z), (x1, y, z), 0.28, 6)
    for x in (x0, x1):
        add_seg(bm, (x, y0, z), (x, y0, z + 8), 0.3, 6); add_seg(bm, (x, y1, z), (x, y1, z + 8), 0.3, 6)
    add_seg(bm, (x0, y0, z + 8), (x1, y0, z + 8), 0.3, 6); add_seg(bm, (x0, y1, z + 8), (x1, y1, z + 8), 0.3, 6)
    add_seg(bm, (x0, y0, z + 8), (x0, y1, z + 8), 0.3, 6); add_seg(bm, (x1, y0, z + 8), (x1, y1, z + 8), 0.3, 6)
    return mesh_obj(name, bm, M_RACK)
rack("RackLow", 17.0); rack("RackUp", 51.0)
PLATES = []
for j, y in enumerate((12, 21, 30, 39, 48)):
    for x in (-13, 13):
        bm = bmesh.new(); add_cyl(bm, 10.5, 0.8, "Y", (0, 0, 0), seg=40)
        p = mesh_obj(f"Plate_{x}_{y}", bm, M_PLATE); p.location = (x, y, 28.8); PLATES.append(p)
FRONT_PLATES = [p for p in PLATES if p.location.y < 15]
windows_front = [(0.0, cue("nothing")), (cue("most"), DUR + 1)]
for p in PLATES: windows(p, windows_front)
# food specks landing on the front-right plate (stake + failure)
SPK = cyl("PlateSpecks", 10.0, 0.2, "Y", (0, 0, 0), None, seg=40); SPK.location = (13, 11.45, 28.8)
SPK.data.materials.append(mat("SpeckBase", (1, 1, 1), alpha=0.0)[0])
try: SPK.data.materials[0].blend_method = "BLEND"
except Exception: pass
SPECK = obj_from("Speck", sphere_mesh("SpeckM", 0.45, 1), M_FOOD, (0, 0, -5000))
fx.scatter(SPK, SPECK, density=0.25, scale_min=0.6, scale_max=1.6, seed=11)
windows(SPK, SPECKS_PLATE)
bake_scale(SPK, lambda t: (1.0, 1.0, 1.0))
for i, (x, y) in enumerate([(-20, 12), (-12, 12), (-4, 12), (4, 12), (12, 12), (20, 12), (-20, 26), (-10, 26), (10, 26), (20, 26)]):
    bm = bmesh.new(); add_cyl(bm, 3.2, 9.0, "Z", (0, 0, 0), seg=24); cup = mesh_obj(f"Cup{i}", bm, M_CUP); cup.location = (x, y, 56.5)
for i, x in enumerate((-14, 0, 14)):
    bowl = lathe(f"Bowl{i}", [(0.0, 0.0), (5.5, 0.6), (8.0, 5.0), (7.4, 5.2), (5.0, 1.4), (0.0, 1.0)], M_BOWL, ang=2 * math.pi, seg=40, loc=(x, 42, 52))
    bowl.rotation_euler = (math.radians(-70), 0, 0)

# ---------- spray arms (spun by the jets, no motor) ----------
def spray_arm(name, z, half_len, ang, jets_up, jets_down, jl, jet_m):
    g = empty(name, (0, 28, z))
    bm = bmesh.new(); add_box(bm, -half_len, half_len, -2.0, 2.0, -0.8, 0.8)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.5, segments=2, profile=0.5, affect="EDGES")
    arm = mesh_obj(name + "Bar", bm, M_ARM, g)
    cyl(name + "Hub", 2.6, 2.4, "Z", (0, 0, 0), M_ARM, g, seg=24)
    bm = bmesh.new()
    for xn in jets_up:
        s = 1 if xn > 0 else -1
        jet_bm(bm, (xn, 0, 0.8), (0, -s * 0.36, 1.0), jl, 0.25, 1.9)
    for xn in jets_down:
        s = 1 if xn > 0 else -1
        jet_bm(bm, (xn, 0, -0.8), (0, -s * 0.36, -1.0), jl * 0.7, 0.25, 1.6)
    J = mesh_obj(name + "Jets", bm, jet_m, g)
    bake_rot(g, lambda t: (0, 0, AT(ang, t)))
    windows(J, [(a, min(b, DUR)) for a, b in SPIN])
    return g, arm, J
ARM1, ARM1BAR, JETS1 = spray_arm("ArmLow", 13.6, 22.0, ANG1, (-20, -13, -6, 6, 13, 20), (), 26.0, M_JET)
ARM2, _, JETS2 = spray_arm("ArmMid", 47.5, 19.0, ANG2, (-17, -9, 9, 17), (-14, 14), 18.0, M_JET2)
ARM3, _, JETS3 = spray_arm("ArmTop", 77.0, 11.0, ANG3, (), (-9, -4, 4, 9), 26.0, M_JET2)
# reaction arrows on the lower arm (jet back, arm forward) for "every jet pushes the arm the other way"
bm = bmesh.new()
for xn in (-20, 20):
    s = 1 if xn > 0 else -1
    arrow3d_bm(bm, (xn, -s * 1.0, 3.0), (xn, -s * 1.0 - s * -0.0, 3.0), 0.4) if False else None
    arrow3d_bm(bm, (xn, s * 2.5, 1.8), (xn, s * 13.0, 1.8), 0.55)
REACT = mesh_obj("ReactArrows", bm, M_GOLDA, ARM1)
windows(REACT, [(cue("pushes"), cue("most"))])
# spray droplets (particles) from the lower arm
SPRAYE = box("SprayEmitter", -21, 21, -1.0, 1.0, 0.9, 1.1, None); par(SPRAYE, ARM1)
pm = fx.particles(SPRAYE, "rain", F(T_SPIN1), F(T_DRAIN0), count=900)
if pm:
    ps = pm.particle_system.settings; ps.particle_size = 0.32; ps.normal_factor = 160.0; ps.factor_random = 0.5; ps.effector_weights.gravity = 0.25; ps.lifetime = 14
EMITTERS = [SPRAYE]

# ---------- flow beads ----------
CIRC = [(9, 20, 40), (9, 18, 20), (6, 22, 11), (2, 26, 8), (0, 28, 4), (6, 38, 3), (12, 40, 4), (16, 50, 8), (0, 54, 14), (0, 54, 46), (0, 46, 47.5), (0, 30, 47.5)]
CIRC_W = [(cue("same"), cue("and2")), (cue("the9"), cue("after"))]
beads2("Circ", CIRC, 26, 1.1, M_BEAD, CIRC_W, integ(lambda t: 34.0))
BITPATH = [(0, 28, 4), (6, 38, 3), (12, 40, 4), (10, 34, 8), (0, 28, 11), (6, 26, 14), (13, 14, 22), (13, 12, 28)]
beads2("Bits", BITPATH, 14, 0.6, M_DIRTY, BITS, integ(lambda t: 30.0))
beads2("DrainBeads", DRAINPTS, 22, 0.9, M_DIRTY, [(T_DRAIN0 + 0.1, T_DRAIN1 + 0.3)], integ(lambda t: 55.0))
beads2("InletBeads", INPTS, 16, 0.6, M_BEAD, [(T_FILL0, T_FILL1), (T_REFILL0, T_REFILL1 + 0.2)], integ(lambda t: 45.0))
# Mantaflow: the first fill into the sump (laptop bake, res 64)
FL_DOM = box("FillDomain", -26.5, 26.5, 10.5, 55.5, 2.2, 20.0, None); FL_DOM.display_type = "WIRE"
FL_IN = cyl("FillInflow", 0.9, 1.2, "Z", (-24, 12, 12.5), None, seg=12)
fx.fluid_domain(FL_DOM, FL_IN, eff=[bpy.data.objects["TubFloorF"], bpy.data.objects["TubFloorB"], bpy.data.objects["TubFloorL"], bpy.data.objects["TubFloorR"], SUMP],
                res=64, start=F(T_FILL0), end=F(T_FILL0 + 3.0), cache_dir=os.path.join(HERE, "cache_fluid"))
FL_IN.hide_render = True
if not FLUID_BAKE: FL_DOM.hide_render = True
else:
    try: FL_DOM.data.materials.append(M_WAT); windows(FL_DOM, [(T_FILL0, T_FILL0 + 3.0)])
    except Exception as e: print("fluid material skipped", e)
# the rinse at the sink: a copy of the filter under the tap
FR = empty("FilterRinse", (65, 34, 92))
bm = bmesh.new(); add_cyl(bm, 4.6, 9.0, "Z", (0, 0, 4.5), seg=24); FRM = mesh_obj("FilterRinseMesh", bm, M_FILT, FR)
wf = FRM.modifiers.new("Wire", "WIREFRAME"); wf.thickness = 0.22
bm = bmesh.new(); add_cyl(bm, 4.6, 9.0, "Z", (0, 0, 4.5), seg=24); o = mesh_obj("FilterRinseFine", bm, bpy.data.materials["FilterFine"], FR); o.scale = (0.96, 0.96, 1)
cyl("FilterRinseRim", 5.4, 1.4, "Z", (0, 0, 9.4), M_ARM, FR, seg=28)
FRC = cyl("RinseClog", 4.75, 8.4, "Z", (0, 0, 4.6), None, FR, seg=24); FRC.data.materials.append(bpy.data.materials["ClogBase"])
fx.scatter(FRC, FOODBIT, density=1.8, scale_min=0.5, scale_max=1.5, seed=9)
bake_rot(FR, lambda t: (math.radians(-25), 0, 1.2 * t))
windows(FR, [(T_RINSE, cue("did"))]); windows(FRC, [(T_RINSE, T_RINSE + 0.75)])
STREAM = cyl("TapStream", 0.9, 1.0, "Z", (0, 0, -0.5), M_WAT, seg=16); STREAM.location = (65, 40, 116)
bake_scale(STREAM, lambda t: (1, 1, 24.0 * sst(t, T_RINSE - 0.1, 0.2)))
windows(STREAM, [(T_RINSE - 0.1, cue("did"))])
DR = box("RinseDrops", 61, 69, 30, 38, 91.5, 92.0, None)
pm4 = fx.particles(DR, "rain", F(T_RINSE), F(cue("did")), count=160)
if pm4:
    ps = pm4.particle_system.settings; ps.particle_size = 0.35; ps.normal_factor = 30.0; ps.effector_weights.gravity = 1.0; ps.lifetime = 12
EMITTERS.append(DR)

# ================= (D) the door: detergent cup =================
DX = 1200.0
box("DBack", DX - 300, DX + 300, 120, 124, -100, 300, M_BACK)
box("DFloor", DX - 300, DX + 300, -150, 124, 6, 10, M_TUB)
DOOR = box("DoorPanel", DX - 30, DX + 30, 0, 3, 10, 86, M_TUB)
box("CupFrame", DX - 18, DX + 0, -0.6, 0, 48, 62, M_ARM)
box("CupRecess", DX - 16, DX - 2, -0.7, -0.5, 50, 60, M_BASE)
LIDG = empty("LidHinge", (DX - 9, -0.8, 50))
box("Lid", -7.5, 7.5, -1.0, 0.0, 0.0, 10.5, M_ARM, LIDG)
bake_rot(LIDG, lambda t: (math.radians(105) * sst(t, T_POPS, 0.18), 0, 0))
bm = rbox_bm(-4.5, 4.5, -1.1, 1.1, -3.0, 3.0, 0.5, 2); add_box(bm, -4.4, 4.4, -1.15, -1.05, -1.0, 1.0, 1)
TAB = mesh_obj("Tablet", bm, [M_TAB, M_TABW]); TAB.location = (DX - 9, -2.2, 55.5)
fx.rigid([TAB], passive=[DOOR, bpy.data.objects["DFloor"]], mass=0.02, friction=0.6, bounce=0.25)
T_RIG0 = T_POPS + 0.12
RAINE = box("DoorRain", DX - 40, DX + 40, -30, -5, 95, 96, None)
pm2 = fx.particles(RAINE, "rain", F(cue("after")), F(cue("the14")), count=260)
if pm2:
    ps = pm2.particle_system.settings; ps.particle_size = 0.35; ps.normal_factor = -10.0; ps.effector_weights.gravity = 1.0; ps.lifetime = 30
EMITTERS.append(RAINE)
cyl("RinseAidCap", 3.2, 1.2, "Y", (DX + 9, -0.6, 55), M_ARM, seg=28)
box("DoorEdgeL", DX - 30, DX - 28, -1.5, 0, 10, 86, M_TUB); box("DoorEdgeR", DX + 28, DX + 30, -1.5, 0, 10, 86, M_TUB)

# ================= (E) enzymes on a plate =================
EX = 2400.0
box("EPlate", EX - 90, EX + 90, -40, 80, -6, 0, mat("EPlateMat", (0.22, 0.25, 0.30), rough=0.15)[0])
box("EBack", EX - 400, EX + 400, 140, 144, -200, 300, M_BACK)
T_AMY0, T_AMY1 = cue("cut"), cue("sugars") + 0.3
T_PRO0, T_PRO1 = cue("break"), cue("apart") + 0.4
T_WASH = cue("hot")
def chain(name, pts, m_, t0, t1, enz_m, rsp=2.4):
    me = sphere_mesh(name + "M", rsp, 2); me.materials.append(m_)
    n = len(pts); objs = []; T = []
    for i, p in enumerate(pts):
        ti = lerp(t0, t1, i / (n - 1)); T.append(ti)
        o = obj_from(f"{name}{i}", me)
        rnd = random.Random(i * 7 + len(name))
        dx, dy, dz = rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(2.0, 5.0)
        def fn(t, p=p, ti=ti, dx=dx, dy=dy, dz=dz):
            u = sst(t, ti + 0.1, 0.6); w = sst(t, T_WASH + 0.05 * dx, 1.0)
            return (p[0] + dx * u + 150.0 * w, p[1] + dy * u, p[2] + dz * u + 2.0 * math.sin(3 * t + dx) * u)
        bake_loc(o, fn); objs.append(o)
    links = []
    for i in range(n - 1):
        bm = bmesh.new(); add_seg(bm, pts[i], pts[i + 1], 0.55, 8); L = mesh_obj(f"{name}Link{i}", bm, M_LINK)
        windows(L, [(0.0, T[i] + 0.05)]); links.append(L)
    enz = obj_from(name + "Enzyme", sphere_mesh(name + "EnzM", 4.8, 3), enz_m)
    P = Path([Vector(p) + Vector((0, -4.5, 3.5)) for p in pts])
    bake_loc(enz, lambda t: tuple(P.at(P.L * lin((t - t0) / (t1 - t0))) + Vector((0, 0, 0.6 * math.sin(14 * t)))) if t < T_WASH else
             tuple(P.at(P.L) + Vector((60.0 * sst(t, T_WASH, 1.4), 0, 0))))
    windows(enz, [(cue("its") - 0.2, DUR + 1)])
    return objs, enz
ST = [(EX - 46 + 5.2 * i, 8 + 1.5 * math.sin(i * 0.9), 2.2) for i in range(12)]
PR = [(EX + 16 + 4.4 * i, 30 + 4.0 * math.sin(i * 1.3), 2.2 + 2.5 * (1 + math.cos(i * 1.3))) for i in range(12)]
STARCH, AMY = chain("Starch", ST, M_STARCH, T_AMY0, T_AMY1, M_AMY)
PROT, PROE = chain("Protein", PR, M_PROT, T_PRO0, T_PRO1, M_PROTEASE, rsp=2.6)
EBEAD = [(EX - 120, -8, 4), (EX + 150, -8, 4)]
beads2("EWash", EBEAD, 30, 0.7, M_BEAD, [(T_WASH, cue("then2"))], integ(lambda t: 160.0), smooth=False)

# ================= (J) gallon jugs =================
JX = -2400.0
box("JFloor", JX - 400, JX + 400, -300, 200, -3, 0, M_TABLE)
box("JBack", JX - 500, JX + 500, 160, 164, -100, 500, M_BACK)
def jug(name, loc):
    g = empty(name, loc)
    o = rbox(name + "Body", -6.5, 6.5, -6.5, 6.5, 0, 20, 2.2, M_JUG); par(o, g)
    cyl(name + "Neck", 2.0, 4.0, "Z", (0, 0, 22.0), M_JUG, g, seg=16); cyl(name + "Cap", 2.3, 1.6, "Z", (0, 0, 24.6), M_JUGCAP, g, seg=16)
    bm = bmesh.new(); add_seg(bm, (3.0, 0, 21.0), (5.2, 0, 17.5), 0.9, 8); add_seg(bm, (5.2, 0, 17.5), (5.2, 0, 11.0), 0.9, 8); mesh_obj(name + "Handle", bm, M_JUG, g)
    return g
JL = []
for i, (x, y, z) in enumerate([(-80, 0, 0), (-64, 0, 0), (-80, 0, 26.5), (-64, 0, 26.5)]):
    g = jug(f"JugL{i}", (JX + x, y, z)); JL.append(g)
    t0 = cue("three2") + 0.12 * i if i < 3 else cue("four")
    bake_scale(g, lambda t, t0=t0: (pop(t, t0),) * 3)
JR = []
for k in range(27):
    col, row = k % 9, k // 9
    g = jug(f"JugR{k}", (JX + 0 + 15.5 * col, 0, 26.5 * row)); JR.append(g)
    t0 = cue("washing") + 0.065 * k
    bake_scale(g, lambda t, t0=t0: (pop(t, t0, 0.18),) * 3)

# ================= lights + world =================
fx.hdri("interior", strength=0.35, rotation_deg=0.0, show_background=False)
fx.glare(threshold=1.0, strength=0.4, size=7)
LS = float(arg("--light", "1.0"))
area("KKey", (-140, -220, 200), 240, 5.5e5 * LS, (1.0, 0.94, 0.86), (0, 20, 40))
area("KFill", (180, -200, 90), 200, 2.0e5 * LS, (0.82, 0.90, 1.0), (10, 20, 40))
area("TubIn", (0, -40, 78), 40, 2.4e4 * LS, (0.9, 0.95, 1.0), (0, 30, 20))
area("BaseLight", (0, -30, 6), 30, 1.6e4 * LS, (1.0, 0.96, 0.9), (0, 30, 4))
area("SinkL", (65, -40, 160), 80, 6.0e4 * LS, (1.0, 0.95, 0.9), (65, 30, 90))
area("DKey", (DX - 120, -160, 120), 200, 3.0e5 * LS, (0.9, 0.95, 1.0), (DX, 0, 50))
area("DRim", (DX + 120, 80, 120), 120, 1.5e5 * LS, (0.4, 0.8, 1.0), (DX, 0, 50))
area("EKey", (EX - 100, -150, 150), 220, 3.5e5 * LS, (1.0, 0.95, 0.9), (EX, 20, 0))
area("ERim", (EX + 150, 100, 80), 160, 1.2e5 * LS, (0.5, 0.85, 1.0), (EX, 20, 0))
area("JKey", (JX - 150, -250, 220), 260, 5.0e5 * LS, (1.0, 0.95, 0.9), (JX, 0, 30))
area("JRim", (JX + 200, 100, 150), 200, 2.0e5 * LS, (0.5, 0.8, 1.0), (JX, 0, 30))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
D_ = lambda x, y, z: (DX + x, y, z); E_ = lambda x, y, z: (EX + x, y, z); J_ = lambda x, y, z: (JX + x, y, z)
SHOTS = [
    (0.0, (22, -98, 44), (0, 28, 38), 30),                                         # hook: never fills up, jets spinning
    (cue("and2") - 0.01, (14, -82, 40), (0, 28, 36), 30),
    (cue("and2"), (24, -32, 34), (13, 12, 28), 34, "cut"),                         # stake: food back onto the plate
    (cue("heres") - 0.01, (20, -26, 33), (13, 12, 28), 36),
    (cue("heres"), (10, -200, 62), (10, 28, 48), 30, "cut"),                       # wide kitchen, machine empty
    (cue("water2") - 0.01, (6, -160, 54), (4, 28, 44), 30),
    (cue("water2"), (-18, -30, 9), (-17, 22, 6), 34, "cut"),                       # water in only at the bottom
    (cue("the3"), (7, -14, 9), (0, 28, 5), 40, "cut"),                            # the sump
    (cue("a2") - 0.01, (5, -10, 9), (0, 28, 5), 42),
    (cue("a2"), (-6, -62, 34), (0, 28, 11), 30, "cut"),                            # heater ring
    (cue("then"), (26, -12, 7), (14, 38, 4.6), 34, "cut"),                           # pump
    (cue("into2"), (12, -98, 42), (0, 28, 38), 30, "cut"),                         # into the spray arms
    (cue("nothing"), (10, -12, 42), (0, 28, 13), 30, "cut"),                       # lower arm close, spinning by itself
    (cue("most") - 0.01, (6, -8, 40), (0, 28, 13), 32),
    (cue("most"), (0, -112, 46), (0, 28, 45), 30, "cut"),                          # three arms
    (cue("so2"), (20, -52, 20), (6, 26, 32), 28, "cut"),                           # blasted from below
    (cue("the9"), (-18, -88, 40), (0, 28, 30), 30, "cut"),                         # the loop
    (cue("after") - 0.01, (-12, -76, 34), (0, 28, 26), 30),
    (cue("after"), D_(14, -120, 60), D_(-4, 0, 50), 30, "cut"),                     # the soap door
    (cue("the14") - 0.01, D_(6, -80, 56), D_(-8, 0, 48), 32),
    (cue("the14"), E_(8, -135, 62), E_(8, 20, 0), 30, "cut"),                   # enzymes
    (cue("cut"), E_(-18, -80, 30), E_(-18, 8, 2), 30),
    (cue("break") - 0.01, E_(-10, -78, 30), E_(-10, 10, 2), 30),
    (cue("break"), E_(40, -75, 32), E_(40, 30, 4), 30, "cut"),
    (cue("hot") - 0.01, E_(44, -78, 32), E_(44, 30, 4), 30),
    (cue("hot"), E_(30, -100, 50), E_(40, 20, 4), 30, "cut"),
    (cue("then2"), (38, -150, 52), (38, 30, 44), 30, "cut"),                       # drain: hose + high loop
    (cue("fresh"), (-18, -26, 9), (-22, 22, 5), 34, "cut"),                       # fresh water in
    (cue("and6"), (8, -100, 42), (0, 28, 38), 30, "cut"),                          # rinse
    (cue("a6"), J_(-72, -120, 42), J_(-72, 0, 26), 32, "cut"),                     # three or four gallons
    (cue("washing") - 0.01, J_(-66, -140, 44), J_(-66, 0, 26), 32),
    (cue("washing"), J_(24, -330, 80), J_(24, 0, 40), 30, "cut"),                  # up to twenty-seven
    (cue("now") - 0.01, J_(24, -350, 82), J_(24, 0, 40), 30),
    (cue("now"), (7, -14, 9), (0, 28, 5), 40, "cut"),                             # the clogged filter
    (cue("the20") - 0.01, (5, -8, 9), (0, 28, 5), 42),
    (cue("the20"), (22, -50, 26), (8, 24, 20), 30, "cut"),                         # bits slip through, up the jets
    (cue("land"), (24, -32, 34), (13, 12, 28), 34, "cut"),                         # onto the plate
    (cue("so3"), (6, -22, 17), (0, 28, 13), 36, "cut"),                            # twist it out
    (cue("rinse2"), (76, -36, 108), (65, 34, 98), 32, "cut"),                      # rinse under the tap
    (cue("did"), (0, -175, 58), (0, 28, 45), 30, "cut"),                           # CTA
    (DUR, (0, -235, 64), (0, 28, 46), 30),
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
FSTOP = float(arg("--fstop", "0.03"))
bake_scalar(cam_d, "dof.aperture_fstop", [max(2.8, min(8.0, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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

# ================= simulations =================
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred: cloud stills step the sim frame by frame")
else: fx.bake_rigid(max(1, F(T_RIG0) - 2), min(FRAMES, F(T_RIG0 + 2.5)))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
WP = lambda o: (lambda t: tuple(o.matrix_world.translation))
AP = {"pool": (-12, 30, 11), "sump": (0, 24, 4), "heater": (13, 21, 11.5), "pump": (16, 38, 4.6), "arm": (lambda t: (12.0, 24.0, 14.0)),
      "arm2": (14, 28, 47.5), "arm3": (8, 28, 77), "filter": (0, 24, 8), "inlet": (-24, 20, 5), "drain": (44, 46, 62), "loop": (48, 46, 82),
      "plate": (13, 12, 36), "door": (DX - 9, -1, 64), "tablet": WP(TAB), "starch": (EX - 20, 8, 4), "amylase": WP(AMY), "protein": (EX + 40, 30, 6),
      "protease": WP(PROE), "jugsL": (JX - 72, 0, 56), "jugsR": (JX + 62, 0, 82), "tap": (65, 40, 116), "filterR": (65, 34, 100)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "spin": [[round(a, 3), round(min(b, DUR), 3)] for a, b in SPIN],
          "fill": [[round(T_FILL0, 3), round(T_FILL1, 3)], [round(T_REFILL0, 3), round(T_REFILL1, 3)]], "drain": [round(T_DRAIN0, 3), round(T_DRAIN1, 3)],
          "heat": round(T_HEAT, 3), "pops": round(T_POPS, 3), "tablet_land": round(T_POPS + 0.55, 3), "amylase": [round(T_AMY0, 3), round(T_AMY1, 3)],
          "protease": [round(T_PRO0, 3), round(T_PRO1, 3)], "wash": round(T_WASH, 3), "jugsL": [round(cue("three2"), 3), round(cue("four"), 3)],
          "jugsR": [round(cue("washing"), 3), round(cue("washing") + 0.065 * 26, 3)], "twist": round(T_TWIST, 3), "rinse": round(T_RINSE, 3),
          "bits": [[round(a, 3), round(b, 3)] for a, b in BITS], "specks": [[round(a, 3), round(b, 3)] for a, b in SPECKS_PLATE]}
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
