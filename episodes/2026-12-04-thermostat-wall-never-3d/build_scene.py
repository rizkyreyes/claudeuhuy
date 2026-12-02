# Thermostat wall (3d-61): "Never put your thermostat on a sunny wall. The sun can warm it enough to shut your heat off while the rest
# of your house is still cold." The thermostat only feels the air around it: sunny wall (stops early), door/drafty window (runs on),
# kitchen/lamp/TV (reads their heat), above a heat vent (short cycling), the hidden one: the unsealed wire hole lets wall-cavity air
# onto the sensor (plug it with insulation). Right spot: inside wall, middle of the house, about five feet up.
# Illustrative, 1 unit = 1 cm. Sets along X: R 0 living room cutaway + basement furnace, T 1500 macro of the thermostat cut open on the wall.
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
CUES = [("never","Never"),("thermostat","thermostat"),("sunny","sunny"),("wall","wall."),("sun","sun"),("warm","warm"),("shut","shut"),("off","off"),
  ("rest","rest"),("house","house"),("cold","cold."),("your","Your"),("feels","feels"),("air","air"),("around","around"),("spot","spot"),("wrong","wrong,"),
  ("whole","whole"),("follows","follows"),("heres","Here's"),("sunny2","sunny"),("light","Light"),("hits","hits"),("case","case,"),("sensor","sensor"),
  ("warms","warms"),("decides","decides"),("done","done."),("furnace","furnace"),("stops","stops"),("early","early."),("put","Put"),("door","door"),
  ("drafty","drafty"),("window","window,"),("opposite","opposite"),("every","Every"),("gust","gust"),("freezing","freezing,"),("heat","heat"),
  ("running","running."),("next","Next"),("kitchen","kitchen,"),("lamp","lamp"),("tv","TV,"),("reads","reads"),("yours","yours."),("and","And"),
  ("above","above"),("vent","vent,"),("warm2","warm"),("blasts","blasts"),("starts","starts."),("shuts","shuts"),("cools","cools,"),("again","again."),
  ("short","short"),("cycling","cycling,"),("makers","makers"),("wear","wear"),("parts","parts."),("now","Now"),("hidden","hidden"),("behind","Behind"),
  ("hole","hole"),("wires","wires"),("wall2","wall."),("nobody","nobody"),("sealed","sealed"),("inside","inside"),("attic","attic"),("crawl","crawl"),
  ("blow","blow"),("sensor2","sensor."),("installation","Installation"),("plug","plug"),("insulation","insulation."),("so","So"),("go","go?"),
  ("inside2","inside"),("middle","middle"),("five","five"),("feet","feet"),("away","away"),("sun2","sun,"),("doors","doors,"),("vents","vents"),
  ("heat2","heat."),("is","Is"),("inside3","inside"),("outside","outside"),("tell","Tell"),("comments","comments.")]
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
CL = coll("Thermostat")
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
M_PAINT, _ = mat("WallPaint", (0.58, 0.55, 0.50), rough=0.7, noise=3)
M_PAINT2, B_PAINT2 = mat("InteriorWallPaint", (0.50, 0.55, 0.58), rough=0.7, emit_rgb=GOLD)
M_FLOOR = tiles("WoodFloor", (0.42, 0.27, 0.15), (0.36, 0.22, 0.12), 0.06, plane="XY")
M_CONC, _ = mat("Concrete", (0.42, 0.42, 0.41), rough=0.85, noise=4)
M_SOIL, _ = mat("Soil", (0.20, 0.14, 0.09), rough=0.95, noise=2)
M_TRIM, _ = mat("Trim", (0.93, 0.93, 0.91), rough=0.35)
M_GLASS, B_GLASS = mat("Glass", (0.9, 0.95, 1.0), rough=0.02)
try: B_GLASS.inputs["Transmission Weight"].default_value = 1.0
except Exception: pass
M_DOOR, _ = mat("DoorWood", (0.36, 0.22, 0.12), rough=0.5, noise=8)
M_STEEL, _ = mat("Steel", (0.75, 0.76, 0.78), rough=0.25, metallic=1.0)
M_DARK, _ = mat("DarkSteel", (0.05, 0.05, 0.055), rough=0.35, metallic=0.6)
M_GALV, _ = mat("Galvanized", (0.62, 0.64, 0.67), rough=0.32, metallic=0.9, noise=6)
M_CAB, _ = mat("FurnaceCabinet", (0.58, 0.59, 0.58), rough=0.42, metallic=0.3)
M_PLAST, B_PLAST = mat("ThermoPlastic", (0.93, 0.93, 0.92), rough=0.32, emit_rgb=GOLD)
M_SCREEN, B_SCREEN = mat("ThermoScreen", (0.02, 0.025, 0.03), rough=0.08, emit_rgb=CYAN)
M_RING, B_RING = emit_mat("SensorRing", WHITE, 3.0)
M_TV, B_TV = mat("TVScreen", (0.01, 0.01, 0.012), rough=0.05, emit_rgb=(0.12, 0.22, 0.85))
M_SHADE, B_SHADE = mat("LampShade", (0.95, 0.88, 0.75), rough=0.6, emit_rgb=(1.0, 0.75, 0.45))
M_WOOD2, _ = mat("Console", (0.25, 0.17, 0.11), rough=0.45)
M_BURN, B_BURN = mat("StoveBurner", (0.04, 0.04, 0.04), rough=0.4, emit_rgb=ORANGE)
M_FLAME, B_FLAME = emit_mat("FurnaceFlame", (1.0, 0.5, 0.15), 0.0)
M_BLUEF, B_BLUEF = emit_mat("FlameCore", (0.25, 0.5, 1.0), 0.0)
M_GOLDG, B_GOLDG = emit_mat("GoldLine", GOLD, 6.0)
M_GREENG, B_GREENG = emit_mat("GreenRing", GREEN, 0.0)
M_HOT, _ = emit_mat("WarmAir", (1.0, 0.42, 0.08), 3.0)
M_COLDB, _ = emit_mat("ColdAir", (0.10, 0.75, 1.0), 3.0)
M_BEAM, EM_BEAM, MX_BEAM = ghost_mat("SunBeam", (1.0, 0.86, 0.55), 0.0)
M_ROOMAIR, EM_AIR, MX_AIR = ghost_mat("RoomAir", CYAN, 0.0)
M_BUBBLE, EM_BUB, MX_BUB = ghost_mat("SensedAir", GOLD, 0.0)
M_DRYW, _ = mat("Drywall", (0.86, 0.85, 0.82), rough=0.8)
M_STUD, _ = mat("Stud", (0.78, 0.62, 0.40), rough=0.7, noise=10)
M_INSUL, _ = mat("Insulation", (0.98, 0.62, 0.68), rough=0.95, noise=14)
M_CABLE, _ = mat("Cable", (0.85, 0.85, 0.80), rough=0.45)
M_PCB, _ = mat("PCB", (0.05, 0.30, 0.16), rough=0.4)
M_CHIP, B_CHIP = mat("SensorChip", (0.03, 0.03, 0.03), rough=0.3, emit_rgb=WHITE)
M_GRASS, _ = mat("Grass", (0.16, 0.36, 0.08), rough=0.8)
M_LAWN, _ = mat("Lawn", (0.14, 0.27, 0.07), rough=0.9, noise=5)
M_POT, _ = mat("Pot", (0.70, 0.71, 0.73), rough=0.2, metallic=1.0)
M_WATER, _ = mat("PotWater", (0.75, 0.9, 1.0), rough=0.05)
EMITTERS = []

# ---------- the furnace schedule (what the bad readings do) ----------
CYC = [(C["short"] + 0.2 + 0.9 * k, C["short"] + 0.2 + 0.9 * k + 0.45) for k in range(4) if C["short"] + 0.65 + 0.9 * k < C["now"]]
ON = [(0, C["shut"]), (C["put"] + 0.4, C["next"]), (C["warm2"], C["shuts"] + 0.1), (C["again"] - 0.35, C["short"])] + CYC + [(C["so"], DUR + 1)]
def RUNNING(t): return any(a <= t < b for a, b in ON)

# =====================================================================
# SET R (x = 0): living room cutaway (front wall + ceiling removed) above a basement with the furnace
# back wall y 200 = outside wall, left wall x -250 = outside wall with the window, right wall x 250 = inside wall (hallway)
# =====================================================================
WX0, WX1, WY1, WH = -250.0, 250.0, 200.0, 260.0
FLOOR = box("Floor", WX0, WX1, -220, WY1, -8, 0, M_FLOOR)
box("FloorEdge", WX0, WX1, -222, -220, -30, 0, M_TRIM)
BACK = box("BackWall", WX0 - 14, WX1 + 14, WY1, WY1 + 14, 0, WH, M_PAINT)
box("Baseboard", WX0, WX1, WY1 - 1.5, WY1, 0, 10, M_TRIM)
# left wall with a window opening (y 20..150, z 90..210)
bm = bmesh.new()
add_box(bm, WX0 - 14, WX0, -220, 20, 0, WH); add_box(bm, WX0 - 14, WX0, 150, WY1, 0, WH)
add_box(bm, WX0 - 14, WX0, 20, 150, 0, 90); add_box(bm, WX0 - 14, WX0, 20, 150, 210, WH)
LEFT = mesh_obj("LeftWall", bm, M_PAINT)
bm = bmesh.new()
add_box(bm, WX0 - 15, WX0 + 1, 16, 20, 86, 214); add_box(bm, WX0 - 15, WX0 + 1, 150, 154, 86, 214)
add_box(bm, WX0 - 15, WX0 + 3, 16, 154, 86, 90); add_box(bm, WX0 - 15, WX0 + 1, 16, 154, 210, 214)
add_box(bm, WX0 - 8, WX0 - 6, 20, 150, 148, 151)
mesh_obj("WindowFrame", bm, M_TRIM)
GLASS = box("WindowGlass", WX0 - 7.6, WX0 - 7.0, 20, 150, 90, 210, M_GLASS)
try: GLASS.visible_shadow = False
except Exception: pass
# right (inside) wall, slightly different paint: it glows gold on "inside wall"
RIGHT = box("RightWall", WX1, WX1 + 14, -220, WY1, 0, WH, M_PAINT2)
box("BaseboardR", WX1 - 1.5, WX1, -220, WY1, 0, 10, M_TRIM)
# entry door in the back wall (x 185..240), opens inward on a hinge at x 240
bm = bmesh.new()
add_box(bm, 181, 185, WY1 - 2, WY1 + 1, 0, 214); add_box(bm, 240, 244, WY1 - 2, WY1 + 1, 0, 214); add_box(bm, 181, 244, WY1 - 2, WY1 + 1, 210, 214)
mesh_obj("DoorFrame", bm, M_TRIM)
DOORCUT = box("DoorCut", 185, 240, WY1 - 5, WY1 + 20, 0.5, 210, None); DOORCUT.hide_render = True; DOORCUT.display_type = "WIRE"
boolean(BACK, DOORCUT)
HINGE = empty("DoorHinge", (240, WY1 + 4, 0))
DOOR = box("Door", -55, 0, -4, 0, 0.5, 209.5, M_DOOR); par(DOOR, HINGE)
par(cyl("DoorKnob", 2.2, 5, "Y", (-49, -6, 100), M_STEEL, seg=16), HINGE)
T_DOOR0, T_DOOR1 = C["door"] - 0.1, C["opposite"] + 0.1
bake_rot(HINGE, lambda t: (0, 0, math.radians(68) * ease((t - T_DOOR0) / 0.9) * (1 - ease((t - C["next"] + 0.6) / 0.6))))
OUTDOOR = box("OutsideBehindDoor", 150, 280, WY1 + 14, WY1 + 400, -2, 0, M_LAWN)
# kitchen corner: stove + pot (x -40..20), TV console + TV + table lamp (x 60..150)
box("StoveBody", -40, 20, 140, 198, 0, 90, M_STEEL)
box("StoveTop", -41, 21, 139, 198, 90, 92, M_DARK)
box("StoveBack", -41, 21, 192, 198, 92, 112, M_STEEL)
BURNERS = []
for k, (bx, by) in enumerate(((-26, 155), (6, 155), (-26, 180), (6, 180))):
    BURNERS.append(torus(f"Burner{k}", 6.0, 0.7, M_BURN, (bx, by, 92.5)))
glowc(B_BURN, [(0, 0.0, ORANGE), (C["next"] - 0.1, 0.0, ORANGE), (C["kitchen"], 6.0, ORANGE), (C["and"] - 0.2, 6.0, ORANGE), (C["and"], 0.0, ORANGE)])
POT = revolve("Pot", [(10.0, 0), (11.0, 0), (11.0, 14), (10.3, 14), (10.3, 0.8), (0, 0.8)], M_POT, seg=48, loc=(-26, 155, 93), closed=False)
box("Console", 58, 152, 165, 198, 0, 55, M_WOOD2)
box("TVStand", 100, 110, 182, 188, 55, 62, M_DARK)
box("TVBody", 68, 142, 186, 191, 62, 108, M_DARK)
TVS = box("TVScreenPane", 69.5, 140.5, 185.6, 186.0, 63.5, 106.5, M_TV)
glowc(B_TV, [(0, 0.25, (0.12, 0.22, 0.85)), (C["tv"] - 0.2, 0.25, (0.12, 0.22, 0.85)), (C["tv"], 0.9, (0.2, 0.35, 1.0)), (C["and"], 0.25, (0.12, 0.22, 0.85))])
cyl("LampBase", 5, 2, "Z", (150, 180, 56), M_DARK, seg=24); cyl("LampStem", 0.8, 34, "Z", (150, 180, 73), M_STEEL, seg=12)
SHADE = revolve("LampShade", [(9.5, 0), (6.0, 16), (5.6, 16), (9.1, 0)], M_SHADE, seg=40, loc=(150, 180, 86))
glowc(B_SHADE, [(0, 1.2, (1.0, 0.75, 0.45)), (C["lamp"] - 0.2, 1.2, (1.0, 0.75, 0.45)), (C["lamp"], 6.0, (1.0, 0.75, 0.45)), (C["and"], 1.2, (1.0, 0.75, 0.45))])
point("LampBulb", (150, 180, 94), 60, (1.0, 0.8, 0.55), radius=3)
# floor heat register at x -90 (below the VENT spot), with slats
XV = -90.0
bm = bmesh.new(); add_box(bm, XV - 15, XV + 15, 176, 194, 0, 0.6)
for k in range(7): add_box(bm, XV - 13, XV + 13, 177.5 + 2.4 * k, 178.3 + 2.4 * k, 0.6, 1.2)
REG = mesh_obj("FloorRegister", bm, M_STEEL)
REGCUT = box("RegisterCut", XV - 13, XV + 13, 178, 192, -20, 2, None); REGCUT.hide_render = True; REGCUT.display_type = "WIRE"; boolean(FLOOR, REGCUT)
# a rug + sofa silhouette so the room reads as a living room
box("Rug", -120, 120, -120, 60, 0, 0.8, mat("Rug", (0.45, 0.20, 0.16), rough=0.95, noise=20)[0])
rbox("Sofa", -110, 60, -200, -140, 0, 38, 6, mat("Sofa", (0.22, 0.30, 0.38), rough=0.8)[0])
rbox("SofaBack", -110, 60, -212, -196, 30, 70, 6, mat("Sofa2", (0.22, 0.30, 0.38), rough=0.8)[0])
# room air tint: cold cyan / hot orange / calm gold
AIR = box("RoomAir", WX0 + 1, WX1 - 1, -215, WY1 - 1, 0.5, WH - 1, M_ROOMAIR)
ghost_keys(EM_AIR, MX_AIR, [(0, 0.0, CYAN), (C["shut"], 0.0, CYAN), (C["rest"], 0.07, CYAN), (C["heres"], 0.07, CYAN), (C["put"], 0.0, CYAN),
    (C["heat"], 0.0, ORANGE), (C["running"] + 0.3, 0.08, ORANGE), (C["next"], 0.0, ORANGE), (C["reads"], 0.0, CYAN), (C["yours"] + 0.3, 0.07, CYAN),
    (C["and"], 0.0, CYAN), (C["so"], 0.0, GOLD), (C["middle"], 0.05, GOLD), (DUR, 0.05, GOLD)])
# ---------- basement under the room ----------
ZB = -240.0
box("BasementSlab", WX0 - 14, WX1 + 14, -220, WY1 + 14, ZB - 10, ZB, M_CONC)
box("BasementBack", WX0 - 14, WX1 + 14, WY1, WY1 + 14, ZB, -8, M_CONC)
box("BasementLeft", WX0 - 14, WX0, -220, WY1 + 14, ZB, -8, M_CONC)
box("BasementRight", WX1, WX1 + 14, -220, WY1 + 14, ZB, -8, M_CONC)
for k in range(-6, 7): box(f"Joist{k}", k * 40 - 2.5, k * 40 + 2.5, -220, WY1, -32, -8, mat("Joist", (0.70, 0.52, 0.32), rough=0.7)[0] if k == -6 else bpy.data.materials["Joist"])
box("SoilL", -900, WX0 - 14, -220, 600, ZB - 10, 0, M_SOIL); box("SoilR", WX1 + 14, 900, -220, 600, ZB - 10, 0, M_SOIL)
box("SoilB", WX0 - 14, WX1 + 14, WY1 + 14, 600, ZB - 10, -2, M_SOIL)
LAWN = box("Lawn", -900, WX0 - 14, -220, 600, 0, 1, M_LAWN)
box("LawnR", WX1 + 14, 900, -220, 600, 0, 1, M_LAWN)
GBLADE = mesh_obj("GrassTuft", (lambda bm: (bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=1.6, radius2=0.0, depth=9), bm)[1])(bmesh.new()), M_GRASS)
GBLADE.location = (0, 0, -2000)
fx.scatter(LAWN, GBLADE, density=0.004, scale_min=0.6, scale_max=1.5, seed=7)
# furnace (x -90), front panel off, burner window, supply duct up to the register
FX0 = XV
box("FurnaceBack", FX0 - 28, FX0 + 28, 160, 162, ZB, ZB + 115, M_CAB)
box("FurnaceL", FX0 - 28, FX0 - 27, 100, 162, ZB, ZB + 115, M_CAB); box("FurnaceR", FX0 + 27, FX0 + 28, 100, 162, ZB, ZB + 115, M_CAB)
box("FurnaceTop", FX0 - 28, FX0 + 28, 100, 162, ZB + 114, ZB + 115, M_CAB)
box("FurnaceDeck", FX0 - 27, FX0 + 27, 100, 160, ZB + 46, ZB + 47, M_GALV)
box("FurnacePanelLow", FX0 - 28, FX0 + 28, 99, 100, ZB, ZB + 45, M_CAB)
for k in range(4): rbox(f"HXCell{k}", FX0 - 22 + k * 11.5, FX0 - 14 + k * 11.5, 118, 150, ZB + 55, ZB + 105, 2.5, mat("HXSteel", (0.42, 0.40, 0.39), rough=0.35, metallic=1.0)[0] if k == 0 else bpy.data.materials["HXSteel"])
FLAMES = []
for k in range(4):
    fl = revolve(f"Flame{k}", [(0.0, 0), (2.6, 2), (2.2, 9), (0.0, 14)], M_FLAME, seg=16, loc=(FX0 - 18 + k * 11.5, 112, ZB + 50))
    core = revolve(f"FlameCore{k}", [(0.0, 0), (1.4, 1.5), (0.9, 5), (0.0, 7)], M_BLUEF, seg=12, loc=(FX0 - 18 + k * 11.5, 112, ZB + 50))
    FLAMES += [fl, core]
    fl.rotation_euler = (math.radians(-90), 0, 0); core.rotation_euler = (math.radians(-90), 0, 0)
glowc(B_FLAME, [(t, s, (1.0, 0.5, 0.15)) for t, s in step_keys(ON, 16.0, 0.0, DUR)])
glowc(B_BLUEF, [(t, s, (0.25, 0.5, 1.0)) for t, s in step_keys(ON, 14.0, 0.0, DUR)])
for o in FLAMES: bake_scale(o, lambda t, s=random.random() * 6: ((1.0 if RUNNING(t) else 0.05),) * 2 + ((0.88 + 0.12 * math.sin(2 * math.pi * 3.1 * t + s)) * (1.0 if RUNNING(t) else 0.05),))
open_box("Plenum", FX0 - 26, FX0 + 26, 102, 160, ZB + 115, ZB + 140, 0.8, M_GALV, open_=("front", "bottom"))

box("SupplyDuctBack", FX0 - 13, FX0 + 13, 193, 194, ZB + 125, -1, M_GALV); box("SupplyDuctL", FX0 - 13, FX0 - 12, 176, 194, ZB + 125, -1, M_GALV)
box("SupplyDuctR", FX0 + 12, FX0 + 13, 176, 194, ZB + 125, -1, M_GALV); box("SupplyDuctLink", FX0 - 13, FX0 + 13, 160, 194, ZB + 125, ZB + 140, M_GALV)
# warm air beads: furnace -> duct -> register -> up the wall (only while the furnace runs)
def on_wins(lo=0.0, hi=DUR):
    return [(max(lo, a), min(hi, b)) for a, b in ON if min(hi, b) > max(lo, a)]
WARM_PATH = Path([(FX0, 130, ZB + 110), (FX0, 185, ZB + 135), (FX0, 185, -2), (FX0, 186, 30), (FX0 + 2, 192, 120), (FX0 + 6, 192, 200)])
WARM = beads("WarmBead", WARM_PATH, 26, 1.9, M_HOT, on_wins(), speed=150.0)
# ---------- the room thermostat (one unit that moves to each wrong spot, then to the inside wall) ----------
def make_thermo(name, s=1.0):
    root = empty(name)
    par(rbox(name + "Case", -6 * s, 6 * s, -2.4 * s, 0, -4.5 * s, 4.5 * s, 1.2 * s, M_PLAST), root)
    par(rbox(name + "Screen", -3.6 * s, 3.6 * s, -2.5 * s, -2.3 * s, -1.2 * s, 3.0 * s, 0.4 * s, M_SCREEN), root)
    par(box(name + "Ring", -4.5 * s, 4.5 * s, -2.55 * s, -2.35 * s, -3.4 * s, -2.8 * s, M_RING), root)
    for k in range(5): par(box(f"{name}Vent{k}", -5 * s + 2.2 * k * s, -4.2 * s + 2.2 * k * s, -2.45 * s, -2.3 * s, 3.8 * s, 4.2 * s, M_DARK), root)
    return root
SPOTS = {"sun": Vector((-160, WY1, 150)), "door": Vector((165, WY1, 150)), "kit": Vector((40, WY1, 152)), "vent": Vector((XV, WY1, 150)),
         "good": Vector((WX1, 40, 142))}
TH = make_thermo("Thermo")
def th_pos(t):
    seq = [(0, "sun"), (C["put"], "door"), (C["next"], "kit"), (C["and"], "vent")]
    if t >= C["so"]: return SPOTS["good"]
    k = max(i for i, (t0, _) in enumerate(seq) if t >= t0)
    p = SPOTS[seq[k][1]]
    if k > 0:
        u = ease((t - seq[k][0]) / 0.6); p = SPOTS[seq[k - 1][1]].lerp(p, u)
    return p
bake_loc(TH, lambda t: tuple(th_pos(t)))
bake_rot(TH, lambda t: (0, 0, -math.pi / 2 if t >= C["so"] else 0.0))
# sensor ring colour = what the thermostat thinks (red warm / cyan cold / green right)
glowc(B_RING, [(0, 3.0, WHITE), (C["sunny"], 3.0, WHITE), (C["sun"], 9.0, RED), (C["heres"], 9.0, RED), (C["put"], 3.0, WHITE), (C["every"], 9.0, CYAN),
    (C["next"], 3.0, WHITE), (C["reads"], 9.0, RED), (C["and"], 3.0, WHITE), (C["blasts"], 9.0, RED), (C["cools"], 9.0, CYAN), (C["again"], 9.0, RED),
    (C["short"], 3.0, WHITE)] + [(a, 9.0, RED) for a, b in CYC] + [(b, 9.0, CYAN) for a, b in CYC] + [(C["now"], 3.0, WHITE), (C["so"], 3.0, WHITE),
    (C["middle"], 9.0, GREEN), (DUR, 9.0, GREEN)])
# sunbeam through the window onto the SUN spot (spot light + a soft beam shaft + dust motes)
SUN_TGT = SPOTS["sun"] + Vector((0, -2, -10)); WIN_C = Vector((WX0 - 7, 85, 170)); SUN_SRC = SUN_TGT + 3.4 * (WIN_C - SUN_TGT)
sl_d = bpy.data.lights.new("SunSpot", "SPOT"); sl_d.spot_size = math.radians(13); sl_d.spot_blend = 0.25; sl_d.color = (1.0, 0.86, 0.62); sl_d.shadow_soft_size = 4
SUNL = bpy.data.objects.new("SunSpot", sl_d); scene.collection.objects.link(SUNL); SUNL.location = SUN_SRC; aim(SUNL, SUN_TGT)
SUN_ON = [(0, C["put"] + 0.2), (C["so"], DUR)]
light_keys(sl_d, [(0, 1.2e6), (C["put"], 1.2e6), (C["put"] + 0.5, 4e5), (DUR, 4e5)])

bm = bmesh.new()
w0 = [WIN_C + Vector((0, dy, dz)) for dy, dz in ((-30, -28), (30, -28), (30, 28), (-30, 28))]
w1 = [SUN_TGT + Vector((dx, 0, dz)) for dx, dz in ((-14, -10), (14, -10), (14, 12), (-14, 12))]
vs0 = [bm.verts.new(p) for p in w0]; vs1 = [bm.verts.new(p) for p in w1]
for i in range(4):
    j = (i + 1) % 4; bm.faces.new([vs0[i], vs0[j], vs1[j], vs1[i]])
BEAM = mesh_obj("SunShaft", bm, M_BEAM); BEAM.hide_render = True   # flat shaft read as a shelf in the cloud stills: patch + motes carry the beam
ghost_keys(EM_BEAM, MX_BEAM, [(0, 0.045, (1.0, 0.86, 0.55)), (C["put"], 0.045, (1.0, 0.86, 0.55)), (C["put"] + 0.5, 0.0, (1.0, 0.86, 0.55)),
    (C["so"], 0.0, (1.0, 0.86, 0.55)), (C["sun2"], 0.0, (1.0, 0.86, 0.55)), (C["sun2"] + 0.3, 0.06, (1.0, 0.86, 0.55)), (DUR, 0.06, (1.0, 0.86, 0.55))])
MOTE = obj_from("MoteEmit", sphere_mesh("MoteMe", 18.0, 1), None, (-205, 140, 150)); MOTE.hide_render = False
pm = fx.particles(MOTE, "dust", 1, F(C["put"]), count=260); particle_mat(pm, emit_mat("Mote", (1.0, 0.9, 0.7), 3.0)[0], 0.35, 1.5, 120, 0.0) if pm else None; EMITTERS.append(MOTE)
# cold gusts through the open door onto the DOOR spot
GUST_PATH = [Path([(212 + dx, WY1 + 60, 120 + dz), (212 + dx, WY1 - 8, 130 + dz), (185, WY1 - 6, 145 + dz * 0.3), (SPOTS["door"].x + 4, WY1 - 4, 150 + dz * 0.2)])
             for dx, dz in ((-12, -20), (0, 0), (12, 22), (-6, 40))]
GUSTS = []
for k, gp in enumerate(GUST_PATH): GUSTS += beads(f"Gust{k}", gp, 7, 1.4, M_COLDB, [(C["every"] - 0.3, C["heat"] - 0.1)], speed=120.0)
GUSTE = obj_from("GustEmit", sphere_mesh("GustMe", 14.0, 1), None, (212, WY1 - 10, 120)); GUSTE.hide_render = False
pm = fx.particles(GUSTE, "dust", F(C["door"]), F(C["heat"]), count=420); particle_mat(pm, emit_mat("Frost", (0.75, 0.95, 1.0), 2.0)[0], 0.45, 25.0, 40, -0.02) if pm else None; EMITTERS.append(GUSTE)
# heat shimmer from stove / TV / lamp to the KIT spot
HEAT_PATHS = [Path([(-26 + dx, 160, 108), (-5 + dx, 180, 140), (SPOTS["kit"].x - 4, WY1 - 4, 150)]) for dx in (-6, 6)] + \
             [Path([(105, 186, 110), (80, 192, 135), (SPOTS["kit"].x + 4, WY1 - 4, 150)]), Path([(150, 180, 104), (110, 190, 140), (SPOTS["kit"].x + 5, WY1 - 4, 153)])]
SHIM = []
for k, hp in enumerate(HEAT_PATHS): SHIM += beads(f"Shim{k}", hp, 6, 1.3, M_HOT, [(C["kitchen"] - 0.1, C["and"] - 0.1)], speed=70.0)
# Mantaflow: the pot boiling on the stove (1 short shot, laptop bakes with --bake-fluid; hidden without a cache)
FL_DOM = box("BoilDomain", -36, -16, 145, 165, 94, 107, None)
FL_IN = obj_from("BoilInflow", sphere_mesh("BoilInMe", 2.0, 2), None, (-26, 155, 100)); FL_IN.display_type = "WIRE"; FL_IN.hide_render = True
fx.fluid_domain(FL_DOM, FL_IN, eff=[POT], res=48, start=F(C["next"] - 0.5), end=F(C["and"]), cache_dir=os.path.join(HERE, "cache_fluid"))
FL_DOM.data.materials.append(M_WATER)
if FLUID_BAKE: windows(FL_DOM, [(C["next"] - 0.5, C["and"])])
else: FL_DOM.hide_render = True
WATER_STILL = cyl("PotWaterStill", 10.2, 0.4, "Z", (-26, 155, 102), M_WATER, seg=32)
if FLUID_BAKE: windows(WATER_STILL, [(0, C["next"] - 0.5), (C["and"], DUR)])
# gold height line for the right spot (floor -> thermostat centre, "about five feet")
bm = bmesh.new()
add_seg(bm, (WX1 - 3, 22, 0.5), (WX1 - 3, 22, SPOTS["good"].z), 0.7, seg=8)
add_seg(bm, (WX1 - 3, 17, 0.5), (WX1 - 3, 27, 0.5), 0.7); add_seg(bm, (WX1 - 3, 17, SPOTS["good"].z), (WX1 - 3, 27, SPOTS["good"].z), 0.7)
HLINE = mesh_obj("HeightLine", bm, M_GOLDG)
bake_scale(HLINE, lambda t: (1, 1, max(0.001, ease((t - C["five"] + 0.2) / 0.6))))
windows(HLINE, [(C["five"] - 0.2, C["is"])])
GRING = torus("GoodRing", 11.0, 0.5, M_GREENG, (WX1 - 3.5, 40, 142)); GRING.rotation_euler = (0, math.pi / 2, 0)
glowc(B_GREENG, [(0, 0.0, GREEN), (C["middle"] - 0.1, 0.0, GREEN), (C["middle"] + 0.2, 8.0, GREEN), (DUR, 8.0, GREEN)])
windows(GRING, [(C["middle"] - 0.1, DUR)])
glowc(B_PAINT2, [(0, 0.0, GOLD), (C["inside3"] - 0.1, 0.0, GOLD), (C["inside3"] + 0.2, 0.35, GOLD), (C["outside"] - 0.1, 0.35, GOLD), (C["outside"] + 0.2, 0.0, GOLD)])
# outside walls flash cyan on "outside wall"
M_OUTG, EM_OUT, MX_OUT = ghost_mat("OutsideWallGlow", CYAN, 0.0)
OWG = box("OutsideWallGlowBack", WX0, WX1, WY1 - 1.0, WY1 - 0.6, 10, WH, M_OUTG)
ghost_keys(EM_OUT, MX_OUT, [(0, 0.0, CYAN), (C["outside"] - 0.1, 0.0, CYAN), (C["outside"] + 0.2, 0.18, CYAN), (C["tell"] + 0.4, 0.18, CYAN), (C["comments"], 0.0, CYAN)])

# =====================================================================
# SET T (x = 1500): macro of the thermostat on the wall, cut open at x = XT (left half removed): sensor, wire hole, wall cavity
# =====================================================================
XT = 1500.0; ZT = 150.0
DRYW = box("MacroDrywall", XT, XT + 70, -1.3, 0, 40, 230, M_DRYW)
box("MacroDrywallBack", XT - 60, XT + 70, 9.0, 10.3, 40, 230, M_DRYW)           # far side of the cavity (the next room's drywall)
HOLECUT = cyl("HoleCutter", 1.3, 10, "Y", (XT, -1, ZT), None, seg=24); HOLECUT.hide_render = True; HOLECUT.display_type = "WIRE"
boolean(DRYW, HOLECUT)
box("MacroDrywallL", XT - 60, XT - 40, -1.3, 0, 40, 230, M_DRYW)
STUD_L = box("StudL", XT - 41, XT - 37.2, 0, 9.0, 40, 230, M_STUD)
box("StudR", XT + 18, XT + 21.8, 0, 9.0, 40, 230, M_STUD)
BLOCK = box("FireBlock", XT - 37.2, XT + 18, 0, 9.0, 118, 121.8, M_STUD)
box("BottomPlate", XT - 41, XT + 21.8, 0, 9.0, 40, 43.8, M_STUD)
box("MacroBackdrop", XT - 300, XT + 300, 60, 64, -100, 400, mat("Backdrop", (0.035, 0.04, 0.05), rough=0.8)[0])
BATT = box("InsulationBatt", XT - 80, XT - 41, 0.5, 8.5, 40, 230, M_INSUL)
FIB = obj_from("FiberSpeck", sphere_mesh("FiberMe", 0.35, 1), M_INSUL); FIB.location = (0, 0, -3000)
fx.scatter(BATT, FIB, density=0.8, scale_min=0.5, scale_max=1.4, seed=5)
# cable up the cavity, through the fire block, out of the hole
CABLE, _ = tube("ThermoCable", [(XT - 8, 5.0, 44), (XT - 8, 5.0, 115), (XT - 6, 5.0, 125), (XT - 3, 4.0, 145), (XT - 0.5, 1.0, 149), (XT + 0.4, -1.8, 150)], 0.55, M_CABLE, seg=10)
# thermostat at 1.5x real size, right half only (cut face at XT)
bm = rbox_bm(XT - 6, XT + 6, -3.6, -1.3, ZT - 4.5, ZT + 4.5, 1.0)
geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(XT, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
MCASE = mesh_obj("MacroCase", bm, M_PLAST); solidify(MCASE, 0.18)
box("MacroScreen", XT, XT + 3.6, -3.7, -3.55, ZT - 1.2, ZT + 3.0, M_SCREEN)
box("MacroPCB", XT, XT + 5.0, -2.0, -1.8, ZT - 3.8, ZT + 3.8, M_PCB)
CHIP = box("SensorChipBody", XT + 0.3, XT + 1.9, -2.5, -2.0, ZT + 0.6, ZT + 2.2, M_CHIP)
glowc(B_CHIP, [(0, 0.0, WHITE), (C["sensor"] - 0.2, 1.0, WHITE), (C["warms"], 2.0, RED), (C["warms"] + 0.6, 10.0, RED), (C["furnace"], 10.0, RED),
    (C["now"], 1.0, WHITE), (C["blow"], 2.0, CYAN), (C["sensor2"], 10.0, CYAN), (C["plug"] + 0.5, 10.0, CYAN), (C["insulation"] + 0.4, 1.5, WHITE), (DUR, 1.5, WHITE)])
# sensed-air bubble: "only feels the air right around it"
BUB = obj_from("SensedBubble", sphere_mesh("BubbleMe", 16.0, 3), M_BUBBLE, (XT + 2, -6, ZT))
ghost_keys(EM_BUB, MX_BUB, [(0, 0.0, GOLD), (C["feels"] - 0.1, 0.0, GOLD), (C["feels"] + 0.3, 0.16, GOLD), (C["whole"], 0.16, GOLD), (C["whole"] + 0.3, 0.0, GOLD)])
bake_scale(BUB, lambda t: (max(0.001, pop(t, C["feels"] - 0.1, 0.4)),) * 3)
windows(BUB, [(C["feels"] - 0.2, C["whole"] + 0.4)])
# macro sun: spot + shaft + motes ("light hits the case")
ms_d = bpy.data.lights.new("MacroSun", "SPOT"); ms_d.spot_size = math.radians(14); ms_d.spot_blend = 0.3; ms_d.color = (1.0, 0.86, 0.62)
MSUN = bpy.data.objects.new("MacroSun", ms_d); scene.collection.objects.link(MSUN); MSUN.location = (XT - 90, -150, 250); aim(MSUN, (XT + 2, -2, ZT))
light_keys(ms_d, [(0, 0.0), (C["heres"] - 0.05, 0.0), (C["light"], 0.0), (C["light"] + 0.3, 9e4), (C["put"] - 0.1, 9e4), (C["put"], 0.0)])
MMOTE = obj_from("MacroMoteEmit", sphere_mesh("MMoteMe", 10.0, 1), None, (XT - 30, -50, 195)); MMOTE.hide_render = False
pm = fx.particles(MMOTE, "dust", F(C["heres"]), F(C["furnace"]), count=160); particle_mat(pm, emit_mat("MMote", (1.0, 0.9, 0.7), 3.0)[0], 0.12, 0.6, 80, 0.0) if pm else None; EMITTERS.append(MMOTE)
# warm "heat soak" arrows into the case (sun) + cold air up the cavity and out of the hole (hidden one)
bm = bmesh.new()
for k in range(3): add_arrow(bm, (XT - 26 + 2 * k, ZT + 18 - 6 * k), (1.0, -0.55), 15, 3.0, y=-6)
SUNAR = mesh_obj("SunArrows", bm, M_GOLDG); windows(SUNAR, [(C["light"] + 0.2, C["sensor"])])
CAV_PATHS = [Path([(XT - 20 + dx, 4.5, 44), (XT - 14 + dx, 4.5, 110), (XT - 10, 4.5, 123), (XT - 2, 4.0, 147), (XT + 0.3, 0.0, ZT), (XT + 1.0, -2.2, ZT + 1.4)])
             for dx in (-8, 0, 8)]
CAVB = []
for k, cp in enumerate(CAV_PATHS): CAVB += beads(f"CavAir{k}", cp, 14, 0.55, M_COLDB, [(C["inside"] - 0.2, C["installation"] + 0.3)], speed=60.0)
PLUG = cyl("InsulationPlug", 1.45, 6.0, "Y", (XT, 2.6, ZT), M_INSUL, seg=20)
bake_scale(PLUG, lambda t: (1, max(0.001, ease((t - C["plug"]) / 0.5)), 1)); windows(PLUG, [(C["plug"], DUR)])
# rigid body: a few insulation tufts shaken loose fall onto the fire block
TUFTS = []
random.seed(9)
for k in range(6):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.7, 1.2))
    o = mesh_obj(f"Tuft{k}", bm, M_INSUL); o.location = (XT - 4 - random.uniform(0, 14), random.uniform(2.5, 6.5), ZT + 6 + random.uniform(0, 8))
    windows_r(o, [(C["plug"] + 0.1, DUR)]); TUFTS.append(o)
fx.rigid(TUFTS, passive=[BLOCK], mass=0.01, friction=0.9, bounce=0.05)
T_REL = C["plug"] + 0.3
try:
    for o in TUFTS:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(T_REL))
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(T_REL) + 1)
    scene.rigidbody_world.substeps_per_frame = 20
except Exception as e: print("kinematic keys skipped", e)

# ================= lights + world =================
fx.hdri("sunrise", strength=0.35, rotation_deg=120.0, show_background=False)
fx.glare(threshold=1.0, strength=0.45, size=7)
LS = float(arg("--light", "1.0"))
area("RKey", (-150, -420, 330), 260, 6.5e4 * LS, (1.0, 0.94, 0.86), (0, 100, 110))
area("RFill", (260, -380, 160), 200, 2.2e4 * LS, (0.85, 0.9, 1.0), (0, 100, 110))
area("RTop", (0, 0, 420), 300, 3e4 * LS, (1.0, 0.95, 0.9), (0, 50, 0))
area("BFurn", (XV + 40, -40, ZB + 120), 80, 2.5e4 * LS, (1.0, 0.92, 0.85), (XV, 120, ZB + 60))
area("BKey", (-60, -300, -80), 200, 9e4 * LS, (0.85, 0.9, 1.0), (XV, 100, -170))
point("BBulb", (60, 60, -45), 2500 * LS, (1.0, 0.82, 0.6), radius=3)
area("TKey", (XT - 70, -110, 210), 70, 6000 * LS, (1.0, 0.93, 0.84), (XT, 0, ZT))
area("TRim", (XT + 60, -40, 200), 50, 2500 * LS, (0.6, 0.78, 1.0), (XT, 0, ZT))
area("TFill", (XT - 60, -80, 80), 60, 3000 * LS, (1.0, 0.85, 0.7), (XT - 10, 4, 110))
area("TCav", (XT - 30, -40, 120), 30, 1500 * LS, (0.8, 0.9, 1.0), (XT - 10, 5, 120))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 8000
S = SPOTS
WIDE = ((40, -640, 160), (-10, 100, 0), 26)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-110, 40, 175), (S["sun"].x, WY1, 150), 30),                       # hook: sunbeam on the thermostat
    (C["sunny"] + 0.2, (-135, 110, 160), (S["sun"].x, WY1, 150), 36),
    (C["sun"], WIDE[0], WIDE[1], WIDE[2], "cut"),                               # heat off, rest of the house cold
    (C["your"] - 0.05, (30, -610, 160), (-10, 100, 0), 26),
    (C["your"], (XT + 30, -70, 160), (XT + 2, -2, ZT), 46, "cut"),            # only feels the air right around it
    (C["whole"] - 0.05, (XT + 22, -95, 158), (XT + 2, -2, ZT), 40),
    (C["whole"], (-20, -560, 150), (-10, 100, 10), 26, "cut"),                  # the whole house follows
    (C["heres"] - 0.05, (-30, -600, 155), (-10, 100, 10), 26),
    (C["heres"], (XT + 28, -60, 165), (XT + 1, -2, ZT), 50, "cut"),           # light hits the case
    (C["sensor"] - 0.3, (XT + 18, -45, 160), (XT + 1, -2, ZT), 55),
    (C["sensor"], (XT - 16, -24, 158), (XT + 1.5, -2.2, ZT + 1), 60),          # sensor inside warms up (cut face)
    (C["furnace"] - 0.05, (XT - 14, -20, 157), (XT + 1.5, -2.2, ZT + 1), 62),
    (C["furnace"], (XV + 60, -120, ZB + 95), (XV, 120, ZB + 70), 30, "cut"),   # the furnace stops early
    (C["put"] - 0.05, (XV + 55, -112, ZB + 92), (XV, 120, ZB + 70), 30),
    (C["put"], (110, -150, 165), (190, WY1, 130), 28, "cut"),                 # near a door
    (C["every"] - 0.05, (120, -110, 160), (185, WY1, 135), 30),
    (C["every"], (140, 100, 160), (S["door"].x + 8, WY1, 148), 40, "cut"),    # cold gusts on the sensor
    (C["heat"] - 0.05, (135, 110, 158), (S["door"].x + 8, WY1, 148), 42),
    (C["heat"], (XV + 60, -120, ZB + 95), (XV, 120, ZB + 70), 30, "cut"),      # heat keeps running
    (C["next"] - 0.05, (XV + 50, -110, ZB + 90), (XV, 120, ZB + 70), 31),
    (C["next"], (40, -120, 150), (50, WY1, 110), 26, "cut"),                   # kitchen, lamp, TV
    (C["reads"], (45, -60, 150), (45, WY1, 130), 30),
    (C["and"] - 0.05, (45, -50, 152), (42, WY1, 135), 31),
    (C["and"], (XV + 40, 30, 120), (XV, WY1, 80), 26, "cut"),                  # above a heat vent
    (C["starts"], (XV + 35, 60, 125), (XV, WY1, 95), 28),
    (C["short"] - 0.05, (XV + 35, 65, 125), (XV, WY1, 95), 28),
    (C["short"], WIDE[0], WIDE[1], WIDE[2], "cut"),                             # short cycling (room + furnace)
    (C["now"] - 0.05, (60, -610, 160), (-10, 100, 0), 26),
    (C["now"], (XT - 70, -80, 175), (XT - 8, 3, ZT - 5), 36, "cut"),          # the hidden one: the wire hole
    (C["hole"], (XT - 32, -38, 158), (XT, 0, ZT), 48),
    (C["nobody"] - 0.05, (XT - 30, -36, 157), (XT, 0, ZT), 48),
    (C["inside"], (XT - 75, -95, 110), (XT - 10, 4, 115), 30),                 # air from inside the wall, attic, crawl space
    (C["blow"] - 0.05, (XT - 72, -92, 118), (XT - 8, 4, 125), 30),
    (C["blow"], (XT - 26, -30, 156), (XT, 0, ZT), 52, "cut"),                 # right onto the sensor
    (C["plug"] - 0.05, (XT - 24, -28, 155), (XT, 0, ZT), 54),
    (C["plug"], (XT - 40, -55, 162), (XT - 4, 3, ZT - 8), 40),                 # plug it, tufts drop
    (C["so"] - 0.05, (XT - 42, -60, 163), (XT - 4, 3, ZT - 8), 40),
    (C["so"], (40, -560, 150), (60, 80, 120), 26, "cut"),                      # where should it go
    (C["middle"], (90, -260, 150), (WX1, 40, 130), 30),
    (C["five"], (150, -110, 120), (WX1, 40, 90), 30),                          # about five feet up
    (C["away"], (120, -180, 140), (WX1, 40, 120), 28),
    (C["is"], (30, -700, 150), (40, 80, 110), 24, "cut"),                      # inside wall or outside wall?
    (DUR, (20, -760, 150), (40, 80, 105), 24),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0, min(22.0, 0.12 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:          # glowing beads / motes / tufts' shadows read as dark dots on the wall
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("WarmAir", "ColdAir", "GoldLine", "GreenRing"):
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
else: fx.bake_rigid(max(1, F(T_REL) - 10), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
def W(o, p=(0, 0, 0)): return ("obj", o, p)
AP = {
    "thermo": W(TH, (0, -3, 0)), "window": (WX0 - 6, 85, 150), "door": (212, WY1 - 2, 120), "stove": (-10, 160, 100), "tv": (105, 185, 90),
    "lamp": (150, 180, 100), "vent": (XV, 185, 1), "furnace": (XV, 100, ZB + 80), "good": (WX1 - 3, 40, 142), "height": (WX1 - 3, 22, 71),
    "insideWall": (WX1 - 1, 60, 190), "ventAir": (XV, 192, 70), "outsideWall": (0, WY1 - 1, 220), "sensor": (XT + 1.1, -2.6, ZT + 1.4), "hole": (XT + 0.2, -1.3, ZT - 1.4),
    "cavity": (XT - 14, 4.5, 95), "plug": (XT - 0.5, 1.0, ZT + 1.5), "macroCase": (XT + 5, -3.6, ZT + 3), "batt": (XT - 60, 0.5, 120),
}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p_v = p_[1].matrix_world @ Vector(p_[2]) if isinstance(p_[0], str) else Vector(p_)
        p = world_to_camera_view(scene, cam, p_v)
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "furnace_on": [RR(a, min(b, DUR)) for a, b in ON],
          "door_open": round(T_DOOR0, 3), "door_close": round(C["next"] - 0.6, 3), "gusts": RR(C["every"] - 0.3, C["heat"] - 0.1),
          "slides": [round(C["put"], 3), round(C["next"], 3), round(C["and"], 3)], "move_good": round(C["so"], 3),
          "sun_heat": round(C["light"] + 0.3, 3), "sensor_hot": round(C["warms"] + 0.3, 3), "bubble": round(C["feels"], 3),
          "burners": round(C["kitchen"], 3), "tv": round(C["tv"], 3), "lamp": round(C["lamp"], 3), "boil": RR(C["next"] - 0.5, C["and"]),
          "cycles": [RR(a, b) for a, b in CYC], "cav_air": RR(C["inside"] - 0.2, C["installation"] + 0.3), "plug": round(C["plug"], 3),
          "tufts": round(T_REL, 3), "tufts_land": round(T_REL + 0.45, 3), "height_line": round(C["five"] - 0.2, 3), "green": round(C["middle"], 3)}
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
