# Pot lid hole (3d-43): "That little hole in your pot lid isn't for a thermometer. It's a steam vent."
# Heat at the bottom turns water into steam (~1,600x the volume). Under a sealed lid the steam lifts the lid, puffs out the side, the lid drops = the rattle.
# Starch (pasta/rice) coats bubbles so they don't pop: foam stacks up and climbs toward the rim. The hole gives the steam a steady way out,
# pressure under the lid ~ the air outside, the lid sits still. Plug it -> may boil over faster. Pressure cooker = the opposite on purpose (locked lid,
# ~250 F, safety valve). Some slow cookers do have a thermometer hole.
# Illustrative, 1 unit = 1 cm. Sets along X: A 0 hero pot (vented lid) + thermometer, D 200 half pot sealed lid (rattle, starch foam), B 400 half pot heat,
# C 600 one cup vs 1,600 cups, F 800 half pot vented lid + plug + boil-over, G 1000 pressure cooker half, H 1200 slow cooker with probe.
# Generic parts, no brand, no text, no people. Run from the episode folder:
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
CUES = [("that","That"),("hole","hole"),("pot","pot"),("lid","lid"),("isnt","isn't"),("thermometer","thermometer."),("its","It's"),("steam","steam"),
  ("vent","vent,"),("without","without"),("lid2","lid"),("rattles","rattles"),("pot2","pot"),("boil","boil"),("over","over."),("heat","Heat"),
  ("bottom","bottom,"),("water","water"),("turns","turns"),("steam2","steam."),("steam3","steam"),("huge","huge."),("one","One"),("cup","cup"),
  ("becomes","becomes"),("sixteen","sixteen"),("cups","cups"),("steam4","steam."),("all","All"),("rises","rises"),("hits","hits"),("lid3","lid."),
  ("nowhere","nowhere"),("pushes","pushes"),("up","up,"),("puffs","puffs"),("side","side,"),("drops","drops"),("down","down."),("lift1","Lift,"),
  ("drop1","drop,"),("lift2","lift,"),("drop2","drop."),("thats","That's"),("rattle","rattle."),("now","Now"),("add","add"),("pasta","pasta"),
  ("rice","rice."),("starch","starch"),("coats","coats"),("bubble","bubble,"),("stop","stop"),("popping","popping."),("stack","stack"),("climb","climb"),
  ("walls","walls,"),("push","push"),("rim","rim."),("little","little"),("hole2","hole"),("gives","gives"),("steady","steady"),("out","out."),
  ("keeps","keeps"),("pressure","pressure"),("same","same"),("air","air"),("outside","outside,"),("sits","sits"),("still","still."),
  ("cookware","cookware"),("snopes","Snopes"),("plug","Plug"),("hole3","hole,"),("boil2","boil"),("faster","faster."),("pcooker","pressure"),
  ("cooker","cooker"),("opposite","opposite"),("locks","locks"),("traps","traps"),("steam5","steam,"),("boils","boils"),("two","two"),("fifty","fifty"),
  ("degrees","degrees"),("instead","instead"),("twelve","twelve."),("why","why"),("safety","safety"),("valve","valve."),("some","Some"),("slow","slow"),
  ("hole4","hole"),("thermo2","thermometer."),("regular","regular"),("pot3","pot"),("steam6","steam."),("does","Does"),("hole5","hole?"),
  ("tell","Tell"),("comments","comments.")]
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
CL = coll("PotLid")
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
FLUID_BAKE = "--bake-fluid" in ARGS
GOLD = (0.98, 0.74, 0.27)
CYAN = (0.30, 0.92, 1.0)
RED = (1.0, 0.30, 0.24)
GREEN = (0.35, 1.0, 0.45)
def glowc(bsdf, keys):
    s_in, c_in = bsdf.inputs["Emission Strength"], bsdf.inputs["Emission Color"]
    for t, s, rgb in keys:
        s_in.default_value = s; s_in.keyframe_insert("default_value", frame=F(t))
        c_in.default_value = (*rgb, 1); c_in.keyframe_insert("default_value", frame=F(t))

# ---------- materials ----------
M_SEC, B_SEC = mat("CutSteel", (0.95, 0.95, 0.97), rough=0.3, emit_rgb=(1.0, 1.0, 1.0)); B_SEC.inputs["Emission Strength"].default_value = 0.5
M_STEEL, B_STEEL = mat("PotSteel", (0.85, 0.86, 0.89), rough=0.24, metallic=1.0, emit_rgb=GOLD)
M_BASE, B_BASE = mat("PotBase", (0.55, 0.56, 0.6), rough=0.3, metallic=1.0, emit_rgb=(1.0, 0.42, 0.10))
M_BASECUT, B_BASECUT = mat("PotBaseCut", (0.95, 0.6, 0.3), rough=0.4, emit_rgb=(1.0, 0.42, 0.10)); B_BASECUT.inputs["Emission Strength"].default_value = 0.4
def glass_mat(name, rgb=(0.86, 0.95, 1.0), rough=0.04):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["IOR"].default_value = 1.5; b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*CYAN, 1)
    return m, b
M_LID, B_LID = glass_mat("LidGlass")
M_LIDCUT, B_LIDCUT = mat("LidCut", (0.6, 0.9, 1.0), rough=0.2, emit_rgb=CYAN); B_LIDCUT.inputs["Emission Strength"].default_value = 0.8
M_KNOB, _ = mat("Knob", (0.03, 0.03, 0.035), rough=0.35)
M_WATER, B_WATER, V_WATER = water_sec("Water")
M_FLAME, B_FLAME = emit_mat("Flame", (0.22, 0.48, 1.0), 14.0)
M_GRATE, _ = mat("Grate", (0.04, 0.04, 0.045), rough=0.55, metallic=0.4)
M_BURNER, _ = mat("BurnerCap", (0.12, 0.12, 0.13), rough=0.4, metallic=0.8)
M_FOAM, B_FOAM = mat("Foam", (0.93, 0.92, 0.86), rough=0.55, emit_rgb=RED)
M_BUB, B_BUB = mat("FoamBubble", (0.97, 0.97, 0.94), rough=0.15, emit_rgb=(1.0, 0.98, 0.92)); B_BUB.inputs["Emission Strength"].default_value = 0.35
M_TABLE, _ = mat("Cooktop", (0.02, 0.021, 0.025), rough=0.12)
M_BACK, _ = mat("Backdrop", (0.05, 0.055, 0.07), rough=0.8)
M_ARROW, B_ARROW = emit_mat("SteamArrow", (0.85, 1.0, 1.0), 6.0)
M_STEAMB, B_STEAMB = emit_mat("SteamBead", (0.85, 1.0, 1.0), 5.0)
M_RED, B_RED = emit_mat("Warn", RED, 0.0)
M_GOLDG, B_GOLDG = emit_mat("HoleGlow", GOLD, 0.0)
M_GREEN, B_GREEN = emit_mat("ProbeOK", GREEN, 0.0)
M_PLUG, B_PLUG = mat("Plug", (0.75, 0.08, 0.06), rough=0.5, emit_rgb=RED)
M_GASKET, B_GASKET = mat("Gasket", (0.05, 0.05, 0.05), rough=0.6, emit_rgb=GOLD)
M_CERAMIC, _ = mat("Crock", (0.86, 0.80, 0.70), rough=0.18)
M_CROCKBASE, _ = mat("CrockBase", (0.07, 0.07, 0.08), rough=0.3, metallic=0.7)
M_CABLE, _ = mat("Cable", (0.02, 0.02, 0.02), rough=0.5)
M_STEW, _ = mat("Stew", (0.42, 0.20, 0.08), rough=0.5, noise=8)
M_PASTA, _ = mat("Penne", (0.93, 0.78, 0.42), rough=0.6, noise=20)
M_CUPW, B_CUPW = glass_mat("CupWater", (0.35, 0.85, 1.0)); B_CUPW.inputs["IOR"].default_value = 1.33; B_CUPW.inputs["Emission Strength"].default_value = 0.4
M_STEAMG, FAC_STEAMG = ghost("SteamGhostD", (0.75, 0.95, 1.0))
M_STEAMF, FAC_STEAMF = ghost("SteamGhostF", (0.75, 0.95, 1.0))
M_HOT, FAC_HOT = ghost("SteamGhostG", (1.0, 0.55, 0.2))
M_CUBE, FAC_CUBE = ghost("SteamCube", (0.75, 0.95, 1.0))
M_EDGE, B_EDGE = emit_mat("CubeEdge", CYAN, 0.0)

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

# ---------- pot, water, lid, burner ----------
POT_R, POT_H, WATER_Z = 12.0, 14.0, 9.0
POT_PROF = [(0.05, 0.0), (11.6, 0.0), (12.0, 0.4), (12.0, 14.0), (12.35, 14.25), (12.2, 14.45), (11.75, 14.1), (11.7, 0.7), (0.05, 0.7)]
BASE_PROF = [(0.05, -0.6), (11.0, -0.6), (11.5, 0.05), (0.05, 0.05)]
LID_R, LID_Z0, LID_DOME, LID_TH = 12.4, 14.45, 2.2, 0.35
def lid_z(r): return LID_Z0 + LID_DOME * (1 - (min(r, LID_R) / LID_R) ** 2)
LID_PROF = [(0.05 + LID_R * k / 16, lid_z(LID_R * k / 16)) for k in range(17)] + [(LID_R * k / 16, lid_z(LID_R * k / 16) - LID_TH) for k in range(16, -1, -1)]
LID_PROF[-1] = (0.05, LID_PROF[-1][1])
def pot(name, x, half=False, water=WATER_Z):
    ang = HALF if half else 2 * math.pi
    p = revolve(name, POT_PROF, M_STEEL, ang=ang, loc=(x, 0, 0))
    b = revolve(name + "Base", BASE_PROF, M_BASE, ang=ang, loc=(x, 0, 0), sec_mat=M_BASECUT)
    w = revolve(name + "Water", [(0.05, 0.7), (11.68, 0.7), (11.68, water), (0.05, water)], M_WATER, ang=ang, loc=(x, 0, 0), sec_mat=M_WATER) if water else None
    return p, b, w
def lid(name, root, half=False, hole=None):
    """Glass dome + steel rim + knob, parented to root (root at the pot axis, z = 0). hole = (hx, hy) or None."""
    ang = HALF if half else 2 * math.pi
    g = par(revolve(name, LID_PROF, M_LID, ang=ang, seg=96, sec_mat=M_LIDCUT), root)
    if hole:
        c = full_cyl(name + "HoleCut", 0.45, hole[0], hole[1], LID_Z0 - 2, LID_Z0 + 4, None, seg=24); c.hide_render = True; c.display_type = "WIRE"
        par(c, root); boolean(g, c)
    rim = revolve(name + "Rim", [(LID_R - 0.15, LID_Z0 - 0.35), (LID_R + 0.15, LID_Z0 - 0.35), (LID_R + 0.15, LID_Z0 + 0.12), (LID_R - 0.15, LID_Z0 + 0.12)],
                  M_STEEL, ang=ang, seg=96); par(rim, root)
    kn = revolve(name + "Knob", [(0.05, lid_z(0) - 0.1), (0.9, lid_z(0) - 0.1), (0.9, lid_z(0) + 1.0), (1.8, lid_z(0) + 1.4), (1.8, lid_z(0) + 2.2),
                                 (0.05, lid_z(0) + 2.3)], M_KNOB, ang=ang, seg=48, sec_mat=M_KNOB); par(kn, root)
    return g
def burner(name, x, t_on=0.0):
    """Gas burner under the pot: cap, flame ring (one mesh, flickers), grate bars."""
    revolve(name + "Cap", [(0.05, -3.0), (4.2, -3.0), (4.2, -2.0), (3.6, -1.6), (0.05, -1.6)], M_BURNER, loc=(x, 0, 0), sec_mat=M_BURNER)
    bm = bmesh.new()
    for k in range(30):
        a = 2 * math.pi * k / 30; d = Vector((math.cos(a), math.sin(a), 0))
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.32, radius2=0.02, depth=1.7); vs = res["verts"]
        M = Matrix.Translation(Vector((0, 0, -2.0)) + d * 4.6) @ (d + Vector((0, 0, 1.6))).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Translation((0, 0, 0.85))
        bmesh.ops.transform(bm, matrix=M, verts=vs)
    fl = mesh_obj(name + "Flames", bm, M_FLAME); fl.location = (x, 0, 0)
    bake_scale(fl, lambda t: (1.0, 1.0, 0.92 + 0.10 * math.sin(2 * math.pi * 3.1 * t) + 0.05 * math.sin(2 * math.pi * 7.3 * t)))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        bm = bmesh.new(); add_bar(bm, (math.cos(a) * 3.0, math.sin(a) * 3.0, -0.95), (math.cos(a) * 15.0, math.sin(a) * 15.0, -0.95), 0.7)
        add_bar(bm, (math.cos(a) * 15.0, math.sin(a) * 15.0, -0.95), (math.cos(a) * 15.0, math.sin(a) * 15.0, -3.0), 0.7)
        g = mesh_obj(f"{name}Grate{k}", bm, M_GRATE); g.location = (x, 0, 0)
    return fl
def studio(name, x, ztab=-3.0, w=190):
    box(name + "Top", x - w / 2, x + w / 2, -w / 2, w / 2, ztab - 3, ztab, M_TABLE)
    box(name + "Back", x - 150, x + 150, 140, 144, ztab - 3, ztab + 420, M_BACK)
def quad(name, x0, x1, y0, y1, z):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]; bm.faces.new(vs)
    o = mesh_obj(name, bm, None); return o
def emitter_off(*objs):
    for o in objs:
        o.show_instancer_for_render = False; o.show_instancer_for_viewport = False
def particle_mat(pm, m_, size, vel, life, grav):
    if not pm: return
    ps = pm.particle_system.settings; ps.particle_size = size; ps.normal_factor = vel; ps.lifetime = life; ps.effector_weights.gravity = grav
    ps.instance_object.data.materials[0] = m_
EMITTERS = []

# =====================================================================
# SET A (x = 0): hero pot on the stove, glass lid with the vent hole facing the camera; a thermometer is waved off
# =====================================================================
XA = 0.0
studio("SA", XA)
pot("PotA", XA)
burner("BurnA", XA)
for sx in (-1, 1):   # side handles
    tube(f"PotAHandle{sx}", [(XA + sx * 11.9, -3.2, 11.5), (XA + sx * 14.6, -3.0, 11.8), (XA + sx * 15.2, 0, 12.0), (XA + sx * 14.6, 3.0, 11.8),
                             (XA + sx * 11.9, 3.2, 11.5)], 0.45, M_STEEL)
LIDA_ROOT = empty("LidARoot", (XA, 0, 0))
HOLE_A = (0.0, -7.0)
lid("LidA", LIDA_ROOT, hole=HOLE_A)
HOLE_A_W = (XA + HOLE_A[0], HOLE_A[1], lid_z(7.0))
HGA = torus("HoleGlowA", 0.62, 0.09, M_GOLDG, HOLE_A_W)
glowc(B_GOLDG, [(0, 0.0, GOLD), (C["hole"] - 0.05, 0.0, GOLD), (C["hole"] + 0.15, 6.0, GOLD), (C["isnt"], 6.0, GOLD), (C["isnt"] + 0.2, 6.0, RED),
                (C["its"], 6.0, RED), (C["its"] + 0.2, 6.0, CYAN), (C["without"], 6.0, CYAN), (C["regular"], 6.0, CYAN), (C["does"], 6.0, GOLD), (DUR, 6.0, GOLD)])
bake_scale(HGA, lambda t: (1 + 0.15 * math.sin(2 * math.pi * 1.5 * t),) * 3)
# steam puffing out of the hole (most of the time) — particles
SEA = obj_from("SteamEmitA", sphere_mesh("SteamEmitAMe", 0.3, 1), None, (HOLE_A_W[0], HOLE_A_W[1], HOLE_A_W[2] + 0.3)); SEA.hide_render = False
pm = fx.particles(SEA, "dust", 1, FRAMES, count=900); particle_mat(pm, M_STEAMB, 0.10, 1.6, 34, -0.03); EMITTERS.append(SEA)
# thermometer: comes down toward the hole, gets knocked aside on "isn't", falls onto the cooktop (rigid body)
bm = bmesh.new(); add_cyl(bm, 0.22, 13.0, "Z", (0, 0, -6.5), seg=12); add_cyl(bm, 1.8, 0.8, "Y", (0, 0, 0.9), seg=32)
add_cyl(bm, 0.5, 0.8, "Z", (0, 0, 0.1), seg=12)
THM = mesh_obj("Thermometer", bm, M_STEEL)
M_DIAL, B_DIAL = mat("Dial", (0.95, 0.95, 0.92), rough=0.3, emit_rgb=RED)
dial = cyl("ThermoDial", 1.55, 0.1, "Y", (0, -0.46, 0.9), M_DIAL); par(dial, THM)
T_KNOCK = C["isnt"] + 0.12
def thm_loc(t):
    a = ease((t - 0.0) / max(0.1, C["isnt"] - 0.05))
    p0 = Vector((HOLE_A_W[0] + 4, HOLE_A_W[1] - 1, HOLE_A_W[2] + 26)); p1 = Vector((HOLE_A_W[0] + 0.6, HOLE_A_W[1] - 0.6, HOLE_A_W[2] + 13.8))
    p = p0.lerp(p1, a)
    k = ease((t - T_KNOCK) / 0.30)
    return tuple(p.lerp(Vector((XA + 14, -15, 6)), k))
bake_loc(THM, thm_loc)
bake_rot(THM, lambda t: (math.radians(-12) * (1 - ease((t - T_KNOCK) / 0.3)), math.radians(14) + math.radians(60) * ease((t - T_KNOCK) / 0.3), 0.0))
glowc(B_DIAL, [(0, 0.0, RED), (C["isnt"], 0.0, RED), (C["isnt"] + 0.1, 2.0, RED), (C["its"], 0.0, RED)])
TOP_RB = box("CooktopRB", XA - 90, XA + 90, -90, 90, -8, -3.0, None); TOP_RB.hide_render = True; TOP_RB.display_type = "WIRE"
POT_RB = full_cyl("PotARB", 15.5, XA, 0, -3.0, 17.0, None, seg=24); POT_RB.hide_render = True; POT_RB.display_type = "WIRE"
T_REL = T_KNOCK + 0.31

# =====================================================================
# SET D (x = 200): half pot, SEALED lid (no hole): steam lifts the lid = the rattle; starch foam climbs the walls
# =====================================================================
XD = 200.0
studio("SD", XD)
POTD = pot("PotD", XD, half=True)
burner("BurnD", XD)
LIDD_ROOT = empty("LidDRoot", (XD, 0, 0))
LIDD = lid("LidD", LIDD_ROOT, half=True)
# lid motion: stake jitter, the rattle (push up, puff, drop; lift, drop, lift, drop), lid off for the pasta, back on
def lift(t, t0, up=0.22, hold=0.0, down=0.16, h=0.9):
    if t < t0: return 0.0
    if t < t0 + up: return h * ease((t - t0) / up)
    if t < t0 + up + hold: return h
    return h * (1 - ease((t - t0 - up - hold) / down))
def lidd_z(t):
    z = 0.0
    if C["rattles"] - 0.1 < t < C["heat"]: z += 0.30 * abs(math.sin(2 * math.pi * 6.0 * (t - C["rattles"])))
    z += lift(t, C["pushes"], up=0.55, hold=C["drops"] - C["pushes"] - 0.55, down=C["down"] - C["drops"] + 0.2, h=1.1)
    for a, b in (("lift1", "drop1"), ("lift2", "drop2")):
        z += lift(t, C[a], up=0.25, hold=max(0.0, C[b] - C[a] - 0.3), down=0.16, h=0.9)
    z += 18.0 * ease((t - (C["now"] - 0.05)) / 0.6) * (1 - ease((t - (C["starch"] - 0.25)) / 0.6))
    return z
def lidd_tilt(t):
    a = lift(t, C["pushes"], up=0.55, hold=C["drops"] - C["pushes"] - 0.55, down=C["down"] - C["drops"] + 0.2, h=1.0)
    for x_, y_ in (("lift1", "drop1"), ("lift2", "drop2")):
        a += lift(t, C[x_], up=0.25, hold=max(0.0, C[y_] - C[x_] - 0.3), down=0.16, h=0.8)
    if C["rattles"] - 0.1 < t < C["heat"]: a += 0.4 * math.sin(2 * math.pi * 6.0 * (t - C["rattles"]))
    return math.radians(-3.0) * a
bake_loc(LIDD_ROOT, lambda t: (XD, 0, lidd_z(t)))
bake_rot(LIDD_ROOT, lambda t: (0.0, lidd_tilt(t), 0.0))
glowc(B_LIDCUT, [(0, 0.8, CYAN), (C["hits"] - 0.05, 0.8, CYAN), (C["hits"] + 0.1, 4.0, CYAN), (C["lid3"] + 0.5, 0.8, CYAN), (C["pushes"], 0.8, CYAN),
                 (C["up"], 3.0, RED), (C["drops"], 0.8, CYAN)])
# steam under the sealed lid (ghost volume) + arrows pushing up
SGD = revolve("SteamGhostD", [(0.05, WATER_Z + 0.05), (11.6, WATER_Z + 0.05), (11.6, 14.0), (6.0, 15.2), (0.05, 15.9)], M_STEAMG, ang=HALF, loc=(XD, 0, 0), sec_mat=M_STEAMG)
keyval(FAC_STEAMG, [(0, 0.0), (C["without"], 0.0), (C["rattles"], 0.5), (C["heat"] - 0.1, 0.5), (C["heat"], 0.0), (C["all"], 0.0), (C["hits"], 0.6),
                    (C["nowhere"], 0.85), (C["thats"], 0.85), (C["now"], 0.3), (C["starch"], 0.3)])
bake_loc(SGD, lambda t: (XD, 0, 0.9 * lidd_z(t) if lidd_z(t) < 3 else 0))
ARD = []
for k, ax in enumerate((-6.5, 0.0, 6.5)):
    bm = bmesh.new(); add_arrow(bm, (ax, 0.0), (0, 1), 3.2, 1.6, y=0.25); o = mesh_obj(f"ArrowD{k}", bm, M_ARROW)
    bake_loc(o, lambda t, k=k: (XD, 0, WATER_Z + 0.6 + 2.6 * ease((t - C["rises"] - 0.08 * k) / 0.9)))
    windows(o, [(C["rises"], C["lift1"] - 0.1)]); ARD.append(o)
# puffs of steam out of the side when the lid lifts
PUFF = quad("PuffEmitD", XD + 11.6, XD + 12.6, 0.2, 3.0, LID_Z0 + 0.2); PUFF.hide_render = False
pm = fx.particles(PUFF, "dust", F(C["pushes"] + 0.3), F(C["rattle"] + 0.3), count=700); particle_mat(pm, M_STEAMB, 0.14, 5.0, 26, -0.02); EMITTERS.append(PUFF)
PUFF2 = quad("PuffEmitD2", XD + 11.6, XD + 12.6, 0.2, 3.0, LID_Z0 + 0.2); PUFF2.hide_render = False
pm = fx.particles(PUFF2, "dust", F(C["rattles"]), F(C["heat"] - 0.3), count=250); particle_mat(pm, M_STEAMB, 0.12, 4.0, 22, -0.02); EMITTERS.append(PUFF2)
# boiling bubbles in D (whole time it is on screen)
BUBD = quad("BubEmitD", XD - 10, XD + 10, 0.6, 8.0, 1.0); BUBD.hide_render = False
pm = fx.particles(BUBD, "dust", 1, FRAMES, count=1500); particle_mat(pm, M_BUB, 0.16, 11.0, 20, 0.0); EMITTERS.append(BUBD)
# starch foam: a dish-shaped shell that rises and climbs the walls; bubbles scattered on it (Geometry Nodes)
FOAM_PROF = [(0.05, 0.0), (11.62, 0.0), (11.62, 2.2), (8.0, 1.4), (4.0, 0.9), (0.05, 0.8)]
FOAMD = revolve("FoamD", FOAM_PROF, M_FOAM, ang=HALF, loc=(XD, 0, WATER_Z - 0.5), sec_mat=M_FOAM)
def foam_z(t):
    if t < C["heat"]:
        return WATER_Z - 0.6 + 3.0 * ease((t - C["boil"] + 0.6) / 0.9)
    return WATER_Z - 0.6 + 3.0 * ease((t - C["coats"]) / (C["rim"] - C["coats"]))
bake_loc(FOAMD, lambda t: (XD, 0, foam_z(t)))
glowc(B_FOAM, [(0, 0.0, RED), (C["over"] - 0.3, 0.0, RED), (C["over"], 1.2, RED), (C["heat"] - 0.05, 1.2, RED), (C["heat"], 0.0, RED),
               (C["rim"] - 0.3, 0.0, RED), (C["rim"], 1.2, RED), (C["little"], 1.2, RED)])
windows(FOAMD, [(C["pot2"] - 0.2, C["heat"]), (C["starch"] - 0.1, C["little"])])
BUB_INST = obj_from("FoamBubbleInst", sphere_mesh("FoamBubbleMe", 0.55, 2), M_BUB, (0, 0, -500))
fx.scatter(FOAMD, BUB_INST, density=3.0, scale_min=0.5, scale_max=1.5, seed=3)
# the stake: foam spills over the rim (collar outside the wall)
COLD = revolve("FoamCollarD", [(11.9, 0.0), (13.1, 0.3), (13.0, -4.5), (12.4, -5.0), (12.1, -0.2)], M_FOAM, ang=HALF, loc=(XD, 0, 14.4), sec_mat=M_FOAM)
bake_scale(COLD, lambda t: (1.0, 1.0, max(0.001, ease((t - C["over"] + 0.2) / 0.6))))
windows(COLD, [(C["over"] - 0.2, C["heat"])])
# pasta (rigid bodies): dropped in on "add pasta", lid off, sink to the bottom
PASTA = []
random.seed(7)
for k in range(12):
    bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=0.42, radius2=0.42, depth=2.6)
    o = mesh_obj(f"Penne{k}", bm, M_PASTA); solidify(o, 0.12)
    x0, y0 = XD + random.uniform(-5, 5), random.uniform(2.0, 6.0); z0 = 17 + random.uniform(0, 4)
    o.location = (x0, y0, z0); o.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3))
    bake_loc(o, lambda t, x0=x0, y0=y0, z0=z0: (x0, y0, z0 + 6 * (1 - ease((t - C["add"]) / 0.4))))
    windows_r(o, [(C["add"], C["little"])]); PASTA.append(o)
FLOOR_RB = box("PotDFloorRB", XD - 12, XD + 12, -12, 12, -3.0, 0.7, None); FLOOR_RB.hide_render = True; FLOOR_RB.display_type = "WIRE"
WALL_RB = [box("PotDCutRB", XD - 12, XD + 12, -2.0, 0.6, -3.0, 14.0, None)]
WALL_RB[0].hide_render = True; WALL_RB[0].display_type = "WIRE"
for k in range(12):
    a = 2 * math.pi * k / 12
    w_ = box(f"PotDWallRB{k}", -1.2, 1.2, -3.4, 3.4, 0.0, 14.0, None); w_.location = (XD + 12.6 * math.cos(a), 12.6 * math.sin(a), 0)
    w_.rotation_euler = (0, 0, a); w_.hide_render = True; w_.display_type = "WIRE"; WALL_RB.append(w_)
fx.rigid([THM] + PASTA, passive=[TOP_RB, POT_RB, FLOOR_RB] + WALL_RB, mass=0.05, friction=0.5, bounce=0.25)
try:
    rbw = scene.rigidbody_world; rbw.substeps_per_frame = 30; rbw.solver_iterations = 30
    for o in WALL_RB[1:]: o.rigid_body.collision_shape = "BOX"
except Exception as e: print("rigid world settings skipped", e)
try:
    THM.rigid_body.kinematic = True; THM.rigid_body.keyframe_insert("kinematic", frame=F(T_REL))
    THM.rigid_body.kinematic = False; THM.rigid_body.keyframe_insert("kinematic", frame=F(T_REL) + 1)
    for o in PASTA:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(C["add"] + 0.4))
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(C["add"] + 0.4) + 1)
        o.rigid_body.linear_damping = 0.6; o.rigid_body.angular_damping = 0.6     # sinking through water, not free fall
        o.rigid_body.restitution = 0.0
except Exception as e: print("kinematic keys skipped", e)
windows_r(THM, [(0, C["without"])])

# =====================================================================
# SET B (x = 400): half pot, no lid: heat at the bottom, bubbles of steam form there and rise
# =====================================================================
XB = 400.0
studio("SB", XB)
POTB = pot("PotB", XB, half=True)
FLB = burner("BurnB", XB)
glowc(B_BASECUT, [(0, 0.4, (1.0, 0.42, 0.1)), (C["heat"], 0.4, (1.0, 0.42, 0.1)), (C["up"] if False else C["bottom"], 5.0, (1.0, 0.42, 0.1)),
                  (C["one"], 5.0, (1.0, 0.42, 0.1)), (C["one"] + 0.1, 0.4, (1.0, 0.42, 0.1))])
BUBB = quad("BubEmitB", XB - 10.5, XB + 10.5, 0.4, 9.0, 0.95); BUBB.hide_render = False
pm = fx.particles(BUBB, "dust", F(C["heat"] - 0.5), FRAMES, count=1400); particle_mat(pm, M_BUB, 0.22, 10.5, 22, 0.0); EMITTERS.append(BUBB)
WISP = quad("WispEmitB", XB - 10, XB + 10, 0.4, 9.0, WATER_Z + 0.1); WISP.hide_render = False
pm = fx.particles(WISP, "dust", F(C["turns"] - 0.4), FRAMES, count=1100); particle_mat(pm, M_STEAMB, 0.14, 4.5, 45, -0.02); EMITTERS.append(WISP)
# heat arrows up through the base
ARB = []
for k, ax in enumerate((-5.0, 0.0, 5.0)):
    bm = bmesh.new(); add_arrow(bm, (ax, -2.6), (0, 1), 2.4, 1.4, y=0.25); o = mesh_obj(f"HeatArrowB{k}", bm, M_RED); o.location = (XB, 0, 0)
    windows(o, [(C["heat"], C["water"])]); ARB.append(o)
glowc(B_RED, [(0, 0.0, RED), (C["heat"] - 0.05, 0.0, RED), (C["heat"] + 0.15, 7.0, RED), (C["water"], 7.0, RED), (C["water"] + 0.2, 0.0, RED),
              (C["plug"], 0.0, RED), (C["plug"] + 0.4, 6.0, RED), (C["pcooker"], 6.0, RED), (C["pcooker"] + 0.1, 0.0, RED)])

# =====================================================================
# SET C (x = 600): one cup of water vs ~1,600 cups of steam (cube side x 11.7)
# =====================================================================
XC = 600.0
studio("SC", XC, w=400)
CUP_S = 6.2                                   # one US cup = ~237 mL = a 6.2 cm cube
CUBEW = box("CupCube", XC - CUP_S / 2, XC + CUP_S / 2, -CUP_S / 2, CUP_S / 2, -3.0, -3.0 + CUP_S, M_CUPW)
CUBES = box("SteamCube", -CUP_S / 2, CUP_S / 2, -CUP_S / 2, CUP_S / 2, 0.0, CUP_S, M_CUBE); CUBES.location = (XC, 0, -3.0)
wf = CUBES.modifiers.new("Edges", "WIREFRAME"); wf.thickness = 0.06; wf.use_replace = False; wf.material_offset = 1
CUBES.data.materials.append(M_EDGE)
K_CUBE = 1600 ** (1 / 3)
bake_scale(CUBES, lambda t: (1 + (K_CUBE - 1) * ease((t - C["becomes"]) / (C["steam4"] - C["becomes"])),) * 3)
keyval(FAC_CUBE, [(0, 0.0), (C["becomes"] - 0.05, 0.0), (C["becomes"] + 0.3, 0.35), (C["all"], 0.35)])
glowc(B_EDGE, [(0, 0.0, CYAN), (C["becomes"] - 0.05, 0.0, CYAN), (C["becomes"] + 0.3, 3.0, CYAN), (C["all"], 3.0, CYAN)])
windows(CUBES, [(C["becomes"] - 0.05, C["all"])])
# a few cup-sized cubes stacking inside the big one (reads as "cups")
GRIDC = []
for i in range(5):
    for j in range(5):
        o = box(f"CupGhost{i}{j}", -CUP_S / 2 * 0.92, CUP_S / 2 * 0.92, -CUP_S / 2 * 0.92, CUP_S / 2 * 0.92, 0, CUP_S * 0.92, M_EDGE)
        o.location = (XC - CUP_S * 2 + CUP_S * i + CUP_S * 3, -CUP_S * 2 + CUP_S * j, -3.0)
        bake_scale(o, lambda t, i=i, j=j: (max(0.001, ease((t - C["sixteen"] - 0.04 * (i + j)) / 0.3)),) * 3)
        windows(o, [(C["sixteen"] - 0.05, C["all"])]); GRIDC.append(o)
M_GRIDW = mat("CupGridWire", (0.02, 0.02, 0.02))[0]
for o in GRIDC:
    o.data.materials.clear(); o.data.materials.append(M_CUPW)

# =====================================================================
# SET F (x = 800): half pot WITH the vent hole: a steady stream of steam out; lid still. Then the plug -> boil-over (Mantaflow)
# =====================================================================
XF = 800.0
studio("SF", XF)
POTF = pot("PotF", XF, half=True)
burner("BurnF", XF)
LIDF_ROOT = empty("LidFRoot", (XF, 0, 0))
HOLE_F = (7.0, 0.0)
LIDF = lid("LidF", LIDF_ROOT, half=True, hole=HOLE_F)
HF_W = (XF + 7.0, 0.0, lid_z(7.0))
SGF = revolve("SteamGhostF", [(0.05, WATER_Z + 0.05), (11.6, WATER_Z + 0.05), (11.6, 14.0), (6.0, 15.2), (0.05, 15.9)], M_STEAMF, ang=HALF, loc=(XF, 0, 0), sec_mat=M_STEAMF)
keyval(FAC_STEAMF, [(0, 0.25), (C["plug"], 0.25), (C["hole3"] + 0.3, 0.8), (C["pcooker"], 0.8)])
BUB_F = quad("BubEmitF", XF - 10, XF + 10, 0.6, 8.0, 1.0); BUB_F.hide_render = False
pm = fx.particles(BUB_F, "dust", 1, FRAMES, count=1500); particle_mat(pm, M_BUB, 0.16, 11.0, 20, 0.0); EMITTERS.append(BUB_F)
# the steam stream: beads from the surface, converging into the hole and out above it
SPATH = Path([(XF + 1.0, 0.35, WATER_Z + 0.3), (XF + 4.0, 0.35, 12.5), (XF + 6.6, 0.35, 14.8), (HF_W[0], 0.35, HF_W[2] - 0.2), (HF_W[0] + 0.2, 0.35, HF_W[2] + 3.0),
              (HF_W[0] + 1.5, 0.35, HF_W[2] + 8.0)])
SPATH2 = Path([(XF + 9.0, 0.35, WATER_Z + 0.3), (XF + 8.4, 0.35, 12.5), (XF + 7.4, 0.35, 14.8), (HF_W[0], 0.35, HF_W[2] - 0.2), (HF_W[0] - 0.2, 0.35, HF_W[2] + 3.0),
               (HF_W[0] - 1.2, 0.35, HF_W[2] + 8.0)])
BEADS = beads("SteamBeadF", SPATH, 18, 0.22, M_STEAMB, [(0, C["plug"] + 0.5)], 9.0) + beads("SteamBeadG", SPATH2, 18, 0.22, M_STEAMB, [(0, C["plug"] + 0.5)], 8.0)
# equal pressure arrows: inside pushing up, outside pushing down (same size)
EQA = []
for k, (ax, az, d) in enumerate(((XF - 4.0, 11.0, 1), (XF - 4.0, 23.0, -1))):
    bm = bmesh.new(); add_arrow(bm, (0, 0), (0, d), 3.0, 1.6, y=0.25); o = mesh_obj(f"EqArrow{k}", bm, M_ARROW if d > 0 else M_SEC); o.location = (ax, 0, az - 1.5 * d)
    windows(o, [(C["pressure"], C["sits"])]); EQA.append(o)
# the plug drops into the hole
bm = bmesh.new(); add_cyl(bm, 0.42, 1.4, "Z", (0, 0, -0.3), seg=20); add_cyl(bm, 0.95, 0.5, "Z", (0, 0, 0.6), seg=24)
PLUG = mesh_obj("Plug", bm, M_PLUG)
bake_loc(PLUG, lambda t: (HF_W[0], 0.0, HF_W[2] + 0.1 + drop(t, C["plug"], h=9.0, d=0.45)))
windows(PLUG, [(C["plug"] - 0.05, C["pcooker"])])
glowc(B_PLUG, [(0, 0.0, RED), (C["hole3"], 0.0, RED), (C["hole3"] + 0.2, 2.0, RED), (C["pcooker"], 2.0, RED)])
# foam rises fast after the plug and spills over (fallback mesh; Mantaflow adds a real gush when baked)
FOAMF = revolve("FoamF", FOAM_PROF, M_FOAM, ang=HALF, loc=(XF, 0, WATER_Z - 0.5), sec_mat=M_FOAM)
bake_loc(FOAMF, lambda t: (XF, 0, WATER_Z - 0.6 + 3.6 * ease((t - C["hole3"]) / (C["boil2"] - C["hole3"] + 0.3))))
windows(FOAMF, [(C["hole3"], C["pcooker"])])
fx.scatter(FOAMF, BUB_INST, density=3.0, scale_min=0.5, scale_max=1.5, seed=5)
COLF = revolve("FoamCollarF", [(11.9, 0.0), (13.1, 0.3), (13.0, -4.5), (12.4, -5.0), (12.1, -0.2)], M_FOAM, ang=HALF, loc=(XF, 0, 14.4), sec_mat=M_FOAM)
bake_scale(COLF, lambda t: (1.0, 1.0, max(0.001, ease((t - C["over"] if False else t - C["boil2"] - 0.1) / 0.7))))
windows(COLF, [(C["boil2"], C["pcooker"])])
FL_DOM = box("BoilDomain", XF - 17, XF + 17, -1.0, 16, -3.0, 19.0, None)
FL_IN = obj_from("BoilInflow", sphere_mesh("BoilInMe", 2.5, 2), None, (XF - 3.0, 6.0, 12.8)); FL_IN.display_type = "WIRE"; FL_IN.hide_render = True
fx.fluid_domain(FL_DOM, FL_IN, eff=[POTF[0], LIDF], res=48, start=F(C["boil2"] - 0.3), end=F(C["boil2"] + 2.4), cache_dir=os.path.join(HERE, "cache_fluid"))
FL_DOM.data.materials.append(M_FOAM)
windows(FL_DOM, [(C["boil2"] - 0.3, C["pcooker"])] if FLUID_BAKE else [])
if not FLUID_BAKE: FL_DOM.hide_render = True

# =====================================================================
# SET G (x = 1000): pressure cooker cut in half: locked lid, gasket, steam trapped (hot), safety valve
# =====================================================================
XG = 1000.0
studio("SG", XG)
PC_PROF = [(0.05, 0.0), (11.2, 0.0), (11.6, 0.5), (11.6, 15.0), (12.6, 15.0), (12.6, 15.6), (11.05, 15.6), (11.05, 0.8), (0.05, 0.8)]
revolve("PCPot", PC_PROF, M_STEEL, ang=HALF, loc=(XG, 0, 0))
revolve("PCBase", BASE_PROF, M_BASE, ang=HALF, loc=(XG, 0, 0), sec_mat=M_BASECUT)
revolve("PCWater", [(0.05, 0.8), (11.0, 0.8), (11.0, 7.5), (0.05, 7.5)], M_WATER, ang=HALF, loc=(XG, 0, 0), sec_mat=M_WATER)
burner("BurnG", XG)
PCL_PROF = [(0.05, 16.0), (12.0, 16.0), (12.0, 14.2), (13.2, 14.2), (13.2, 15.0), (12.8, 15.0), (12.8, 16.9), (0.05, 17.6)]
revolve("PCLid", PCL_PROF, M_STEEL, ang=HALF, loc=(XG, 0, 0))
GASK = torus("PCGasket", 11.4, 0.42, M_GASKET, (XG, 0, 15.75))
for v in GASK.data.vertices:
    pass
glowc(B_GASKET, [(0, 0.0, GOLD), (C["locks"] - 0.05, 0.0, GOLD), (C["locks"] + 0.2, 3.0, GOLD), (C["traps"] + 0.4, 3.0, GOLD), (C["traps"] + 0.8, 0.0, GOLD)])
# lock tabs: slide in under the pot's flange on "locks"
TABS = []
for k, sx in enumerate((-1, 1)):
    o = box(f"PCTab{k}", -0.6, 0.6, 0.0, 3.0, 14.2, 14.8, M_STEEL)
    bake_loc(o, lambda t, sx=sx: (XG + sx * (13.4 - 0.9 * ease((t - C["locks"]) / 0.4)), 0, 0)); TABS.append(o)
glowc(B_STEEL, [(0, 0.0, GOLD), (C["locks"] - 0.05, 0.0, GOLD), (C["locks"] + 0.2, 0.0, GOLD)])
SGG = revolve("SteamGhostG", [(0.05, 7.55), (11.0, 7.55), (11.0, 15.9), (0.05, 15.9)], M_HOT, ang=HALF, loc=(XG, 0, 0), sec_mat=M_HOT)
keyval(FAC_HOT, [(0, 0.0), (C["traps"] - 0.05, 0.0), (C["traps"] + 0.5, 0.5), (C["two"], 0.8), (C["some"], 0.8)])
BUB_G = quad("BubEmitG", XG - 9.5, XG + 9.5, 0.6, 8.0, 1.0); BUB_G.hide_render = False
pm = fx.particles(BUB_G, "dust", 1, FRAMES, count=900); particle_mat(pm, M_BUB, 0.16, 8.5, 18, 0.0); EMITTERS.append(BUB_G)
# safety valve (weighted cap on a stem) on the lid at x + 5
VX = XG + 5.0
revolve("PCValveStem", [(0.05, 16.5), (0.45, 16.5), (0.45, 18.4), (0.05, 18.4)], M_STEEL, ang=HALF, loc=(VX, 0, 0))
VALVE = revolve("PCValveCap", [(0.05, 0.0), (1.1, 0.0), (1.1, 1.2), (0.6, 1.6), (0.05, 1.6)], M_KNOB, ang=HALF, loc=(VX, 0, 18.0), sec_mat=M_RED)
bake_loc(VALVE, lambda t: (VX, 0, 18.0 + 0.5 * ease((t - C["safety"]) / 0.2) + (0.12 * math.sin(2 * math.pi * 9 * t) if t > C["safety"] + 0.2 else 0.0)))
HISSG = obj_from("ValveHiss", sphere_mesh("ValveHissMe", 0.4, 1), None, (VX, 0.0, 19.0)); HISSG.hide_render = False
pm = fx.particles(HISSG, "dust", F(C["safety"] + 0.1), F(C["some"] - 0.1), count=500); particle_mat(pm, M_STEAMB, 0.12, 9.0, 18, -0.03); EMITTERS.append(HISSG)

# =====================================================================
# SET H (x = 1200): a slow cooker whose glass lid has a hole made for a probe thermometer
# =====================================================================
XH = 1200.0
studio("SH", XH)
revolve("SCHousing", [(0.05, -3.0), (13.6, -3.0), (14.4, -1.5), (14.4, 9.5), (13.4, 10.0), (0.05, 10.0)], M_CROCKBASE, loc=(XH, 0, 0))
revolve("SCCrock", [(0.05, 0.0), (12.0, 0.0), (12.8, 2.0), (12.8, 14.0), (13.3, 14.4), (12.0, 14.4), (11.4, 13.8), (11.4, 1.0), (0.05, 1.0)], M_CERAMIC, loc=(XH, 0, 0))
revolve("SCStew", [(0.05, 1.0), (11.4, 1.0), (11.4, 10.5), (0.05, 10.5)], M_STEW, loc=(XH, 0, 0))
SCL_ROOT = empty("SCLidRoot", (XH, 0, 0))
HOLE_H = (5.5, -5.5)
lid("SCLid", SCL_ROOT, hole=HOLE_H)
HH_W = (XH + HOLE_H[0], HOLE_H[1], lid_z(math.hypot(*HOLE_H)))
bm = bmesh.new(); add_cyl(bm, 0.18, 11.0, "Z", (0, 0, -4.5), seg=12); add_cyl(bm, 0.45, 2.2, "Z", (0, 0, 1.6), seg=16)
PROBE = mesh_obj("Probe", bm, M_STEEL); PROBE.location = (HH_W[0], HH_W[1], HH_W[2]); PROBE.rotation_euler = (math.radians(-8), math.radians(6), 0)
tube("ProbeCable", [(HH_W[0] + 0.2, HH_W[1] - 0.2, HH_W[2] + 2.8), (HH_W[0] + 2.0, HH_W[1] - 1.5, HH_W[2] + 5.5), (XH + 17.0, -6.0, HH_W[2] + 3.0),
                    (XH + 19.0, -6.0, 4.0), (XH + 19.0, -6.0, -2.8)], 0.22, M_CABLE)
HGH = torus("ProbeGlow", 0.75, 0.1, M_GREEN, HH_W)
glowc(B_GREEN, [(0, 0.0, GREEN), (C["thermo2"] - 0.6, 0.0, GREEN), (C["thermo2"] - 0.3, 7.0, GREEN), (C["regular"], 7.0, GREEN)])

# ================= lights + world =================
fx.hdri("interior", strength=0.8, rotation_deg=40.0, show_background=False)
fx.glare(threshold=1.0, strength=0.5, size=7)
def area(name, loc, size, energy, rgb=(1, 1, 1)):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
def aim(o, target):
    d = Vector(target) - o.location; o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
LSCALE = float(arg("--light", "1.0"))
for X, zc in ((XA, 8), (XD, 8), (XB, 5), (XC, 15), (XF, 8), (XG, 8), (XH, 8)):
    for nm, off, size, en, rgb in [("Key", (-45, -70, 60), 60, 9000, (1.0, 0.93, 0.84)), ("Rim", (55, 60, 45), 45, 6000, (0.6, 0.78, 1.0)),
                                   ("Fill", (40, -70, 10), 40, 2500, (1.0, 0.85, 0.7))]:
        o, _ = area(f"{nm}{int(X)}", (X + off[0], off[1], zc + off[2]), size, en * LSCALE, rgb); aim(o, (X, 0, zc))
    o, _ = area(f"Top{int(X)}", (X, -20, zc + 90), 90, 7000 * LSCALE, (1.0, 0.97, 0.92)); aim(o, (X, 0, zc))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 3000
HA = HOLE_A_W
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (XA + 8, -34, 34), (XA, -5, 15.0), 42),                                   # hook: the hole in the lid, the thermometer comes in
    (C["isnt"], (HA[0] + 4, -24, HA[2] + 9), (HA[0] + 1, HA[1], HA[2] + 1), 48),
    (C["its"] - 0.05, (HA[0] + 3, -21, HA[2] + 7), (HA[0], HA[1], HA[2] + 1.5), 52),
    (C["its"], (XA + 2, -54, 28), (XA + 5, -3, 8), 38, "cut"),                         # steam vent + the thermometer lying on the cooktop
    (C["without"] - 0.05, (XA + 4, -50, 26), (XA + 5, -3, 8), 40),
    (C["without"], (XD + 4, -64, 14), (XD, 0, 8.5), 38, "cut"),                      # sealed lid: rattle + boil-over
    (C["heat"] - 0.05, (XD + 2, -58, 13), (XD, 0, 9.0), 40),
    (C["heat"], (XB + 2, -50, 4), (XB, 0, 3.5), 38, "cut"),                          # heat comes up through the bottom
    (C["steam3"], (XB + 2, -58, 10), (XB, 0, 8), 38),
    (C["one"] - 0.05, (XB + 2, -62, 12), (XB, 0, 9), 38),
    (C["one"], (XC + 6, -48, 8), (XC, 0, 0.5), 40, "cut"),                           # one cup of water...
    (C["becomes"], (XC + 6, -48, 8), (XC, 0, 0.5), 40),
    (C["steam4"] + 0.2, (XC + 60, -250, 70), (XC + 3, 0, 30), 35),                   # ...1,600 cups of steam
    (C["all"] - 0.05, (XC + 62, -255, 72), (XC + 3, 0, 30), 35),
    (C["all"], (XD, -64, 16), (XD, 0, 10), 38, "cut"),                               # it rises and hits the lid
    (C["pushes"], (XD + 5, -56, 17), (XD + 3, 0, 12), 40),
    (C["lift1"], (XD + 4, -58, 16), (XD + 2, 0, 11.5), 40),
    (C["now"], (XD, -66, 18), (XD, 0, 11), 38),
    (C["starch"] - 0.05, (XD, -66, 20), (XD, 0, 11), 38),
    (C["starch"], (XD - 3, -42, 13), (XD - 1, 0, 10.5), 45, "cut"),                  # starch foam climbs
    (C["rim"] + 0.3, (XD + 8, -40, 15), (XD + 7, 0, 12.5), 46),
    (C["little"] - 0.05, (XD + 8, -40, 15), (XD + 7, 0, 12.5), 46),
    (C["little"], (XF + 9, -40, 20), (XF + 6, 0, 14.5), 45, "cut"),                  # the hole: a steady way out
    (C["keeps"], (XF + 2, -64, 15), (XF, 0, 12), 38),
    (C["plug"] - 0.05, (XF, -66, 15), (XF, 0, 12), 38),
    (C["plug"], (XF + 10, -40, 21), (XF + 7, 0, 15), 46, "cut"),                     # plug it...
    (C["boil2"] - 0.2, (XF + 4, -60, 13), (XF + 2, 0, 10), 38),                      # ...boils over
    (C["pcooker"] - 0.05, (XF + 6, -62, 12), (XF + 3, 0, 9.5), 38),
    (C["pcooker"], (XG, -70, 15), (XG, 0, 10), 38, "cut"),                           # pressure cooker
    (C["locks"], (XG + 8, -46, 18), (XG + 10, 0, 15), 44),
    (C["traps"], (XG, -70, 14), (XG, 0, 10), 38),
    (C["safety"] - 0.4, (XG + 2, -66, 15), (XG, 0, 11), 38),
    (C["safety"], (XG + 6, -56, 22), (XG + 3, 0, 16), 40),                          # safety valve hisses
    (C["some"] - 0.05, (XG + 6, -52, 22), (XG + 3, 0, 16), 42),
    (C["some"], (XH + 14, -62, 32), (XH, 0, 11), 38, "cut"),                         # slow cooker with a probe hole
    (C["thermo2"], (XH + 10, -40, 28), (XH + 5, -4, 17), 44),
    (C["regular"] - 0.05, (XH + 9, -38, 27), (XH + 5, -4, 17), 45),
    (C["regular"], (XA + 5, -50, 30), (XA, -3, 12), 38, "cut"),                      # back to the hero pot: it's for steam
    (C["does"], (XA + 3, -36, 27), (XA, -5, 14), 42),
    (C["tell"], (XA + 3, -38, 28), (XA, -5, 14), 42),
    (DUR, (XA + 6, -64, 38), (XA, 0, 10), 36),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(22.0, 0.25 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
print("Cycles device:", scene.cycles.device)
scene.cycles.samples = int(arg("--samples", "24")); scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = 0.03
scene.cycles.use_denoising = True
try: scene.cycles.denoiser = "OPTIX" if use_gpu else "OPENIMAGEDENOISE"
except Exception: pass
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 8; scene.cycles.transparent_max_bounces = 12; scene.cycles.volume_bounces = 0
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
fx.bake_rigid(1, min(FRAMES, F(C["little"]) + 5))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
def W(o, p=(0, 0, 0)): return ("obj", o, p)
AP = {
    "holeA": HOLE_A_W, "thermo": W(THM, (0, 0, 0.9)), "lidD": W(LIDD_ROOT, (11.0, 0.0, LID_Z0 + 0.4)), "steamD": (XD - 5.0, 0.3, 12.5),
    "puff": (XD + 12.6, 0.3, LID_Z0 + 1.0), "bottom": (XB - 4.0, 0.3, -0.2), "flame": (XB - 4.6, 0.0, -2.0), "bubble": (XB + 3.0, 0.3, 4.5),
    "cup": (XC, -CUP_S / 2, -3.0 + CUP_S), "foam": (XD + 3.0, 0.3, 11.6), "rimD": (XD + 12.1, 0.0, 14.3),
    "holeF": (HF_W[0], 0.0, HF_W[2] + 0.4), "plug": W(PLUG, (0, 0, 0.9)), "gasket": (XG - 11.4, 0.0, 15.75), "tab": W(TABS[1], (0, 0, 14.5)),
    "valve": W(VALVE, (0, 0, 1.0)), "probe": (HH_W[0], HH_W[1], HH_W[2] + 1.5), "lidH": (XH - 8.0, -4.0, lid_z(9.0)),
}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p_v = p_[1].matrix_world @ Vector(p_[2]) if isinstance(p_[0], str) else Vector(p_)
        p = world_to_camera_view(scene, cam, p_v)
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "thermo_in": 0.0, "knock": round(T_KNOCK, 3), "thermo_land": round(T_REL + 0.45, 3),
          "jitter": RR(C["rattles"] - 0.1, C["heat"]), "spill": round(C["over"], 3), "lift": RR(C["pushes"], C["up"] + 0.2), "puff": round(C["puffs"], 3),
          "drop": round(C["drops"], 3), "lift1": round(C["lift1"], 3), "drop1": round(C["drop1"] + 0.1, 3), "lift2": round(C["lift2"], 3),
          "drop2": round(C["drop2"] + 0.1, 3), "lid_off": round(C["now"], 3), "pasta": round(C["add"] + 0.5, 3), "lid_on": round(C["coats"], 3),
          "foam": RR(C["coats"], C["rim"]), "cube": RR(C["becomes"], C["steam4"]), "plug": round(C["plug"] + 0.45, 3), "boilover": round(C["boil2"], 3),
          "lock": round(C["locks"], 3), "valve": round(C["safety"], 3), "hiss": RR(C["safety"] + 0.1, C["some"] - 0.1), "probe": round(C["thermo2"] - 0.3, 3)}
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
