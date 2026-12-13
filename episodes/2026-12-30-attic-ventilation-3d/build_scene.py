# Why your attic has holes on purpose (3d-107 attic-ventilation-3d): "Your attic is supposed to be ice cold in winter."
# A one-storey gable house (8 m wide, 6/12 roof, 0.6 m overhangs, raised-heel rafters) cut open at y = 0 (camera at -y), snowy dusk.
# Rooms below (bathroom | kitchen | living), ceiling + loose-fill insulation, attic, soffit vents both sides, ridge slot under a ridge cap.
# Beats: soffit + ridge vents -> airflow (cyan in at the soffits, gold out at the ridge) -> the house makes water (steam) -> warm damp air
# leaks through the pipe, the light can and the hatch -> frost on the cold roof boards -> melts, drips, wet insulation, mold -> seal the gaps
# -> moving air clears the rest -> snow: warm roof melts it, ice dam at the cold overhang, water backs up under the shingles, leaks inside
# -> split: blocked left side (warm roof, dam) vs vented right side (cold roof, even snow) -> rule 1 baffle (1 inch channel) -> rule 2 gable
# vent short-circuits the ridge vent -> CTA icicles. Illustrative, 1 unit = 1 cm. Generic parts, no brand, no text, no people, no animals.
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
CUES = [("your","Your"),("attic","attic"),("ice","ice"),("cold","cold"),("winter","winter"),("holes","holes"),("roof","roof"),("way","way"),("get","Get"),
  ("wrong","wrong"),("rot","rot"),("inside","inside"),("under","Under"),("overhang","overhang"),("soffit","soffit"),("vents","vents"),("up","Up"),("peak","peak"),
  ("slot","slot"),("cut","cut"),("open","open"),("ridge","ridge"),("cap","cap"),("warm","Warm"),("air","air"),("rises","rises"),("slips","slips"),("out","out"),
  ("top","top"),("pulls","pulls"),("cold2","cold"),("outside","outside"),("air2","air"),("bottom","bottom"),("why","Why"),("that","that"),("because","Because"),
  ("house","house"),("makes","makes"),("water","water"),("showers","Showers"),("cooking","cooking"),("breathing","breathing"),("warm2","Warm"),("damp","damp"),
  ("sneaks","sneaks"),("light","light"),("fixtures","fixtures"),("pipes","pipes"),("hatch","hatch"),("it","It"),("hits","hits"),("cold3","cold"),("boards","boards"),
  ("turns","turns"),("frost","frost"),("when","When"),("frost2","frost"),("melts","melts"),("drips","drips"),("soaks","soaks"),("insulation","insulation"),
  ("grows","grows"),("mold","mold"),("wood","wood"),("sealing","Sealing"),("gaps","gaps"),("one","one"),("moving","Moving"),("carries","carries"),("rest","rest"),
  ("now","Now"),("add","add"),("snow","snow"),("a","A"),("warm3","warm"),("roof2","roof"),("melts2","melts"),("below","below"),("runs","runs"),("overhang2","overhang"),
  ("freezes","freezes"),("ridge2","ridge"),("ice2","ice"),("thats","That's"),("dam","dam"),("water2","Water"),("backs","backs"),("behind","behind"),("under2","under"),
  ("shingles","shingles"),("leaks","leaks"),("ceilings","ceilings"),("walls","walls"),("a2","A"),("cold4","cold"),("keeps","keeps"),("frozen","frozen"),("two","Two"),
  ("rules","rules"),("work","work"),("keep","Keep"),("insulation2","insulation"),("off","off"),("soffits","soffits"),("baffle","baffle"),("holds","holds"),
  ("channel","channel"),("inch","inch"),("deep","deep"),("and","And"),("dont","don't"),("mix","mix"),("exhaust","exhaust"),("vents2","vents"),("gable","gable"),
  ("vent","vent"),("ridge3","ridge"),("steal","steal"),("skip","skip"),("soffits2","soffits"),("follow","Follow"),("more","more"),("hidden","hidden"),
  ("home","home")]   # 13 Dec 2026: spoken follow line replaces the question + "Tell me in the comments."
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
def elbow_pts(corners, rad=4.0):
    P = [Vector(c) for c in corners]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        out += [b + (a - b).normalized() * rad, b + (c - b).normalized() * rad]
    out.append(P[-1]); return chaikin(out, 3)

# ================= materials (this episode) =================
def mask_x_mat(name, rgb, emit_rgb, x_min, val_name, rough=0.6, tex=None):
    """emission keyed by VALUE val_name, only where world X > x_min (e.g. the roof deck over the warm attic)."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    if tex: L.new(tex(nt), b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    msk = MATH(nt, "GREATER_THAN", sep.outputs["X"], x_min); v = VALUE(nt, val_name, [(0, 0.0)])
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); L.new(MATH(nt, "MULTIPLY", msk, v), b.inputs["Emission Strength"])
    return m, v
def shingle_tex(nt):
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); br = N.new("ShaderNodeTexBrick"); L.new(tc.outputs["Object"], br.inputs["Vector"])
    br.inputs["Scale"].default_value = 0.06; br.inputs["Mortar Size"].default_value = 0.03
    br.inputs["Color1"].default_value = (0.16, 0.15, 0.15, 1); br.inputs["Color2"].default_value = (0.22, 0.20, 0.19, 1); br.inputs["Mortar"].default_value = (0.05, 0.05, 0.05, 1)
    return br.outputs["Color"]
def stain_mat(name, base, cx, cz, val_name):
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links
    b.inputs["Roughness"].default_value = 0.8
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.05; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    dx = MATH(nt, "SUBTRACT", sep.outputs["X"], cx); dz = MATH(nt, "SUBTRACT", sep.outputs["Z"], cz)
    r = MATH(nt, "ADD", MATH(nt, "SQRT", MATH(nt, "ADD", MATH(nt, "MULTIPLY", dx, dx), MATH(nt, "MULTIPLY", dz, dz))), MATH(nt, "MULTIPLY", nz.outputs["Fac"], 18.0))
    sr = VALUE(nt, val_name, [(0, 0.0)])
    fac = MATH(nt, "MULTIPLY", MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", MATH(nt, "ADD", sr, 9.0), r), 0.1, clamp=True), MATH(nt, "GREATER_THAN", sr, 0.5))
    L.new(mix_rgb(nt, fac, base, (0.38, 0.33, 0.26)), b.inputs["Base Color"])
    return m, sr

# =====================================================================================================
# ================= attic-ventilation-3d =================
# =====================================================================================================
EXT = fx.extensions()
WHITE = (1.0, 1.0, 1.0)
VAPOR = (0.92, 0.96, 1.0)
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]
random.seed(7)
A = math.atan(0.5)                               # 6/12 pitch (26.6 deg)
O = Vector((-60.0, 0.0, 290.0))                 # left eave tip, bottom of the roof deck (raised-heel rafters)
U = Vector((math.cos(A), 0, math.sin(A))); VN = Vector((-math.sin(A), 0, math.cos(A)))
def RP(u, v, y=0.0): return O + U * u + VN * v + Vector((0, y, 0))
XR = 400.0                                       # ridge line
UL = (XR - O.x) / math.cos(A)                    # slope length eave tip -> ridge (~514)
def MX(p): p = Vector(p); return Vector((2 * XR - p.x, p.y, p.z))
def RPR(u, v, y=0.0): return MX(RP(u, v, y))
Y0, Y1 = 0.0, 1000.0                             # section roof starts at the cut plane; the front rake overhang lives with the front shell
BY = -3.0                                        # beads ride just in front of the cut plane
ROOFL = empty("RoofL"); ROOFL.location = O; ROOFL.rotation_euler = (0, -A, 0)
MIR = empty("Mirror"); MIR.location = (XR, 0, 0); MIR.scale = (-1, 1, 1)
ROOFR = empty("RoofR", parent=MIR); ROOFR.location = O - Vector((XR, 0, 0)); ROOFR.rotation_euler = (0, -A, 0)
def rl(name, u0, u1, y0, y1, v0, v1, m_, side="L"):
    o = box(name, u0, u1, y0, y1, v0, v1, m_); par(o, ROOFL if side == "L" else ROOFR); return o
def both_r(name, u0, u1, y0, y1, v0, v1, m_):
    return rl(name + "L", u0, u1, y0, y1, v0, v1, m_, "L"), rl(name + "R", u0, u1, y0, y1, v0, v1, m_, "R")
def sym_box(name, x0, x1, y0, y1, z0, z1, m_):
    return box(name + "L", x0, x1, y0, y1, z0, z1, m_), box(name + "R", 2 * XR - x1, 2 * XR - x0, y0, y1, z0, z1, m_)

# ---------- materials ----------
def deck_mat():
    m, nt, b = new_mat("RoofDeck"); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 8.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    wood = mix_rgb(nt, nz.outputs["Fac"], (0.40, 0.28, 0.15), (0.64, 0.48, 0.28))
    c1 = mix_rgb(nt, mask_nodes(nt, 0.30, [(0, 1.0)], "Frost"), wood, (0.93, 0.97, 1.0))
    c2 = mix_rgb(nt, mask_nodes(nt, 0.10, [(0, 1.0)], "Mold"), c1, (0.05, 0.07, 0.04))
    L.new(c2, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.72
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    left = MATH(nt, "LESS_THAN", sep.outputs["X"], XR); warm = VALUE(nt, "Warm", [(0, 0.0)])
    b.inputs["Emission Color"].default_value = (*ORANGE, 1); L.new(MATH(nt, "MULTIPLY", left, warm), b.inputs["Emission Strength"])
    return m, nt
M_DECK, DECK_NT = deck_mat()
FROST = DECK_NT.nodes["Frost"].outputs[0]; MOLD = DECK_NT.nodes["Mold"].outputs[0]; WARM = DECK_NT.nodes["Warm"].outputs[0]
M_SHING, _ = mat("Shingles", (0.20, 0.19, 0.18), rough=0.85, noise=0.4)
M_RAFT, _ = concrete_mat("Rafter", (0.66, 0.50, 0.30), 0.25)
M_SNOW, B_SNOW = mat("Snow", (0.90, 0.93, 1.0), rough=0.55, emit_rgb=(0.85, 0.90, 1.0)); B_SNOW.inputs["Emission Strength"].default_value = 0.18
M_GSNOW, _ = mat("GroundSnow", (0.88, 0.91, 0.98), rough=0.6)
M_ICE, B_ICE = mat("Ice", (0.30, 0.68, 0.95), rough=0.1, emit_rgb=(0.35, 0.80, 1.0)); B_ICE.inputs["Emission Strength"].default_value = 0.3
try: B_ICE.inputs["Transmission Weight"].default_value = 0.4
except Exception: pass
M_POOL, B_POOL = mat("PoolWater", (0.10, 0.40, 0.55), rough=0.05, emit_rgb=CYAN); B_POOL.inputs["Emission Strength"].default_value = 0.6
M_INS, INSW = stain_mat("AtticInsulation", (0.93, 0.70, 0.66), 150.0, 290.0, "InsWet")
M_CAV, _ = mat("WallInsulation", (0.90, 0.64, 0.62), rough=0.95)
M_DRYI, STAINW = stain_mat("WallDrywall", (0.84, 0.82, 0.78), 14.0, 235.0, "WallStain")
M_CEIL, STAINC = stain_mat("Ceiling", (0.88, 0.87, 0.84), 45.0, 256.0, "CeilStain")
M_SIDING, _ = mat("Siding", (0.42, 0.30, 0.22), rough=0.5)
M_SHEA, _ = concrete_mat("Sheathing", (0.50, 0.38, 0.23), 0.6)
M_STUD, _ = concrete_mat("Stud", (0.64, 0.47, 0.27), 0.25)
M_FLOOR, _ = concrete_mat("Floor", (0.45, 0.30, 0.17), 0.03)
M_ROOMW, _ = mat("RoomWall", (0.82, 0.78, 0.70), rough=0.6)
M_TILE = tiles("BathTile", (0.85, 0.88, 0.90), (0.80, 0.84, 0.87), 0.06)
M_GLASS, B_GLASS = mat("ShowerGlass", (0.85, 0.95, 1.0), rough=0.05, alpha=0.25)
try: M_GLASS.blend_method = "BLEND"
except Exception: pass
M_CAB, _ = mat("Cabinet", (0.30, 0.36, 0.42), rough=0.45)
M_STEEL, _ = mat("Steel", (0.72, 0.73, 0.75), rough=0.25, metallic=1.0)
M_BLACK, _ = mat("Black", (0.03, 0.03, 0.03), rough=0.4)
M_SOFA, _ = mat("Sofa", (0.28, 0.38, 0.30), rough=0.8)
M_PINE, _ = mat("Pine", (0.05, 0.16, 0.08), rough=0.8)
M_TRUNK, _ = mat("Trunk", (0.22, 0.14, 0.08), rough=0.8)
M_PVC, _ = mat("VentPipe", (0.85, 0.85, 0.83), rough=0.4)
M_GAP, B_GAP = mat("Gap", (0.02, 0.02, 0.02), rough=0.9, emit_rgb=RED)
M_SOFL, B_SOFL = mat("SoffitL", (0.80, 0.80, 0.78), rough=0.5, emit_rgb=CYAN, noise=2.0)
M_SOFR, B_SOFR = mat("SoffitR", (0.80, 0.80, 0.78), rough=0.5, emit_rgb=CYAN, noise=2.0)
M_SLOT, B_SLOT = emit_mat("RidgeSlotGlow", GOLD, 0.0)
M_SEALG, B_SEALG = emit_mat("SealGlow", GOLD, 0.0)
M_LUMP, B_LUMP = mat("BlockingInsulation", (0.93, 0.66, 0.62), rough=0.95, emit_rgb=RED)
M_BAFF, B_BAFF = mat("Baffle", (0.95, 0.80, 0.40), rough=0.4, emit_rgb=GOLD); B_BAFF.inputs["Emission Strength"].default_value = 0.6
M_GVENT, B_GVENT = mat("GableVent", (0.75, 0.75, 0.72), rough=0.4, emit_rgb=GOLD)
M_INCH, _ = emit_mat("InchBar", CYAN, 4.0)
M_COLD, _ = emit_mat("ColdAirBead", CYAN, 3.0)
M_HOT, _ = emit_mat("WarmAirBead", GOLD, 3.0)
M_VAP, _ = emit_mat("VaporBead", VAPOR, 1.6)
M_STEAM, _ = emit_mat("SteamPuff", VAPOR, 0.7)
M_DROP, _ = emit_mat("MeltBead", CYAN, 2.5)
M_SNOWP, _ = emit_mat("SnowFlake", (0.9, 0.95, 1.0), 1.0)
M_LAMP, _ = emit_mat("Lamp", (1.0, 0.8, 0.5), 6.0)
M_WIN, _ = emit_mat("WindowGlow", (1.0, 0.72, 0.40), 3.0)
M_CANL, B_CANL = emit_mat("CanLightLens", (1.0, 0.85, 0.6), 4.0)

# ---------- roof: rafters, deck (ridge slot), shingles, fascia, soffits, ridge cap ----------
SLOT = 5.0
for y in range(4, 1000, 60):
    both_r(f"Rafter{y}", 0, UL - SLOT, y, y + 4, -14, 0, M_RAFT)
DECKL, DECKR = both_r("Deck", 0, UL - SLOT, Y0, Y1, 0, 2, M_DECK)
both_r("ShingleLayer", 0, UL - SLOT, Y0, Y1, 2, 4.5, M_SHING)
sym_box("Fascia", -62.5, -60, Y0, Y1, 266, 296, M_RAFT)
SOFL = box("SoffitL", -60, 0, Y0, Y1, 268, 271, M_SOFL); SOFR = box("SoffitR", 800, 860, Y0, Y1, 268, 271, M_SOFR)
RZ = RP(UL, 0).z                                 # ridge, bottom of the deck (~520)
SLOTG = box("RidgeSlotGlow", 396, 404, Y0, Y1, RZ - 4, RZ + 2, M_SLOT)
FILL = box("RidgeFiller", 395, 405, Y0, Y1, RZ - 1, RZ + 4.5, M_DECK)
windows(FILL, [(cue("up") - 0.05, cue("cut"))])
CAP = empty("RidgeCapDrop")
par(prism("RidgeCap", [(362, RZ - 13), (400, RZ + 11), (438, RZ - 13), (438, RZ - 16.5), (400, RZ + 7.5), (362, RZ - 16.5)], Y0, Y1, M_SHING), CAP)
bake_loc(CAP, lambda t: (0, 0, drop(t, cue("cap") - 0.35, 70.0, 0.4) if cue("up") - 0.1 < t < cue("cap") + 0.8 else 0.0))
windows(CAP, [(0, cue("up") - 0.05), (cue("cap") - 0.35, DUR + 1)])
# ---------- walls (outside at x < 0 and x > 800), ceiling, insulation ----------
sym_box("WallSiding", -2, 0, 0, 1000, 0, 270, M_SIDING); sym_box("WallSheath", 0, 2, 0, 1000, 0, 270, M_SHEA)
sym_box("WallCavity", 3, 12, 6, 1000, 0, 262, M_CAV); sym_box("WallStud", 2, 13, 40, 44, 0, 262, M_STUD)
box("WallDrywallL", 13, 15, 0, 1000, 0, 256, M_DRYI); box("WallDrywallR", 785, 787, 0, 1000, 0, 256, M_ROOMW)
sym_box("TopPlate", 0, 15, 0, 1000, 262, 270, M_STUD)
GAPX = {"pipe": (134.0, 146.0), "light": (408.0, 432.0), "hatch": (618.0, 692.0)}
xs = [15.0] + [x for g in GAPX.values() for x in g] + [785.0]
bm = bmesh.new()
for x0, x1 in zip(xs[0::2], xs[1::2]): add_box(bm, x0, x1, 0, 1000, 256, 260)
mesh_obj("Ceiling", bm, M_CEIL)
bm = bmesh.new()
for x0, x1 in zip(xs[0::2], xs[1::2]): add_box(bm, x0, x1, 0, 1000, 260, 270)
mesh_obj("Joists", bm, M_STUD)
bm = bmesh.new()
for x0, x1 in zip(xs[0::2], xs[1::2]): add_box(bm, x0 + 1, x1 - 1, 0, 1000, 270, 300)
INS = mesh_obj("AtticInsulation", bm, M_INS)
GAPS = {k: box(f"Gap_{k}", x0, x1, 0.3, 120, 256, 300, M_GAP) for k, (x0, x1) in GAPX.items()}
SEALS = [box(f"Seal_{k}", x0 - 6, x1 + 6, -0.6, 140, 298, 303, M_SEALG) for k, (x0, x1) in GAPX.items()]
for o in SEALS: windows(o, [(cue("sealing"), cue("now")), (cue("two"), DUR + 1)])
glow(B_SEALG, [(0, 0.0), (cue("sealing"), 0.0), (cue("sealing") + 0.2, 3.0), (cue("one") + 0.6, 3.0), (cue("moving") + 0.6, 0.8)])
# the leak paths: plumbing vent pipe (through the roof), recessed light can, attic hatch
PIPE = half_cyl("VentPipe", 5.0, 140, 0.0, 0.0, 120, RP((140 - O.x) / math.cos(A), 30).z, M_PVC)
full_cyl("CanLight", 11, 420, 40, 258, 284, M_STEEL); full_cyl("CanLens", 9, 420, 40, 255.5, 257, M_CANL)
box("HatchPanel", 624, 686, 20, 90, 252, 256, M_ROOMW)
glowc(B_GAP, [(0, 0.0, RED), (cue("light") - 0.05, 0.0, RED), (cue("light") + 0.15, 4.0, RED), (cue("hatch") + 0.6, 4.0, RED), (cue("sealing") + 0.3, 0.0, RED)])
# ---------- rooms: bathroom | kitchen | living ----------
box("RoomFloor", 15, 785, 0, 1000, -6, 2, M_FLOOR)
box("RoomBack", 15, 785, 990, 1000, 0, 256, M_ROOMW)
box("Partition1", 262, 270, 160, 1000, 0, 256, M_ROOMW); box("Partition2", 532, 540, 160, 1000, 0, 256, M_ROOMW)
box("ShowerTray", 30, 140, 300, 420, 2, 14, M_TILE); box("ShowerWall", 15, 140, 418, 426, 2, 220, M_TILE)
box("ShowerGlass", 138, 140, 300, 420, 14, 205, M_GLASS)
full_cyl("ShowerArm", 1.5, 85, 420, 190, 200, M_STEEL); full_cyl("ShowerHead", 7, 85, 400, 186, 192, M_STEEL)
box("Vanity", 170, 250, 700, 780, 2, 85, M_CAB); box("Mirror", 180, 240, 984, 990, 120, 190, M_STEEL)
box("Counter", 280, 520, 840, 990, 2, 92, M_CAB); box("Stove", 300, 380, 300, 380, 2, 90, M_STEEL)
box("Cooktop", 300, 380, 300, 380, 90, 92, M_BLACK); full_cyl("Pot", 14, 340, 340, 92, 120, M_STEEL)
rbox("Sofa", 580, 770, 450, 560, 2, 82, 12, M_SOFA, seg=2)
full_cyl("LampPole", 2, 560, 700, 2, 150, M_STEEL); full_cyl("LampShade", 16, 560, 700, 150, 175, M_LAMP)
# ---------- gable walls: back (inside the attic), front shell for the exterior shots ----------
prism("BackGable", [(0, 270), (800, 270), (XR, RZ - 6)], 1000, 1015, M_SHEA)
GVENT = empty("GableVentGrp")
par(box("GableVentFrame", 368, 432, 990, 996, 410, 462, M_GVENT), GVENT)
for k in range(5): par(box(f"GableLouver{k}", 372, 428, 986, 991, 414 + 10 * k, 418 + 10 * k, M_GVENT), GVENT)
windows(GVENT, [(cue("gable") - 0.05, cue("follow"))])
glow(B_GVENT, [(0, 0.0), (cue("gable"), 0.0), (cue("gable") + 0.2, 3.0), (cue("steal") + 0.8, 1.5)])
FRONT = empty("FrontShell")
par(prism("FrontGable", [(-2, 0), (802, 0), (802, 270), (860, 270), (XR, RZ + 4), (-60, 270), (-2, 270)], -16, 0, M_SIDING), FRONT)
par(box("FrontWindow", 330, 470, -18, -15, 110, 210, M_WIN), FRONT); par(box("FrontDoorWin", 120, 200, -18, -15, 2, 205, M_WIN), FRONT)
RAKE = []
for s in ("L", "R"):
    RAKE += [rl(f"RakeDeck{s}", 0, UL - SLOT, -40, 0, 0, 2, M_DECK, s), rl(f"RakeShingle{s}", 0, UL - SLOT, -40, 0, 2, 4.5, M_SHING, s),
             rl(f"RakeSnow{s}", 0, UL - SLOT, -40, 0, 0, 1, M_SNOW, s)]
    bake_loc(RAKE[-1], lambda t: (0, 0, 4.5)); bake_scale(RAKE[-1], lambda t: (1, 1, 12.0 if t < cue("now") else 26.0))
RAKE.append(box("RakeCap", 362, 438, -40, 0, RZ - 13, RZ + 11, M_SHING))
for o in RAKE: windows(o, [(0, cue("winter") + 0.25), (cue("follow"), DUR + 1)])
bake_loc(FRONT, lambda t: (0, -650.0 * ease((t - cue("winter")) / 0.9) if t < cue("follow") else 0.0, 0))
windows(FRONT, [(0, cue("winter") + 0.95), (cue("follow"), DUR + 1)])
# ---------- outside: snowy ground, pines, falling snow, dusk sky ----------
box("GroundSnowW", -4000, -2, -4000, 6000, -2, 6, M_GSNOW); box("GroundSnowE", 802, 5000, -4000, 6000, -2, 6, M_GSNOW)
box("GroundSnowS", -2, 802, -4000, -16, -2, 6, M_GSNOW); box("GroundSnowN", -2, 802, 1015, 6000, -2, 6, M_GSNOW)
box("Earth", -4000, 5000, 0, 6000, -600, -2, concrete_mat("Earth", (0.20, 0.14, 0.09), 0.01)[0])
box("Foundation", -2, 802, 0, 1000, -120, -6, concrete_mat("FoundationC", (0.5, 0.5, 0.5), 0.05)[0])
bm = bmesh.new()
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=120, radius2=0, depth=520)["verts"]: v.co.z += 310
for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=15, radius2=15, depth=60)["verts"]: v.co.z += 30
for f in bm.faces: f.material_index = 0 if f.calc_center_median().z > 55 else 1
PINE = mesh_obj("PineInst", bm, [M_PINE, M_TRUNK])
TREEBED = box("TreeBed", -4000, 5000, 1600, 6000, 6, 6.2, M_GSNOW)
fx.scatter(TREEBED, PINE, density=0.0000012, scale_min=0.7, scale_max=1.5, seed=6)
TB2 = box("TreeBedW", -4000, -1600, 200, 1600, 6, 6.2, M_GSNOW)
fx.scatter(TB2, PINE, density=0.0000008, scale_min=0.6, scale_max=1.3, seed=9)
LUMPI = obj_from("SnowLumpInst", sphere_mesh("SnowLumpMesh", 12.0, 1), M_GSNOW)
fx.scatter(bpy.data.objects["GroundSnowS"], LUMPI, density=0.000004, scale_min=0.4, scale_max=1.6, seed=2)

# ---------- snow on the roof ----------
NSEG, SEGL = 16, (UL - SLOT) / 16
U_WALL = (15.0 - O.x) / math.cos(A)
def snow_base(t): return 12.0 + 14.0 * ease((t - cue("snow") + 0.2) / 0.9)
def segL_h(k, t):
    h = snow_base(t); uc = (k + 0.5) * SEGL
    if uc > U_WALL + 10 and cue("melts2") - 0.3 < t < cue("two"):
        h -= 17.0 * ease((t - cue("melts2") + 0.3) / (cue("overhang2") + 1.0 - cue("melts2")))
    return max(1.0, h)
for k in range(NSEG):
    o = rl(f"RoofSnowL{k}", 0, SEGL + 0.4, Y0, Y1, 0, 1, M_SNOW)
    bake_loc(o, lambda t, k=k: (k * SEGL, 0, 4.5)); bake_scale(o, lambda t, k=k: (1, 1, segL_h(k, t)))
SNOWR = rl("RoofSnowR", 0, UL - SLOT, Y0, Y1, 0, 1, M_SNOW, "R")
bake_loc(SNOWR, lambda t: (0, 0, 4.5)); bake_scale(SNOWR, lambda t: (1, 1, snow_base(t)))
# ---------- ice dam at the left eave, pond behind it, icicles ----------
def dam_g(t):
    if cue("freezes") - 0.05 < t < cue("two"):
        return 0.01 + 0.99 * ease((t - cue("freezes")) / (cue("ice2") + 0.3 - cue("freezes")))
    return 1.0 if t >= cue("follow") else 0.01
DAM = rl("IceDam", 2, 80, Y0, Y1, 0, 1, M_ICE)
bm = bmesh.new(); prof = [(2, 0), (80, 0), (80, 24), (50, 36), (16, 30), (2, 18)]
a_ = [bm.verts.new((u, Y0, v)) for u, v in prof]; b_ = [bm.verts.new((u, Y1, v)) for u, v in prof]
bm.faces.new(a_); bm.faces.new(list(reversed(b_)))
for i in range(len(prof)): j = (i + 1) % len(prof); bm.faces.new([a_[i], a_[j], b_[j], b_[i]])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(DAM.data); bm.free()
bake_loc(DAM, lambda t: (0, 0, 4.5 + 0.0)); bake_scale(DAM, lambda t: (1, 1, max(0.01, dam_g(t))))
windows(DAM, [(cue("freezes") - 0.05, cue("two")), (cue("follow"), DUR + 1)])
POOL = rl("PoolWater", 80, 190, Y0, Y1, 0, 1, M_POOL)
bake_loc(POOL, lambda t: (0, 0, 4.5)); bake_scale(POOL, lambda t: (1, 1, max(0.01, 18.0 * ease((t - cue("water2")) / (cue("behind") + 0.3 - cue("water2"))))))
windows(POOL, [(cue("water2") - 0.05, cue("two"))])
ICICLES = []
for k, y in enumerate(range(-30, 960, 70)):
    L0 = random.uniform(18, 46)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=3.2, radius2=0.2, depth=1.0)
    for v in bm.verts: v.co.z -= 0.5
    o = mesh_obj(f"Icicle{k}", bm, M_ICE); o.location = (-61.5, y + random.uniform(-15, 15), 268); ICICLES.append(o)
    bake_scale(o, lambda t, L0=L0: (1, 1, max(0.01, L0 * (1.0 if t >= cue("follow") else ease((t - cue("freezes")) / (cue("dam") - cue("freezes")))))))
    windows(o, [(cue("freezes"), cue("two")), (cue("follow"), DUR + 1)])
# ice chunks break off the dam and fall (rigid body)
CHUNKS = []
for k in range(6):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * random.uniform(5, 9), v.co.y * random.uniform(4, 8), v.co.z * random.uniform(4, 7)))
    o = mesh_obj(f"IceChunk{k}", bm, M_ICE); o.location = RP(random.uniform(8, 30), random.uniform(10, 26), random.uniform(-30, 60)); CHUNKS.append(o)
for o in CHUNKS: windows_r(o, [(cue("behind"), cue("two"))])
fx.rigid(CHUNKS, passive=[bpy.data.objects["GroundSnowW"]], mass=0.5, friction=0.8, bounce=0.15)
try:
    for o in CHUNKS:
        o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert("kinematic", frame=F(cue("behind")))
        o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert("kinematic", frame=F(cue("behind")) + 1)
    scene.rigidbody_world.substeps_per_frame = 10
except Exception as e: print("kinematic keys skipped", e)
# ---------- rule 1: insulation blocking the soffit, the baffle, the 1-inch channel ----------
LUMP = prism("BlockingInsulation", [(-58, 271), (60, 271), (60, 338), (15, 330), (-20, 305), (-58, 288)], -0.5, 1000, M_LUMP)
windows(LUMP, [(cue("a2") - 0.05, cue("baffle") + 0.45)])
glow(B_LUMP, [(0, 0.0), (cue("a2"), 0.0), (cue("a2") + 0.3, 1.5), (cue("two"), 0.4), (cue("keep") - 0.01, 0.4), (cue("keep") + 0.2, 3.0), (cue("soffits") + 0.6, 3.0), (cue("baffle") + 0.4, 0.0)])
BAFF = rl("BaffleL", 30, 170, -0.5, 1000, -4.5, -3.5, M_BAFF)
bake_loc(BAFF, lambda t: (160.0 * (1 - ease((t - cue("baffle")) / 0.55)), 0, 0))
windows(BAFF, [(cue("baffle") - 0.05, DUR + 1)])
INCH = rl("InchBar", 110, 112, -0.6, 2, -3.5, -0.0, M_INCH)
windows(INCH, [(cue("inch") - 0.1, cue("and"))])
# ---------- moisture: steam in the rooms, vapour through the gaps, frost, drips, mold ----------
def puffs(name, origin, n, wins, rise=70.0, period=1.8, r=3.5, spread=14.0, m_=M_STEAM):
    me = sphere_mesh(name, r, 1); me.materials.append(m_); out = []
    for i in range(n):
        o = obj_from(f"{name}{i}", me); ph = i / n; dx = random.uniform(-spread, spread)
        bake_loc(o, lambda t, ph=ph, dx=dx: (origin[0] + dx * (0.4 + ((t / period + ph) % 1.0)), origin[1], origin[2] + rise * ((t / period + ph) % 1.0)))
        bake_scale(o, lambda t, ph=ph: ((0.4 + 1.8 * ((t / period + ph) % 1.0)),) * 3)
        windows(o, wins); out.append(o)
    return out
puffs("ShowerSteam", (85, 300, 150), 10, [(cue("showers") - 0.1, cue("it"))], rise=90)
puffs("PotSteam", (340, 300, 122), 8, [(cue("cooking") - 0.1, cue("it"))], rise=80)
puffs("RoomPuff", (660, 300, 110), 6, [(cue("breathing") - 0.1, cue("it"))], rise=60, period=2.4, r=2.5)
VAPW = [(cue("warm2") - 0.1, cue("gaps"))]
VPATHS = {"pipe": [(100, BY, 160), (140, BY, 230), (140, BY, 300), (150, BY, 340), tuple(RP((150 - O.x) / math.cos(A), -3, BY))],
          "light": [(420, BY, 200), (420, BY, 258), (420, BY, 300), (410, BY, 420), (402, BY, RZ - 10)],
          "hatch": [(655, BY, 180), (655, BY, 258), (655, BY, 300), (640, BY, 340), tuple(RPR((2 * XR - 640 - O.x) / math.cos(A), -3, BY))]}
VAPB = []
for k, pts in VPATHS.items(): VAPB += beads2(f"Vapor_{k}", pts, 5, 2.4, M_VAP, VAPW, integ(lambda t: 55.0))
keyval(FROST, hard([(0, 1.0), (cue("turns") - 0.1, 1.0), (cue("frost") + 0.5, 0.42), (cue("melts") - 0.1, 0.42), (cue("drips") + 0.4, 1.0)]))
keyval(MOLD, hard([(0, 1.0), (cue("rot") - 0.1, 1.0), (cue("inside") + 0.4, 0.58)] + step(cue("under"), 0.58, 1.0) +
                  [(cue("grows") - 0.1, 1.0), (cue("wood") + 0.3, 0.58)] + step(cue("now"), 0.58, 1.0)))
DRIPB = beads2("AtticDrip", [tuple(RP(190, -3, BY)), (O.x + 190 * math.cos(A) - 2, BY, 302)], 4, 1.8, M_DROP, [(cue("drips") - 0.05, cue("sealing"))], integ(lambda t: 85.0), smooth=False)
DRIPB += beads2("AtticDrip2", [tuple(RP(260, -3, BY)), (O.x + 260 * math.cos(A) - 2, BY, 302)], 4, 1.8, M_DROP, [(cue("drips") + 0.2, cue("sealing"))], integ(lambda t: 95.0), smooth=False)
keyval(INSW, hard([(0, 0.0), (cue("soaks") - 0.1, 0.0), (cue("insulation") + 0.6, 45.0)] + step(cue("now"), 45.0, 0.0)))
# ---------- airflow: cold in at the soffits, warm out at the ridge ----------
def flow_pts(side):
    f = (lambda p: Vector(p)) if side == "L" else MX
    cold = [f((-30, BY, 262)), f((-30, BY, 276)), f((-8, BY, 292)), f((12, BY, 312)), f(RP(110, -6, BY)), f(RP(260, -6, BY))]
    hot = [f(RP(260, -6, BY)), f(RP(UL - 30, -6, BY)), f((XR - 2, BY, RZ - 3)), f((XR + 2, BY, RZ + 9)), f((XR + 40, BY, RZ - 6)), f((XR + 70, BY, RZ - 18))]
    if side == "R": hot[-2], hot[-1] = MX((XR + 40, BY, RZ - 6)), MX((XR + 70, BY, RZ - 18))
    return cold, hot
FLOW = {"L": [(cue("holes"), cue("get")), (cue("warm"), cue("why")), (cue("moving"), cue("now")), (cue("baffle") + 0.55, cue("and")), (cue("and"), cue("steal"))],
        "R": [(cue("holes"), cue("get")), (cue("warm"), cue("why")), (cue("moving"), cue("now")), (cue("a2"), cue("two")), (cue("and"), cue("steal"))]}
FLOWD = integ(lambda t: 95.0)
for s in ("L", "R"):
    cold, hot = flow_pts(s)
    beads2(f"ColdAir{s}", cold, 7, 2.6, M_COLD, FLOW[s], FLOWD)
    hw = [w for w in FLOW[s] if w[0] != cue("baffle") + 0.55]
    beads2(f"HotAir{s}", hot, 7, 2.6, M_HOT, hw, FLOWD)
GABLEB = beads2("GableAir", [(XR, 985, 436), (XR, 700, 470), (XR, 300, 505), (XR, 60, RZ - 4), (XR, 10, RZ + 9)], 9, 3.0, M_HOT, [(cue("gable") + 0.3, cue("follow"))], integ(lambda t: 260.0))
glowc(B_SOFL, [(0, 0.0, CYAN), (cue("holes") - 0.05, 0.0, CYAN), (cue("holes") + 0.15, 3.0, CYAN), (cue("roof") + 0.5, 0.6, CYAN), (cue("soffit") - 0.01, 0.6, CYAN),
               (cue("soffit") + 0.2, 3.5, CYAN), (cue("up"), 0.6, CYAN), (cue("a2") - 0.01, 0.6, CYAN), (cue("a2") + 0.2, 3.0, RED), (cue("two"), 0.3, RED), (cue("baffle") + 0.5, 0.3, RED),
               (cue("baffle") + 0.7, 1.5, CYAN), (cue("skip") - 0.01, 1.5, CYAN), (cue("skip") + 0.15, 3.5, RED), (cue("follow"), 0.0, RED)])
glowc(B_SOFR, [(0, 0.0, CYAN), (cue("holes") - 0.05, 0.0, CYAN), (cue("holes") + 0.15, 3.0, CYAN), (cue("roof") + 0.5, 0.6, CYAN), (cue("soffit") - 0.01, 0.6, CYAN),
               (cue("soffit") + 0.2, 3.5, CYAN), (cue("up"), 0.6, CYAN), (cue("a2") - 0.01, 0.6, CYAN), (cue("a2") + 0.2, 2.5, CYAN), (cue("two"), 0.6, CYAN),
               (cue("skip") - 0.01, 0.6, CYAN), (cue("skip") + 0.15, 3.5, RED), (cue("follow"), 0.0, RED)])
glow(B_SLOT, [(0, 0.0), (cue("roof") - 0.05, 0.0), (cue("roof") + 0.15, 4.0), (cue("way") + 0.5, 1.0), (cue("cut") - 0.01, 1.0), (cue("cut") + 0.15, 5.0),
              (cue("cap") + 0.5, 1.5), (cue("gable") - 0.01, 1.5), (cue("gable") + 0.3, 4.0), (cue("follow"), 0.0)])
# ---------- warm roof -> melt -> ice dam -> leak ----------
keyval(WARM, hard([(0, 0.0), (cue("warm3") - 0.1, 0.0), (cue("roof2") + 0.4, 1.2), (cue("two") - 0.01, 1.2), (cue("two") + 0.3, 0.0)]))
MELTB = beads2("MeltRun", [tuple(RP(420, 6, BY)), tuple(RP(250, 6, BY)), tuple(RP(85, 6, BY))], 10, 2.2, M_DROP,
               [(cue("melts2") - 0.1, cue("thats")), (cue("a2"), cue("two"))], integ(lambda t: 120.0))
CREEP = beads2("Creep", [tuple(RP(150, 3.2, BY)), tuple(RP(110, 3.2, BY)), tuple(RP(70, 3.2, BY))], 6, 1.6, M_DROP, [(cue("under2") - 0.1, cue("a2"))], integ(lambda t: 40.0), smooth=False)
WALLD = beads2("WallDrip", [(8, BY, 300), (8, BY, 240), (9, BY, 150)], 5, 1.8, M_DROP, [(cue("leaks") - 0.1, cue("a2"))], integ(lambda t: 80.0), smooth=False)
CEILD = beads2("CeilDrip", [(45, BY, 300), (45, BY, 262), (45, BY, 200)], 3, 1.8, M_DROP, [(cue("ceilings") - 0.1, cue("a2"))], integ(lambda t: 70.0), smooth=False)
keyval(STAINW, hard([(0, 0.0), (cue("walls") - 0.2, 0.0), (cue("a2"), 40.0)] + step(cue("two"), 40.0, 0.0)))
keyval(STAINC, hard([(0, 0.0), (cue("ceilings") - 0.2, 0.0), (cue("a2") - 0.2, 30.0)] + step(cue("two"), 30.0, 0.0)))
# ---------- particles: falling snow outside; a snow puff where the ice chunks land ----------
EMITTERS = []
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
for v in bm.verts: v.co = Vector((v.co.x * 1800 + 200, v.co.y * 900 + 200, 1300))
SNOWE = mesh_obj("SnowEmitter", bm, None)
pm = fx.particles(SNOWE, "rain", 1, FRAMES, count=4500)
if pm:
    particle_mat(pm, M_SNOWP, 2.0, -90.0, 320, 0.04)
    try: pm.particle_system.settings.frame_start = -300
    except Exception: pass
EMITTERS.append(SNOWE)
PUFFE = obj_from("PuffEmitter", sphere_mesh("PuffMesh", 12.0, 1), None, (-90, 40, 10))
pm = fx.particles(PUFFE, "dust", F(cue("behind") + 0.5), F(cue("walls")), count=400)
if pm: particle_mat(pm, M_SNOWP, 1.6, 60.0, 30, 0.6)
EMITTERS.append(PUFFE)
print("[fx] fluid_domain not used: thin meltwater and air read better as beads than a sim (PLAN.md)")

# ================= lights + world =================
fx.hdri("sunset", strength=0.25, rotation_deg=200.0, show_background=False)
def sky_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    u = MATH(nt, "MULTIPLY", MATH(nt, "ADD", sep.outputs["Z"], 300.0), 1.0 / 6000.0, clamp=True)
    ramp = N.new("ShaderNodeValToRGB"); L.new(u, ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (1.0, 0.50, 0.28, 1); ramp.color_ramp.elements[1].color = (0.06, 0.11, 0.30, 1)
    e = ramp.color_ramp.elements.new(0.2); e.color = (0.60, 0.42, 0.55, 1)
    em = N.new("ShaderNodeEmission"); L.new(ramp.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    L.new(em.outputs[0], out.inputs["Surface"]); return m
SKY = box("SkyBackdrop", -60000, 60000, 9000, 9010, -6000, 60000, sky_mat("DuskSky"))
try: SKY.visible_shadow = False; SKY.visible_diffuse = False
except Exception: pass
fx.glare(threshold=1.3, strength=0.3, size=6)
LS = float(arg("--light", "1.0"))
area("DuskKey", (-1800, -1600, 1500), 1400, 3.0e6 * LS, (1.0, 0.78, 0.62), (300, 0, 300))
area("SectionFill", (400, -1100, 350), 1000, 1.6e6 * LS, (0.92, 0.95, 1.0), (400, 0, 320))
for k, x in enumerate((140, 400, 660)):
    area(f"RoomWarm{k}", (x, 300, 245), 160, 2.5e5 * LS, (1.0, 0.76, 0.48), (x, 300, 0))
area("AtticFill", (400, -400, 420), 600, 2.5e5 * LS, (0.85, 0.90, 1.0), (400, 0, 400))
area("EaveFill", (-40, -280, 340), 200, 2.5e4 * LS, (0.9, 0.95, 1.0), (-20, 0, 300))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 1.0; cam_d.clip_end = 40000
WIDE = ((400, -1150, 330), (400, 0, 330), 24)
ATTIC = ((400, -980, 400), (400, 0, 400), 26)
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, (-760, -1180, 210), (380, 300, 320), 26),                                   # hook: snowy house at dusk, push in
    (cue("winter") + 0.9, (-560, -980, 280), (380, 0, 320), 26),                       # the front gable slides away
    (cue("holes"), (200, -800, 385), (195, 0, 395), 26, "cut"),                         # soffit vent + ridge vent in one frame
    (cue("get") - 0.01, (215, -740, 395), (200, 0, 400), 26),
    (cue("get"), (230, -150, 318), (250, 450, 420), 24, "cut"),                           # the stake: rot from the inside
    (cue("under") - 0.01, (260, -110, 318), (280, 450, 425), 24),
    (cue("under"), (-70, -300, 300), (-20, 0, 282), 30, "cut"),                         # soffit vents under the overhang
    (cue("up"), (400, -280, 430), (400, 0, 508), 30, "cut"),                            # the slot + ridge cap
    (cue("warm"), *WIDE, "cut"),                                                        # how the air moves
    (cue("why") - 0.01, (400, -1080, 330), (400, 0, 330), 24),
    (cue("why"), (400, -1080, 150), (400, 0, 150), 24, "cut"),                          # the house makes water
    (cue("warm2"), (400, -1020, 290), (400, 0, 320), 24, "cut"),                        # leaks through the ceiling
    (cue("it"), (200, -120, 312), (230, 450, 440), 24, "cut"),                            # frost on the cold boards
    (cue("when"), (190, -150, 312), (215, 420, 425), 24),
    (cue("sealing"), (400, -1020, 290), (400, 0, 310), 24, "cut"),                      # seal the gaps
    (cue("moving"), *WIDE, "cut"),                                                      # moving air carries out the rest
    (cue("now"), (40, -540, 380), (60, 0, 340), 26, "cut"),                             # snow on the roof
    (cue("thats") - 0.01, (60, -470, 370), (60, 0, 340), 26),
    (cue("thats"), (-40, -270, 330), (-20, 0, 300), 30, "cut"),                         # ICE DAM
    (cue("water2"), (-10, -310, 320), (0, 0, 292), 30),
    (cue("a2"), *WIDE, "cut"),                                                          # split: blocked vs vented
    (cue("two"), *ATTIC, "cut"),
    (cue("keep"), (25, -210, 300), (20, 0, 302), 30, "cut"),                            # rule 1: baffle
    (cue("and"), (400, -900, 430), (400, 500, 430), 24, "cut"),                         # rule 2: gable vent
    (cue("follow"), (-820, -1320, 270), (380, 200, 320), 26, "cut"),                        # CTA
    (DUR, (-1020, -1620, 320), (380, 200, 320), 26),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(8.0, min(22.0, 0.03 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
emitter_off(*EMITTERS)
for o_ in scene.objects:
    if o_.type == "MESH" and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("ColdAirBead", "WarmAirBead", "VaporBead", "SteamPuff", "MeltBead", "SnowFlake", "SealGlow", "InchBar"):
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
else: fx.bake_rigid(max(1, F(cue("behind")) - 10), FRAMES)

# ================= export cues, events and projected anchors for the typography =================
AP = {"soffitL": (-30, 0, 270), "soffitR": (830, 0, 270), "ridge": (XR, 0, RZ + 6), "eave": (-40, 0, 285), "attic": (XR, 0, 400), "deck": tuple(RP(200, -2)),
      "pipe": (140, 0, 252), "light": (420, 0, 254), "hatch": (655, 0, 252), "insul": (150, 0, 300), "mold": tuple(RP(230, -1, 300)), "frost": tuple(RP(180, -1, 300)),
      "shower": (85, 0, 170), "pot": (340, 0, 125), "sofa": (660, 0, 110), "overhang": (-35, 0, 300), "dam": tuple(RP(40, 30)), "pool": tuple(RP(130, 18)),
      "shingle": tuple(RP(120, 3.5)), "ceilstain": (45, 0, 256), "wallstain": (14, 0, 230), "warmroof": tuple(RP(300, 30)), "icicle": (-61.5, 0, 245),
      "baffle": tuple(RP(100, -4)), "channel": tuple(RP(110, -1.5)), "gable": (XR, 990, 436), "splitL": (200, 0, 560), "splitR": (600, 0, 560),
      "slot": (XR, 0, RZ), "roof": tuple(RP(260, 30)), "house": (XR, 0, 300)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "front_slide": RR(cue("winter"), cue("winter") + 0.9),
          "flow": [RR(a, b) for a, b in FLOW["L"]], "flow_right_only": RR(cue("a2"), cue("two")), "slot_cut": round(cue("cut"), 3), "cap_land": round(cue("cap") + 0.05, 3),
          "steam": RR(cue("showers"), cue("it")), "vapor": RR(cue("warm2"), cue("gaps")), "gap_flash": [round(cue(k), 3) for k in ("light", "pipes", "hatch")],
          "frost": RR(cue("turns"), cue("frost") + 0.5), "drips": RR(cue("drips"), cue("sealing")), "mold": RR(cue("grows"), cue("wood") + 0.3),
          "seals": round(cue("sealing"), 3), "snow_build": RR(cue("snow") - 0.2, cue("snow") + 0.7), "melt": RR(cue("melts2"), cue("thats")),
          "dam_grow": RR(cue("freezes"), cue("ice2") + 0.3), "pool": RR(cue("water2"), cue("behind") + 0.3), "chunks": round(cue("behind"), 3),
          "creep": RR(cue("under2"), cue("a2")), "leak": RR(cue("leaks"), cue("a2")), "baffle_slide": RR(cue("baffle"), cue("baffle") + 0.55),
          "inch": round(cue("inch"), 3), "gable_open": round(cue("gable"), 3), "soffit_red": round(cue("skip"), 3), "front_back": round(cue("follow"), 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # Rizky 5 Dec 2026: PBR textures, sun, shake windows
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
