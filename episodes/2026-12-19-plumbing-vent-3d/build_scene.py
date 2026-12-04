# Why there's a pipe sticking out of your roof (3d-81): "That pipe sticking out of your roof is how every drain in your house breathes."
# Two stations, cut between: (H) a house cross-section at the origin (sky HDRI behind the roof): bathroom with a sink (P-trap under it),
# a toilet, the wall drain + a branch vent, the vent stack from the building drain under the slab up through the roof, the ground
# section with soil + pebbles (scatter). Water slugs (blue), air (white-cyan), sewer gas (green) as beads; the roof end gets a red cap
# for the "no vent" beats; ice + leaves drop onto the roof end (rigid). (T) a giant cut-open P-trap at x = TX: tailpiece, U bend with
# its water seal (hold states as separate meshes), trap arm into the drain + vent riser; siphon, gas, gurgle bubbles.
# Illustrative, 1 unit = 1 cm (pipes thicker than real, trap macro not to scale). Generic parts, no brand, no text, no people.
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
# ================= plumbing-vent-3d: house cross-section + giant P-trap =================
# =====================================================================================================
TX = 3000.0
WATC = (0.25, 0.62, 1.0); AIRC = (0.80, 0.95, 1.0); GASC = (0.45, 1.0, 0.30)
DEG = math.radians
def wins_of(fn):
    out = []; cur = None
    for t in TS:
        v = fn(t)
        if v and cur is None: cur = t
        if not v and cur is not None: out.append((cur, t)); cur = None
    if cur is not None: out.append((cur, DUR + 1))
    return out
# ---------- events (all from words) ----------
BLOCKED = [(cue("without"), cue("under")), (cue("if"), cue("thats"))]          # "no vent" beats: red cap on the roof end
def blocked(t): return any(a <= t < b for a, b in BLOCKED)
SIPH = [(cue("suck"), cue("bathroom") - 0.6, cue("under")), (cue("sucked"), cue("gone"), cue("thats"))]   # (start, empty, refill)
def trap_state(t):
    """2 = full seal, 1 = draining (low), 0 = empty"""
    for a, e, r in SIPH:
        if a <= t < e: return 1
        if e <= t < r: return 0
    return 2
SLUGS = [(cue("a3"), 4.5), (cue("when"), 4.0), (cue("without") + 0.3, 2.6)]   # (start, duration) of a water slug down the toilet drain
GURGLE = (cue("gurgle"), cue("the22"))
T_ICE = cue("debris") - 0.1

# ================= materials =================
M_SOIL = mat("Soil", (0.32, 0.22, 0.14), rough=0.95, noise=0.15)[0]
M_SLAB = concrete_mat("Slab", (0.62, 0.61, 0.58))[0]
M_TILE = tiles("BathTile", (0.34, 0.45, 0.55), (0.26, 0.35, 0.44), 0.11); M_TILE = M_TILE[0] if isinstance(M_TILE, tuple) else M_TILE
M_WALL = mat("WallPaint", (0.80, 0.74, 0.66), rough=0.8)[0]
M_WALLCUT = mat("WallCut", (0.92, 0.90, 0.86), rough=0.9)[0]
M_STUD = mat("Stud", (0.80, 0.63, 0.42), rough=0.7, noise=0.3)[0]
M_ROOF = mat("Shingles", (0.22, 0.20, 0.20), rough=0.8, noise=0.6)[0]
M_DECK = mat("RoofDeck", (0.70, 0.55, 0.36), rough=0.7, noise=0.3)[0]
M_SIDING = mat("Siding", (0.62, 0.70, 0.74), rough=0.6)[0]
M_PORC = mat("Porcelain", (0.95, 0.95, 0.94), rough=0.12)[0]
M_CHROME = mat("Chrome", (0.90, 0.91, 0.93), rough=0.08, metallic=1.0)[0]
M_PVC, B_PVC = mat("PVC", (0.88, 0.88, 0.86), rough=0.35, emit_rgb=CYAN)
M_PVCIN = mat("PVCInside", (0.30, 0.31, 0.33), rough=0.5)[0]
M_VENT, B_VENT = mat("VentPVC", (0.88, 0.88, 0.86), rough=0.35, emit_rgb=CYAN)
M_WATER, B_WATER = mat("WaterSolid", (0.10, 0.35, 0.75), rough=0.05, emit_rgb=WATC); B_WATER.inputs["Emission Strength"].default_value = 0.6
B_WATER.inputs["Transmission Weight"].default_value = 0.5
M_WB = emit_mat("WaterBead", WATC, 3.0)[0]
M_AIR = emit_mat("AirBead", AIRC, 5.0)[0]
M_GAS = emit_mat("GasBead", GASC, 4.0)[0]
M_CAP = emit_mat("BlockedCap", (1.0, 0.25, 0.18), 3.0)[0]
M_ICE = mat("Ice", (0.85, 0.93, 1.0), rough=0.1)[0]
M_LEAF = mat("Leaf", (0.55, 0.35, 0.10), rough=0.6)[0]
M_BACKD = mat("Backdrop", (0.03, 0.035, 0.045), rough=0.85)[0]
M_CUT, B_CUT = mat("PipeCut", (0.95, 0.95, 0.95), rough=0.4, emit_rgb=(1, 1, 1)); B_CUT.inputs["Emission Strength"].default_value = 0.15

def pipe(name, pts, r, m_=None, smooth=3):
    """half pipe (back half, y >= 0) with a light inner face, so what flows inside reads"""
    pts = chaikin([Vector(p) for p in pts], smooth)
    bm = sweep_bm(pts, [r] * len(pts), 28, cap=False); cut_front(bm, 0.0, fill=False)
    o = mesh_obj(name, bm, [m_ or M_PVC]); sd_ = solidify(o, 0.6); sd_.use_even_offset = False
    try: o.data.shade_smooth()
    except Exception: pass
    bm2 = sweep_bm(pts, [r - 0.62] * len(pts), 28, cap=False); cut_front(bm2, 0.0, fill=False)
    mesh_obj(name + "In", bm2, M_PVCIN)
    return o, pts

# ================= (H) the house cross-section =================
fx.hdri("sunrise", strength=0.9, rotation_deg=40.0, show_background=True)
box("Soil", -260, 260, 7, 200, -160, -12, M_SOIL)
SOILF = box("SoilFace", -260, 260, 6.8, 7.0, -160, -12, M_SOIL)
box("Slab", -200, 200, 7, 200, -12, 0, M_SLAB)
box("SlabFront", -200, 200, -20, 7, -12, 0, M_SLAB) if False else None
box("SoilTrench", -260, 260, 0, 7, -160, -60, M_SOIL)
PEB = sphere_mesh("PebbleMe", 1.6, 1); PEBO = obj_from("Pebble", PEB, mat("Pebble", (0.38, 0.33, 0.28), rough=0.8)[0], (0, 0, -900))
fx.scatter(SOILF, PEBO, density=0.0035, scale_min=0.5, scale_max=2.0, seed=7)
box("BackWall", -200, 200, 140, 150, 0, 262, M_TILE)
box("SideWallL", -200, -190, 0, 150, 0, 262, M_WALLCUT); box("SideWallR", 190, 200, 0, 150, 0, 262, M_WALLCUT)
box("Ceiling", -200, 200, 0, 150, 262, 272, M_WALLCUT)
# wall cavity (where the drain + vent run): studs behind the cut at y 10..24
for i in range(-4, 5):
    box(f"Stud{i}", i * 40.6 - 1.9 + 20, i * 40.6 + 1.9 + 20, 28, 36, 0, 262, M_STUD)
# gable roof (deck + shingles) and the attic
RIDGE, EAVE = 372.0, 272.0
def roof_z(x): return RIDGE - (RIDGE - EAVE) * abs(x) / 210.0
for side in (-1, 1):
    bm = bmesh.new()
    for yy0, yy1, z_off, mm in ((0, 150, 0, 0),):
        pass
    p0, p1 = Vector((0, 0, RIDGE)), Vector((side * 220, 0, roof_z(220)))
    for nm, th, m_ in (("Deck", 2.0, M_DECK), ("Shingle", 1.6, M_ROOF)):
        off = 0 if nm == "Deck" else 2.0
        bm = bmesh.new(); vs = [bm.verts.new((p0.x, y, p0.z + off)) for y in (0, 150)] + [bm.verts.new((p1.x, y, p1.z + off)) for y in (150, 0)]
        bm.faces.new(vs); o = mesh_obj(f"Roof{nm}{side}", bm, m_); solidify(o, th)
for side in (-1, 1):
    box(f"Siding{side}", side * 200 - (0 if side > 0 else 10), side * 200 + (10 if side > 0 else 0), 0, 150, 0, 272, M_SIDING)
# fixtures: sink (left), toilet (middle)
SKX, SKZ = -95.0, 86.0
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=20)
bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_outer=True)
cut_front(bm, 0.0, fill=False)
SB = mesh_obj("SinkBowl", bm, M_PORC); SB.location = (SKX, 60, SKZ + 6); SB.scale = (1.3, 1.0, 0.6); solidify(SB, 1.5)
box("SinkRim", SKX - 28, SKX + 28, 34, 88, SKZ + 5, SKZ + 8, M_PORC)
cyl("SinkPedestal", 7, SKZ - 10, "Z", (SKX, 70, (SKZ - 10) / 2), M_PORC, seg=24)
tube("Faucet", [(SKX, 84, SKZ + 8), (SKX, 84, SKZ + 22), (SKX, 74, SKZ + 26), (SKX, 70, SKZ + 22)], 1.4, M_CHROME)
TLX = 20.0
for nm, a in (("ToiletBase", (TLX - 12, TLX + 12, 40, 95, 0, 38)), ("ToiletTank", (TLX - 22, TLX + 22, 98, 118, 38, 82))):
    rbox(nm, *a, 3.0, M_PORC)
rbox("ToiletSeat", TLX - 20, TLX + 20, 30, 95, 38, 44, 3.0, M_PORC)
# drain + vent piping in the cut plane (y = 0): sink tailpiece -> P-trap -> trap arm -> wall drain -> down to the building drain
RS, RD, RV = 2.6, 4.6, 3.2
SINKP = [(SKX, 0, SKZ - 2), (SKX, 0, 52), (SKX, 0, 47), (SKX + 4, 0, 42), (SKX + 9, 0, 42), (SKX + 13, 0, 47), (SKX + 13, 0, 54), (SKX + 18, 0, 56), (-60, 0, 55)]
pipe("SinkTrap", SINKP, RS)
pipe("WallDrain", [(-60, 0, 62), (-60, 0, 20), (-60, 0, -2), (-60, 0, -28)], RD)
BD = [(-62, 0, -36), (-40, 0, -38), (60, 0, -40), (120, 0, -42), (260, 0, -44)]
pipe("BuildingDrain", BD, RD + 0.6)
TOILP = [(TLX, 0, 2), (TLX, 0, -24), (TLX + 6, 0, -36), (TLX + 18, 0, -39)]
pipe("ToiletDrain", TOILP, RD + 0.6)
VX = 90.0
VTOP = roof_z(VX) + 34
STACK = [(VX, 0, -38), (VX, 0, 250), (VX, 0, VTOP)]
VS, VS_PTS = pipe("VentStack", STACK, RD, M_VENT, smooth=1)
BRV = [(-60, 0, 62), (-60, 0, 200), (-50, 0, 212), (VX - 10, 0, 222), (VX, 0, 232)]
BV, BV_PTS = pipe("BranchVent", BRV, RV, M_VENT)
glow(B_VENT, [(0, 0), (cue("vent") - 0.01, 0), (cue("vent") + 0.3, 2.0), (cue("roof2") + 0.5, 2.0), (cue("when") + 0.2, 0.6), (cue("off") + 0.2, 0.6), (cue("off") + 0.6, 0)])
# flashing + the roof boot
cyl("Boot", RD + 3.5, 6.0, "Z", (VX, 4, roof_z(VX) + 4), M_ROOF, seg=24)
CAP = cyl("Cap", RD + 1.5, 4.0, "Z", (VX, 0, VTOP + 1.5), M_CAP, seg=24); windows(CAP, BLOCKED)
# ice + leaves falling onto the vent opening (rigid; land in a little pile)
FLR = box("RoofCollider", VX - 30, VX + 30, -30, 30, roof_z(VX) - 10, roof_z(VX) + 2, M_ROOF); FLR.hide_render = True
RINGC = cyl("PipeRimCollider", RD + 0.4, 34, "Z", (VX, 0, roof_z(VX) + 17), M_VENT); RINGC.hide_render = True
CHUNKS = []
random.seed(9)
for k in range(9):
    is_ice = k % 2 == 0
    o = rbox(f"Chunk{k}", -1.6, 1.6, -1.6, 1.6, -0.9, 0.9, 0.5, M_ICE if is_ice else M_LEAF) if is_ice else box(f"Chunk{k}", -2.2, 2.2, -1.5, 1.5, -0.15, 0.15, M_LEAF)
    o.location = (VX + random.uniform(-3, 3), random.uniform(-2, 3), VTOP + 18 + k * 5); o.rotation_euler = (random.random(), random.random(), random.random())
    CHUNKS.append(o)
fx.rigid(CHUNKS, passive=[FLR, RINGC], mass=0.02, friction=0.7, bounce=0.1)
for o in CHUNKS:
    try:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=1); o.rigid_body.keyframe_insert("kinematic", frame=F(T_ICE) - 1)
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(T_ICE))
    except Exception as e: print("[fx] kinematic chunk", e)
    windows_r(o, [(T_ICE - 0.05, cue("ever"))])
# beads: water slugs (toilet drain -> building drain), air (down the vent from the roof), sewer gas (up the stack and out)
DR_PATH = Path(chaikin([Vector(p) + Vector((0, 1.5, 0)) for p in TOILP + [(60, 0, -40), (120, 0, -42), (260, 0, -44)]], 3))
for si, (t0, d) in enumerate(SLUGS):
    for k in range(10):
        o = obj_from(f"Slug{si}_{k}", sphere_mesh(f"SlugMe{si}{k}", RD - 0.8)); o.data.materials.append(M_WB)
        bake_loc(o, lambda t, t0=t0, d=d, k=k: tuple(DR_PATH.at(max(0.0, min(DR_PATH.L, (t - t0) / d * DR_PATH.L - k * 1.6)))))
        windows(o, [(t0, t0 + d)])
AIR_PATH = Path([Vector((VX, 1.5, VTOP + 4)), Vector((VX, 1.5, -36)), Vector((VX + 30, 1.5, -40))])
beads("AirDown", AIR_PATH, 16, 1.2, M_AIR, [(cue("air3") - 0.4, cue("the18"))], 120.0)
GAS_PATH = Path([Vector((VX + 40, 1.5, -41)), Vector((VX, 1.5, -38)), Vector((VX, 1.5, VTOP + 2))])
beads("GasUp", GAS_PATH, 14, 1.3, M_GAS, [(cue("the18"), cue("so"))], 60.0)
GASB = Path([Vector((VX + 40, 1.5, -41)), Vector((VX, 1.5, -38)), Vector((VX, 1.5, 240))])
beads("GasStuck", GASB, 10, 1.3, M_GAS, [(cue("thats") + 0.01, cue("vent") - 0.01)] if False else [(cue("if"), cue("thats"))], 18.0)
# gas leaving the roof end, the wind carries it off (particles)
GE = cyl("GasEmitter", RD - 1, 0.4, "Z", (VX, 0, VTOP + 0.5), M_CUT); GE.display_type = "WIRE"
pmg = fx.particles(GE, "dust", F(cue("the18")), F(cue("so")), count=350)
if pmg:
    ps = pmg.particle_system.settings; ps.particle_size = 0.9; ps.normal_factor = 25.0; ps.lifetime = 60; ps.effector_weights.gravity = -0.02
    ps.instance_object.data.materials[0] = emit_mat("GasPuff", GASC, 1.5)[0]
    try: ps.object_align_factor = (35.0, 0.0, 0.0)          # the wind carries it off (sideways start velocity)
    except Exception as e: print("[fx] align", e)
EMITTERS = [GE]

# ================= (T) the giant P-trap =================
box("TBack", TX - 300, TX + 300, 60, 62, -300, 300, M_BACKD)
RT = 9.0
TAIL = [(TX - 36, 0, 120), (TX - 36, 0, 10)]
UB = [(TX - 36, 0, 10), (TX - 36, 0, -4), (TX - 26, 0, -18), (TX - 12, 0, -18), (TX - 2, 0, -4), (TX - 2, 0, 12)]
ARM = [(TX - 2, 0, 12), (TX - 2, 0, 18), (TX + 6, 0, 24), (TX + 60, 0, 22)]
pipe("TTail", TAIL, RT, smooth=1); pipe("TU", UB, RT); pipe("TArm", ARM, RT)
pipe("TDrain", [(TX + 70, 0, 170), (TX + 70, 0, -160)], RT + 2, smooth=1)
box("TCounter", TX - 120, TX + 20, 0, 60, 120, 128, mat("CounterT", (0.85, 0.84, 0.80), rough=0.2)[0])
# water seal hold states (separate meshes): full (up to the weir), low (bottom of the U), none
UPTS = chaikin([Vector(p) for p in UB], 3)
def water_strip(name, z_top):
    pts = [p for p in UPTS if p.z <= z_top]
    bm = sweep_bm(pts, [RT - 0.9] * len(pts), 24, cap=True); cut_front(bm, 0.2, fill=True)
    o = mesh_obj(name, bm, M_WATER)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
WFULL = water_strip("SealFull", 14.5); WLOW = water_strip("SealLow", -12.0)
windows(WFULL, wins_of(lambda t: trap_state(t) == 2)); windows(WLOW, wins_of(lambda t: trap_state(t) == 1))
# siphon: water beads pulled out over the weir and down the drain
SIPP = Path(chaikin([Vector(p) + Vector((0, 2.0, 0)) for p in UB[2:] + ARM[1:] + [(TX + 70, 0, 18), (TX + 70, 0, -160)]], 3))
for si, (a, e, rr) in enumerate(SIPH):
    beads(f"Siph{si}", SIPP, 16, 4.0, M_WB, [(a, e + 0.4)], 140.0)
# sewer gas: waits in the drain + trap arm while the seal holds; rises through the empty trap into the room
GWAIT = Path([Vector((TX + 70, 2, -150)), Vector((TX + 70, 2, 20)), Vector((TX + 20, 2, 23))])
beads("GasWait", GWAIT, 14, 2.2, M_GAS, wins_of(lambda t: trap_state(t) == 2 and cue("under") - 0.5 <= t), 22.0)
GRISE = Path(chaikin([Vector((TX + 70, 2, -150)), Vector((TX + 70, 2, 20)), Vector((TX + 6, 2, 24)), Vector((TX - 2, 2, 10)), Vector((TX - 12, 2, -14)),
                      Vector((TX - 30, 2, -14)), Vector((TX - 36, 2, 10)), Vector((TX - 36, 2, 160))], 3))
beads("GasRise", GRISE, 22, 2.4, M_GAS, wins_of(lambda t: trap_state(t) == 0), 45.0)
# air pulled in through the trap water (gurgle bubbles)
BUBP = Path(chaikin([Vector((TX + 20, 2, 23)), Vector((TX - 2, 2, 12)), Vector((TX - 6, 2, -6)), Vector((TX - 14, 2, -12)), Vector((TX - 30, 2, -8)), Vector((TX - 36, 2, 8)), Vector((TX - 36, 2, 13))], 3))
beads("Gurgle", BUBP, 10, 2.0, M_AIR, [GURGLE], 60.0)
# air arriving from the vent riser (vent open): down the drain riser instead of through the trap
beads("TAirIn", Path([Vector((TX + 70, 2, 170)), Vector((TX + 70, 2, -150))]), 12, 2.0, M_AIR, [(cue("air3") - 0.3, cue("the18"))], 110.0)
# the slug passing down the drain riser (the piston), with its pull on the trap
for si, (t0, tt) in enumerate(((cue("and4") - 0.2, cue("and4") + 1.6), (cue("suck") - 0.6, cue("suck") + 0.6), (cue("sucked") - 0.5, cue("sucked") + 0.6), (cue("when") + 0.1, cue("when") + 1.3))):
    o = cyl(f"TSlug{si}", RT + 0.6, 26, "Z", (0, 0, 0), M_WATER, seg=24)
    bake_loc(o, lambda t, t0=t0, tt=tt: (TX + 70, 1.0, 175 - 340 * clamp01((t - t0) / (tt - t0))))
    windows(o, [(t0, tt)])
# ================= lights =================
area("HSun", (-300, -400, 500), 300, 3.0e5, (1.0, 0.92, 0.80), (0, 0, 120))
area("HFill", (300, -300, 150), 250, 1.4e5, (0.80, 0.88, 1.0), (0, 0, 100))
area("HRoom", (-40, -120, 255), 200, 6.0e4, (1.0, 0.96, 0.90), (-20, 60, 60))
area("TKey", (TX - 150, -260, 150), 220, 3.0e5, (1.0, 0.95, 0.9), (TX, 0, 0))
area("TFill", (TX + 220, -220, -80), 200, 1.8e5, (0.75, 0.85, 1.0), (TX, 0, 0))
fx.glare(threshold=1.0, strength=0.4, size=7)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
T_ = lambda x, y, z: (TX + x, y, z)
ROOFC = ((58, -112, VTOP + 14), (VX, 0, VTOP - 6), 30)
SHOTS = [
    (0.0, ROOFC[0], ROOFC[1], ROOFC[2]),                                                # hook: the pipe sticking out of the roof
    (cue("how"), (62, -125, VTOP + 10), (VX, 0, VTOP - 8), 30),
    (cue("without") - 0.01, (10, -470, 130), (10, 0, 120), 28),                         # pull back: the whole house, every drain
    (cue("without"), T_(12, -335, 0), T_(12, 0, 0), 35, "cut"),                         # teaser: no vent -> the trap gets sucked dry
    (cue("under") - 0.01, T_(12, -310, 0), T_(12, 0, 0), 35),
    (cue("under"), (-62, -215, 66), (-62, 0, 52), 30, "cut"),                           # the sink's P-trap
    (cue("the3") - 0.01, (-66, -195, 62), (-66, 0, 50), 30),
    (cue("the3"), T_(-12, -165, 8), T_(-12, 0, 6), 35, "cut"),                          # the water plug + the gas behind it
    (cue("now") - 0.01, T_(-2, -175, 10), T_(-2, 0, 8), 35),
    (cue("now"), (45, -265, 15), (45, 0, 2), 30, "cut"),                                # flush: the slug down the toilet drain
    (cue("and4") - 0.01, (55, -250, 5), (55, 0, -10), 30),
    (cue("and4"), T_(40, -300, 40), T_(40, 0, 30), 35, "cut"),                          # like a piston down the riser
    (cue("if") - 0.01, T_(40, -280, 38), T_(40, 0, 28), 35),
    (cue("if"), ROOFC[0], ROOFC[1], ROOFC[2], "cut"),                                   # no new air: the roof end blocked
    (cue("it6") - 0.01, (60, -120, VTOP + 12), (VX, 0, VTOP - 7), 30),
    (cue("it6"), T_(12, -330, 10), T_(12, 0, 10), 35, "cut"),                           # it pulls from the trap: siphon, seal gone, gas
    (cue("thats") - 0.01, T_(0, -260, 20), T_(-10, 0, 20), 35),
    (cue("thats"), (20, -480, 130), (20, 0, 120), 28, "cut"),                           # the vent: up through the walls, out the roof
    (cue("when") - 0.01, (40, -430, 200), (40, 0, 190), 28),
    (cue("when"), (60, -390, 120), (60, 0, 110), 30, "cut"),                            # water down, air in from above
    (cue("the17") - 0.01, (60, -370, 150), (60, 0, 140), 30),
    (cue("the17"), T_(-12, -165, 8), T_(-12, 0, 6), 35, "cut"),                         # traps stay full
    (cue("the18"), (30, -170, VTOP + 30), (VX - 10, 0, VTOP + 10), 28, "cut"),          # gas out, high above the roof
    (cue("so") - 0.01, (24, -185, VTOP + 34), (VX - 14, 0, VTOP + 14), 28),
    (cue("so"), T_(-12, -165, 8), T_(-12, 0, 6), 35, "cut"),                            # gurgle: air through the trap water
    (cue("debris"), (68, -82, VTOP + 12), (VX, 0, VTOP - 2), 32, "cut"),                # debris or ice at the top
    (cue("ever"), (10, -420, 150), (10, 0, 130), 28, "cut"),                            # CTA: the house, pull back
    (DUR, (10, -520, 160), (10, 0, 130), 28),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(2.0, min(11.0, 0.03 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
linearize_all()
# ================= simulations =================
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(T_ICE) - 3), min(FRAMES, F(T_ICE + 2.5)))
print("[fx] fluid not used: Mantaflow does not siphon a trap by itself (no pressure-driven siphon); the keyed water states show the real behaviour; see run-log")

# ================= export =================
AP = {"venttop": (VX - RD - 1, -2, VTOP - 2), "cap": (VX, -6, VTOP + 3), "htrap": (SKX + 6, -4, 41), "walldrain": (-60, -6, 20), "stack": (VX, -6, 140),
      "branch": (0, -5, 217), "toiletdrain": (TLX, -6, -18), "bdrain": (60, -6, -40), "sink": (SKX + 20, 20, SKZ + 8),
      "tseal": (TX - 19, -10, -2), "tU": (TX - 19, -10, -19), "tarm": (TX + 32, -10, 23), "triser": (TX + 70, -12, 70), "ttail": (TX - 36, -10, 80), "tgas": (TX + 28, -12, 23)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "blocked": [[round(a, 3), round(b, 3)] for a, b in BLOCKED], "siphon": [[round(x, 3) for x in s] for s in SIPH],
          "slugs": [[round(a, 3), round(a + d, 3)] for a, d in SLUGS], "gurgle": [round(GURGLE[0], 3), round(GURGLE[1], 3)], "ice": round(T_ICE, 3)}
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
