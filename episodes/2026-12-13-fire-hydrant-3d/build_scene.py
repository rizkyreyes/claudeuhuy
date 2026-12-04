# Why fire hydrants don't freeze (3d-69): "On cold streets, a fire hydrant is empty inside."
# Street cut in section (plane y = 0; camera at -y): grass strip, sidewalk, curb, street (asphalt + base), soil with a dashed red frost
# line on the cut face, a water main under the street (axis along y, full of water), a branch pipe to the hydrant's shoe, a crushed-stone
# drainage pit around the base. Dry-barrel hydrant (half lathe, y >= 0, section faces): buried lower barrel, breakaway flange at grade,
# red upper barrel, two side outlets, bonnet, five-sided operating nut. Inside: steel stem (with a breakaway coupling at grade) down to the
# compression main valve under its seat in the shoe (line pressure holds it shut), drain port in the barrel wall just above the seat with a
# drain facing that rides with the valve (port open when closed, covered when open). Motion: what-if freeze (water fills the barrel,
# turns to ice, red split), open (wrench turns the nut, stem down, water up the barrel and out the outlet), close (valve back on the seat,
# drain opens, barrel empties into the gravel), bonus (a generic car snaps the top off at the flange, debris = rigid body, no water),
# warm-climate note (barrel full, warm light). Snow = particles, gravel = Geometry Nodes scatter, outlet jet = Mantaflow on the laptop.
# Illustrative, 1 unit = 1 cm. Generic parts, generic car with dark windows (no driver), no brand, no text, no people.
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
# ================= fire-hydrant-3d: street section, dry-barrel hydrant =================
# =====================================================================================================
ZFROST = -110.0                # frost line (illustrative depth; no number on screen or in the VO)
ZSEAT = -160.0                 # main valve seat (underside of the seat ring)
ZSHOE0, ZSHOE1 = -200.0, -150.0
ZMAIN, RMAIN, XMAIN = -172.0, 22.0, 200.0
RBR = 7.5                      # branch pipe radius
RB_OUT, RB_IN = 14.0, 12.2       # barrel outer / inner radius
ZTOP = 78.0                    # top of the upper barrel (bonnet starts)
ZDRAIN = -146.0                # drain port height (just above the seat)
OPEN_D = 8.0                   # valve travel (cm, downward = open)
SNOW_WINS = [(0.0, cue("in3") - 0.1), (cue("did") - 0.1, DUR)]
WARM_WIN = (cue("in3") - 0.1, cue("did") - 0.1)

T_OPEN0, T_OPEN1 = cue("drives") - 0.1, cue("open") + 0.2           # stem down
T_SHUT0, T_SHUT1 = cue("rises") - 0.1, cue("seat") + 0.1             # stem up
T_HIT = cue("snaps") + 0.05
def opening(t):
    """0 closed .. 1 open (main valve)."""
    if t < T_OPEN0: return 0.0
    if t < T_OPEN1: return ease((t - T_OPEN0) / (T_OPEN1 - T_OPEN0))
    if t < T_SHUT0: return 1.0
    if t < T_SHUT1: return 1.0 - ease((t - T_SHUT0) / (T_SHUT1 - T_SHUT0))
    return 0.0
def drain_cover(t):
    """1 = drain port covered (hydrant open). The VO says the drain opens on 'opens' (after the valve is seated)."""
    o = opening(t)
    if T_SHUT0 <= t < cue("opens"): return max(o, 1.0 - ease((t - (cue("opens") - 0.5)) / 0.5))
    return o
def level(t):
    """water surface in the barrel (z); ZSEAT = empty."""
    # what-if: fills up, freezes (the ice object takes over)
    if cue("sat") - 0.2 <= t < cue("a3") - 0.1: return ZSEAT + (ZTOP + 10 - ZSEAT) * ease((t - cue("sat") + 0.2) / 0.8)
    if T_OPEN1 - 0.6 <= t < cue("opens"): return ZSEAT + (ZTOP + 10 - ZSEAT) * ease((t - (T_OPEN1 - 0.6)) / 1.1)
    if cue("opens") <= t < cue("again"): return ZTOP + 10 - (ZTOP + 10 - ZSEAT) * ease((t - cue("opens") - 0.4) / (cue("empty2") - cue("opens") - 0.4))
    if WARM_WIN[0] <= t < WARM_WIN[1]: return ZTOP + 10
    return ZSEAT
def stem_dz(t): return -OPEN_D * opening(t)
NUT_ROT = integ(lambda t: (2.2 if T_OPEN0 - 1.6 < t < T_OPEN1 else 0.0) - (2.2 if T_SHUT0 - 0.4 < t < T_SHUT1 else 0.0))
def nut_rot(t): return NUT_ROT[min(FRAMES - 1, int(round(t * FPS)))]
JET_WIN = (cue("water4") - 0.1, T_SHUT0 + 0.2)

# ================= materials =================
M_IRON, B_IRON = mat("HydrantRed", (0.62, 0.05, 0.04), rough=0.35, metallic=0.2, emit_rgb=RED)
M_IRONCUT, B_IRONCUT = mat("IronCut", (0.78, 0.76, 0.74), rough=0.35, metallic=0.7, emit_rgb=(1, 1, 1)); B_IRONCUT.inputs["Emission Strength"].default_value = 0.12
M_DUCTILE = mat("BuriedIron", (0.10, 0.10, 0.11), rough=0.5, metallic=0.4)[0]
M_BONNET, B_BONNET = mat("BonnetYellow", (0.85, 0.62, 0.06), rough=0.35, metallic=0.2, emit_rgb=GOLD)
M_STEM, B_STEM = mat("Stem", (0.62, 0.64, 0.68), rough=0.25, metallic=1.0, emit_rgb=CYAN)
M_BRASS, B_BRASS = mat("Brass", (0.85, 0.62, 0.28), rough=0.25, metallic=1.0, emit_rgb=GOLD)
M_RUBBER, B_RUBBER = mat("ValveRubber", (0.05, 0.05, 0.05), rough=0.6, emit_rgb=GOLD)
M_DRAINF, B_DRAINF = mat("DrainFacing", (0.08, 0.08, 0.08), rough=0.6, emit_rgb=GREEN)
M_MAINP = mat("MainPipe", (0.16, 0.20, 0.30), rough=0.45, metallic=0.4)[0]
M_PIPECUT = mat("PipeCut", (0.80, 0.80, 0.82), rough=0.4, metallic=0.5)[0]
M_WATER, B_WATER = mat("Water", (0.03, 0.18, 0.55), rough=0.06, emit_rgb=CYAN); B_WATER.inputs["Emission Strength"].default_value = 0.35
M_ICE, B_ICE = mat("Ice", (0.82, 0.90, 0.98), rough=0.25, emit_rgb=(0.85, 0.95, 1.0)); B_ICE.inputs["Emission Strength"].default_value = 0.25
M_AIR, AIR_EM, AIR_MX = ghost_mat("Air", (0.85, 0.95, 1.0), alpha=0.0)
M_CRACK, B_CRACK = emit_mat("CrackRed", RED, 0.0)
M_FROST, B_FROST = emit_mat("FrostLine", RED, 3.0)
M_CONC = concrete_mat("Concrete", (0.62, 0.62, 0.60), 0.05)[0]
M_CONCCUT = concrete_mat("ConcreteCut", (0.70, 0.69, 0.66), 0.08)[0]
M_ASPH = concrete_mat("Asphalt", (0.10, 0.10, 0.11), 0.3)[0]
M_GRASS = mat("WinterGrass", (0.22, 0.24, 0.14), rough=0.9, noise=0.6)[0]
M_SNOW = mat("Snow", (0.92, 0.94, 0.98), rough=0.6, noise=0.3)[0]
M_SNOWF, B_SNOWF = mat("Snowflake", (1, 1, 1), rough=0.5, emit_rgb=(1, 1, 1)); B_SNOWF.inputs["Emission Strength"].default_value = 0.8
M_GRAVEL = concrete_mat("GravelBed", (0.42, 0.40, 0.37), 0.9)[0]
M_PEBBLE = mat("Pebble", (0.36, 0.34, 0.31), rough=0.7, noise=1.5)[0]
M_CARBODY = mat("CarBody", (0.12, 0.22, 0.42), rough=0.2, metallic=0.6)[0]
M_CARGLASS = mat("CarGlass", (0.02, 0.025, 0.03), rough=0.05, metallic=0.2)[0]
M_TIRE = mat("Tire", (0.03, 0.03, 0.03), rough=0.7)[0]
M_DEBRIS = mat("Debris", (0.55, 0.06, 0.04), rough=0.4, metallic=0.2)[0]
M_WRENCH = mat("Wrench", (0.45, 0.46, 0.50), rough=0.3, metallic=1.0)[0]
M_HOUSE = mat("HouseSiding", (0.55, 0.58, 0.62), rough=0.7)[0]
M_BACKD, B_BACKD = mat("Backdrop", (0.015, 0.02, 0.035), rough=0.9, emit_rgb=(0.04, 0.09, 0.16)); B_BACKD.inputs["Emission Strength"].default_value = 0.4
M_CLEAR = ghost_mat("Clear", (0, 0, 0), alpha=0.0)[0]
# soil: layered by height on the cut face, frosted above the frost line in winter shots
def soil_mat():
    m, nt, b = new_mat("Soil"); N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08; nz.inputs["Detail"].default_value = 8.0; L.new(geo.outputs["Position"], nz.inputs["Vector"])
    zz = MATH(nt, "ADD", sep.outputs["Z"], MATH(nt, "MULTIPLY", nz.outputs["Fac"], 14.0))
    top = MATH(nt, "GREATER_THAN", zz, -34.0)
    c1 = mix_rgb(nt, nz.outputs["Fac"], (0.30, 0.22, 0.15), (0.42, 0.31, 0.21))
    c0 = mix_rgb(nt, top, c1, (0.17, 0.12, 0.08))
    frosted = MATH(nt, "GREATER_THAN", zz, ZFROST + 7.0)
    F_ = VALUE(nt, "FrostAmt", hard([(0, 0.55), (WARM_WIN[0] - 0.05, 0.55), (WARM_WIN[0], 0.0), (WARM_WIN[1] - 0.05, 0.0), (WARM_WIN[1], 0.55)]))
    sp = N.new("ShaderNodeTexNoise"); sp.inputs["Scale"].default_value = 1.2; L.new(geo.outputs["Position"], sp.inputs["Vector"])
    speck = MATH(nt, "GREATER_THAN", sp.outputs["Fac"], 0.55)
    fr = MATH(nt, "MULTIPLY", MATH(nt, "MULTIPLY", frosted, F_), MATH(nt, "ADD", 0.35, MATH(nt, "MULTIPLY", speck, 0.65)))
    L.new(mix_rgb(nt, fr, c0, (0.80, 0.86, 0.95)), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
    b.inputs["Emission Color"].default_value = (*GOLD, 1)
    return m, b
M_SOIL, B_SOIL = soil_mat()

def half_lathe(name, prof, m_, sec=None, loc=(0, 0, 0), seg=64):
    return revolve(name, prof, m_, ang=math.pi, seg=seg, loc=loc, sec_mat=sec or M_IRONCUT)
def hole(target, o):
    o.hide_render = True; o.display_type = "WIRE"; boolean(target, o); return o

# ================= world: street section =================
box("Backdrop", -3000, 3000, 900, 910, -2000, 2000, M_BACKD)
SOIL = box("Soil", -260, 420, 0, 400, -300, -10.0, M_SOIL)
hole(SOIL, cyl("SoilHoleBarrel", RB_OUT + 0.3, 300, "Z", (0, 0, -150), None, seg=48))
hole(SOIL, cyl("SoilHoleMain", RMAIN + 0.5, 420, "Y", (XMAIN, 200, ZMAIN), None, seg=48))
hole(SOIL, cyl("SoilHoleBranch", RBR + 0.5, XMAIN, "X", (XMAIN / 2, 0, ZMAIN), None, seg=32))
PIT = box("GravelPit", -48, 48, -0.05, 60, -212, -138, M_GRAVEL)
hole(PIT, cyl("PitHoleBarrel", RB_OUT + 0.3, 300, "Z", (0, 0, -150), None, seg=48))
hole(PIT, cyl("PitHoleShoe", 22.0, 60, "Z", (0, 0, -175), None, seg=48))
hole(PIT, cyl("PitHoleBranch", RBR + 0.5, 100, "X", (50, 0, ZMAIN), None, seg=32))
hole(SOIL, box("SoilHolePit", -48, 48, -1, 61, -212, -138, None))
# frost line: dashed red strip on the cut face
for k in range(26):
    x0 = -255 + 26 * k
    if -20 < x0 < 20: continue
    fb_ = box(f"Frost{k}", x0, x0 + 15, -0.6, -0.2, ZFROST - 0.8, ZFROST + 0.8, M_FROST); windows(fb_, SNOW_WINS)
glow(B_FROST, [(0, 1.0), (cue("below") - 0.05, 1.0), (cue("frost") + 0.1, 6.0), (cue("line") + 0.6, 3.0), (cue("frost2") - 0.05, 3.0), (cue("frost2") + 0.2, 7.0), (cue("frost2") + 0.9, 3.0),
                   (WARM_WIN[0] - 0.05, 3.0), (WARM_WIN[0], 0.0), (WARM_WIN[1] - 0.05, 0.0), (WARM_WIN[1], 3.0)])
# surface: grass strip, sidewalk, curb, street (with base), house wall far behind
box("Grass", -260, -60, 0, 400, -10, 0, M_GRASS)
SW = box("Sidewalk", -60, 100, 0, 400, -10, 0, M_CONC); SW.data.materials.append(M_CONCCUT)
hole(SW, cyl("SwHole", RB_OUT + 0.4, 30, "Z", (0, 0, -5), None, seg=48))
box("Curb", 100, 115, 0, 400, -30, 0, M_CONC)
box("StreetBase", 115, 420, 0, 400, -40, -24, M_GRAVEL)
box("Asphalt", 115, 420, 0, 400, -24, -15, M_ASPH)
SNOWG = [box("SnowGrass", -260, -60, -0.5, 400, 0, 2.5, M_SNOW), box("SnowWalk", -60, 100, 60, 400, 0, 1.5, M_SNOW), box("SnowStreet", 330, 420, 0, 400, -15, -13, M_SNOW)]
for o_ in SNOWG: windows(o_, SNOW_WINS)

# ================= water main + branch =================
MAINP = revolve("WaterMain", tube_prof(RMAIN - 1.4, RMAIN, 0, 400), M_MAINP, ang=2 * math.pi, seg=48, sec_mat=M_PIPECUT)
MAINP.rotation_euler = (math.radians(-90), 0, 0); MAINP.location = (XMAIN, 0, ZMAIN)
MAINW = cyl("MainWater", RMAIN - 1.4, 400, "Y", (XMAIN, 200, ZMAIN), M_WATER, seg=48)
def seg_half(name, p0, p1, r, m_, sec, closed=False, seg=32):
    bm = sweep_bm([Vector(p0), Vector(p1)], [r, r], seg, cap=closed); cut_front(bm, 0.0, fill=closed)
    o = mesh_obj(name, bm, [m_, sec])
    if not closed:
        solidify(o, 1.2)
        try: o.modifiers["Solid"].material_offset_rim = 1
        except Exception: pass
    try: o.data.shade_smooth()
    except Exception: pass
    return o
seg_half("BranchPipe", (XMAIN - RMAIN + 1, 0, ZMAIN), (21.0, 0, ZMAIN), RBR, M_MAINP, M_PIPECUT)
seg_half("BranchWater", (XMAIN - RMAIN + 1, 0, ZMAIN), (4.0, 0, ZMAIN), RBR - 1.3, M_WATER, M_WATER, closed=True)
glow(B_WATER, [(0, 0.35), (cue("water") - 0.05, 0.35), (cue("water") + 0.2, 1.6), (cue("underground") + 0.5, 0.35), (cue("main") - 0.05, 0.35), (cue("main") + 0.2, 1.8),
               (cue("pressure") + 0.5, 0.6), (cue("branches") - 0.05, 0.6), (cue("branches") + 0.2, 1.6), (cue("base") + 0.4, 0.35), (cue("water4") - 0.05, 0.35), (cue("water4") + 0.2, 1.4), (cue("outlet") + 0.5, 0.35)])

# ================= the hydrant (half lathe) =================
SHOE = half_lathe("Shoe", [(RB_IN, ZSHOE1), (19.0, ZSHOE1 - 6), (20.0, -180), (17.0, ZSHOE0 + 2), (0.0, ZSHOE0), (0.0, ZSHOE0 - 1.6), (18.5, ZSHOE0 - 0.4), (21.5, -180), (21.0, ZSHOE1 - 6), (RB_OUT, ZSHOE1)], M_DUCTILE)
seg_half("ShoeNeck", (22.0, 0, ZMAIN), (17.0, 0, ZMAIN), RBR + 1.4, M_DUCTILE, M_IRONCUT)
SEAT = half_lathe("SeatRing", [(8.0, ZSEAT), (19.6, ZSEAT), (19.6, ZSEAT + 2.6), (8.0, ZSEAT + 2.6)], M_BRASS, M_BRASS)
glow(B_BRASS, pulse(cue("seat") - 0.1, 2.5, hold=0.5, down=0.5) + [(cue("valve") - 0.05, 0.0), (cue("valve") + 0.15, 2.0), (cue("closed") + 0.5, 0.0)])
LOWB = half_lathe("LowerBarrel", [(RB_IN, ZSHOE1), (RB_OUT, ZSHOE1), (RB_OUT, -6.0), (RB_IN, -6.0)], M_DUCTILE)
FLANGE_L = half_lathe("FlangeLow", [(RB_IN, -6.0), (RB_OUT + 4.5, -6.0), (RB_OUT + 4.5, -1.0), (RB_IN, -1.0)], M_DUCTILE)
# drain port through the lower barrel wall (-x side), a short drain channel into the gravel
hole(LOWB, cyl("DrainPortCut", 1.3, 8, "X", (-RB_OUT, 0.0, ZDRAIN), None, seg=16))
DRAINCH = seg_half("DrainChannel", (-RB_OUT - 0.2, 0, ZDRAIN), (-RB_OUT - 4.0, 0, ZDRAIN), 1.6, M_DUCTILE, M_IRONCUT)
# upper (above grade) part: everything that can be knocked off by the car sits under one empty
TOP = empty("UpperPart")
UPB = half_lathe("UpperBarrel", [(RB_IN, -1.0), (RB_OUT + 4.5, -1.0), (RB_OUT + 4.5, 4.0), (RB_OUT, 5.0), (RB_OUT, ZTOP - 6), (RB_OUT + 2.0, ZTOP - 4), (RB_OUT + 2.0, ZTOP), (RB_IN, ZTOP)], M_IRON, M_IRONCUT); par(UPB, TOP)
BON = half_lathe("Bonnet", [(0.0, ZTOP), (RB_OUT + 2.0, ZTOP), (RB_OUT + 2.0, ZTOP + 3), (RB_OUT - 1.0, ZTOP + 8), (5.0, ZTOP + 13), (0.0, ZTOP + 14)], M_BONNET, M_IRONCUT); par(BON, TOP)
# two side outlets (half cut at y = 0) with caps; the -x outlet loses its cap and flows when open
for sx, nm in ((-1, "L"), (1, "R")):
    o = seg_half(f"Outlet{nm}", (sx * (RB_OUT - 1.0), 0, 52.0), (sx * (RB_OUT + 9.0), 0, 52.0), 4.2, M_IRON, M_IRONCUT); par(o, TOP)
    cap = cyl(f"OutletCap{nm}", 5.0, 3.0, "X", (sx * (RB_OUT + 10.0), 0, 52.0), M_IRON, seg=5); par(cap, TOP)
    if nm == "L": CAPL = cap
windows(CAPL, [(0.0, cue("turn") - 0.3), (T_SHUT1 + 1.0, DUR)])
NUT = cyl("OperatingNut", 4.0, 5.0, "Z", (0, 0, 0), M_BRASS, seg=5); NUT.location = (0, 0, ZTOP + 16.0); par(NUT, TOP)
bake_rot(NUT, lambda t: (0, 0, nut_rot(t)))
# hydrant wrench (no hands): appears on the nut and turns
WR = empty("WrenchRig"); WR.location = (0, 0, ZTOP + 16.5); par(WR, TOP)
wb = rbox("WrenchHead", -6.0, 6.0, -6.0, 6.0, -2.0, 2.0, 1.0, M_WRENCH); par(wb, WR)
wh = rbox("WrenchHandle", 5.5, 52.0, -1.6, 1.6, -1.0, 1.0, 0.8, M_WRENCH); par(wh, WR)
bake_rot(WR, lambda t: (0, 0, nut_rot(t) - 0.6))
windows(WR, [(cue("turn") - 0.3, cue("stem") + 0.2), (cue("when3") - 0.2, T_SHUT1 + 0.3)])
# stem (two pieces with the breakaway coupling at grade) + main valve + drain facing: all ride on STEMR
STEMR = empty("StemRig")
bake_loc(STEMR, lambda t: (0, 0, stem_dz(t)))
STEM_LO = cyl("StemLower", 1.4, (0.0 - ZSEAT), "Z", (0, 0, (ZSEAT + 0.0) / 2), M_STEM, seg=16); par(STEM_LO, STEMR)
STEM_UP = cyl("StemUpper", 1.4, ZTOP + 14 - 2.0, "Z", (0, 0, (2.0 + ZTOP + 14) / 2), M_STEM, seg=16); par(STEM_UP, STEMR)
COUP = cyl("StemCoupling", 2.4, 5.0, "Z", (0, 0, 0.5), M_BRASS, seg=16); par(COUP, STEMR)
glow(B_STEM, pulse(cue("stem") - 0.1, 2.5, hold=0.8, down=0.6))
VDISC = half_lathe("MainValve", [(0.0, ZSEAT - 3.4), (RB_IN + 0.2, ZSEAT - 3.4), (RB_IN + 0.2, ZSEAT), (0.0, ZSEAT)], M_RUBBER, M_RUBBER); par(VDISC, STEMR)
VPLATE = half_lathe("ValvePlate", [(0.0, ZSEAT - 5.2), (RB_IN - 0.6, ZSEAT - 5.2), (RB_IN - 0.6, ZSEAT - 3.4), (0.0, ZSEAT - 3.4)], M_BRASS, M_BRASS); par(VPLATE, STEMR)
glow(B_RUBBER, pulse(cue("valve") - 0.05, 2.0, hold=1.2, down=0.5) + pulse(cue("valve4") - 0.05, 2.0, hold=1.0, down=0.5))
# drain facing: a pad on the -x inner wall; covers the port when the valve is down (open)
DF = rbox("DrainFacing", -RB_IN, -RB_IN + 1.4, 0.0, 2.2, -2.6, 2.6, 0.4, M_DRAINF)
bake_loc(DF, lambda t: (0, 0, ZDRAIN + OPEN_D * (1 - drain_cover(t))))
glowc(B_DRAINF, [(0, 0.0, GREEN), (cue("drain") - 0.05, 0.0, RED), (cue("closes") - 0.1, 2.5, RED), (cue("so") + 0.6, 0.0, RED),
                 (cue("drain2") - 0.05, 0.0, GREEN), (cue("opens") - 0.05, 2.5, GREEN), (cue("opens") + 1.0, 0.0, GREEN)])
# pressure arrows under the valve (line pressure holds it shut)
ARROWS = []
for k, xk in enumerate((-4.5, 0.0, 4.5)):
    bm = bmesh.new(); add_arrow(bm, (xk, ZSEAT - 15.0), (0, 1), 8.0, 2.6, y=-0.8); a_ = mesh_obj(f"PressArrow{k}", bm, emit_mat(f"ArrowMat{k}", CYAN, 4.0)[0])
    bake_loc(a_, lambda t, k=k: (0, 0, 1.6 * math.sin(2 * math.pi * (t * 1.4 + k / 3))))
    windows(a_, [(cue("water3") - 0.1, cue("the11") - 0.1)]); ARROWS.append(a_)
# barrel water / air / ice (half columns, scaled)
def half_col(name, r, m_):
    bm = sweep_bm([Vector((0, 0, 0)), Vector((0, 0, 1))], [r, r], 32, cap=True); cut_front(bm, 0.0, fill=True)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
SHOEW = half_lathe("ShoeWater", [(0.0, ZSHOE0 + 1.0), (16.5, ZSHOE0 + 3), (19.6, -180), (19.4, ZSEAT - 0.2), (0.0, ZSEAT - 0.2)], M_WATER, M_WATER)
BW = half_col("BarrelWater", RB_IN - 0.15, M_WATER)
bake_loc(BW, lambda t: (0, 0, ZSEAT)); bake_scale(BW, lambda t: (1, 1, max(0.01, level(t) - ZSEAT)))
ICE = half_col("BarrelIce", RB_IN - 0.15, M_ICE); ICE.location = (0, 0, ZSEAT); ICE.scale = (1, 1, ZTOP + 10 - ZSEAT)
windows(ICE, [(cue("freeze") - 0.05, cue("a3") - 0.1)])
windows(BW, [(0.0, cue("freeze") - 0.05), (cue("a3") - 0.1, DUR)])
AIRC = half_col("BarrelAir", RB_IN - 0.2, M_AIR)
bake_loc(AIRC, lambda t: (0, 0, level(t))); bake_scale(AIRC, lambda t: (1, 1, max(0.01, ZTOP + 11 - level(t))))
ghost_keys(AIR_EM, AIR_MX, [(0, 0.0, (0.85, 0.95, 1.0)), (cue("empty") - 0.1, 0.0, (0.85, 0.95, 1.0)), (cue("empty") + 0.2, 0.07, (0.85, 0.95, 1.0)), (cue("inside") + 0.8, 0.02, (0.85, 0.95, 1.0)),
                            (cue("air") - 0.2, 0.02, (0.85, 0.95, 1.0)), (cue("air") + 0.1, 0.07, (1, 1, 1)), (cue("air") + 0.9, 0.02, (0.85, 0.95, 1.0)),
                            (cue("empty2") - 0.1, 0.02, (0.85, 0.95, 1.0)), (cue("empty2") + 0.2, 0.07, (1, 1, 1)), (cue("empty2") + 1.0, 0.02, (0.85, 0.95, 1.0)),
                            (cue("empty3") - 0.1, 0.02, (0.85, 0.95, 1.0)), (cue("empty3") + 0.2, 0.07, (1, 1, 1)), (cue("empty3") + 1.0, 0.02, (0.85, 0.95, 1.0))])
# what-if split: red crack on the upper barrel cut edge + a red pulse on the iron
CRACK = box("Crack", RB_OUT - 0.4, RB_OUT + 0.3, -0.5, 0.2, 6.0, 64.0, M_CRACK); par(CRACK, TOP)
glow(B_CRACK, [(0, 0.0), (cue("split") - 0.05, 0.0), (cue("split") + 0.1, 9.0), (cue("a3") - 0.2, 6.0), (cue("a3") - 0.1, 0.0)])
windows(CRACK, [(cue("split") - 0.1, cue("a3") - 0.1)])
glow(B_IRON, [(0, 0.0), (cue("fail") - 0.05, 0.0), (cue("fail") + 0.15, 1.5), (cue("a3") - 0.15, 1.2), (cue("a3") - 0.1, 0.0)])

# outlet jet: arcs of glowing beads out of the -x outlet (open), + Mantaflow jet on the laptop
JETM, JETB = mat("JetWater", (0.35, 0.65, 1.0), rough=0.05, emit_rgb=CYAN); JETB.inputs["Emission Strength"].default_value = 1.8
JET = []
jme = sphere_mesh("JetMesh", 1.6, 2)
for k in range(28):
    o = obj_from(f"Jet{k}", jme, JETM)
    def jp(t, k=k):
        u = ((t * 1.25) + k / 28) % 1.0; tt = u * 0.9
        return (-(RB_OUT + 13.0) - 260 * tt, -0.5 + 6 * math.sin(k * 1.7) * tt, 52.0 - 0.5 * 600 * tt * tt)
    bake_loc(o, jp); bake_scale(o, lambda t, jp=jp: ((1.0 if jp(t)[2] > 1.0 else 0.0),) * 3); windows(o, [JET_WIN]); JET.append(o)
FL_DOM = box("JetDomain", -260, -18, -40, 40, -10, 70, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("JetInflow", sphere_mesh("JetInMesh", 3.0), None, (-(RB_OUT + 12.0), 0, 52.0)); FL_IN.display_type = "WIRE"
fx.fluid_domain(FL_DOM, FL_IN, eff=[SW], res=96, start=F(JET_WIN[0]), end=F(min(JET_WIN[0] + 3.5, JET_WIN[1])), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try: FL_DOM.data.materials.append(JETM); windows(FL_DOM, [JET_WIN])
    except Exception as e: print("fluid material skipped", e)
# drain-out: drops from the drain channel into the gravel, the pit darkens (wet)
DROPS = []
dme = sphere_mesh("DrainDropMesh", 0.7, 1)
T_DR0, T_DR1 = cue("opens") + 0.2, cue("empty2") + 0.2
for k in range(10):
    o = obj_from(f"DrainDrop{k}", dme, JETM)
    def dp(t, k=k):
        u = ((t * 1.1) + k / 10) % 1.0
        return (-RB_OUT - 4.5 - 18 * u - 3 * math.sin(k), -0.8, ZDRAIN - 1.0 - 34 * u * u)
    bake_loc(o, dp); windows(o, [(T_DR0, T_DR1)]); DROPS.append(o)
DRAIN_EM = cyl("DrainEmitter", 1.2, 1.0, "X", (-RB_OUT - 4.4, -0.6, ZDRAIN), M_CLEAR, seg=8)
pmd = fx.particles(DRAIN_EM, "rain", F(T_DR0), F(T_DR1), count=120)
particle_mat(pmd, JETM, 0.35, -8.0, 14, 1.0)
windows(DRAIN_EM, [(T_DR0, T_DR1 + 0.5)])
EMITTERS = [DRAIN_EM]
# gravel pebbles on the pit's cut face (Geometry Nodes scatter)
PME = bpy.data.meshes.new("PebblePlane")
bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((-47, -0.2, -211), (-22.5, -0.2, -211), (-22.5, -0.2, -139), (-47, -0.2, -139))]; bm.faces.new(vs)
vs = [bm.verts.new(p) for p in ((22.5, -0.2, -211), (47, -0.2, -211), (47, -0.2, -139), (22.5, -0.2, -139))]; bm.faces.new(vs)
bm.to_mesh(PME); bm.free(); PSURF = obj_from("PebbleSurface", PME, M_CLEAR)
PEB = obj_from("Pebble", sphere_mesh("PebbleMesh", 0.85, 1), M_PEBBLE); PEB.scale = (1.0, 0.6, 0.75); PEB.location = (0, 0, -900)
fx.scatter(PSURF, PEB, density=0.2, scale_min=0.5, scale_max=1.3, seed=9)
# snowfall (particles, winter shots)
SNOWE = box("SnowEmitter", -300, 420, -260, 200, 330, 331, M_CLEAR)
pms = fx.particles(SNOWE, "rain", -240, FRAMES, count=2600)
particle_mat(pms, M_SNOWF, 0.55, -25.0, 240, 0.06)
windows(SNOWE, SNOW_WINS); EMITTERS.append(SNOWE)

# ================= bonus: a generic car snaps the top off at the breakaway flange =================
CAR = empty("Car")
CX0, CX1 = 640.0, 15.0
def car_x(t):
    t0 = cue("and6") - 0.2
    if t < t0: return 2000.0
    if t < T_HIT: return CX0 + (CX1 - CX0) * lin((t - t0) / (T_HIT - t0))
    return CX1 - 34.0 * (1 - math.exp(-(t - T_HIT) / 0.25))
bake_loc(CAR, lambda t: (car_x(t), -10.0, -15.0 + 15.0 * ease((150.0 - car_x(t)) / 60.0)))
def carpart(o): par(o, CAR); return o
carpart(rbox("CarBody", 0, 440, -88, 88, 14, 78, 12, M_CARBODY))
carpart(rbox("CarCabin", 110, 330, -78, 78, 70, 128, 16, M_CARBODY))
carpart(rbox("CarWindows", 120, 320, -80, 80, 82, 120, 10, M_CARGLASS))
for i, (wx, wy) in enumerate(((75, -84), (365, -84), (75, 84), (365, 84))):
    carpart(cyl(f"Wheel{i}", 32, 22, "Y", (wx, wy, 32), M_TIRE, seg=32))
windows(CAR, [(cue("and6") - 0.3, cue("valve4") - 0.1), (cue("no") - 0.1, cue("in3") - 0.1)])
# the upper part tips over from the flange (keyed fall) once hit
def top_rot(t):
    if t < T_HIT: return 0.0
    return -math.radians(92) * min(1.0, ((t - T_HIT) / 0.55) ** 2)
def top_xf(t):
    a = top_rot(t); pv = -(RB_OUT + 4.5)              # pivot on the flange's -x edge (R_y(a) P + loc = P)
    return (pv - pv * math.cos(a), 0.0, pv * math.sin(a))
STEM_UPB = cyl("StemUpperBroken", 1.4, ZTOP + 14 - 2.0, "Z", (0, 0, (2.0 + ZTOP + 14) / 2), M_STEM, seg=16); par(STEM_UPB, TOP)
windows(STEM_UPB, [(T_HIT, cue("in3") - 0.1)]); windows(STEM_UP, [(0.0, T_HIT), (cue("in3") - 0.1, DUR)])
# after the bonus beat the hydrant is whole again (reset at the warm-climate cut)
def top_reset(t): return t >= cue("in3") - 0.1
bake_rot(TOP, lambda t: (0, 0 if top_reset(t) else top_rot(t), 0)); bake_loc(TOP, lambda t: (0, 0, 0) if top_reset(t) else top_xf(t))
# breakaway debris: flange bolt pieces + chips (rigid body), held until the hit
DEBRIS = []
random.seed(21)
for k in range(8):
    a = math.pi * (0.15 + 0.7 * random.random())
    d_ = rbox(f"Debris{k}", -1.6, 1.6, -1.0, 1.0, -0.8, 0.8, 0.3, M_DEBRIS, seg=1)
    d_.location = ((RB_OUT + 3.0) * math.cos(a) * -1, -abs((RB_OUT + 3.0) * math.sin(a)) * 0.4, 1.5)
    d_.rotation_euler = (random.random(), random.random(), random.random()); DEBRIS.append(d_)
GROUND = box("DebrisGround", -260, 420, -260, 400, -1.0, 0.0, None); GROUND.hide_render = True; GROUND.display_type = "WIRE"
fx.rigid(DEBRIS, passive=[GROUND], mass=0.2, friction=0.7, bounce=0.2)
for i, d_ in enumerate(DEBRIS):
    windows_r(d_, [(T_HIT - 0.02, cue("in3") - 0.1)])
    try:
        d_.rigid_body.kinematic = True; d_.rigid_body.keyframe_insert("kinematic", frame=F(T_HIT) + 1)
        d_.rigid_body.kinematic = False; d_.rigid_body.keyframe_insert("kinematic", frame=F(T_HIT) + 2)
    except Exception as e: print("kinematic keys skipped", e)
try: scene.rigidbody_world.substeps_per_frame = 20
except Exception: pass
T_RIG0 = T_HIT

# ================= lights + world =================
fx.hdri("sunrise", strength=0.45, rotation_deg=120.0, show_background=True)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "0.6"))
SUN_O, SUN = area("Key", (-260, -320, 360), 260, 2.2e5 * LS, (0.80, 0.88, 1.0), (0, 0, 0))
area("Fill", (300, -300, 60), 200, 0.9e5 * LS, (0.75, 0.85, 1.0), (60, 0, -60))
area("Under", (40, -260, -200), 200, 1.0e5 * LS, (1.0, 0.92, 0.82), (20, 0, -160))
area("Rim", (0, 300, 260), 160, 0.5e5 * LS, (0.9, 0.9, 1.0), (0, 0, 40))
light_keys(SUN, [(0, 2.2e5 * LS), (WARM_WIN[0] - 0.05, 2.2e5 * LS), (WARM_WIN[0], 3.4e5 * LS), (WARM_WIN[1] - 0.05, 3.4e5 * LS), (WARM_WIN[1], 2.2e5 * LS)])
for t_, c_ in ((0, (0.80, 0.88, 1.0)), (WARM_WIN[0] - 0.05, (0.80, 0.88, 1.0)), (WARM_WIN[0], (1.0, 0.82, 0.58)), (WARM_WIN[1] - 0.05, (1.0, 0.82, 0.58)), (WARM_WIN[1], (0.80, 0.88, 1.0))):
    SUN.color = c_; SUN.keyframe_insert("color", frame=F(t_))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 50000
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-70, -340, 70), (0, 0, -5), 40),                                          # hook: snowy hydrant, push down into the section
    (cue("inside") + 0.3, (-50, -360, 10), (0, 0, -45), 40),
    (cue("frost") + 0.4, (-40, -400, -40), (10, 0, -80), 40),
    (cue("if"), (-40, -210, 70), (0, 0, 40), 50, "cut"),                             # what-if: freeze splits the barrel
    (cue("fail") + 0.6, (-30, -190, 64), (0, 0, 40), 50),
    (cue("a3"), (40, -600, -20), (110, 0, -90), 40, "cut"),                          # the main under the street
    (cue("pressure") + 0.3, (60, -560, -40), (120, 0, -100), 40),
    (cue("a4"), (150, -250, -140), (130, 0, -170), 50, "cut"),                       # along the branch to the base
    (cue("base") + 0.1, (30, -250, -140), (10, 0, -165), 50),
    (cue("where"), (-10, -400, -90), (0, 0, -110), 40, "cut"),                       # deep, where the soil doesn't freeze
    (cue("thats"), (16, -120, -150), (0, 0, -162), 50, "cut"),                      # main valve, pressure holds it shut
    (cue("shut") + 0.5, (12, -105, -152), (0, 0, -160), 50),
    (cue("the11"), (16, -280, -70), (0, 0, -70), 50, "cut"),                         # the barrel holds only air: tilt up
    (cue("air") + 0.4, (16, -250, 20), (0, 0, 30), 50),
    (cue("when2"), (40, -130, 112), (0, 0, 92), 50, "cut"),                          # the nut + wrench
    (cue("a5"), (20, -470, -30), (0, 0, -40), 40, "cut"),                            # stem drives the valve down
    (cue("down") - 0.3, (14, -120, -158), (0, 0, -165), 50, "cut"),                  # valve open
    (cue("water4"), (-90, -470, -10), (-50, 0, -20), 40, "cut"),                      # water up the barrel, out the outlet
    (cue("at"), (-46, -95, -140), (-13, 0, -146), 50, "cut"),                          # drain closes
    (cue("when3"), (10, -460, -40), (0, 0, -40), 40, "cut"),                          # shut: valve rises onto its seat
    (cue("onto") - 0.2, (14, -120, -152), (0, 0, -160), 50, "cut"),
    (cue("and5"), (-46, -95, -140), (-13, 0, -146), 50, "cut"),                        # drain opens
    (cue("the20"), (-50, -330, -90), (-10, 0, -90), 40, "cut"),                       # barrel empties into the gravel
    (cue("empty2") - 0.6, (-30, -430, -50), (0, 0, -60), 40),
    (cue("and6"), (-190, -560, 150), (90, 0, 10), 40, "cut"),                         # bonus: the car snaps the top off
    (cue("valve4") - 0.05, (16, -120, -150), (0, 0, -162), 50, "cut"),                # the valve stays shut
    (cue("no"), (-190, -560, 150), (60, 0, 0), 40, "cut"),                            # no geyser
    (cue("in3"), (-80, -330, 80), (0, 0, 10), 40, "cut"),                             # warm California: barrel full
    (cue("water6") + 0.3, (-60, -300, 40), (0, 0, -10), 40),
    (cue("did"), (-90, -460, 80), (0, 0, -20), 40, "cut"),                            # CTA
    (DUR, (-120, -560, 110), (0, 0, -20), 40),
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
    if T_HIT <= t < T_HIT + 0.35: l0 = l0 + Vector((1.5 * math.sin(60 * (t - T_HIT)) * math.exp(-(t - T_HIT) / 0.1), 0, 0))
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
FSTOP = float(arg("--fstop", "0.0012"))
bake_scalar(cam_d, "dof.aperture_fstop", [max(0.02, min(0.8, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
else: fx.bake_rigid(max(1, F(T_RIG0) - 5), min(FRAMES, F(cue("in3")) + 2))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)



# ================= export cues, events and projected anchors for the typography =================
AP = {"barrel": lambda t: (RB_OUT, 0, max(-140.0, min(70.0, cam_tgt[min(FRAMES - 1, int(round(t * FPS)))].z))), "barrelLow": (RB_OUT, 0, -70.0), "air": (0, 0, 20.0), "frost": (-60.0, -0.5, ZFROST), "frostR": (150.0, -0.5, ZFROST),
      "main": (XMAIN + RMAIN, 0, ZMAIN), "branch": lambda t: (max(20.0, min(XMAIN - 20, cam_tgt[min(FRAMES - 1, int(round(t * FPS)))].x)), 0, ZMAIN + RBR),
      "valve": lambda t: (RB_IN, 0, ZSEAT - 2 + stem_dz(t)), "seat": (RB_IN + 0.4, 0, ZSEAT + 1.2), "stem": lambda t: (1.4, 0, -60 + stem_dz(t)),
      "nut": (0, 0, ZTOP + 18.0), "outlet": (-(RB_OUT + 10.0), 0, 56.0), "drain": (-RB_OUT - 2.0, 0, ZDRAIN), "gravel": (-34.0, -0.3, -150.0),
      "flange": (RB_OUT + 4.5, 0, -1.0), "car": lambda t: (car_x(t) + 60, -98, 60), "hydrant": (RB_OUT + 2.0, 0, 40.0)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "fill_whatif": round(cue("sat") - 0.2, 3), "freeze": round(cue("freeze"), 3), "split": round(cue("split"), 3),
          "wrench": RR(cue("turn") - 0.3, T_OPEN1), "open": RR(T_OPEN0, T_OPEN1), "rise": RR(T_OPEN1 - 0.6, T_OPEN1 + 0.5), "jet": RR(*JET_WIN), "drain_close": round(cue("closes"), 3),
          "shut": RR(T_SHUT0, T_SHUT1), "seat": round(T_SHUT1, 3), "drain_open": round(cue("opens"), 3), "drain_out": RR(T_DR0, T_DR1),
          "car": RR(cue("and6") - 0.2, T_HIT), "hit": round(T_HIT, 3), "topple_land": round(T_HIT + 0.55, 3), "warm": RR(*WARM_WIN)}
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
