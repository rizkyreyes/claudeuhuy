# Why a pipe bursts where it is NOT frozen (3d-66): "When a water pipe freezes, it usually bursts where there's no ice at all."
# Cold outside wall cut open from the room side (drywall removed): a copper pipe from the main (riser at x -120) runs along the wall to a
# closed kitchen faucet (sink cabinet at x 80..180). A cold-air leak at x -80 freezes first -> ice grows in from the pipe wall -> plug ->
# water between plug and faucet trapped -> more ice, ~9 % more room -> pressure climbs (thousands of psi) -> the weakest spot at x +40
# (feet away) splits -> upstream side pushes back to the main (safe) -> crack sealed with ice -> thaw: plug melts, spray into the wall,
# insulation + drywall soaked -> a dripping faucet keeps the trapped section open -> cabinet door open lets warm air in.
# Illustrative, 1 unit = 1 cm (pipe exaggerated to ~6.4 cm across). Cut plane = the pipe centre y = PY (camera at -y). Generic parts, no brand,
# no text, no people, no animals.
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
CUES = [("when","When"),("pipe","pipe"),("freezes","freezes,"),("bursts","bursts"),("no","no"),("ice","ice"),("all","all."),
  ("and","And"),("leak","leak"),("hidden","hidden"),("wall","wall"),("thaws","thaws."),
  ("heres","Here's"),("pipe2","pipe"),("cold","cold"),("outside","outside"),("wall2","wall,"),("running","running"),("closed","closed"),("faucet","faucet."),
  ("on","On"),("night","night"),("twenty","twenty"),("degrees","degrees,"),("spot","spot"),("cold2","cold"),("air","air"),("leaks","leaks"),("freezes2","freezes"),
  ("first","first."),("ice2","Ice"),("grows","grows"),("wall3","wall,"),("seals","seals"),("shut","shut"),("cork","cork."),
  ("now","Now"),("water","water"),("plug","plug"),("faucet2","faucet"),("trapped","trapped."),
  ("as","As"),("turns","turns"),("ice3","ice,"),("takes","takes"),("nine","nine"),("percent","percent"),("room","room,"),("left","left"),("nowhere","nowhere"),("go","go."),
  ("so","So"),("pressure","pressure"),("climbs","climbs,"),("normal","normal"),("thousands","thousands"),("pounds","pounds"),("inch","inch."),
  ("the","The"),("plug2","plug"),("isnt","isn't"),("tears","tears"),("pipe3","pipe."),
  ("trapped2","trapped"),("finds","finds"),("weakest","weakest"),("spot2","spot,"),("feet","feet"),("away","away"),("ice4","ice,"),("splits","splits"),("open","open."),
  ("other","other"),("plug3","plug,"),("pushes","pushes"),("back","back"),("main","main,"),("safe","safe."),
  ("nothing","Nothing"),("leaks2","leaks"),("crack","crack"),("sealed","sealed"),("ice5","ice."),
  ("then","Then"),("weather","weather"),("warms","warms"),("plug4","plug"),("melts","melts,"),("full","full"),("sprays","sprays"),("wall4","wall,"),
  ("soaking","soaking"),("insulation","insulation"),("drywall","drywall."),
  ("thats","That's"),("dripping","dripping"),("helps","helps."),("even","Even"),("trickle","trickle"),("keeps","keeps"),("section","section"),("open2","open,"),
  ("way","way"),("out","out."),("opening","Opening"),("cabinet","cabinet"),("sink","sink"),("warm","warm"),("air2","air"),("pipes","pipes"),
  ("do","Do"),("drip","drip"),("faucets","faucets"),("nights","nights?"),("tell","Tell"),("comments","comments.")]
C = {}
for name, word in CUES: C[name] = TA(word)
C["end"] = DUR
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
CL = coll("Road")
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
PY, PR, WRAD, PZ = 5.75, 3.4, 2.45, 50.0       # pipe centre y (= cut plane), outer radius, water radius, height of the run
IXL = -95.0                                   # left end of the ice plug (the cold-air leak is at x -80)
BX = 40.0                                     # the weakest spot (bursts here, ~4 ft from the ice)
FX, FY = 110.0, -22.0                         # where the pipe leaves the wall into the sink cabinet / faucet base
def concrete_mat(name, rgb, scale=0.08):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 10.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(mix_rgb(nt, nz.outputs["Fac"], tuple(c * 0.8 for c in rgb), rgb), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7; b.inputs["Emission Color"].default_value = (*GOLD, 1)
    return m, b
def hard(keys):
    """(t, v) list -> keys with 1-frame hard steps where two times are given equal ("step" marker = negative dt)."""
    out = []
    for t, v in keys:
        if out and abs(t - out[-1][0]) < 1.0 / FPS: t = out[-1][0] + 1.0 / FPS
        out.append((t, v))
    return out
def step(t, a, b): return [(t - 1.0 / FPS, a), (t, b)]
def copper_mat(name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 6.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(mix_rgb(nt, nz.outputs["Fac"], (0.55, 0.24, 0.12), (0.78, 0.40, 0.22)), b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.32
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    dist = MATH(nt, "ABSOLUTE", MATH(nt, "SUBTRACT", sep.outputs["X"], -80.0))
    near = MATH(nt, "SUBTRACT", 1.0, MATH(nt, "MULTIPLY", dist, 1.0 / 30.0), clamp=True)
    fr = VALUE(nt, "Frost", [(0, 0.0)])
    b.inputs["Emission Color"].default_value = (0.70, 0.92, 1.0, 1)
    L.new(MATH(nt, "MULTIPLY", near, MATH(nt, "MULTIPLY", fr, 0.25)), b.inputs["Emission Strength"])
    L.new(MATH(nt, "ADD", 0.32, MATH(nt, "MULTIPLY", near, MATH(nt, "MULTIPLY", fr, 0.3))), b.inputs["Roughness"])
    return m, fr
def pipe_water_mat(name):
    """Water in the pipe: base cyan; upstream of the plug (x < IXL) a keyed green glow; downstream (x > XR, keyed) the trapped glow
    gold -> red (RedFac) or green (GreenFac)."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    b.inputs["Base Color"].default_value = (0.06, 0.30, 0.42, 1); b.inputs["Roughness"].default_value = 0.35
    try: b.inputs["Transmission Weight"].default_value = 0.0
    except Exception: pass
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    xr = VALUE(nt, "XR", [(0, IXL + 55.0)])
    up = MATH(nt, "LESS_THAN", sep.outputs["X"], IXL)
    tr = MATH(nt, "GREATER_THAN", sep.outputs["X"], xr)
    safe = VALUE(nt, "SafeVal", [(0, 0.0)]); trap = VALUE(nt, "TrapVal", [(0, 0.0)])
    redf = VALUE(nt, "RedFac", [(0, 0.0)]); grnf = VALUE(nt, "GreenFac", [(0, 0.0)])
    tcol = mix_rgb(nt, grnf, mix_rgb(nt, redf, GOLD, RED), GREEN)
    upf = MATH(nt, "MULTIPLY", up, safe, clamp=True); trf = MATH(nt, "MULTIPLY", tr, trap, clamp=True)
    col = mix_rgb(nt, upf, mix_rgb(nt, trf, CYAN, tcol), GREEN)
    L.new(col, b.inputs["Emission Color"])
    s = MATH(nt, "ADD", 0.10, MATH(nt, "MULTIPLY", 0.4, MATH(nt, "ADD", MATH(nt, "MULTIPLY", up, safe), MATH(nt, "MULTIPLY", tr, trap))))
    L.new(s, b.inputs["Emission Strength"])
    return m, dict(XR=xr, SafeVal=safe, TrapVal=trap, RedFac=redf, GreenFac=grnf)
def insul_mat(name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 12.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    dry = mix_rgb(nt, nz.outputs["Fac"], (0.85, 0.48, 0.52), (0.98, 0.70, 0.72))
    wet = mix_rgb(nt, nz.outputs["Fac"], (0.30, 0.16, 0.18), (0.45, 0.26, 0.28))
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    near = MATH(nt, "SUBTRACT", 1.0, MATH(nt, "MULTIPLY", MATH(nt, "ABSOLUTE", MATH(nt, "SUBTRACT", sep.outputs["X"], BX)), 1.0 / 24.0), clamp=True)
    wv = VALUE(nt, "Wet", [(0, 0.0)])
    fac = MATH(nt, "MULTIPLY", near, wv, clamp=True)
    L.new(mix_rgb(nt, fac, dry, wet), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    try: b.inputs["Subsurface Weight"].default_value = 0.0
    except Exception: pass
    b.inputs["Emission Color"].default_value = (*CYAN, 1); L.new(MATH(nt, "MULTIPLY", fac, 0.05), b.inputs["Emission Strength"])
    return m, wv
def drywall_mat(name, stain=True):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    base = mix_rgb(nt, nz.outputs["Fac"], (0.70, 0.71, 0.73), (0.80, 0.81, 0.82))
    b.inputs["Roughness"].default_value = 0.8
    if not stain:
        L.new(base, b.inputs["Base Color"]); return m, None
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    dx = MATH(nt, "SUBTRACT", sep.outputs["X"], BX); dz = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", sep.outputs["Z"], PZ - 10.0), 0.8)
    r = MATH(nt, "SQRT", MATH(nt, "ADD", MATH(nt, "MULTIPLY", dx, dx), MATH(nt, "MULTIPLY", dz, dz)))
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.06; L.new(tc.outputs["Object"], nz2.inputs["Vector"])
    rr = MATH(nt, "ADD", r, MATH(nt, "MULTIPLY", nz2.outputs["Fac"], 14.0))
    sr = VALUE(nt, "StainR", [(0, 0.0)])
    fac = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", MATH(nt, "ADD", sr, 7.0), rr), 0.12, clamp=True)
    fac = MATH(nt, "MULTIPLY", fac, MATH(nt, "GREATER_THAN", sr, 0.5))
    L.new(mix_rgb(nt, fac, base, (0.36, 0.33, 0.28)), b.inputs["Base Color"])
    L.new(MATH(nt, "SUBTRACT", 0.8, MATH(nt, "MULTIPLY", fac, 0.55)), b.inputs["Roughness"])
    return m, sr
def glass_mat(name):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (0.9, 0.95, 1.0, 1); b.inputs["Roughness"].default_value = 0.02
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.05
    return m
M_COP, FROST = copper_mat("Copper")
M_WAT, WV = pipe_water_mat("PipeWater")
M_INS, WET = insul_mat("Insulation")
M_DRYP, STAIN = drywall_mat("DrywallPanel")
M_DRY, _ = drywall_mat("Drywall", stain=False)
M_STUD, _ = concrete_mat("Stud", (0.62, 0.45, 0.26), 0.25)
M_SHEA, _ = concrete_mat("Sheathing", (0.48, 0.36, 0.22), 0.6)
M_SIDE, _ = mat("Siding", (0.55, 0.58, 0.62), rough=0.5)
M_FLOOR, _ = concrete_mat("Floor", (0.36, 0.25, 0.16), 0.05)
M_CAB, _ = mat("Cabinet", (0.86, 0.86, 0.84), rough=0.45)
M_CABIN, _ = mat("CabinetInside", (0.55, 0.50, 0.44), rough=0.7)
M_TOP, _ = concrete_mat("Counter", (0.20, 0.21, 0.23), 0.3)
M_STEEL, _ = mat("Steel", (0.80, 0.81, 0.83), rough=0.18, metallic=1.0)
M_HAND, B_HAND = mat("FaucetHandle", (0.80, 0.81, 0.83), rough=0.18, metallic=1.0, emit_rgb=GOLD)
M_GLASS = glass_mat("WindowGlass")
M_FRAME, _ = mat("WindowFrame", (0.92, 0.92, 0.90), rough=0.4)
M_SNOW, _ = mat("Snow", (0.88, 0.92, 1.0), rough=0.55)
M_PINE, _ = mat("Pine", (0.04, 0.12, 0.07), rough=0.8)
M_TRUNK, _ = mat("Trunk", (0.20, 0.13, 0.08), rough=0.8)
M_ICE, B_ICE = mat("Ice", (0.80, 0.95, 1.0), rough=0.12, emit_rgb=(0.75, 0.95, 1.0)); B_ICE.inputs["Emission Strength"].default_value = 0.6
try: B_ICE.inputs["Transmission Weight"].default_value = 0.3
except Exception: pass
M_BEAD, _ = emit_mat("WaterBead", CYAN, 2.5)
M_SAFE, _ = emit_mat("SafeBead", GREEN, 2.5)
M_AIR, _ = emit_mat("ColdAir", (0.65, 0.90, 1.0), 2.0)
M_WARM, _ = emit_mat("WarmAir", ORANGE, 3.5)
M_RED, B_RED = emit_mat("RedGlow", RED, 0.0)
M_GOLDL, B_GOLDL = emit_mat("GoldLine", GOLD, 0.0)
M_ARROW, B_ARROW = emit_mat("PressureArrow", RED, 4.0)
M_SNOWP, _ = emit_mat("SnowFlake", (0.9, 0.95, 1.0), 1.2)
M_LEAK, B_LEAK = emit_mat("LeakGlow", (0.15, 0.65, 1.0), 0.0)
M_DARK, _ = mat("SlitDark", (0.01, 0.01, 0.01), rough=0.9)

# ================= the set =================
def solid_half(name, pts, r, m_, seg=32, y_cut=0.0):
    pts = [Vector(p) for p in pts]
    bm = sweep_bm(pts, [r] * len(pts), seg, cap=True); cut_front(bm, y_cut, fill=True)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_flat()                    # smooth shading bled across the flat cut face (diagonal streak in the stills)
    except Exception: pass
    return o
def elbow_pts(corners, rad=4.0):
    """polyline with tight rounded corners (extra points near each corner before chaikin)."""
    P = [Vector(c) for c in corners]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        out += [b + (a - b).normalized() * rad, b + (c - b).normalized() * rad]
    out.append(P[-1]); return chaikin(out, 3)
# wall layers (room side at y = 0)
XW0, XW1, ZW = -260.0, 300.0, 250.0
XC0, XC1, ZC = -150.0, 80.0, 240.0              # the cut-away drywall opening
for nm, a in (("L", (XW0, XC0, 0, ZW)), ("R", (XC1, XW1, 0, ZW)), ("T", (XC0, XC1, ZC, ZW))):
    box(f"Drywall{nm}", a[0], a[1], 0, 1.3, a[2], a[3], M_DRY)
for nm, a in (("B", (0, 4)), ("T", (ZW - 4, ZW))):
    box(f"Plate{nm}", XW0, XW1, 1.3, 10.2, a[0], a[1], M_STUD)
WX0, WX1, WZ0, WZ1 = -100.0, -20.0, 120.0, 222.0  # window opening
def stud(name, x, z0, z1):
    """2x4 stud; the front part (y < pipe back) has a notch where the pipe runs through."""
    bm = bmesh.new()
    if z0 < PZ - PR - 0.5 < z1: add_box(bm, x - 2, x + 2, 1.3, 10.2, z0, PZ - PR - 0.5)
    if z0 < PZ + PR + 0.5 < z1: add_box(bm, x - 2, x + 2, 1.3, 10.2, PZ + PR + 0.5, z1)
    if not (z0 < PZ < z1): add_box(bm, x - 2, x + 2, 1.3, 10.2, z0, z1)
    else: add_box(bm, x - 2, x + 2, PY + PR + 0.4, 10.2, PZ - PR - 0.5, PZ + PR + 0.5)
    return mesh_obj(name, bm, M_STUD)
for k, x in enumerate((-140, -100, -20, 20, 60)): stud(f"Stud{k}", x, 4, ZW - 4)
stud("StudCrip0", -60, 4, WZ0 - 4); stud("StudCrip1", -60, WZ1 + 10, ZW - 4)
box("Sill", WX0, WX1, 1.3, 10.2, WZ0 - 4, WZ0, M_STUD); box("Header", WX0, WX1, 1.3, 10.2, WZ1, WZ1 + 10, M_STUD)
def wall_layer(name, y0, y1, m_):
    for nm, a in (("L", (XW0, WX0, 0, ZW)), ("R", (WX1, XW1, 0, ZW)), ("B", (WX0, WX1, 0, WZ0)), ("T", (WX0, WX1, WZ1, ZW))):
        bm = bmesh.new(); add_box(bm, a[0], a[1], y0, y1, a[2], a[3])
        if nm == "L" and False: pass
        mesh_obj(f"{name}{nm}", bm, m_)
# sheathing with a crack at the leak (x -82..-78, z 38..64)
for nm, a in (("L", (XW0, -82, 0, ZW)), ("R", (WX1, XW1, 0, ZW)), ("M", (-78, WX1, 0, WZ0)), ("Bk", (-82, -78, 0, 38)), ("Tk", (-82, -78, 64, WZ0)),
              ("T", (WX0, WX1, WZ1, ZW))):
    x0, x1, z0, z1 = a
    if nm == "L": box("SheathL", XW0, WX0, 10.2, 11.5, 0, ZW, M_SHEA); box("SheathLB", WX0, -82, 10.2, 11.5, 0, WZ0, M_SHEA); continue
    box(f"Sheath{nm}", x0, x1, 10.2, 11.5, z0, z1, M_SHEA)
LEAK = box("LeakSlit", -80.6, -79.4, 11.3, 11.6, 40, 62, M_LEAK)
glow(B_LEAK, [(0, 0.0), (C["cold2"] - 0.2, 0.0), (C["air"] + 0.1, 0.6), (C["trapped"], 0.6), (C["as"], 0.25), (C["thats"], 0.25)])
wall_layer("Siding", 11.5, 13.5, M_SIDE)
# window: frame, glass, sill outside with snow
for nm, a in (("L", (WX0, WX0 + 3, WZ0, WZ1)), ("R", (WX1 - 3, WX1, WZ0, WZ1)), ("B", (WX0, WX1, WZ0, WZ0 + 3)), ("T", (WX0, WX1, WZ1 - 3, WZ1)), ("M", (-61.5, -58.5, WZ0, WZ1))):
    box(f"WinFrame{nm}", a[0], a[1], 1.3, 13.5, a[2], a[3], M_FRAME)
box("WinGlass", WX0, WX1, 9.0, 9.4, WZ0, WZ1, M_GLASS)
box("WinStool", WX0 - 6, WX1 + 6, -5, 1.3, WZ0 - 3, WZ0, M_FRAME)
box("OutSill", WX0 - 3, WX1 + 3, 13.5, 20, WZ0 - 4, WZ0, M_FRAME); box("SillSnow", WX0 - 2, WX1 + 2, 13.6, 19.5, WZ0, WZ0 + 2.5, M_SNOW)
# room floor + outside ground
box("Floor", XW0, XW1, -500, 1.3, -4, 0, M_FLOOR)
box("Foundation", XW0, XW1, 1.3, 13.5, -60, 0, mat("FoundationC", (0.45, 0.45, 0.45), rough=0.8)[0])
GROUND = box("SnowGround", -2500, 2500, 13.5, 4000, -62, -60, M_SNOW)
bm = bmesh.new()
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=60, radius2=0, depth=260)["verts"]: v.co.z += 160
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=8, radius2=8, depth=40)["verts"]: v.co.z += 20
for f in bm.faces: f.material_index = 0 if f.calc_center_median().z > 35 else 1
PINE = mesh_obj("PineInst", bm, [M_PINE, M_TRUNK])
TREEBED = box("TreeBed", -2400, 2400, 700, 3500, -60, -59.8, M_SNOW)
fx.scatter(TREEBED, PINE, density=0.0000022, scale_min=0.7, scale_max=1.6, seed=7)
LUMPI = obj_from("SnowLumpInst", sphere_mesh("SnowLumpMesh", 6.0, 1), M_SNOW)
fx.scatter(GROUND, LUMPI, density=0.00004, scale_min=0.4, scale_max=2.0, seed=3)
# insulation (cut back around the pipe; none in the leak bay x -100..-60)
def insul(name, x0, x1, z0, z1): return rbox(name, x0, x1, 2.0, 10.2, z0, z1, 1.2, M_INS, seg=2)
BAYS = [(-138, -124), (-116, -102), (-58, -22), (-18, 18), (22, 58), (62, 80)]
INS_LOW = []
for k, (x0, x1) in enumerate(BAYS):
    INS_LOW.append(insul(f"InsLow{k}", x0, x1, 4.5, PZ - PR - 1.0))
    top = WZ0 - 5 if (x0 > -60 and x1 < -18) else ZW - 4.5
    insul(f"InsHigh{k}", x0, x1, 70.0 if x0 == 22 else PZ + PR + 1.0, top)          # burst bay: cut back to z 70 so the spray shows
# the pipe: riser from the main (x -120) up, along the wall at z PZ, to x FX; then out of the wall into the cabinet and up to the faucet
RUN = elbow_pts([(-120, 0, 2), (-120, 0, PZ), (FX, 0, PZ)], rad=5.0)
HRUN = [Vector((-120 - PR + 0.3 + (FX + 120 + PR) * k / 40, 0, PZ)) for k in range(41)]
PIPE = half_pipe("Pipe", HRUN, [PR] * len(HRUN), M_COP); PIPE.location.y = PY; solidify(PIPE, 0.9)       # straight pieces: the swept elbow twisted
VRUN = [Vector((-120, 0, 2 + (PZ - PR + 0.5 - 2) * k / 12)) for k in range(13)]
PIPEV = half_pipe("PipeRiser", VRUN, [PR] * len(VRUN), M_COP); PIPEV.location.y = PY; solidify(PIPEV, 0.9)
WATER = solid_half("Water", [(-120 - WRAD, 0, PZ), (FX, 0, PZ)], WRAD, M_WAT); WATER.location.y = PY
WATERV = solid_half("WaterRiser", [(-120, 0, 2), (-120, 0, PZ - 0.5)], WRAD, M_WAT); WATERV.location.y = PY
STUB, _ = tube("PipeStub", [(FX, PY, PZ), (FX, PY - 4, PZ), (FX, FY, PZ), (FX, FY, PZ + 4), (FX, FY, 88)], PR, M_COP, seg=20)
box("StubEscut", FX - 6, FX + 6, -0.8, 0.0, PZ - 6, PZ + 6, M_STEEL)
# ice plug (solid half, local x 0..1, scaled in x to its length) + the water core that shrinks as the ice grows in from the wall
ICE = solid_half("IcePlug", [(0, 0, 0), (1, 0, 0)], WRAD + 0.04, M_ICE, seg=32); ICE.location = (IXL, PY - 0.03, PZ)
CORE = solid_half("IceCore", [(0, 0, 0), (1, 0, 0)], WRAD - 0.02, M_WAT, seg=32); CORE.location = (IXL, PY - 0.06, PZ)
def ice_len(t):
    if t < C["heres"]: return 55.0
    if t < C["as"]: return 30.0
    if t < C["melts"]: return 30.0 + 25.0 * ease((t - C["turns"]) / (C["go"] - C["turns"]))
    if t < C["even"]: return 55.0 * (1 - 0.6 * ease((t - C["melts"]) / 1.0))
    return 30.0
def ice_rad(t):
    if C["melts"] <= t < C["even"]: return max(0.01, 1 - ease((t - C["melts"]) / 1.0))
    return 1.0
def core_s(t):
    if C["ice2"] <= t < C["as"]: return max(0.01, 1 - ease((t - C["grows"]) / (C["cork"] - C["grows"])))
    return 0.01
bake_scale(ICE, lambda t: (ice_len(t), ice_rad(t), ice_rad(t)))
bake_loc(ICE, lambda t: (IXL, PY - 0.03, PZ - 0.0))
bake_scale(CORE, lambda t: (30.0, core_s(t), core_s(t)))
windows(ICE, [(0, C["heres"]), (C["ice2"] - 0.05, C["melts"] + 1.0), (C["even"], DUR + 1)])
windows(CORE, [(C["ice2"] - 0.05, C["as"])])
glow(B_ICE, [(0, 0.6), (C["ice2"], 0.4), (C["cork"], 1.2), (C["cork"] + 0.6, 0.6), (C["plug2"], 1.2), (C["tears"] + 0.4, 0.6)])
# water glows (see pipe_water_mat)
keyval(WV["XR"], hard([(0, IXL + 55)] + step(C["heres"], IXL + 55, IXL + 30) + [(C["turns"], IXL + 30), (C["go"], IXL + 55)] +
                      [(C["melts"], IXL + 55), (C["melts"] + 1.0, IXL + 22)] + step(C["even"], IXL + 22, IXL + 30)))
keyval(WV["SafeVal"], hard([(0, 0.0), (C["other"], 0.0), (C["back"], 2.5), (C["safe"] + 0.4, 2.5), (C["nothing"], 0.0)]))
trap = [(0, 2.2)] + step(C["heres"], 2.2, 0.0) + [(C["now"], 0.0), (C["trapped"], 2.2), (C["pressure"], 2.2)]
t_ = C["pressure"]; amp = 2.5
while t_ < C["splits"]:
    trap += [(t_ + 0.18, amp + 1.5), (t_ + 0.42, amp)]; t_ += 0.55; amp = min(5.0, amp + 0.25)
trap += [(C["splits"] + 0.3, 1.2), (C["other"], 1.2), (C["back"], 0.4), (C["melts"], 0.4), (C["sprays"], 2.5), (C["drywall"], 1.0)] + step(C["thats"], 1.0, 0.0) + \
        [(C["keeps"], 0.0), (C["open2"], 2.5), (C["opening"] + 0.5, 1.0)]
keyval(WV["TrapVal"], hard(trap))
keyval(WV["RedFac"], hard([(0, 1.0)] + step(C["heres"], 1.0, 0.0) + [(C["pressure"], 0.0), (C["climbs"] + 0.3, 1.0), (C["thats"] - 0.05, 1.0)] + step(C["thats"], 1.0, 0.0)))
keyval(WV["GreenFac"], hard([(0, 0.0), (C["keeps"], 0.0), (C["open2"], 1.0)]))
keyval(FROST, hard([(0, 1.0)] + step(C["heres"], 1.0, 0.0) + [(C["leaks"], 0.0), (C["first"], 2.0), (C["trapped"], 1.2), (C["melts"], 1.0), (C["melts"] + 1.0, 0.0),
                    (C["even"], 0.0), (C["trickle"], 0.8)]))
# the weakest spot: red band (half ring behind the cut), bulge, the split + an ice sliver sealing it
def half_ring(name, x, R, r, m_, segU=40, segV=12):
    bm = bmesh.new()
    prof = [(R + r * math.cos(2 * math.pi * k / segV), r * math.sin(2 * math.pi * k / segV)) for k in range(segV)]
    rings = [[bm.verts.new((dx, rr * math.cos(2 * math.pi * i / segU), rr * math.sin(2 * math.pi * i / segU))) for rr, dx in prof] for i in range(segU)]
    for i in range(segU):
        a, b = rings[i], rings[(i + 1) % segU]
        for k in range(segV): bm.faces.new([a[k], a[(k + 1) % segV], b[(k + 1) % segV], b[k]])
    cut_front(bm, 0.0, fill=False)
    o = mesh_obj(name, bm, m_); o.location = (x, PY, PZ)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
BAND = half_ring("WeakBand", BX, PR + 0.35, 0.45, M_RED)
glow(B_RED, hard([(0, 2.0)] + step(C["heres"], 2.0, 0.0) + [(C["weakest"] - 0.1, 0.0), (C["weakest"] + 0.15, 3.0), (C["splits"] + 0.8, 3.0), (C["splits"] + 1.3, 1.0),
                 (C["thats"] - 0.05, 1.0)] + step(C["thats"], 1.0, 0.0)))
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0); cut_front(bm, 0.0, fill=False)
BULGE = mesh_obj("Bulge", bm, M_COP); solidify(BULGE, 0.06)
try: BULGE.data.shade_smooth()
except Exception: pass
def bulge(t):
    if t < C["heres"]: return 1.0
    if t < C["climbs"]: return 0.0
    if t < C["thats"]: return ease((t - C["climbs"]) / (C["splits"] - C["climbs"]))
    return 0.0
bake_loc(BULGE, lambda t: (BX, PY, PZ)); bake_scale(BULGE, lambda t: (7.0 + 3 * bulge(t), PR + 0.05 + 0.45 * bulge(t), PR + 0.05 + 0.45 * bulge(t)))
windows(BULGE, [(0, C["heres"]), (C["climbs"], C["thats"])])
SLIT = box("Slit", BX - 6, BX + 6, PY - 0.08, PY + 0.4, PZ + WRAD + 0.1, PZ + PR + 0.9, M_DARK)
SLITG = box("SlitGlow", BX - 6.5, BX + 6.5, PY + 0.4, PY + 3.0, PZ + PR + 0.15, PZ + PR + 0.55, M_RED)
for o in (SLIT, SLITG): windows(o, [(0, C["heres"]), (C["splits"], C["thats"])])
SLIVER = box("IceSliver", BX - 5.5, BX + 5.5, PY - 0.3, PY + 1.2, PZ + PR - 0.2, PZ + PR + 1.3, M_ICE)
windows(SLIVER, [(C["splits"] + 0.35, C["melts"] + 0.9)])
# pressure arrows inside the trapped section (point at the pipe wall)
ARROWS = empty("PressureArrows")
for k, x in enumerate((-30, 0, 30, 60, 90)):
    for sgn in (1, -1):
        bm = bmesh.new(); add_arrow(bm, (x, PZ), (0, sgn), 2.2, 1.6, y=PY - 0.5)
        par(mesh_obj(f"PArrow{k}{'u' if sgn > 0 else 'd'}", bm, M_ARROW), ARROWS)
def arr_s(t):
    if not (C["pressure"] <= t < C["splits"] + 0.6): return 0.01
    return max(0.01, pop(t, C["pressure"]) * (0.9 + 0.15 * math.sin(2 * math.pi * (t - C["pressure"]) / 0.55)))
bake_scale(ARROWS, lambda t: (1.0, 1.0, arr_s(t)))
bake_loc(ARROWS, lambda t: (0, 0, PZ * (1 - arr_s(t))))
windows(ARROWS, [(C["pressure"], C["splits"] + 0.6)])
glow(B_ARROW, [(0, 2.0)])
# distance bar (ice -> split, "feet away")
DIST = box("DistBar", 0, 1, PY - 0.5, PY + 0.5, PZ + 9, PZ + 9.8, M_GOLDL)
bake_scale(DIST, lambda t: (max(0.01, (BX - (IXL + 55)) * ease((t - C["feet"]) / 0.6)), 1, 1)); bake_loc(DIST, lambda t: (IXL + 55, 0, 0))
DTICK = empty("DistTicks")
for nm, x in (("A", IXL + 55), ("B", BX)): par(box(f"DistTick{nm}", x - 0.4, x + 0.4, PY - 0.5, PY + 0.5, PZ + 6.5, PZ + 12, M_GOLDL), DTICK)
for o in (DIST, DTICK): windows(o, [(C["feet"], C["other"])])
glow(B_GOLDL, [(0, 2.0)])
# sink cabinet, counter with basin, faucet
CAB = open_box("Cabinet", 80, 180, -62, 0, 0, 88, 2.0, M_CAB, open_=("front",))
box("CabInside", 82, 178, -2.2, -2.0, 2, 86, M_CABIN)
for nm, a in (("B", (80, 180, -62, -58)), ("F", (80, 180, -24, 0)), ("L", (80, 92, -58, -24)), ("R", (148, 180, -58, -24))):
    box(f"Counter{nm}", a[0], a[1], a[2] - 1.5 if nm == "B" else a[2], a[3], 88, 92, M_TOP)
open_box("Basin", 92, 148, -58, -24, 70, 89, 1.0, M_STEEL, open_=("top",))
FBASE = full_cyl("FaucetBase", 3.2, FX, FY, 92, 96, M_STEEL)
full_cyl("FaucetBody", 2.2, FX, FY, 96, 116, M_STEEL)
tube("FaucetSpout", [(FX, FY, 114), (FX, FY - 6, 117), (FX, FY - 14, 116), (FX, FY - 17, 110)], 1.4, M_STEEL, seg=16)
SPOUT = Vector((FX, FY - 17, 108.5))
HANDLE = box("FaucetHandle", FX - 1.2, FX + 1.2, FY - 1.0, FY + 9, 116, 118.2, M_HAND)
glow(B_HAND, [(0, 0.0), (C["closed"] - 0.05, 0.0), (C["closed"] + 0.15, 3.0), (C["faucet"] + 0.6, 3.0), (C["on"] + 0.3, 0.0)])
DOOR = box("CabDoor", 0, 98, -2, 0, 3, 85, M_CAB); DOOR.location = (81, -62, 0)
par(box("DoorPull", 86, 89, -4.5, -2, 50, 72, M_STEEL), DOOR)
bake_rot(DOOR, lambda t: (0, 0, -math.radians(105) * ease((t - C["opening"]) / 0.9)))
# sliding drywall panel over the opening (hidden leak), stain keyed
DRYP = box("DrywallPanel", XC0, XC1, -1.3, -0.05, 0, ZC, M_DRYP)
def dry_z(t):
    if t < C["thats"] and t >= C["drywall"] - 0.7: return 260 * (1 - ease((t - (C["drywall"] - 0.7)) / 0.6))
    return 260 * (1 - ease((t - C["and"]) / 0.6))
bake_loc(DRYP, lambda t: (0, 0, dry_z(t)))
windows(DRYP, [(C["and"], C["heres"]), (C["drywall"] - 0.7, C["thats"])])
keyval(STAIN, hard([(0, 0.0), (C["hidden"], 0.0), (C["thaws"] + 0.3, 30.0)] + step(C["heres"], 30.0, 0.0) + [(C["drywall"] - 0.1, 0.0), (C["thats"] - 0.1, 48.0)] +
                   step(C["thats"], 48.0, 0.0)))
keyval(WET, hard([(0, 0.8)] + step(C["heres"], 0.8, 0.0) + [(C["soaking"] - 0.2, 0.0), (C["insulation"] + 0.3, 1.0)] + step(C["thats"], 1.0, 0.0)))

# ---------- beads: cold air in, trapped water, upstream back to the main, spray, drip, trickle, warm air ----------
AIR = []
for k, z in enumerate((44, 51, 58)):
    AIR += beads2(f"ColdAir{k}", [(-80 + 2 * k - 2, 11.0, z), (-80, 9.0, z), (-80, 7.5, z - 1), (-81, 4.0, z + 1)], 4, 0.55, M_AIR,
                  [(C["cold2"] - 0.25, C["trapped"])], integ(lambda t: 10.0))
TRAPB = []
me = sphere_mesh("TrapBead", 0.7); me.materials.append(M_BEAD)
for i in range(14):
    o = obj_from(f"TrapBead{i}", me); x0 = -38 + i * 10.5; ph = random.uniform(0, 6.28)
    def fn(t, x0=x0, ph=ph):
        push = 5.0 * ease((t - C["turns"]) / (C["go"] - C["turns"]))
        sh = 0.0 if t < C["pressure"] else 0.6 * min(1.0, (t - C["pressure"]) / 3.0)
        return (min(FX - 4, x0 + push + sh * math.sin(31 * t + ph)), PY - 0.6, PZ + 1.2 * math.sin(1.7 * t + ph) + sh * math.cos(27 * t + ph))
    bake_loc(o, fn); windows(o, [(C["now"] - 0.1, C["splits"] + 0.3)]); TRAPB.append(o)
UPB = beads2("UpBead", [(IXL - 2, PY - 0.6, PZ), (-114, PY - 0.6, PZ), (-120, PY - 0.6, PZ - 6), (-120, PY - 0.6, 2)], 7, 0.75, M_SAFE,
             [(C["pushes"] - 0.2, C["nothing"])], integ(lambda t: 26.0 if t < C["safe"] else 10.0))
SPRAY = []
for k, (dx, dz) in enumerate(((-6, 30), (-2, 40), (3, 45), (7, 33), (0, 52), (-9, 20), (10, 24))):
    SPRAY += beads2(f"Spray{k}", [(BX + dx * 0.1, PY + 0.5, PZ + PR + 1.2), (BX + dx * 0.5, 3.0, PZ + PR + dz * 0.3), (BX + dx, 1.0, PZ + PR + dz * 0.42),
                                  (BX + dx * 1.7, -0.5, PZ + PR + dz * 0.25)], 3, 0.6, M_BEAD, [(0, C["and"] + 0.6), (C["sprays"] - 0.05, C["thats"])],
                    integ(lambda t: 160.0))
DRIP = []
me = sphere_mesh("DripMesh", 0.7); me.materials.append(M_BEAD)
for i in range(3):
    o = obj_from(f"Drip{i}", me)
    def fd(t, i=i):
        ph = ((t / 1.1) + i / 3.0) % 1.0
        return (SPOUT.x, SPOUT.y, SPOUT.z - 36.0 * ph * ph)
    bake_loc(o, fd); bake_scale(o, lambda t: (1.0, 1.0, 1.35)); windows(o, [(C["dripping"] - 0.15, DUR + 1)]); DRIP.append(o)
TRICK = beads2("Trickle", [(IXL + 31, PY - 0.6, PZ), (FX - 6, PY - 0.6, PZ), (FX, PY - 0.6, PZ), (FX, -10, PZ)], 9, 0.7, M_SAFE,
               [(C["trickle"] - 0.2, C["opening"] + 0.4)], integ(lambda t: 22.0))
WARM = []
for k, z in enumerate((30, 45, 62)):
    WARM += beads2(f"WarmAir{k}", [(70, -120, z), (95, -70, z + 2), (110, -40, z - 2), (FX + 3, -20, PZ + (z - 45) * 0.3)], 4, 0.9, M_WARM,
                   [(C["warm"] - 0.3, DUR + 1)], integ(lambda t: 34.0))

# ---------- wet insulation clumps fall in the burst bay (rigid body) ----------
random.seed(5)
CLUMPS = []
for k in range(7):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * random.uniform(3.5, 6), v.co.y * random.uniform(1.0, 1.4), v.co.z * random.uniform(2.5, 4.5)))
    o = mesh_obj(f"WetClump{k}", bm, M_INS); o.location = (random.uniform(26, 54), 0.6, random.uniform(62, 96)); CLUMPS.append(o)
for o in CLUMPS: windows_r(o, [(C["soaking"], C["drywall"] + 0.2)])
FLOORBAY = box("BayCatch", 20, 60, -2.0, 10.2, 3.0, 4.5, None); FLOORBAY.hide_render = True
fx.rigid(CLUMPS, passive=[INS_LOW[4], FLOORBAY], mass=0.1, friction=0.9, bounce=0.05)
# ---------- particles: snow outside, spray at the split ----------
EMITTERS = []
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
for v in bm.verts: v.co = Vector((v.co.x * 600, v.co.y * 300 + 320, 420))
SNOWE = mesh_obj("SnowEmitter", bm, None)
pm = fx.particles(SNOWE, "rain", 1, F(C["warms"]), count=2600)
if pm:
    particle_mat(pm, M_SNOWP, 0.9, -40.0, 260, 0.06)
    try: pm.particle_system.settings.frame_start = -200
    except Exception: pass
EMITTERS.append(SNOWE)
SPRAYE = obj_from("SprayEmitter", sphere_mesh("SprayEmMesh", 1.2, 1), None, (BX, PY + 1.0, PZ + PR + 1.0))
pm = fx.particles(SPRAYE, "rain", F(C["sprays"]), F(C["thats"]), count=700)
if pm: particle_mat(pm, M_BEAD, 0.35, 180.0, 14, 1.0)
EMITTERS.append(SPRAYE)
# Mantaflow: the spray out of the split into the stud bay (one short shot, laptop bake only)
FL_DOM = box("SprayDomain", 18, 62, PY, 12.0, PZ, PZ + 55, None); FL_DOM.display_type = "WIRE"
FL_IN = obj_from("SprayInflow", sphere_mesh("SpInMesh", 1.6), None, (BX, PY + 2.0, PZ + PR + 1.5)); FL_IN.display_type = "WIRE"
fx.fluid_domain(FL_DOM, FL_IN, eff=[PIPE], res=48, start=F(C["sprays"] - 0.1), end=F(C["sprays"] + 3.0), cache_dir=os.path.join(HERE, "cache_fluid"))
if not FLUID_BAKE:
    for o in (FL_DOM, FL_IN): o.hide_render = True
else:
    FL_IN.hide_render = True
    try:
        mw, _, _ = water_sec("SprayWater"); FL_DOM.data.materials.append(mw); windows(FL_DOM, [(C["sprays"] - 0.1, C["sprays"] + 3.0)])
    except Exception as e: print("fluid material skipped", e)
try:
    for o in CLUMPS:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(C["soaking"]))
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(C["soaking"]) + 1)
    scene.rigidbody_world.substeps_per_frame = 20
except Exception as e: print("kinematic keys skipped", e)

# ================= lights + world =================
fx.hdri("night", strength=0.5, rotation_deg=40.0, show_background=True)
fx.glare(threshold=1.3, strength=0.3, size=6)
LS = float(arg("--light", "1.0"))
_, KEYL = area("RoomKey", (-40, -260, 260), 220, 9.0e4 * LS, (1.0, 0.86, 0.70), (0, 0, 70))
area("SectionFill", (0, -160, 60), 200, 3.0e4 * LS, (0.92, 0.95, 1.0), (0, PY, 50))
area("PipeFill", (0, -60, 62), 160, 2.5e3 * LS, (1.0, 0.95, 0.9), (0, PY, PZ))
_, WINL = area("WindowCold", (-60, 60, 170), 120, 1.6e4 * LS, (0.55, 0.70, 1.0), (-60, -100, 80))
_, DAWN = area("Daybreak", (-60, 400, 300), 400, 0.0, (1.0, 0.75, 0.5), (-60, 0, 150))
light_keys(DAWN, [(0, 0.0), (C["warms"] - 0.1, 0.0), (C["warms"] + 0.8, 2.4e5 * LS), (C["thats"] - 0.05, 2.4e5 * LS), (C["thats"], 0.0)])
area("CabinetFill", (130, -150, 40), 120, 6.0e3 * LS, (1.0, 0.9, 0.8), (130, -30, 40))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 20000
PLUGC = ((-78, -78, 57), (-74, PY, 50.5), 32)
SPLITC = ((BX, -62, 61), (BX, PY, 53), 34)
WINC = ((-60, -170, 150), (-60, 30, 165), 28)
FAUC = ((150, -160, 135), (FX, -30, 98), 32)
TRAPW = ((10, -290, 85), (10, PY, 58), 30)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-165, -120, 86), (-32, PY, 52), 28),                                      # hook: ice plug left, split + spray right
    (C["and"] - 0.2, (-160, -132, 90), (-28, PY, 54), 28),
    (C["and"] + 0.3, (20, -430, 140), (15, 0, 112), 28, "cut"),                      # the drywall slides in, the stain spreads
    (C["thaws"] + 0.6, (20, -460, 145), (15, 0, 112), 28),
    (C["heres"], (-15, -380, 120), (-15, 0, 95), 28, "cut"),                        # the pipe in the cold outside wall
    (C["closed"] - 0.5, (-5, -330, 110), (-5, 0, 85), 28),
    (C["closed"], *FAUC, "cut"),                                                    # the closed faucet
    (C["on"], *WINC, "cut"),                                                        # night, ~20 F, snow outside
    (C["spot"], (-72, -95, 66), (-80, PY, 54), 30, "cut"),                          # the spot where cold air leaks in
    (C["first"] + 0.4, (-76, -80, 60), (-80, PY, 52), 32),
    (C["ice2"], (-80, -52, 52), (-80, PY, 50), 35, "cut"),                          # ice grows in from the wall -> cork
    (C["cork"] + 0.6, (-80, -58, 54), (-80, PY, 50), 35),
    (C["now"], *TRAPW, "cut"),                                                      # the trapped section, plug -> faucet
    (C["trapped"] + 0.6, (15, -270, 80), (15, PY, 56), 30),
    (C["as"], (-58, -95, 62), (-62, PY, 51), 32, "cut"),                            # more ice, ~9 % more room
    (C["go"], (-52, -100, 63), (-55, PY, 51), 32),
    (C["so"], (5, -150, 66), (5, PY, 53), 32, "cut"),                               # pressure climbs
    (C["inch"], (BX, -95, 60), (BX, PY, 53), 32),
    (C["the"], *PLUGC, "cut"),                                                      # not the ice
    (C["trapped2"], (-40, -80, 58), (-40, PY, 52), 32),
    (C["spot2"], (BX, -75, 59), (BX, PY, 53), 32),                                  # slide right to the weakest spot
    (C["feet"], (-12, -235, 85), (-12, PY, 58), 28, "cut"),                         # feet away from the ice
    (C["splits"] - 0.15, *SPLITC, "cut"),                                           # it splits
    (C["other"], (-112, -160, 48), (-105, PY, 34), 30, "cut"),                      # the other side: back to the main
    (C["safe"] + 0.3, (-112, -175, 45), (-108, PY, 30), 30),
    (C["nothing"], (BX, -50, 62), (BX, PY, 54), 35, "cut"),                         # crack sealed with ice
    (C["then"], *WINC, "cut"),                                                      # the weather warms up
    (C["plug4"] - 0.1, *PLUGC, "cut"),                                              # the plug melts
    (C["sprays"] - 0.2, (BX, -125, 80), (BX, PY, 70), 30, "cut"),                  # spray into the wall
    (C["drywall"] - 0.8, (25, -270, 110), (25, 0, 95), 28, "cut"),                 # soaked drywall
    (C["thats"], *FAUC, "cut"),                                                     # dripping faucet
    (C["even"], *TRAPW, "cut"),                                                     # trickle keeps it open
    (C["out"], (20, -250, 78), (20, PY, 56), 30),
    (C["opening"], (215, -230, 100), (118, -45, 52), 28, "cut"),                    # the cabinet door opens (camera right of the hinge)
    (C["pipes"] + 0.2, (195, -200, 92), (112, -35, 54), 28),
    (C["do"], (30, -520, 160), (15, 0, 112), 28, "cut"),                            # CTA: the kitchen wall at night
    (DUR, (30, -600, 175), (15, 0, 118), 28),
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
    if C["splits"] <= t < C["splits"] + 0.35: l0 = l0 + Vector((0, 0, 0.6 * math.sin(t * 70.0)))   # jolt on the split
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(22.0, 0.09 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in (
            "WaterBead", "SafeBead", "ColdAir", "WarmAir", "RedGlow", "GoldLine", "PressureArrow", "SnowFlake", "LeakGlow"):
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
else: fx.bake_rigid(max(1, F(C["soaking"]) - 10), FRAMES)
if FLUID_BAKE: fx.bake_fluid(FL_DOM)

# ================= export cues, events and projected anchors for the typography =================
AP = {"ice": (-68, PY, PZ), "leak": (-80, 11.0, 70), "faucet": (FX, FY, 118), "spout": tuple(SPOUT), "trapped": (20, PY, PZ + 3), "weak": (BX, PY, PZ + PR + 1),
      "main": (-120, PY, 12), "safe": (-108, PY, PZ), "insul": (BX, 2.0, 100), "drywall": (BX, -1.3, 120), "cabinet": (130, -64, 45), "window": (-60, 11.0, 175),
      "pipe": (-30, PY, PZ + PR), "plug": (IXL + 15, PY, PZ + PR)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
drips = [round(C["dripping"] + k * 1.1 - ((C["dripping"] / 1.1) % 1.0) * 1.1 + 1.1, 3) for k in range(12)]
drips = [d for d in drips if d < DUR - 0.3]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "drywall_in": [round(C["and"], 3), round(C["drywall"] - 0.7, 3)],
          "hook_spray": RR(0.0, C["and"] + 0.6), "cold_air": RR(C["cold2"] - 0.25, C["trapped"]), "ice_grow": RR(C["grows"], C["cork"]), "cork": round(C["cork"], 3),
          "ice_more": RR(C["turns"], C["go"]), "pressure": RR(C["pressure"], C["splits"]), "weak": round(C["weakest"], 3), "split": round(C["splits"], 3),
          "sliver": round(C["splits"] + 0.35, 3), "back_to_main": RR(C["pushes"] - 0.2, C["nothing"]), "snow": RR(0.0, C["warms"]), "melt": RR(C["melts"], C["melts"] + 1.0),
          "spray": RR(C["sprays"], C["thats"]), "clumps": round(C["soaking"], 3), "drips": drips, "trickle": RR(C["trickle"] - 0.2, C["opening"] + 0.4),
          "door": RR(C["opening"], C["opening"] + 0.9), "warm_air": RR(C["warm"] - 0.3, DUR)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
if "--hide" in ARGS:                            # debug: hide objects by name prefix
    for o_ in scene.objects:
        if any(o_.name.startswith(p) for p in arg("--hide").split(",")):
            o_.animation_data_clear() if False else None; o_.hide_render = True
            try:
                for fc in o_.animation_data.action.fcurves:
                    if fc.data_path == "hide_render": o_.animation_data.action.fcurves.remove(fc)
            except Exception: pass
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
