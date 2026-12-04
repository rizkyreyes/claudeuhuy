# How electricity gets into your house (3d-84): "Turn off your main breaker, and the thick wires feeding it are still live."
# Three stations, cut between: (P) a giant breaker panel on a dark studio set at x = MX: the main breaker (handle flips OFF in the hook), the
# thick service conductors on its line lugs (stay red-live), two bus bars (gold leg A, cyan leg B) with alternating fingers, single-pole and
# double-pole breakers that fly out and clip back in, the neutral bar (white) and the ground wire; (H) a one-story house on a cut-away
# diorama lot at the origin at sunset: wood pole with the transformer can (cut open: primary, center-tapped secondary, white neutral tap),
# the triplex service drop (two insulated hots twisted around a bare neutral messenger) to the mast, drip loop + weatherhead in the rain,
# the meter, a cut-away front wall into the living room (lamps go dark when the main is off), soil section with the 8 ft ground rod being
# driven; (I) inside the house: the panel on the front wall, door open.
# Illustrative, not to scale (wires, meter and macro panel drawn oversized). Generic parts, no brand, no text, no people. 1 unit = 1 m.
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
scene.gravity = (0.0, 0.0, -9.81)                # 1 unit = 1 m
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
# ================= power-into-house-3d: giant panel (P), house lot (H), inside (I) =================
# =====================================================================================================
MX = 100.0                                      # panel studio station
LEGA, LEGB, NEUC, LIVE = GOLD, CYAN, (0.95, 0.97, 1.0), (1.0, 0.22, 0.14)
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
P_ = lambda x, y, z: (MX + x, y, z)
T_OFF, T_ON = cue("off") + 0.05, cue("through") + 0.1
T_OUT, T_SMALL, T_DBL, T_BACK = cue("behind"), cue("grabs"), cue("grabs2"), cue("the23") - 0.2
T_ROD0, T_ROD1 = cue("driven"), cue("into3") + 0.1
T_DARK, T_LIGHT = cue("shuts") + 0.1, cue("do") - 0.05
EMITTERS = []

# ================= materials =================
def glass2(name, tint, edge):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*tint, 1); b.inputs["Roughness"].default_value = 0.04
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.5
    b.inputs["Emission Color"].default_value = (*edge, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
M_TUB = mat("PanelTub", (0.55, 0.57, 0.60), rough=0.45, metallic=0.6)[0]
M_INS = mat("BusInsulator", (0.05, 0.05, 0.06), rough=0.6)[0]
M_BUSA, B_BUSA = mat("BusA", (0.80, 0.55, 0.32), rough=0.25, metallic=1.0, emit_rgb=LEGA)
M_BUSB, B_BUSB = mat("BusB", (0.80, 0.55, 0.32), rough=0.25, metallic=1.0, emit_rgb=LEGB)
M_BRK, B_BRK = mat("BreakerBody", (0.035, 0.035, 0.04), rough=0.35, emit_rgb=LEGA)
M_BRKS, B_BRKS = mat("BreakerSmall", (0.035, 0.035, 0.04), rough=0.35, emit_rgb=LEGA)
M_BRKD, B_BRKD = mat("BreakerDouble", (0.035, 0.035, 0.04), rough=0.35, emit_rgb=(0.65, 0.85, 0.65))
M_MAIN, B_MAIN = mat("MainBreaker", (0.04, 0.04, 0.045), rough=0.35, emit_rgb=GOLD)
M_HANDLE, B_HANDLE = mat("Handle", (0.12, 0.12, 0.13), rough=0.4, emit_rgb=GOLD)
M_SVCA, B_SVCA = mat("ServiceA", (0.03, 0.03, 0.03), rough=0.5, emit_rgb=LIVE)
M_SVCB, B_SVCB = mat("ServiceB", (0.03, 0.03, 0.03), rough=0.5, emit_rgb=LIVE)
M_NEUB, B_NEUB = mat("NeutralBar", (0.82, 0.84, 0.86), rough=0.3, metallic=1.0, emit_rgb=NEUC)
M_WHT, B_WHT = mat("WhiteWire", (0.85, 0.85, 0.83), rough=0.5, emit_rgb=NEUC)
M_GND, B_GND = mat("GroundWire", (0.80, 0.45, 0.25), rough=0.3, metallic=1.0, emit_rgb=GREEN)
M_BLK, B_BLK = mat("BranchWire", (0.04, 0.04, 0.04), rough=0.5, emit_rgb=LEGA)
M_BLKA, B_BLKA = mat("BranchWireA", (0.04, 0.04, 0.04), rough=0.5, emit_rgb=LEGA)
M_BLKB, B_BLKB = mat("BranchWireB", (0.04, 0.04, 0.04), rough=0.5, emit_rgb=LEGB)
M_LUG, B_LUG = mat("Lug", (0.75, 0.75, 0.72), rough=0.3, metallic=1.0, emit_rgb=LIVE)
M_BACKD = mat("StudioBack", (0.02, 0.025, 0.035), rough=0.9)[0]
M_FLOORS = mat("StudioFloor", (0.03, 0.035, 0.045), rough=0.3)[0]
M_GOLDG = emit_mat("BeadGold", LEGA, 9.0)[0]
M_CYANG = emit_mat("BeadCyan", LEGB, 9.0)[0]
M_WHTG = emit_mat("BeadWhite", NEUC, 7.0)[0]
M_WATER, B_WATER = mat("Drop", (0.55, 0.80, 1.0), rough=0.05, emit_rgb=(0.45, 0.75, 1.0)); B_WATER.inputs["Emission Strength"].default_value = 1.5
# house lot
M_GRASS = mat("Grass", (0.10, 0.22, 0.06), rough=0.85, noise=6.0)[0]
M_SOIL = mat("Soil", (0.23, 0.14, 0.08), rough=0.95, noise=3.0)[0]
M_TOPSOIL = mat("Topsoil", (0.12, 0.075, 0.045), rough=0.95, noise=5.0)[0]
M_PLINTH = mat("Plinth", (0.04, 0.04, 0.05), rough=0.5)[0]
M_ROAD = mat("Asphalt", (0.07, 0.07, 0.075), rough=0.8, noise=40.0)[0]
M_WOOD = mat("PoleWood", (0.28, 0.17, 0.09), rough=0.8, noise=12.0)[0]
M_CAN, B_CAN = mat("CanPaint", (0.46, 0.49, 0.50), rough=0.4, metallic=0.5)
M_IRON = mat("CanCore", (0.18, 0.18, 0.2), rough=0.5, metallic=0.8)[0]
M_PRI, B_PRI = mat("CanPrimary", (0.85, 0.42, 0.20), rough=0.3, metallic=1.0, emit_rgb=CYAN)
M_SECA, B_SECA = mat("CanSecA", (0.85, 0.42, 0.20), rough=0.3, metallic=1.0, emit_rgb=LEGA)
M_SECB, B_SECB = mat("CanSecB", (0.85, 0.42, 0.20), rough=0.3, metallic=1.0, emit_rgb=LEGB)
M_TAP, B_TAP = mat("CenterTap", (0.85, 0.86, 0.88), rough=0.3, metallic=1.0, emit_rgb=NEUC)
M_PORC = mat("Porcelain", (0.55, 0.40, 0.30), rough=0.2)[0]
M_PWIRE, B_PWIRE = mat("PrimaryWire", (0.55, 0.56, 0.58), rough=0.35, metallic=1.0, emit_rgb=CYAN)
M_HOTA, B_HOTA = mat("DropHotA", (0.03, 0.03, 0.035), rough=0.45, emit_rgb=LEGA)
M_HOTB, B_HOTB = mat("DropHotB", (0.03, 0.03, 0.035), rough=0.45, emit_rgb=LEGB)
M_NEU, B_NEU = mat("DropNeutral", (0.72, 0.74, 0.76), rough=0.3, metallic=1.0, emit_rgb=NEUC)
M_CONDUIT = mat("Conduit", (0.62, 0.64, 0.66), rough=0.35, metallic=0.8)[0]
M_MBASE, B_MBASE = mat("MeterBase", (0.50, 0.53, 0.55), rough=0.4, metallic=0.6, emit_rgb=LIVE)
M_METER = mat("MeterBody", (0.85, 0.86, 0.84), rough=0.4)[0]
M_LCD, B_LCD = mat("MeterLCD", (0.02, 0.03, 0.03), rough=0.2, emit_rgb=(0.35, 1.0, 0.75)); B_LCD.inputs["Emission Strength"].default_value = 0.6
M_SEG, B_SEG = emit_mat("MeterSeg", (0.35, 1.0, 0.75), 6.0)
M_GLASS, B_GLASS = glass2("MeterGlass", (0.95, 0.97, 1.0), CYAN)
M_SIDING = mat("Siding", (0.78, 0.74, 0.66), rough=0.6, noise=2.0)[0]
M_TRIM = mat("Trim", (0.92, 0.92, 0.90), rough=0.5)[0]
M_SHINGLE = mat("Shingles", (0.30, 0.27, 0.26), rough=0.9, noise=25.0)[0]
M_PAINT = mat("InteriorPaint", (0.70, 0.67, 0.60), rough=0.8)[0]
M_FLOORW = mat("WoodFloor", (0.36, 0.22, 0.12), rough=0.45, noise=10.0)[0]
M_STUD = mat("Stud", (0.62, 0.48, 0.30), rough=0.7, noise=14.0)[0]
M_SOFA = mat("Sofa", (0.20, 0.27, 0.35), rough=0.8)[0]
M_SHADE, B_SHADE = mat("LampShade", (0.95, 0.88, 0.72), rough=0.6, emit_rgb=(1.0, 0.78, 0.45))
M_TV, B_TV = mat("TVScreen", (0.01, 0.01, 0.015), rough=0.15, emit_rgb=(0.35, 0.55, 1.0))
M_WIN, B_WIN = mat("WindowGlow", (0.10, 0.10, 0.12), rough=0.2, emit_rgb=(1.0, 0.75, 0.42))
M_ROD, B_ROD = mat("GroundRod", (0.72, 0.42, 0.22), rough=0.3, metallic=1.0, emit_rgb=GREEN)
M_ROCK = mat("Pebble", (0.42, 0.38, 0.33), rough=0.8)[0]
M_LEAF = mat("Leaves", (0.09, 0.20, 0.07), rough=0.85)[0]

# ================= (P) the giant panel =================
box("StudioBackP", MX - 8, MX + 8, 1.2, 1.3, -1.0, 9.0, M_BACKD)
box("StudioFloorP", MX - 8, MX + 8, -8.0, 1.3, -0.1, 0.0, M_FLOORS)
TUB = open_box("Tub", MX - 0.85, MX + 0.85, 0.0, 0.45, 0.0, 3.2, 0.03, M_TUB, open_=("front",))
box("BusBacker", MX - 0.30, MX + 0.30, 0.36, 0.42, 0.25, 2.20, M_INS)
BUSA = box("BusBarA", MX - 0.16, MX - 0.08, 0.30, 0.36, 0.30, 2.15, M_BUSA)
BUSB = box("BusBarB", MX + 0.08, MX + 0.16, 0.30, 0.36, 0.30, 2.15, M_BUSB)
ROWZ = [1.95 - 0.21 * k for k in range(8)]
bmA, bmB = bmesh.new(), bmesh.new()
for k, z in enumerate(ROWZ):
    bm_, x0, x1 = (bmA, -0.12, -0.08) if k % 2 == 0 else (bmB, 0.08, 0.12)
    add_box(bm_, MX - 0.30, MX + 0.30, 0.24, 0.29, z - 0.03, z + 0.03)          # the finger (stab) both columns clip onto
    add_box(bm_, MX + x0 - 0.02, MX + x1 + 0.02, 0.28, 0.31, z - 0.03, z + 0.03)  # its stem into its own bar
FINGA = mesh_obj("FingersA", bmA, M_BUSA); FINGB = mesh_obj("FingersB", bmB, M_BUSB)
# main breaker + handle (pivot at the front face), line lugs, service conductors from the top
MAIN = rbox("MainBreaker", MX - 0.32, MX + 0.32, 0.05, 0.30, 2.25, 2.62, 0.015, M_MAIN)
HPIV = empty("HandlePivot", P_(0.0, 0.05, 2.435))
bm = bmesh.new(); add_box(bm, -0.10, 0.10, -0.06, 0.0, -0.025, 0.11)
HANDLE = mesh_obj("MainHandle", bm, M_HANDLE, parent=HPIV)
ANG_ON, ANG_OFF = math.radians(-28), math.radians(28)     # handle top tilts toward the camera when OFF (down)
bake_fn(HPIV, "rotation_euler", 0, lambda t: ANG_ON + (ANG_OFF - ANG_ON) * ease((t - T_OFF) / 0.12) if t < T_ON else ANG_OFF + (ANG_ON - ANG_OFF) * ease((t - T_ON) / 0.12))
LUGS = [box(f"Lug{s}", MX + s * 0.15 - 0.05, MX + s * 0.15 + 0.05, 0.08, 0.22, 2.62, 2.70, M_LUG) for s in (-1, 1)]
SVCA, _ = tube("ServiceA", [P_(-0.15, 0.15, 2.69), P_(-0.15, 0.17, 3.0), P_(-0.22, 0.25, 3.4), P_(-0.30, 0.30, 4.6)], 0.045, M_SVCA, seg=18)
SVCB, _ = tube("ServiceB", [P_(0.15, 0.15, 2.69), P_(0.15, 0.17, 3.0), P_(0.22, 0.25, 3.4), P_(0.30, 0.30, 4.6)], 0.045, M_SVCB, seg=18)
NEUB = box("NeutralBar", MX - 0.72, MX - 0.66, 0.25, 0.31, 0.50, 2.00, M_NEUB)
bm = bmesh.new()
for k in range(10): add_cyl(bm, 0.018, 0.04, "Y", (MX - 0.69, 0.23, 0.6 + 0.15 * k), seg=10)
mesh_obj("NeutralScrews", bm, M_NEUB)
NEU_IN, _ = tube("ServiceNeutral", [P_(-0.69, 0.27, 2.0), P_(-0.69, 0.27, 2.6), P_(-0.62, 0.32, 3.3), P_(-0.55, 0.34, 4.6)], 0.035, M_NEUB, seg=16)
GNDW, _ = tube("GroundWireP", [P_(-0.69, 0.27, 0.50), P_(-0.69, 0.27, 0.25), P_(-0.60, 0.30, 0.04), P_(-0.45, 0.32, -0.5)], 0.014, M_GND, seg=10)
# white neutrals from the circuits down the left gutter into the bar
WHITE_P = []
for k in range(4):
    zt = 0.75 + 0.30 * k
    pts = [P_(-0.80, 0.20, 3.3), P_(-0.80, 0.20, zt + 0.25), P_(-0.76, 0.22, zt + 0.05), P_(-0.71, 0.23, zt)]
    o, sm = tube(f"WhiteWire{k}", pts, 0.011, M_WHT, seg=8); WHITE_P.append(sm)
# breakers: (col, row) -> object with its origin at the clip point; out wires to the side gutters
def breaker_obj(name, side, z0, z1, m_):
    x0, x1 = (-0.62, -0.04) if side < 0 else (0.04, 0.62)
    bm = rbox_bm(x0, x1, 0.02, 0.24, min(z0, z1) - 0.095, max(z0, z1) + 0.095, 0.012)
    hx = (x0 + x1) / 2
    add_box(bm, hx - 0.03, hx + 0.03, -0.02, 0.03, min(z0, z1) - 0.03, max(z0, z1) + 0.03)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(35))
    except Exception: pass
    o.location = (MX, 0, 0)                      # mesh built around x = 0, placed at the station
    return o
BRK, OUTW = [], []
SMALL_K, DBL_K = (-1, 2), (1, 4)
for side in (-1, 1):
    k = 0
    while k < 8:
        if (side, k) == DBL_K:
            o = breaker_obj("DoubleBreaker", side, ROWZ[k], ROWZ[k + 1], M_BRKD); BRK.append(((side, k), o)); k += 2; continue
        m_ = M_BRKS if (side, k) == SMALL_K else M_BRK
        o = breaker_obj(f"Breaker{'L' if side < 0 else 'R'}{k}", side, ROWZ[k], ROWZ[k], m_); BRK.append(((side, k), o)); k += 1
def bk_off(t, key_):
    """forward offset of a breaker: out at T_OUT, the hero ones back at their cue, the rest at T_BACK."""
    t_in = T_SMALL if key_ == SMALL_K else (T_DBL if key_ == DBL_K else T_BACK)
    t_go = (cue("small") if key_ == SMALL_K else (cue("double") if key_ == DBL_K else T_BACK - 0.6))
    if t < T_OUT: return 0.0
    if t < t_go: return -1.6 * ease((t - T_OUT) / 0.55)
    if t < t_in: return -1.6 * (1 - ease((t - t_go) / max(0.2, t_in - t_go)))
    return 0.0
for key_, o in BRK:
    bake_loc(o, lambda t, key_=key_: (MX, bk_off(t, key_), 0.06 * math.sin(min(1.0, max(0.0, (t - T_OUT) / 0.55)) * math.pi) if T_OUT < t < T_OUT + 0.55 else 0.0))
# out wires from each breaker's outer end to the gutter and up out of the tub (left column: leg of the finger)
for key_, o in BRK:
    side, k = key_
    zz = ROWZ[k] if key_ != DBL_K else (ROWZ[k] + ROWZ[k + 1]) / 2
    if key_ == SMALL_K: m_ = M_BLKA
    elif key_ == DBL_K: m_ = M_BLKB
    else: m_ = M_BLK
    pts = [P_(side * 0.60, 0.12, zz), P_(side * 0.70, 0.14, zz + 0.02), P_(side * 0.76, 0.16, zz + 0.18), P_(side * 0.76, 0.16, 3.25)]
    tw, sm = tube(f"Out{o.name}", pts, 0.012, m_, seg=8); OUTW.append((key_, tw, sm))
    if key_ == DBL_K:
        pts2 = [P_(side * 0.60, 0.12, zz - 0.05), P_(side * 0.72, 0.14, zz - 0.03), P_(side * 0.79, 0.16, zz + 0.15), P_(side * 0.79, 0.16, 3.25)]
        tw2, sm2 = tube("OutDoubleA", pts2, 0.012, M_BLKA, seg=8); OUTW.append(("dblA", tw2, sm2))
    windows(tw, [(0, T_OUT + 0.05), ((T_SMALL if key_ == SMALL_K else T_DBL if key_ == DBL_K else T_BACK) + 0.05, DUR)])
    if key_ == DBL_K: windows(tw2, [(0, T_OUT + 0.05), (T_DBL + 0.05, DUR)])
# glows (panel)
live_keys = [(0, 1.5), (cue("wires") - 0.05, 1.5), (cue("wires") + 0.25, 5.0), (cue("live") - 0.05, 5.0), (cue("live") + 0.2, 9.0), (cue("live") + 0.7, 5.0),
             (cue("heres"), 5.0), (T_ON - 0.3, 2.5), (T_ON + 0.2, 3.5), (DUR, 3.5)]
glow(B_SVCA, live_keys); glow(B_SVCB, live_keys); glow(B_LUG, live_keys)
glow(B_BUSA, [(0, 2.5), (T_OFF - 0.01, 2.5), (T_OFF + 0.12, 0.0), (T_ON - 0.01, 0.0), (T_ON + 0.25, 3.0), (cue("one3") - 0.05, 3.0), (cue("one3") + 0.15, 8.0),
              (cue("one3") + 0.7, 3.0), (T_SMALL - 0.01, 3.0), (T_SMALL + 0.1, 8.0), (T_SMALL + 0.6, 3.0), (T_DBL - 0.01, 3.0), (T_DBL + 0.1, 7.0), (T_DBL + 0.6, 3.0), (DUR, 3.0)])
glow(B_BUSB, [(0, 2.5), (T_OFF - 0.01, 2.5), (T_OFF + 0.12, 0.0), (T_ON - 0.01, 0.0), (T_ON + 0.25, 3.0), (cue("each2") - 0.05, 3.0), (cue("each2") + 0.15, 8.0),
              (cue("each2") + 0.7, 3.0), (T_DBL - 0.01, 3.0), (T_DBL + 0.1, 7.0), (T_DBL + 0.6, 3.0), (DUR, 3.0)])
glow(B_HANDLE, [(0, 0.0), (cue("main") - 0.3, 0.0), (cue("main") - 0.15, 4.0), (T_OFF + 0.4, 4.0), (T_OFF + 0.8, 0.0), (T_ON - 0.2, 0.0), (T_ON, 4.0), (T_ON + 0.8, 0.0), (DUR, 0.0)])
glow(B_BRKS, [(0, 0.0), (T_SMALL - 0.01, 0.0), (T_SMALL + 0.1, 2.5), (cue("a4") - 0.3, 2.5), (cue("a4"), 0.0), (DUR, 0.0)])
glow(B_BLKA, [(0, 0.0), (T_SMALL - 0.01, 0.0), (T_SMALL + 0.15, 5.0), (cue("current") - 0.2, 5.0), (cue("current"), 0.0), (DUR, 0.0)])
glow(B_BRKD, [(0, 0.0), (T_DBL - 0.01, 0.0), (T_DBL + 0.1, 2.0), (cue("the23") - 0.3, 2.0), (cue("the23"), 0.0), (DUR, 0.0)])
glow(B_BLKB, [(0, 0.0), (T_DBL - 0.01, 0.0), (T_DBL + 0.15, 5.0), (cue("current") - 0.2, 5.0), (cue("current"), 0.0), (DUR, 0.0)])
glow(B_NEUB, [(0, 0.0), (cue("current") - 0.01, 0.0), (cue("current") + 0.3, 1.0), (cue("neutral3") - 0.05, 1.0), (cue("neutral3") + 0.15, 4.0), (cue("ground") + 0.2, 1.0), (DUR, 1.0)])
glow(B_WHT, [(0, 0.0), (cue("current") - 0.01, 0.0), (cue("current") + 0.3, 3.0), (cue("ground"), 3.0), (cue("ground") + 0.3, 0.0), (DUR, 0.0)])
glow(B_GND, [(0, 0.0), (cue("ground") - 0.05, 0.0), (cue("ground") + 0.15, 5.0), (DUR, 5.0)])
# beads: hook (branch circuits alive, then dead at OFF), the small and double circuits, neutral return
HOOKW = [sm for key_, tw, sm in OUTW if key_ in ((-1, 0), (1, 1), (-1, 4), (1, 6))]
for j, sm in enumerate(HOOKW):
    beads(f"HookBead{j}", Path(sm), 5, 0.02, M_GOLDG if j % 2 == 0 else M_CYANG, [(0, T_OFF + 0.05)], speed=1.6)
SM_S = next(sm for key_, tw, sm in OUTW if key_ == SMALL_K)
beads("SmallBead", Path(SM_S), 6, 0.022, M_GOLDG, [(T_SMALL + 0.1, cue("a4"))], speed=1.5)
SM_D = next(sm for key_, tw, sm in OUTW if key_ == DBL_K); SM_DA = next(sm for key_, tw, sm in OUTW if key_ == "dblA")
beads("DblBeadB", Path(SM_D), 6, 0.022, M_CYANG, [(T_DBL + 0.1, cue("the23"))], speed=1.5)
beads("DblBeadA", Path(SM_DA), 6, 0.022, M_GOLDG, [(T_DBL + 0.1, cue("the23"))], speed=1.5)
for j, sm in enumerate(WHITE_P):
    beads(f"NeuBead{j}", Path(sm), 5, 0.018, M_WHTG, [(cue("current") + 0.2, cue("ground") + 0.2)], speed=1.4)
# lights (P)
area("PKey", P_(-2.5, -3.0, 4.0), 3.0, 450, (1.0, 0.95, 0.9), target=P_(0, 0.2, 1.6))
area("PFill", P_(3.0, -2.5, 1.2), 2.5, 160, (0.75, 0.85, 1.0), target=P_(0, 0.2, 1.4))
area("PTop", P_(0.0, -0.6, 5.0), 1.5, 120, (1.0, 1.0, 1.0), target=P_(0, 0.2, 2.4))

# ================= (H) the house lot: cut-away diorama at the origin, sunset =================
YC = -0.5                                         # soil cut plane (camera side)
box("Grass", -45, 45, YC, 70, -0.05, 0.0, M_GRASS)
TOPSOIL = box("Topsoil", -45, 45, YC, 70, -0.45, -0.05, M_TOPSOIL)
SOIL = box("Subsoil", -45, 45, YC, 70, -3.0, -0.45, M_SOIL)
PLINTH = box("Plinth", -45, 45, YC - 1.2, 70, -3.25, -3.0, M_PLINTH)
box("Road", -22.0, -17.0, YC, 70, 0.0, 0.02, M_ROAD)
PEB_FACE = box("PebbleFace", -12, 6, YC - 0.002, YC, -2.95, -0.5, M_SOIL)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.05)
for v in bm.verts: v.co.x *= 1.3; v.co.z *= 0.8
PEBBLE = mesh_obj("Pebble", bm, M_ROCK)
fx.scatter(PEB_FACE, PEBBLE, density=9.0, scale_min=0.4, scale_max=1.6, seed=5)
# far trees + neighbour houses (Geometry Nodes scatter)
BACKG = box("BackLot", -45, 45, 20, 70, 0.0, 0.01, M_GRASS)
bm = bmesh.new(); add_cyl(bm, 1.6, 4.5, "Z", (0, 0, 4.0), seg=10, r2=0.0); add_cyl(bm, 0.18, 2.0, "Z", (0, 0, 1.0), seg=8, mi=1)
TREE = mesh_obj("TreeInst", bm, [M_LEAF, M_WOOD])
fx.scatter(BACKG, TREE, density=0.02, scale_min=0.7, scale_max=1.4, seed=11)
HOUSEB = box("NeighbourLot", -45, 45, 28, 50, 0.0, 0.01, M_GRASS)
bm = bmesh.new(); add_box(bm, -4, 4, -3.5, 3.5, 0, 3.0, mi=0)
v = [bm.verts.new(p) for p in ((-4.3, -3.9, 3.0), (4.3, -3.9, 3.0), (4.3, 3.9, 3.0), (-4.3, 3.9, 3.0), (-4.3, 0, 4.6), (4.3, 0, 4.6))]
for f in ((v[0], v[1], v[5], v[4]), (v[2], v[3], v[4], v[5]), (v[0], v[4], v[3]), (v[1], v[2], v[5])): bm.faces.new(f).material_index = 1
HINST = mesh_obj("HouseInst", bm, [M_SIDING, M_SHINGLE])
fx.scatter(HOUSEB, HINST, density=0.006, scale_min=0.8, scale_max=1.1, seed=4)
# ---------- utility pole, primary line along the road, the transformer can ----------
PX, PY = -14.0, 3.0
POLE = cyl("Pole", 0.15, 11.6, "Z", (PX, PY, 3.9), M_WOOD, seg=14)
box("Crossarm", PX - 0.05, PX + 0.05, PY - 0.9, PY + 0.9, 9.0, 9.12, M_WOOD)
for yy in (-0.8, 0.8): cyl(f"PinIns{yy}", 0.05, 0.22, "Z", (PX, PY + yy, 9.23), M_PORC, seg=10)
cyl("TopIns", 0.05, 0.22, "Z", (PX, PY, 9.78), M_PORC, seg=10)
bm = bmesh.new()
for pts in ([(PX, YC, 9.9), (PX, PY, 9.9), (PX, 38.0, 9.9), (PX, 70.0, 9.9)],):
    for a, b in zip(pts, pts[1:]): add_poly(bm, sag_pts(a, b, 0.35 * (b[1] - a[1]) / 35.0, n=10), 0.018, 6)
PRIM = mesh_obj("PrimaryWire", bm, M_PWIRE)
bm = bmesh.new()
for yy in (-0.8, 0.8):
    pts = [(PX, YC, 9.35), (PX, PY + yy, 9.35), (PX, 38.0 + yy, 9.35), (PX, 70, 9.35)]
    for a, b in zip(pts, pts[1:]): add_poly(bm, sag_pts(a, b, 0.3 * abs(b[1] - a[1]) / 35.0, n=10), 0.014, 6)
mesh_obj("OtherLines", bm, M_CONDUIT)
cyl("Pole2", 0.15, 11.6, "Z", (PX, 38.0, 3.9), M_WOOD, seg=14)
box("Crossarm2", PX - 0.05, PX + 0.05, 38.0 - 0.9, 38.0 + 0.9, 9.0, 9.12, M_WOOD)
CANC = Vector((PX + 0.45, PY, 7.3)); CAN_R, CAN_H = 0.28, 0.78
CAN_FULL = cyl("PoleCan", CAN_R, CAN_H, "Z", tuple(CANC), M_CAN, seg=40)
bm = bmesh.new(); add_cyl(bm, CAN_R, CAN_H, "Z", (0, 0, 0), seg=40)
bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=True)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
CAN_HALF = mesh_obj("PoleCanHalf", bm, M_CAN); CAN_HALF.location = CANC
solidify(CAN_HALF, 0.012)
cyl("CanLid", CAN_R + 0.025, 0.05, "Z", tuple(CANC + Vector((0, 0, CAN_H / 2 + 0.025))), M_CAN, seg=40)
box("CanBracket", PX + 0.10, PX + 0.20, PY - 0.12, PY + 0.12, 7.0, 7.6, M_CONDUIT)
cyl("CanBushing", 0.05, 0.28, "Z", tuple(CANC + Vector((0, 0, CAN_H / 2 + 0.18))), M_PORC, seg=12)
TAPW = poly_obj("PrimaryTap", [CANC + Vector((0, 0, CAN_H / 2 + 0.3)), CANC + Vector((0.05, 0, CAN_H / 2 + 1.3)), Vector((PX, PY, 9.9))], 0.012, M_PWIRE)
cz = CANC.z
CAN_CORE = box("CanCore", CANC.x - 0.17, CANC.x + 0.17, PY + 0.0, PY + 0.10, cz - 0.30, cz + 0.30, M_IRON)
def ring_stack(name, cx, cy, z0, z1, n, rmaj, rmin, m_):
    bm = bmesh.new()
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.5) / n
        pts = [(cx + rmaj * math.cos(2 * math.pi * j / 24), cy + 0.05 + rmaj * 0.55 * math.sin(2 * math.pi * j / 24), z) for j in range(25)]
        add_poly(bm, pts, rmin, 6)
    return mesh_obj(name, bm, m_)
CAN_PRI = ring_stack("CanPrimaryCoil", CANC.x, PY, cz + 0.06, cz + 0.30, 14, 0.20, 0.007, M_PRI)
CAN_SA = ring_stack("CanSecA", CANC.x, PY, cz - 0.10, cz + 0.02, 3, 0.21, 0.018, M_SECA)
CAN_SB = ring_stack("CanSecB", CANC.x, PY, cz - 0.28, cz - 0.16, 3, 0.21, 0.018, M_SECB)
TAP_PATH = [(CANC.x + 0.21, PY + 0.05, cz - 0.13), (CANC.x + 0.27, PY + 0.02, cz - 0.13), (CANC.x + 0.34, PY - 0.06, cz - 0.13)]
CAN_TAP = poly_obj("CenterTapLead", TAP_PATH, 0.012, M_TAP)
bake_scale(CAN_TAP, lambda t: (1.0, 1.0, 1.0) if t > cue("tapped") + 0.2 else (pop(t, cue("tapped"), 0.2),) * 3)
CAN_IN = [CAN_CORE, CAN_PRI, CAN_SA, CAN_SB, CAN_TAP]
T_CAN0, T_CAN1 = cue("on") + 0.4, cue("so")
for o in CAN_IN: windows(o, [(T_CAN0, T_CAN1)])
windows(CAN_FULL, [(0, T_CAN0), (T_CAN1, DUR)]); windows(CAN_HALF, [(T_CAN0, T_CAN1)])
glow(B_PRI, [(0, 0.0), (cue("transformer") - 0.01, 0.0), (cue("transformer") + 0.3, 4.0), (cue("volts") + 0.4, 4.0), (cue("volts") + 0.9, 1.0), (DUR, 1.0)])
glow(B_PWIRE, [(0, 0.0), (cue("street") - 0.2, 0.0), (cue("street"), 1.5), (cue("volts") + 0.6, 1.5), (cue("volts") + 1.0, 0.0), (DUR, 0.0)])
glow(B_SECA, [(0, 0.0), (cue("two") - 0.01, 0.0), (cue("two") + 0.25, 5.0), (cue("middle") - 0.2, 5.0), (cue("middle") + 0.1, 2.5), (DUR, 2.5)])
glow(B_SECB, [(0, 0.0), (cue("two") - 0.01, 0.0), (cue("two") + 0.25, 5.0), (cue("middle") - 0.2, 5.0), (cue("middle") + 0.1, 2.5), (DUR, 2.5)])
glow(B_TAP, [(0, 0.0), (cue("tapped") - 0.01, 0.0), (cue("tapped") + 0.2, 4.0), (cue("neutral") - 0.05, 4.0), (cue("neutral") + 0.15, 8.0), (cue("neutral") + 0.8, 4.0), (DUR, 4.0)])
# ---------- the house (x -5..5, y 0..9), front wall faces the camera (-y), living-room cutaway x 0.4..4.6 ----------
HX0, HX1, HY0, HY1, HZ = -5.0, 5.0, 0.0, 9.0, 3.0
CUT = (0.4, 4.6, 0.15, 2.8)
bm = bmesh.new()
add_box(bm, HX0, CUT[0], HY0, HY0 + 0.2, 0, HZ); add_box(bm, CUT[1], HX1, HY0, HY0 + 0.2, 0, HZ)
add_box(bm, CUT[0], CUT[1], HY0, HY0 + 0.2, 0, CUT[2]); add_box(bm, CUT[0], CUT[1], HY0, HY0 + 0.2, CUT[3], HZ)
add_box(bm, HX0, HX0 + 0.2, HY0, HY1, 0, HZ); add_box(bm, HX1 - 0.2, HX1, HY0, HY1, 0, HZ); add_box(bm, HX0, HX1, HY1 - 0.2, HY1, 0, HZ)
WALLS = mesh_obj("HouseWalls", bm, M_SIDING)
bm = bmesh.new()                                   # cut edge: studs + plates visible in the hole
for x in [CUT[0] + 0.02 + 0.406 * i for i in range(11)]:
    if x < CUT[1] - 0.02: add_box(bm, x - 0.02, x + 0.02, HY0 + 0.01, HY0 + 0.19, CUT[2], CUT[3])
add_box(bm, CUT[0], CUT[1], HY0 + 0.01, HY0 + 0.19, CUT[3] - 0.04, CUT[3]); add_box(bm, CUT[0], CUT[1], HY0 + 0.01, HY0 + 0.19, CUT[2], CUT[2] + 0.04)
STUDS = mesh_obj("CutStuds", bm, M_STUD)
box("Foundation", HX0 - 0.05, HX1 + 0.05, HY0 - 0.05, HY1 + 0.05, -0.6, 0.02, M_PLINTH)
box("Floor", HX0 + 0.2, HX1 - 0.2, HY0 + 0.2, HY1 - 0.2, 0.0, 0.12, M_FLOORW)
box("Ceiling", HX0 + 0.2, HX1 - 0.2, HY0 + 0.2, HY1 - 0.2, HZ - 0.06, HZ, M_PAINT)
bm = bmesh.new()                                  # interior paint layers + partition between the utility room and the living room
add_box(bm, HX0 + 0.2, HX1 - 0.2, HY1 - 0.21, HY1 - 0.2, 0.12, HZ)
add_box(bm, HX0 + 0.2, CUT[0], HY0 + 0.2, HY0 + 0.21, 0.12, HZ); add_box(bm, CUT[1], HX1 - 0.2, HY0 + 0.2, HY0 + 0.21, 0.12, HZ)
add_box(bm, HX0 + 0.2, HX0 + 0.21, HY0 + 0.2, HY1 - 0.2, 0.12, HZ); add_box(bm, HX1 - 0.21, HX1 - 0.2, HY0 + 0.2, HY1 - 0.2, 0.12, HZ)
add_box(bm, 0.18, 0.30, HY0 + 0.2, HY1 - 0.2, 0.12, HZ)
mesh_obj("InteriorPaint", bm, M_PAINT)
bm = bmesh.new()
v = [bm.verts.new(p) for p in ((HX0 - 0.4, HY0 - 0.45, HZ), (HX1 + 0.4, HY0 - 0.45, HZ), (HX1 + 0.4, HY1 + 0.45, HZ), (HX0 - 0.4, HY1 + 0.45, HZ),
                               (HX0 - 0.4, (HY0 + HY1) / 2, HZ + 2.0), (HX1 + 0.4, (HY0 + HY1) / 2, HZ + 2.0))]
for f in ((v[0], v[1], v[5], v[4]), (v[2], v[3], v[4], v[5]), (v[0], v[4], v[3]), (v[1], v[2], v[5])): bm.faces.new(f)
bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.12)
ROOF = mesh_obj("Roof", bm, M_SHINGLE)
box("Fascia", HX0 - 0.4, HX1 + 0.4, HY0 - 0.47, HY0 - 0.43, HZ - 0.18, HZ + 0.02, M_TRIM)
box("FrontDoor", -1.4, -0.5, HY0 - 0.02, HY0, 0.12, 2.2, M_TRIM)
WIN1 = box("FrontWindow", -4.5, -3.9, HY0 - 0.015, HY0, 1.2, 2.2, M_WIN)
# living room inside the cutaway: sofa, floor lamp (light), TV glow
box("Sofa", 1.2, 3.4, 5.6, 6.5, 0.12, 0.6, M_SOFA); box("SofaBack", 1.2, 3.4, 6.3, 6.6, 0.12, 1.0, M_SOFA)
cyl("LampPole", 0.02, 1.4, "Z", (3.9, 5.8, 0.82), M_CONDUIT, seg=8)
SHADE = cyl("LampShade", 0.22, 0.32, "Z", (3.9, 5.8, 1.62), M_SHADE, seg=24)
box("TVStand", 1.5, 3.1, 1.6, 1.9, 0.12, 0.6, M_STUD)
TV = box("TV", 1.6, 3.0, 1.70, 1.76, 0.65, 1.45, M_TV)
LAMP_O, LAMP_D = point("LampLight", (3.9, 5.6, 1.55), 120, (1.0, 0.78, 0.5), radius=0.25)
ROOM_O, ROOM_D = area("RoomFill", (2.5, 4.0, 2.85), 3.0, 90, (1.0, 0.88, 0.75), target=(2.5, 4.0, 0.0))
UTIL_O, UTIL_D = area("UtilityLight", (-2.6, 3.0, 2.85), 2.5, 160, (1.0, 0.95, 0.88), target=(-2.6, 3.0, 0.0))
dark = lambda on: [(0, on), (T_DARK - 0.01, on), (T_DARK + 0.12, 0.0), (T_LIGHT - 0.01, 0.0), (T_LIGHT + 0.15, on), (DUR, on)]
light_keys(LAMP_D, dark(120)); light_keys(ROOM_D, dark(90)); light_keys(UTIL_D, dark(160))
glow(B_SHADE, dark(3.0)); glow(B_TV, dark(2.5)); glow(B_WIN, dark(2.0))
# ---------- the mast, weatherhead, drop hook, meter (x = -3.2 on the front wall) ----------
MXH, MYH = -3.2, -0.15
cyl("Mast", 0.032, 2.45, "Z", (MXH, MYH, 1.85 + 2.45 / 2), M_CONDUIT, seg=16)
WH = Vector((MXH, MYH, 4.30))
cyl("WeatherheadBody", 0.055, 0.10, "Z", tuple(WH), M_CONDUIT, seg=20)
bm = bmesh.new(); add_cyl(bm, 0.085, 0.07, "Z", (0, 0, 0), seg=24, r2=0.02); WHC = mesh_obj("WeatherheadCap", bm, M_CONDUIT)
WHC.location = WH + Vector((0, -0.02, 0.08)); WHC.rotation_euler = (math.radians(-20), 0, 0)
HOOK = Vector((MXH - 0.10, MYH - 0.02, 3.95))
box("DropBracket", MXH - 0.11, MXH - 0.02, MYH - 0.03, MYH + 0.0, 3.93, 3.97, M_CONDUIT)
cyl("DropIns", 0.025, 0.06, "X", tuple(HOOK + Vector((-0.02, 0, 0))), M_PORC, seg=10)
BASE = rbox("MeterBase", MXH - 0.22, MXH + 0.22, -0.22, 0.0, 1.05, 1.85, 0.02, M_MBASE)
MCEN = Vector((MXH, -0.30, 1.45))
cyl("MeterRing", 0.17, 0.03, "Y", tuple(MCEN + Vector((0, 0.07, 0))), M_CONDUIT, seg=40)
cyl("MeterBody", 0.15, 0.10, "Y", tuple(MCEN + Vector((0, 0.02, 0))), M_METER, seg=40)
GLASS = cyl("MeterGlass", 0.16, 0.16, "Y", tuple(MCEN + Vector((0, -0.02, 0))), M_GLASS, seg=48)
LCD = box("MeterLCD", MXH - 0.08, MXH + 0.08, MCEN.y - 0.035, MCEN.y - 0.03, 1.47, 1.53, M_LCD)
SEGS = []
for i in range(8):
    sg = box(f"MeterSeg{i}", MXH - 0.07 + 0.0185 * i, MXH - 0.07 + 0.0185 * i + 0.013, MCEN.y - 0.038, MCEN.y - 0.035, 1.48, 1.52, M_SEG)
    t_on = cue("counts") + 0.17 * i
    windows(sg, [(t_on, DUR)])
    SEGS.append(sg)
glow(B_MBASE, [(0, 0.0), (cue("heres") - 0.01, 0.0), (cue("heres") + 0.3, 0.6), (cue("on") - 0.3, 0.6), (cue("on") - 0.1, 0.0),
               (cue("so3") - 0.01, 0.0), (cue("so3") + 0.3, 0.6), (DUR, 0.6)])
# ---------- triplex service drop: two insulated hots twisted around one bare neutral messenger ----------
S0 = CANC + Vector((0.30, -0.05, -0.12))
DROP_C = sag_pts(S0, HOOK, 0.32, n=160)
NEUT = poly_obj("DropNeutral", DROP_C, 0.010, M_NEU, seg=8)
def helix(pts, r, pitch, ph):
    out, s = [], 0.0
    for i, p in enumerate(pts):
        if i: s += (pts[i] - pts[i - 1]).length
        t_ = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        a = Vector((0, 0, 1)); n1 = (a - t_ * a.dot(t_)).normalized(); n2 = t_.cross(n1)
        ang = 2 * math.pi * s / pitch + ph
        out.append(p + r * (math.cos(ang) * n1 + math.sin(ang) * n2))
    return out
DROP_PTS = sag_pts(S0, HOOK, 0.32, n=600)
HA_PTS, HB_PTS = helix(DROP_PTS, 0.021, 0.45, 0.0), helix(DROP_PTS, 0.021, 0.45, math.pi)
HOTA = poly_obj("DropHotA", HA_PTS, 0.012, M_HOTA, seg=8); HOTB = poly_obj("DropHotB", HB_PTS, 0.012, M_HOTB, seg=8)
# drip loop: the three wires part at the hook, sag below it and rise into the weatherhead
LOOP = []
for k, (m_, dx) in enumerate(((M_HOTA, -0.035), (M_NEU, 0.0), (M_HOTB, 0.035))):
    pts = chaikin([HOOK + Vector((0, 0, 0)), HOOK + Vector((0.03 + dx, -0.03, -0.22)), Vector((MXH - 0.02 + dx, MYH - 0.05, 3.62)),
                   Vector((MXH + 0.03 + dx, MYH - 0.04, 3.75)), WH + Vector((dx * 0.6, -0.01, -0.12)), WH + Vector((dx * 0.6, 0, -0.02))], 3)
    LOOP.append(poly_obj(f"DripLoop{k}", pts, 0.012 if k != 1 else 0.010, m_, seg=8)); LOOP.append(pts)
LOOP_A = LOOP[1]
# glows on the drop
glow(B_HOTA, [(0, 0.0), (cue("heres") - 0.01, 0.0), (cue("heres") + 0.3, 2.5), (cue("on") - 0.3, 2.5), (cue("on"), 0.0),
              (cue("two2") - 0.01, 0.0), (cue("two2") + 0.2, 4.0), (cue("that2"), 4.0), (cue("that2") + 0.3, 1.0), (cue("down2"), 1.0), (cue("down2") + 0.5, 0.0),
              (cue("so3") - 0.01, 0.0), (cue("so3") + 0.3, 2.5), (DUR, 2.5)])
glow(B_HOTB, [(0, 0.0), (cue("heres") - 0.01, 0.0), (cue("heres") + 0.3, 2.5), (cue("on") - 0.3, 2.5), (cue("on"), 0.0),
              (cue("two2") - 0.01, 0.0), (cue("two2") + 0.2, 4.0), (cue("that2"), 4.0), (cue("that2") + 0.3, 1.0), (cue("down2"), 1.0), (cue("down2") + 0.5, 0.0),
              (cue("so3") - 0.01, 0.0), (cue("so3") + 0.3, 2.5), (DUR, 2.5)])
glow(B_NEU, [(0, 0.0), (cue("bare") - 0.05, 0.0), (cue("bare") + 0.15, 5.0), (cue("bare") + 0.9, 1.5), (cue("bare2") - 0.05, 1.5), (cue("bare2") + 0.15, 6.0),
             (cue("drop") + 0.4, 6.0), (cue("drop") + 0.8, 0.0), (DUR, 0.0)])
# beads along the drop (A gold, B cyan), the primary into the can, down the mast into the meter
DA, DB = Path(HA_PTS + LOOP[1]), Path(HB_PTS + LOOP[5])
W_DROP = [(cue("heres") + 0.05, cue("on")), (cue("two2"), cue("that2") + 0.3), (cue("so3"), cue("do"))]
beads("DropBeadA", DA, 14, 0.022, M_GOLDG, W_DROP, speed=1.8)
beads("DropBeadB", DB, 14, 0.022, M_CYANG, W_DROP, speed=1.8)
PRIM_PATH = Path([(PX, YC + 0.5, 9.9), (PX, PY, 9.9), tuple(CANC + Vector((0.05, 0, CAN_H / 2 + 1.3))), tuple(CANC + Vector((0, 0, CAN_H / 2 + 0.3)))])
beads("PrimBead", PRIM_PATH, 10, 0.03, M_CYANG, [(cue("on") - 0.2, cue("its"))], speed=2.2)
MAST_PATH = Path([tuple(WH), (MXH, MYH, 1.85), (MXH, -0.1, 1.6), tuple(MCEN)])
beads("MastBeadA", MAST_PATH, 6, 0.024, M_GOLDG, [(cue("down2"), cue("counts") + 0.2), (cue("so3"), cue("do"))], speed=1.3)
beads("MastBeadB", Path([tuple(WH + Vector((0.01, 0, 0)))] + MAST_PATH.p[1:]), 6, 0.024, M_CYANG, [(cue("down2") + 0.3, cue("counts") + 0.2), (cue("so3") + 0.2, cue("do"))], speed=1.3)
# weight arrows: the messenger takes the pull at both ends
M_ARW, B_ARW = emit_mat("WeightArrow", NEUC, 0.0)
glow(B_ARW, [(0, 0.0), (cue("weight") - 0.05, 0.0), (cue("weight") + 0.2, 5.0), (cue("drop") + 0.6, 5.0), (cue("drop") + 0.9, 0.0), (DUR, 0.0)])
ARWS = []
for j, u in enumerate((0.25, 0.5, 0.75)):
    p = DROP_PTS[int(u * (len(DROP_PTS) - 1))]
    bm = bmesh.new(); add_arrow(bm, (0, 0), (0, -1), 0.45, 0.16)
    o = mesh_obj(f"WeightArrow{j}", bm, M_ARW); o.location = p + Vector((0, -0.05, -0.08))
    bake_scale(o, lambda t, j=j: (pop(t, cue("weight") + 0.12 * j, 0.25),) * 3); windows(o, [(cue("weight"), cue("drop") + 0.9)]); ARWS.append(o)
# rain on the weatherhead + drops that run down the drip loop and fall off
RAIN_E = box("RainEmitter", MXH - 1.4, MXH + 1.0, MYH - 1.4, MYH + 0.6, 5.6, 5.61, M_WATER)
pm = fx.particles(RAIN_E, "rain", F(cue("at") - 0.8), F(cue("pipe") + 0.6), count=900)
particle_mat(pm, M_WATER, 0.006, -1.5, 22, 1.0); EMITTERS.append(RAIN_E); windows(RAIN_E, [(cue("at") - 0.8, cue("down2") + 0.3)])
DRIP_P = Path(LOOP_A[:len(LOOP_A) // 2 + 2])
me = sphere_mesh("DripDrop", 0.016); me.materials.append(M_WATER)
for j in range(6):
    o = obj_from(f"DripDrop{j}", me)
    t0 = cue("sag") + 0.55 * j
    def fn(t, t0=t0):
        ph = (t - t0) % 3.3
        if ph < 0.9: return tuple(DRIP_P.at(DRIP_P.L * ease(ph / 0.9) * 0.98))
        p = DRIP_P.at(DRIP_P.L * 0.98); dt = ph - 0.9
        return (p.x, p.y, p.z - 4.9 * dt * dt)
    bake_loc(o, fn); bake_scale(o, lambda t, t0=t0: (1.0, 1.0, 1.0 + 0.6 * lin(((t - t0) % 3.3 - 0.9) / 0.3)))
    windows(o, [(t0, cue("down2"))])
# ---------- ground wire + 8 ft ground rod (oversized radius), driven in at "driven" ----------
RX = -3.05
GW, _ = tube("GroundWireH", [(MXH + 0.12, -0.12, 1.05), (MXH + 0.16, -0.16, 0.6), (RX, -0.40, 0.25), (RX, YC + 0.02, 0.12)], 0.010, M_GND, seg=8)
windows(GW, [(cue("ground"), DUR)])
ROD_L = 2.44
bm = bmesh.new(); add_cyl(bm, 0.022, ROD_L, "Z", (0, 0, -ROD_L / 2), seg=16)
bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.0, radius2=0.022, depth=0.06,
                      matrix=Matrix.Translation((0, 0, -ROD_L - 0.03)))
ROD = mesh_obj("GroundRod", bm, M_ROD)
z_rod = lambda t: (ROD_L + 0.1) if t < T_ROD0 else (ROD_L + 0.1) + (0.10 - (ROD_L + 0.1)) * ease((t - T_ROD0) / (T_ROD1 - T_ROD0)) if t < T_ROD1 else 0.10
bake_loc(ROD, lambda t: (RX, YC, z_rod(t)))
windows(ROD, [(cue("rod") - 0.15, DUR)])
bake_scale(ROD, lambda t: (1.0, 1.0, 1.0) if t > cue("rod") + 0.2 else (1.0, 1.0, max(0.001, ease((t - cue("rod") + 0.15) / 0.35))))
glow(B_ROD, [(0, 0.0), (cue("rod") - 0.01, 0.0), (cue("rod") + 0.2, 1.2), (cue("eight") - 0.05, 1.2), (cue("eight") + 0.15, 4.0), (DUR, 2.0)])
# dirt kicked up where the rod goes in + clods breaking off the cut face (rigid body, switch from animated to dynamic)
DUST_E = box("DustEmitter", RX - 0.08, RX + 0.08, YC, YC + 0.12, 0.0, 0.02, M_SOIL)
pmd = fx.particles(DUST_E, "dust", F(T_ROD0), F(T_ROD1), count=220)
particle_mat(pmd, M_TOPSOIL, 0.012, 0.9, 30, 0.8); EMITTERS.append(DUST_E)
CLODS = []
for j in range(9):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.03, 0.06))
    for v in bm.verts: v.co *= random.uniform(0.8, 1.2)
    o = mesh_obj(f"Clod{j}", bm, M_TOPSOIL)
    o.location = (RX + random.uniform(-0.22, 0.22), YC - 0.02, random.uniform(-0.35, -0.08)); CLODS.append(o)
T_CLOD = T_ROD0 + 0.25
fx.rigid(CLODS, passive=[PLINTH], mass=0.3, friction=0.6, bounce=0.2)
for j, o in enumerate(CLODS):
    try:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=1)
        o.rigid_body.keyframe_insert("kinematic", frame=F(T_CLOD + 0.08 * j) - 1)
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(T_CLOD + 0.08 * j))
    except Exception as e: print("[fx] clod kinematic key failed", e)
# ---------- (I) inside: the panel on the front wall (interior face y = 0.21), door open ----------
IPX, IPZ = -3.2, 1.45
ITUB = open_box("IPanelTub", IPX - 0.30, IPX + 0.30, 0.21, 0.33, IPZ - 0.45, IPZ + 0.45, 0.012, M_TUB, open_=("back",))
box("IPanelDeadFront", IPX - 0.29, IPX + 0.29, 0.325, 0.33, IPZ - 0.44, IPZ + 0.44, M_TUB)
IMAIN = box("IMainBreaker", IPX - 0.09, IPX + 0.09, 0.33, 0.36, IPZ + 0.25, IPZ + 0.38, M_MAIN)
bm = bmesh.new()
for k in range(8):
    z = IPZ + 0.17 - 0.075 * k
    for sgn in (-1, 1): add_box(bm, IPX + sgn * 0.01, IPX + sgn * 0.12, 0.33, 0.35, z - 0.03, z + 0.03)
mesh_obj("IBreakers", bm, M_BRK)
IDPIV = empty("IDoorPivot", (IPX - 0.31, 0.34, IPZ))
bm = bmesh.new(); add_box(bm, 0.0, 0.62, 0.0, 0.015, -0.46, 0.46)
IDOOR = mesh_obj("IPanelDoor", bm, M_TUB, parent=IDPIV); IDPIV.rotation_euler = (0, 0, math.radians(110))
glow(B_MAIN, [(0, 0.0), (cue("main2") - 0.05, 0.0), (cue("main2") + 0.15, 1.6), (cue("main2") + 0.9, 0.0),
              (cue("main4") - 0.05, 0.0), (cue("main4") + 0.15, 2.5), (DUR, 2.5)])

# ================= world + lights (H) =================
fx.hdri("sunset", strength=1.0, rotation_deg=200.0, show_background=True)
SUN_D = bpy.data.lights.new("Sun", "SUN"); SUN_D.energy = 3.0; SUN_D.color = (1.0, 0.78, 0.55); SUN_D.angle = math.radians(3)
SUN = bpy.data.objects.new("Sun", SUN_D); scene.collection.objects.link(SUN); SUN.rotation_euler = (math.radians(68), 0, math.radians(-35))
area("CanFill", (PX + 0.9, PY - 1.6, 7.6), 0.8, 25, (0.85, 0.9, 1.0), target=tuple(CANC))
area("MeterFill", (MXH + 0.9, -1.6, 2.2), 1.0, 30, (1.0, 0.92, 0.85), target=tuple(MCEN))
area("SoilFill", (RX + 0.6, YC - 2.5, 0.6), 2.0, 60, (1.0, 0.9, 0.8), target=(RX, YC, -0.8))
fx.glare(threshold=1.0, strength=0.35, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.02; cam_d.clip_end = 600
DM = DROP_PTS[len(DROP_PTS) // 2]
SHOTS = [
    (0.0, P_(0.55, -1.75, 2.75), P_(0.0, 0.2, 2.45), 35),                              # hook: main breaker flips OFF, service wires stay live
    (cue("your2") - 0.01, P_(0.30, -1.30, 2.60), P_(0.0, 0.2, 2.42), 35),
    (cue("your2"), P_(0.95, -3.9, 2.1), P_(0.0, 0.2, 1.75), 35, "cut"),               # only cuts what comes after it
    (cue("heres") - 0.01, P_(0.75, -3.6, 2.2), P_(0.0, 0.2, 1.8), 35),
    (cue("heres"), (1.5, -10.0, 5.0), (-8.5, 1.5, 4.0), 24, "cut"),             # here's the path: pole -> drop -> meter (wide)
    (cue("heres") + 0.45, (0.8, -9.4, 5.2), (-8.5, 1.5, 4.1), 24),
    (cue("on") - 0.2, (-11.6, -3.4, 7.0), (PX + 0.4, PY, 7.6), 35),                    # the path: fly to the pole
    (cue("on"), (-12.3, -1.2, 7.7), tuple(CANC + Vector((0, 0, 0.35))), 35, "cut"),   # on the pole: the can, cut open
    (cue("its") - 0.01, (-12.8, 0.6, 7.6), tuple(CANC + Vector((0, 0, 0.1))), 40),
    (cue("its"), (CANC.x + 0.35, PY - 1.25, cz + 0.05), (CANC.x, PY + 0.05, cz - 0.04), 45, "cut"),   # center tap = neutral
    (cue("so") - 0.01, (CANC.x + 0.30, PY - 1.05, cz + 0.02), (CANC.x + 0.05, PY + 0.05, cz - 0.08), 45),
    (cue("so"), DM + Vector((-0.9, -0.9, -0.25)), DM + Vector((0.2, 0.0, 0.12)), 50, "cut"),      # three wires, twisted
    (cue("that2") - 0.01, DM + Vector((-0.2, -0.75, -0.2)), DM + Vector((0.6, 0.1, 0.1)), 50),
    (cue("that2"), (-8.2, -7.6, 4.6), (-8.4, 1.5, 5.4), 40, "cut"),                   # the bare neutral carries the weight
    (cue("at") - 0.01, (-7.8, -7.0, 4.6), (-8.2, 1.5, 5.3), 40),
    (cue("at"), (-2.35, -1.75, 4.15), (MXH - 0.05, MYH, 3.95), 35, "cut"),            # drip loop + weatherhead in the rain
    (cue("down2") - 0.01, (-2.45, -1.6, 4.05), (MXH - 0.05, MYH, 3.92), 35),
    (cue("meter") - 0.1, (-2.55, -1.45, 1.75), (MXH, -0.2, 1.5), 38),                 # down the pipe to the meter
    (cue("counts"), (-2.98, -0.98, 1.50), (MXH, -0.3, 1.47), 42),
    (cue("then") - 0.01, (-3.02, -0.90, 1.49), (MXH, -0.3, 1.47), 42),
    (cue("then"), (-2.4, 3.9, 1.65), (IPX, 0.25, 1.4), 32, "cut"),                     # inside: into the panel
    (cue("through") - 0.01, (-2.95, 1.55, 1.5), (IPX, 0.25, 1.45), 32),
    (cue("through"), P_(0.45, -1.55, 2.55), P_(0.0, 0.2, 2.42), 35, "cut"),            # through the main breaker (flips ON)
    (cue("behind") - 0.01, P_(0.30, -1.35, 2.5), P_(0.0, 0.2, 2.4), 35),
    (cue("behind"), P_(0.7, -3.4, 1.55), P_(0.0, 0.25, 1.35), 35, "cut"),             # breakers fly out: two bus bars
    (cue("a3") - 0.01, P_(0.45, -3.0, 1.5), P_(0.0, 0.25, 1.35), 35),
    (cue("a3"), P_(-0.75, -2.0, 1.85), P_(-0.28, 0.2, ROWZ[2]), 35, "cut"),           # a small breaker grabs one bar
    (cue("a4") - 0.01, P_(-0.6, -1.8, 1.8), P_(-0.25, 0.2, ROWZ[2]), 35),
    (cue("a4"), P_(0.80, -2.0, 1.15), P_(0.28, 0.2, (ROWZ[4] + ROWZ[5]) / 2), 35, "cut"),   # a double grabs both
    (cue("the23") - 0.01, P_(0.62, -1.8, 1.1), P_(0.26, 0.2, (ROWZ[4] + ROWZ[5]) / 2), 35),
    (cue("the23"), P_(-1.05, -2.3, 1.5), P_(-0.62, 0.25, 1.05), 35, "cut"),           # neutral bar + ground wire
    (cue("ground") - 0.01, P_(-0.95, -2.0, 1.0), P_(-0.62, 0.25, 0.7), 35),
    (cue("ground"), (RX + 0.55, YC - 3.4, 0.15), (RX, YC, -0.55), 28, "cut"),          # ground wire + rod into the dirt
    (cue("so3") - 0.01, (RX + 0.45, YC - 3.0, 0.0), (RX, YC, -0.7), 28),
    (cue("so3"), (-3.5, -13.8, 3.3), (-4.6, 2.0, 3.2), 24, "cut"),                     # main off: house dark, line side still live
    (cue("do") - 0.01, (-3.8, -12.2, 3.3), (-4.8, 2.0, 3.2), 24),
    (cue("do"), (-2.95, 1.35, 1.5), (IPX, 0.25, 1.45), 32, "cut"),                     # CTA: where is your main breaker? pull back
    (DUR, (-2.3, 4.6, 1.7), (IPX, 0.25, 1.4), 32),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(4.0, min(16.0, 2.2 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
else: fx.bake_rigid(max(1, F(T_CLOD) - 3), min(FRAMES, F(T_CLOD + 3.0)))
print("[fx] fluid not used: the only liquid is rain on the weatherhead (particles + drops baked along the drip loop), see run-log")

# ================= export =================
AP = {"main": P_(0.0, 0.05, 2.45), "service": P_(0.18, 0.17, 2.80), "busA": P_(-0.12, 0.30, 1.0), "busB": P_(0.12, 0.30, 1.2),
      "small": P_(-0.40, 0.02, ROWZ[2]), "double": P_(0.40, 0.02, (ROWZ[4] + ROWZ[5]) / 2), "neutralbar": P_(-0.69, 0.25, 1.4), "groundP": P_(-0.6, 0.3, 0.1),
      "pole": (PX, PY, 9.0), "can": tuple(CANC + Vector((0.0, -0.28, 0.2))), "primary": tuple(CANC + Vector((0.0, 0.05, 0.22))),
      "secA": tuple(CANC + Vector((-0.21, 0.05, -0.04))), "secB": tuple(CANC + Vector((-0.21, 0.05, -0.22))), "tap": TAP_PATH[0], "tapmid": tuple(CANC + Vector((-0.21, 0.05, -0.13))),
      "hotA": tuple(HA_PTS[300]), "hotB": tuple(HB_PTS[330]), "neutral": tuple(DROP_PTS[315]), "drop": tuple(DROP_PTS[200]),
      "driploop": (MXH - 0.02, MYH - 0.05, 3.62), "weatherhead": tuple(WH + Vector((0, 0, 0.08))), "meter": tuple(MCEN + Vector((0, -0.1, 0.0))),
      "mast": (MXH, MYH, 2.6), "rod": (RX, YC, -1.4), "groundwire": (MXH + 0.16, -0.16, 0.6), "ipanel": (IPX, 0.33, IPZ), "imain": (IPX, 0.36, IPZ + 0.31),
      "house": (2.5, 0.0, 1.5), "company": (-8.0, 1.5, 6.0)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "main_off": round(T_OFF, 3), "main_on": round(T_ON, 3), "breakers_out": round(T_OUT, 3),
          "small_in": round(T_SMALL, 3), "double_in": round(T_DBL, 3), "breakers_back": round(T_BACK, 3), "rod": [round(T_ROD0, 3), round(T_ROD1, 3)],
          "clods": round(T_CLOD, 3), "lights_off": round(T_DARK, 3), "lights_on": round(T_LIGHT, 3), "meter_ticks": [round(cue("counts") + 0.17 * i, 3) for i in range(8)],
          "rain": [round(cue("at") - 0.8, 3), round(cue("down2") + 0.3, 3)]}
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
