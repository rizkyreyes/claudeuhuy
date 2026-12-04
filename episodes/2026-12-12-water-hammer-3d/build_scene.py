# Why your pipes bang (3d-60): "When your washer stops filling, the water inside your wall hits a closed valve like a hammer."
# Laundry wall cut open between the studs (cut plane y = 0 through the pipe axis; studs, plate, subfloor and joists kept y >= 0 where
# they would hide the pipe; camera at -y). A 1/2-inch copper cold line comes along under the floor (through a joist), turns up at an
# elbow, rises between two studs past a coupling and a loose pipe strap, reaches a tee and turns left to the washer valve. Hose to a
# generic washer on the left (top-right corner cut open: its inlet solenoid valve, plunger snaps down = the quick close).
# Water = a half-cylinder core inside the half-cut pipe; its shader reads s (distance along the line from the valve, per segment)
# and shows flow streaks (cyan, moving toward the valve) and the shock (a red band at s = Sc(t), amplitude A(t), slow motion).
# The pipe (rig) jumps sideways into the stud face (= the bang, dust puff); fittings flash red; a leak drips from the coupling onto the
# plate (wet stain). Old fix: capped air chamber above the tee (air glows, bubbles dissolve, stub fills). New fix: sealed piston
# arrestor (O-ring piston, air above, water below; the surge lifts the piston, air squeezes, the wave dies).
# Illustrative, 1 unit = 1 cm, motion slowed down (the real wave crosses this pipe in about a thousandth of a second).
# Generic parts, no brand, no text, no people.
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
# ================= water-hammer-3d: set, motion, shock =================
# =====================================================================================================
COPPER_RGB = (0.80, 0.42, 0.22)
PX, PR = 34.0, 1.5            # cold riser x, pipe outer radius (1/2-inch copper, drawn a bit fat to read)
WR = 1.18                      # water core radius
ZT, ZE = 100.0, -14.0          # tee height, elbow height
XV = 14.0                      # washer valve x (end of the top branch)
XB = 150.0                     # bottom run goes off to the right (to the supply)
STUD_FACE = 38.7               # left face of the stud at x = 40.6
CONTACT = STUD_FACE - PR - PX  # 3.6 cm of free play before the pipe hits the wood
ZS = 60.0                      # loose strap height
ZC = 18.0                      # coupling (the leak) height
L_TOP, L_RISE = PX - XV, ZT - ZE          # 20, 114
L_ELB = L_TOP + L_RISE                    # s of the elbow = 134
L_ALL = L_ELB + (XB - PX)

T_OLD, T_NEW = cue("older"), cue("today")
T_SNAP = cue("snaps") + 0.15
FLOW_WINS = [(0.0, cue("closed")), (cue("fills"), T_SNAP)]

# ---------- flow velocity (streak phase) and the shock (Sc, A) ----------
def flow_v(t):
    """streak speed (cm/s of pattern) toward the valve; slow-motion decay after the washer valve snaps."""
    v = 0.0
    for t0, t1 in FLOW_WINS:
        if t0 - 0.3 <= t <= t1: v = max(v, 38.0 * ease((t - t0 + 0.3) / 0.6) if t0 > 0 else 38.0)
    if T_SNAP < t < cue("piles"):                      # the column keeps coming (slowed down) and piles up
        v = max(v, 38.0 * (1 - ease((t - T_SNAP) / (cue("piles") - T_SNAP))) * 0.55)
    return v
FLOW_P = integ(flow_v)
def flowP(t): return FLOW_P[min(FRAMES - 1, int(round(t * FPS)))]

def tri(u):
    """0..1..0 triangle wave of u (period 2)."""
    u = u % 2.0; return u if u <= 1 else 2 - u
HITS = []   # (t0, one-way time, passes, decay, A0, L, start_at_valve)
HITS.append((cue("valve") - 0.15, 0.55, 4, 0.62, 1.0, L_ELB))                 # hook
HITS.append((cue("shock"), 0.75, 3, 0.62, 0.9, L_ELB))                       # "that bang is a shock wave"
HITS.append((cue("jumps") - 0.45, 0.42, 5, 0.75, 0.9, L_ELB))                # the pipe jumps / slams / bang
HITS.append((cue("surge"), 0.85, 3, 0.7, 0.9, L_ELB))                        # strains the joints and fittings
T_RACE0, T_RACE1 = cue("races") - 0.1, cue("elbow")
T_BOUNCE1 = cue("fades") + 0.5
def shock(t):
    """(Sc, A): centre of the red band along s, its strength 0..1."""
    best = (0.0, 0.0)
    # the main slow-motion beat: pile-up at the valve, race down, bounce, fade
    if cue("piles") - 0.2 <= t < T_RACE0: best = (0.0, 0.25 + 0.75 * ease((t - cue("piles") + 0.2) / (cue("spikes") + 0.4 - cue("piles"))))
    elif T_RACE0 <= t < T_RACE1: best = (L_ELB * ease((t - T_RACE0) / (T_RACE1 - T_RACE0)) ** 1.0, 1.0)
    elif T_RACE1 <= t < T_BOUNCE1:
        u = (t - T_RACE1) / 0.55; best = (L_ELB * (1 - tri(u)), max(0.0, 1.0 - 0.85 * (t - T_RACE1) / (T_BOUNCE1 - T_RACE1)))
    for t0, Tl, n, dec, A0, L in HITS:
        if t0 <= t < t0 + n * Tl:
            u = (t - t0) / Tl; k = int(u); A = A0 * dec ** k * min(1.0, (t0 + n * Tl - t) / 0.25)
            if A > best[1]: best = (L * tri(u), A)
    # air chamber: the pulse reaches the tee and is cushioned (weak, short)
    tc = cue("cushions") - 0.4
    if tc <= t < tc + 1.4:
        u = (t - tc) / 0.35; A = 0.8 * 0.45 ** int(u)
        if A > best[1]: best = (L_TOP * tri(u), A)
    # arrestor: valve -> tee, then swallowed
    ta = cue("surge2") - 0.2
    if ta <= t < cue("pushes") + 0.9:
        p = (t - ta) / (cue("pushes") + 0.2 - ta)
        A = 0.9 if p < 1 else max(0.0, 0.9 * (1 - (t - cue("pushes") - 0.2) / 0.7))
        if A > best[1]: best = (L_TOP * min(1.0, p), A)
    return best
SC_VALS = [shock(t) for t in TS]
SC_KEYS = [(t, v[0]) for t, v in zip(TS, SC_VALS)]
A_KEYS = [(t, v[1]) for t, v in zip(TS, SC_VALS)]
P_KEYS = [(t, flowP(t)) for t in TS]
def thin(keys, eps=1e-4):
    out = []
    for i, (t, v) in enumerate(keys):
        if i == 0 or i == len(keys) - 1 or abs(v - keys[i - 1][1]) > eps or abs(v - keys[i + 1][1]) > eps: out.append((t, v))
    return out
SC_KEYS, A_KEYS, P_KEYS = thin(SC_KEYS), thin(A_KEYS), thin(P_KEYS)

# ---------- pipe jump (x offset of the rig): decaying swings, clamped at the stud face ----------
JUMPS = [(cue("hammer"), 1.0), (cue("shakes"), 0.6), (cue("jumps"), 1.0), (cue("slams"), 1.0), (cue("bang2"), 1.0), (cue("surge"), 0.35)]
def jump_raw(t):
    x = 0.0
    for t0, a in JUMPS:
        if t0 - 0.12 <= t < t0 + 1.4:
            u = t - (t0 - 0.12); x += a * 5.2 * math.sin(2 * math.pi * u / 0.24) * math.exp(-u / 0.32)
    return x
def jump(t): return max(-CONTACT * 0.6, min(CONTACT, jump_raw(t)))
JX = [jump(t) for t in TS]
IMPACTS = []
for i in range(1, FRAMES):
    if JX[i] >= CONTACT - 1e-3 and JX[i - 1] < CONTACT - 1e-3: IMPACTS.append(round(TS[i], 3))

# ================= materials =================
M_COPPER, B_COPPER = mat("Copper", COPPER_RGB, rough=0.22, metallic=1.0, emit_rgb=RED)
M_COPCUT, B_COPCUT = mat("CopperCut", (0.95, 0.62, 0.42), rough=0.35, metallic=0.6, emit_rgb=(1, 1, 1)); B_COPCUT.inputs["Emission Strength"].default_value = 0.15
M_FIT, B_FIT = mat("Fitting", (0.72, 0.38, 0.20), rough=0.28, metallic=1.0, emit_rgb=RED)
M_HOTPIPE, B_HOT = mat("CopperHot", COPPER_RGB, rough=0.25, metallic=1.0, emit_rgb=RED)
M_STEEL, B_STEEL = mat("Steel", (0.70, 0.71, 0.74), rough=0.25, metallic=1.0, emit_rgb=RED)
M_STRAP, B_STRAP = mat("Strap", (0.78, 0.78, 0.80), rough=0.3, metallic=1.0, emit_rgb=RED)
M_RUBBER = mat("Hose", (0.04, 0.04, 0.045), rough=0.55)[0]
M_WASHER, B_WASHER = mat("WasherShell", (0.93, 0.94, 0.95), rough=0.25, emit_rgb=CYAN)
M_WASHDARK = mat("WasherDark", (0.08, 0.09, 0.10), rough=0.2)[0]
M_GLASS = glass_mat("DoorGlass", (0.80, 0.86, 0.92), 0.05)[0]
M_COIL, B_COIL = mat("Coil", (0.72, 0.35, 0.12), rough=0.35, metallic=1.0, emit_rgb=GOLD)
M_PLUNG, B_PLUNG = mat("Plunger", (0.62, 0.64, 0.68), rough=0.22, metallic=1.0, emit_rgb=CYAN)
M_SOLBODY = mat("SolenoidBody", (0.18, 0.18, 0.20), rough=0.4)[0]
M_HANDLE_B = mat("HandleBlue", (0.10, 0.30, 0.85), rough=0.35)[0]
M_HANDLE_R = mat("HandleRed", (0.85, 0.12, 0.10), rough=0.35)[0]
M_BRASS, B_BRASS = mat("Brass", (0.85, 0.62, 0.28), rough=0.25, metallic=1.0, emit_rgb=CYAN)
M_DRYW, B_DRYW = mat("Drywall", (0.30, 0.33, 0.37), rough=0.85, noise=0.4)
M_DRYCUT = mat("DrywallCut", (0.95, 0.95, 0.93), rough=0.9)[0]
M_PAINT = mat("WallPaint", (0.42, 0.50, 0.56), rough=0.7)[0]
M_TILE = tiles("FloorTile", (0.55, 0.56, 0.58), (0.50, 0.51, 0.53), 0.03, plane="XY")
M_BACKD, B_BACKD = mat("Backdrop", (0.015, 0.02, 0.035), rough=0.9, emit_rgb=(0.04, 0.09, 0.16)); B_BACKD.inputs["Emission Strength"].default_value = 0.6
M_ORING, B_ORING = mat("ORing", (0.75, 0.08, 0.06), rough=0.4, emit_rgb=RED)
M_PISTON, B_PISTON = mat("Piston", (0.55, 0.57, 0.60), rough=0.25, metallic=1.0, emit_rgb=CYAN)
M_ARR, B_ARR = mat("ArrestorShell", (0.80, 0.81, 0.84), rough=0.2, metallic=1.0, emit_rgb=CYAN)
M_DUST = mat("DustMote", (0.62, 0.52, 0.40), rough=0.9)[0]
M_DROP, B_DROP = mat("Drop", (0.45, 0.75, 1.0), rough=0.05, emit_rgb=BLUE); B_DROP.inputs["Emission Strength"].default_value = 1.5
M_BUB, B_BUB = emit_mat("Bubble", (0.92, 0.97, 1.0), 2.5)
M_SCREW = mat("Screw", (0.35, 0.36, 0.38), rough=0.3, metallic=1.0)[0]
M_CLEAR = ghost_mat("Clear", (0, 0, 0), alpha=0.0)[0]
WET_KEYS = hard([(0, -6.0), (cue("leak") - 0.2, -6.0), (cue("older") - 0.3, 9.0), (T_OLD + 0.6, 9.0), (T_OLD + 0.9, -6.0)])
M_PLATE, B_PLATE = stain_mat("Plate", (0.80, 0.62, 0.38), (0.36, 0.24, 0.12), (0.36, 0.24, 0.12), (PX, 0, 3.8), (1, 1, 0.8), WET_KEYS,
                             [(0, -9.0)], grain=("X", 0.25))
M_STUD = stain_mat("Stud", (0.82, 0.64, 0.40), (0.4, 0.3, 0.2), (0.4, 0.3, 0.2), (0, 0, -999), (1, 1, 1), [(0, -9.0)], [(0, -9.0)], grain=("Z", 0.22))[0]
M_PLY = stain_mat("Plywood", (0.70, 0.52, 0.30), (0.4, 0.3, 0.2), (0.4, 0.3, 0.2), (0, 0, -999), (1, 1, 1), [(0, -9.0)], [(0, -9.0)], grain=("X", 0.9))[0]
M_JOIST = stain_mat("Joist", (0.76, 0.58, 0.35), (0.4, 0.3, 0.2), (0.4, 0.3, 0.2), (0, 0, -999), (1, 1, 1), [(0, -9.0)], [(0, -9.0)], grain=("Y", 0.25))[0]
M_WOODCUT = mat("WoodCut", (0.88, 0.72, 0.48), rough=0.8, noise=0.3)[0]

def water_mat(name, axis, sign, off):
    """water core: s = off + sign * pos[axis] (object coords = rest pose); flow streaks + the shock band."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    b.inputs["Base Color"].default_value = (0.03, 0.16, 0.50, 1); b.inputs["Roughness"].default_value = 0.08
    b.inputs["Coat Weight"].default_value = 0.6
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    s = MATH(nt, "ADD", MATH(nt, "MULTIPLY", sep.outputs[axis], float(sign)), float(off))
    P = VALUE(nt, name + "P", P_KEYS); Sc = VALUE(nt, name + "Sc", SC_KEYS); A = VALUE(nt, name + "A", A_KEYS)
    # streaks: fract((s + P) / 9) -> thin bright bands (flow toward the valve = s decreasing => pattern moves with +P)
    fr = MATH(nt, "FRACT", MATH(nt, "DIVIDE", MATH(nt, "ADD", s, P), 9.0))
    band = MATH(nt, "POWER", MATH(nt, "SUBTRACT", 1.0, MATH(nt, "ABSOLUTE", MATH(nt, "SUBTRACT", MATH(nt, "MULTIPLY", fr, 2.0), 1.0))), 6.0)
    V = VALUE(nt, name + "Vel", thin([(t, min(1.0, flow_v(t) / 38.0)) for t in TS]))
    streak = MATH(nt, "MULTIPLY", band, V)
    # shock band: A * max(0, 1 - ((s - Sc) / 9)^2)  (+ a wider soft halo)
    d = MATH(nt, "DIVIDE", MATH(nt, "SUBTRACT", s, Sc), 9.0)
    core = MATH(nt, "MAXIMUM", MATH(nt, "SUBTRACT", 1.0, MATH(nt, "MULTIPLY", d, d)), 0.0)
    d2 = MATH(nt, "DIVIDE", d, 3.0)
    halo = MATH(nt, "MAXIMUM", MATH(nt, "SUBTRACT", 1.0, MATH(nt, "MULTIPLY", d2, d2)), 0.0)
    sh = MATH(nt, "MULTIPLY", MATH(nt, "ADD", core, MATH(nt, "MULTIPLY", halo, 0.35)), A, clamp=True)
    col = mix_rgb(nt, sh, CYAN, (1.0, 0.12, 0.06))
    L.new(col, b.inputs["Emission Color"])
    L.new(MATH(nt, "ADD", MATH(nt, "ADD", 0.12, MATH(nt, "MULTIPLY", streak, 3.0)), MATH(nt, "MULTIPLY", sh, 3.0)), b.inputs["Emission Strength"])
    return m, b

# ================= the room =================
box("Backdrop", -2000, 2000, 700, 710, -1500, 1500, M_BACKD)
# finished floor (tile) in front of the wall only where the washer stands; on the right the floor is cut at y = 0 (section)
box("FloorTileL", -140, -2, -140, 0, -1.0, 0.0, M_TILE)
box("SubfloorL", -140, -2, -140, 0, -3.0, -1.0, M_PLY)
box("FloorTileR", -140, 170, 0, 9, -1.0, 0.0, M_TILE).data.materials.append(M_WOODCUT)
SUBF = box("SubfloorR", -140, 170, 0, 9, -3.0, -1.0, M_PLY)
for i, xj in enumerate((-61.0, -20.4, 20.4, 61.0, 101.6, 142.2)):
    j = box(f"Joist{i}", xj - 1.9, xj + 1.9, 0, 120, -27.0, -3.0, M_JOIST)
    if xj > 0:
        hc = cyl(f"JoistHole{i}", PR + 0.9, 8, "X", (xj, 0, ZE), None); hc.hide_render = True; hc.display_type = "WIRE"; boolean(j, hc)
box("RimFloorBack", -140, 170, 9, 12, -27.0, 0.0, M_JOIST)
# wall: studs (2x4: 3.8 x 8.9), bottom plate, back drywall, painted face; front drywall is cut away (a strip stays on the right)
for i, xs in enumerate((-40.6, 0.0, 40.6, 81.2)):
    box(f"Stud{i}", xs - 1.9, xs + 1.9, -4.45, 4.45, 3.8, 240, M_STUD)
PLATE = box("BottomPlate", -60, 120, 0.0, 4.45, 0.0, 3.8, M_PLATE)
box("BottomPlateL", -60, -2, -4.45, 0.0, 0.0, 3.8, M_PLATE)
pc = cyl("PlateHole", PR + 0.5, 12, "Z", (PX, 0, 1.9), None); pc.hide_render = True; pc.display_type = "WIRE"; boolean(PLATE, pc)
pc2 = cyl("SubHole", PR + 0.5, 12, "Z", (PX, 0, -1.5), None); pc2.hide_render = True; pc2.display_type = "WIRE"; boolean(SUBF, pc2)
box("BackDrywall", -60, 120, 4.45, 5.75, 0, 240, M_DRYW)
box("FrontDrywallL", -140, -42.5, -5.75, -4.45, 0, 240, M_PAINT)
box("FrontDrywallR", 83.1, 170, -5.75, -4.45, 0, 240, M_PAINT).data.materials.append(M_DRYCUT)
box("WallLeft", -140, -60, -4.45, 5.75, 0, 240, M_PAINT)
box("WallRight", 120, 170, -4.45, 5.75, 0, 240, M_PAINT)
BLOCK = box("Blocking", 1.9, 38.7, 1.6, 4.45, ZS - 4.5, ZS + 4.5, M_STUD)
box("Header", -60, 120, -4.45, 4.45, 240, 244, M_STUD)
# the cover panel (drywall over the bay) that slides away in the hook
COVER = box("CoverDrywall", -42.5, 83.1, -5.75, -4.45, 0, 240, M_PAINT)
T_REVEAL = 0.35
bake_loc(COVER, lambda t: (0, 0, -250.0 * ease((t - T_REVEAL) / 0.8)))
windows(COVER, [(0.0, T_REVEAL + 0.8)])

# ================= the copper line (rig jumps in x) =================
RIG = empty("PipeRig")
bake_loc(RIG, lambda t: (jump(t), 0, 0))
def seg_pipe(name, p0, p1, r, m_, cutm, parent, seg=28):
    """straight half pipe (y >= 0) between two points, wall 0.12, with copper cut faces."""
    bm = sweep_bm([Vector(p0), Vector(p1)], [r, r], seg, cap=False); cut_front(bm, 0.0, fill=False)
    o = mesh_obj(name, bm, [m_, cutm]); solidify(o, 0.14)
    try: o.modifiers["Solid"].material_offset_rim = 1
    except Exception: pass
    try: o.data.shade_smooth()
    except Exception: pass
    o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); return o
def seg_water(name, p0, p1, axis, sign, off, parent):
    bm = sweep_bm([Vector(p0), Vector(p1)], [WR, WR], 24, cap=True); cut_front(bm, 0.0, fill=True)
    m_, b_ = water_mat(name + "Mat", axis, sign, off)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); return o, b_
# segments: top branch (valve -> tee), riser (tee -> elbow), bottom run (elbow -> supply)
seg_pipe("PipeTop", (XV + 2.5, 0, ZT), (PX - 1.8, 0, ZT), PR, M_COPPER, M_COPCUT, RIG)
seg_pipe("PipeRise", (PX, 0, ZT - 1.8), (PX, 0, ZE + 1.8), PR, M_COPPER, M_COPCUT, RIG)
seg_pipe("PipeRun", (PX + 1.8, 0, ZE), (XB + 40, 0, ZE), PR, M_COPPER, M_COPCUT, RIG)
W_TOP = seg_water("WaterTop", (XV + 2.0, 0, ZT), (PX, 0, ZT), "X", 1, -XV, RIG)
W_RISE = seg_water("WaterRise", (PX, 0, ZT), (PX, 0, ZE), "Z", -1, L_TOP + ZT, RIG)
W_RUN = seg_water("WaterRun", (PX, 0, ZE), (XB + 40, 0, ZE), "X", 1, L_ELB - PX, RIG)
# fittings: full (not cut) copper sleeves, flash red when the shock passes them
FITS = []
def fitting(name, loc, axis, length=3.6, r=PR + 0.32):
    o = cyl(name, r, length, axis, loc, M_FIT, parent=RIG, seg=28)
    try: o.data.shade_smooth()
    except Exception: pass
    FITS.append(o); return o
fitting("TeeRun", (PX, 0, ZT), "X", 4.2); fitting("TeeBranch", (PX, 0, ZT - 0.6), "Z", 4.6)
fitting("ElbowA", (PX, 0, ZE + 0.6), "Z", 3.2); fitting("ElbowB", (PX + 0.6, 0, ZE), "X", 3.2)
ELB = rbox("ElbowBody", PX - PR - 0.4, PX + 2.4, -PR - 0.4, PR + 0.4, ZE - PR - 0.4, ZE + 2.4, 0.9, M_FIT); par(ELB, RIG); FITS.append(ELB)
fitting("Coupling", (PX, 0, ZC), "Z", 3.4)
fitting("CouplingRun", (96.0, 0, ZE), "X", 3.4)
S_FIT = {"tee": L_TOP, "coupling": L_TOP + (ZT - ZC), "elbow": L_ELB, "run": L_ELB + 96.0 - PX}
def fit_glow(s_at):
    def f(t):
        sc, a = shock(t)
        if cue("surge") - 0.5 < t < cue("over") or (cue("shock") < t < cue("strapped")):
            return 6.0 * a * max(0.0, 1 - abs(sc - s_at) / 12.0)
        return 0.0
    return f
B_FIT_KEYS = thin([(t, max(fit_glow(s)(t) for s in S_FIT.values())) for t in TS], 1e-3)
glow(B_FIT, B_FIT_KEYS)
# cap on the tee top (before the air chamber exists) / cap of the air chamber
CAP0 = cyl("TeeCap", PR + 0.32, 1.6, "Z", (PX, 0, ZT + 3.2), M_FIT, parent=RIG, seg=28); windows(CAP0, [(0.0, T_OLD - 0.3)])
# the washer valve (brass body + blue handle, hose outlet pointing down-left)
VBODY = rbox("ValveBody", XV - 2.6, XV + 2.6, -2.2, 2.2, ZT - 2.6, ZT + 2.6, 0.6, M_BRASS); par(VBODY, RIG)
VSTEM = cyl("ValveStem", 0.5, 4.0, "Y", (XV, -3.6, ZT + 0.6), M_BRASS, parent=RIG)
VH = rbox("ValveHandle", XV - 3.2, XV + 3.2, -6.4, -5.2, ZT - 0.4, ZT + 1.6, 0.4, M_HANDLE_B); par(VH, RIG)
VOUT = cyl("ValveOutlet", 1.1, 3.0, "Z", (XV, 0, ZT - 3.8), M_BRASS, parent=RIG)
# hot line (static, red handle) for context: x = 6 riser, its own valve
seg_pipe("HotRise", (6.0, 2.2, ZT + 4), (6.0, 2.2, -27), PR, M_HOTPIPE, M_COPCUT, None)
rbox("HotValve", 6.0 - 2.4, 6.0 + 2.4, -2.0, 2.2, ZT + 1.6, ZT + 6.4, 0.6, M_BRASS)
rbox("HotHandle", 6.0 - 3.0, 6.0 + 3.0, -6.0, -4.8, ZT + 3.0, ZT + 5.0, 0.4, M_HANDLE_R)
# loose pipe strap at ZS (one screw backed out): a band across the front of the pipe
STRAP = rbox("Strap", PX - 2.4, PX + 2.4, -PR - 0.5, -PR - 0.1, ZS - 0.9, ZS + 0.9, 0.15, M_STRAP)
EAR = rbox("StrapEar", PX - 7.0, PX - 2.2, -0.4, 1.6, ZS - 0.9, ZS + 0.9, 0.15, M_STRAP)
EAR2 = rbox("StrapEar2", PX + 2.2, PX + 4.4, -0.6, 1.2, ZS - 0.9, ZS + 0.9, 0.15, M_STRAP)
glow(B_STRAP, pulse(cue("strapped") - 0.1, 3.0, hold=0.9, down=0.5))
# the strap rides with the pipe, loosely (half the jump)
for o_ in (STRAP, EAR2): bake_loc(o_, lambda t: (0.6 * jump(t), 0, 0))
# two screws that fall out of the loose strap (rigid body) onto the plate
SCREWS = []
for k, (sx, sz) in enumerate(((PX - 5.6, ZS + 0.2), (PX + 3.6, ZS - 0.3))):
    sc_ = cyl(f"Screw{k}", 0.35, 2.6, "Y", (sx, -1.2, sz), M_SCREW, seg=10); SCREWS.append(sc_)
SCREW_FLOOR = box("ScrewFloor", -60, 120, -6, 4.45, 3.3, 3.8, None); SCREW_FLOOR.hide_render = True; SCREW_FLOOR.display_type = "WIRE"
fx.rigid(SCREWS, passive=[SCREW_FLOOR], mass=0.01, friction=0.6, bounce=0.25)
T_SCREW = cue("strapped") + 0.1
for i, sc_ in enumerate(SCREWS):
    windows_r(sc_, [(cue("if") - 0.2, cue("older"))])
    try:
        sc_.rigid_body.kinematic = True; sc_.rigid_body.keyframe_insert("kinematic", frame=F(T_SCREW + 0.25 * i) + 1)
        sc_.rigid_body.kinematic = False; sc_.rigid_body.keyframe_insert("kinematic", frame=F(T_SCREW + 0.25 * i) + 2)
    except Exception as e: print("kinematic keys skipped", e)
try: scene.rigidbody_world.substeps_per_frame = 20
except Exception: pass
# dust puff at the stud where the pipe hits (particles, on each impact)
PUFF = cyl("PuffEmitter", 0.8, 3.0, "Z", (STUD_FACE - 0.2, -0.5, ZS + 6), M_CLEAR, seg=8)
pm = fx.particles(PUFF, "dust", F(cue("hammer") - 0.2), F(cue("surge") + 1.0), count=260)
particle_mat(pm, M_DUST, 0.16, 20.0, 40, 0.08)
windows(PUFF, [(cue("hammer") - 0.3, cue("joints"))])
EMITTERS = [PUFF]

# ================= the leak at the coupling (drips onto the plate, wet stain; Mantaflow trickle on the laptop) =================
LEAK = cyl("LeakEmitter", 0.4, 0.6, "Z", (PX - 1.4, -0.4, ZC - 1.2), M_CLEAR, seg=8)
pm2 = fx.particles(LEAK, "rain", F(cue("leak") - 0.1), F(T_OLD), count=70)
particle_mat(pm2, M_DROP, 0.22, -2.0, 18, 1.0)
windows(LEAK, [(cue("leak") - 0.2, T_OLD + 0.2)]); EMITTERS.append(LEAK)
DRIPS = []
for k in range(3):
    d_ = obj_from(f"Drip{k}", sphere_mesh(f"DripMesh{k}", 0.32), M_DROP); DRIPS.append(d_)
    tk = cue("leak") + 0.35 * k
    def dz(t, tk=tk):
        if t < tk: return ZC - 1.6
        u = max(0.0, (t - tk) % 1.05 - 0.4)
        return max(4.1, ZC - 1.6 - 0.5 * 120.0 * u * u)
    bake_loc(d_, lambda t, dz=dz: (PX - 1.4 + jump(t), -0.6, dz(t)))
    windows(d_, [(tk, T_OLD)])
FL_DOM = box("LeakDomain", PX - 6, PX + 4, -4, 4, 3.8, ZC + 2, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("LeakInflow", sphere_mesh("LeakInMesh", 0.5), None, (PX - 1.5, -0.5, ZC - 1.0)); FL_IN.display_type = "WIRE"
T_FL0, T_FL1 = cue("leak") - 0.1, cue("leak") + 2.4
fx.fluid_domain(FL_DOM, FL_IN, eff=[PLATE], res=48, start=F(T_FL0), end=F(T_FL1), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try: FL_DOM.data.materials.append(M_DROP); windows(FL_DOM, [(T_FL0, T_FL1 + 0.3)])
    except Exception as e: print("fluid material skipped", e)
# construction dust on the bottom plate and the subfloor section (Geometry Nodes scatter)
DSURF_ME = bpy.data.meshes.new("DustPlane")
bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((-58, 0.3, 3.82), (118, 0.3, 3.82), (118, 4.2, 3.82), (-58, 4.2, 3.82))]; bm.faces.new(vs)
bm.to_mesh(DSURF_ME); bm.free(); DSURF = obj_from("DustSurface", DSURF_ME, M_CLEAR)
SPECK = obj_from("Speck", sphere_mesh("SpeckMesh", 0.12, 1), M_DUST); SPECK.location = (0, 0, -500)
fx.scatter(DSURF, SPECK, density=0.35, scale_min=0.5, scale_max=1.6, seed=5)

# ================= old fix: capped air chamber above the tee =================
AC_Z0, AC_Z1 = ZT + 2.0, ZT + 28.0
AC = seg_pipe("AirChamber", (PX, 0, AC_Z0), (PX, 0, AC_Z1), PR, M_COPPER, M_COPCUT, RIG)
AC_CAP = cyl("AirChamberCap", PR + 0.32, 1.6, "Z", (PX, 0, AC_Z1 + 0.5), M_FIT, parent=RIG, seg=28)
def ac_level(t):
    """water height inside the chamber (cm above AC_Z0)."""
    tc = cue("cushions")
    h = 3.0
    if tc - 0.3 <= t < tc + 1.6: h += 7.0 * math.exp(-(t - tc + 0.3) / 0.5) * abs(math.sin(2 * math.pi * (t - tc + 0.3) / 0.7)) if t > tc - 0.3 else 0
    if t >= cue("dissolves"): h = max(h, 3.0 + 23.0 * ease((t - cue("dissolves")) / (cue("up3") + 0.4 - cue("dissolves"))))
    return min(26.0, h)
def half_col(name, r, m_):
    bm = sweep_bm([Vector((0, 0, 0)), Vector((0, 0, 1))], [r, r], 24, cap=True); cut_front(bm, 0.0, fill=True)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
M_ACW, B_ACW = mat("ChamberWater", (0.10, 0.35, 0.80), rough=0.08, emit_rgb=CYAN); B_ACW.inputs["Emission Strength"].default_value = 0.8
M_AIR, AIR_EM, AIR_MX = ghost_mat("Air", (0.85, 0.95, 1.0), alpha=0.35)
ACW = half_col("ChamberWaterCol", WR, M_ACW); ACA = half_col("ChamberAirCol", WR, M_AIR)
for o_, fn in ((ACW, lambda t: (jump(t) + PX, 0, AC_Z0)), (ACA, lambda t: (jump(t) + PX, 0, AC_Z0 + ac_level(t)))): bake_loc(o_, fn)
bake_scale(ACW, lambda t: (1, 1, max(0.01, ac_level(t))))
bake_scale(ACA, lambda t: (1, 1, max(0.01, 26.0 - ac_level(t) - 0.2)))
ghost_keys(AIR_EM, AIR_MX, [(T_OLD, 0.35, (0.85, 0.95, 1.0)), (cue("cushions") - 0.1, 0.35, (0.85, 0.95, 1.0)), (cue("cushions") + 0.2, 0.7, (1.0, 1.0, 1.0)),
                            (cue("cushions") + 1.0, 0.35, (0.85, 0.95, 1.0))])
CH_WIN = [(T_OLD - 0.3, T_NEW - 0.1)]
for o_ in (AC, AC_CAP, ACW, ACA): windows(o_, CH_WIN)
BUBS = []
random.seed(11)
for k in range(7):
    b_ = obj_from(f"Bubble{k}", sphere_mesh(f"BubMesh{k}", 0.22 + 0.08 * random.random()), M_BUB); BUBS.append(b_)
    tb = cue("dissolves") - 0.1 + 0.28 * k; xo = random.uniform(-0.4, 0.4)
    def bz(t, tb=tb):
        lv = ac_level(t); top = AC_Z0 + lv + 0.6
        return top - 9.0 * ease((t - tb) / 1.2)
    bake_loc(b_, lambda t, bz=bz, xo=xo: (PX + xo + jump(t), -0.25, bz(t)))
    bake_scale(b_, lambda t, tb=tb: (max(0.01, 1 - ease((t - tb - 0.8) / 0.5)),) * 3)
    windows(b_, [(tb, min(tb + 1.35, T_NEW - 0.1))])

# ================= new fix: sealed piston arrestor =================
AR_Z0, AR_Z1, AR_R = ZT + 3.0, ZT + 25.0, 2.3
ARR = revolve("ArrestorShell", tube_prof(AR_R - 0.25, AR_R, AR_Z0, AR_Z1), M_ARR, ang=math.pi, seg=48, loc=(PX, 0, 0), sec_mat=M_COPCUT)
ARR.rotation_euler = (0, 0, 0)
ARR_CAPT = revolve("ArrestorTop", [(0.0, AR_Z1), (AR_R, AR_Z1), (AR_R, AR_Z1 + 0.9), (0.0, AR_Z1 + 0.9)], M_ARR, ang=math.pi, seg=48, loc=(PX, 0, 0), sec_mat=M_COPCUT)
ARR_NECK = seg_pipe("ArrestorNeck", (PX, 0, ZT + 1.8), (PX, 0, AR_Z0 + 0.4), PR, M_COPPER, M_COPCUT, None)
ARR_BASE = revolve("ArrestorBase", [(PR, AR_Z0 - 0.6), (AR_R, AR_Z0 - 0.2), (AR_R, AR_Z0 + 0.4), (PR, AR_Z0 + 0.4)], M_ARR, ang=math.pi, seg=48, loc=(PX, 0, 0), sec_mat=M_COPCUT)
for o_ in (ARR, ARR_CAPT, ARR_BASE): par(o_, RIG)
par(ARR_NECK, RIG)
ZP0 = AR_Z0 + 7.0
def zp(t):
    tp = cue("pushes") - 0.1
    if t < tp: return ZP0
    if t < tp + 0.5: return ZP0 + 4.5 * ease((t - tp) / 0.5)
    if t < cue("dies"): return ZP0 + 4.5 - 1.5 * ease((t - tp - 0.5) / (cue("dies") - tp - 0.5))
    return ZP0 + 3.0 - 3.0 * ease((t - cue("dies")) / 0.9)
PIST = revolve("Piston", [(0.0, -1.2), (AR_R - 0.3, -1.2), (AR_R - 0.3, 1.2), (0.0, 1.2)], M_PISTON, ang=math.pi, seg=48, sec_mat=M_COPCUT)
OR1 = torus("ORing1", AR_R - 0.42, 0.22, M_ORING, (0, 0, -0.55), 40, 10)
OR2 = torus("ORing2", AR_R - 0.42, 0.22, M_ORING, (0, 0, 0.55), 40, 10)
for o_ in (OR1, OR2):
    bm = bmesh.new(); bm.from_mesh(o_.data); cut_front(bm, 0.0, fill=True); bm.to_mesh(o_.data); bm.free(); o_.parent = PIST; o_.matrix_parent_inverse = Matrix.Identity(4)
bake_loc(PIST, lambda t: (PX + jump(t), 0, zp(t)))
M_ARW, B_ARW = mat("ArrWater", (0.10, 0.35, 0.80), rough=0.08, emit_rgb=CYAN); B_ARW.inputs["Emission Strength"].default_value = 0.8
glow(B_ARW, pulse(cue("pushes") - 0.2, 1.8, base=0.8, hold=0.4, down=0.8))
M_AAIR, AAIR_EM, AAIR_MX = ghost_mat("ArrAir", (0.85, 0.95, 1.0), alpha=0.18)
ARW = half_col("ArrWaterCol", AR_R - 0.28, M_ARW); ARA = half_col("ArrAirCol", AR_R - 0.28, M_AAIR)
bake_loc(ARW, lambda t: (PX + jump(t), 0, AR_Z0 + 0.3)); bake_scale(ARW, lambda t: (1, 1, max(0.01, zp(t) - 1.2 - AR_Z0 - 0.3)))
bake_loc(ARA, lambda t: (PX + jump(t), 0, zp(t) + 1.2)); bake_scale(ARA, lambda t: (1, 1, max(0.01, AR_Z1 - zp(t) - 1.2)))
ghost_keys(AAIR_EM, AAIR_MX, [(T_NEW, 0.18, (0.85, 0.95, 1.0)), (cue("air3") - 0.1, 0.18, (0.85, 0.95, 1.0)), (cue("air3") + 0.2, 0.32, (1.0, 1.0, 1.0)),
                              (cue("locked") + 0.6, 0.18, (0.85, 0.95, 1.0)), (cue("squeezes") - 0.3, 0.18, (0.85, 0.95, 1.0)), (cue("squeezes") + 0.1, 0.42, (1.0, 1.0, 1.0)),
                              (cue("dies") + 0.6, 0.18, (0.85, 0.95, 1.0))])
glow(B_ORING, pulse(cue("piston") - 0.1, 3.0, hold=0.8, down=0.5))
ARR_WIN = [(T_NEW - 0.1, DUR)]
for o_ in (ARR, ARR_CAPT, ARR_NECK, ARR_BASE, PIST, ARW, ARA): windows(o_, ARR_WIN)
glow(B_ARR, pulse(cue("sealed") - 0.1, 1.2, hold=0.6, down=0.6))

# ================= the washer (left) and its inlet solenoid valve =================
WX0, WX1, WY0, WY1, WZ1 = -102.0, -44.0, -66.0, -8.0, 86.0
WSH = rbox("WasherShell", WX0, WX1, WY0, WY1, 0.0, WZ1, 1.6, M_WASHER)
WCUT = box("WasherCut", -66.0, -40.0, -36.0, -4.0, 62.0, 90.0, None); WCUT.hide_render = True; WCUT.display_type = "WIRE"; boolean(WSH, WCUT)
WSH.data.materials.append(M_WASHDARK)
door = cyl("WasherDoorRing", 17.0, 2.0, "Y", ((WX0 + WX1) / 2, WY0 - 0.6, 42.0), M_STEEL, seg=48)
cyl("WasherDoorGlass", 14.5, 2.4, "Y", ((WX0 + WX1) / 2, WY0 - 0.8, 42.0), M_GLASS, seg=48)
cyl("WasherDrumDark", 14.0, 1.0, "Y", ((WX0 + WX1) / 2, WY0 + 1.2, 42.0), M_WASHDARK, seg=48)
rbox("WasherPanel", WX0 + 2, WX1 - 2, WY0 - 1.2, WY0 + 6, 72.0, 84.0, 0.8, M_WASHDARK)
cyl("WasherKnob", 3.0, 1.6, "Y", (WX0 + 12, WY0 - 1.8, 78.0), M_STEEL, seg=32)
# solenoid valve in the cut corner: body, coil, plunger (snaps down = shut), inlet nipple to the hose
SOL = (-52.0, -16.0, 74.0)
rbox("SolBody", SOL[0] - 3.2, SOL[0] + 3.2, SOL[1] - 2.6, SOL[1] + 2.6, SOL[2] - 3.0, SOL[2] + 1.0, 0.4, M_SOLBODY)
COIL = revolve("SolCoil", tube_prof(1.3, 2.6, SOL[2] + 1.0, SOL[2] + 6.0), M_COIL, ang=math.pi, seg=40, loc=(SOL[0], SOL[1], 0), sec_mat=M_COPCUT)
PLG = cyl("SolPlunger", 0.9, 5.0, "Z", (0, 0, 0), M_PLUNG, seg=24)
def plunger_z(t):
    for t0, t1 in FLOW_WINS:
        if t0 - 0.2 <= t < t1: return SOL[2] + 4.6
    return SOL[2] + 2.0
PZ = [plunger_z(t) for t in TS]
bake_loc(PLG, lambda t: (SOL[0], SOL[1] - 0.5, PZ[min(FRAMES - 1, int(round(t * FPS)))] ))
glow(B_PLUNG, pulse(T_SNAP - 0.05, 3.5, hold=0.4, down=0.5)); glow(B_COIL, pulse(cue("valve3") - 0.1, 2.0, hold=0.8, down=0.5))
cyl("SolInlet", 1.0, 6.0, "X", (SOL[0] + 6.0, SOL[1], SOL[2] - 1.0), M_BRASS, seg=20)
# hose: from the valve outlet down and left into the washer's back, through the cut corner
HOSE_PTS = [(XV, -0.5, ZT - 5.2), (XV - 1, -4, ZT - 18), (XV - 10, -10, 82), (-20, -14, 76), (-36, -16, 73), (SOL[0] + 9.0, SOL[1], SOL[2] - 1.0)]
tube("Hose", HOSE_PTS, 1.15, M_RUBBER, seg=16)
SOLW = Path(chaikin([Vector(p) for p in HOSE_PTS[2:]], 2))
M_FB, B_FB = mat("FlowBead", (0.2, 0.5, 1.0), emit_rgb=CYAN); B_FB.inputs["Emission Strength"].default_value = 3.0
SOL_BEADS = beads("SolFlow", SOLW, 8, 0.55, M_FB, [(cue("when2") - 0.1, T_SNAP)], 24.0)
# drywall dust motes in the light (scatter-free particles not needed; keep the set clean)

# ================= lights + world =================
fx.hdri("studio", strength=0.18, rotation_deg=40.0, show_background=False)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "0.45"))
area("Key", (-150, -260, 200), 200, 1.7e5 * LS, (1.0, 0.92, 0.82), (10, 0, 60))
area("Fill", (190, -220, 60), 160, 0.8e5 * LS, (0.75, 0.85, 1.0), (30, 0, 40))
area("Rim", (40, 200, 220), 120, 0.4e5 * LS, (1.0, 0.85, 0.65), (30, 0, 80))
area("Low", (60, -140, -60), 120, 0.5e5 * LS, (0.95, 0.95, 1.0), (40, 0, -12))
area("WashTop", (-70, -60, 160), 80, 0.25e5 * LS, (1.0, 0.95, 0.9), (-52, -16, 74))
area("Bay", (20, -70, 70), 60, 0.25e5 * LS, (1.0, 0.90, 0.75), (20, 0, 60))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 30000
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-24, -330, 92), (2, 0, 64), 40),                                     # hook: washer + wall, push in
    (cue("closed") - 0.15, (14, -230, 80), (18, 0, 64), 40),
    (cue("closed") - 0.1, (30, -78, 104), (22, 0, 99), 50, "cut"),                 # the closed valve, the shock starts
    (cue("hammer") + 0.6, (32, -70, 100), (24, 0, 98), 50),
    (cue("that"), (52, -255, 50), (36, 0, 46), 50, "cut"),                         # the whole riser: shock wave, pipes shake
    (cue("pipes") + 0.5, (48, -240, 50), (36, 0, 46), 50),
    (cue("copper") - 0.2, (70, -95, -6), (36, 0, -8), 50, "cut"),                             # copper line: from the elbow up the bay
    (cue("valve2") - 0.2, (48, -120, 92), (26, 0, 90), 50),
    (cue("when2"), (-40, -300, 70), (-18, 0, 60), 42, "cut"),                       # the washer fills, the column rushes
    (cue("it") + 0.2, (-24, -270, 66), (-6, 0, 60), 42),
    (cue("then"), (-28, -58, 118), (-52, -16, 74), 50, "cut"),                      # inside the washer: the solenoid snaps shut
    (cue("second") + 0.3, (-34, -50, 112), (-52, -16, 75), 50),
    (cue("water3"), (60, -175, 70), (32, 0, 66), 50, "cut"),                       # the column can't stop
    (cue("gently") + 0.4, (48, -120, 92), (26, 0, 94), 50),
    (cue("it2"), (30, -68, 104), (22, 0, 100), 50, "cut"),                         # piles up at the valve
    (cue("spikes") + 0.6, (28, -60, 102), (21, 0, 100), 50),
    (cue("races") - 0.15, (58, -265, 40), (38, 0, 32), 45, "cut"),   # races down, elbow, bounces
    (cue("elbow"), (64, -250, 38), (38, 0, 32), 45),
    (cue("if"), (50, -62, 64), (36, 0, 60), 50, "cut"),                            # loose strap, pipe jumps into the stud
    (cue("jumps") - 0.2, (46, -46, 62), (37, 0, 60), 50),
    (cue("thats"), (60, -150, 60), (36, 0, 56), 50, "cut"),                        # that's the bang
    (cue("surge") - 0.4, (40, -70, 16), (34, 0, 12), 50, "cut"),                          # joints and fittings strain
    (cue("over"), (44, -58, 14), (34, 0, 10), 50),
    (cue("leak") + 0.4, (42, -50, 13), (34, 0, 10), 50),
    (cue("older"), (52, -92, 112), (34, 0, 110), 50, "cut"),                       # old fix: air chamber
    (cue("dissolves") - 0.2, (46, -66, 116), (34, 0, 114), 50),
    (cue("today"), (54, -100, 110), (32, 0, 108), 50, "cut"),                      # new fix: piston arrestor
    (cue("piston") - 0.2, (44, -56, 114), (34, 0, 112), 50),
    (cue("surge2") - 0.3, (46, -60, 112), (34, 0, 110), 50),
    (cue("wave2") - 0.4, (60, -170, 80), (32, 0, 76), 50, "cut"),   # the wave dies, no bang
    (cue("do"), (-26, -330, 92), (-12, 0, 62), 40, "cut"),                         # CTA
    (DUR, (-34, -380, 100), (-14, 0, 64), 40),
]
SHOTS.sort(key=lambda s: s[0])
def ev(p, t): return Vector(p(t)) if callable(p) else Vector(p)
cam_loc, cam_tgt, cam_lens = [], [], []
def cam_shake(t):
    s = 0.0
    for ti in IMPACTS:
        if ti <= t < ti + 0.4: s += 0.5 * math.exp(-(t - ti) / 0.12) * math.sin(2 * math.pi * (t - ti) / 0.07)
    return s
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = ev(SHOTS[k][1], t), ev(SHOTS[k][2], t), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        l0, g0, n0 = l0.lerp(ev(SHOTS[k + 1][1], t), u), g0.lerp(ev(SHOTS[k + 1][2], t), u), n0 + (SHOTS[k + 1][3] - n0) * u
    sh_ = cam_shake(t); l0 = l0 + Vector((sh_, 0, 0.6 * sh_))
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
else: fx.bake_rigid(max(1, F(T_SCREW) - 5), min(FRAMES, F(cue("older")) + 2))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)


# ================= export cues, events and projected anchors for the typography =================
J = lambda p: (lambda t: (p[0] + jump(t), p[1], p[2]))
AP = {"pipeCam": lambda t: (PX + jump(t), 0, max(ZE + 4, min(ZT - 4, cam_tgt[min(FRAMES - 1, int(round(t * FPS)))].z))), "valve": J((XV, -2.2, ZT + 2.6)), "tee": J((PX, 0, ZT)), "elbow": J((PX + 1.0, 0, ZE)), "copper": J((PX, 0, 40.0)),
      "studL": (0.0, -4.45, 75.0), "studR": (40.6, -4.45, 75.0), "strap": lambda t: (PX + 0.6 * jump(t), -1.4, ZS), "hit": (STUD_FACE, -2.0, ZS),
      "coupling": J((PX, 0, ZC)), "leak": (PX - 1.4, -0.6, 6.0), "solenoid": (SOL[0], SOL[1] - 1.0, SOL[2] + 3.0), "washer": ((WX0 + WX1) / 2, WY0, 60.0),
      "chamber": J((PX, 0, AC_Z0 + 18.0)), "chamberW": J((PX, 0, AC_Z0 + 2.0)), "air": lambda t: (PX + jump(t), 0, (zp(t) + AR_Z1) / 2),
      "piston": lambda t: (PX + AR_R + jump(t), 0, zp(t)), "arrestor": J((PX + AR_R, 0, AR_Z1 - 2.0)), "hose": (XV - 10, -10, 82),
      "front": lambda t: (PX + jump(t), 0, ZT - max(0.0, min(L_RISE, shock(t)[0] - L_TOP))) if shock(t)[0] >= L_TOP else (XV + shock(t)[0] + jump(t), 0, ZT)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
# when the shock passes each fitting (for the strain ticks) and the hit list (for the bangs)
fit_pass = []
for i in range(1, FRAMES):
    a0, a1 = SC_VALS[i - 1], SC_VALS[i]
    if a1[1] > 0.3:
        for nm, s_ in S_FIT.items():
            if (a0[0] - s_) * (a1[0] - s_) <= 0 and a0[0] != a1[0]: fit_pass.append([round(TS[i], 3), nm])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "reveal": round(T_REVEAL, 3), "flow": [RR(a, b) for a, b in FLOW_WINS],
          "snap": round(T_SNAP, 3), "impacts": IMPACTS, "pile": RR(cue("piles"), T_RACE0), "race": RR(T_RACE0, T_RACE1), "bounce": RR(T_RACE1, T_BOUNCE1),
          "hits": [RR(t0, t0 + n * Tl) for t0, Tl, n, dec, A0, L in HITS], "fit_pass": fit_pass, "strap_glow": round(cue("strapped"), 3),
          "screws": [round(T_SCREW + 0.25 * i, 3) for i in range(2)], "leak": RR(cue("leak"), T_OLD), "chamber": RR(T_OLD - 0.3, T_NEW - 0.1),
          "cushion": round(cue("cushions"), 3), "bubbles": RR(cue("dissolves") - 0.1, cue("up3") + 0.4), "arrestor": round(T_NEW, 3),
          "piston_up": round(cue("pushes") - 0.1, 3), "squeeze": round(cue("squeezes"), 3), "wave_dies": round(cue("dies"), 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", {k: v for k, v in events.items() if k != "fit_pass"}, "DUR", DUR, "FRAMES", FRAMES)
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
