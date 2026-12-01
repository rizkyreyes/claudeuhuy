# Furnace heat exchanger (3d-51): "The fire in your furnace never touches the air you breathe. A thin metal wall keeps them apart,
# and if it cracks, carbon monoxide can ride your ducts into every room." Inducer -> burners fire into the sealed heat exchanger ->
# the blower waits, then pushes house air through the filter and across the hot metal -> warm air out the vents, exhaust up the flue.
# Newer furnaces add a second heat exchanger (exhaust cool enough for a plastic pipe). Heat cycles can crack the metal over the years,
# a clogged filter makes it run too hot; through a crack exhaust can slip into the air stream; CO has no color and no smell ->
# annual check + CO alarm. Illustrative, 1 unit = 1 cm. Sets along X: A 0 basement furnace cutaway, H 1500 house section,
# D 3000 macro of the heat-exchanger wall, T 3300 thermostat wall, E 3600 CO alarm wall. Generic parts, no brand, no text, no people.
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
CUES = [("the0","The"),("fire","fire"),("furnace","furnace"),("never","never"),("touches","touches"),("air","air"),("breathe","breathe."),
  ("thin","thin"),("metal","metal"),("wall","wall"),("keeps","keeps"),("apart","apart,"),("and","and"),("cracks","cracks,"),("carbon","carbon"),
  ("ride","ride"),("ducts","ducts"),("every","every"),("room","room."),("when","When"),("thermostat","thermostat"),("calls","calls"),("heat","heat,"),
  ("small","small"),("fan","fan"),("inducer","inducer"),("starts","starts"),("first","first"),("clears","clears"),("exhaust","exhaust."),
  ("then","Then"),("burners","burners"),("light","light,"),("flames","flames"),("fire2","fire"),("sealed","sealed"),("chamber","chamber,"),
  ("heat2","heat"),("exchanger","exchanger."),("outside","Outside"),("chamber2","chamber,"),("bigger","bigger"),("blower","blower,"),("waits","waits"),
  ("moment","moment"),("cold","cold"),("air2","air."),("then2","Then"),("pulls","pulls"),("house","house"),("filter","filter"),("pushes","pushes"),
  ("across","across"),("hot","hot"),("metal2","metal."),("air3","air"),("picks","picks"),("heat3","heat,"),("never2","never"),("exhaust2","exhaust,"),
  ("flows","flows"),("vents","vents."),("exhaust3","exhaust"),("goes","goes"),("other","other"),("up","up"),("flue","flue"),("pipe","pipe"),
  ("outdoors","outdoors."),("many","Many"),("newer","newer"),("add","add"),("second","second"),("exchanger2","exchanger"),("much","much"),
  ("exhaust4","exhaust"),("plastic","plastic"),("pipe2","pipe."),("but","But"),("metal3","metal"),("heats","heats"),("cools","cools"),("time","time"),
  ("runs","runs."),("after","After"),("years","years"),("crack","crack."),("clogged","clogged"),("filter2","filter"),("worse","worse,"),
  ("metal4","metal"),("hot2","hot."),("through","Through"),("crack2","crack,"),("exhaust5","exhaust"),("slip","slip"),("stream","stream."),
  ("carbon2","Carbon"),("color","color"),("smell","smell."),("thats","That's"),("safety","safety"),("agencies","agencies"),("checked","checked"),
  ("year","year,"),("put","put"),("alarm","alarm"),("home","home."),("when2","When"),("change","change"),("filter3","filter?"),("tell","Tell"),
  ("comments","comments.")]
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
CL = coll("Furnace")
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
M_CAB, B_CAB = mat("CabinetPaint", (0.60, 0.61, 0.60), rough=0.42, metallic=0.3, emit_rgb=GREEN)
M_GALV, _ = mat("Galvanized", (0.62, 0.64, 0.67), rough=0.32, metallic=0.9, noise=6)
M_HX, B_HX = mat("HeatExchanger", (0.42, 0.40, 0.39), rough=0.35, metallic=1.0, emit_rgb=ORANGE)
M_HXSEC, B_HXSEC = mat("HXSection", (1.0, 0.85, 0.65), rough=0.3, emit_rgb=(1.0, 0.75, 0.45)); B_HXSEC.inputs["Emission Strength"].default_value = 0.6
M_FLAME, B_FLAME = emit_mat("Flame", (1.0, 0.52, 0.16), 16.0)
M_BLUEF, B_BLUEF = emit_mat("FlameCore", (0.25, 0.5, 1.0), 14.0)
M_BURN, _ = mat("Burner", (0.22, 0.22, 0.23), rough=0.4, metallic=0.9)
M_GASP, _ = mat("GasPipe", (0.04, 0.04, 0.045), rough=0.5, metallic=0.6)
M_VALVE, _ = mat("GasValve", (0.12, 0.12, 0.13), rough=0.4, metallic=0.5)
M_WHEEL, _ = mat("BlowerWheel", (0.30, 0.31, 0.33), rough=0.35, metallic=1.0)
M_MOTOR, _ = mat("Motor", (0.08, 0.08, 0.09), rough=0.45, metallic=0.6)
M_FLUE, B_FLUE = mat("FlueSteel", (0.80, 0.81, 0.83), rough=0.22, metallic=1.0, emit_rgb=GOLD)
M_PVC, B_PVC = mat("PVC", (0.93, 0.93, 0.91), rough=0.3, emit_rgb=GOLD)
M_SS, B_SS = mat("Stainless", (0.85, 0.86, 0.88), rough=0.18, metallic=1.0, emit_rgb=CYAN)
M_HOSE, _ = mat("Hose", (0.85, 0.90, 0.92), rough=0.15, alpha=1.0)
def filter_mat(name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = 1.6; L.new(tc.outputs["Object"], wv.inputs["Vector"])
    clean = mix_rgb(nt, wv.outputs["Fac"], (0.70, 0.70, 0.66), (0.97, 0.97, 0.94))
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.4; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    dirt = mix_rgb(nt, nz.outputs["Fac"], (0.18, 0.16, 0.14), (0.38, 0.35, 0.31))
    fac = VALUE(nt, "Dirt", [(0, 0.0), (C["clogged"] - 0.05, 0.0), (C["clogged"] + 0.6, 0.9), (DUR, 0.9)])
    L.new(mix_rgb(nt, fac, clean, dirt), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
    b.inputs["Emission Color"].default_value = (*GOLD, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
M_FILT, B_FILT = filter_mat("Filter")
M_CARD, _ = mat("FilterFrame", (0.55, 0.42, 0.26), rough=0.8)
M_DUST, _ = mat("Dust", (0.22, 0.20, 0.18), rough=0.95)
M_CONC, _ = mat("Concrete", (0.36, 0.36, 0.35), rough=0.85, noise=3)
M_BLOCK = tiles("BlockWall", (0.42, 0.42, 0.41), (0.38, 0.38, 0.37), 0.025)
M_WOOD, _ = mat("Joist", (0.55, 0.40, 0.24), rough=0.7, noise=2)
M_AIRB, B_AIRB = emit_mat("AirBead", CYAN, 5.0)
M_WARMB, B_WARMB = emit_mat("WarmBead", GOLD, 5.0)
M_HOTB, B_HOTB = emit_mat("HotGasBead", ORANGE, 6.0)
M_EXB, B_EXB = emit_mat("ExhaustBead", (0.80, 0.82, 0.86), 2.0)
M_COB, FAC_COB = ghost("COBead", RED)
M_COROOM, FAC_COROOM = ghost("CORoom", (1.0, 0.25, 0.2))
M_WARMROOM, FAC_WARMROOM = ghost("WarmRoom", (1.0, 0.62, 0.25))
M_RED, B_RED = emit_mat("Warn", RED, 0.0)
M_GREEN, B_GREEN = emit_mat("CheckGreen", GREEN, 0.0)
M_GOLDG, B_GOLDG = emit_mat("GoldGlow", GOLD, 0.0)
M_IGN, B_IGN = emit_mat("Igniter", (1.0, 0.45, 0.1), 0.0)
M_BACK, _ = mat("Backdrop", (0.05, 0.055, 0.07), rough=0.8)
M_TABLE, _ = mat("StudioFloor", (0.03, 0.032, 0.036), rough=0.25)
M_PAINT, _ = mat("WallPaint", (0.78, 0.72, 0.62), rough=0.7)
M_PAINT2, _ = mat("WallPaint2", (0.55, 0.66, 0.70), rough=0.7)
M_FLOOR, _ = mat("WoodFloor", (0.50, 0.34, 0.20), rough=0.45, noise=4)
M_SOIL, _ = mat("Soil", (0.26, 0.18, 0.12), rough=0.95, noise=1.5)
M_SNOW, _ = mat("Snow", (0.92, 0.94, 0.98), rough=0.6, noise=1)
M_ROOF, _ = mat("Shingles", (0.20, 0.17, 0.16), rough=0.8, noise=3)
M_SIDING, _ = mat("Siding", (0.86, 0.85, 0.80), rough=0.6)
M_SOFA, _ = mat("Sofa", (0.22, 0.32, 0.45), rough=0.8)
M_BED, _ = mat("Bed", (0.85, 0.82, 0.76), rough=0.8)
M_RUG, _ = mat("Rug", (0.55, 0.25, 0.18), rough=0.9)
M_DESK, _ = mat("Desk", (0.40, 0.28, 0.18), rough=0.6)
M_PLASTIC, _ = mat("WhitePlastic", (0.92, 0.92, 0.90), rough=0.3)
M_PLATE, B_PLATE = mat("HXPlate", (0.46, 0.44, 0.42), rough=0.32, metallic=1.0, emit_rgb=ORANGE)
M_PLATESEC, B_PLATESEC = mat("HXPlateCut", (1.0, 0.9, 0.75), rough=0.3, emit_rgb=(1.0, 0.85, 0.6)); B_PLATESEC.inputs["Emission Strength"].default_value = 0.8
M_CRACK, B_CRACK = emit_mat("Crack", (1.0, 0.35, 0.12), 0.0)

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
def flicker(o, seed):
    bake_scale(o, lambda t: (1.0, 1.0, 0.88 + 0.10 * math.sin(2 * math.pi * 3.3 * t + seed) + 0.06 * math.sin(2 * math.pi * 8.1 * t + 2 * seed)))
EMITTERS = []
RUN = lambda t: t < C["thin"]          # hook: the furnace is already running (then the story restarts it from the thermostat)

# =====================================================================
# SET A (x = 0): basement, gas furnace with its front panel off (open front = the cutaway)
# =====================================================================
XA = 0.0
box("BasementFloor", -400, 400, -400, 120, -6, 0, M_CONC)
BW = box("BlockWall", -400, 400, 80, 92, 0, 262, M_BLOCK)
box("Subfloor", -400, 400, -300, 92, 250, 254, M_WOOD)
for k in range(-9, 10):
    box(f"Joist{k}", k * 40 - 2.5, k * 40 + 2.5, -300, 80, 226, 250, M_WOOD)
# cabinet: 55 x 70 x 115 cm, front open
W2, Y0, Y1, ZT = 27.5, -35.0, 35.0, 115.0
bm = bmesh.new()
add_box(bm, -W2, W2, Y1 - 1, Y1, 0, ZT)                         # back
add_box(bm, W2 - 1, W2, Y0, Y1, 0, ZT)                          # right
add_box(bm, -W2, -W2 + 1, Y0, Y1, 40, ZT); add_box(bm, -W2, -W2 + 1, Y0, Y1, 0, 5)          # left, around the return opening
add_box(bm, -W2, -W2 + 1, Y0, -25, 5, 40); add_box(bm, -W2, -W2 + 1, 25, Y1, 5, 40)
add_box(bm, -W2, W2, Y0, Y1, 0, 1)                              # bottom
add_box(bm, -W2, W2, Y0, Y0 + 3, 113, ZT)                       # front top rail
CAB = mesh_obj("Cabinet", bm, M_CAB)
bm = bmesh.new()                                                # divider deck with the blower outlet opening
add_box(bm, -W2 + 1, -11, Y0 + 2, Y1 - 1, 46, 47); add_box(bm, 11, W2 - 1, Y0 + 2, Y1 - 1, 46, 47)
add_box(bm, -11, 11, Y0 + 2, -6, 46, 47); add_box(bm, -11, 11, 16, Y1 - 1, 46, 47)
mesh_obj("Deck", bm, M_GALV)
# front panel: lifts off and slides away at the start (the reveal)
PANEL = box("FrontPanel", -W2, W2, Y0 - 1.2, Y0, 1, 113, M_CAB)
for k in range(6):
    box(f"Louver{k}", -18, 18, Y0 - 1.6, Y0 - 1.2, 18 + k * 4, 19.2 + k * 4, M_GALV).parent = PANEL
bake_loc(PANEL, lambda t: (-140 * ease((t - 0.45) / 0.9), -18 * ease((t - 0.15) / 0.35), 3 * ease((t - 0.15) / 0.3)))
windows(PANEL, [(0, 1.6)])
# blower (bottom): scroll housing cut open, squirrel-cage wheel, motor
BC = Vector((0, 10, 24))
bm = bmesh.new(); add_cyl(bm, 17.5, 30, "X", (0, 0, 0), seg=48); cut_front(bm, 0.0, fill=False)
HSG = mesh_obj("BlowerHousing", bm, [M_GALV, M_SEC]); HSG.location = BC; sd = solidify(HSG, 0.8); sd.material_offset_rim = 1
box("BlowerOutlet", -10, 10, BC.y - 1, BC.y + 14, 38, 46, M_GALV)
WHEEL = empty("BlowerWheel", BC)
bm = bmesh.new()
for k in range(36):
    a = 2 * math.pi * k / 36; add_box(bm, -13, 13, -0.35, 0.35, -1.6, 1.6)
    vs = bm.verts[-8:]; bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(a + 0.4, 3, "X"))
    bmesh.ops.translate(bm, verts=vs, vec=(0, 13 * math.cos(a), 13 * math.sin(a)))
for sx in (-13, 13): add_cyl(bm, 14.5, 0.8, "X", (sx, 0, 0), seg=40)
par(mesh_obj("WheelBlades", bm, M_WHEEL), WHEEL)
par(cyl("BlowerMotor", 6.5, 14, "X", (0, 0, 0), M_MOTOR, seg=32), WHEEL)
def vblow(t):
    if RUN(t): return 1.0
    v = ease((t - C["then2"]) / 0.8)
    return v * (1 - 0.65 * ease((t - C["clogged"]) / 0.6) * (1 - ease((t - C["through"]) / 0.5)))
ANG_W = integ(lambda t: 14.0 * vblow(t))
bake(WHEEL, "rotation_euler", 0, [-a for a in ANG_W])
# burners + gas manifold + valve + hot-surface igniter
CELLS_X = (-18.0, -6.0, 6.0, 18.0)
for k, xc in enumerate(CELLS_X):
    cyl(f"Burner{k}", 1.6, 5.5, "Z", (xc, 6, 49.8), M_BURN, seg=20)
    bm = bmesh.new(); add_seg(bm, (xc, -4, 50), (xc, 4.5, 50), 0.9, seg=12); mesh_obj(f"BurnerFeed{k}", bm, M_GASP)
bm = bmesh.new(); add_seg(bm, (-22.5, -4, 50), (22, -4, 50), 1.1, seg=14); add_seg(bm, (-W2 - 14, -4, 50), (-22.5, -4, 50), 1.1, seg=14)
add_seg(bm, (-W2 - 14, -4, 50), (-W2 - 14, -4, 0), 1.1, seg=14)
mesh_obj("GasManifold", bm, M_GASP)
box("GasValve", -26.5, -22.5, -9, 1, 47.5, 56, M_VALVE)
IGN = box("Igniter", -13.2, -10.8, 4, 8, 51, 53, M_IGN)
glowc(B_IGN, [(0, 0.0, ORANGE), (C["burners"] - 0.6, 0.0, ORANGE), (C["burners"] - 0.2, 12.0, ORANGE), (C["light"] + 0.4, 12.0, ORANGE), (C["light"] + 0.8, 0.0, ORANGE)])
SPK = obj_from("IgnSparkEmit", sphere_mesh("IgnSparkMe", 0.8, 1), None, (-12, 6, 53)); SPK.hide_render = False
pm = fx.particles(SPK, "sparks", F(C["burners"]), F(C["light"] + 0.6), count=160); EMITTERS.append(SPK)
# primary heat exchanger: 4 sealed cells (clamshells), cut in half at y = 0
CELLS = []
for k, xc in enumerate(CELLS_X):
    bm = rbox_bm(xc - 3.5, xc + 3.5, -12, 22, 54, 95, 2.6, seg=4); cut_front(bm, 0.0, fill=False)
    o = mesh_obj(f"HXCell{k}", bm, [M_HX, M_HXSEC]); sd = solidify(o, 0.7); sd.material_offset_rim = 1
    try: o.data.shade_smooth()
    except Exception: pass
    CELLS.append(o)
    # flames inside the cell (blue core + orange tongues), visible while the burners are lit
    bm = bmesh.new()
    for j, dx in enumerate((-1.4, 0.0, 1.4)):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.95, radius2=0.05, depth=9.0 + 3 * (j == 1)); vs = res["verts"]
        bmesh.ops.translate(bm, verts=vs, vec=(dx, 0, 4.6 + 1.5 * (j == 1)))
    fl = mesh_obj(f"Flame{k}", bm, M_FLAME); fl.location = (xc, 6, 52.5); flicker(fl, k)
    bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=1.1, radius2=0.2, depth=3.2)
    bmesh.ops.translate(bm, verts=res["verts"], vec=(0, 0, 1.6))
    core = mesh_obj(f"FlameCore{k}", bm, M_BLUEF); core.location = (xc, 6, 52.5)
    t_on = C["light"] - 0.15 + 0.12 * k
    for o_ in (fl, core): windows(o_, [(0, C["thin"]), (t_on, DUR)])
box("Collector", -22, 22, 14, 23, 95, 99, M_GALV)
glowc(B_HX, [(0, 0.9, ORANGE), (C["thin"] - 0.05, 0.9, ORANGE), (C["thin"], 0.0, ORANGE), (C["light"], 0.0, ORANGE), (C["chamber"], 0.9, ORANGE),
             (C["clogged"] + 0.3, 0.9, ORANGE), (C["hot2"], 5.0, (1.0, 0.22, 0.10)), (C["through"] + 0.4, 5.0, (1.0, 0.22, 0.10)),
             (C["thats"], 0.9, ORANGE), (DUR, 0.9, ORANGE)])
_, CELL_L = point("CellGlow", (0, -2, 75), 0.0, ORANGE, radius=8)
light_keys(CELL_L, [(0, 900), (C["thin"] - 0.05, 900), (C["thin"], 0), (C["light"], 0), (C["chamber"], 900), (C["hot2"], 2200), (C["through"] + 0.4, 2200),
                    (C["thats"], 900)])
# secondary heat exchanger (condensing furnace): stainless tube bank that drops in on "second"
HX2 = empty("HX2Root", (0, 0, 0))
bm = bmesh.new()
for zz in (100.5, 104.0, 107.5):
    for yy in (4.0, 9.5, 15.0):
        add_seg(bm, (-21, yy, zz), (13, yy, zz), 1.15, seg=14)
add_box(bm, -23.5, -21, 2, 17, 98.5, 109.5); add_box(bm, 13, 15.5, 2, 17, 98.5, 109.5)
par(mesh_obj("HX2Tubes", bm, M_SS), HX2)
bake_loc(HX2, lambda t: (0, 0, drop(t, C["second"] - 0.1, h=40.0, d=0.6)))
windows(HX2, [(C["second"] - 0.15, C["but"])])
glowc(B_SS, [(0, 0.0, CYAN), (C["second"] + 0.4, 0.0, CYAN), (C["second"] + 0.7, 0.5, CYAN), (C["much"] + 0.6, 0.5, CYAN), (C["plastic"], 0.0, CYAN)])
# inducer (draft fan) at the top right + flue
IC = Vector((17, 23, 108))
bm = bmesh.new(); add_cyl(bm, 6.5, 6, "Y", (0, 0, 0), seg=36); cut_front(bm, 0.0, fill=False)
IH = mesh_obj("InducerHousing", bm, [M_GALV, M_SEC]); IH.location = IC; sd = solidify(IH, 0.5); sd.material_offset_rim = 1
box("InducerMotor", IC.x - 4, IC.x + 4, IC.y + 3, IC.y + 10, IC.z - 4, IC.z + 4, M_MOTOR)
IW = empty("InducerWheel", IC)
bm = bmesh.new()
for k in range(10):
    a = 2 * math.pi * k / 10; add_bar(bm, (0, 0, 0), (5.2 * math.cos(a), 0, 5.2 * math.sin(a)), 0.7)
add_cyl(bm, 1.5, 3, "Y", (0, 0, 0), seg=16)
par(mesh_obj("InducerBlades", bm, M_WHEEL), IW)
def vind(t): return 1.0 if RUN(t) else ease((t - C["starts"]) / 0.5)
bake(IW, "rotation_euler", 1, integ(lambda t: 30.0 * vind(t)))
FLUE_PTS = [(IC.x + 6, IC.y, IC.z), (W2 + 3, IC.y, IC.z), (W2 + 13, IC.y, IC.z + 3), (W2 + 14, IC.y, IC.z + 14), (W2 + 14, IC.y, 254)]
FLUE, _ = tube("FlueMetal", FLUE_PTS, 5.0, M_FLUE, seg=24)
PVC, _ = tube("FluePVC", FLUE_PTS, 3.8, M_PVC, seg=24)
windows(FLUE, [(0, C["plastic"] - 0.1), (C["but"], DUR)]); windows(PVC, [(C["plastic"] - 0.1, C["but"])])
glowc(B_FLUE, [(0, 0.0, GOLD), (C["up"] - 0.1, 0.0, GOLD), (C["flue"], 2.0, GOLD), (C["outdoors"] + 0.3, 0.0, GOLD)])
glowc(B_PVC, [(0, 0.0, GOLD), (C["plastic"] - 0.05, 0.0, GOLD), (C["plastic"] + 0.2, 1.6, GOLD), (C["but"], 0.0, GOLD)])
# condensate hose to a floor drain (condensing furnace) + Mantaflow trickle into the drain (1 short shot)
HOSE, _ = tube("CondensateHose", [(W2, 0, 99), (W2 + 6, -4, 97), (W2 + 8, -12, 60), (W2 + 17, -20, 22), (W2 + 17.5, -20, 15)], 0.9, M_HOSE, seg=12)
windows(HOSE, [(C["second"], C["but"])])
DRAIN = cyl("FloorDrain", 5.0, 0.6, "Z", (W2 + 17.5, -20, 0.2), M_GASP, seg=24)
FL_DOM = box("DripDomain", W2 + 9, W2 + 26, -28, -12, 0.5, 17, None)
FL_IN = obj_from("DripInflow", sphere_mesh("DripInMe", 0.9, 2), None, (W2 + 17.5, -20, 14.0)); FL_IN.display_type = "WIRE"; FL_IN.hide_render = True
fx.fluid_domain(FL_DOM, FL_IN, eff=[], res=48, start=F(C["plastic"] - 0.3), end=F(C["plastic"] + 3.2), cache_dir=os.path.join(HERE, "cache_fluid"))
M_DRIP, _ = mat("Condensate", (0.75, 0.9, 1.0), rough=0.05); FL_DOM.data.materials.append(M_DRIP)
windows(FL_DOM, [(C["plastic"] - 0.3, C["but"])] if FLUID_BAKE else [])
if not FLUID_BAKE: FL_DOM.hide_render = True
# return duct + filter (left), supply plenum + trunk (top)
open_box("ReturnDuct", -78, -W2 - 1, -25, 25, 5, 40, 0.8, M_GALV, open_=("front", "right"))
open_box("ReturnRiser", -98, -78, -25, 25, 5, 254, 0.8, M_GALV, open_=("front", "top"))
open_box("Plenum", -W2, W2, -32, 32, ZT, 140, 0.8, M_GALV, open_=("front", "bottom"))
open_box("SupplyTrunk", -20, 20, -22, 22, 140, 254, 0.8, M_GALV, open_=("front", "bottom", "top"))
FROOT = empty("FilterRoot", (0, 0, 0))
FILT = box("Filter", -32.5, -29.0, -24, 24, 6, 39, M_FILT); par(FILT, FROOT)
bm = bmesh.new(); add_box(bm, -32.8, -28.7, -24.5, 24.5, 5.5, 7); add_box(bm, -32.8, -28.7, -24.5, 24.5, 38, 39.5)
add_box(bm, -32.8, -28.7, -24.5, -23, 5.5, 39.5); add_box(bm, -32.8, -28.7, 23, 24.5, 5.5, 39.5)
par(mesh_obj("FilterFrame", bm, M_CARD), FROOT)
DUSTQ = quad_ = None
bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((-32.7, -23, 7.5), (-32.7, 23, 7.5), (-32.7, 23, 37.5), (-32.7, -23, 37.5))]; bm.faces.new(vs)
DUSTQ = mesh_obj("DustSurface", bm, M_FILT); par(DUSTQ, FROOT)
DUST_INST = obj_from("DustSpeck", sphere_mesh("DustSpeckMe", 0.32, 1), M_DUST)
fx.scatter(DUSTQ, DUST_INST, density=0.55, scale_min=0.5, scale_max=1.6, seed=11)
windows(DUSTQ, [(C["clogged"] + 0.2, DUR)])
F_OUT = C["filter3"] - 0.55
bake_loc(FROOT, lambda t: (-0.0, -44 * ease((t - F_OUT) / 0.9), 0.0))
glowc(B_FILT, [(0, 0.0, GOLD), (C["filter"] - 0.1, 0.0, GOLD), (C["filter"] + 0.1, 0.8, GOLD), (C["pushes"] + 0.2, 0.0, GOLD),
               (C["when2"], 0.0, GOLD), (C["filter3"], 0.5, GOLD), (DUR, 0.5, GOLD)])
# dust clumps on the filter face: ride along as it slides out, then drop to the floor (rigid body)
CLUMPS = []
random.seed(21)
for k in range(7):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.8, 1.4))
    for v in bm.verts: v.co.x *= 0.6
    o = mesh_obj(f"DustClump{k}", bm, M_DUST)
    y0, z0 = random.uniform(-18, 6), random.uniform(16, 36)
    bake_loc(o, lambda t, y0=y0, z0=z0: (-33.6, y0 - 44 * ease((t - F_OUT) / 0.9), z0)); windows_r(o, [(C["clogged"] + 0.4, DUR)]); CLUMPS.append(o)
FLOOR_RB = box("FloorRB", -400, 400, -400, 120, -20, 0, None); FLOOR_RB.hide_render = True; FLOOR_RB.display_type = "WIRE"
fx.rigid(CLUMPS, passive=[FLOOR_RB], mass=0.02, friction=0.8, bounce=0.1)
T_REL = F_OUT + 0.95
try:
    for o in CLUMPS:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(T_REL))
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(T_REL) + 1)
    scene.rigidbody_world.substeps_per_frame = 20
except Exception as e: print("kinematic keys skipped", e)
DUSTP = obj_from("DustPuffEmit", sphere_mesh("DustPuffMe", 3.0, 1), None, (-34, -30, 22)); DUSTP.hide_render = False
pm = fx.particles(DUSTP, "dust", F(T_REL), F(T_REL + 1.5), count=220); particle_mat(pm, M_DUST, 0.35, 2.5, 40, 0.05); EMITTERS.append(DUSTP)
# green "checked" outline around the furnace
bm = bmesh.new()
for p0, p1 in (((-W2 - 4, Y0 - 3, -0.5), (W2 + 4, Y0 - 3, -0.5)), ((-W2 - 4, Y0 - 3, 143), (W2 + 4, Y0 - 3, 143)),
               ((-W2 - 4, Y0 - 3, -0.5), (-W2 - 4, Y0 - 3, 143)), ((W2 + 4, Y0 - 3, -0.5), (W2 + 4, Y0 - 3, 143))):
    add_seg(bm, p0, p1, 0.8, seg=8)
CHK = mesh_obj("CheckFrame", bm, M_GREEN); windows(CHK, [(C["thats"], C["put"])])
glowc(B_GREEN, [(0, 0.0, GREEN), (C["checked"] - 0.2, 0.0, GREEN), (C["checked"] + 0.1, 8.0, GREEN), (C["put"], 8.0, GREEN)])
# ---- air + exhaust beads (cue-timed speeds) ----
D_AIR = integ(lambda t: 46.0 * vblow(t))
D_GAS = integ(lambda t: 28.0 * (1.0 if RUN(t) else ease((t - C["starts"]) / 0.5)))
RET = [(-88, 0, 250), (-88, 0, 22), (-60, 0, 22), (-34, 0, 22), (-16, -6, 22), (-8, -14, 12), (6, -14, 12), (13, -10, 26), (6, -6, 42), (0, -5, 48)]
GAPS = (-12.0, 0.0, 12.0, -24.5, 24.5)
for k, g in enumerate(GAPS):
    pts = RET + [(g * 0.6, -6, 52), (g, -6, 58), (g, -6, 95)]
    beads2(f"Air{k}", pts, 22, 0.75, M_AIRB, [(0, C["thin"]), (C["then2"] - 0.05, DUR)], [d + k * 7.3 for d in D_AIR])
    beads2(f"Warm{k}", [(g, -6, 95), (g * 0.7, -8, 112), (g * 0.3, -9, 135), (0, -9, 150), (0, -9, 252)], 10, 0.8, M_WARMB,
           [(0, C["thin"]), (C["picks"] - 0.2, DUR)], [d + k * 5.1 for d in D_AIR])
for k, xc in enumerate(CELLS_X):
    pts = [(xc, 9, 60), (xc, 9, 92), (xc, 18, 97), (IC.x - 5, IC.y, IC.z - 2), (IC.x, IC.y, IC.z)] + FLUE_PTS[1:]
    beads2(f"HotGas{k}", pts, 18, 0.6, M_HOTB, [(0, C["thin"]), (C["light"] + 0.3, DUR)], [d + k * 4.0 for d in D_GAS])
    beads2(f"OldEx{k}", pts, 12, 0.6, M_EXB, [(C["starts"], C["light"] + 0.3)], [d + k * 4.0 for d in D_GAS])

# =====================================================================
# SET H (x = 1500): house cross-section (front cut away): basement furnace, ducts to every room, flue through the roof, snow outside
# =====================================================================
XH = 1500.0
HW, HB, HY0, HY1 = 260.0, -250.0, -150.0, 300.0
box("HSoilL", XH - 900, XH - HW, HY0, 600, -420, 0, M_SOIL); box("HSoilR", XH + HW, XH + 900, HY0, 600, -420, 0, M_SOIL)
box("HSoilB", XH - HW, XH + HW, HY0, 600, -420, HB - 10, M_SOIL)
box("HSnowL", XH - 900, XH - HW, HY0, 600, 0, 5, M_SNOW); box("HSnowR", XH + HW, XH + 900, HY0, 600, 0, 5, M_SNOW)
box("HBack", XH - 2000, XH + 2000, 900, 910, -500, 1500, M_BACK)
box("HBasementSlab", XH - HW, XH + HW, HY0, HY1, HB - 10, HB, M_CONC)
box("HBasementWallL", XH - HW, XH - HW + 20, HY0, HY1, HB, 0, M_CONC); box("HBasementWallR", XH + HW - 20, XH + HW, HY0, HY1, HB, 0, M_CONC)
box("HBasementWallB", XH - HW, XH + HW, HY1 - 20, HY1, HB, 0, M_CONC)
for z0, z1, nm in ((0, 22, "1"), (280, 300, "2"), (540, 556, "A")):
    box(f"HFloor{nm}", XH - HW, XH + HW, HY0, HY1, z0, z1, M_FLOOR if nm != "A" else M_WOOD)
for z0, z1, nm, mp in ((22, 280, "1", M_PAINT), (300, 540, "2", M_PAINT2)):
    box(f"HWallL{nm}", XH - HW, XH - HW + 14, HY0, HY1, z0, z1, M_SIDING); box(f"HWallR{nm}", XH + HW - 14, XH + HW, HY0, HY1, z0, z1, M_SIDING)
    box(f"HWallB{nm}", XH - HW, XH + HW, HY1 - 14, HY1, z0, z1, mp); box(f"HPart{nm}", XH - 6, XH + 6, HY0, HY1 - 14, z0, z1, mp)
prism("HRoofL", [(XH - HW - 40, 540), (XH, 800), (XH, 818), (XH - HW - 40, 558)], HY0 - 20, HY1 + 20, M_ROOF)
prism("HRoofR", [(XH + HW + 40, 540), (XH + HW + 40, 558), (XH, 818), (XH, 800)], HY0 - 20, HY1 + 20, M_ROOF)
prism("HAttic", [(XH - HW, 556), (XH + HW, 556), (XH, 800)], HY1 - 14, HY1, M_SIDING)
# furniture (simple blocks)
box("HSofa", XH - 230, XH - 90, 180, 270, 22, 70, M_SOFA); box("HRug1", XH - 220, XH - 60, 40, 160, 22, 23.5, M_RUG)
box("HTable", XH + 60, XH + 200, 120, 200, 22, 96, M_DESK); box("HBed", XH - 230, XH - 40, 90, 286, 300, 352, M_BED)
box("HDesk", XH + 80, XH + 230, 220, 286, 300, 376, M_DESK)
# furnace (small), trunk duct, risers, floor registers
box("HFurnace", XH - 80, XH - 25, 150, 220, HB, HB + 115, M_CAB); box("HPlenum", XH - 80, XH - 25, 150, 220, HB + 115, -45, M_GALV)
box("HTrunk", XH - 240, XH + 240, 160, 215, -45, -12, M_GALV)
REG = {"1L": (XH - 200, 22), "1R": (XH + 200, 22), "2L": (XH - 150, 300), "2R": (XH + 150, 300)}
for k, (rx, rz) in REG.items():
    if rz > 100: box(f"HRiser{k}", rx - 12, rx + 12, 255, 280, -12, rz, M_GALV)
    else: box(f"HBoot{k}", rx - 12, rx + 12, 190, 260, -12, rz, M_GALV)
    box(f"HReg{k}", rx - 16, rx + 16, 238 if rz < 100 else 250, 262 if rz < 100 else 284, rz, rz + 1.5, M_GASP)
HFLUE_PTS = [(XH - 40, 185, HB + 90), (XH - 40, 240, HB + 95), (XH - 40, 280, HB + 120), (XH - 40, 280, 860)]
tube("HFlue", HFLUE_PTS, 8.0, M_FLUE, seg=20)
cyl("HFlueCap", 14, 6, "Z", (XH - 40, 280, 862), M_FLUE, seg=24)
# beads: CO (red ghost) and warm air (gold) from the furnace to every room; exhaust up the flue
D_H = integ(lambda t: 160.0)
for k, (rx, rz) in REG.items():
    yv = 250 if rz < 100 else 267
    pts = [(XH - 52, 185, -45), (XH - 52, 188, -28), (rx, 188, -28), (rx, yv, -20), (rx, yv, rz + 2), (rx * 0 + rx, yv - 40, rz + 90)]
    beads2(f"HCO{k}", pts, 12, 9.0, M_COB, [(C["carbon"] - 0.1, C["when"])], [d + 37 * len(k) * (1 + (k[1] == "R")) for d in D_H])
    beads2(f"HWarm{k}", pts, 12, 9.0, M_WARMB, [(C["flows"] - 0.2, C["many"])], [d + 37 * (1 + (k[1] == "R")) + 20 * (k[0] == "2") for d in D_H])
keyval(FAC_COB, [(0, 0.0), (C["carbon"] - 0.1, 0.0), (C["carbon"] + 0.2, 1.0), (C["when"], 1.0)])
ROOMS = [(XH - HW + 14, XH - 6, 22, 280), (XH + 6, XH + HW - 14, 22, 280), (XH - HW + 14, XH - 6, 300, 540), (XH + 6, XH + HW - 14, 300, 540)]
for k, (x0, x1, z0, z1) in enumerate(ROOMS):
    windows(box(f"HCORoom{k}", x0 + 2, x1 - 2, HY0 + 10, HY1 - 16, z0 + 1, z1 - 2, M_COROOM), [(C["carbon"], C["when"]), (C["carbon2"] - 0.1, C["thats"])])
    windows(box(f"HWarmRoom{k}", x0 + 2, x1 - 2, HY0 + 10, HY1 - 16, z0 + 1, z1 - 2, M_WARMROOM), [(C["flows"], C["many"])])
keyval(FAC_COROOM, [(0, 0.0), (C["ducts"], 0.0), (C["room"], 0.32), (C["when"], 0.32), (C["carbon2"] - 0.1, 0.32), (C["color"] - 0.2, 0.32), (C["smell"], 0.0)])
keyval(FAC_WARMROOM, [(0, 0.0), (C["flows"], 0.0), (C["vents"] + 0.3, 0.10), (C["many"], 0.10)])
beads2("HExhaust", HFLUE_PTS, 14, 9.0, M_EXB, [(C["exhaust3"] - 0.2, C["many"])], D_H)
CAPE = obj_from("FlueCapEmit", sphere_mesh("FlueCapMe", 6.0, 1), None, (XH - 40, 280, 872)); CAPE.hide_render = False
pm = fx.particles(CAPE, "dust", F(C["exhaust3"]), F(C["many"]), count=500); particle_mat(pm, M_EXB, 2.2, 60.0, 40, -0.02); EMITTERS.append(CAPE)
bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((XH - 900, -400, 1300), (XH - 900, 600, 1300), (XH + 900, 600, 1300), (XH + 900, -400, 1300))]; bm.faces.new(vs)
bm.normal_update(); bm.faces.ensure_lookup_table()
if bm.faces[0].normal.z > 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
SNOWE = mesh_obj("SnowEmit", bm, None); SNOWE.hide_render = False
pm = fx.particles(SNOWE, "dust", 1, FRAMES, count=4000); particle_mat(pm, M_SNOW, 1.6, 60.0, 120, 0.15); EMITTERS.append(SNOWE)
SNOW_INST = obj_from("SnowLump", sphere_mesh("SnowLumpMe", 3.0, 1), M_SNOW)
fx.scatter(bpy.data.objects["HSnowL"], SNOW_INST, density=0.004, scale_min=0.5, scale_max=2.0, seed=4)

# =====================================================================
# SET D (x = 3000): macro of one heat-exchanger wall: fire on the left, house air on the right; heat cycles; the crack
# =====================================================================
XD = 3000.0
studio("SD", XD)
PLATE = rbox("HXPlate", -1.6, 1.6, -40, 40, 8, 112, 0.6, [M_PLATE, M_PLATESEC]); PLATE.location = (XD, 0, 0)
cut = box("PlateSection", -1.61, 1.61, -40.6, -39.6, 8, 112, M_PLATESEC); cut.location = (XD, 0, 0)
def plate_s(t):
    s = 1.0
    if C["but"] - 0.1 < t < C["after"] + 0.4:
        s += 0.035 * (0.5 - 0.5 * math.cos(2 * math.pi * (t - C["heats"]) / 1.25))
    return s
bake_scale(PLATE, lambda t: (plate_s(t), 1.0, plate_s(t))); bake_scale(cut, lambda t: (plate_s(t), 1.0, plate_s(t)))
cyc = []
for k in range(4):
    t0 = C["heats"] + 1.25 * k
    cyc += [(t0 - 0.05, 0.25, (0.3, 0.5, 1.0)), (t0 + 0.55, 4.0, ORANGE), (t0 + 1.15, 0.25, (0.3, 0.5, 1.0))]
glowc(B_PLATE, [(0, 0.15, ORANGE), (C["heats"] - 0.3, 0.15, ORANGE)] + [c for c in cyc if c[0] < C["after"] + 0.5] + [(C["crack"], 0.3, ORANGE), (DUR, 0.3, ORANGE)])
for k in range(6):
    bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=4.0, radius2=0.2, depth=30 + 10 * (k % 2))
    bmesh.ops.translate(bm, verts=res["verts"], vec=(0, 0, 15 + 5 * (k % 2)))
    fl = mesh_obj(f"DFlame{k}", bm, M_FLAME); fl.location = (XD - 16 - 4 * (k % 3), -34 + 13 * k, 8); fl.scale = (0.7, 0.7, 1.0); flicker(fl, k * 1.7)
for k, yy in enumerate((-36, -20, -4, 12)):
    beads2(f"DHot{k}", [(XD - 10, yy, 8), (XD - 8, yy, 112)], 9, 0.9, M_HOTB, [(0, DUR)], [d * 0.9 + k * 5 for d in D_H])
    beads2(f"DAir{k}", [(XD + 12, yy, 8), (XD + 12, yy, 112)], 9, 0.9, M_AIRB, [(0, DUR)], [d * 0.6 + k * 7 for d in D_H])
CRK_PTS = [(0, 0), (3.5, 2.2), (6.0, 1.0), (9.5, 4.0), (12.0, 3.2), (15.5, 6.5), (18.0, 6.0), (21.0, 8.5)]
bm = bmesh.new(); add_poly(bm, [(0, -y, z) for y, z in CRK_PTS], 0.45, seg=6)
CRACK = mesh_obj("Crack", bm, M_CRACK); CRACK.location = (XD + 1.7, -8, 56)
bake_scale(CRACK, lambda t: (1.0,) + (max(0.001, ease((t - C["cracks"]) / 0.35) if t < C["but"] else ease((t - C["crack"] + 0.15) / 0.4)),) * 2)
windows(CRACK, [(C["cracks"] - 0.05, C["carbon"]), (C["crack"] - 0.2, C["carbon2"])])
glowc(B_CRACK, [(0, 6.0, (1.0, 0.35, 0.12)), (DUR, 6.0, (1.0, 0.35, 0.12))])
for k, (t0, t1) in enumerate(((C["cracks"] + 0.1, C["carbon"] + 0.2), (C["through"], C["carbon2"]))):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((XD + 2.2, -6, 55), (XD + 2.2, -6, 58), (XD + 2.2, -24, 66), (XD + 2.2, -24, 61))]; bm.faces.new(vs)
    bm.normal_update(); bm.faces.ensure_lookup_table()
    if bm.faces[0].normal.x < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    q = mesh_obj(f"LeakEmit{k}", bm, None); q.hide_render = False
    pm = fx.particles(q, "dust", F(t0), F(t1), count=500); particle_mat(pm, M_COB, 0.6, 9.0, 40, -0.05); EMITTERS.append(q)
for k, yy in enumerate((-10, -16)):
    beads2(f"DLeak{k}", [(XD - 12, yy, 46), (XD, yy, 60), (XD + 12, yy - 2, 72), (XD + 12, yy - 2, 112)], 8, 1.0, M_COB,
           [(C["cracks"] + 0.15, C["carbon"]), (C["through"], C["carbon2"])], [d * 0.35 + k * 6 for d in D_H])
_, DGL = point("CrackGlow", (XD + 6, -14, 61), 0.0, ORANGE, radius=3)
light_keys(DGL, [(0, 0), (C["cracks"] - 0.05, 0), (C["cracks"] + 0.3, 800), (C["carbon"], 0), (C["crack"] - 0.2, 0), (C["crack"] + 0.3, 900), (C["carbon2"], 0)])

# =====================================================================
# SET T (x = 3300): thermostat on a living-room wall: calls for heat (orange ring + signal dots down the wall)
# =====================================================================
XT = 3300.0
box("TWall", XT - 200, XT + 200, 0, 10, -50, 400, M_PAINT); box("TFloor", XT - 200, XT + 200, -200, 10, -55, -50, M_FLOOR)
box("TFrame", XT + 40, XT + 95, -1.5, 0, 140, 205, M_DESK); box("TPic", XT + 44, XT + 91, -2.0, -1.4, 144, 201, M_PAINT2)
TH = rbox("Thermostat", XT - 7, XT + 7, -3.0, 0, 143, 157, 1.8, M_PLASTIC)
cyl("ThermoFace", 4.6, 0.4, "Y", (XT, -3.1, 150), M_GASP, seg=40)
RING = torus("ThermoRing", 4.9, 0.32, M_GOLDG, (XT, -3.3, 150)); RING.rotation_euler = (math.pi / 2, 0, 0)
glowc(B_GOLDG, [(0, 0.0, ORANGE), (C["thermostat"], 0.0, ORANGE), (C["calls"], 9.0, ORANGE), (C["small"], 9.0, ORANGE), (C["small"] + 0.1, 0.0, GOLD),
                (C["when2"] - 0.1, 0.0, GOLD), (C["put"], 0.0, GOLD), (C["alarm"], 2.5, GOLD), (DUR, 2.5, GOLD)])
beads2("TSignal", [(XT, -0.6, 142), (XT, -0.6, -50)], 6, 0.9, M_HOTB, [(C["calls"], C["small"])], integ(lambda t: 90.0))

# =====================================================================
# SET E (x = 3600): carbon monoxide alarm on a hallway wall (green LED, gold ring)
# =====================================================================
XE = 3600.0
box("EWall", XE - 200, XE + 200, 0, 10, -50, 400, M_PAINT2); box("ECeil", XE - 200, XE + 200, -200, 10, 260, 270, M_PAINT)
ALM = revolve("COAlarm", [(0.05, 0.0), (7.5, 0.0), (7.5, 1.6), (6.4, 3.2), (0.05, 3.4)], M_PLASTIC, seg=64); ALM.rotation_euler = (math.pi / 2, 0, 0)
ALM.location = (XE, 0, 200)
for k in range(5): box(f"ESlot{k}", XE - 4 + 2 * k - 0.35, XE - 4 + 2 * k + 0.35, -3.5, -3.2, 196, 204, M_GASP)
M_LED, B_LED = emit_mat("COLed", GREEN, 0.0)
LED = cyl("COLed", 0.7, 0.6, "Y", (XE + 4.2, -3.4, 204.2), M_LED, seg=16)
glowc(B_LED, [(0, 2.0, GREEN)] + [(C["put"] + 0.5 * k + d, v, GREEN) for k in range(6) for d, v in ((0.0, 2.0), (0.05, 14.0), (0.25, 14.0), (0.3, 2.0))])
ER = torus("AlarmRing", 9.0, 0.35, M_GOLDG, (XE, -1.0, 200)); ER.rotation_euler = (math.pi / 2, 0, 0)

# ================= lights + world =================
fx.hdri("night", strength=0.5, rotation_deg=30.0, show_background=False)
fx.glare(threshold=1.0, strength=0.5, size=7)
LS = float(arg("--light", "1.0"))
# basement (set A): warm key, cool rim, bare bulb between the joists, soft top
area("AKey", (-140, -190, 170), 110, 26000 * LS, (1.0, 0.92, 0.82), (0, 0, 70))
area("ARim", (160, 40, 160), 80, 12000 * LS, (0.6, 0.75, 1.0), (0, 0, 70))
area("AFill", (120, -200, 40), 80, 7000 * LS, (1.0, 0.85, 0.7), (0, 0, 50))
point("ABulb", (-60, -60, 222), 3000 * LS, (1.0, 0.82, 0.6), radius=3)
area("AInner", (0, -60, 72), 30, 1800 * LS, (1.0, 0.95, 0.9), (0, 10, 70))
# house (set H): moonlight + warm rooms + basement
area("HMoon", (XH + 900, -1400, 1500), 600, 1.8e6 * LS, (0.55, 0.68, 1.0), (XH, 100, 200))
area("HFront", (XH - 300, -1500, 300), 500, 9e5 * LS, (1.0, 0.92, 0.85), (XH, 100, 250))
for k, (x0, x1, z0, z1) in enumerate(ROOMS):
    area(f"HRoomL{k}", ((x0 + x1) / 2, 60, z1 - 12), 150, 30000 * LS, (1.0, 0.82, 0.6), ((x0 + x1) / 2, 60, z0))
area("HBaseL", (XH, 60, -30), 300, 70000 * LS, (1.0, 0.9, 0.8), (XH, 60, HB))
# macro + walls (sets D, T, E)
for X, zc in ((XD, 60), (XT, 150), (XE, 200)):
    area(f"Key{int(X)}", (X - 60, -110, zc + 70), 70, 14000 * LS, (1.0, 0.93, 0.84), (X, 0, zc))
    area(f"Rim{int(X)}", (X + 70, 60, zc + 50), 50, 7000 * LS, (0.6, 0.78, 1.0), (X, 0, zc))
    area(f"Fill{int(X)}", (X + 60, -110, zc - 10), 50, 4000 * LS, (1.0, 0.85, 0.7), (X, 0, zc))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 6000
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (70, -215, 105), (0, 0, 72), 30),                                          # hook: the panel comes off, fire inside, air around it
    (C["thin"] - 0.05, (40, -165, 92), (0, 0, 72), 32),
    (C["thin"], (XD + 48, -135, 72), (XD, 0, 60), 38, "cut"),                        # macro: one thin metal wall, fire | air
    (C["cracks"] - 0.1, (XD + 36, -110, 66), (XD, -6, 60), 40),
    (C["cracks"], (XD + 26, -72, 63), (XD + 1, -14, 61), 44),                        # it cracks
    (C["carbon"] - 0.05, (XD + 24, -66, 63), (XD + 1, -14, 61), 45),
    (C["carbon"], (XH + 30, -1020, 260), (XH, 100, 250), 30, "cut"),                 # CO rides the ducts into every room
    (C["when"] - 0.05, (XH + 20, -960, 260), (XH, 100, 250), 30),
    (C["when"], (XT + 14, -60, 154), (XT, 0, 150), 46, "cut"),                       # thermostat calls for heat
    (C["small"] - 0.05, (XT + 8, -44, 151), (XT, 0, 149), 50),
    (C["small"], (6, -62, 118), (16, 20, 107), 34, "cut"),                          # inducer starts first
    (C["clears"], (14, -80, 128), (24, 20, 118), 32),
    (C["then"] - 0.05, (16, -84, 132), (26, 20, 122), 32),
    (C["then"], (8, -78, 60), (0, 6, 60), 34, "cut"),                                # burners light
    (C["sealed"], (12, -100, 74), (0, 6, 72), 32),
    (C["outside"] - 0.05, (14, -120, 78), (0, 6, 74), 30),
    (C["outside"], (-12, -85, 30), (0, 8, 26), 34, "cut"),                           # the blower waits
    (C["then2"] - 0.05, (-8, -90, 32), (0, 8, 27), 34),
    (C["then2"], (-50, -200, 75), (-30, 0, 55), 28, "cut"),                          # house air through the filter, across the hot metal
    (C["across"], (0, -170, 85), (0, 0, 78), 30),
    (C["air3"], (8, -165, 125), (0, 0, 118), 30),                                    # warm air up the plenum
    (C["flows"] - 0.05, (10, -165, 135), (0, 0, 128), 30),
    (C["flows"], (XH + 20, -1000, 270), (XH, 100, 250), 30, "cut"),                  # out your vents, every room
    (C["exhaust3"], (XH - 10, -900, 380), (XH - 30, 150, 420), 30),
    (C["outdoors"] + 0.2, (XH - 30, -760, 640), (XH - 40, 280, 700), 32),             # up the flue, out the roof
    (C["many"] - 0.05, (XH - 30, -740, 650), (XH - 40, 280, 710), 32),
    (C["many"], (85, -190, 120), (10, 10, 98), 30, "cut"),                           # second heat exchanger drops in
    (C["second"] + 0.3, (30, -100, 112), (0, 9, 103), 36),
    (C["plastic"] - 0.05, (32, -95, 112), (2, 9, 103), 36),
    (C["plastic"], (78, -175, 85), (30, -5, 68), 30, "cut"),                         # plastic flue pipe + condensate
    (C["but"] - 0.05, (74, -165, 80), (30, -5, 64), 30),
    (C["but"], (XD + 48, -135, 72), (XD, 0, 60), 38, "cut"),                         # heats up, cools down... crack
    (C["after"], (XD + 36, -105, 66), (XD, -6, 60), 40),
    (C["crack"], (XD + 26, -72, 63), (XD + 1, -14, 61), 44),
    (C["clogged"] - 0.05, (XD + 24, -68, 63), (XD + 1, -14, 61), 45),
    (C["clogged"], (-74, -82, 26), (-31, -2, 22), 30, "cut"),                         # a clogged filter
    (C["worse"] + 0.5, (-70, -88, 30), (-31, -2, 23), 31),
    (C["hot2"] - 0.5, (5, -115, 76), (0, 6, 75), 32),                                # the metal runs too hot
    (C["through"] - 0.05, (8, -110, 76), (0, 6, 75), 33),
    (C["through"], (XD + 30, -82, 64), (XD + 5, -12, 62), 42, "cut"),                # exhaust slips through the crack
    (C["carbon2"] - 0.05, (XD + 40, -110, 70), (XD + 6, -10, 66), 40),
    (C["carbon2"], (XH + 20, -1000, 270), (XH, 100, 250), 30, "cut"),                # no color, no smell
    (C["thats"] - 0.05, (XH + 10, -940, 270), (XH, 100, 250), 30),
    (C["thats"], (60, -260, 115), (0, 0, 78), 28, "cut"),                            # checked every year
    (C["put"] - 0.05, (45, -240, 110), (0, 0, 78), 28),
    (C["put"], (XE + 12, -55, 204), (XE, 0, 200), 46, "cut"),                        # a CO alarm
    (C["when2"] - 0.05, (XE + 6, -42, 201), (XE, 0, 200), 50),
    (C["when2"], (-85, -125, 42), (-32, -20, 24), 32, "cut"),                        # CTA: the filter slides out
    (C["tell"], (-75, -170, 55), (-28, -25, 28), 30),
    (DUR, (-60, -215, 70), (-20, -10, 45), 28),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(9.0, min(22.0, 0.12 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
else: fx.bake_rigid(max(1, F(T_REL) - 10), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
def W(o, p=(0, 0, 0)): return ("obj", o, p)
AP = {
    "cells": (-6, 4, 84), "burner": (-18, 4, 52), "inducer": (IC.x, IC.y - 4, IC.z + 4), "blower": (-6, 2, 14), "filter": W(FROOT, (-33, -10, 38)),
    "flue": (W2 + 14, IC.y, 160), "hx2": W(HX2, (-10, 4, 108)), "plenum": (-14, -12, 128), "igniter": (-12, 6, 53), "deck": (0, -20, 47),
    "wallD": (XD + 1.6, -40, 100), "fireD": (XD - 14, -36, 72), "airD": (XD + 12, -36, 72), "crackD": (XD + 1.7, -14, 60),
    "trunkH": (XH + 120, 160, -28), "roomH": (XH + 130, 60, 420), "flueH": (XH - 40, 280, 700), "capH": (XH - 40, 280, 866), "furnH": (XH - 52, 150, -150),
    "thermo": (XT, -3.3, 155.5), "alarm": (XE, -3.4, 207), "drain": (W2 + 17.5, -20, 2), "pvc": (W2 + 14, IC.y, 122),
}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p_v = p_[1].matrix_world @ Vector(p_[2]) if isinstance(p_[0], str) else Vector(p_)
        p = world_to_camera_view(scene, cam, p_v)
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "panel_off": 0.15, "panel_land": 1.4, "crack1": round(C["cracks"], 3),
          "signal": round(C["calls"], 3), "inducer_on": round(C["starts"], 3), "ignite": round(C["burners"] - 0.2, 3),
          "flames": [round(C["light"] - 0.15 + 0.12 * k, 3) for k in range(4)], "blower_on": round(C["then2"], 3), "hx2_drop": round(C["second"] + 0.5, 3),
          "pvc": round(C["plastic"] - 0.1, 3), "drip": RR(C["plastic"], C["plastic"] + 3.0),
          "cycles": [round(C["heats"] + 1.25 * k + 0.55, 3) for k in range(4) if C["heats"] + 1.25 * k + 0.55 < C["after"] + 0.5],
          "crack": round(C["crack"], 3), "clog": round(C["clogged"], 3), "red_hot": round(C["hot2"], 3), "leak": RR(C["through"], C["carbon2"]),
          "check": round(C["checked"], 3), "led": round(C["put"], 3), "filter_out": round(F_OUT, 3), "dust_drop": round(T_REL, 3),
          "dust_land": round(T_REL + 0.35, 3), "snow": [0, round(DUR, 3)]}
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
