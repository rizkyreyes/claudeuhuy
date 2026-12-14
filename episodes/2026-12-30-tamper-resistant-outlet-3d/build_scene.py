# Why new outlets are so hard to plug in (3d-106): "New outlets aren't hard to plug in by accident."
# Two stations, cut between: (R) a living-room wall at the origin: drywall, baseboard, wood floor, rug with toy blocks (GN scatter),
# the hero duplex tamper-resistant outlet at 30 cm (x-ray upper face, gold shutters behind the slots, embossed "TR", a brass contact
# behind the hot slot), an old outlet without shutters wearing a plastic cap (pulled out, falls: rigid + dust), 3 more TR outlets.
# A black plug jams (angled) in the hook and seats straight at the end; a bobby pin stops at the shutter of ONE slot.
# (G) a giant section of one receptacle at x = GX, scale 10, face up, front half cut away: face with two slots (lifts + settles),
# shutter plate with two openings and two slanted ramps, return spring, the stop it jams on, brass contact jaws, housing;
# a plug with two blades (straight: ramps slide the shutter, blades reach the contacts; angled: one blade first, the plate tips + jams),
# a paperclip in one slot (plate tips + jams). Simplified, one common cam/ramp design; illustrative, 1 unit = 1 cm. No brand, no people.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu]
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--bake-fluid]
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




# =====================================================================================================
# ================= tamper-resistant-outlet-3d (3d-106) ===============================================
# =====================================================================================================
try: fx.extensions()
except Exception as e: print("[fx] extensions skipped", e)
def iv(t, a, b): return a <= t < b
def smooth_step(t, t0, d): return ease((t - t0) / d) if d > 0 else (1.0 if t >= t0 else 0.0)
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
def clamp01(x): return max(0.0, min(1.0, x))
def xray_mat(name, rgb, rough=0.35):
    """Principled mixed with Transparent; returns (mat, bsdf, fac socket). fac 0 = solid, 1 = clear."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*GOLD, 1); b.inputs["Emission Strength"].default_value = 0.0
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.0
    L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m, b, mx.inputs[0]

# ---------------- materials ----------------
M_WALL = mat("Drywall", (0.80, 0.78, 0.74), rough=0.85, noise=0.4)[0]
M_FLOOR = mat("WoodFloor", (0.42, 0.27, 0.15), rough=0.45, noise=0.05)[0]
M_BASE = mat("Baseboard", (0.93, 0.93, 0.91), rough=0.4)[0]
M_RUG = mat("Rug", (0.38, 0.46, 0.55), rough=0.95, noise=1.5)[0]
M_DARK = mat("Cavity", (0.015, 0.015, 0.017), rough=0.8)[0]
M_BRASS, B_BRASS = mat("Brass", (0.85, 0.62, 0.30), rough=0.28, metallic=1.0, emit_rgb=CYAN)
M_BRASSG, B_BRASSG = mat("BrassGiant", (0.85, 0.62, 0.30), rough=0.25, metallic=1.0, emit_rgb=CYAN)
M_BLADE = mat("PlugBlade", (0.86, 0.66, 0.36), rough=0.22, metallic=1.0)[0]
M_RUBBER = mat("PlugRubber", (0.03, 0.03, 0.035), rough=0.55)[0]
M_PIN = mat("BobbyPin", (0.10, 0.08, 0.07), rough=0.35, metallic=1.0)[0]
M_CLIP = mat("Paperclip", (0.78, 0.80, 0.83), rough=0.18, metallic=1.0)[0]
M_SHR, B_SHR = mat("ShutterReal", (0.95, 0.55, 0.15), rough=0.4, emit_rgb=GOLD)
M_TR, B_TR = mat("TRText", (0.80, 0.80, 0.78), rough=0.45, emit_rgb=GOLD)
M_FACEX, B_FACEX, FAC_X = xray_mat("FaceXray", (0.95, 0.95, 0.93))
M_FACE = mat("OutletFace", (0.95, 0.95, 0.93), rough=0.32)[0]
M_CAP = mat("PlasticCap", (0.97, 0.97, 0.95), rough=0.3)[0]
M_BACKDROP = mat("Backdrop", (0.035, 0.04, 0.05), rough=0.9)[0]
M_GFACE = mat("GiantFace", (0.93, 0.93, 0.91), rough=0.35)[0]
M_GHOUSE = mat("GiantHousing", (0.55, 0.56, 0.58), rough=0.5)[0]
M_GSH, B_GSH = mat("GiantShutter", (0.95, 0.62, 0.22), rough=0.35, emit_rgb=GOLD)
M_RAMP, B_RAMP = mat("GiantRamp", (0.98, 0.70, 0.28), rough=0.3, emit_rgb=GOLD)
M_SPR, B_SPR = mat("Spring", (0.75, 0.77, 0.80), rough=0.2, metallic=1.0, emit_rgb=GOLD)
M_STOP, B_STOP = mat("Stop", (0.45, 0.46, 0.48), rough=0.4, emit_rgb=RED)
M_TOY = [mat(f"Toy{i}", c, rough=0.35)[0] for i, c in enumerate([(0.9, 0.2, 0.15), (0.15, 0.45, 0.9), (0.95, 0.8, 0.15), (0.2, 0.7, 0.3)])]

# ---------------- room (station R, origin) ----------------
box("Wall", -320, 320, 0, 12, 0, 260, M_WALL)
FLOOR = box("Floor", -320, 320, -300, 12, -2, 0, M_FLOOR)
box("Baseboard", -320, 320, -1.2, 0, 0, 9, M_BASE)
RUG = box("Rug", -95, 95, -150, -35, 0, 0.6, M_RUG)
# toy blocks: one instance per colour, scattered with Geometry Nodes
for i, m_ in enumerate(M_TOY):
    tb = box(f"ToyBlock{i}", -1.8, 1.8, -1.8, 1.8, 0, 3.6, m_); tb.location = (0, 0, -500)
    try: tb.data.shade_smooth()
    except Exception: pass
    bv = tb.modifiers.new("bev", "BEVEL"); bv.width = 0.3; bv.segments = 2
    TOP = box(f"RugTop{i}", -90 + i * 45, -45 + i * 45, -140, -45, 0.6, 0.61, M_RUG)
    fx.scatter(TOP, tb, density=0.0016 + 0.0004 * i, scale_min=0.8, scale_max=1.3, seed=11 + i)

PLATE_MATS = {}
def real_outlet(name, cx, cz, tr=True, xray=False):
    pm, pb = mat(f"Plate_{name}", (0.95, 0.95, 0.93), rough=0.32, emit_rgb=GOLD); PLATE_MATS[name] = pb
    plate = box(f"{name}Plate", cx - 3.5, cx + 3.5, -0.35, 0, cz - 5.7, cz + 5.7, pm)
    bm = bmesh.new()
    for dz in (1.95, -1.95): add_box(bm, cx - 1.72, cx + 1.72, -1.0, 0.2, cz + dz - 1.52, cz + dz + 1.52)
    pcut = mesh_obj(f"{name}PlateCut", bm, M_DARK); pcut.hide_render = True; pcut.hide_viewport = True
    bo = plate.modifiers.new("faces", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.object = pcut
    bv = plate.modifiers.new("bev", "BEVEL"); bv.width = 0.15; bv.segments = 3
    out = {"plate": plate}
    for k, dz in (("up", 1.95), ("lo", -1.95)):
        fz = cz + dz
        face = box(f"{name}Face_{k}", cx - 1.7, cx + 1.7, -0.75, -0.35, fz - 1.5, fz + 1.5, M_FACEX if (xray and k == "up") else M_FACE)
        bv = face.modifiers.new("bev", "BEVEL"); bv.width = 0.12; bv.segments = 3
        bm = bmesh.new()
        add_box(bm, cx - 0.735, cx - 0.535, -1.0, -0.1, fz - 0.075, fz + 0.775)      # neutral (taller), left
        add_box(bm, cx + 0.535, cx + 0.735, -1.0, -0.1, fz + 0.0, fz + 0.70)        # hot, right
        add_cyl(bm, 0.24, 0.9, "Y", (cx, -0.55, fz - 0.75), seg=20)                  # ground hole
        cut = mesh_obj(f"{name}Cut_{k}", bm, M_DARK); cut.hide_render = True; cut.hide_viewport = True
        bo = face.modifiers.new("slots", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.object = cut
        face.modifiers.move(len(face.modifiers) - 1, 0)
        box(f"{name}Cav_{k}", cx - 1.6, cx + 1.6, -0.12, 0.0, fz - 1.4, fz + 1.4, M_DARK)
        if tr:
            out[f"sh_{k}"] = box(f"{name}Shutter_{k}", cx - 1.0, cx + 1.0, -0.34, -0.2, fz - 0.6, fz + 0.95, M_SHR)
        else:
            for x0 in (-0.80, 0.47):
                box(f"{name}Contact_{k}{x0}", cx + x0, cx + x0 + 0.33, -0.2, -0.12, fz - 0.2, fz + 0.9, M_BRASS)
        out[f"face_{k}"] = face
    if tr:
        cu = bpy.data.curves.new(f"{name}TR", "FONT"); cu.body = "TR"; cu.size = 0.55; cu.extrude = 0.025; cu.align_x = "CENTER"; cu.align_y = "CENTER"
        to = bpy.data.objects.new(f"{name}TR", cu); CL.objects.link(to); to.data.materials.append(M_TR)
        to.location = (cx, -0.37, cz); to.rotation_euler = (math.radians(90), 0, 0); out["tr"] = to
    for dz in (5.0, -5.0):                                                           # cover-plate screws
        s = cyl(f"{name}Screw{dz}", 0.28, 0.12, "Y", (cx, -0.4, cz + dz), M_FACE, seg=20)
        box(f"{name}ScrewSlot{dz}", cx - 0.22, cx + 0.22, -0.48, -0.44, cz + dz - 0.03, cz + dz + 0.03, M_DARK)
    return out
HERO = real_outlet("Hero", 0, 30, tr=True, xray=True)
OLD = real_outlet("Old", -60, 30, tr=False)
OTHERS = [real_outlet(f"O{i}", x, 30) for i, x in enumerate((-115, 60, 115))]
# a brass contact right behind the hero's upper hot slot (the 120 V the hairpin can't reach)
HOTC = box("HeroHotContact", 0.42, 0.88, -0.19, -0.13, 31.85, 32.75, M_BRASS)
HUZ, HLZ = 31.95, 28.05

# timing (video time, all from words)
T_JAM = 1.05
T_PIN = cue("cant") - 0.05
T_CAPPOP = cue("pulled")
T_CAPREL = T_CAPPOP + 0.30
T_SEAT_R = cue("evenly") + 0.10
XRAY = [(cue("behind") + 0.1, cue("youll") - 0.2), (cue("a11") - 0.02, cue("so3") - 0.1)]
keyval(FAC_X, [(0, 0.0)] + sum([[(a - 0.01, 0.0), (a + 0.35, 0.86), (b - 0.2, 0.86), (b, 0.0)] for a, b in XRAY], []))
glow(B_SHR, [(0, 0.0), (XRAY[0][0] + 0.2, 0.0), (XRAY[0][0] + 0.6, 1.3), (T_PIN - 0.02, 1.3), (T_PIN + 0.02, 1.3), (XRAY[0][1], 1.3), (XRAY[0][1] + 0.05, 0.0),
             (XRAY[1][0] + 0.2, 0.0), (XRAY[1][0] + 0.5, 1.3), (XRAY[1][1] - 0.1, 1.3), (XRAY[1][1], 0.0)])
glowc(B_SHR, [(0, 0.0, GOLD), (T_PIN - 0.03, 1.3, GOLD), (T_PIN + 0.03, 3.0, RED), (T_PIN + 0.9, 1.3, GOLD)])
glow(B_BRASS, [(0, 0.0), (cue("hundred") - 0.05, 0.0), (cue("hundred") + 0.25, 2.5), (cue("youll") - 0.2, 2.5), (cue("youll"), 0.0)])
glow(B_TR, [(0, 0.0)] + pulse(cue("t"), 2.2, hold=cue("behind2") - cue("t") - 0.9, down=0.4) + [(cue("follow") - 0.01, 0.0), (cue("more"), 2.4), (DUR, 2.4)])
LIGHTUP = [("O0", cue("since")), ("Hero", cue("thousand")), ("O1", cue("national")), ("O2", cue("required"))]
for nm, t0 in LIGHTUP: glow(PLATE_MATS[nm], [(0, 0.0), (t0 - 0.02, 0.0), (t0 + 0.15, 5.0), (cue("and5") - 0.2, 5.0), (cue("and5"), 0.0)])

# ---------- bobby pin into ONE slot (upper receptacle, hot slot) ----------
bm = bmesh.new()
add_seg(bm, (0, 0, 0), (0, -5.2, 0), 0.05, seg=10); add_seg(bm, (0, 0, 0.26), (0, -5.2, 0.26), 0.05, seg=10)
for i in range(8):
    a0, a1 = math.pi * i / 8, math.pi * (i + 1) / 8
    add_seg(bm, (0, -5.2 - 0.13 * math.sin(a0), 0.13 - 0.13 * math.cos(a0)), (0, -5.2 - 0.13 * math.sin(a1), 0.13 - 0.13 * math.cos(a1)), 0.05, seg=10)
PIN = mesh_obj("BobbyPin", bm, M_PIN)
PIN_Y = PW([(cue("its"), -9.0), (T_PIN, -0.36), (T_PIN + 0.12, -0.55), (T_PIN + 0.3, -0.38), (cue("youll") + 0.3, -0.38)])
bake_loc(PIN, lambda t: (0.635, PIN_Y(t), HUZ + 0.12))
windows(PIN, [(cue("its") - 0.05, cue("youll") + 0.05)])

# ---------- the real plug (hook jam + final seat), lower receptacle ----------
PLUGR = empty("PlugReal")
bm = bmesh.new(); add_box(bm, -1.45, 1.45, -3.0, -0.0, -1.15, 1.15)
pb_ = mesh_obj("PlugRBody", bm, M_RUBBER, parent=PLUGR); bv = pb_.modifiers.new("bev", "BEVEL"); bv.width = 0.35; bv.segments = 4
for x in (-0.635, 0.635):
    box(f"PlugRBlade{x}", x - 0.08, x + 0.08, -0.2, 1.6, -0.32 + (0.0 if x > 0 else -0.04), 0.32 + (0.0 if x > 0 else 0.04), M_BLADE, parent=PLUGR)
cord = poly_obj("PlugRCord", chaikin([(0, -2.8, 0), (0, -6, -0.4), (0, -9, -2.5), (0, -11, -8), (0, -12, -22), (0, -13, -40)], 3), 0.38, M_RUBBER, seg=12); par(cord, PLUGR)
R_Y = PW([(0, -12.0), (T_JAM, -2.05), (1.30, -2.22), (1.45, -2.05), (1.85, -2.25), (2.0, -2.05), (cue("behind") + 0.04, -2.05),   # hook hold until just after the cut (was 3.3 s; 13 Dec promise line moved "Behind")
         
          (T_SEAT_R - 0.55, -5.0), (T_SEAT_R, -0.75), (DUR, -0.75)])
bake_loc(PLUGR, lambda t: (0.0, R_Y(t), HLZ + 0.35))
bake_fn(PLUGR, "rotation_euler", 2, lambda t: math.radians(11.0) if t < cue("behind") + 0.14 else 0.0)
windows(PLUGR, [(0, cue("behind") + 0.06), (T_SEAT_R - 0.6, DUR)])

# ---------- the old outlet's plastic cap (pulled out, falls: rigid) ----------
bm = bmesh.new(); add_box(bm, -1.15, 1.15, -0.3, 0.0, -0.8, 0.8)
for x in (-0.635, 0.635): add_box(bm, x - 0.07, x + 0.07, 0.0, 0.9, -0.15, 0.45)
CAP = mesh_obj("PlasticCap", bm, M_CAP); bv = CAP.modifiers.new("bev", "BEVEL"); bv.width = 0.12; bv.segments = 2
CAP.location = (-60, -0.75, HUZ)
key(CAP, "location", 1); key(CAP, "location", F(T_CAPPOP - 0.05))
CAP.location = (-60, -2.2, HUZ + 0.2); key(CAP, "location", F(T_CAPREL), interp="LINEAR")
CAPFLOOR = box("CapFloorCol", -90, -30, -40, 0, -2, 0.0, M_FLOOR); CAPFLOOR.hide_render = True
CAPWALL = box("CapWallCol", -90, -30, 0, 4, 0, 60, M_WALL); CAPWALL.hide_render = True
fx.rigid([CAP], passive=[CAPFLOOR, CAPWALL], mass=0.01, friction=0.6, bounce=0.35)
try:
    CAP.rigid_body.kinematic = True; CAP.rigid_body.keyframe_insert("kinematic", frame=1)
    CAP.rigid_body.keyframe_insert("kinematic", frame=F(T_CAPREL) - 1)
    CAP.rigid_body.kinematic = False; CAP.rigid_body.keyframe_insert("kinematic", frame=F(T_CAPREL))
    for o_ in (CAPFLOOR, CAPWALL): o_.rigid_body.collision_margin = 0.02
    CAP.rigid_body.collision_margin = 0.02
except Exception as e: print("[fx] cap kinematic skipped", e)
DUSTE = box("CapDustEmitter", -64, -56, -9, -3, 0.05, 0.1, M_FLOOR)
T_LAND = T_CAPREL + math.sqrt(2 * HUZ / 981.0)
pmd = fx.particles(DUSTE, "dust", F(T_LAND), F(T_LAND + 0.2), count=90)
particle_mat(pmd, mat("CapDust", (0.75, 0.72, 0.68), rough=0.9)[0], 0.12, 18.0, 22, 0.15)
EMITTERS = [DUSTE]

# ================= giant section (station G): one receptacle, face up, front half cut away, scale 10 =================
GX, GZ, GS = 1000.0, 100.0, 10.0
GROOT = empty("GiantRoot", (GX, 0, GZ)); GROOT.scale = (GS, GS, GS)
def Gw(x, y, z): return (GX + GS * x, GS * y, GZ + GS * z)
def gbox(name, x0, x1, y0, y1, z0, z1, m_, parent=GROOT): return par(box(name, x0, x1, y0, y1, z0, z1, m_), parent)
box("GBackdrop", GX - 500, GX + 500, 90, 96, -300, 500, M_BACKDROP)
box("GFloor", GX - 500, GX + 500, -500, 96, 40, 42, M_BACKDROP)
# face (lifts at "behind2", settles at "it")
GFACE = empty("GFace", parent=GROOT)
GFACE_Z = PW([(cue("behind2"), 0.0), (cue("behind2") + 0.8, 0.85), (cue("it") - 0.1, 0.85), (cue("it") + 0.45, 0.0)])
bake_loc(GFACE, lambda t: (0, 0, GFACE_Z(t)))
gbox("GFaceBack", -1.7, 1.7, 0.32, 1.0, -0.3, 0.0, M_GFACE, GFACE)
for i, (x0, x1) in enumerate(((-1.7, -0.755), (-0.515, 0.515), (0.755, 1.7))): gbox(f"GFaceStrip{i}", x0, x1, 0.0, 0.32, -0.3, 0.0, M_GFACE, GFACE)
# housing
for nm, a in (("GHouseL", (-1.75, -1.55, 0, 1, -2.5, -0.3)), ("GHouseR", (1.55, 1.75, 0, 1, -2.5, -0.3)), ("GHouseB", (-1.75, 1.75, 0, 1, -2.6, -2.4)),
              ("GHouseBack", (-1.75, 1.75, 0.92, 1.0, -2.5, -0.3))):
    gbox(nm, *a, M_GHOUSE)
# brass contacts (a pair of spring jaws under each slot)
GCONT = []
for sx_ in (-0.635, 0.635):
    for d in (-0.17, 0.11):
        GCONT.append(gbox(f"GContact{sx_}{d}", sx_ + d, sx_ + d + 0.06, 0.05, 0.85, -1.55, -0.85, M_BRASSG))
    gbox(f"GContactBase{sx_}", sx_ - 0.17, sx_ + 0.17, 0.05, 0.85, -1.62, -1.55, M_BRASSG)
gbox("GBusBar", -1.5, 1.5, 0.6, 0.85, -1.9, -1.78, M_BRASSG)
# the stop the tipped shutter jams on
GSTOP = gbox("GStop", -1.45, -1.15, 0.05, 0.9, -1.30, -0.965, M_STOP)
# shutter plate (origin at its centre) with two openings and two slanted ramps
PZ = -0.7
GSHUT = empty("GShutter", (0, 0.45, PZ), GROOT)
for i, (x0, x1) in enumerate(((-1.3, -1.235), (-0.935, 0.035), (0.335, 0.95))):
    gbox(f"GShutterPiece{i}", x0, x1, -0.42, 0.42, -0.1, 0.1, M_GSH, GSHUT)
def wedge(name, xlow, xhigh, h, parent):
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((xlow, -0.42, 0.1), (xhigh, -0.42, 0.1), (xhigh, -0.42, 0.1 + h), (xlow, 0.42, 0.1), (xhigh, 0.42, 0.1), (xhigh, 0.42, 0.1 + h))]
    for f in ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)): bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return par(mesh_obj(name, bm, M_RAMP), parent)
wedge("GRampL", -0.935, -0.335, 0.18, GSHUT); wedge("GRampR", 0.335, 0.9, 0.18, GSHUT)
# spring between the plate's right end and the housing wall (unit helix along -X, scaled to the gap)
pts = [(-i / 160.0, 0.30 * math.cos(2 * math.pi * 7 * i / 160.0), 0.13 * math.sin(2 * math.pi * 7 * i / 160.0)) for i in range(161)]
GSPR = par(poly_obj("GSpring", pts, 0.022, M_SPR, seg=8), GROOT)

# ---------- giant motion (all from words) ----------
TILT = math.radians(-7.0)
A0, A1 = cue("it") - 0.1, cue("now") + 0.9                      # plug, straight, phase A
CL0, CL1 = cue("now") + 0.5, cue("that") + 0.1                  # paperclip
B0, B1 = cue("and5") - 0.2, cue("evenly") + 0.4                 # angled plug, phase B, then straight
STR = cue("line")
PLUG_Z = PW([(A0, 4.6), (cue("prongs"), 2.0), (cue("lands"), 2.0), (cue("lands") + 0.35, 1.09), (cue("push2"), 1.09), (cue("prongs2") - 0.2, 0.10),
             (cue("now"), 0.10), (cue("now") + 0.75, 4.6),
             (B0, 4.4), (cue("push3"), 3.2), (cue("hits"), 1.16), (STR, 1.16), (STR + 0.6, 1.32), (cue("push4"), 1.09), (cue("evenly") - 0.1, 0.10), (DUR, 0.10)])
def plug_rot(t): return math.radians(-8.0) * (1.0 - smooth_step(t, STR, 0.65)) if t >= B0 - 0.1 else 0.0
def plug_x(t): return -0.2 * (plug_rot(t) / math.radians(-8.0))
def plug_jit(t):
    tj = cue("locks")
    return 0.05 * math.sin(60 * (t - tj)) * (1 - (t - tj) / 0.45) if tj <= t < tj + 0.45 else 0.0
CLIP_TIP = PW([(CL0, 5.0), (cue("paperclip") + 0.1, -0.51), (cue("alone"), -0.51), (cue("alone") + 0.6, -0.59), (DUR, -0.59)])
def tilt(t):
    if iv(t, CL0, CL1):
        k = smooth_step(t, cue("alone"), 0.6); j = cue("jams")
        jig = math.radians(1.6) * math.sin(55 * (t - j)) * (1 - (t - j) / 0.4) if j <= t < j + 0.4 else 0.0
        return TILT * k + jig
    if iv(t, B0, B1):
        k = smooth_step(t, cue("hits"), 0.5) * (1 - smooth_step(t, STR, 0.4)); j = cue("locks")
        jig = math.radians(1.6) * math.sin(55 * (t - j)) * (1 - (t - j) / 0.45) if j <= t < j + 0.45 else 0.0
        return TILT * k + (jig if t < STR else 0.0)
    return 0.0
def slide(t):
    if iv(t, A0, A1) or (iv(t, B0, B1) and t >= STR + 0.5):
        tip = PLUG_Z(t) - 1.6
        return 0.45 * ease(clamp01((-0.51 - tip) / 0.24))
    return 0.0
bake_loc(GSHUT, lambda t: (slide(t), 0.45, PZ))
bake_fn(GSHUT, "rotation_euler", 1, tilt)
GSPR.location = (1.55, 0.45, PZ)
bake_fn(GSPR, "scale", 0, lambda t: 1.55 - (0.95 + slide(t)))
# giant plug: body + two blades + cord, section (back half only)
GPLUG = empty("GPlug", parent=GROOT)
gbox("GPlugBody", -1.45, 1.45, 0.0, 1.0, 0.0, 1.7, M_RUBBER, GPLUG)
for x in (-0.635, 0.635): gbox(f"GBlade{x}", x - 0.1, x + 0.1, 0.0, 0.32, -1.6, 0.0, M_BLADE, GPLUG)
par(poly_obj("GPlugCord", chaikin([(0, 0.5, 1.6), (0, 0.5, 2.6), (0.3, 0.5, 4.0), (1.2, 0.5, 6.0), (2.5, 0.5, 9.0)], 3), 0.35, M_RUBBER, seg=12), GPLUG)
bake_loc(GPLUG, lambda t: (plug_x(t), 0.0, PLUG_Z(t) + plug_jit(t)))
bake_fn(GPLUG, "rotation_euler", 1, plug_rot)
windows(GPLUG, [(A0, A1), (B0, DUR)])
# paperclip into the left slot
cpts = [(0, 0.16, 0), (0, 0.16, 3.2)] + [(0.24 - 0.24 * math.cos(math.pi * i / 8), 0.16, 3.2 + 0.24 * math.sin(math.pi * i / 8)) for i in range(1, 9)] + \
       [(0.48, 0.16, 1.1)] + [(0.66 + 0.18 * math.cos(math.pi - math.pi * i / 8), 0.16, 1.1 - 0.18 * math.sin(math.pi * i / 8)) for i in range(1, 9)] + [(0.84, 0.16, 2.7)]
CLIP = par(poly_obj("Paperclip", cpts, 0.055, M_CLIP, seg=10), GROOT)
def clip_tip_z(t):
    # the clip rides down with the tipping plate
    return CLIP_TIP(t)
bake_loc(CLIP, lambda t: (-0.635, 0.0, clip_tip_z(t)))
windows(CLIP, [(CL0, CL1)])
# glows
glow(B_GSH, [(0, 0.0)] + pulse(cue("shutter"), 1.4, hold=0.9))
glow(B_RAMP, [(0, 0.0)] + pulse(cue("slanted"), 2.0, hold=1.0) + pulse(cue("ramps"), 1.6, hold=0.8))
glow(B_SPR, [(0, 0.0)] + pulse(cue("spring"), 2.0, hold=0.6))
glow(B_STOP, [(0, 0.0), (cue("alone") + 0.5, 0.0), (cue("alone") + 0.65, 3.0), (CL1 - 0.1, 3.0), (CL1, 0.0),
              (cue("hits") + 0.4, 0.0), (cue("hits") + 0.55, 3.0), (STR + 0.2, 3.0), (STR + 0.35, 0.0)])
glow(B_BRASSG, [(0, 0.0), (cue("prongs2") - 0.15, 0.0), (cue("contacts"), 2.6), (cue("now"), 2.6), (cue("now") + 0.3, 0.0),
                (cue("evenly") - 0.1, 0.0), (cue("evenly") + 0.15, 2.6), (DUR, 2.6)])

# ================= lights =================
fx.hdri("interior", strength=0.35, rotation_deg=0.0, show_background=False)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "1.0"))
area("RKey", (-90, -160, 150), 120, 1.0e5 * LS, (1.0, 0.90, 0.78), (0, 0, 30))
area("RFill", (130, -130, 60), 120, 4.5e4 * LS, (0.80, 0.88, 1.0), (0, 0, 30))
area("RTop", (0, -90, 250), 200, 5.0e4 * LS, (1.0, 0.96, 0.9), (0, -40, 0))
area("RClose", (25, -40, 45), 20, 1.6e3 * LS, (1.0, 0.95, 0.88), (0, 0, 30))
area("GKey", (GX - 160, -280, 230), 200, 2.6e5 * LS, (1.0, 0.95, 0.9), (GX, 0, GZ))
area("GFill", (GX + 220, -220, 60), 200, 1.4e5 * LS, (0.75, 0.85, 1.0), (GX, 0, GZ))
area("GRim", (GX + 40, 60, 260), 160, 6.0e4 * LS, (0.85, 0.90, 1.0), (GX, 0, GZ))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.2; cam_d.clip_end = 60000
def W(x, z, y=0.45): return Gw(x, y, z)
SHOTS = [
    (0.0, (6.5, -21, 33.5), (0.2, -1.5, 28.6), 40),                                   # hook: the plug jams in the lower receptacle
    (cue("behind") - 0.01, (7.5, -17.5, 32.8), (0.2, -1.5, 28.6), 40),
    (cue("behind"), (2.5, -12.5, 33.4), (0, 0, 32.1), 45, "cut"),                       # x-ray: the shutter behind the upper slots
    (cue("its") - 0.01, (2.0, -10.5, 33.0), (0, 0, 32.1), 45),
    (cue("its"), (13.0, -11.5, 35.0), (0.7, -2.6, 32.3), 40, "cut"),                    # the bobby pin into one slot
    (cue("youll") - 0.01, (11.0, -9.5, 34.2), (0.7, -1.6, 32.3), 42),
    (cue("youll"), (0, -10.5, 30.7), (0, 0, 30.0), 50, "cut"),                          # TR on the face
    (cue("behind2") - 0.01, (0, -7.0, 30.4), (0, 0, 30.0), 50),
    (cue("behind2"), (GX, -82, GZ - 4), (GX, 4, GZ - 8), 35, "cut"),                    # giant section: face lifts
    (cue("shutter") - 0.3, (GX - 3, -66, GZ - 5), W(0, PZ), 35),
    (cue("spring") - 0.3, (GX + 9, -58, GZ - 5), W(1.25, PZ), 35),
    (cue("it"), (GX, -118, GZ + 10), (GX, 4, GZ + 6), 35, "cut"),                        # plug above, both prongs level
    (cue("each") - 0.01, (GX, -108, GZ + 7), (GX, 4, GZ + 4), 35),
    (cue("each"), (GX - 7, -56, GZ - 2), W(-0.6, -0.45), 35, "cut"),                     # blade lands on the slanted ramp
    (cue("push2") - 0.01, (GX - 6, -52, GZ - 2), W(-0.6, -0.45), 35),
    (cue("push2"), (GX, -84, GZ - 3), W(0, -0.7), 35, "cut"),                            # both ramps: shutter slides
    (cue("reach2") - 0.01, (GX + 2, -76, GZ - 4), W(0, -0.8), 35),
    (cue("reach2"), (GX, -70, GZ - 10), W(0, -1.1), 35, "cut"),                          # blades in the contacts
    (cue("now") - 0.01, (GX, -66, GZ - 10), W(0, -1.1), 35),
    (cue("now"), (GX, -104, GZ + 6), (GX, 4, GZ + 3), 35, "cut"),                         # plug out, paperclip in
    (cue("one2") - 0.01, (GX - 2, -96, GZ + 4), (GX, 4, GZ + 2), 35),
    (cue("one2"), (GX - 8, -58, GZ - 2), W(-0.6, -0.5), 35, "cut"),                      # one ramp alone can't move it
    (cue("it3") - 0.01, (GX - 8, -54, GZ - 2), W(-0.6, -0.5), 35),
    (cue("it3"), (GX - 22, -64, GZ - 4), W(-0.7, -0.8), 35, "cut"),                      # tips and jams on the stop
    (cue("and4") - 0.01, (GX - 20, -60, GZ - 5), W(-0.7, -0.8), 35),
    (cue("and4"), (GX - 6, -52, GZ - 9), W(-0.6, -1.1), 35, "cut"),                      # the contact stays covered
    (cue("that") - 0.01, (GX - 6, -48, GZ - 9), W(-0.6, -1.1), 35),
    (cue("that"), (-35, -125, 21), (0, 0, 31), 28, "cut"),                              # the room at toddler height
    (cue("plastic2") - 0.01, (-18, -85, 24), (0, 0, 30.5), 28),
    (cue("plastic2"), (-54.5, -19, 34.0), (-60, -1, 31.0), 35, "cut"),                   # old outlet: the cap gets pulled out
    (cue("pulled") + 0.35, (-53, -24, 32), (-60, -3, 24), 35),
    (cue("a11") - 0.01, (-50, -34, 30), (-60, -6, 16), 35),
    (cue("a11"), (3.0, -14, 32.8), (0, 0, 31.6), 40, "cut"),                             # TR shutter: always there
    (cue("so3") - 0.01, (2.5, -12, 32.6), (0, 0, 31.6), 40),
    (cue("so3"), (0, -340, 80), (0, 0, 42), 28, "cut"),                              # the wall: outlets light up
    (cue("and5") - 0.01, (0, -300, 72), (0, 0, 40), 28),
    (cue("and5"), (GX, -112, GZ + 8), (GX, 4, GZ + 5), 35, "cut"),                       # angled plug
    (cue("hits") - 0.4, (GX - 2, -100, GZ + 4), (GX, 4, GZ + 2), 35),
    (cue("hits") - 0.39, (GX - 9, -60, GZ - 1), W(-0.6, -0.45), 35, "cut"),              # one side hits its ramp first
    (cue("to3") - 0.01, (GX - 9, -56, GZ - 1), W(-0.6, -0.5), 35),
    (cue("to3"), (GX - 20, -72, GZ), W(-0.5, -0.5), 35, "cut"),                          # looks like a paperclip: locked
    (cue("line") - 0.01, (GX - 18, -68, GZ), W(-0.5, -0.5), 35),
    (cue("line"), (GX, -96, GZ + 2), W(0, -0.2), 35, "cut"),                             # straight + even
    (T_SEAT_R - 0.6, (GX, -88, GZ), W(0, -0.4), 35),
    (T_SEAT_R - 0.6 + 0.001, (9.5, -19.5, 31.0), (0.2, -1.5, 28.8), 40, "cut"),          # the real plug seats flush
    (cue("follow") - 0.01, (8.5, -18, 30.6), (0.2, -1.5, 28.8), 40),
    (cue("follow"), (0, -10.5, 30.9), (0, 0, 30.2), 48, "cut"),                              # CTA: the two letters
    (DUR, (5.5, -30, 33.5), (0, 0, 30.0), 42),
]
SHOTS.sort(key=lambda s: s[0])
def ev(p, t): return Vector(p(t)) if callable(p) else Vector(p)
cam_loc, cam_tgt, cam_lens = [], [], []
KICKS = [T_JAM, T_PIN, cue("jams"), cue("locks")]
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = ev(SHOTS[k][1], t), ev(SHOTS[k][2], t), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        l0, g0, n0 = l0.lerp(ev(SHOTS[k + 1][1], t), u), g0.lerp(ev(SHOTS[k + 1][2], t), u), n0 + (SHOTS[k + 1][3] - n0) * u
    for ts_ in KICKS:
        if ts_ <= t < ts_ + 0.25:
            a_ = (1 - (t - ts_) / 0.25) * 0.25 * (l0 - g0).length / 100.0; l0 = l0 + Vector((a_ * math.sin(80 * t), 0, a_ * math.sin(67 * t)))
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
FSTOP = float(arg("--fstop", "0.12"))
bake_scalar(cam_d, "dof.aperture_fstop", [max(2.8, min(16.0, FSTOP * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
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
fx.bake_rigid(max(1, F(T_CAPPOP) - 10), min(FRAMES, F(T_CAPREL + 3.0)))

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export cues, events and projected anchors =================
def gw_shut(x, z): return lambda t: Gw(x + slide(t), 0.2, z)
AP = {"plugR": (0.0, -2.5, HLZ - 0.9), "shutterR": (0.9, -0.3, HUZ + 0.7), "hairpin": (0.635, -3.0, HUZ + 0.25), "hotcontact": (0.8, -0.15, HUZ + 0.6),
      "tr": (0.45, -0.4, 30.0), "cap": (-59.0, -1.0, HUZ + 0.6), "oldoutlet": (-56.5, -0.4, 34.5), "heroR": (3.5, -0.4, 34.0),
      "o0": (-115 + 3.5, -0.4, 34), "o1": (60 + 3.5, -0.4, 34), "o2": (115 + 3.5, -0.4, 34),
      "shutterG": gw_shut(0.6, PZ), "rampL": gw_shut(-0.5, PZ + 0.2), "rampR": gw_shut(0.75, PZ + 0.22), "spring": (lambda t: Gw(1.25 + slide(t) / 2, 0.2, PZ + 0.3)),
      "contactsG": Gw(0.85, 0.2, -1.3), "contactL": Gw(-0.42, 0.2, -1.3), "stop": Gw(-1.45, 0.2, -1.15), "faceG": Gw(1.5, 0.2, 0.05),
      "plugG": (lambda t: Gw(plug_x(t) + 1.45, 0.2, PLUG_Z(t) + 1.2)), "bladeL": (lambda t: Gw(plug_x(t) - 0.75, 0.2, PLUG_Z(t) - 0.6)),
      "clip": (lambda t: Gw(-0.2, 0.2, CLIP_TIP(t) + 1.6))}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "jam": round(T_JAM, 3), "jiggles": [1.30, 1.85], "pin": round(T_PIN, 3),
          "face_lift": round(cue("behind2"), 3), "face_settle": round(cue("it") + 0.45, 3),
          "ramp_land": round(cue("lands") + 0.35, 3), "slide": [round(cue("push2"), 3), round(cue("prongs2") - 0.2, 3)], "seat_G": round(cue("prongs2") - 0.2, 3),
          "plug_out": round(cue("now"), 3), "clip_in": round(cue("paperclip") + 0.1, 3), "tip": round(cue("alone"), 3), "jam_clip": round(cue("jams"), 3),
          "cap_pop": round(T_CAPPOP, 3), "cap_land": round(T_LAND, 3), "lightups": [round(t0, 3) for nm, t0 in LIGHTUP],
          "tip_B": round(cue("hits"), 3), "lock_B": round(cue("locks"), 3), "straighten": round(STR, 3), "slide_B": [round(cue("push4"), 3), round(cue("evenly") - 0.1, 3)],
          "seat_R": round(T_SEAT_R, 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # Rizky 5 Dec 2026: PBR textures, shake windows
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
