# How the Great Wall of China was built (3d-122 great-wall-china-3d): "The Great Wall of China is mostly dirt on the inside."
# Sets (1 unit = 1 m, illustrative, NOT to scale where noted, no people, no animals, no flags, no text/characters in 3D):
#   RIDGE  (x = 0)       Ming wall snaking over a green mountain ridge, watchtowers, trees (scatter). A 4 m slice lifts out and shows
#                        the section: stone foundation, fired-brick shell, rammed-earth core (gold). Rain clouds roll in ("worst enemy").
#   MAP    (x = 20000)   huge stylised relief; a gold line draws across it ("13,000 miles"), then splits into dynasty colours.
#   FORM   (x = 40000)   wooden board frame (posts + ropes), loose soil pours in, a stone tamper pounds it to half (dust); layers stack,
#                        boards come off -> a tall striped rammed-earth wall (x = 40030).
#   DESERT (x = 60000)   dunes near Dunhuang; Han wall cutaway built bottom-up: gravel/clay layers + reed/twig bundles (the skeleton glows cyan);
#                        then a weathered ruin of it still standing (x = 60060).
#   RAIN   (x = 80000)   a bare rammed-earth wall in a storm: rain soaks in, surface washes off (shape key), mud runs, top slumps (red).
#   MING   (x = 100000)  studio exploded build: rammed-earth core, stone foundation slides in, brick shells slide in, parapets drop; core glows.
#   MORTAR (x = 120000)  brick close-up: lime mortar bed, brick set on it; bowl of sticky rice soup pours into the lime tub.
#   MICRO  (x = 140000)  x-ray of mortar: plain lime (big loose crystals, water sinks in) vs + sticky rice (small tight crystals, water beads).
#   STAMP  (x = 160000)  brick face: one brick slides out with a blank stamp cartouche (no characters), a cracked brick traced back to its kiln.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu]
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector, Matrix, Euler
from mathutils import noise as MN
from bpy_extras.object_utils import world_to_camera_view

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline3d"))
import fx
WORDS = json.load(open(os.path.join(HERE, "assets", "vo", "audio_meta.json"), encoding="utf-8"))["scenes"][0]["words"]
FPS, VO = 30, 0.30
DUR = round(WORDS[-1]["end"] + VO + 1.0, 2)   # CTA ending (19-20 Nov): question + "Tell me in the comments.", then ~1 s fade
FRAMES = int(round(DUR * FPS))
F = lambda t: max(1, int(round(t * FPS)) + 1)
random.seed(122)

# ---------- word cues: every word is a cue ("wall", "wall2", ...), chained in order ----------
norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())
C, _seen = {}, {}
for w in WORDS:
    n = norm(w["text"]); _seen[n] = _seen.get(n, 0) + 1
    C[n if _seen[n] == 1 else f"{n}{_seen[n]}"] = round(VO + w["start"], 3)
C["end"] = DUR
def cue(name):
    if name not in C: raise KeyError(f"cue {name} missing")
    return C[name]

bpy.ops.wm.read_factory_settings(use_empty=True)
EXT = fx.extensions()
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
    fc = fcurve(owner, path, index)
    fc.keyframe_points.clear(); fc.keyframe_points.add(len(values))
    co = []
    for i, v in enumerate(values): co += [i + 1, v]
    fc.keyframe_points.foreach_set("co", co)
    fc.keyframe_points.foreach_set("interpolation", [1] * len(values))
    fc.update(); return fc
TS = [(fr - 1) / FPS for fr in range(1, FRAMES + 1)]
def bake_fn(owner, path, index, fn): return bake(owner, path, index, [fn(t) for t in TS])
def bake_loc(o, fn):
    v = [fn(t) for t in TS]
    for ax in range(3): bake(o, "location", ax, [p[ax] for p in v])
def bake_scale(o, fn):
    v = [fn(t) for t in TS]
    for ax in range(3): bake(o, "scale", ax, [(p if isinstance(p, (int, float)) else p[ax]) for p in v])
def bake_rot(o, fn):
    v = [fn(t) for t in TS]
    for ax in range(3): bake(o, "rotation_euler", ax, [p[ax] for p in v])
def bake_scalar(owner, path, values):
    owner.keyframe_insert(path, frame=1)
    ad = owner.id_data.animation_data; act = ad.action
    try: fcs = act.fcurves
    except AttributeError:
        from bpy_extras import anim_utils
        fcs = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves
    try: full = owner.path_from_id(path)
    except Exception: full = path
    fc = fcs.find(full) or fcs.find(path); fc.keyframe_points.clear(); fc.keyframe_points.add(len(values))
    co = []
    for i, v in enumerate(values): co += [i + 1, v]
    fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(values)); fc.update()
CL = bpy.data.collections.new("GreatWall"); scene.collection.children.link(CL)

# ---------- easing ----------
def ease(p): p = max(0.0, min(1.0, p)); return p * p * (3 - 2 * p)
def lin(p): return max(0.0, min(1.0, p))
def sm(p): return ease(p)
def PW(keys):
    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t <= t1: return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0)) if t1 > t0 else v1
        return keys[-1][1]
    return f
def pop(t, t0, d=0.25):
    p = (t - t0) / d
    if p <= 0: return 0.0
    if p >= 1.6: return 1.0
    if p <= 1: return 1.12 * ease(p)
    return 1.12 - 0.12 * ease((p - 1) / 0.6)
def drop(t, t0, h=2.0, d=0.45):
    p = (t - t0) / d
    if p <= 0: return h
    if p >= 1: return 0.0 if t > t0 + d + 0.2 else 0.04 * h * math.sin(math.pi * (t - t0 - d) / 0.2)
    return h * (1 - lin(p) ** 2)

# ---------- materials ----------
def new_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    return m, m.node_tree, b
def mat(name, rgb, rough=0.5, metallic=0.0, emit_rgb=(0.98, 0.74, 0.27), noise=0.0, alpha=1.0):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if noise:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = noise; nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = rough * 0.7; mr.inputs[4].default_value = min(1.0, rough * 1.4)
        nt.links.new(n.outputs["Fac"], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); b.inputs["Emission Strength"].default_value = 0.0
    if alpha < 1.0: b.inputs["Alpha"].default_value = alpha
    return m, b
def glow(bsdf, keys):
    inp = bsdf.inputs["Emission Strength"]
    for t, v in keys:
        inp.default_value = v; inp.keyframe_insert("default_value", frame=F(t))
def pulse(t0, peak, base=0.0, up=0.15, hold=0.5, down=0.6): return [(t0 - 0.01, base), (t0 + up, peak), (t0 + up + hold, peak), (t0 + up + hold + down, base)]
def MATH(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]
def noise_mat(name, rgb1, rgb2, scale, rough=0.8, bump=0.3, detail=6.0):
    """Two-colour noise mix in object space + bump: soil, rock, sand, grass."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail; L(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB"); L(nz.outputs["Fac"], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (*rgb1, 1); ramp.color_ramp.elements[1].color = (*rgb2, 1)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.68
    L(ramp.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; L(nz.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Emission Color"].default_value = (0.98, 0.74, 0.27, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
def layered_earth(name, c1, c2, period, emit_rgb=(0.98, 0.74, 0.27)):
    """Rammed earth: horizontal tamped layers (stripes in object Z) + grain noise + bump on each layer line."""
    m, nt, b = new_mat(name); N, L = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 8.0; L(tc.outputs["Object"], nz.inputs["Vector"])
    wob = MATH(nt, "MULTIPLY", nz.outputs["Fac"], period * 0.25)
    z = MATH(nt, "ADD", sep.outputs["Z"], wob)
    st = MATH(nt, "SINE", MATH(nt, "MULTIPLY", z, 2 * math.pi / period))
    s01 = MATH(nt, "MULTIPLY", MATH(nt, "ADD", st, 1.0), 0.5)
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; L(s01, mix.inputs["Factor"])
    mix.inputs["A"].default_value = (*c1, 1); mix.inputs["B"].default_value = (*c2, 1)
    dk = N.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"; L(mix.outputs["Result"], dk.inputs["A"])
    dk.inputs["B"].default_value = (0.72, 0.68, 0.62, 1); L(MATH(nt, "MULTIPLY", nz.outputs["Fac"], 0.9), dk.inputs["Factor"])
    L(dk.outputs["Result"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.92
    line = MATH(nt, "POWER", MATH(nt, "ABSOLUTE", st), 8.0)
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; L(MATH(nt, "ADD", line, MATH(nt, "MULTIPLY", nz.outputs["Fac"], 0.6)), bp.inputs["Height"])
    L(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); b.inputs["Emission Strength"].default_value = 0.0
    return m, b
def emit_mat(name, rgb, strength):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = strength; return m, b

# ---------- geometry ----------
def mesh_obj(name, bm, mats, link=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m_ in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m_)
    o = bpy.data.objects.new(name, me)
    if link: CL.objects.link(o)
    return o
def add_box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    vs = [bm.verts.new(v) for v in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([vs[i] for i in f]).material_index = mi
def box(name, x0, x1, y0, y1, z0, z1, m_):
    bm = bmesh.new(); add_box(bm, x0, x1, y0, y1, z0, z1); return mesh_obj(name, bm, [m_])
def add_cyl(bm, r, depth, axis, center, seg=16, mi=0, r2=None):
    m4 = {"X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(-math.pi / 2, 4, "X"), "Z": Matrix.Identity(4)}[axis]
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r2 if r2 is not None else r, depth=depth, matrix=Matrix.Translation(center) @ m4)
    for v in res["verts"]:
        for f in v.link_faces: f.material_index = mi
def cyl(name, r, depth, axis, center, m_, seg=24, r2=None):
    bm = bmesh.new(); add_cyl(bm, r, depth, axis, center, seg, r2=r2); return mesh_obj(name, bm, [m_])
def add_seg(bm, p0, p1, r, seg=8, mi=0):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L_ = d.length
    if L_ < 1e-6: return
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=L_, matrix=Matrix.Translation((p0 + p1) / 2) @ rot)
    for v in res["verts"]:
        for f in v.link_faces: f.material_index = mi
def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); e.location = loc; CL.objects.link(e); return e
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
def bevel(o, w=0.02, seg=2):
    md = o.modifiers.new("Bevel", "BEVEL"); md.width = w; md.segments = seg; md.limit_method = "ANGLE"; return md
def grid_bm(x0, x1, y0, y1, nx, ny, hf):
    bm = bmesh.new(); vs = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny
            row.append(bm.verts.new((x, y, hf(x, y))))
        vs.append(row)
    for j in range(ny):
        for i in range(nx): bm.faces.new([vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]])
    return bm
def no_shadow(o):
    for a in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        try: setattr(o, a, False)
        except Exception: pass
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d = bpy.data.lights.new(name, "AREA"); d.energy = energy; d.size = size; d.color = rgb
    o = bpy.data.objects.new(name, d); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o, d
def light_keys(d_, keys):
    for t, v in keys: d_.energy = v; d_.keyframe_insert("energy", frame=F(t))
def sky_dome(name, center, r, horizon, zenith, low=(0.0, 0.0, 0.0), band=None):
    """Emissive gradient sky (object Z), seen by the camera only; each set gets its own."""
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links.new
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    u = MATH(nt, "ADD", MATH(nt, "MULTIPLY", sep.outputs["Z"], 1.0 / r), 0.15)
    ramp = N.new("ShaderNodeValToRGB"); L(u, ramp.inputs[0])
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*low, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (*zenith, 1)
    e = ramp.color_ramp.elements.new(0.17); e.color = (*horizon, 1)
    if band: e2 = ramp.color_ramp.elements.new(0.24); e2.color = (*band, 1)
    em = N.new("ShaderNodeEmission"); L(ramp.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    L(em.outputs[0], out.inputs["Surface"])
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=r)
    o = mesh_obj(name, bm, [m]); o.location = center; no_shadow(o); smooth(o)
    return o, em

GOLD = (0.98, 0.74, 0.27); CYAN = (0.30, 0.92, 1.0); RED = (1.0, 0.30, 0.24); WHITE = (1.0, 1.0, 1.0)
M_GOLD, B_GOLD = emit_mat("GoldGlow", GOLD, 6.0)
M_CYAN, B_CYAN = emit_mat("CyanGlow", CYAN, 6.0)
M_RED, B_RED = emit_mat("RedGlow", RED, 6.0)
M_WHITEG, _ = emit_mat("WhiteGlow", WHITE, 5.0)
EMITTERS = []

# ---------- shared wall materials (names are upgraded to scanned textures by upgrade.json on the laptop) ----------
M_BRICK, B_BRICK = noise_mat("WallBrick", (0.36, 0.35, 0.33), (0.50, 0.48, 0.44), 1.4, rough=0.85, bump=0.4)
M_STONE, B_STONE = noise_mat("WallStone", (0.42, 0.40, 0.36), (0.62, 0.59, 0.52), 0.9, rough=0.8, bump=0.6)
M_EARTH, B_EARTH = layered_earth("RammedEarthCore", (0.42, 0.29, 0.15), (0.62, 0.45, 0.24), 0.45)      # animated glow: not upgraded
M_EARTH2, B_EARTH2 = layered_earth("RammedEarthWall", (0.44, 0.31, 0.17), (0.60, 0.44, 0.25), 0.36)
M_WOOD, _ = noise_mat("BoardWood", (0.36, 0.24, 0.14), (0.50, 0.36, 0.22), 3.0, rough=0.7, bump=0.25)
M_ROPE, _ = noise_mat("Rope", (0.55, 0.45, 0.30), (0.68, 0.58, 0.40), 40.0, rough=0.9)
M_GROUT, _ = mat("BrickGrout", (0.70, 0.68, 0.62), rough=0.95, noise=20.0)

# =====================================================================================================
# RIDGE (x = 0): Ming wall on a mountain ridge
# =====================================================================================================
def yr(x): return 34.0 * math.sin(x / 140.0) + 14.0 * math.sin(x / 57.0 + 1.3)
def crest(x): return 85.0 + 38.0 * math.sin(x / 120.0 + 0.6) + 12.0 * math.sin(x / 45.0)
def H(x, y):
    d = (y - yr(x)) / 58.0
    base = crest(x) * math.exp(-d * d) - 0.10 * abs(y - yr(x)) + 6.0 * math.exp(-((y - yr(x)) / 6.0) ** 2)
    return base + 6.0 * MN.noise(Vector((x / 60.0, y / 60.0, 0.3))) + 2.0 * MN.noise(Vector((x / 15.0, y / 15.0, 1.7)))
TERR = mesh_obj("RidgeTerrain", grid_bm(-700, 700, -520, 560, 175, 135, H), [])
smooth(TERR)
def ridge_mat():
    m, nt, b = new_mat("RidgeGround"); N, L = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord"); geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.08; nz.inputs["Detail"].default_value = 8; L(tc.outputs["Object"], nz.inputs["Vector"])
    g = N.new("ShaderNodeValToRGB"); L(nz.outputs["Fac"], g.inputs[0])
    g.color_ramp.elements[0].color = (0.10, 0.17, 0.06, 1); g.color_ramp.elements[1].color = (0.26, 0.30, 0.12, 1)
    rk = N.new("ShaderNodeValToRGB"); L(nz.outputs["Fac"], rk.inputs[0])
    rk.color_ramp.elements[0].color = (0.16, 0.16, 0.12, 1); rk.color_ramp.elements[1].color = (0.28, 0.27, 0.22, 1)
    fac = MATH(nt, "MULTIPLY", MATH(nt, "SUBTRACT", 0.72, sep.outputs["Z"]), 5.0, clamp=True)
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L(fac, mx.inputs["Factor"]); L(g.outputs[0], mx.inputs["A"]); L(rk.outputs[0], mx.inputs["B"])
    L(mx.outputs["Result"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; L(nz.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m
TERR.data.materials.append(ridge_mat())
# trees on the slopes (Geometry Nodes scatter)
tb = bmesh.new(); add_cyl(tb, 0.25, 3.0, "Z", (0, 0, 1.5), 8, 0)
res = bmesh.ops.create_cone(tb, cap_ends=True, segments=10, radius1=2.6, radius2=0.0, depth=7.0, matrix=Matrix.Translation((0, 0, 5.5)))
for v in res["verts"]:
    for f in v.link_faces: f.material_index = 1
M_BARK, _ = mat("Bark", (0.22, 0.15, 0.09), rough=0.9)
M_PINE, _ = noise_mat("PineNeedles", (0.05, 0.11, 0.05), (0.10, 0.19, 0.08), 3.0, rough=0.85)
TREE = mesh_obj("PineTree", tb, [M_BARK, M_PINE])
fx.scatter(TERR, TREE, density=0.0016, scale_min=0.6, scale_max=1.3, seed=5)

# wall sweep along the crest
XC = -60.0                     # the cutaway slice (4 m) at x = XC-2 .. XC+2
WH, WB, WT, PH = 7.0, 3.25, 2.9, 1.0      # wall height above foundation, half base width (6.5 m), half top (5.8 m), parapet height
def path_pt(x): y = yr(x); return Vector((x, y, H(x, y) - 1.2))
def frame_at(x):
    p0, p1 = path_pt(x - 0.5), path_pt(x + 0.5); t = (p1 - p0); th = Vector((t.x, t.y, 0)).normalized()
    side = Vector((-th.y, th.x, 0)); return path_pt(x), th, side
SEC_FOUND = [(-WB - 0.25, 0.0), (WB + 0.25, 0.0), (WB + 0.25, 1.4), (-WB - 0.25, 1.4)]
SEC_BODY = [(-WB, 1.4), (WB, 1.4), (WT, 1.4 + WH), (WT, 1.4 + WH + PH), (WT - 0.5, 1.4 + WH + PH), (WT - 0.5, 1.4 + WH),
            (-WT + 0.5, 1.4 + WH), (-WT + 0.5, 1.4 + WH + 0.9), (-WT, 1.4 + WH + 0.9), (-WT, 1.4 + WH)]
SEC_CORE = [(-WB + 0.75, 1.4), (WB - 0.75, 1.4), (WT - 0.7, 1.4 + WH - 0.45), (-WT + 0.7, 1.4 + WH - 0.45)]
def sweep(name, prof, xs, m_, cap=False):
    bm = bmesh.new(); rings = []
    for x in xs:
        p, th, side = frame_at(x)
        rings.append([bm.verts.new(p + side * u + Vector((0, 0, v))) for (u, v) in prof])
    n = len(prof)
    for a, b_ in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new([a[i], a[(i + 1) % n], b_[(i + 1) % n], b_[i]])
    if cap:
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    return mesh_obj(name, bm, [m_])
def xs_range(a, b_, step=3.0):
    n = max(2, int(abs(b_ - a) / step)); return [a + (b_ - a) * k / n for k in range(n + 1)]
WALL_PIECES = []
for nm, a, b_ in (("WallW", -560.0, XC - 2.0), ("WallE", XC + 2.0, 560.0)):
    WALL_PIECES.append(sweep(nm + "Found", SEC_FOUND, xs_range(a, b_), M_STONE))
    WALL_PIECES.append(sweep(nm + "Body", SEC_BODY, xs_range(a, b_), M_BRICK))
SLICE_F = sweep("SliceFound", SEC_FOUND, xs_range(XC - 2.0, XC + 2.0, 0.5), M_STONE, cap=True)
SLICE_B = sweep("SliceBody", SEC_BODY, xs_range(XC - 2.0, XC + 2.0, 0.5), M_BRICK, cap=True)
# merlons on the outer (+side) parapet every 2.2 m
mb = bmesh.new()
x = -558.0
while x < 558.0:
    if abs(x - XC) > 2.6:
        p, th, side = frame_at(x); c = p + side * (WT - 0.25) + Vector((0, 0, 1.4 + WH + PH))
        for dx_, dy_, dz_ in [(0, 0, 0)]:
            m4 = Matrix.Translation(c + Vector((0, 0, 0.45))) @ Matrix.Rotation(math.atan2(th.y, th.x), 4, "Z")
            res = bmesh.ops.create_cube(mb, size=1.0, matrix=m4 @ Matrix.Diagonal((1.2, 0.5, 0.9, 1.0)))
    x += 2.2
MERL = mesh_obj("Merlons", mb, [M_BRICK]); WALL_PIECES.append(MERL)
# watchtowers
TWR = []
for k, tx in enumerate([-470, -380, -300, -210, -130, 25, 110, 200, 290, 380, 470]):
    p, th, side = frame_at(tx); ang = math.atan2(th.y, th.x)
    tb = bmesh.new()
    add_box(tb, -5.5, 5.5, -5.0, 5.0, 0.0, 1.4, 1)
    add_box(tb, -5.0, 5.0, -4.6, 4.6, 1.4, 13.0, 0)
    for i in range(5):
        for s in (-1, 1):
            add_box(tb, -4.6 + i * 2.2, -3.6 + i * 2.2, s * 4.6 - 0.25, s * 4.6 + 0.25, 13.0, 14.0, 0)
            add_box(tb, s * 5.0 - 0.25, s * 5.0 + 0.25, -4.2 + i * 2.0, -3.3 + i * 2.0, 13.0, 14.0, 0)
    for i in range(3):          # arched window recesses (dark)
        for s in (-1, 1): add_box(tb, -3.2 + i * 2.6, -2.4 + i * 2.6, s * 4.62 - 0.05, s * 4.62 + 0.05, 8.6, 10.6, 2)
    M_DARK, _ = mat("TowerWindow", (0.02, 0.02, 0.02), rough=0.9) if k == 0 else (bpy.data.materials["TowerWindow"], None)
    o = mesh_obj(f"Tower{k}", tb, [M_BRICK, M_STONE, M_DARK]); o.location = p; o.rotation_euler = (0, 0, ang); TWR.append(o)
# section faces (the cut ends of the wall pieces, facing the gap): stone | brick shell | glowing earth core
def section_face(name, x, facing):
    p, th, side = frame_at(x); off = th * (0.03 * facing)
    out = []
    for prof, m_, dz in ((SEC_FOUND, M_STONE, 0.0), (SEC_BODY, M_BRICK, 0.0), (SEC_CORE, M_EARTH, 0.0)):
        bm = bmesh.new(); vs = [bm.verts.new(p + side * u + Vector((0, 0, v)) + off * (2.0 if m_ is M_EARTH else 1.0)) for (u, v) in prof]
        f = bm.faces.new(vs if facing > 0 else list(reversed(vs)))
        o = mesh_obj(f"{name}_{m_.name}", bm, [m_]); out.append(o)
    return out
SECW = section_face("SecW", XC - 2.0, 1)
SECE = section_face("SecE", XC + 2.0, -1)
T_SLICE = cue("mostly")
p_sl, th_sl, side_sl = frame_at(XC)
def slice_loc(t):
    u = sm((t - T_SLICE) / 1.1); return tuple(side_sl * (10.0 * u) + Vector((0, 0, 22.0 * u)))
for o in (SLICE_F, SLICE_B): bake_loc(o, slice_loc); windows(o, [(0, cue("and"))])
# the slice comes back (whole wall) for the map/rain beat? no: ridge is shown again only in the CTA, where the cut stays open
glow(B_EARTH, [(0, 0.0), (T_SLICE + 0.5, 0.0), (T_SLICE + 0.9, 0.3), (cue("and") - 0.1, 0.3), (cue("and") + 0.4, 0.0),
               (cue("old") - 0.05, 0.0), (cue("old") + 0.3, 0.35), (cue("the12") - 0.2, 0.35), (cue("the12"), 0.0),
               (cue("would") - 0.05, 0.0), (cue("would") + 0.5, 0.3)])
# rain clouds over the ridge ("dirt's worst enemy is rain")
T_RAIN = cue("rain")
RAINP = box("RidgeRainEmitter", XC - 150, XC - 20, -180, -40, 0, 0.1, M_WHITEG); RAINP.location = (0, 0, p_sl.z + 95)
RAINP.rotation_euler = (math.pi, 0, 0)           # normals down
windows(RAINP, [(cue("and") - 0.2, cue("all"))]); EMITTERS.append(RAINP)
_rp = fx.particles(RAINP, "rain", F(cue("and") - 1.2), F(cue("all")), count=40000)
try: _rp.particle_system.settings.particle_size = 0.07; _rp.particle_system.settings.normal_factor = -30.0; _rp.particle_system.settings.lifetime = 60
except Exception as e: print("[scene] rain size", e)
SKY_R, SKY_REM = sky_dome("RidgeSky", (0, 0, -40), 2200, (0.98, 0.78, 0.52), (0.22, 0.42, 0.78), (0.6, 0.5, 0.4), band=(0.80, 0.80, 0.86))
def sky_dim(t):
    return 1.0 - 0.62 * (sm((t - (cue("and") - 0.3)) / 0.5) - sm((t - (cue("all") - 0.4)) / 0.4))
bake_scalar(SKY_REM.inputs["Strength"], "default_value", [sky_dim(t) for t in TS])
# far mountain silhouettes (hazy)
M_HAZE, _ = noise_mat("FarHaze", (0.34, 0.40, 0.46), (0.44, 0.50, 0.56), 0.004, rough=1.0, bump=0.1)
for k in range(10):
    hb = bmesh.new(); bmesh.ops.create_icosphere(hb, subdivisions=4, radius=1.0)
    sx_, sz_ = random.uniform(300, 520), random.uniform(120, 260)
    for v in hb.verts: v.co = Vector((v.co.x * sx_, v.co.y * 220, max(-0.2, v.co.z) * sz_ * (1 + 0.25 * MN.noise(v.co * 3))))
    o = mesh_obj(f"FarRidge{k}", hb, [M_HAZE]); o.location = (-1500 + k * 330 + random.uniform(-80, 80), 1100 + random.uniform(-100, 200), -40)

# =====================================================================================================
# MAP (x = 20000): "about 13,000 miles", "different dynasties"
# =====================================================================================================
MX = -100000.0
def HM(x, y):
    xx, yy = (x - MX) / 1000.0, y / 1000.0
    return 420.0 * max(0.0, MN.noise(Vector((xx * 0.35, yy * 0.35, 0.5))) + 0.25) + 90 * MN.noise(Vector((xx, yy, 2.0)))
MAPT = mesh_obj("MapRelief", grid_bm(MX - 22000, MX + 22000, -16000, 26000, 220, 210, HM), [])
smooth(MAPT)
def map_mat():
    m, nt, b = new_mat("MapGround"); N, L = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.0006; L(tc.outputs["Object"], nz.inputs["Vector"])
    u = MATH(nt, "ADD", MATH(nt, "MULTIPLY", sep.outputs["Y"], -1.0 / 36000.0), 0.55)        # far (west, desert) -> near (east, green)
    r = N.new("ShaderNodeValToRGB"); L(MATH(nt, "ADD", u, MATH(nt, "MULTIPLY", nz.outputs["Fac"], 0.25)), r.inputs[0])
    r.color_ramp.elements[0].color = (0.55, 0.42, 0.26, 1); r.color_ramp.elements[1].color = (0.14, 0.22, 0.10, 1)
    r.color_ramp.elements[0].position = 0.35; r.color_ramp.elements[1].position = 0.75
    L(r.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95
    return m
MAPT.data.materials.append(map_mat())
MAP_PTS = []
for k in range(121):
    y = -11000 + 33000 * k / 120.0
    x = MX + 2600 * math.sin(k / 9.0) + 1200 * math.sin(k / 3.7) - 2200 * math.sin(k / 30.0)
    MAP_PTS.append(Vector((x, y, HM(x, y) + 60)))
def curve_line(name, pts, r, m_):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p.x, p.y, p.z, 1)
    o = bpy.data.objects.new(name, cu); CL.objects.link(o); cu.materials.append(m_); return o, cu
T_LINE0, T_LINE1 = cue("all"), cue("miles") + 0.3
MLINE, MCU = curve_line("MapWallLine", MAP_PTS, 110.0, M_GOLD)
bake_scalar(MCU, "bevel_factor_end", [0.002 + 0.998 * sm((t - T_LINE0) / (T_LINE1 - T_LINE0)) for t in TS])
T_DYN = cue("different")
DYN_M = [M_CYAN, M_WHITEG, M_GOLD, M_CYAN, M_WHITEG]
DYN = []
for k in range(5):
    seg = MAP_PTS[k * 24: k * 24 + 25]
    o, cu = curve_line(f"MapDynasty{k}", [p + Vector((0, 0, 40)) for p in seg], 150.0, DYN_M[k])
    windows(o, [(T_DYN + 0.22 * k, cue("it"))]); DYN.append(o)
windows(MLINE, [(0, T_DYN + 1.2)])
SKY_M, _ = sky_dome("MapSky", (MX, 5000, -3000), 40000, (0.92, 0.78, 0.58), (0.10, 0.20, 0.42), (0.3, 0.3, 0.3))

# =====================================================================================================
# FORM (x = 40000): wooden boards, loose soil, tamper, layers -> solid rammed-earth wall
# =====================================================================================================
FX_ = 40000.0
FL, FWD = 5.0, 1.0          # form half-length, half-width (inside)
GROUNDF = box("FormGround", FX_ - 30, FX_ + 60, -30, 30, -0.2, 0.0, noise_mat("FormSoil", (0.30, 0.22, 0.14), (0.42, 0.32, 0.20), 2.0, bump=0.6)[0])
# boards: 4 planks per side, posts every 1.6 m, ropes over the top
fb = bmesh.new()
for s in (-1, 1):
    for i in range(4):
        add_box(fb, FX_ - FL, FX_ + FL, s * FWD + (0 if s > 0 else -0.06), s * FWD + (0.06 if s > 0 else 0), 0.02 + i * 0.27, 0.27 + i * 0.27, 0)
    for k in range(7):
        xp = FX_ - FL + 0.3 + k * (2 * FL - 0.6) / 6
        add_box(fb, xp - 0.07, xp + 0.07, s * (FWD + 0.06) - 0.07 + 0.07 * s, s * (FWD + 0.06) + 0.07 + 0.07 * s, 0.0, 1.35, 0)
for k in range(7):
    xp = FX_ - FL + 0.3 + k * (2 * FL - 0.6) / 6
    add_seg(fb, (xp, -FWD - 0.2, 1.25), (xp, FWD + 0.2, 1.25), 0.025, 8, 1)
for s in (-1, 1): add_box(fb, FX_ + s * FL - 0.03 * (s + 1), FX_ + s * FL + 0.03 * (1 - s) + 0.06 * (s > 0), -FWD, FWD, 0.02, 1.1, 0)
FORM = mesh_obj("FormBoards", fb, [M_WOOD, M_ROPE]); bevel(FORM, 0.008, 1)
# loose soil layer (lumpy) -> packed to half
def lumpy(name, z0, th, amp, m_, seed):
    def hf(x, y): return th + amp * (MN.noise(Vector((x * 2.2, y * 2.2, seed))) + 0.6)
    bm = grid_bm(-FL + 0.02, FL - 0.02, -FWD + 0.02, FWD - 0.02, 60, 14, lambda x, y: 0.0)
    for v in bm.verts:
        if True: v.co.z = hf(v.co.x, v.co.y)
    o = mesh_obj(name, bm, [m_]); o.location = (FX_, 0, z0); smooth(o)
    sol = o.modifiers.new("Solid", "SOLIDIFY"); sol.thickness = th * 1.6; sol.offset = -1.0
    return o
M_LOOSE, _ = noise_mat("LooseSoil", (0.36, 0.25, 0.14), (0.52, 0.39, 0.23), 14.0, rough=0.95, bump=0.9)
LAYERS = []
T_FRAME, T_POUR, T_POUND = cue("frame"), cue("pour"), cue("pound")
HITS = [T_POUND, T_POUND + 0.62, cue("until"), cue("packed") + 0.1]
LOOSE = lumpy("LooseLayer0", 0.0, 0.22, 0.07, M_LOOSE, 0.3)
def loose_scale(t):
    if t < T_POUR: return 0.001
    s = 0.15 + 0.85 * sm((t - T_POUR) / 0.9)            # pours in
    for k, h in enumerate(HITS):
        s -= 0.125 * sm((t - h) / 0.12)                  # each hit packs it down
    return max(0.001, s)
bake_scale(LOOSE, lambda t: (1, 1, loose_scale(t)))
# soil falling in (particles from a sack mouth above the form)
SACK = box("PourEmitter", FX_ - 2.5, FX_ + 1.5, -0.4, 0.4, 0, 0.05, M_LOOSE); SACK.location = (0, 0, 2.6); SACK.rotation_euler = (math.pi, 0, 0)
SACK.location = (FX_ * 0, 0, 2.6)
windows(SACK, [(T_POUR - 0.2, T_POUND + 0.2)]); EMITTERS.append(SACK)
fx.particles(SACK, "mud", F(T_POUR - 0.1), F(T_POUND - 0.1), count=900)
# tamper: stone head on a wooden pole
tp = bmesh.new(); add_cyl(tp, 0.2, 0.28, "Z", (0, 0, 0.14), 20, 0, r2=0.15); add_cyl(tp, 0.035, 1.5, "Z", (0, 0, 1.0), 10, 1)
TAMP = mesh_obj("Tamper", tp, [M_STONE, M_WOOD])
TAMP_X = [FX_ - 2.6, FX_ - 0.6, FX_ + 1.4, FX_ + 3.2]
def tamp_loc(t):
    k = 0
    for i, h in enumerate(HITS):
        if t >= h - 0.35: k = i
    h = HITS[k]; z_top = 0.22 * loose_scale(t) * 1.6
    lift = 0.9 * (1 - sm((t - (h - 0.35)) / 0.33)) if t < h else 0.9 * sm((t - h - 0.05) / 0.25)
    return (TAMP_X[k], 0.0, z_top + 0.02 + lift)
bake_loc(TAMP, tamp_loc)
windows(TAMP, [(T_POUND - 0.5, cue("layer") + 0.2)])
DUSTF = []
for i, h in enumerate(HITS):
    d = box(f"PoundDust{i}", -0.3, 0.3, -0.3, 0.3, 0, 0.02, M_LOOSE); d.location = (TAMP_X[i], 0, 0.15)
    windows(d, [(h - 0.05, h + 0.7)]); fx.particles(d, "dust", F(h), F(h + 0.15), count=160); DUSTF.append(d)
EMITTERS += DUSTF
# more layers stack (packed slabs, alternating tone); the form climbs with them; boards come off at "solid"
T_LAY0, T_SOLID = cue("layer"), cue("solid")
NL = 7
PK = 0.22 * (1 - 0.5) * 1.6 * 1.0           # packed thickness of the first layer (scale 0.5 of 0.35 m)
LAYER_TH = 0.18
for k in range(1, NL):
    m_ = M_EARTH2
    o = box(f"PackedLayer{k}", FX_ - FL + 0.02, FX_ + FL - 0.02, -FWD + 0.02, FWD - 0.02, 0, LAYER_TH, m_)
    tk = T_LAY0 + (k - 1) * (T_SOLID - T_LAY0 - 0.2) / (NL - 1)
    z = 0.17 + (k - 1) * LAYER_TH
    bake_loc(o, lambda t, z=z, tk=tk: (0, 0, z + drop(t, tk, 0.8, 0.3)))
    windows(o, [(tk - 0.01, DUR)]); LAYERS.append(o)
def form_loc(t):
    lift = 0.0
    for k in range(1, NL):
        tk = T_LAY0 + (k - 1) * (T_SOLID - T_LAY0 - 0.2) / (NL - 1); lift += LAYER_TH * 0.6 * sm((t - tk) / 0.3)
    off = sm((t - T_SOLID) / 0.6)
    return (0, 0, lift + 3.0 * off)
bake_loc(FORM, form_loc)
windows(FORM, [(0, T_SOLID + 0.65)])
SKY_F, _ = sky_dome("FormSky", (FX_ + 15, 0, -20), 700, (0.96, 0.82, 0.62), (0.30, 0.50, 0.82), (0.5, 0.4, 0.3), band=(0.85, 0.85, 0.88))
# the finished tall rammed-earth wall (40030)
FW2 = FX_ + 30.0
TALL = box("RammedWallTall", FW2 - 9, FW2 + 9, -1.4, 1.4, 0, 5.2, M_EARTH2); bevel(TALL, 0.05, 2)
tw = bmesh.new();
for k in range(6): add_box(tw, FW2 - 9 + k * 3.6, FW2 - 9 + k * 3.6 + 0.12, -1.45, -1.40, 0.2, 5.0)   # board tie holes (dark) left by the form
HOLES = mesh_obj("FormTieMarks", tw, [mat("TieMark", (0.12, 0.09, 0.06), rough=0.95)[0]])

# =====================================================================================================
# DESERT (x = 60000): Han wall near Dunhuang, gravel/clay + reed bundles; ruin still standing
# =====================================================================================================
DX = 60000.0
HL_, HW_ = 7.0, 1.6            # Han wall half length, half width
def HD(x, y): return 2.5 * math.sin((x - DX) / 37.0 + y / 51.0) + 1.6 * MN.noise(Vector(((x - DX) / 25.0, y / 25.0, 4.0))) + 0.012 * max(0, y - 30) ** 1.4 * 0.05
def HDB(x, y):
    d = max(0.0, max(abs(x - DX) - HL_ - 2, abs(y) - HW_ - 2), 0.0)
    d2 = math.hypot(x - DX - 60, y)                    # the ruin
    return (HD(x, y) - 0.05) * sm(d / 12.0) * sm((d2 - 8) / 12.0) - 0.05
SAND = mesh_obj("DesertSand", grid_bm(DX - 260, DX + 300, -220, 500, 180, 200, HDB), [])
smooth(SAND)
M_SAND, _ = noise_mat("DesertSandMat", (0.62, 0.42, 0.22), (0.76, 0.56, 0.32), 0.6, rough=0.9, bump=0.25)
SAND.data.materials.append(M_SAND)
M_GRAV, B_GRAV = noise_mat("GravelClay", (0.26, 0.23, 0.19), (0.44, 0.38, 0.30), 22.0, rough=0.95, bump=1.0)
M_REED, B_REED = noise_mat("ReedBundle", (0.45, 0.36, 0.18), (0.62, 0.50, 0.28), 30.0, rough=0.8, bump=0.4)
B_REED.inputs["Emission Color"].default_value = (*CYAN, 1)
T_STACK, T_REEDS, T_SKEL = cue("stacked"), cue("reeds"), cue("skeleton")
DL = []
NDL = 8
GH, RH = 0.10, 0.16       # gravel/clay layer ~3-4 in, fascine ~6 in (Stein)
for k in range(NDL):
    z0 = k * (GH + RH)
    g = box(f"HanGravel{k}", DX - HL_, DX + HL_, -HW_, HW_, z0, z0 + GH, M_GRAV)
    rb = bmesh.new()
    for i in range(22):         # reed bundles along the wall, ends visible in the cut face (-y side is open: x-section at x = DX - HL_)
        yy = -HW_ + 0.08 + i * (2 * HW_ - 0.16) / 21
        add_cyl(rb, 0.07 + 0.01 * random.random(), 2 * HL_, "X", (DX, yy, z0 + GH + RH * 0.5), 8, 0)
    for i in range(10):         # cross twigs
        xx = DX - HL_ + 0.4 + i * (2 * HL_ - 0.8) / 9
        add_seg(rb, (xx, -HW_, z0 + GH + RH * 0.85), (xx + random.uniform(-0.4, 0.4), HW_, z0 + GH + RH * 0.8), 0.02, 6, 0)
    r = mesh_obj(f"HanReeds{k}", rb, [M_REED])
    tg = (cue("in2") - 0.02 - 0.01 * k) if k < 2 else T_STACK + (k - 2) * (T_REEDS - T_STACK + 0.6) / (NDL - 2)
    tr = max(tg + 0.12, T_REEDS - 0.1 + k * 0.1) if k >= 0 else tg
    tr = tg + 0.14
    if k < 2: tr = tg
    bake_loc(g, lambda t, tg=tg: (0, 0, drop(t, tg, 1.2, 0.25)))
    bake_loc(r, lambda t, tr=tr: (0, 0, drop(t, tr, 1.2, 0.25)))
    windows(g, [(tg - 0.01, cue("parts"))]); windows(r, [(tr - 0.01, cue("parts"))]); DL += [g, r]
glow(B_REED, [(0, 0.0), (T_SKEL - 0.05, 0.0), (T_SKEL + 0.25, 0.5), (cue("parts") - 0.05, 0.5)])
glow(B_GRAV, [(0, 0.0)])
SKY_D, _ = sky_dome("DesertSky", (DX, 0, -30), 2400, (0.98, 0.80, 0.55), (0.25, 0.45, 0.80), (0.7, 0.55, 0.40), band=(0.92, 0.85, 0.75))
# ruin (still standing): weathered, broken top, reeds poking out of the layers
RX = DX + 60.0
rb = bmesh.new(); bmesh.ops.create_cube(rb, size=1.0)
bmesh.ops.subdivide_edges(rb, edges=rb.edges[:], cuts=24, use_grid_fill=True)
for v in rb.verts:
    x, y, z = v.co
    top = 0.5 - 0.18 * (0.5 + MN.noise(Vector((x * 3, 0.2, 1.0)))) - (0.25 if x > 0.3 else 0) * (x - 0.3) * 3
    zz = z if z < top else top
    v.co = Vector((x * 9.0, y * 2.4 * (0.85 + 0.15 * (z + 0.5)) * (1 - 0.08 * MN.noise(Vector((x * 4, y * 4, z * 6)))), (zz + 0.5) * 4.6))
RUIN = mesh_obj("HanRuin", rb, [layered_earth("HanRuinEarth", (0.58, 0.50, 0.38), (0.70, 0.62, 0.48), 0.26)[0]]); RUIN.location = (RX, 0, -0.3); smooth(RUIN)
rr = bmesh.new()
for k in range(9):
    z = 0.12 + k * 0.26 * 1.0
    for i in range(14):
        xx = RX - 8.5 + random.uniform(0, 17); add_seg(rr, (xx, -1.2 + random.uniform(-0.1, 0.05), z), (xx + random.uniform(-0.1, 0.1), -1.55, z + random.uniform(-0.03, 0.03)), 0.015, 5, 0)
RUINR = mesh_obj("HanRuinReeds", rr, [M_REED])
WINDD = box("DesertDust", RX - 30, RX + 30, -20, -19.8, 0, 0.1, M_SAND); WINDD.location = (0, 0, 0.3)
windows(WINDD, [(cue("parts") - 0.2, cue("but"))]); EMITTERS.append(WINDD)
fx.particles(WINDD, "dust", F(cue("parts") - 0.5), F(cue("but")), count=500)

# =====================================================================================================
# RAIN (x = 80000): rain soaks in, washes the surface away, the wall slowly melts
# =====================================================================================================
RX2 = 80000.0
GR = mesh_obj("RainGround", grid_bm(RX2 - 80, RX2 + 80, -60, 120, 80, 90, lambda x, y: 0.3 * MN.noise(Vector((x / 6, y / 6, 7.0)))), [noise_mat("WetMud", (0.18, 0.13, 0.09), (0.28, 0.21, 0.14), 0.5, rough=0.35, bump=0.3)[0]])
eb = bmesh.new(); bmesh.ops.create_cube(eb, size=1.0)
bmesh.ops.subdivide_edges(eb, edges=eb.edges[:], cuts=30, use_grid_fill=True)
for v in eb.verts: v.co = Vector((v.co.x * 14.0, v.co.y * 2.6, (v.co.z + 0.5) * 4.2))
EW = mesh_obj("RainEarthWall", eb, []); EW.location = (RX2, 0, 0); smooth(EW)
EW.shape_key_add(name="Basis")
sk = EW.shape_key_add(name="Eroded")
for i, v in enumerate(EW.data.vertices):
    x, y, z = v.co
    n1 = MN.noise(Vector((x * 0.9, 0.0, z * 0.25)))
    gully = max(0.0, math.sin(x * 2.1 + 3 * MN.noise(Vector((x * 0.3, 1, 2)))) ) ** 6
    top = z / 4.2
    dy = -math.copysign(1, y) * (0.18 + 0.35 * top + 0.25 * gully * (0.4 + top)) if abs(y) > 1.2 else 0.0
    dz = -(0.9 + 0.6 * n1) * top ** 2 - 0.25 * gully * top
    sk.data[i].co = Vector((x, y + dy, max(0.0, z + dz)))
T_SOAK, T_WASH, T_MELT = cue("soaks"), cue("washes"), cue("melts")
bake_scalar(sk, "value", [0.85 * sm((t - T_WASH) / (T_MELT + 0.8 - T_WASH)) for t in TS])
def wet_earth():
    m, b = layered_earth("RainWallEarth", (0.62, 0.48, 0.30), (0.72, 0.57, 0.37), 0.18, emit_rgb=RED)
    return m, b
M_WE, B_WE = wet_earth()
EW.data.materials.append(M_WE)
nt = M_WE.node_tree
hs = nt.nodes.new("ShaderNodeHueSaturation"); lk = B_WE.inputs["Base Color"].links[0]; src = lk.from_socket
nt.links.new(src, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], B_WE.inputs["Base Color"])
bake_scalar(hs.inputs["Value"], "default_value", [1.0 - 0.45 * sm((t - T_SOAK) / 1.2) for t in TS])
try:
    rl = B_WE.inputs["Roughness"]; rl.default_value = 0.9
    bake_scalar(rl, "default_value", [0.9 - 0.55 * sm((t - T_SOAK) / 1.2) for t in TS])
except Exception as e: print("[scene] wet roughness skipped", e)
glow(B_WE, [(0, 0.0), (T_MELT - 0.05, 0.0), (T_MELT + 0.25, 0.6), (cue("so") - 0.1, 0.6)])
RAIN2 = box("StormRainEmitter", RX2 - 40, RX2 + 40, -30, 30, 0, 0.1, M_WHITEG); RAIN2.location = (0, 0, 40); RAIN2.rotation_euler = (math.pi, 0, 0)
RAIN2.location = (2 * RX2 * 0, 0, 40)
EMITTERS.append(RAIN2); fx.particles(RAIN2, "rain", F(cue("but") - 1.0), F(cue("so")), count=6000)
windows(RAIN2, [(cue("but") - 0.2, cue("so"))])
MUDE = box("MudRunEmitter", RX2 - 12, RX2 + 12, -1.6, -1.4, 0, 3.0, M_WE); windows(MUDE, [(T_WASH - 0.1, cue("so"))]); EMITTERS.append(MUDE)
fx.particles(MUDE, "mud", F(T_WASH), F(cue("so")), count=300)
SKY_S, _ = sky_dome("StormSky", (RX2, 0, -20), 900, (0.38, 0.40, 0.44), (0.10, 0.11, 0.14), (0.15, 0.15, 0.15))

# =====================================================================================================
# MING (x = 100000): exploded build, studio
# =====================================================================================================
MGX = 100000.0
ML = 4.0
def prism(name, prof, x0, x1, m_, ox=0.0):
    bm = bmesh.new(); a = [bm.verts.new((x0, u, v)) for u, v in prof]; b_ = [bm.verts.new((x1, u, v)) for u, v in prof]
    n = len(prof)
    for i in range(n): bm.faces.new([a[i], a[(i + 1) % n], b_[(i + 1) % n], b_[i]])
    bm.faces.new(list(reversed(a))); bm.faces.new(b_)
    return mesh_obj(name, bm, [m_])
CORE = prism("MingCore", SEC_CORE, MGX - ML, MGX + ML, M_EARTH)
# foundation: big dressed stone blocks
fb2 = bmesh.new()
for i in range(8):
    for j in range(3):
        for k in range(2):
            x0 = MGX - ML + i * 1.0 + (0.5 if (j + k) % 2 else 0) * 0.0; add_box(fb2, x0 + 0.02, x0 + 0.98, -WB - 0.25 + j * (2 * WB + 0.5) / 3 + 0.02, -WB - 0.25 + (j + 1) * (2 * WB + 0.5) / 3 - 0.02, k * 0.7 + 0.02, k * 0.7 + 0.68)
FOUND = mesh_obj("MingFoundation", fb2, [M_STONE]); bevel(FOUND, 0.03, 2)
# brick shells: real-ish bricks (0.4 x 0.2 x 0.1) on both sloped faces, mortar backing behind
def shell(name, s):
    bm = bmesh.new()
    rows = int(WH / 0.105)
    for r_ in range(rows):
        z = 1.4 + r_ * 0.105; u = WB - (WB - WT) * (r_ / rows)
        off = 0.2 if r_ % 2 else 0.0
        x = MGX - ML + off
        while x < MGX + ML - 0.05:
            x1 = min(x + 0.39, MGX + ML)
            add_box(bm, x, x1, s * (u - 0.62) if s > 0 else -u, u if s > 0 else -(u - 0.62), z, z + 0.095)
            x += 0.4
    return mesh_obj(name, bm, [M_BRICK])
SHL = shell("MingShellL", -1); SHR = shell("MingShellR", 1)
GRT = prism("MingMortarBacking", [(-WB + 0.6, 1.4), (WB - 0.6, 1.4), (WT - 0.58, 1.4 + WH), (-WT + 0.58, 1.4 + WH)], MGX - ML + 0.02, MGX + ML - 0.02, M_GROUT)
TOPP = prism("MingTop", [(-WT, 1.4 + WH), (WT, 1.4 + WH), (WT, 1.4 + WH + PH), (WT - 0.5, 1.4 + WH + PH), (WT - 0.5, 1.4 + WH + 0.12),
                         (-WT + 0.5, 1.4 + WH + 0.12), (-WT + 0.5, 1.4 + WH + 0.9), (-WT, 1.4 + WH + 0.9)], MGX - ML, MGX + ML, M_BRICK)
T_WRAP, T_STONE, T_FIRED, T_OUT, T_OLD = cue("wrapped"), cue("stone"), cue("fired"), cue("outside"), cue("old")
bake_loc(FOUND, lambda t: (0, 0, -6.0 * (1 - sm((t - T_STONE + 0.1) / 0.6))))
bake_loc(SHL, lambda t: (0, -7.0 * (1 - sm((t - T_FIRED + 0.05) / 0.6)), 0))
bake_loc(SHR, lambda t: (0, 7.0 * (1 - sm((t - T_FIRED - 0.25) / 0.6)), 0))
bake_loc(GRT, lambda t: (0, 0, 0))
bake_loc(TOPP, lambda t: (0, 0, 5.0 * (1 - sm((t - T_OUT) / 0.5))))
bake_loc(CORE, lambda t: (0, 0, 0))
for o, t0 in ((FOUND, T_STONE - 0.2), (SHL, T_FIRED - 0.15), (SHR, T_FIRED + 0.1), (GRT, T_FIRED - 0.15), (TOPP, T_OUT - 0.1)):
    windows(o, [(t0, DUR)])
STUDIO_M, _ = mat("StudioFloor", (0.05, 0.05, 0.055), rough=0.45)
for sx in (MGX, 120000.0, 140000.0, 160000.0):
    box(f"StudioFloor{int(sx)}", sx - 60, sx + 60, -60, 60, -0.02, 0.0, STUDIO_M)

# =====================================================================================================
# MORTAR (x = 120000): lime mortar bed, a brick is set; sticky rice soup poured into the lime tub
# =====================================================================================================
MOX = 120000.0
BW, BD, BHh = 0.40, 0.20, 0.10
crs = bmesh.new()
for r_ in range(3):
    off = 0.2 if r_ % 2 else 0.0
    for i in range(4):
        x0 = MOX - 0.8 + off + i * 0.41
        if r_ == 2 and i == 1: continue
        add_box(crs, x0, x0 + BW, -BD / 2, BD / 2, r_ * 0.112, r_ * 0.112 + BHh)
COURSES = mesh_obj("MortarCourses", crs, [M_BRICK]); bevel(COURSES, 0.006, 2)
M_LIME, B_LIME = noise_mat("LimeMortar", (0.86, 0.85, 0.80), (0.95, 0.94, 0.90), 40.0, rough=0.9, bump=0.5)
B_LIME.inputs["Emission Color"].default_value = (*GOLD, 1)
beds = bmesh.new()
for r_ in range(3): add_box(beds, MOX - 0.8, MOX + 0.85, -BD / 2 + 0.005, BD / 2 - 0.005, r_ * 0.112 - 0.012, r_ * 0.112)
BEDS = mesh_obj("MortarBeds", beds, [M_LIME])
NEWBED = box("NewMortarBed", -0.205, 0.205, -BD / 2 + 0.01, BD / 2 - 0.01, -0.014, 0.0, M_LIME); NEWBED.location = (MOX - 0.185, 0, 0.224)
NEWB = box("SetBrick", MOX - 0.39 + 0.003, MOX + 0.01, -BD / 2, BD / 2, 0.224, 0.224 + BHh, M_BRICK); bevel(NEWB, 0.006, 2)
T_SET, T_LIME = cue("set"), cue("lime")
bake_loc(NEWB, lambda t: (0, 0, 0.35 * (1 - sm((t - T_SET) / 0.45)) - 0.004 * sm((t - T_SET - 0.4) / 0.1)))
bake_scale(NEWBED, lambda t: (1.0 + 0.04 * sm((t - T_SET - 0.35) / 0.15), 1, max(0.01, 1.0 - 0.35 * sm((t - T_SET - 0.35) / 0.15))))
windows(NEWBED, [(T_SET - 0.3, DUR)])
glow(B_LIME, [(0, 0.0), (T_LIME - 0.05, 0.0), (T_LIME + 0.2, 0.9), (cue("and6") - 0.1, 0.0)])
# sticky rice soup bowl + pour into the lime tub
M_CER, _ = mat("BowlCeramic", (0.18, 0.22, 0.26), rough=0.25)
M_SOUP, B_SOUP = mat("RiceSoup", (0.92, 0.91, 0.86), rough=0.15, emit_rgb=GOLD)
try: B_SOUP.inputs["Subsurface Weight"].default_value = 0.3
except Exception: pass
SB = 1.4
def open_top(bm):
    top = max(v.co.z for v in bm.verts)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.9 and abs(f.calc_center_median().z - top) < 1e-4], context="FACES_ONLY")
bowl = bmesh.new(); add_cyl(bowl, 0.22, 0.16, "Z", (0, 0, 0.08), 40, 0, r2=0.30); open_top(bowl)
BOWL = mesh_obj("SoupBowl", bowl, [M_CER]); smooth(BOWL)
sol = BOWL.modifiers.new("Hollow", "SOLIDIFY"); sol.thickness = 0.02
SOUP = cyl("SoupSurface", 0.27, 0.01, "Z", (0, 0, 0.13), M_SOUP, 40)
gr = bmesh.new()
for i in range(70):
    a_ = random.uniform(0, 2 * math.pi); r_ = random.uniform(0, 0.24)
    res = bmesh.ops.create_icosphere(gr, subdivisions=1, radius=1.0, matrix=Matrix.Translation((r_ * math.cos(a_), r_ * math.sin(a_), 0.137)) @ Matrix.Rotation(a_, 4, "Z") @ Matrix.Diagonal((0.012, 0.005, 0.004, 1)))
GRAINS = mesh_obj("RiceGrains", gr, [M_SOUP])
for o in (SOUP, GRAINS): o.parent = BOWL
BOWLP = empty("BowlPivot", (MOX + SB, 0.0, 0.55))
BOWL.parent = BOWLP; BOWL.location = (0, 0, 0)
TUB = bmesh.new(); add_cyl(TUB, 0.34, 0.30, "Z", (0, 0, 0.15), 40, 0, r2=0.40); open_top(TUB)
TUBO = mesh_obj("LimeTub", TUB, [M_WOOD]); TUBO.location = (MOX + SB + 0.62, 0, 0); s2 = TUBO.modifiers.new("Hollow", "SOLIDIFY"); s2.thickness = 0.03
PASTE = cyl("LimePaste", 0.36, 0.02, "Z", (MOX + SB + 0.62, 0, 0.24), M_LIME, 40)
T_SEC, T_STICKY, T_SOUP = cue("secret"), cue("sticky"), cue("soup")
bake_rot(BOWLP, lambda t: (0, math.radians(62) * sm((t - T_STICKY) / 0.5), 0))
bake_loc(BOWLP, lambda t: (MOX + SB + 0.05 * sm((t - T_STICKY) / 0.5), 0, 0.55))
STREAM = cyl("SoupStream", 0.02, 0.36, "Z", (0, 0, -0.18), M_SOUP, 16); STREAM.location = (MOX + SB + 0.52, 0, 0.60)
windows(STREAM, [(T_STICKY + 0.45, cue("a6") + 0.05)])
bake_scale(STREAM, lambda t: (1, 1, max(0.01, sm((t - T_STICKY - 0.45) / 0.2))))
glow(B_SOUP, [(0, 0.0), (T_SEC - 0.05, 0.0), (T_SEC + 0.3, 0.35), (cue("a6") - 0.1, 0.35), (cue("a6"), 0.0)])

# =====================================================================================================
# MICRO (x = 140000): plain lime (big loose crystals) vs + sticky rice (small tight crystals, starch, water beads)
# =====================================================================================================
MIX = 140000.0
M_CRY, B_CRY = mat("LimeCrystal", (0.84, 0.84, 0.82), rough=0.35, emit_rgb=GOLD)
M_CRY2, B_CRY2 = mat("LimeCrystalTight", (0.90, 0.88, 0.80), rough=0.3, emit_rgb=GOLD)
M_WATER, B_WATER = mat("WaterDrop", (0.6, 0.85, 1.0), rough=0.05, emit_rgb=CYAN)
B_WATER.inputs["Emission Strength"].default_value = 1.2
def crystal_block(name, cx, n, smin, smax, gap, m_):
    bm = bmesh.new(); rnd = random.Random(hash(name) & 0xffff)
    for i in range(n):
        for j in range(n):
            for k in range(n):
                s = rnd.uniform(smin, smax) * (1 - gap)
                c = Vector((cx - 0.5 + (i + 0.5) / n, -0.5 + (j + 0.5) / n, (k + 0.5) / n))
                c += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * (0.5 / n) * gap
                rot = Euler((rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))).to_matrix().to_4x4()
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ rot @ Matrix.Diagonal((s / n, s / n * 0.7, s / n * 1.3, 1)))
    o = mesh_obj(name, bm, [m_])
    for v in o.data.vertices: v.co.x -= cx
    o.location = (cx, 0, 0); return o
BIG = crystal_block("PlainLimeCrystals", MIX - 0.75, 4, 0.75, 1.0, 0.55, M_CRY)
TIGHT0 = crystal_block("RiceLimeCrystalsLoose", MIX + 0.75, 4, 0.75, 1.0, 0.55, M_CRY2)
TIGHT = crystal_block("RiceLimeCrystalsTight", MIX + 0.75, 9, 0.95, 1.05, 0.05, M_CRY2)
T_STARCH, T_SMALL, T_STRONG, T_WATER = cue("starch"), cue("small"), cue("stronger"), cue("water")
windows(TIGHT0, [(0, T_SMALL)]); windows(TIGHT, [(T_SMALL, DUR)])
bake_scale(TIGHT, lambda t: max(0.01, sm((t - T_SMALL) / 0.35)))
# starch: gold strands threading between the crystals (shown from "starch")
st = bmesh.new()
for i in range(16):
    pts = [Vector((MIX + 0.25 + 1.0 * k / 12, -0.5 + random.random(), 0.05 + 0.9 * (i / 16) + 0.06 * math.sin(k + i))) for k in range(13)]
    for a, b_ in zip(pts, pts[1:]): add_seg(st, a, b_, 0.008, 6, 0)
STARCH = mesh_obj("StarchStrands", st, [M_GOLD]); windows(STARCH, [(T_STARCH, DUR)])
glow(B_CRY2, [(0, 0.0), (T_STRONG - 0.05, 0.0), (T_STRONG + 0.2, 0.3), (cue("some2") - 0.1, 0.8)])
# water drops: on the left they sink through the gaps, on the right they bead on top
DROPS = []
for side, sink in ((-0.75, True), (0.75, False)):
    for i in range(6):
        d = bpy.data.meshes.new("drop"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.05); bm.to_mesh(d); bm.free()
        d.materials.append(M_WATER); o = bpy.data.objects.new(f"Drop{'L' if sink else 'R'}{i}", d); CL.objects.link(o); smooth(o)
        x0 = MIX + side + random.uniform(-0.35, 0.35); y0 = random.uniform(-0.35, 0.35); t0 = T_WATER - 0.45 + 0.08 * i
        def dz(t, t0=t0, sink=sink):
            p = (t - t0) / 0.35
            z = 2.0 - 1.0 * lin(p) ** 2 * 1.0
            if p < 1: return 2.0 - 0.95 * lin(p) ** 2
            if sink: return 1.05 - 0.9 * sm((t - t0 - 0.35) / 1.0)
            return 1.05
        bake_loc(o, lambda t, x0=x0, y0=y0, dz=dz: (x0, y0, dz(t)))
        bake_scale(o, lambda t, t0=t0, sink=sink: (1.0, 1.0, 1.0) if t < t0 + 0.35 or sink else (1.25, 1.25, 0.7))
        windows(o, [(t0, cue("some2"))]); DROPS.append(o)

# =====================================================================================================
# STAMP (x = 160000): stamped brick (blank cartouche, no characters), bad brick traced back to its kiln
# =====================================================================================================
SX = 160000.0
wall = bmesh.new()
for r_ in range(12):
    off = 0.2 if r_ % 2 else 0.0
    for i in range(9):
        x0 = SX - 1.8 + off + i * 0.41
        if (r_, i) in ((5, 4), (8, 2)): continue
        add_box(wall, x0, x0 + BW, 0.0, BD, r_ * 0.112, r_ * 0.112 + BHh)
SWALL = mesh_obj("StampWall", wall, [M_BRICK]); bevel(SWALL, 0.006, 2)
SGROUT = box("StampGrout", SX - 1.8, SX + 1.9, 0.03, BD, -0.012, 12 * 0.112, M_GROUT)
SB1 = box("StampedBrick", -BW / 2, BW / 2, 0, BD, 0, BHh, M_BRICK); bevel(SB1, 0.006, 2)
cart = bmesh.new()
for (w_, h_, z_) in ((0.26, 0.07, 0.0),):
    add_box(cart, -w_ / 2, w_ / 2, -0.004, 0.0, 0.015, 0.015 + 0.008, 0); add_box(cart, -w_ / 2, w_ / 2, -0.004, 0.0, 0.085 - 0.008, 0.085, 0)
    add_box(cart, -w_ / 2, -w_ / 2 + 0.008, -0.004, 0.0, 0.015, 0.085, 0); add_box(cart, w_ / 2 - 0.008, w_ / 2, -0.004, 0.0, 0.015, 0.085, 0)
CART = mesh_obj("StampCartouche", cart, [M_GOLD]); CART.parent = SB1
x_s = SX - 1.8 + 0.2 + 4 * 0.41 + BW / 2; z_s = 5 * 0.112
T_STAMP, T_BAD, T_TRACED = cue("stamped"), cue("bad"), cue("traced")
bake_loc(SB1, lambda t: (x_s, -0.45 * sm((t - cue("some2") - 0.1) / 0.5), z_s))
bake_rot(SB1, lambda t: (0, 0, math.radians(-25) * sm((t - T_STAMP + 0.2) / 0.5)))
glow(B_GOLD, [(0, 6.0)])
SB2 = box("BadBrick", -BW / 2, BW / 2, 0, BD, 0, BHh, M_BRICK); bevel(SB2, 0.006, 2)
x_b = SX - 1.8 + 2 * 0.41 + BW / 2; z_b = 8 * 0.112
SB2.location = (x_b, 0, z_b)
crk = bmesh.new()
pts = [Vector((-0.12 + 0.03 * k, -0.002, 0.08 - 0.012 * k + 0.012 * ((-1) ** k))) for k in range(9)]
for a, b_ in zip(pts, pts[1:]): add_seg(crk, a, b_, 0.004, 5, 0)
CRACK = mesh_obj("BrickCrack", crk, [M_RED]); CRACK.parent = SB2; windows(CRACK, [(T_BAD - 0.05, DUR)])
# kiln far behind-left + gold trace line from the bad brick to it
KX = (SX - 9.0, 14.0, 0.0)
kb = bmesh.new(); bmesh.ops.create_uvsphere(kb, u_segments=24, v_segments=12, radius=1.6)
for v in kb.verts: v.co.z = max(0.0, v.co.z) * 1.1
KILN = mesh_obj("Kiln", kb, [M_BRICK]); KILN.location = KX; smooth(KILN)
M_FIRE, B_FIRE = emit_mat("KilnFire", (1.0, 0.45, 0.12), 12.0)
KD = box("KilnDoor", -0.4, 0.4, -1.65, -1.5, 0.0, 0.8, M_FIRE); KD.parent = KILN
tr_pts = [Vector((x_b, -0.05, z_b + 0.05)).lerp(Vector(KX) + Vector((0, -1.6, 0.4)), k / 40) for k in range(41)]
for k in range(41): tr_pts[k].z += 1.2 * math.sin(math.pi * k / 40)
cu = bpy.data.curves.new("TraceLine", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.02
sp = cu.splines.new("POLY"); sp.points.add(len(tr_pts) - 1)
for i, p in enumerate(tr_pts): sp.points[i].co = (p.x, p.y, p.z, 1)
TRACE = bpy.data.objects.new("TraceLine", cu); CL.objects.link(TRACE); cu.materials.append(M_GOLD)
bake_scalar(cu, "bevel_factor_end", [0.001 + 0.999 * sm((t - T_TRACED) / 0.7) for t in TS])
SKY_K, _ = sky_dome("StampSky", (SX, 0, -10), 300, (0.10, 0.09, 0.08), (0.02, 0.02, 0.03), (0.02, 0.02, 0.02))

# ================= lights + world =================
fx.hdri("sunset", strength=0.6, rotation_deg=80.0, show_background=False)
fx.glare(threshold=1.1, strength=0.35, size=6)
LS = float(arg("--light", "1.0"))
sun_d = bpy.data.lights.new("RidgeSun", "SUN"); sun_d.energy = 2.6 * LS; sun_d.color = (1.0, 0.86, 0.66); sun_d.angle = math.radians(1.0)
SUN = bpy.data.objects.new("RidgeSun", sun_d); scene.collection.objects.link(SUN); SUN.rotation_euler = (math.radians(62), 0, math.radians(-40))
light_keys(sun_d, [(0, 2.6 * LS), (cue("and") - 0.3, 2.6 * LS), (cue("and") + 0.2, 0.6 * LS), (cue("all") - 0.4, 0.6 * LS), (cue("all"), 2.6 * LS),
                   (cue("but") - 0.02, 2.6 * LS), (cue("but"), 0.4 * LS), (cue("so") - 0.02, 0.4 * LS), (cue("so"), 2.6 * LS)])
area("FormKey", (FX_ + 4, -7, 6), 6, 450.0 * LS, (1.0, 0.88, 0.7), (FX_, 0, 0.5))
area("FormFill", (FX_ - 6, -5, 3), 5, 312.5 * LS, (0.75, 0.85, 1.0), (FX_, 0, 0.5))
area("TallKey", (FW2 + 8, -12, 8), 8, 1200.0 * LS, (1.0, 0.86, 0.66), (FW2, 0, 2.5))
area("StormFill", (RX2 + 5, -14, 8), 10, 500.0 * LS, (0.7, 0.78, 0.95), (RX2, 0, 2))
area("MingKey", (MGX + 10, -14, 14), 10, 3500.0 * LS, (1.0, 0.86, 0.66), (MGX, 0, 4))
area("MingRim", (MGX - 10, 12, 10), 8, 3125.0 * LS, (0.7, 0.85, 1.0), (MGX, 0, 4))
area("MortarKey", (MOX + 0.8, -1.4, 1.2), 1.2, 32.5 * LS, (1.0, 0.88, 0.7), (MOX + 0.5, 0, 0.2))
area("MortarRim", (MOX - 1.0, 1.0, 0.8), 1.0, 11.2 * LS, (0.7, 0.85, 1.0), (MOX + 0.5, 0, 0.2))
area("MicroKey", (MIX + 1.5, -3, 3.5), 2.5, 112.5 * LS, (1.0, 0.9, 0.8), (MIX, 0, 0.5))
area("MicroRim", (MIX - 2, 2.5, 2.5), 2.0, 50.0 * LS, (0.6, 0.85, 1.0), (MIX, 0, 0.5))
area("StampKey", (SX + 1.0, -3.0, 2.2), 2.0, 87.5 * LS, (1.0, 0.86, 0.68), (SX, 0, 0.7))
area("StampFill", (SX - 3, -4, 2.0), 3.0, 37.5 * LS, (0.75, 0.85, 1.0), (SX - 1, 0, 0.7))

# ================= camera =================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
cam_d.clip_start = 0.05; cam_d.clip_end = 120000
pc_ = p_sl                                   # cut location on the ridge
def RP(dx, dy, dz): return tuple(pc_ + Vector((dx, dy, dz)))
SHOTS = [  # (t, cam loc, target, lens[, "cut"])
    (0.0, RP(30, -36, 17), RP(-30, 8, 4), 22),                                        # hook: the wall on the ridge
    (T_SLICE - 0.05, RP(22, -26, 9), RP(-15, 4, 5), 22),
    (T_SLICE + 1.0, RP(10, -12, 6.5), RP(-2.2, 0, 4.5), 24),                           # slice lifts: dirt inside
    (cue("and") - 0.01, RP(9, -11, 6.0), RP(-2.2, 0, 4.5), 24),
    (cue("and"), RP(-90, -170, 70), RP(30, 40, 10), 22, "cut"),                        # rain rolls over the ridge
    (cue("all") - 0.01, RP(-70, -150, 60), RP(30, 40, 10), 22),
    (cue("all"), (MX - 1500, -17500, 4200), (MX, -6000, 0), 20, "cut"),               # the line draws away across the land
    (cue("different") - 0.01, (MX - 500, -19000, 9000), (MX, 2000, 0), 22),
    (cue("different"), (MX - 500, -19000, 9000), (MX, 2000, 0), 22),
    (cue("it") - 0.01, (MX + 1500, -20000, 12000), (MX, 3000, 0), 22),
    (cue("it"), (FX_ + 7.5, -7.0, 3.0), (FX_, 0, 0.5), 26, "cut"),                     # wooden board frame
    (T_POUR - 0.01, (FX_ + 5.5, -5.2, 3.0), (FX_, 0, 0.4), 28),
    (T_POUR, (FX_ + 1.6, -2.4, 3.4), (FX_ - 0.6, 0, 0.2), 26, "cut"),                  # soil in, tamper (from above, into the form)
    (cue("layer") - 0.01, (FX_ + 1.6, -3.0, 1.8), (FX_ - 0.4, 0, 0.2), 26),
    (cue("layer"), (FX_ - 7.0, -6.5, 3.2), (FX_, 0, 0.8), 26, "cut"),                  # layers stack
    (T_SOLID - 0.01, (FX_ - 6.0, -7.5, 3.6), (FX_, 0, 1.0), 26),
    (T_SOLID, (FW2 - 14, -13, 3.0), (FW2 - 1, 0, 2.4), 28, "cut"),                     # a solid wall: rammed earth
    (cue("in2") - 0.01, (FW2 - 9, -10, 2.6), (FW2, 0, 2.4), 30),
    (cue("in2"), (DX - 16, -18, 4.5), (DX, 0, 0.6), 24, "cut"),                        # desert near Dunhuang
    (T_STACK - 0.01, (DX - 13, -15, 3.8), (DX, 0, 0.8), 26),
    (T_STACK, (DX - HL_ - 5.5, -5.5, 2.6), (DX - HL_, 0, 1.0), 28, "cut"),             # cut face: gravel, clay, reeds
    (T_SKEL - 0.01, (DX - HL_ - 4.8, -5.2, 2.4), (DX - HL_ + 0.5, 0, 1.0), 28),
    (cue("parts") - 0.01, (DX - HL_ - 4.2, -6.0, 2.1), (DX - HL_ + 0.5, 0, 1.0), 28),
    (cue("parts"), (RX - 9, -8, 1.2), (RX, 0, 2.2), 24, "cut"),                        # still standing
    (cue("but") - 0.01, (RX - 6, -7.5, 1.0), (RX, 0, 2.2), 24),
    (cue("but"), (RX2 - 16, -18, 5.0), (RX2, 0, 2.0), 26, "cut"),                      # rain melts the earth wall
    (T_MELT, (RX2 - 9, -13, 3.6), (RX2, 0, 1.6), 26),
    (cue("so") - 0.01, (RX2 - 8, -12, 3.4), (RX2, 0, 1.5), 26),
    (cue("so"), (MGX + 13, -20, 11), (MGX, 0, 4.0), 26, "cut"),                        # Ming wraps it: exploded build
    (T_OUT, (MGX + 9, -17, 9), (MGX, 0, 4.3), 26),
    (T_OLD, (MGX - 11, -12, 7), (MGX - ML, 0, 4.4), 26, "cut"),                        # the old core (section end)
    (cue("the12") - 0.01, (MGX - 10, -10.5, 6.5), (MGX - ML, 0, 4.4), 26),
    (cue("the12"), (MOX + 0.15, -0.85, 0.40), (MOX - 0.2, 0, 0.22), 40, "cut"),        # lime mortar, brick set
    (cue("and6") - 0.01, (MOX + 0.05, -0.80, 0.38), (MOX - 0.2, 0, 0.22), 40),
    (cue("and6"), (MOX + SB - 0.2, -1.9, 2.3), (MOX + SB + 0.3, 0, 0.3), 34, "cut"),    # sticky rice soup (from above: into the bowl)
    (cue("a6") - 0.01, (MOX + SB - 0.1, -1.7, 2.0), (MOX + SB + 0.4, 0, 0.3), 34),
    (cue("a6"), (MIX + 0.0, -4.4, 2.0), (MIX, 0, 0.6), 34, "cut"),                     # x-ray: crystals
    (cue("some2") - 0.01, (MIX + 0.0, -4.0, 2.2), (MIX, 0, 0.7), 34),
    (cue("some2"), (x_s + 0.35, -1.7, z_s + 0.45), (x_s, -0.3, z_s + 0.05), 36, "cut"),  # stamped brick
    (T_BAD - 0.01, (x_s + 0.2, -1.4, z_s + 0.35), (x_s, -0.4, z_s + 0.05), 40),
    (T_BAD, (x_b + 0.1, -1.6, 1.2), (x_b - 0.15, 0.3, 0.9), 32, "cut"),               # bad brick
    (T_TRACED - 0.05, (x_b + 0.05, -1.7, 1.25), (x_b - 0.25, 0.4, 0.9), 32),            # -> traced back to the kiln
    (cue("would") - 0.01, (SX - 1.6, -2.4, 1.8), (SX - 4.0, 7.0, 0.8), 28),
    (cue("would"), RP(11, -13, 6.5), RP(-2.2, 0, 4.5), 24, "cut"),                         # CTA: back to the open wall on the ridge
    (DUR, RP(70, -95, 40), RP(-10, 0, 5), 24),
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
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(22.0, 8.0 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
for o_ in scene.objects:
    if o_.type == "LIGHT":
        try: o_.visible_camera = False
        except Exception: pass
for o_ in EMITTERS:                       # emitters render only their particles
    o_.show_instancer_for_render = False
    try: o_.visible_camera = False
    except Exception: pass
for o_ in scene.objects:
    if o_.type in ("MESH", "CURVE") and o_.data.materials and o_.data.materials[0] and o_.data.materials[0].name in ("GoldGlow", "CyanGlow", "RedGlow", "WhiteGlow"):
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
print("[fx] rigid not used: no collapse beat in this story (the rain beat erodes with a shape key + mud particles); fluid not used (rain = particles)")

# ================= export cues, events and projected anchors for the typography =================
cx = lambda x: tuple(frame_at(x)[0])
AP = {"wall": RP(0, 0, 6), "core": tuple(p_sl + side_sl * 0 + th_sl * -2.0 + Vector((0, 0, 4.5))), "brickshell": tuple(p_sl + th_sl * -2.0 + side_sl * -2.9 + Vector((0, 0, 6.0))),
      "found": tuple(p_sl + th_sl * -2.0 + side_sl * -2.6 + Vector((0, 0, 0.7))), "frame": (FX_ + 1.2, -FWD - 0.08, 1.0), "soil": (FX_, -FWD + 0.1, 0.25),
      "tamper": (FX_, 0, 0.6), "tall": (FW2 - 6, -1.4, 4.0), "reeds": (DX - HL_, -0.6, 1.5), "gravel": (DX - HL_, -1.1, 0.7), "ruin": (RX - 4, -2.0, 2.4),
      "rainwall": (RX2 - 4, -1.6, 2.6), "m_found": (MGX + 2.0, -WB - 0.3, 0.8), "m_brick": (MGX + 1.5, -WB + 0.2, 4.2), "m_core": (MGX - ML, 0.0, 4.6),
      "mortar": (MOX - 0.15, -BD / 2, 0.106), "bowl": (MOX + SB, -0.3, 0.6), "plain": (MIX - 0.75, -0.5, 1.05), "rice": (MIX + 0.75, -0.5, 1.05),
      "stamp": (x_s, -0.5, z_s + 0.05), "bad": (x_b, -0.01, z_b + 0.05), "kiln": (KX[0], KX[1] - 1.6, 1.2)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr)
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
RR = lambda a, b: [round(a, 3), round(b, 3)]
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "slice": round(T_SLICE, 3), "rain": RR(cue("and") - 0.2, cue("all")),
          "line": RR(T_LINE0, T_LINE1), "dynasties": [round(T_DYN + 0.22 * k, 3) for k in range(5)], "frame": round(T_FRAME, 3),
          "pour": RR(T_POUR, T_POUND), "hits": [round(h, 3) for h in HITS], "layers": [round(T_LAY0 + (k - 1) * (T_SOLID - T_LAY0 - 0.2) / (NL - 1), 3) for k in range(1, NL)],
          "boards_off": round(T_SOLID, 3), "han": [round(T_STACK + k * (T_REEDS - T_STACK + 0.6) / NDL, 3) for k in range(NDL)], "skeleton": round(T_SKEL, 3),
          "storm": RR(cue("but"), cue("so")), "wash": RR(T_WASH, T_MELT + 0.8), "stone": round(T_STONE, 3), "fired": RR(T_FIRED, T_FIRED + 0.25),
          "top": round(T_OUT, 3), "core": round(T_OLD, 3), "set": round(T_SET + 0.4, 3), "pour_soup": round(T_STICKY + 0.45, 3), "small": round(T_SMALL, 3),
          "water": round(T_WATER - 0.1, 3), "stamp_out": round(cue("some2") + 0.1, 3), "crack": round(T_BAD, 3), "trace": RR(T_TRACED, T_TRACED + 0.7), "cta": round(cue("would"), 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
fx.upgrade(os.path.join(HERE, "upgrade.json"))   # Rizky 5 Dec 2026: PBR textures, sun, shake windows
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
