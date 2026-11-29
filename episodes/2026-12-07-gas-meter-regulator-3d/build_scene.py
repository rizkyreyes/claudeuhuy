# Gas meter + regulator (3d-50a): "The gas coming into your house has no smell at all."
# Natural gas is odorless; utilities add a sulfur odorant (mercaptan) so a leak is smelled long before it can burn (49 CFR 192.625:
# readily detectable at 1/5 of the lower explosive limit). 1937 New London, Texas school explosion (odorless gas leak, ~294-300 dead) led to
# odorant laws. Street mains run up to ~60 psi; homes get ~1/4 psi (7 in. w.c.). The service regulator: a spring-loaded diaphragm feels the
# outlet pressure; pressure dips -> spring pushes the diaphragm down -> valve opens; pressure rises -> diaphragm lifts -> valve closes.
# The vent above the diaphragm lets the spring side breathe; snow/ice can block it -> pressure too high or too low. Diaphragm meter: bellows
# fill and empty in turn, each stroke a fixed volume, the register adds up cubic feet. Clear the meter by hand or with a soft broom.
# Illustrative, 1 unit = 1 cm. Sets along X: A exterior (house wall + meter set + soil cutaway with the street main) at x ~ 0,
# B regulator cut in half (studio, drawn ~3x) at x = 600, smell gauge at x = 520, C meter cut in half at x = 1200, D stove at x = -1400,
# E generic 1930s school block at x = -2000, F odorant injector on a cut main at x = -2600. Generic parts, no brand, no text, no people.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--bake-fluid]
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view


ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d
HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, "assets", "vo", "audio_meta.json"), encoding="utf-8"))["scenes"][0]["words"]
FPS, VO = 30, 0.30
DUR = round(WORDS[-1]["end"] + VO + 1.0, 2)   # CTA ending (19-20 Nov): complete question + "Tell me in the comments.", then ~1 s fade
FRAMES = int(round(DUR * FPS))
F = lambda t: max(1, int(round(t * FPS)) + 1)
random.seed(50)
norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())

_last = [-1.0]
def TA(word):
    for w in WORDS:
        t = round(VO + w["start"], 3)
        if t > _last[0] + 0.01 and norm(w["text"]) == norm(word):
            _last[0] = t; return t
    raise ValueError(f'cue "{word}" after {_last[0]} not found')
CUES = [("gas","gas"),("smell","smell"),("all","all."),("that","That"),("rotten","rotten"),("added","added"),("purpose","purpose,"),("leak","leak"),
  ("explode","explode."),("in","In"),("y1937","1937,"),("leak2","leak"),("nobody","nobody"),("blew","blew"),("texas","Texas"),("school","school,"),
  ("almost","almost"),("three","three"),("died","died."),("now","Now,"),("companies","companies"),("sulfur","sulfur"),("mercaptan","mercaptan,"),
  ("smell2","smell"),("long","long"),("enough","enough"),("burn","burn."),("only","only"),("half","half"),("main","main"),("street","street"),
  ("sixty","sixty"),("psi","psi."),("stove","stove"),("quarter","quarter"),("psi2","psi."),("bell","bell"),("meter","meter:"),("regulator","regulator."),
  ("inside","Inside,"),("rubber","rubber"),("diaphragm","diaphragm"),("spring","spring."),("house","House-side"),("up","up."),("spring2","spring"),
  ("down","down."),("turn","Turn"),("furnace","furnace,"),("dips","dips,"),("wins","wins,"),("valve","valve"),("opens","opens"),("turn2","Turn"),
  ("off","off,"),("climbs","climbs,"),("lifts","lifts"),("shuts","shuts"),("no","No"),("needed","needed."),("then","Then"),("meter2","meter"),
  ("counts","counts."),("bellows","bellows"),("fill","fill"),("empty","empty,"),("stroke","stroke"),("cubic","cubic"),("feet","feet."),("above","Above"),
  ("spring3","spring"),("vent","vent."),("winter","winter,"),("snow","snow"),("ice","ice"),("block","block"),("pressure","pressure"),("spike","spike,"),
  ("drop","drop"),("nothing","nothing."),("so","So"),("clear","clear"),("hands","hands"),("broom","broom,"),("never","never"),("shovel","shovel."),
  ("is","Is"),("gasm","gas"),("outside","outside,"),("basement","basement?"),("tell","Tell"),("comments","comments.")]
C = {}
for name, word in CUES: C[name] = TA(word)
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
CL = coll("GasMeter")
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
scene.gravity = (0.0, 0.0, -981.0)          # cm world
GOLD, CYAN, RED, WHITE = (0.98, 0.74, 0.27), (0.30, 0.92, 1.0), (1.0, 0.30, 0.24), (1.0, 1.0, 1.0)
X0, BZ = 600.0, 20.0                         # B: regulator cutaway, local origin
MX, MZ = 1200.0, 20.0                        # C: meter cutaway
SX, SCX, IX = -1400.0, -2000.0, -2600.0      # D stove, E school, F odorant injector
GX = 520.0                                   # smell gauge (next to set B)
def glowc(bsdf, keys):
    """(t, strength, rgb) keys on emission strength + colour."""
    for t, v, rgb in keys:
        bsdf.inputs["Emission Strength"].default_value = v; bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=F(t))
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1); bsdf.inputs["Emission Color"].keyframe_insert("default_value", frame=F(t))
def cumul(speed_fn):
    """cumulative distance table over TS for a speed function (units / s)"""
    out, s = [], 0.0
    for t in TS: out.append(s); s += speed_fn(t) / FPS
    return out
def flow_beads(name, path, n, r, m_, wins, dist, jitter=0.0):
    """n beads along a Path; dist[f] = cumulative travel (so beads can slow down and stop)."""
    me = sphere_mesh(name, r); me.materials.append(m_); out = []
    gap = path.L / n
    for i in range(n):
        o = obj_from(f"{name}{i}", me)
        jy = random.uniform(-jitter, jitter); jz = random.uniform(-jitter, jitter)
        vals = []
        for f_ in range(FRAMES):
            p = path.at((i * gap + dist[f_]) % path.L); vals.append((p.x, p.y + jy, p.z + jz))
        for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
        windows(o, wins); out.append(o)
    return out
def pipe2(name, pts, r, m_, seg=20):
    """a pipe as two halves: back (y >= axis) stays, front (y < axis) hides in x-ray windows. pts all on one y."""
    y0 = pts[0][1]
    pp = chaikin([Vector(p) for p in pts], 3)
    bk = sweep_bm(pp, [r] * len(pp), seg, cap=False); cut_front(bk, y0, fill=False)
    fr = sweep_bm(pp, [r] * len(pp), seg, cap=False); cut_back(fr, y0, fill=False)
    ob, of = mesh_obj(name + "Bk", bk, m_), mesh_obj(name + "Fr", fr, m_)
    for o in (ob, of):
        solidify(o, 0.25)
        try: o.data.shade_smooth()
        except Exception: pass
    return ob, of, pp
def helix_bm(L_=1.0, r=0.32, turns=9, wire=0.07):
    pts = [Vector((r * math.cos(2 * math.pi * turns * i / 180), r * math.sin(2 * math.pi * turns * i / 180), L_ * i / 180)) for i in range(181)]
    return sweep_bm(pts, [wire] * len(pts), seg=8)
def siding_mat(name, rgb):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"
    wv.wave_profile = "SAW"; wv.inputs["Scale"].default_value = 0.055; L.new(tc.outputs["Object"], wv.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.72; mr.inputs[4].default_value = 1.0; L.new(wv.outputs["Fac"], mr.inputs[0])
    mx = mix_rgb(nt, mr.outputs[0], tuple(c * 0.55 for c in rgb), rgb); L.new(mx, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    return m
def soil_mat(name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08; nz.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mx = mix_rgb(nt, nz.outputs["Fac"], (0.10, 0.065, 0.04), (0.26, 0.17, 0.10)); L.new(mx, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    return m
def snowgrass_mat(name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.05; nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeMapRange"); cr.inputs[1].default_value = 0.45; cr.inputs[2].default_value = 0.55; L.new(nz.outputs["Fac"], cr.inputs[0])
    mx = mix_rgb(nt, cr.outputs[0], (0.13, 0.20, 0.08), (0.85, 0.88, 0.92)); L.new(mx, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m

# ---------- state: diaphragm travel d(t) (0 = valve wide open, 1.2 = shut) ----------
D_SHUT = 1.2
def dia_d(t):
    if t < C["dips"]: return 0.6
    if t < C["climbs"]: return 0.6 - 0.6 * ease((t - C["dips"]) / 0.45)
    if t < C["above"]: return D_SHUT * ease((t - C["climbs"]) / 0.6) if t < C["climbs"] + 0.6 else D_SHUT
    # vent beat: breathing around half open
    return 0.6 + 0.25 * math.sin((t - C["above"]) * 2 * math.pi / 1.6) if t < C["winter"] else 0.6
def flow_rate(t):          # gas flow through the regulator, 0..1
    return max(0.0, 1.0 - dia_d(t) / D_SHUT)

# ---------- materials ----------
M_STEEL, B_STEEL = mat("PipeSteel", (0.30, 0.32, 0.34), rough=0.35, metallic=1.0, emit_rgb=GOLD)
M_PIPE_A, B_PIPE_A = mat("RiserPaint", (0.62, 0.56, 0.20), rough=0.45, metallic=0.4, emit_rgb=GOLD)   # yellow-painted riser
M_PE, B_PE = mat("PEMain", (0.85, 0.62, 0.08), rough=0.5, emit_rgb=RED)                                # yellow plastic main
M_PEIN, B_PEIN = mat("PEInside", (0.04, 0.03, 0.02), rough=0.6, emit_rgb=RED)
M_REG, B_REG = mat("RegPaint", (0.42, 0.46, 0.50), rough=0.4, metallic=0.6, emit_rgb=GOLD)
M_CAST, B_CAST = mat("RegCast", (0.55, 0.58, 0.62), rough=0.35, metallic=0.8, emit_rgb=GOLD)
M_CUT, B_CUT = mat("CutFace", (0.80, 0.80, 0.78), rough=0.45, metallic=0.2, emit_rgb=GOLD)
M_INT, _ = mat("Interior", (0.06, 0.07, 0.08), rough=0.6)
M_RUB, B_RUB = mat("Rubber", (0.04, 0.04, 0.04), rough=0.6, emit_rgb=GOLD)
M_SPRING, B_SPRING = mat("Spring", (0.75, 0.70, 0.55), rough=0.25, metallic=1.0, emit_rgb=GOLD)
M_BRASS, B_BRASS = mat("Brass", (0.80, 0.60, 0.25), rough=0.25, metallic=1.0, emit_rgb=GOLD)
M_METER, B_METER = mat("MeterCase", (0.50, 0.53, 0.55), rough=0.4, metallic=0.7, emit_rgb=GOLD)
M_DIALG, _ = mat("DialGlass", (0.02, 0.03, 0.04), rough=0.05)
M_DIAL, B_DIAL = mat("DialFace", (0.92, 0.92, 0.88), rough=0.5, emit_rgb=GOLD)
M_PTR, _ = mat("Pointer", (0.05, 0.05, 0.05), rough=0.4)
M_BEL, B_BEL = mat("Bellows", (0.10, 0.11, 0.12), rough=0.55, emit_rgb=CYAN)
M_SIDING = siding_mat("Siding", (0.78, 0.80, 0.82))
M_FOUND, _ = mat("Foundation", (0.45, 0.45, 0.44), rough=0.9, noise=0.3)
M_SOIL = soil_mat("Soil")
M_LAWN = snowgrass_mat("LawnSnow")
M_ASPH, _ = mat("Asphalt", (0.05, 0.05, 0.055), rough=0.85, noise=0.5)
M_WIN, B_WIN = mat("WindowWarm", (0.05, 0.05, 0.06), rough=0.1, emit_rgb=(1.0, 0.72, 0.42)); B_WIN.inputs["Emission Strength"].default_value = 2.5
M_TRIM, _ = mat("Trim", (0.92, 0.92, 0.90), rough=0.5)
M_SNOW, B_SNOW = mat("Snow", (0.92, 0.94, 0.98), rough=0.75, emit_rgb=RED)
try: B_SNOW.inputs["Subsurface Weight"].default_value = 0.2; B_SNOW.inputs["Subsurface Radius"].default_value = (1.0, 1.0, 1.2)
except Exception: pass
M_ICE, B_ICE = mat("Ice", (0.75, 0.88, 1.0), rough=0.08, emit_rgb=RED)
try: B_ICE.inputs["Transmission Weight"].default_value = 0.7
except Exception: pass
M_STUDIO, _ = mat("StudioFloor", (0.035, 0.04, 0.05), rough=0.35)
M_BACK, _ = mat("Backdrop", (0.02, 0.025, 0.035), rough=0.8)
M_BEAD_C, _ = emit_mat("GasBead", CYAN, 6.0)
M_BEAD_R, _ = emit_mat("HiBead", (1.0, 0.38, 0.30), 7.0)
M_BEAD_G, _ = emit_mat("OdorBead", GOLD, 7.0)
M_ARR_C, B_ARR_C = emit_mat("ArrowCyan", CYAN, 8.0)
M_ARR_G, B_ARR_G = emit_mat("ArrowGold", GOLD, 8.0)
M_GLASS, B_GLASS = mat("Glass", (0.9, 0.95, 1.0), rough=0.03)
try: B_GLASS.inputs["Transmission Weight"].default_value = 1.0
except Exception: pass
M_BRICK = tiles("Brick", (0.36, 0.14, 0.09), (0.30, 0.11, 0.07), 0.06)
M_DARKWIN, B_DARKWIN = mat("SchoolWin", (0.02, 0.02, 0.03), rough=0.2, emit_rgb=(1.0, 0.35, 0.15))
M_STOVE, _ = mat("Stove", (0.82, 0.83, 0.84), rough=0.3, metallic=0.5)
M_GRATE, _ = mat("Grate", (0.03, 0.03, 0.03), rough=0.5, metallic=0.5)
M_FLAME, B_FLAME = emit_mat("Flame", (0.25, 0.55, 1.0), 0.0)
M_FILL, B_FILL = emit_mat("GaugeFill", GOLD, 3.0)
M_RING_G, B_RING_G = emit_mat("RingGold", GOLD, 4.0)
M_RING_R, B_RING_R = emit_mat("RingRed", RED, 4.0)
M_WOOD, _ = mat("BroomWood", (0.45, 0.30, 0.16), rough=0.6)
M_BRISTLE, _ = mat("Bristle", (0.75, 0.62, 0.35), rough=0.8)
M_SHOVEL, B_SHOVEL = mat("Shovel", (0.25, 0.27, 0.30), rough=0.3, metallic=1.0, emit_rgb=RED)

# =====================================================================
# SET A: exterior. House wall front face at y = 25, meter set on the plane y = 6, soil cutaway face at y = 0, street main at x = -480
# =====================================================================
SOIL = box("Soil", -700, 300, 0, 500, -420, 0, M_SOIL)
LAWN = box("Lawn", -290, 300, 0, 500, 0, 0.6, M_LAWN)
box("Street", -700, -300, 0, 500, -12, 0.8, M_ASPH)
box("Curb", -300, -288, 0, 500, -10, 6, M_FOUND)
box("Foundation", -140, 260, 25, 60, -60, 40, M_FOUND)
box("Wall", -140, 260, 25, 60, 40, 330, M_SIDING)
box("CornerTrimL", -146, -140, 23, 60, 40, 330, M_TRIM)
box("WinTrim", 115, 205, 23.5, 26, 135, 245, M_TRIM)
box("Window", 120, 200, 23, 25, 140, 240, M_WIN)
box("RoofEave", -150, 270, 0, 60, 330, 342, M_TRIM)
# street main (yellow PE, along Y, cut at y = 0): outer + dark inside disc on the cut
MAIN = cyl("Main", 9.0, 500, "Y", (-480, 250, -110), M_PE, seg=40)
MAIN_IN = cyl("MainInside", 7.6, 2.0, "Y", (-480, -0.2, -110), M_PEIN, seg=40)
# service line: tee on the main -> under the lawn -> riser at x = 0 -> shutoff -> regulator -> meter -> into the wall
YA = 6.0
SVC = [(-480, 0.0, -101), (-480, 0.0, -72), (-450, 0.0, -66), (-20, 0.0, -66), (0, 0.0, -50), (0, 0.0, -2)]   # on the cut face (y = 0)
svc_bk, svc_fr, svc_pts = pipe2("ServiceLine", SVC, 3.4, M_PE)
boolean(SOIL, cutter("TrenchCut", svc_pts, [3.45] * len(svc_pts)), "Trench")   # open the soil around the cut-open service line
svc_fr.hide_render = True; svc_fr.hide_viewport = True          # underground: always cut open on the soil face
RIS = [(0, YA, -2), (0, YA, 40), (0, YA, 50), (8, YA, 52)]
ris_bk, ris_fr, ris_pts = pipe2("Riser", RIS, 2.6, M_PIPE_A)
OUT1 = [(20, YA, 52), (36, YA, 52), (40, YA, 56), (40, YA, 76)]
o1_bk, o1_fr, o1_pts = pipe2("RegToMeter", OUT1, 2.4, M_STEEL)
OUT2 = [(50, YA, 120), (50, YA, 130), (50, 14, 132), (50, 26, 132)]
o2_bk, o2_fr, o2_pts = pipe2("MeterToHouse", OUT2, 2.4, M_STEEL)
XRAY_A = [(0.0, C["in"]), (C["only"], C["stove"]), (C["winter"] + 0.6, C["so"])]   # front halves hidden, gas beads visible
for o in (ris_fr, o1_fr, o2_fr):
    vis(o, 1, True)
    for a_, b_ in XRAY_A: vis(o, F(a_) if a_ > 0 else 1, True); vis(o, F(b_), False)
# shutoff valve on the riser
VALV = box("ShutoffBody", -3.6, 3.6, YA - 3.4, YA + 3.4, 22, 30, M_CAST)
box("ShutoffTab", -1.0, 1.0, YA - 9.5, YA - 3.4, 24.5, 27.5, M_CAST)
windows(VALV, [(C["in"], DUR)]); 
# regulator (exterior): body + bell case + tower + vent elbow (pointing down)
REG_A = empty("RegA", (14, YA, 52))
for o in [box("RegABody", -6, 6, -4, 4, -5, 5, M_CAST), box("RegAInlet", -7, -5, -3, 3, -3, 3, M_CAST), box("RegAOutlet", 5, 7, -3, 3, -3, 3, M_CAST)]: par(o, REG_A)
CASE_PROF = [(0.0, 5.0), (8.5, 5.2), (11.5, 7.0), (11.5, 8.4), (9.0, 11.5), (3.4, 13.0), (3.4, 20.0), (2.4, 21.0), (0.0, 21.0)]
case_a = lathe("RegACase", CASE_PROF, M_REG, a0=0.0, ang=2 * math.pi, seg=48); par(case_a, REG_A)
vent_a, _ = tube("RegAVent", [(10.5, 0, 9.0), (14.5, 0, 9.0), (16.5, 0, 7.5), (16.5, 0, 3.0)], 1.3, M_REG); par(vent_a, REG_A)
VENT_A_TIP = empty("VentATip", (16.5, 0, 2.6), REG_A)
glowc(B_REG, [(0.0, 0.0, GOLD), (C["bell"] - 0.05, 0.0, GOLD), (C["bell"] + 0.25, 0.9, GOLD), (C["inside"], 0.0, GOLD),
              (C["vent"] - 0.6, 0.0, GOLD), (C["spike"] - 0.05, 0.0, RED), (C["spike"] + 0.2, 1.2, RED), (C["so"], 0.0, RED)])
# meter (exterior): case + dial window + 4 dials + top swivels
METER_A = box("MeterA", 26, 60, YA - 9, YA + 12, 76, 120, M_METER)
box("MeterADialWin", 33, 53, YA - 9.6, YA - 8.9, 100, 114, M_DIALG)
DIALS_A = []
for i, dx in enumerate((36.5, 41, 45.5, 50)):
    d_ = cyl(f"MeterADial{i}", 1.9, 0.4, "Y", (dx, YA - 9.9, 107), M_DIAL, seg=24)
    pv = empty(f"MeterAPtr{i}", (dx, YA - 10.2, 107))
    pt = box(f"MeterAPtrBar{i}", -0.18, 0.18, -0.15, 0.15, 0.0, 1.6, M_PTR); par(pt, pv)
    rate = (0.5, 1.6, 5.0, 15.0)[i] * (1 if i % 2 else -1)
    bake_rot(pv, lambda t, rate=rate: (0.0, rate * t * 0.4, 0.0)); DIALS_A.append(pv)
glowc(B_METER, [(0.0, 0.0, GOLD), (C["meter"] - 0.05, 0.0, GOLD), (C["meter"] + 0.2, 0.6, GOLD), (C["regulator"] + 0.3, 0.0, GOLD),
                (C["is"] - 0.05, 0.0, GOLD), (C["is"] + 0.4, 0.5, GOLD), (DUR, 0.3, GOLD)])
# gas beads in the meter set (only seen in the x-ray windows): high pressure red underground, low pressure cyan after the regulator
P_SVC = Path([p + Vector((0, 1.2, 0)) for p in svc_pts] + ris_pts[1:]); P_LOW = Path(o1_pts + [Vector((44, YA, 90)), Vector((50, YA, 118))] + o2_pts[1:])
def svc_speed(t):
    if t < C["in"]: return 45.0
    if C["winter"] <= t < C["so"]: return 45.0 * (0.25 if t >= C["nothing"] - 0.4 else 1.0)
    return 70.0
BEADS_A_HI = flow_beads("SvcBead", P_SVC, 46, 0.9, M_BEAD_R, [(0.0, C["in"]), (C["only"], C["stove"]), (C["winter"] + 0.6, C["so"])], cumul(svc_speed), 0.7)
def low_speed(t):
    if C["spike"] <= t < C["drop"]: return 80.0
    if C["drop"] <= t < C["so"]: return 4.0
    return 30.0
BEADS_A_LO = flow_beads("LowBead", P_LOW, 22, 0.75, M_BEAD_C, [(0.0, C["in"]), (C["only"], C["stove"]), (C["winter"] + 0.6, C["so"])], cumul(low_speed), 0.6)
# gold odorant dots ride along from "rotten" on (hook)
ODOR_A = flow_beads("OdorA", P_SVC, 16, 0.75, M_BEAD_G, [(C["rotten"], C["in"])], cumul(lambda t: 45.0), 0.8)
# a tiny leak at the shutoff: gold smell wisp (particles)
LEAK_EM = obj_from("LeakEm", sphere_mesh("LeakEmMe", 1.2, 1), None, (2.5, YA - 4.0, 27)); LEAK_EM.hide_render = True
pm_leak = fx.particles(LEAK_EM, "dust", F(C["leak"] - 0.4), F(C["in"]), count=220)
try:
    ps_ = pm_leak.particle_system.settings; ps_.particle_size = 0.5; ps_.normal_factor = 5.0; ps_.lifetime = 40; ps_.effector_weights.gravity = -0.05; ps_.brownian_factor = 2.5
    b_ = ps_.instance_object.data.materials[0].node_tree.nodes.get("Principled BSDF")
    b_.inputs["Base Color"].default_value = (*GOLD, 1); b_.inputs["Emission Color"].default_value = (*GOLD, 1); b_.inputs["Emission Strength"].default_value = 4.0
except Exception as e: print("[fx] leak wisp tune skipped:", e)
# red danger glow at "explode" (light near the meter set, no explosion shown)
DANG_d = bpy.data.lights.new("DangerLight", "POINT"); DANG_d.color = RED; DANG_d.shadow_soft_size = 10
DANG = bpy.data.objects.new("DangerLight", DANG_d); scene.collection.objects.link(DANG); DANG.location = (10, -30, 40)
bake_scalar(DANG_d, "energy", [(4.0e5 * (1 - lin((t - C["explode"]) / 0.9))) if C["explode"] <= t < C["explode"] + 0.9 else 0.0 for t in TS])
# main glows red on "main" (high pressure)
glowc(B_PEIN, [(0.0, 0.0, RED), (C["main"] - 0.05, 0.0, RED), (C["main"] + 0.3, 3.0, RED), (C["stove"], 3.0, RED), (C["stove"] + 0.1, 0.0, RED)])
glowc(B_PE, [(0.0, 0.0, RED), (C["sixty"] - 0.05, 0.0, RED), (C["sixty"] + 0.3, 0.35, RED), (C["stove"], 0.0, RED)])
# scatter: pebbles in the snowy lawn
PEB = obj_from("Pebble", sphere_mesh("PebbleMe", 1.2, 1), M_FOUND)
fx.scatter(LAWN, PEB, density=0.002, scale_min=0.5, scale_max=1.6, seed=7)

# ---------- winter: snowfall, snow piles over the regulator, ice on the vent, then cleared by hand / soft broom ----------
SNOWEM = box("SnowEmitter", -60, 120, -120, 40, 260, 261, None); SNOWEM.hide_render = True; SNOWEM.display_type = "WIRE"
pm_snow = fx.particles(SNOWEM, "rain", F(C["winter"] - 0.3), F(C["is"]), count=1800)
try:
    ps_ = pm_snow.particle_system.settings; ps_.particle_size = 0.55; ps_.size_random = 0.5; ps_.normal_factor = -0.3; ps_.lifetime = 120
    ps_.effector_weights.gravity = 0.06; ps_.brownian_factor = 3.0
    b_ = ps_.instance_object.data.materials[0].node_tree.nodes.get("Principled BSDF"); b_.inputs["Base Color"].default_value = (1, 1, 1, 1)
except Exception as e: print("[fx] snowfall tune skipped:", e)
SNOWCAP = empty("SnowCap", (14, YA, 52))
for i, (dx, dz, rr) in enumerate([(0, 20, 8.5), (7, 16, 8.0), (-6, 14, 7.0), (14, 11, 6.5), (16.5, 6, 5.5), (16.5, 2, 4.5), (4, 9, 8.0), (-4, 7, 6.5), (10, 4, 6.0), (0, 24, 5.0)]):
    s_ = obj_from(f"SnowCapBlob{i}", sphere_mesh(f"SnowCapBlobMe{i}", rr, 2), M_SNOW, (dx, 0, dz)); s_.scale = (1.15, 1.0, 0.75); par(s_, SNOWCAP)
def snowcap_s(t):
    if t < C["snow"]: return 0.001
    if t < C["so"]: return 0.001 + ease((t - C["snow"]) / 1.4)
    return 0.001
bake_scale(SNOWCAP, lambda t: (snowcap_s(t),) * 3)
windows(SNOWCAP, [(C["snow"], C["hands"])])
ICE = obj_from("VentIce", sphere_mesh("VentIceMe", 2.6, 2), M_ICE, (14 + 16.5, YA, 52 + 2.4)); ICE.scale = (1.0, 1.0, 0.8)
bake_scale(ICE, lambda t: ((0.001 + ease((t - C["ice"]) / 0.5)) * (1 if t < C["hands"] else 0.001),) * 3)
windows(ICE, [(C["ice"], C["hands"])])
glowc(B_ICE, [(0.0, 0.0, RED), (C["block"] - 0.05, 0.0, RED), (C["block"] + 0.2, 2.0, RED), (C["spike"] + 1.0, 0.6, RED), (C["hands"], 0.0, RED)])
GROUND_RB = box("GroundRB", -100, 150, -60, 25, -4, 0.6, None); GROUND_RB.hide_render = True; GROUND_RB.display_type = "WIRE"
CHUNKS = []
for i, (dx, dz) in enumerate([(-3, 23), (6, 22.5), (14, 19), (20, 14), (-8, 17), (2, 25)]):
    ch = obj_from(f"SnowChunk{i}", sphere_mesh(f"SnowChunkMe{i}", 3.2, 2), M_SNOW, (14 + dx, YA - 2, 52 + dz)); ch.scale = (1.0, 0.8, 0.7)
    CHUNKS.append(ch); windows_r(ch, [(C["hands"] - 0.02, C["is"])])
fx.rigid(CHUNKS, passive=[GROUND_RB], mass=0.2, friction=0.8, bounce=0.05)
for ch in CHUNKS:
    try:
        ch.rigid_body.kinematic = True; ch.rigid_body.keyframe_insert("kinematic", frame=F(C["hands"]))
        ch.rigid_body.kinematic = False; ch.rigid_body.keyframe_insert("kinematic", frame=F(C["hands"]) + 1)
    except Exception as e: print("chunk kinematic key skipped", e)
# soft broom: handle + bristle head, sweeps across the regulator on "hands" .. "never"
BROOM = empty("Broom", (0, 0, 0))
par(cyl("BroomHandle", 1.1, 110, "Z", (0, 0, 55), M_WOOD, seg=12), BROOM)
par(box("BroomHead", -9, 9, -2.5, 2.5, -6, 0, M_WOOD), BROOM)
par(box("BroomBristle", -8.5, 8.5, -2.0, 2.0, -16, -6, M_BRISTLE), BROOM)
def broom_xf(t):
    u = ease((t - C["hands"] + 0.1) / (C["never"] - C["hands"]))
    sw = math.sin(u * math.pi * 2)
    return (14 + 30 * (1 - u) - 6 + 6 * sw, YA - 14, 52 + 34 - 4 * abs(sw))
bake_loc(BROOM, broom_xf)
bake_rot(BROOM, lambda t: (math.radians(-25), math.radians(35 - 20 * math.sin((t - C["hands"]) * 6)), 0.0))
windows(BROOM, [(C["hands"] - 0.4, C["never"] + 0.1)])
# shovel (the wrong tool): pops in on "never", glows red
SHOV = empty("Shovel", (-10, YA - 24, 40))
par(cyl("ShovelHandle", 1.2, 90, "Z", (0, 0, 50), M_WOOD, seg=12), SHOV)
par(box("ShovelBlade", -12, 12, -0.6, 0.6, -14, 4, M_SHOVEL), SHOV)
bake_rot(SHOV, lambda t: (0.0, math.radians(-18), 0.0))
bake_scale(SHOV, lambda t: (pop(t, C["never"]),) * 3)
windows(SHOV, [(C["never"] - 0.05, C["is"])])
glowc(B_SHOVEL, [(0.0, 0.0, RED), (C["never"], 0.0, RED), (C["never"] + 0.25, 1.4, RED), (C["is"], 0.6, RED)])

# =====================================================================
# SET B: the regulator cut in half (studio, x = X0), drawn ~3x. Section plane y = 0, back halves y 0..8
# =====================================================================
REGB = empty("RegB", (X0, 0, BZ))
def LB(o): return par(o, REGB)
YB0, YB1 = 0.0, 8.0
for nm, x0, x1, z0, z1 in [("Bot", -22, 14, 0, 1.2), ("InTop", -22, -1.6, 5.0, 6.0), ("SeatR", 1.6, 22, 5.0, 6.0), ("WallRLow", 12.8, 14, 1.2, 5.0),
                          ("WallLUp", -14, -12.8, 6.0, 11.0), ("OutTop", 12.8, 22, 10.0, 11.0), ("TopL", -14, -8.5, 10.0, 11.0), ("TopR", 8.5, 12.8, 10.0, 11.0),
                          ("SeatLipL", -2.4, -1.6, 4.2, 5.0), ("SeatLipR", 1.6, 2.4, 4.2, 5.0)]:
    LB(box("RegB" + nm, x0, x1, YB0, YB1, z0, z1, M_CAST))
LB(box("RegBBackPlate", -22, 22, 6.5, 8.0, 0, 11, M_INT))
LB(box("RegBStemGuide", -1.4, 1.4, YB0, YB1, 9.0, 11.0, M_CAST))     # bridge across the opening
LOWCASE = [(8.5, 10.0), (18.5, 13.6), (18.5, 15.0), (8.5, 11.2)]
LB(lathe("RegBLowCase", LOWCASE, M_REG, a0=0.0, ang=math.pi, seg=40))
LB(lathe("RegBFlange", [(16.2, 14.9), (19.6, 14.9), (19.6, 16.3), (16.2, 16.3)], M_REG, a0=0.0, ang=math.pi, seg=40))
BONNET = [(16.2, 16.3), (19.6, 16.3), (19.6, 17.6), (14.5, 24.0), (5.6, 27.0), (5.6, 41.0), (4.4, 41.0), (4.4, 26.0), (13.8, 23.0), (16.2, 17.6)]
LB(lathe("RegBBonnet", BONNET, M_REG, a0=0.0, ang=math.pi, seg=48))
LB(lathe("RegBCap", [(0.0, 41.0), (5.8, 41.0), (5.8, 43.0), (0.0, 43.0)], M_REG, a0=0.0, ang=math.pi, seg=32))
ADJ = LB(lathe("RegBAdjust", [(0.0, 37.0), (4.2, 37.0), (4.2, 40.9), (0.0, 40.9)], M_BRASS, a0=0.0, ang=math.pi, seg=32))
# vent: elbow out of the bonnet, down-turned, screen at the end
vent_b, vent_b_pts = tube("RegBVent", [(17.5, 0, 20.0), (23.0, 0, 20.0), (25.5, 0, 18.0), (25.5, 0, 12.0)], 1.8, M_REG, half=True); LB(vent_b)
VSCREEN = LB(cyl("RegBVentScreen", 1.7, 0.3, "Z", (25.5, 0.6, 11.9), M_GRATE, seg=20))
# moving group: diaphragm + plate + stem + valve disc
DIA = empty("Diaphragm", (0, 0, 0), REGB)
DISC = lathe("RegBDiaphragm", [(0.0, 15.35), (16.1, 15.35), (16.1, 15.85), (0.0, 15.85)], M_RUB, a0=0.0, ang=math.pi, seg=40); par(DISC, DIA)
par(lathe("RegBPlate", [(0.0, 15.85), (9.0, 15.85), (9.0, 16.6), (0.0, 16.6)], M_CAST, a0=0.0, ang=math.pi, seg=32), DIA)
par(lathe("RegBStem", [(0.0, 3.6), (0.6, 3.6), (0.6, 15.4), (0.0, 15.4)], M_STEEL, a0=0.0, ang=math.pi, seg=16), DIA)
VDISC = lathe("RegBValveDisc", [(0.0, 2.8), (2.7, 2.8), (2.7, 3.8), (0.0, 3.8)], M_RUB, a0=0.0, ang=math.pi, seg=24); par(VDISC, DIA)
bake_loc(DIA, lambda t: (0.0, 0.0, dia_d(t)))
# spring: from the plate (z 16.6 + d) up to the adjusting screw (z 37)
SPRING = mesh_obj("RegBSpring", helix_bm(20.0, 3.4, 8, 0.45), M_SPRING); par(SPRING, REGB)
SPRING.location = (0, 0.0, 37.0); SPRING.rotation_euler = (math.pi, 0, 0)
bake_scale(SPRING, lambda t: (1.0, 1.0, (37.0 - (16.6 + dia_d(t))) / 20.0))
# glows on the words
glowc(B_RUB, [(0.0, 0.0, GOLD), (C["diaphragm"] - 0.05, 0.0, GOLD), (C["diaphragm"] + 0.2, 1.6, GOLD), (C["spring"] + 0.3, 0.0, GOLD),
              (C["lifts"] - 0.05, 0.0, GOLD), (C["lifts"] + 0.2, 1.2, GOLD), (C["no"], 0.0, GOLD)])
glowc(B_SPRING, [(0.0, 0.0, GOLD), (C["spring"] - 0.05, 0.0, GOLD), (C["spring"] + 0.2, 1.4, GOLD), (C["house"], 0.0, GOLD),
                 (C["spring2"] - 0.05, 0.0, GOLD), (C["spring2"] + 0.2, 1.4, GOLD), (C["turn"], 0.0, GOLD),
                 (C["wins"] - 0.05, 0.0, GOLD), (C["wins"] + 0.2, 1.4, GOLD), (C["valve"] + 0.2, 0.0, GOLD),
                 (C["spring3"] - 0.05, 0.0, GOLD), (C["spring3"] + 0.2, 1.0, GOLD), (C["vent"], 0.0, GOLD)])

# the vent breathes: air dots in/out + a cyan glow on the vent
M_VENTG, B_VENTG = emit_mat("VentGlow", CYAN, 0.0)
VG = LB(lathe("RegBVentRing", [(1.9, 11.4), (2.3, 11.4), (2.3, 12.2), (1.9, 12.2)], M_VENTG, a0=0.0, ang=2 * math.pi, seg=24, loc=(25.5, 0.6, 0)))
glowc(B_VENTG, [(0.0, 0.0, CYAN), (C["vent"] - 0.45, 0.0, CYAN), (C["vent"] - 0.2, 8.0, CYAN), (C["winter"] + 0.1, 8.0, CYAN), (C["winter"] + 0.3, 0.0, CYAN)])
P_VENT = Path([Vector((X0 + 6, 2.0, BZ + 22)), Vector((X0 + 15, 2.0, BZ + 20.5)), Vector((X0 + 23.5, 0.6, BZ + 20.0)), Vector((X0 + 25.5, 0.6, BZ + 16)),
               Vector((X0 + 25.5, 0.6, BZ + 6))])
AIR_B = flow_beads("VentAir", P_VENT, 12, 0.32, emit_mat("AirBead", (0.9, 0.95, 1.0), 4.0)[0], [(C["above"], C["winter"])],
                   [12.0 * math.sin((t - C["above"]) * 2 * math.pi / 1.6) for t in TS], 0.3)
# gas flow through the regulator: red dense high pressure in, cyan sparse low pressure out; speed follows the valve opening
P_HI = Path([Vector((X0 - 24, 3.0, BZ + 3.1)), Vector((X0 - 3.5, 3.0, BZ + 3.1)), Vector((X0 - 0.9, 3.0, BZ + 4.6)), Vector((X0 - 0.9, 3.0, BZ + 6.0))])
P_LO = Path([Vector((X0 + 0.9, 3.0, BZ + 6.0)), Vector((X0 + 3, 3.0, BZ + 8.0)), Vector((X0 + 13, 3.0, BZ + 8.0)), Vector((X0 + 24, 3.0, BZ + 8.0))])
WIN_B = [(C["inside"], C["then"]), (C["above"], C["winter"])]
BHI = flow_beads("RegHiBead", P_HI, 34, 0.42, M_BEAD_R, WIN_B, cumul(lambda t: 10.0 + 40.0 * flow_rate(t)), 0.9)
BLO = flow_beads("RegLoBead", P_LO, 12, 0.5, M_BEAD_C, WIN_B, cumul(lambda t: 30.0 * flow_rate(t)), 0.9)
# outlet pressure under the diaphragm: cyan haze (ghost), brighter when pressure climbs
M_PRES, PRES_FAC = ghost("PressureHaze", CYAN)
LB(lathe("RegBUnderDia", [(0.0, 11.3), (8.4, 11.3), (16.0, 14.6), (16.0, 15.3), (0.0, 15.3)], M_PRES, a0=0.0, ang=math.pi, seg=32))
LB(box("RegBOutHaze", 2.0, 22, 2.0, 6.4, 6.05, 9.95, M_PRES))
keyval(PRES_FAC, [(0.0, 0.0), (C["house"] - 0.05, 0.0), (C["house"] + 0.3, 0.28), (C["dips"] - 0.05, 0.28), (C["dips"] + 0.4, 0.08),
                  (C["climbs"] - 0.05, 0.08), (C["climbs"] + 0.4, 0.45), (C["no"], 0.30), (C["then"], 0.0)])
# force arrows: gas up (cyan, under the diaphragm), spring down (gold, above the plate)
bma = bmesh.new(); add_arrow(bma, (0, 0), (0, 1), 6.5, 2.2, y=-0.4); ARR_UP = mesh_obj("ArrowUp", bma, M_ARR_C)
bmd = bmesh.new(); add_arrow(bmd, (0, 0), (0, -1), 6.5, 2.2, y=-0.4); ARR_DN = mesh_obj("ArrowDown", bmd, M_ARR_G)
ARR_UP.location = (X0 - 11, 0, BZ + 9.0); ARR_DN.location = (X0 - 11, 0, BZ + 25.5)
def arrow_s(t, on, kind):
    s = pop(t, on)
    if kind == "up":
        if C["dips"] <= t < C["climbs"]: s *= 0.55
        elif C["climbs"] <= t: s *= 1.25
    else:
        if C["wins"] <= t < C["climbs"]: s *= 1.25
        elif C["climbs"] <= t: s *= 0.7
    return s
bake_scale(ARR_UP, lambda t: (arrow_s(t, C["house"], "up"),) * 3); windows(ARR_UP, [(C["house"] - 0.05, C["then"])])
bake_scale(ARR_DN, lambda t: (arrow_s(t, C["spring2"], "dn"),) * 3); windows(ARR_DN, [(C["spring2"] - 0.05, C["then"])])
# studio
box("StudioFloorB", X0 - 250, X0 + 250, -250, 250, -2.0, 0.0, M_STUDIO)
box("BackdropB", X0 - 250, X0 + 250, 60, 62, -2, 300, M_BACK)
box("PlinthB", X0 - 24, X0 + 26, -6, 9, 0.0, BZ - 0.2, M_STUDIO)
GRIT = obj_from("Grit", sphere_mesh("GritMe", 0.25, 1), M_FOUND)
fx.scatter(bpy.data.objects["StudioFloorB"], GRIT, density=0.02, scale_min=0.4, scale_max=1.4, seed=3)
# smell gauge (x = GX): a glass tube = gas in the air; gold ring = you smell it (1/5), red ring = it can burn (lower explosive limit)
GZ0, GH = 2.0, 70.0
full_cyl("GaugeBase", 7.0, GX, 0, 0.0, GZ0, M_STEEL)
GT = full_cyl("GaugeTube", 4.0, GX, 0, GZ0, GZ0 + GH, M_GLASS)
GFILL = full_cyl("GaugeFill", 3.4, GX, 0, 0.0, 1.0, M_FILL); GFILL.location = (0, 0, GZ0)
def fill_h(t):
    if t < C["smell2"]: return 0.001
    return 0.001 + (GH * 0.2) * ease((t - C["smell2"]) / (C["long"] - C["smell2"] + 0.3))
bake_scale(GFILL, lambda t: (1.0, 1.0, fill_h(t)))
RING_S = torus("GaugeRingSmell", 4.6, 0.45, M_RING_G, (GX, 0, GZ0 + GH * 0.2))
RING_B = torus("GaugeRingBurn", 4.6, 0.45, M_RING_R, (GX, 0, GZ0 + GH))
glowc(B_RING_G, [(0.0, 2.0, GOLD), (C["long"] + 0.1, 2.0, GOLD), (C["long"] + 0.3, 12.0, GOLD), (C["only"], 4.0, GOLD)])
glowc(B_RING_R, [(0.0, 2.0, RED), (C["burn"] - 0.05, 2.0, RED), (C["burn"] + 0.2, 10.0, RED), (C["only"], 4.0, RED)])

# =====================================================================
# SET C: the meter cut in half (x = MX): two bellows fill and empty in turn, flag rods turn the crank, the dials add it up
# =====================================================================
METB = empty("MeterB", (MX, 0, MZ))
def LM(o): return par(o, METB)
for nm, x0, x1, z0, z1 in [("Bot", -17, 17, 0, 1.2), ("Top", -17, 17, 40, 41.2), ("L", -17, -15.8, 0, 41.2), ("R", 15.8, 17, 0, 41.2),
                          ("Mid", -15.8, 15.8, 22.0, 23.2), ("Div", -0.6, 0.6, 1.2, 22.0)]:
    LM(box("MeterB" + nm, x0, x1, 0.0, 10.0, z0, z1, M_METER))
LM(box("MeterBBack", -17, 17, 9.0, 10.0, 0, 41.2, M_INT))
LM(box("MeterBInlet", -12, -7, 2.0, 7.0, 41.2, 46, M_STEEL)); LM(box("MeterBOutlet", 7, 12, 2.0, 7.0, 41.2, 46, M_STEEL))
def bellows_bm(n=7, r0=6.0, r1=7.2, length=8.0):
    prof = []
    for i in range(n * 2 + 1):
        prof.append((r1 if i % 2 else r0, length * i / (n * 2)))
    return prof
BEL = []
for i, sx in enumerate((-1, 1)):
    piv = empty(f"BellowsPiv{i}", (sx * 1.2, 4.5, 11.0), METB)
    prof = [(0.0, 0.0)] + bellows_bm() + [(0.0, 8.0)]
    b_ = lathe(f"Bellows{i}", prof, M_BEL, a0=0.0, ang=math.pi, seg=40); par(b_, piv)
    b_.rotation_euler = (0, math.radians(90 * sx), 0)          # axis along +-X
    plate = cyl(f"BellowsPlate{i}", 6.6, 0.6, "X", (0, 0, 0), M_CAST, seg=32); par(plate, piv)
    BEL.append((piv, b_, plate, sx))
def bel_len(t, i):
    ph = (t * 2 * math.pi / 1.1) + (0 if i == 0 else math.pi / 2)
    run = 1.0 if C["then"] - 0.3 <= t < C["above"] else 0.0
    return 8.0 + run * 3.0 * math.sin(ph)
for i, (piv, b_, plate, sx) in enumerate(BEL):
    bake_scale(b_, lambda t, i=i: (1.0, 1.0, bel_len(t, i) / 8.0))
    bake_loc(plate, lambda t, i=i, sx=sx: (sx * bel_len(t, i), 0.0, 0.0))
M_BELG, B_BELG = emit_mat("BellowsGas", CYAN, 0.0)
glowc(B_BEL, [(0.0, 0.0, CYAN), (C["bellows"] - 0.05, 0.0, CYAN), (C["bellows"] + 0.2, 0.8, CYAN), (C["above"], 0.0, CYAN)])
# crank on top (valve chamber) turned by two flag rods
CRANK = empty("Crank", (0, 4.0, 31.0), METB)
par(cyl("CrankHub", 1.4, 3.0, "Y", (0, 0, 0), M_BRASS, seg=20), CRANK)
par(box("CrankArm", -0.5, 0.5, -0.6, 0.6, 0.0, 4.5, M_BRASS), CRANK)
def crank_a(t):
    run = C["then"] - 0.3 <= t < C["above"]
    return (t * 2 * math.pi / 1.1) if run else 0.0
bake_rot(CRANK, lambda t: (0.0, crank_a(t), 0.0))
for i in range(2):
    rod = LM(box(f"FlagRod{i}", -0.35, 0.35, 3.5, 4.5, 12.0, 30.0, M_STEEL))
    bake_rot(rod, lambda t, i=i: (0.0, 0.18 * math.sin(t * 2 * math.pi / 1.1 + i * math.pi / 2) * (1 if C["then"] - 0.3 <= t < C["above"] else 0), 0.0))
    rod.location = ((-1) ** i * 4.0, 0.0, 0.0)
VCOV = []
for i, vx in enumerate((-8, 8)):
    vc = LM(box(f"ValveCover{i}", -3.5, 3.5, 2.0, 7.0, 23.2, 24.4, M_BRASS))
    bake_loc(vc, lambda t, i=i, vx=vx: (vx + 1.6 * math.sin(t * 2 * math.pi / 1.1 + i * math.pi / 2) * (1 if C["then"] - 0.3 <= t < C["above"] else 0), 0.0, 0.0))
# register: 4 dials on a panel in front of the cut (they show the count; pointers turn faster per dial)
LM(box("RegisterPanel", -12, 12, -1.6, -0.2, 32.5, 39.0, M_DIAL))
DIALS_C = []
for i, dx in enumerate((-8.4, -2.8, 2.8, 8.4)):
    LM(cyl(f"RegDial{i}", 2.3, 0.3, "Y", (dx, -1.75, 35.75), M_DIAL, seg=32))
    LM(torus(f"RegDialRim{i}", 2.4, 0.18, M_PTR, (0, 0, 0)))
    pv = empty(f"RegPtr{i}", (dx, -2.0, 35.75), METB)
    par(box(f"RegPtrBar{i}", -0.22, 0.22, -0.15, 0.15, 0.0, 2.0, M_PTR), pv)
    rate = (0.15, 0.6, 2.4, 9.6)[3 - i] * (1 if i % 2 else -1)
    def ptr(t, rate=rate):
        u = max(0.0, min(t, C["above"]) - (C["then"] - 0.3))
        return (0.0, rate * u, 0.0)
    bake_rot(pv, ptr); DIALS_C.append(pv)
for o in bpy.data.objects:
    if o.name.startswith("RegDialRim"):
        idx = int(o.name[-1]); o.location = ((-8.4, -2.8, 2.8, 8.4)[idx], -1.9, 35.75); o.rotation_euler = (math.pi / 2, 0, 0)
glowc(B_DIAL, [(0.0, 0.0, GOLD), (C["stroke"] - 0.05, 0.0, GOLD), (C["stroke"] + 0.2, 0.7, GOLD), (C["feet"] + 0.4, 0.0, GOLD)])
# gas through the meter (cyan): inlet -> left/right chambers -> outlet
P_MET = Path([Vector((MX - 9.5, 3.0, MZ + 46)), Vector((MX - 9.5, 3.0, MZ + 26)), Vector((MX - 11, 3.0, MZ + 18)), Vector((MX - 11, 3.0, MZ + 4)),
              Vector((MX + 11, 3.0, MZ + 4)), Vector((MX + 11, 3.0, MZ + 18)), Vector((MX + 9.5, 3.0, MZ + 26)), Vector((MX + 9.5, 3.0, MZ + 46))])
BMET = flow_beads("MeterBead", P_MET, 26, 0.5, M_BEAD_C, [(C["then"], C["above"])], cumul(lambda t: 22.0), 0.8)
box("StudioFloorC", MX - 250, MX + 250, -250, 250, -2.0, 0.0, M_STUDIO)
box("BackdropC", MX - 250, MX + 250, 60, 62, -2, 300, M_BACK)
box("PlinthC", MX - 20, MX + 20, -4, 12, 0.0, MZ - 0.2, M_STUDIO)

# =====================================================================
# SET D: stove (x = SX): one burner, a small blue flame = a quarter psi is all it needs
# =====================================================================
box("StoveBody", SX - 38, SX + 38, -30, 30, 0, 90, M_STOVE)
box("StoveTop", SX - 38, SX + 38, -30, 30, 90, 92, M_GRATE)
box("StoveBack", SX - 38, SX + 38, 26, 32, 92, 110, M_STOVE)
for i, (dx, dy) in enumerate([(-17, -12), (17, -12), (-17, 12), (17, 12)]):
    torus(f"Burner{i}", 5.0 if i == 0 else 4.0, 0.9, M_GRATE, (SX + dx, dy, 92.8))
    for k in range(4):
        a = k * math.pi / 2
        box(f"Grate{i}_{k}", SX + dx + 2.5 * math.cos(a) - 0.4, SX + dx + 8.5 * math.cos(a) + 0.4, dy + 2.5 * math.sin(a) - 0.4, dy + 8.5 * math.sin(a) + 0.4, 93.5, 95.0, M_GRATE)
FLAME = empty("Flame", (SX - 17, -12, 93.4))
for k in range(20):
    a = 2 * math.pi * k / 20
    fl = cyl(f"FlameTip{k}", 0.55, 2.2, "Z", (5.0 * math.cos(a), 5.0 * math.sin(a), 1.1), M_FLAME, seg=8); par(fl, FLAME)
    fl.scale = (1, 1, 1)
bake_scale(FLAME, lambda t: (1.0, 1.0, 0.8 + 0.25 * math.sin(t * 23) * math.sin(t * 7)))
glowc(B_FLAME, [(0.0, 0.0, (0.25, 0.55, 1.0)), (C["stove"] - 0.05, 0.0, (0.25, 0.55, 1.0)), (C["stove"] + 0.25, 14.0, (0.25, 0.55, 1.0))])
box("KitchenFloor", SX - 250, SX + 250, -250, 250, -2, 0, M_STUDIO)
box("KitchenWall", SX - 250, SX + 250, 32, 34, -2, 300, tiles("KitchenTile", (0.80, 0.80, 0.78), (0.74, 0.75, 0.74), 0.09))

# =====================================================================
# SET E: a generic 1930s two-story brick school block (no people), dim, red under-glow on "blew"
# =====================================================================
box("SchoolBody", SCX - 120, SCX + 120, 0, 60, 0, 120, M_BRICK)
box("SchoolRoofTrim", SCX - 125, SCX + 125, -4, 64, 120, 126, M_FOUND)
box("SchoolDoor", SCX - 12, SCX + 12, -1.5, 1, 0, 34, M_DARKWIN)
for row, zz in enumerate((22, 76)):
    for k in range(8):
        xx = SCX - 105 + k * 30
        if row == 0 and abs(xx - SCX) < 20: continue
        box(f"SchoolWin{row}_{k}", xx - 8, xx + 8, -1.5, 1, zz, zz + 30, M_DARKWIN)
box("SchoolGround", SCX - 400, SCX + 400, -400, 400, -2, 0, M_STUDIO)
box("SchoolBackdrop", SCX - 400, SCX + 400, 150, 152, -2, 400, M_BACK)
glowc(B_DARKWIN, [(0.0, 0.0, (1.0, 0.35, 0.15)), (C["blew"] - 0.05, 0.0, (1.0, 0.35, 0.15)), (C["blew"] + 0.15, 6.0, (1.0, 0.35, 0.15)),
                  (C["died"], 0.6, (1.0, 0.35, 0.15)), (C["now"], 0.3, (1.0, 0.35, 0.15))])
SCH_SMK = box("SchoolSmokeEm", SCX - 100, SCX + 100, 5, 55, 126, 127, None); SCH_SMK.hide_render = True; SCH_SMK.display_type = "WIRE"
pm_smk = fx.particles(SCH_SMK, "dust", F(C["blew"]), F(C["now"]), count=500)
try:
    ps_ = pm_smk.particle_system.settings; ps_.particle_size = 3.0; ps_.normal_factor = 30.0; ps_.lifetime = 90; ps_.effector_weights.gravity = -0.02; ps_.brownian_factor = 6.0
    b_ = ps_.instance_object.data.materials[0].node_tree.nodes.get("Principled BSDF"); b_.inputs["Base Color"].default_value = (0.12, 0.11, 0.11, 1)
except Exception as e: print("[fx] school smoke tune skipped:", e)
SCHL_d = bpy.data.lights.new("SchoolGlow", "AREA"); SCHL_d.size = 200; SCHL_d.color = (1.0, 0.35, 0.15)
SCHL = bpy.data.objects.new("SchoolGlow", SCHL_d); scene.collection.objects.link(SCHL); SCHL.location = (SCX, -150, 10); SCHL.rotation_euler = (math.radians(-70), 0, 0)
bake_scalar(SCHL_d, "energy", [0.0 if t < C["blew"] else 2.5e5 * (1 - 0.8 * lin((t - C["blew"]) / 2.5)) * (0.85 + 0.15 * math.sin(t * 13)) for t in TS])

# =====================================================================
# SET F: odorant injector on a cut-open main (x = IX): a drop of mercaptan, gold dots mix into the cyan gas
# =====================================================================
IPIPE = [(IX - 70, 0.0, 15.0), (IX + 70, 0.0, 15.0)]
ip_bk, ip_fr, ip_pts = pipe2("InjMain", IPIPE, 7.0, M_PE, seg=36); ip_fr.hide_render = True; ip_fr.hide_viewport = True
TANK = full_cyl("OdorTank", 7.0, IX - 15, 0.0, 40.0, 66.0, M_GLASS)
OLIQ = full_cyl("OdorLiquid", 6.3, IX - 15, 0.0, 40.6, 58.0, M_FILL)
full_cyl("OdorTankCap", 7.4, IX - 15, 0.0, 66.0, 68.0, M_STEEL)
full_cyl("OdorFeed", 0.9, IX - 15, 0.0, 22.0, 40.0, M_STEEL)
box("OdorPump", IX - 21, IX - 9, -5, 5, 30, 36, M_CAST)
for k in range(3): full_cyl(f"InjLeg{k}", 0.8, IX - 15 + (k - 1) * 8, 4.0, 0.0, 40.0, M_STEEL)
P_INJ = Path([Vector((IX - 72, 2.5, 15.0)), Vector((IX + 72, 2.5, 15.0))])
BINJ = flow_beads("InjGas", P_INJ, 40, 0.7, M_BEAD_C, [(C["now"], C["smell2"])], cumul(lambda t: 30.0), 4.5)
P_ODOR = Path([Vector((IX - 15, 2.5, 20.0)), Vector((IX - 5, 2.5, 15.5)), Vector((IX + 72, 2.5, 15.0))])
BODR = flow_beads("InjOdor", P_ODOR, 24, 0.65, M_BEAD_G, [(C["mercaptan"], C["smell2"])], cumul(lambda t: 30.0), 4.0)
glowc(B_FILL, [(0.0, 3.0, GOLD)])
# Mantaflow: the odorant drop falling from the feed into the pipe (laptop --bake-fluid; hidden without the cache)
FL_DOM = box("FluidDomain", IX - 24, IX - 6, -6.0, 6.0, 8.0, 24.0, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("FluidInflow", sphere_mesh("FluidInMe", 0.7, 2), None, (IX - 15, 0.0, 22.6)); FL_IN.display_type = "WIRE"; FL_IN.hide_render = True
fx.fluid_domain(FL_DOM, FL_IN, eff=[ip_bk], res=48, start=F(C["sulfur"]), end=F(C["sulfur"] + 2.5), cache_dir=os.path.join(HERE, "cache_fluid"))
FL_DOM.data.materials.append(M_FILL)
windows(FL_DOM, [(C["sulfur"], C["smell2"])] if FLUID_BAKE else [])
if not FLUID_BAKE: FL_DOM.hide_render = True
box("StudioFloorF", IX - 250, IX + 250, -250, 250, -2.0, 0.0, M_STUDIO)
box("BackdropF", IX - 250, IX + 250, 60, 62, -2, 300, M_BACK)

# ================= lights + world =================
fx.hdri("sunset", strength=0.55, rotation_deg=200.0, show_background=True)
fx.glare(threshold=1.0, strength=0.55, size=7)
def area(name, loc, size, energy, rgb=(1, 1, 1)):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
def aim(o, target):
    d = Vector(target) - o.location; o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
for nm, loc, tgt, size, en, rgb in [
        ("KeyA", (-120, -220, 200), (20, 6, 60), 150, 4.0e4, (1.0, 0.82, 0.65)), ("FillA", (200, -200, 80), (20, 6, 60), 150, 1.2e4, (0.65, 0.75, 1.0)),
        ("SoilA", (-250, -220, -40), (-250, 0, -80), 300, 2.0e5, (1.0, 0.9, 0.8)), ("SoilB", (-480, -120, -60), (-480, 0, -100), 120, 4.0e4, (1.0, 0.9, 0.8)),
        ("KeyB", (X0 - 50, -80, BZ + 60), (X0, 0, BZ + 18), 60, 1.6e4, (1.0, 0.95, 0.9)), ("RimB", (X0 + 60, 40, BZ + 40), (X0, 0, BZ + 18), 50, 8.0e3, (0.6, 0.75, 1.0)),
        ("GaugeL", (GX - 60, -80, 60), (GX, 0, 35), 60, 8.0e3, (1.0, 0.95, 0.9)),
        ("KeyC", (MX - 50, -80, MZ + 60), (MX, 0, MZ + 20), 60, 1.6e4, (1.0, 0.95, 0.9)), ("RimC", (MX + 60, 40, MZ + 40), (MX, 0, MZ + 20), 50, 8.0e3, (0.6, 0.75, 1.0)),
        ("KeyD", (SX - 80, -150, 220), (SX, 0, 90), 120, 2.5e4, (1.0, 0.92, 0.82)),
        ("KeyE", (SCX - 200, -300, 300), (SCX, 0, 60), 200, 1.5e4, (0.55, 0.62, 0.85)),
        ("KeyF", (IX - 50, -90, 80), (IX, 0, 25), 60, 1.6e4, (1.0, 0.95, 0.9)), ("RimF", (IX + 60, 40, 60), (IX, 0, 25), 50, 8.0e3, (0.6, 0.75, 1.0))]:
    o, _ = area(nm, loc, size, en, rgb); aim(o, tgt)

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 6000
def cB(dx, dy, dz): return (X0 + dx, dy, BZ + dz)
def cC(dx, dy, dz): return (MX + dx, dy, MZ + dz)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (50, -165, 72), (24, 6, 66), 33),                                      # hook: the meter set, x-ray riser, push-in
    (C["in"] - 0.05, (36, -115, 66), (22, 6, 62), 35),
    (C["in"], (SCX + 70, -430, 95), (SCX, 0, 60), 30, "cut"),                    # 1937: a generic school block, dim
    (C["now"] - 0.05, (SCX + 35, -350, 85), (SCX, 0, 60), 30),
    (C["now"], (IX + 18, -95, 38), (IX - 2, 0, 28), 35, "cut"),                  # odorant drop into the main
    (C["smell2"] - 0.05, (IX + 10, -78, 34), (IX - 4, 0, 26), 36),
    (C["smell2"], (GX + 25, -125, 42), (GX, 0, 38), 35, "cut"),                  # smell gauge: gold ring long before the red ring
    (C["only"] - 0.05, (GX + 18, -112, 40), (GX, 0, 38), 35),
    (C["only"], (-20, -230, 10), (-40, 0, -20), 26, "cut"),                      # riser dives into the soil, service line runs to the street
    (C["main"] - 0.05, (-150, -240, -20), (-200, 0, -50), 26),
    (C["main"], (-420, -210, -55), (-470, 0, -95), 30, "cut"),                   # the main under the street, red, high pressure
    (C["stove"] - 0.05, (-440, -185, -70), (-475, 0, -100), 32),
    (C["stove"], (SX + 45, -130, 155), (SX - 17, -12, 93), 35, "cut"),           # a quarter psi: a small blue flame
    (C["bell"] - 0.05, (SX + 30, -95, 135), (SX - 17, -12, 93), 38),
    (C["bell"], (40, -125, 80), (28, 6, 74), 36, "cut"),                         # the bell by the meter = the regulator
    (C["inside"] - 0.05, (36, -110, 78), (28, 6, 73), 37),
    (C["inside"], cB(8, -100, 26), cB(2, 0, 20), 35, "cut"),                     # regulator cut in half
    (C["diaphragm"], cB(4, -78, 22), cB(1, 0, 18), 36),
    (C["house"] - 0.05, cB(2, -74, 20), cB(0, 0, 16), 36),
    (C["house"], cB(-4, -80, 16), cB(-2, 0, 14), 35, "cut"),                     # forces: gas up, spring down
    (C["turn"] - 0.05, cB(-3, -78, 17), cB(-1, 0, 15), 35),
    (C["turn"], cB(6, -92, 22), cB(2, 0, 17), 35, "cut"),                        # furnace on / off: valve opens / shuts
    (C["no"] - 0.05, cB(5, -86, 21), cB(2, 0, 17), 35),
    (C["no"], cB(10, -104, 26), cB(2, 0, 20), 34),
    (C["then"], cC(6, -100, 26), cC(0, 0, 22), 35, "cut"),                       # the meter cut in half: bellows, crank, dials
    (C["stroke"] - 0.05, cC(4, -84, 25), cC(0, 0, 23), 36),
    (C["stroke"], cC(2, -60, 36), cC(0, 0, 33), 38, "cut"),
    (C["above"] - 0.05, cC(2, -56, 36), cC(0, 0, 33), 38),
    (C["above"], cB(32, -62, 26), cB(16, 0, 19), 40, "cut"),                     # the vent above the spring breathes
    (C["winter"] - 0.05, cB(30, -56, 24), cB(18, 0, 17), 40),
    (C["winter"], (44, -100, 78), (24, 6, 62), 34, "cut"),                       # winter: snow + ice block the vent
    (C["spike"], (38, -82, 74), (24, 6, 64), 35),
    (C["so"] - 0.05, (36, -80, 73), (24, 6, 64), 35),
    (C["so"], (28, -108, 70), (22, 6, 58), 33, "cut"),                           # clear it by hand / soft broom, never a shovel
    (C["is"] - 0.05, (26, -118, 68), (18, 6, 56), 32),
    (C["is"], (70, -250, 115), (45, 10, 92), 30, "cut"),                         # CTA: pull-out to the house wall
    (DUR, (90, -330, 140), (50, 10, 105), 30),
]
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(22.0, 0.15 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
fill_d = bpy.data.lights.new("CamFill", "AREA"); fill_d.size = 20; fill_d.color = (0.95, 0.95, 1.0)
bake_scalar(fill_d, "energy", [max(50.0, min(2.0e4, 0.06 * (cl - ct).length ** 2)) for cl, ct in zip(cam_loc, cam_tgt)])
fill = bpy.data.objects.new("CamFill", fill_d); scene.collection.objects.link(fill)
fill.parent = cam; fill.matrix_parent_inverse = Matrix.Identity(4); fill.location = (6, 8, 0)
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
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
print("Cycles device:", scene.cycles.device)
scene.cycles.samples = int(arg("--samples", "24")); scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = 0.03
scene.cycles.use_denoising = True
try: scene.cycles.denoiser = "OPTIX" if use_gpu else "OPENIMAGEDENOISE"
except Exception: pass
scene.cycles.max_bounces = 6; scene.cycles.transmission_bounces = 4; scene.cycles.transparent_max_bounces = 12; scene.cycles.volume_bounces = 0
scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
r.use_persistent_data = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
r.fps = FPS; scene.frame_start, scene.frame_end = 1, FRAMES
r.use_motion_blur = False
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try: scene.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
scene.view_settings.exposure = float(arg("--exposure", "-0.2"))
prefs.keyframe_new_interpolation_type = "BEZIER"

# ================= simulations =================
fx.bake_rigid(F(C["hands"]) - 2, F(C["is"]) + 5)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
def W(o, p=(0, 0, 0)): return ("obj", o, p)
AP = {
    "riser": (-3.0, YA - 3.0, 38.0), "regulator": W(REG_A, (0, -12, 14)), "meter": (43.0, YA - 9.6, 84.0), "vent_a": W(VENT_A_TIP, (0, -2, 0)),
    "main": (-480.0, -0.5, -110.0), "service": (-60.0, -0.5, -63.0), "burner": (SX - 17, -12, 97.0), "tank": (IX - 15, -7.0, 58.0),
    "smellring": (GX + 4.6, 0.0, GZ0 + GH * 0.2), "burnring": (GX + 4.6, 0.0, GZ0 + GH),
    "diaphragm": W(DIA, (12.0, -0.5, 15.6)), "spring": (X0 + 3.6, -0.5, BZ + 30.0), "valve": W(DIA, (2.7, -0.5, 3.3)), "vent_b": (X0 + 25.5, -0.5, BZ + 12.5),
    "inlet_b": (X0 - 20.0, -0.5, BZ + 3.0), "outlet_b": (X0 + 20.0, -0.5, BZ + 8.0),
    "bellows": (MX - 9.0, -0.5, MZ + 11.0), "dials": (MX, -2.0, MZ + 39.0), "crank": (MX, 0.0, MZ + 31.0),
    "broom": W(BROOM, (0, -3, -10)), "shovel": W(SHOV, (0, -1, -5)),
}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p_v = p_[1].matrix_world @ Vector(p_[2]) if isinstance(p_[0], str) else Vector(p_)
        p = world_to_camera_view(scene, cam, p_v)
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
strokes = []
t_ = C["then"] - 0.3
while t_ < C["above"] - 0.2: strokes.append(round(t_, 3)); t_ += 0.55
breaths = []
t_ = C["above"]
while t_ < C["winter"]: breaths.append(round(t_, 3)); t_ += 0.8
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "xray": [RR(a, b) for a, b in XRAY_A], "odor_in": round(C["rotten"], 3),
          "leak": RR(C["leak"] - 0.4, C["in"]), "danger": round(C["explode"], 3), "blew": round(C["blew"], 3), "drip": round(C["sulfur"], 3),
          "gauge_fill": RR(C["smell2"], C["long"] + 0.3), "smell_ring": round(C["long"] + 0.3, 3), "burn_ring": round(C["burn"], 3),
          "main_glow": round(C["main"], 3), "flame_on": round(C["stove"], 3), "bell_glow": round(C["bell"], 3),
          "valve_open": round(C["dips"], 3), "valve_shut": round(C["climbs"] + 0.6, 3), "arrow_up": round(C["house"], 3), "arrow_down": round(C["spring2"], 3),
          "strokes": strokes, "breaths": breaths, "snow": round(C["snow"], 3), "ice": round(C["ice"], 3), "spike": round(C["spike"], 3),
          "drop": round(C["drop"], 3), "sweep": RR(C["hands"] - 0.1, C["never"]), "chunks_fall": round(C["hands"], 3), "shovel": round(C["never"], 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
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
