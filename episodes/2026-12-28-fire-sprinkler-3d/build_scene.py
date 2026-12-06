# How a fire sprinkler knows there's a fire (3d-103): "A fire sprinkler is held shut by a tiny glass bulb, and smoke will never set it off."
# Stations: (R) a living room + hallway room at the origin, real scale (1 unit = 1 cm): wood floor, plaster walls, a ceiling that goes x-ray to show
#   the joist bay and the water-filled orange CPVC branch line with three pendent heads (H1 over the fire, H2 same room, H3 one room away behind a
#   partition wall); a fire in a metal wastebasket (emissive flame cones + sparks + smoke), the hot ceiling layer (ceiling jet) spreading from the
#   plume, spray umbrella + rain particles under H1, ghost "movie" sprays on every head, wet floor scatter.
# (H) one pendent head cut in half at 10x, x = HX (1 unit = 1 mm there): fitting with water, brass body + orifice, plug (cap) on the orifice, glass
#   bulb (red liquid + air bubble) braced against the compression screw in the frame boss, toothed deflector; bubble shrinks, pressure arrows, bulb
#   shatters (rigid shards), plug drops, water column + umbrella spray (Mantaflow short shot, laptop bake). (B) five bulbs of each colour, x = BX.
# Generic parts, no brand, no numerals, no people. Illustrative.
# Run from the episode folder:
#   blender -b -y -P build_scene.py -- --save scene.blend [--stills f1,f2 --pct 25 --samples 8 --out checks] [--anim --out frames] [--cpu] [--no-rigid-bake] [--bake-fluid]
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d
HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, "assets", "vo", "audio_meta.json"), encoding="utf-8"))["scenes"][0]["words"]
FPS, VO = 30, 0.30
DUR = round(WORDS[-1]["end"] + VO + 1.0, 2)      # CTA ending (19-20 Nov): question + "Tell me in the comments.", then ~1 s fade
FRAMES = int(round(DUR * FPS))
F = lambda t: max(1, int(round(t * FPS)) + 1)
random.seed(103)

# ---------- word cues: every word is a cue: "nail", "nail2", ... (n-th occurrence), same names in timeline.json ----------
norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())
C, _cnt = {}, {}
for w in WORDS:
    n = norm(w["text"]); _cnt[n] = _cnt.get(n, 0) + 1
    C[n if _cnt[n] == 1 else f"{n}{_cnt[n]}"] = round(VO + w["start"], 3)
C["end"] = DUR
def cue(name): return C[name]

bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline3d"))
import fx
EXT = fx.extensions()          # BoltFactory etc. on the laptop; only warnings in the cloud
scene = bpy.context.scene
prefs = bpy.context.preferences.edit
scene.gravity = (0.0, 0.0, -981.0)               # cm/s^2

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
def _fcs(owner):
    ad = owner.animation_data; act = ad.action
    try: return act.fcurves
    except AttributeError:
        from bpy_extras import anim_utils
        return anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves
def bake(owner, path, index, values):
    owner.keyframe_insert(path, index=index, frame=1)
    fc = _fcs(owner).find(path, index=index)
    fc.keyframe_points.clear(); fc.keyframe_points.add(len(values)); co = []
    for i, v in enumerate(values): co += [i + 1, v]
    fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(values)); fc.update()
def bake_scalar(owner, path, values):
    owner.keyframe_insert(path, frame=1)
    fcs = _fcs(owner); fc = fcs.find(path) or fcs.find(path, index=0)
    fc.keyframe_points.clear(); fc.keyframe_points.add(len(values)); co = []
    for i, v in enumerate(values): co += [i + 1, v]
    fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(values)); fc.update()
TS = [(fr - 1) / FPS for fr in range(1, FRAMES + 1)]
def bake_loc(o, fn):
    vals = [fn(t) for t in TS]
    for ax in range(3): bake(o, "location", ax, [v[ax] for v in vals])
def bake_scale(o, fn):
    vals = [fn(t) for t in TS]
    for ax in range(3): bake(o, "scale", ax, [v[ax] for v in vals])
def zrot(o, fn): o.rotation_mode = "XYZ"; bake(o, "rotation_euler", 2, [fn(t) for t in TS])
CL = bpy.data.collections.new("Set"); scene.collection.children.link(CL)

# ---------- easing (all clamped) ----------
def clamp01(x): return max(0.0, min(1.0, x))
def ease(p): p = clamp01(p); return p * p * (3 - 2 * p)
def PW(keys):
    keys = [(t_, Vector(v) if isinstance(v, (tuple, list)) else v) for t_, v in keys]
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

# ---------- materials ----------
def new_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, m.node_tree, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def mat(name, rgb, rough=0.5, metallic=0.0, emit_rgb=(1.0, 0.74, 0.27), alpha=1.0):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = metallic; b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*emit_rgb, 1); b.inputs["Emission Strength"].default_value = 0.0
    if alpha < 1.0: b.inputs["Alpha"].default_value = alpha
    return m, b
def emat(name, rgb, s):
    m, b = mat(name, (0.02, 0.02, 0.02), emit_rgb=rgb); b.inputs["Emission Strength"].default_value = s; return m, b
def glow(bsdf, keys):
    inp = bsdf.inputs["Emission Strength"]
    for t, v in keys: inp.default_value = v; inp.keyframe_insert("default_value", frame=F(t))
def pbr(tex, scale_per_m, dirt, name, bright=1.0):
    return fx.pbr(tex, scale=scale_per_m * 0.01, dirt=dirt, name=name, bright=bright)   # scene unit = cm
def linearize(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return
    for fc in _fcs(idb):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
def linearize_all():
    for m_ in bpy.data.materials:
        if m_.node_tree: linearize(m_.node_tree)
    for l_ in bpy.data.lights: linearize(l_)

GOLD = (0.98, 0.74, 0.27); CYAN = (0.30, 0.92, 1.0); RED = (1.0, 0.30, 0.24); GREEN = (0.35, 1.0, 0.45); BLUE = (0.35, 0.65, 1.0); ORANGE = (1.0, 0.5, 0.18)
M_RING, B_RING = emat("Ring", CYAN, 6.0)
M_REDRING, _ = emat("RedRing", RED, 6.0)

# ---------- geometry helpers ----------
def mesh_obj(name, bm, mats, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m_ in (mats if isinstance(mats, (list, tuple)) else [mats]):
        if m_: me.materials.append(m_)
    o = bpy.data.objects.new(name, me); CL.objects.link(o)
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def add_box(bm, x0, x1, y0, y1, z0, z1):
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    r = bmesh.ops.create_cube(bm, size=1.0); vs = r["verts"]
    bmesh.ops.scale(bm, verts=vs, vec=(x1 - x0, y1 - y0, z1 - z0))
    bmesh.ops.translate(bm, verts=vs, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); return vs
def box(name, x0, x1, y0, y1, z0, z1, m_, parent=None, bevel=0.0):
    bm = bmesh.new(); add_box(bm, x0, x1, y0, y1, z0, z1)
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=0.5, affect="EDGES")
    return mesh_obj(name, bm, m_, parent)
def cyl(name, r, depth, center, m_, parent=None, seg=24, r2=None, axis="Z"):
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth); vs = res["verts"]
    if axis == "X": bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "Y"))
    if axis == "Y": bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "X"))
    bmesh.ops.translate(bm, verts=vs, vec=center)
    o = mesh_obj(name, bm, m_, parent)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); CL.objects.link(o); o.location = loc
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def torus(name, R, r, m_, segU=48, segV=10):
    bm = bmesh.new()
    rings = [[bm.verts.new(((R + r * math.cos(2 * math.pi * k / segV)) * math.cos(2 * math.pi * i / segU),
                            (R + r * math.cos(2 * math.pi * k / segV)) * math.sin(2 * math.pi * i / segU), r * math.sin(2 * math.pi * k / segV)))
              for k in range(segV)] for i in range(segU)]
    for i in range(segU):
        a, b = rings[i], rings[(i + 1) % segU]
        for k in range(segV): bm.faces.new([a[k], a[(k + 1) % segV], b[(k + 1) % segV], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def sphere(name, r, m_, loc=(0, 0, 0), sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    o = mesh_obj(name, bm, m_); o.location = loc
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def curve_obj(name, pts, r, m_, parent=None):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts): p_.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); CL.objects.link(o); cu.materials.append(m_)
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o
def sole(name, length, width, th, m_):
    """Stylised shoe-sole pad (rounded outline), lying flat, centred at the origin. A 'step' marker, not a person."""
    n = 40; pts = []
    for i in range(n):
        a = 2 * math.pi * i / n; x = 0.5 * length * math.cos(a)
        wf = 0.5 * width * (1.0 if x > 0 else 0.78) * (0.85 + 0.15 * math.cos(2 * a))
        pts.append((x, wf * math.sin(a)))
    bm = bmesh.new(); bot = [bm.verts.new((x, y, 0)) for x, y in pts]; top = [bm.verts.new((x, y, th)) for x, y in pts]
    bm.faces.new(bot[::-1]); bm.faces.new(top)
    for i in range(n): bm.faces.new([bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=th * 0.3, segments=2, profile=0.5, affect="EDGES")
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def wedge(name, x0, x1, y0, y1, z0, h_thick, m_, parent=None):
    """Shim: thick end at x1 (height h_thick), thin end at x0 (0.15 h)."""
    bm = bmesh.new(); h0 = 0.15 * h_thick
    v = [bm.verts.new(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z0 + h0), (x1, y0, z0 + h_thick), (x1, y1, z0 + h_thick), (x0, y1, z0 + h0)]]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]: bm.faces.new([v[i] for i in f])
    return mesh_obj(name, bm, m_, parent)
def area(name, loc, size, energy, rgb=(1, 1, 1), target=None):
    d_ = bpy.data.lights.new(name, "AREA"); d_.size = size; d_.energy = energy; d_.color = rgb
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o, d_
def point(name, loc, energy, rgb=(1, 1, 1), radius=2.0):
    d_ = bpy.data.lights.new(name, "POINT"); d_.energy = energy; d_.color = rgb; d_.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d_); scene.collection.objects.link(o); o.location = loc; return o, d_
def ring_burst(name, loc, times, R0=2.0, R1=26.0, dur=0.55, m_=M_RING, axis="Y", r=0.35):
    """One ring per time: expands R0 -> R1 and fades (shrinks the tube) over dur. axis = ring normal."""
    out = []
    for k, t0 in enumerate(times):
        o = torus(f"{name}{k}", 1.0, 0.035, m_); o.location = loc            # thin tube: the ring is scaled up as a whole
        if axis == "Y": o.rotation_euler = (math.radians(90), 0, 0)
        if axis == "X": o.rotation_euler = (0, math.radians(90), 0)
        windows(o, [(t0, t0 + dur)])
        bake_scale(o, lambda t, t0=t0: (lambda p: (R0 + (R1 - R0) * p, R0 + (R1 - R0) * p, max(0.05, 1 - p)))(clamp01((t - t0) / dur)))
        out.append(o)
    return out
def drift_beads(name, n, box_, rise, m_, t0, t1, r=0.6, seed=0):
    rnd = random.Random(seed); out = []
    me_ = None
    for k in range(n):
        x0, x1, y0, y1, z0, z1 = box_
        p0 = Vector((rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(z0, z1)))
        ph = rnd.uniform(0, 1); per = rnd.uniform(1.0, 1.6)
        o = sphere(f"{name}{k}", r * rnd.uniform(0.7, 1.2), m_, sub=1)
        windows(o, [(t0, t1)])
        bake_loc(o, lambda t, p0=p0, ph=ph, per=per: p0 + Vector((0.3 * math.sin(3 * t + ph * 6), 0, rise * (((t - t0) / per + ph) % 1.0))))
        out.append(o)
    return out

def path_pt(pts, s):
    """Point at arc-length fraction s (0..1) along a polyline."""
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]; L = sum(seg); d = clamp01(s) * L
    for i, l_ in enumerate(seg):
        if d <= l_ or i == len(seg) - 1: return pts[i].lerp(pts[i + 1], (d / l_) if l_ else 0)
        d -= l_
def beads(name, pts, n, r, m_, wins, speed, once=False):
    """n beads moving along pts at `speed` units/s, visible in wins. once=True: a single train that runs through and stops at the end."""
    pts = [Vector(p) for p in pts]; L = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)); out = []
    for k in range(n):
        o = sphere(f"{name}{k}", r, m_, sub=1); windows(o, wins); t0 = wins[0][0]
        if once: fn = lambda t, k=k: path_pt(pts, clamp01((t - t0) * speed / L - k * 0.06))
        else: fn = lambda t, k=k: path_pt(pts, ((t - t0) * speed / L + k / n) % 1.0)
        bake_loc(o, fn); out.append(o)
    return out
def half_tube(name, r0, r1, z0, z1, m_, seg=48, loc=(0, 0, 0)):
    """Back half (y >= 0) of a tube r0..r1 between z0 and z1 (r0 = 0 for a solid half cylinder), with the cut faces on y = 0."""
    r0 = max(r0, 1e-3); bm = bmesh.new(); rings = []
    for i in range(seg + 1):
        a = math.pi * i / seg; c_, s_ = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * c_, r * s_, z)) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))])
    for i in range(seg):
        A, B = rings[i], rings[i + 1]
        for k in range(4): bm.faces.new([A[k], B[k], B[(k + 1) % 4], A[(k + 1) % 4]])
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m_); o.location = loc
    try: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    return o
def disc_with_holes(name, R, t, holes, m_, z0=0.0, loc=(0, 0, 0)):
    """Solid disc (axis Z, z0..z0+t) with round through-holes [(x, y, r)] via booleans (applied)."""
    o = cyl(name, R, t, (0, 0, z0 + t / 2), m_, seg=64)
    for k, (hx, hy, hr) in enumerate(holes):
        c_ = cyl(f"{name}Cut{k}", hr, t * 3, (hx, hy, z0 + t / 2), m_, seg=32)
        bo = o.modifiers.new(f"H{k}", "BOOLEAN"); bo.object = c_; bo.operation = "DIFFERENCE"
        bpy.context.view_layer.objects.active = o
        try: bpy.ops.object.modifier_apply(modifier=bo.name)
        except Exception as e: print("boolean apply", e)
        bpy.data.objects.remove(c_)
    o.location = loc; return o
def stadium_pts(L, W, n=16):
    pts = []
    for i in range(n + 1): a = math.pi * i / n; pts.append((W / 2 * math.cos(a), L / 2 - W / 2 + W / 2 * math.sin(a)))
    for i in range(n + 1): a = math.pi + math.pi * i / n; pts.append((W / 2 * math.cos(a), -(L / 2 - W / 2) + W / 2 * math.sin(a)))
    return pts
def prism2d(name, pts, z0, z1, m_, parent=None):
    bm = bmesh.new(); bot = [bm.verts.new((x, y, z0)) for x, y in pts]; top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(bot[::-1]); bm.faces.new(top); n = len(pts)
    for i in range(n): bm.faces.new([bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m_, parent)


def arrow(name, base, direction, length, r, m_, head=0.35):
    """Shaft + cone head from base along direction (world), built along +Z then rotated."""
    d = Vector(direction).normalized(); bm = bmesh.new(); hl = length * head
    r1 = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=length - hl)
    bmesh.ops.translate(bm, verts=r1["verts"], vec=(0, 0, (length - hl) / 2))
    r2 = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r * 2.4, radius2=0.0, depth=hl)
    bmesh.ops.translate(bm, verts=r2["verts"], vec=(0, 0, length - hl / 2))
    o = mesh_obj(name, bm, m_); o.location = base
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    return o
def star_prism(name, R_out, R_in, n, z0, z1, m_):
    pts = [((R_out if k % 2 == 0 else R_in) * math.cos(math.pi * k / n), (R_out if k % 2 == 0 else R_in) * math.sin(math.pi * k / n)) for k in range(2 * n)]
    return prism2d(name, pts, z0, z1, m_)
def flicker(t, ph, a=0.12): return 1.0 + a * math.sin(17 * t + ph) + a * 0.6 * math.sin(29 * t + 2 * ph)
def disc_mesh(name, r, m_, loc, seg=32, down=False):
    bm = bmesh.new(); vs = [bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), 0)) for i in range(seg)]
    bm.faces.new(vs[::-1] if down else vs); o = mesh_obj(name, bm, m_); o.location = loc; return o
def hemi(name, r, m_, loc):
    """Lower half of a UV sphere (normals out/down): the spray emitter under a deflector."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.01 * r], context="VERTS")
    o = mesh_obj(name, bm, m_); o.location = loc; return o
def umbrella(name, r_top, r_bot, depth, m_, loc):
    """Open cone shell (no caps): the spray umbrella, top at loc, opening downward."""
    bm = bmesh.new(); seg = 48
    top = [bm.verts.new((r_top * math.cos(2 * math.pi * i / seg), r_top * math.sin(2 * math.pi * i / seg), 0)) for i in range(seg)]
    bot = [bm.verts.new((r_bot * math.cos(2 * math.pi * i / seg), r_bot * math.sin(2 * math.pi * i / seg), -depth)) for i in range(seg)]
    for i in range(seg): bm.faces.new([top[i], top[(i + 1) % seg], bot[(i + 1) % seg], bot[i]])
    o = mesh_obj(name, bm, m_); o.location = loc
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def env(t, t0, t1, fin=0.4, fout=0.4):
    """0 -> 1 -> 0 envelope over [t0, t1]."""
    return clamp01((t - t0) / fin) * clamp01((t1 - t) / fout) if t1 > t0 else 0.0

c = cue
FLUID_BAKE = "--bake-fluid" in ARGS

# ---------- materials ----------
M_FLOOR = pbr("wood_floor_worn", 1.0, 0.25, "Floor")
M_WALL = pbr("painted_plaster_wall", 1.0, 0.15, "Plaster")
M_JOIST = pbr("fine_grained_wood", 1.0, 0.3, "Joist", bright=1.2)
M_SUBFL = pbr("plywood", 1.0, 0.3, "Subfloor")
M_BASKET = pbr("metal_plate", 2.0, 0.35, "Basket")
M_DRY, B_DRY = mat("Drywall", (0.86, 0.86, 0.84), 0.7)          # ceiling: goes x-ray (alpha keys)
M_CPVC, B_CPVC = mat("CPVC", (0.95, 0.38, 0.08), 0.35, emit_rgb=GOLD)
M_BRASS, B_BRASS = mat("Brass", (0.86, 0.64, 0.32), 0.22, 1.0, emit_rgb=GOLD)
M_CHROME = mat("Chrome", (0.92, 0.93, 0.95), 0.08, 1.0)[0]
M_DEFL, B_DEFL = mat("Deflector", (0.86, 0.64, 0.32), 0.22, 1.0, emit_rgb=GOLD)
M_PLUG, B_PLUG = mat("Plug", (0.80, 0.80, 0.78), 0.25, 1.0, emit_rgb=GOLD)
M_SEAL = mat("Seal", (0.95, 0.95, 0.93), 0.5)[0]
m_, nt_, b_ = new_mat("Glass"); b_.inputs["Base Color"].default_value = (0.95, 0.97, 1.0, 1); b_.inputs["Roughness"].default_value = 0.02
b_.inputs["Transmission Weight"].default_value = 1.0; b_.inputs["IOR"].default_value = 1.5; M_GLASS = m_
m_, nt_, b_ = new_mat("Water"); b_.inputs["Base Color"].default_value = (0.85, 0.95, 1.0, 1); b_.inputs["Roughness"].default_value = 0.04
b_.inputs["Transmission Weight"].default_value = 1.0; b_.inputs["IOR"].default_value = 1.33; M_WATER = m_
M_SPRAY, B_SPRAY = mat("SprayShell", (0.80, 0.92, 1.0), 0.1, emit_rgb=(0.55, 0.8, 1.0), alpha=0.12); B_SPRAY.inputs["Emission Strength"].default_value = 0.25
M_WATERIN, B_WATERIN = emat("PipeWater", (0.25, 0.55, 1.0), 1.2)
M_LIQ, B_LIQ = mat("BulbLiquid", (0.85, 0.05, 0.04), 0.1, emit_rgb=(1.0, 0.12, 0.06))
b_ = B_LIQ; b_.inputs["Transmission Weight"].default_value = 0.6; b_.inputs["IOR"].default_value = 1.45
M_BUBBLE, B_BUBBLE = mat("Bubble", (0.97, 0.97, 1.0), 0.05, emit_rgb=(1, 1, 1), alpha=0.9); B_BUBBLE.inputs["Emission Strength"].default_value = 0.6
M_SHARD = M_GLASS
M_SHARDR, _ = mat("ShardRed", (0.85, 0.08, 0.05), 0.08)
M_FLAME, B_FLAME = emat("Flame", (1.0, 0.45, 0.10), 18.0)
M_FLAMEC, _ = emat("FlameCore", (1.0, 0.80, 0.40), 25.0)
M_HEAT, B_HEAT = mat("HeatLayer", (1.0, 0.4, 0.1), 0.5, emit_rgb=(1.0, 0.38, 0.08), alpha=0.0)
M_HEATC, B_HEATC = mat("HeatCore", (1.0, 0.3, 0.05), 0.5, emit_rgb=(1.0, 0.30, 0.05), alpha=0.0)
M_GHOST, B_GHOST = mat("GhostSpray", (1.0, 0.3, 0.24), 0.3, emit_rgb=RED, alpha=0.0)
M_ARROWC, B_ARROWC = emat("ArrowCyan", CYAN, 0.0)
M_ARROWG, B_ARROWG = emat("ArrowGold", GOLD, 0.0)
M_ARROWR, B_ARROWR = emat("ArrowRed", RED, 0.0)
M_GOLDRING, _ = emat("GoldRing", GOLD, 6.0)
M_SOFA = mat("Sofa", (0.20, 0.27, 0.33), 0.85)[0]
M_WOODF = mat("Furniture", (0.32, 0.20, 0.12), 0.45)[0]
M_BED = mat("Bedding", (0.78, 0.76, 0.72), 0.9)[0]
M_PAPER = mat("Paper", (0.85, 0.82, 0.75), 0.8)[0]
M_ASH = mat("Ash", (0.06, 0.06, 0.06), 0.9)[0]
M_BACK = mat("StudioBack", (0.035, 0.04, 0.05), 0.8)[0]
M_GROUND = mat("Ground", (0.05, 0.06, 0.07), 0.8)[0]
M_WET = mat("WetDot", (0.7, 0.85, 1.0), 0.02)[0]
M_SMOKE = mat("Smoke", (0.30, 0.30, 0.31), 0.9, alpha=0.22)[0]
M_DROP, B_DROP = mat("Drop", (0.85, 0.95, 1.0), 0.05, emit_rgb=(0.7, 0.88, 1.0)); B_DROP.inputs["Emission Strength"].default_value = 1.5
BULB_COLS = {"orange": (1.0, 0.35, 0.05), "red": (0.9, 0.04, 0.03), "yellow": (1.0, 0.8, 0.05), "green": (0.1, 0.8, 0.2), "blue": (0.1, 0.3, 1.0)}

# =====================================================================================================
# (R) two rooms, real scale (cm). Front (-y) open like a dollhouse cutaway. Ceiling at CH, joist bay above, CPVC line along x at y = 0.
# =====================================================================================================
CH = 244.0; DRY_T = 1.3; J_TOP = CH + DRY_T + 23.5; PIPE_Z = CH + DRY_T + 9.0; PIPE_R = 1.7
X0, XP, X1 = -300.0, 300.0, 700.0          # room 1: X0..XP, partition XP..XP+12, room 2: ..X1
Y0, Y1 = -250.0, 250.0
box("RFloor", X0 - 12, X1 + 12, Y0, Y1 + 12, -12, 0, M_FLOOR)
box("RBackWall", X0 - 12, X1 + 12, Y1, Y1 + 12, 0, J_TOP, M_WALL)
box("RLeftWall", X0 - 12, X0, Y0, Y1, 0, J_TOP, M_WALL)
box("RRightWall", X1, X1 + 12, Y0, Y1, 0, J_TOP, M_WALL)
box("RPartition", XP, XP + 12, Y0, Y1, 0, CH, M_WALL)
box("RTopPlate", XP, XP + 12, Y0, Y1, CH, CH + DRY_T + 23.5, M_JOIST)
CEIL = box("RCeiling", X0, X1, Y0, Y1, CH, CH + DRY_T, M_DRY)
box("RSubfloor", X0 - 12, X1 + 12, Y0, Y1 + 12, J_TOP, J_TOP + 2.0, M_SUBFL)
JOISTS = []
xj = X0 + 20
while xj < X1:
    if abs(xj - XP - 6) > 14: JOISTS.append(box(f"RJoist{len(JOISTS)}", xj - 2.0, xj + 2.0, Y0, Y1, CH + DRY_T, J_TOP, M_JOIST))
    xj += 40.6
box("RGround", -1600, 1800, -1600, 1600, -14, -12, M_GROUND)
# baseboards + furniture (no brands, no people)
box("RBaseB", X0, X1, Y1 - 1.5, Y1, 0, 10, M_WOODF)
box("RSofaBase", -260, -60, 150, 240, 0, 42, M_SOFA, bevel=3); box("RSofaBack", -260, -60, 215, 245, 42, 85, M_SOFA, bevel=4)
box("RSofaArmL", -270, -250, 150, 245, 0, 62, M_SOFA, bevel=4); box("RSofaArmR", -70, -50, 150, 245, 0, 62, M_SOFA, bevel=4)
box("RTableTop", -190, -90, -60, 10, 42, 45, M_WOODF, bevel=1); [box(f"RTableLeg{i}", x_ - 2, x_ + 2, y_ - 2, y_ + 2, 0, 42, M_WOODF) for i, (x_, y_) in enumerate([(-186, -56), (-94, -56), (-186, 6), (-94, 6)])]
box("RShelf", 120, 220, 225, 250, 0, 180, M_WOODF, bevel=1)
box("RBedBase", 420, 640, 60, 245, 0, 45, M_WOODF, bevel=2); box("RBedMat", 425, 635, 65, 240, 45, 62, M_BED, bevel=5)
box("RNightstand", 650, 695, 200, 245, 0, 55, M_WOODF, bevel=1)

# the CPVC branch line + drops + three heads
PIPE = cyl("RPipe", PIPE_R, X1 - X0, ((X0 + X1) / 2, 0, PIPE_Z), M_CPVC, seg=24, axis="X")
PIPEW = cyl("RPipeWater", PIPE_R * 0.8, X1 - X0 - 2, ((X0 + X1) / 2, 0, PIPE_Z), M_WATERIN, seg=16, axis="X")
HX1, HX2, HX3 = -120.0, 150.0, 500.0
HEADS = {}
def room_head(name, x):
    """Pendent head at real size under the ceiling: escutcheon, body, frame, bulb, deflector; drop up to the line."""
    rig = empty(name, (x, 0, 0))
    def par(o): o.parent = rig; o.matrix_parent_inverse = Matrix.Identity(4); return o
    par(cyl(name + "Drop", 1.4, PIPE_Z - CH, (0, 0, (PIPE_Z + CH) / 2), M_CPVC, seg=16))
    par(cyl(name + "Tee", 2.3, 4.5, (0, 0, PIPE_Z), M_CPVC, seg=16, axis="X"))
    par(cyl(name + "Esc", 3.6, 0.4, (0, 0, CH - 0.2), M_CHROME, seg=32))
    par(cyl(name + "Body", 1.1, 3.4, (0, 0, CH - 1.9), M_BRASS, seg=16))
    for s_ in (-1, 1): par(curve_obj(name + f"Arm{s_}", [(s_ * 1.0, 0, CH - 3.4), (s_ * 1.15, 0, CH - 4.6), (s_ * 0.55, 0, CH - 6.0)], 0.22, M_BRASS))
    par(cyl(name + "Boss", 0.5, 0.6, (0, 0, CH - 6.1), M_BRASS, seg=12))
    bm_ = mat(name + "BulbMat", (0.9, 0.05, 0.04), 0.1, emit_rgb=(1.0, 0.12, 0.06))
    bulb = par(cyl(name + "Bulb", 0.26, 2.3, (0, 0, CH - 4.65), bm_[0], seg=12))
    defl = par(star_prism(name + "Defl", 1.7, 1.3, 14, CH - 6.6, CH - 6.4, M_DEFL))
    HEADS[name] = {"rig": rig, "bulb": bulb, "bulb_b": bm_[1], "x": x}
    return rig
for nm_, x_ in (("H1", HX1), ("H2", HX2), ("H3", HX3)): room_head(nm_, x_)
HEAD_TIP_Z = CH - 6.5

# ceiling x-ray windows (drywall alpha), pipe water glow, timeline helpers
XRAY = [(c("behind") - 0.1, c("inside") - 0.15), (c("but") - 0.1, c("in3") - 0.1)]
def xray_keys(bsdf, lo=0.12):
    ks = [(0.0, 1.0)]
    for t0, t1 in XRAY: ks += [(t0, 1.0), (t0 + 0.5, lo), (t1 - 0.4, lo), (t1, 1.0)]
    inp = bsdf.inputs["Alpha"]
    for t, v in ks: inp.default_value = v; inp.keyframe_insert("default_value", frame=F(t))
xray_keys(B_DRY)
B_JOIST = next(n for n in M_JOIST.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); xray_keys(B_JOIST, lo=0.18)
glow(B_WATERIN, [(0, 0.3), (c("full") - 0.1, 0.3), (c("full") + 0.3, 1.4), (c("small") - 0.2, 1.4), (c("small") + 0.4, 0.6), (c("but"), 0.6), (DUR, 0.6)])
glow(B_CPVC, [(0, 0.0), (c("pipe") - 0.1, 0.0), (c("pipe") + 0.3, 2.5), (c("full") + 0.2, 0.8), (c("inside"), 0.0), (c("but") - 0.1, 0.0), (c("but") + 0.4, 1.5), (c("in3"), 0.0), (DUR, 0.0)])
ring_burst("RPipeRing", (HX1, -3, PIPE_Z), [c("pushing"), c("all")], R0=2, R1=18, dur=0.6, axis="Y")

# bulbs at room scale: H1's bulb is gone once it shattered (and in the hook's spray preview)
SHATTER = c("shatters")
SPRAY_PREV = (c("water") - 0.05, c("behind") - 0.1)
windows(HEADS["H1"]["bulb"], [(0, SPRAY_PREV[0]), (SPRAY_PREV[1], SHATTER)])
glow(HEADS["H1"]["bulb_b"], [(0, 0.5), (c("fire2"), 0.5), (c("spreads") + 1.0, 4.0), (SHATTER, 6.0)])
for nm_ in ("H2", "H3"):
    b_ = HEADS[nm_]["bulb_b"]; b_.inputs["Emission Color"].default_value = (*CYAN, 1)
    glow(b_, [(0, 0.0), (c("dont") - 0.1, 0.0), (c("dont") + 0.2, 5.0), (c("dont") + 1.0, 0.8), (c("cold") - 0.1, 0.8), (c("cold") + 0.2, 6.0), (c("in3"), 2.0), (DUR, 2.0)])
ring_burst("RHeadRing1", (HX1, -2, HEAD_TIP_Z + 3), [c("its2") - 0.1, c("hot2")], R0=2, R1=22, dur=0.6, m_=M_GOLDRING, axis="Y")
ring_burst("RHeadRing2", (HX2, -2, HEAD_TIP_Z + 3), [c("own") - 0.1], R0=2, R1=22, dur=0.6, axis="Y")
ring_burst("RHeadRing3", (HX3, -2, HEAD_TIP_Z + 3), [c("bulb3") - 0.1, c("cold") + 0.05], R0=2, R1=22, dur=0.6, axis="Y")
ring_burst("ROneRing", (HX1, -2, HEAD_TIP_Z + 3), [c("one2"), c("head3") + 0.2], R0=2, R1=30, dur=0.7, m_=M_GOLDRING, axis="Y")

# ---------- fire in a metal wastebasket under H1 ----------
FIRE_X, FIRE_Y = HX1 + 10, 62.0
BASKET = half_tube("RBasketBack", 13.0, 14.0, 0, 32, M_BASKET, loc=(FIRE_X, FIRE_Y, 0))
bf = half_tube("RBasketFront", 13.0, 14.0, 0, 32, M_BASKET, loc=(FIRE_X, FIRE_Y, 0)); bf.rotation_euler = (0, 0, math.pi)
cyl("RBasketBottom", 14.0, 1.0, (FIRE_X, FIRE_Y, 0.5), M_BASKET, seg=32)
for k in range(6):
    p_ = box(f"RPaper{k}", -6, 6, -4, 4, -0.4, 0.4, M_PAPER); p_.location = (FIRE_X + random.uniform(-6, 6), FIRE_Y + random.uniform(-6, 6), 22 + 2 * k)
    p_.rotation_euler = (random.uniform(-0.8, 0.8), random.uniform(-0.8, 0.8), random.uniform(0, 3))
FIRE_ON = [(SPRAY_PREV[0] - 2.0, SPRAY_PREV[1]), (c("fire2") - 0.1, c("but") + 0.6)]
T_OUT = c("umbrella") + 0.2
def FIRE(t):
    v = 0.0
    if FIRE_ON[0][0] <= t < FIRE_ON[0][1]: v = 0.9
    if FIRE_ON[1][0] <= t < FIRE_ON[1][1]: v = ease((t - c("fire2")) / 1.8) * (1.0 - ease((t - T_OUT) / 1.8))
    return v
FLAMES = []
for k, (dx, dy, rr, hh) in enumerate([(0, 0, 12, 80), (-6, 4, 8, 58), (6, -3, 8, 62), (3, 6, 7, 48), (-4, -6, 7, 52), (0, 0, 5, 95)]):
    o = cyl(f"RFlame{k}", 1.0, 1.0, (0, 0, 0.5), M_FLAMEC if k == 5 else M_FLAME, seg=16, r2=0.0)
    ph = random.uniform(0, 6)
    bake_loc(o, lambda t, dx=dx, dy=dy: Vector((FIRE_X + dx, FIRE_Y + dy, 26)))
    bake_scale(o, lambda t, rr=rr, hh=hh, ph=ph: (lambda s: (max(0.001, rr * s * flicker(t, ph, 0.08)), max(0.001, rr * s * flicker(t, ph + 1, 0.08)), max(0.001, hh * s * flicker(t, ph + 2, 0.18))))(FIRE(t)))
    FLAMES.append(o)
FL_LIGHT, FL_LD = point("RFireLight", (FIRE_X, FIRE_Y, 70), 0.0, (1.0, 0.55, 0.2), radius=20)
bake_scalar(FL_LD, "energy", [6.0e5 * FIRE(t) * flicker(t, 0.3, 0.15) for t in TS])
SPARK_E = disc_mesh("RSparkEmitter", 9.0, M_ASH, (FIRE_X, FIRE_Y, 34))
pm_ = fx.particles(SPARK_E, "sparks", F(c("fire2") + 0.6), F(T_OUT), count=220)
if pm_:
    ps = pm_.particle_system.settings; ps.normal_factor = 160; ps.factor_random = 0.6; ps.particle_size = 0.35; ps.lifetime = 22; ps.effector_weights.gravity = 0.05
SPARK_E.show_instancer_for_render = False; windows(SPARK_E, [(c("fire2"), c("but") + 0.6)])
SMOKE_E = disc_mesh("RSmokeEmitter", 8.0, M_ASH, (FIRE_X, FIRE_Y, 60))
pm_ = fx.particles(SMOKE_E, "dust", F(c("fire2") + 0.3), F(c("but")), count=900)
if pm_:
    ps = pm_.particle_system.settings; ps.normal_factor = 110; ps.factor_random = 0.8; ps.particle_size = 8.0; ps.size_random = 0.8; ps.lifetime = 60
    ps.effector_weights.gravity = 0.0; ps.brownian_factor = 8.0; ps.instance_object.data.materials[0] = M_SMOKE
SMOKE_E.show_instancer_for_render = False; windows(SMOKE_E, [(c("fire2"), c("other") + 0.5)])
# hook: smoke rises from the coffee table past H1, the bulb ignores it
SMOKE_H = disc_mesh("RHookSmoke", 8.0, M_ASH, (HX1 - 15, -25, 46))
cyl("RHookDish", 9.0, 1.2, (HX1 - 15, -25, 45.6), M_ASH, seg=24)
pm_ = fx.particles(SMOKE_H, "dust", F(c("and") - 0.4), F(c("only") - 0.2), count=600)
if pm_:
    ps = pm_.particle_system.settings; ps.normal_factor = 130; ps.factor_random = 1.6; ps.particle_size = 7.0; ps.size_random = 0.8; ps.lifetime = 45
    ps.effector_weights.gravity = 0.0; ps.brownian_factor = 30.0; ps.count = 1400; ps.instance_object.data.materials[0] = M_SMOKE
SMOKE_H.show_instancer_for_render = False; windows(SMOKE_H, [(c("and") - 0.5, c("only"))])
# hot air: plume from the flames up to the ceiling, then the hot layer spreads under the ceiling (core over the fire, faint edge)
PLUME = cyl("RPlume", 1.0, 1.0, (0, 0, 0.5), M_HEAT, seg=32, r2=1.6)
def plume_h(t):
    if FIRE_ON[0][0] <= t < FIRE_ON[0][1]: return 1.0
    return ease((t - c("hot")) / 0.9) * (1.0 - ease((t - T_OUT - 0.5) / 1.5))
PLUME.location = (FIRE_X, FIRE_Y, 70)
bake_scale(PLUME, lambda t: (lambda h: (18 * max(0.02, h), 18 * max(0.02, h), max(0.001, (CH - 72) * h)))(plume_h(t)))
HEAT_O = cyl("RHeatOuter", 1.0, 5.0, (0, 0, -2.5), M_HEAT, seg=48); HEAT_O.location = (FIRE_X, FIRE_Y * 0.3, CH - 0.2)
HEAT_C = cyl("RHeatCore", 1.0, 9.0, (0, 0, -4.5), M_HEATC, seg=48); HEAT_C.location = (FIRE_X, FIRE_Y * 0.3, CH - 0.3)
def spread(t):
    if FIRE_ON[0][0] <= t < FIRE_ON[0][1]: return 1.0
    return ease((t - c("spreads")) / 1.5) * (1.0 - ease((t - T_OUT - 0.6) / 2.0))
bake_scale(HEAT_O, lambda t: (lambda s: (max(0.01, 330 * s), max(0.01, 235 * s), 1))(spread(t)))
bake_scale(HEAT_C, lambda t: (lambda s: (max(0.01, 120 * s), max(0.01, 110 * s), 1))(spread(t)))
for bsdf, a, e in ((B_HEAT, 0.08, 1.2), (B_HEATC, 0.16, 2.5)):
    for inp_name, val in (("Alpha", a), ("Emission Strength", e)): bsdf.inputs[inp_name].default_value = val
windows(PLUME, [FIRE_ON[0], (c("hot") - 0.05, T_OUT + 2.0)])
windows(HEAT_O, [FIRE_ON[0], (c("spreads") - 0.05, T_OUT + 2.6)]); windows(HEAT_C, [FIRE_ON[0], (c("spreads") - 0.05, T_OUT + 2.6)])
beads("RHotAir", [(FIRE_X, FIRE_Y, 75), (FIRE_X, FIRE_Y * 0.5, CH - 12), (FIRE_X + 90, 0, CH - 9), (FIRE_X + 230, 0, CH - 9)], 7, 2.2, M_ARROWR,
      [(c("hot"), c("the12") - 0.05)], 160.0)
glow(B_ARROWR, [(0, 6.0), (DUR, 6.0)])

# ---------- spray at room scale under H1 (hook preview + the real one) and ghost "movie" sprays ----------
SPRAY_ON = [SPRAY_PREV, (c("umbrella") - 0.15, c("in3") - 0.1)]
SPR = umbrella("RSprayShell", 1.6, 120.0, HEAD_TIP_Z - 25, M_SPRAY, (HX1, 0, HEAD_TIP_Z))
bake_scale(SPR, lambda t: (lambda g: (max(0.01, g), max(0.01, g), max(0.01, g)))(max(ease((t - SPRAY_ON[0][0]) / 0.35) if t < SPRAY_ON[0][1] else 0.0, ease((t - SPRAY_ON[1][0]) / 0.35))))
windows(SPR, SPRAY_ON)
SPR_E = hemi("RSprayEmitter", 2.0, M_WATER, (HX1, 0, HEAD_TIP_Z - 0.3))
pm_ = fx.particles(SPR_E, "rain", F(SPRAY_ON[0][0]), F(SPRAY_ON[1][1]), count=6000)
if pm_:
    ps = pm_.particle_system.settings; ps.normal_factor = 380; ps.factor_random = 0.25; ps.particle_size = 0.45; ps.size_random = 0.5; ps.lifetime = 24
    ps.effector_weights.gravity = 1.0; ps.instance_object.data.materials[0] = M_DROP
SPR_E.show_instancer_for_render = False; windows(SPR_E, SPRAY_ON)
GHOSTS = []
for k, x_ in enumerate((HX2, HX3)):
    g = umbrella(f"RGhost{k}", 1.6, 120.0, HEAD_TIP_Z - 25, M_GHOST, (x_, 0, HEAD_TIP_Z)); windows(g, [(c("movies") - 0.1, c("dont") + 0.1)]); GHOSTS.append(g)
bg_ = B_GHOST; bg_.inputs["Alpha"].default_value = 0.0
for t, a, e in [(0, 0.0, 0.0), (c("movies") - 0.1, 0.0, 0.0), (c("movies") + 0.2, 0.3, 3.0), (c("dont") - 0.1, 0.3, 3.0), (c("dont") + 0.1, 0.0, 0.0)]:
    bg_.inputs["Alpha"].default_value = a; bg_.inputs["Alpha"].keyframe_insert("default_value", frame=F(t))
    bg_.inputs["Emission Strength"].default_value = e; bg_.inputs["Emission Strength"].keyframe_insert("default_value", frame=F(t))
# wet floor under H1 after the spray (Geometry Nodes scatter)
M_INVIS = mat("Invisible", (1, 1, 1), 0.5, alpha=0.0)[0]
WETPATCH = disc_mesh("RWetPatch", 110.0, M_INVIS, (HX1, 0, 0.05))
WETDOT = sphere("RWetDot", 1.0, M_WATER, sub=1); WETDOT.scale = (1, 1, 0.12)
fx.scatter(WETPATCH, WETDOT, density=0.03, scale_min=0.3, scale_max=0.9, seed=3)
windows(WETPATCH, [(c("umbrella") + 0.8, DUR)])

# =====================================================================================================
# (H) one pendent head cut in half at 10x, x = HX (1 unit = 1 mm). Ceiling face at z = 60, head points down, deflector at z ~ 6.
# =====================================================================================================
HX = 3000.0
HL = lambda x, y, z: Vector((HX + x, y, z))
# ceiling slab + escutcheon (back half), the drop fitting full of water, brass body with the orifice
box("HCeiling", HX - 90, HX + 90, 0, 80, 60, 73, M_DRY)
box("HCeilingBack", HX - 90, HX + 90, 0, 80, 73, 180, M_JOIST)
half_tube("HEsc", 12.0, 36.0, 58.5, 60.0, M_CHROME, loc=(HX, 0, 0))
half_tube("HFitting", 13.5, 17.0, 60, 150, M_CPVC, loc=(HX, 0, 0))
half_tube("HBodyThread", 5.0, 11.0, 50, 64, M_BRASS, loc=(HX, 0, 0))
half_tube("HBodyHex", 5.0, 13.0, 43, 50, M_BRASS, loc=(HX, 0, 0))
half_tube("HWaterFit", 0.0, 13.3, 64, 150, M_WATERIN, loc=(HX, 0.3, 0))
half_tube("HWaterOrif", 0.0, 4.9, 41.5, 64, M_WATERIN, loc=(HX, 0.3, 0))
# frame arms (whole, in the x-z plane) and the boss with the compression screw
for s_ in (-1, 1):
    curve_obj(f"HArm{s_}", [HL(s_ * 11.5, 0, 44), HL(s_ * 14.0, 0, 34), HL(s_ * 11.0, 0, 20), HL(s_ * 5.5, 0, 11)], 2.3, M_BRASS)
BOSS = cyl("HBoss", 5.5, 5.0, HL(0, 0, 10.5), M_BRASS, seg=24)
SCREW = cyl("HScrew", 2.4, 4.0, HL(0, 0, 14.5), M_CHROME, seg=16)
DEFL = star_prism("HDeflector", 17.0, 12.8, 16, 5.6, 6.9, M_DEFL); DEFL.location = (HX, 0, 0)
cyl("HDeflStem", 2.0, 3.0, HL(0, 0, 7.5), M_BRASS, seg=12)
# the plug (cap + white seal) on the orifice; the bulb under it
PLUG = empty("HPlugRig", HL(0, 0, 39.5))
for o in (cyl("HPlug", 6.5, 2.8, (0, 0, 0), M_PLUG, seg=32), cyl("HSeal", 5.6, 0.7, (0, 0, 1.75), M_SEAL, seg=32)):
    o.parent = PLUG; o.matrix_parent_inverse = Matrix.Identity(4)
BULB = empty("HBulbRig", HL(0, 0, 0))
def bpar(o): o.parent = BULB; o.matrix_parent_inverse = Matrix.Identity(4); return o
BZ0, BZ1, BR = 16.5, 37.5, 2.6
bpar(cyl("HBulbGlass", BR, BZ1 - BZ0 - 3.0, (0, 0, (BZ0 + BZ1) / 2), M_GLASS, seg=32))
bpar(sphere("HBulbCapT", BR, M_GLASS, loc=(0, 0, BZ1 - 1.5), sub=3)); bpar(sphere("HBulbCapB", BR, M_GLASS, loc=(0, 0, BZ0 + 1.5), sub=3))
LIQ = bpar(cyl("HBulbLiquid", BR * 0.82, BZ1 - BZ0 - 3.4, (0, 0, (BZ0 + BZ1) / 2), M_LIQ, seg=32))
bpar(sphere("HLiqCapT", BR * 0.82, M_LIQ, loc=(0, 0, BZ1 - 1.7), sub=3)); bpar(sphere("HLiqCapB", BR * 0.82, M_LIQ, loc=(0, 0, BZ0 + 1.7), sub=3))
BUB = sphere("HBubble", 1.55, M_BUBBLE, loc=(0, -1.0, BZ1 - 3.2), sub=3); bpar(BUB)
T_HEAT = c("heats"); T_GONE = c("gone")
def bub_s(t):
    s = 1.0
    s -= 0.35 * ease((t - c("shrinks")) / 0.6); s -= 0.30 * ease((t - c("shrinks2")) / 0.6); s -= 0.35 * ease((t - (T_GONE - 0.3)) / 0.5)
    s -= 0.05 * ease((t - T_HEAT) / 1.2)
    return max(0.001, s)
bake_scale(BUB, lambda t: (bub_s(t), bub_s(t), bub_s(t)))
bake_loc(BUB, lambda t: Vector((0.25 * math.sin(3 * t), -1.0, BZ1 - 3.2 + 0.8 * (1 - bub_s(t)))))
glow(B_LIQ, [(0, 0.6), (c("red") - 0.1, 0.6), (c("red") + 0.2, 3.0), (c("rated"), 1.0), (T_HEAT - 0.1, 1.0), (T_GONE, 4.0), (c("spikes"), 6.0), (SHATTER, 9.0)])
def jitter(t):
    a = 0.9 * ease((t - c("spikes")) / 0.9) if t < SHATTER else 0.0
    return Vector((HX + a * math.sin(71 * t), a * 0.5 * math.sin(53 * t), 0))
bake_loc(BULB, jitter)
windows(BULB, [(0, SHATTER)])
# pressure + force arrows: water pushing down on the plug (cyan), the bulb pushing back up (gold), liquid pushing out on the glass (red)
DOWN = [arrow(f"HPush{k}", HL(x_, -2, 58), (0, 0, -1), 13, 0.9, M_ARROWC) for k, x_ in enumerate((-8, 0, 8))]
glow(B_ARROWC, [(0, 0.0), (c("pushing") - 0.1, 0.0), (c("pushing") + 0.2, 3.0), (c("the5"), 3.0), (c("holding") + 0.2, 1.5), (c("inside") - 0.2, 1.5), (c("inside"), 0.0),
                (c("nowhere") - 0.1, 0.0), (c("nowhere") + 0.2, 3.0), (SHATTER + 0.05, 3.0), (SHATTER + 0.15, 0.0), (c("water3") - 0.25, 0.0), (c("water3") - 0.1, 3.0), (c("slams") + 0.2, 3.0), (c("slams") + 0.35, 0.0), (DUR, 0.0)])
for o in DOWN: windows(o, [(c("pushing") - 0.15, c("inside")), (c("water3") - 0.2, c("slams") + 0.3)])
UP = arrow("HBraceUp", HL(0, -4.5, 17), (0, 0, 1), 20, 0.8, M_ARROWG)
windows(UP, [(c("bulb2") - 0.15, c("inside"))])
glow(B_ARROWG, [(0, 0.0), (c("bulb2") - 0.1, 0.0), (c("bulb2") + 0.2, 3.0), (DUR, 3.0)])
OUTA = [arrow(f"HOut{k}", HL(math.cos(a_) * 3.4, -3.0, 22 + 4 * k), (math.cos(a_), 0, 0), 5.5, 0.45, M_ARROWC) for k, a_ in enumerate((0, math.pi, 0, math.pi, 0, math.pi))]
for o in OUTA: windows(o, [(c("nowhere") - 0.1, SHATTER)])
glow(B_PLUG, [(0, 0.0), (c("small") - 0.1, 0.0), (c("plug") + 0.1, 5.0), (c("is4"), 1.0), (c("bulb2") + 0.4, 0.0), (DUR, 0.0)])
glow(B_BRASS, [(0, 0.0), (DUR, 0.0)])
glow(B_DEFL, [(0, 0.0), (c("toothed") - 0.1, 0.0), (c("deflector") + 0.1, 5.0), (c("throws") + 0.6, 0.6), (c("spray") + 0.3, 0.0), (DUR, 0.0)])
ring_burst("HPressRing", HL(0, -3, (BZ0 + BZ1) / 2), [c("pressure") + 0.1, c("spikes")], R0=3, R1=16, dur=0.45, m_=M_REDRING, axis="Y")
ring_burst("HShatterRing", HL(0, -3, (BZ0 + BZ1) / 2), [SHATTER], R0=3, R1=40, dur=0.5, m_=M_GOLDRING, axis="Y")
# shards: kinematic burst for 0.12 s, then rigid bodies falling onto the deflector and the boss
SHARDS = []
rs = random.Random(7)
for k in range(16):
    a_ = rs.uniform(0, 2 * math.pi); z_ = rs.uniform(BZ0 + 1, BZ1 - 1)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=0, radius=1.7)
    for v in bm.verts: v.co = Vector((v.co.x * rs.uniform(0.4, 1.4), v.co.y * rs.uniform(0.2, 0.6), v.co.z * rs.uniform(0.6, 2.0)))
    o = mesh_obj(f"HShard{k}", bm, M_SHARDR if k % 2 == 0 else M_SHARD)
    p0 = HL(math.cos(a_) * BR * 0.9, math.sin(a_) * BR * 0.9, z_); v0 = Vector((math.cos(a_), math.sin(a_) * 0.6 - 0.3, rs.uniform(-0.2, 0.5))) * rs.uniform(25, 45)
    o.rotation_euler = (rs.uniform(0, 3), rs.uniform(0, 3), rs.uniform(0, 3))
    bake_loc(o, lambda t, p0=p0, v0=v0: p0 + v0 * clamp01((t - SHATTER) / 0.12) * 0.3)
    SHARDS.append(o)
fx.rigid(SHARDS, passive=[DEFL, BOSS], mass=0.02, friction=0.4, bounce=0.3)
try: scene.rigidbody_world.time_scale = 0.35          # slow-motion shards at 10x scale
except Exception as e: print("[fx] rigid time_scale skipped", e)
for o in SHARDS: windows(o, [(SHATTER, c("the17") + 3.0)])
T_KIN = SHATTER + 0.13
for o in SHARDS:
    try:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_KIN)); linearize(o)
    except Exception as e: print("[fx] shard kinematic key skipped", e)
# the plug drops out (pushed aside by the first water) and tumbles past the deflector edge
T_DROP = c("drops")
def plug_loc(t):
    u = t - T_DROP
    if u <= 0: return HL(0, 0, 39.5)
    return HL(min(60.0, 40.0 * u + 30 * u * u), -4.0 * u, 39.5 - 0.5 * 981 * u * u)
bake_loc(PLUG, plug_loc)
PLUG.rotation_mode = "XYZ"; bake(PLUG, "rotation_euler", 1, [max(0.0, t - T_DROP) * 9.0 for t in TS])
windows(PLUG, [(0, T_DROP + 0.9)])
# the water column from the orifice onto the deflector, then the umbrella of spray + droplets
T_JET = c("water3") - 0.15; T_SLAM = c("slams")
COL = cyl("HJet", 4.6, 1.0, (0, 0, -0.5), M_WATER, seg=24); COL.location = HL(0, 0, 41.5)
bake_scale(COL, lambda t: (1, 1, max(0.001, 34.5 * ease((t - T_JET) / max(0.05, T_SLAM - T_JET)))))
windows(COL, [(T_JET, DUR)])
HSPR = umbrella("HSprayShell", 14.0, 150.0, 120.0, M_SPRAY, HL(0, 0, 6.0))
bake_scale(HSPR, lambda t: (lambda g: (max(0.01, 0.1 + 0.9 * g), max(0.01, 0.1 + 0.9 * g), max(0.01, g)))(ease((t - T_SLAM) / 0.5)))
windows(HSPR, [(T_SLAM, DUR)])
HSPR_E = hemi("HSprayEmitter", 15.0, M_WATER, HL(0, 0, 5.0))
pm_ = fx.particles(HSPR_E, "rain", F(T_SLAM), FRAMES, count=5000)
if pm_:
    ps = pm_.particle_system.settings; ps.normal_factor = 260; ps.factor_random = 0.3; ps.particle_size = 0.9; ps.size_random = 0.6; ps.lifetime = 30
    ps.effector_weights.gravity = 1.0; ps.instance_object.data.materials[0] = M_DROP
HSPR_E.show_instancer_for_render = False; windows(HSPR_E, [(T_SLAM, DUR)])
ring_burst("HSlamRing", HL(0, -2, 6.5), [T_SLAM], R0=4, R1=40, dur=0.5, axis="Z")
# Mantaflow: one short shot of the jet hitting the deflector (laptop bake only; cloud stills keep the glass jet + shell)
FL_DOM = box("HFluidDomain", HX - 160, HX + 160, -160, 160, -150, 42, M_WATER)
FL_IN = cyl("HFluidInflow", 4.0, 3.0, HL(0, 0, 40.0), M_WATER, seg=16); FL_IN.hide_render = True
fx.fluid_domain(FL_DOM, FL_IN, eff=[DEFL, BOSS], res=96, start=F(T_SLAM - 0.3), end=F(T_SLAM + 3.0), cache_dir=os.path.join(HERE, "cache_fluid"))
windows(FL_DOM, [(T_SLAM, T_SLAM + 2.9)])
if not FLUID_BAKE: FL_DOM.animation_data_clear(); FL_DOM.hide_render = True; FL_DOM.hide_viewport = True
else: windows(HSPR, [(T_SLAM + 2.9, DUR)])
box("HBack", HX - 600, HX + 600, 160, 164, -400, 400, M_BACK)

# =====================================================================================================
# (B) five bulbs, one of each common colour, x = BX (1 unit = 1 mm): the red one steps forward on "Red".
# =====================================================================================================
BX = 6000.0
BULBS5 = {}
for k, (nm_, rgb) in enumerate(BULB_COLS.items()):
    rig = empty(f"B{nm_}", (BX + (k - 2) * 16, 0, 0))
    mm_, bb_ = mat(f"BLiq_{nm_}", rgb, 0.1, emit_rgb=rgb); bb_.inputs["Transmission Weight"].default_value = 0.5
    for o in (cyl(f"B{nm_}G", BR, 18, (0, 0, 30), M_GLASS, seg=32), sphere(f"B{nm_}T", BR, M_GLASS, loc=(0, 0, 39), sub=3), sphere(f"B{nm_}B", BR, M_GLASS, loc=(0, 0, 21), sub=3),
              cyl(f"B{nm_}L", BR * 0.82, 18, (0, 0, 30), mm_, seg=32), sphere(f"B{nm_}LT", BR * 0.82, mm_, loc=(0, 0, 38.8), sub=3), sphere(f"B{nm_}LB", BR * 0.82, mm_, loc=(0, 0, 21.2), sub=3),
              sphere(f"B{nm_}Bub", 1.4, M_BUBBLE, loc=(0, -0.4, 37), sub=3)):
        o.parent = rig; o.matrix_parent_inverse = Matrix.Identity(4)
    BULBS5[nm_] = (rig, bb_)
    if nm_ == "red":
        bake_loc(rig, lambda t, x0=rig.location.x: Vector((x0, -10 * ease((t - c("red")) / 0.4), 2 * ease((t - c("red")) / 0.4))))
        glow(bb_, [(0, 0.8), (c("red") - 0.1, 0.8), (c("red") + 0.25, 5.0), (DUR, 5.0)])
    else:
        glow(bb_, [(0, 0.8), (c("red") - 0.1, 0.8), (c("red") + 0.3, 0.15), (DUR, 0.15)])
box("BTable", BX - 300, BX + 300, -300, 160, -3, 0, M_BACK); box("BBack", BX - 300, BX + 300, 160, 164, -300, 300, M_BACK)
ring_burst("BRedRing", (BX, -12, 30), [c("red") + 0.05, c("fiftyfive")], R0=4, R1=26, dur=0.55, m_=M_REDRING, axis="Y")

# =====================================================================================================
# world + lights
# =====================================================================================================
fx.hdri("interior", strength=0.6, show_background=False)
area("RKey", (-150, -520, 380), 300, 2.2e6, (1.0, 0.95, 0.88), (0, 0, 120))
area("RFill", (550, -500, 300), 300, 1.0e6, (0.82, 0.88, 1.0), (300, 0, 120))
area("RCeilBounce", (200, -150, 40), 400, 3.0e5, (1.0, 0.96, 0.9), (200, 0, 244))
area("RWindow2", (500, -300, 200), 200, 4.0e5, (0.85, 0.9, 1.0), (500, 0, 150))
area("HKey", (HX - 160, -260, 160), 240, 2.5e5, (1.0, 0.94, 0.86), (HX, 0, 30))
area("HFill", (HX + 200, -200, 20), 200, 1.0e5, (0.75, 0.85, 1.0), (HX, 0, 30))
area("HRim", (HX, 120, 40), 120, 6.0e4, (1.0, 1.0, 1.0), (HX, 0, 30))
area("BKey", (BX - 120, -220, 140), 200, 1.6e5, (1.0, 0.94, 0.86), (BX, 0, 30))
area("BRim", (BX, 140, 60), 160, 8.0e4, (1.0, 1.0, 1.0), (BX, 0, 30))
fx.glare(threshold=1.0, strength=0.4, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
H1T = (HX1, 0, CH - 3)
SHOTS = [
    (0.0, (-92, -62, 198), (HX1, 0, 238), 30),                                               # hook: the living room, push in to the head on the ceiling
    (c("tiny") - 0.15, (-108, -38, 212), (HX1, 0, 239), 30),
    (c("tiny") - 0.15, (HX + 45, -175, 34), (HX, 0, 30), 40, "cut"),                          # H: the head, a tiny glass bulb
    (c("and") - 0.2, (HX + 35, -150, 32), (HX, 0, 30), 42),
    (c("and") - 0.2, (-10, -330, 140), (HX1 + 20, 0, 190), 30, "cut"),                        # R: smoke rises past the head, nothing happens
    (c("only") - 0.2, (-30, -300, 160), (HX1 + 10, 0, 205), 30),
    (c("only") - 0.2, (HX + 14, -85, 27), (HX, 0, 27), 48, "cut"),                            # H: only heat (bulb glows)
    (c("water") - 0.2, (HX + 10, -78, 27), (HX, 0, 27), 50),
    (c("water") - 0.2, (-10, -390, 110), (HX1, 20, 120), 28, "cut"),                          # R: preview, spray over the flames
    (c("behind") - 0.2, (-30, -350, 120), (HX1, 20, 130), 28),
    (c("behind") - 0.2, (30, -330, 170), (-40, 0, 255), 24, "cut"),                           # R: x-ray ceiling, the water-filled pipe
    (c("pushing") - 0.2, (0, -260, 200), (HX1, 0, 250), 26),
    (c("pushing") - 0.2, (HX + 40, -165, 62), (HX, 0, 55), 38, "cut"),                        # H section: water pushes on the plug
    (c("plug") - 0.3, (HX + 30, -150, 50), (HX, 0, 45), 40),
    (c("bulb2") - 0.3, (HX + 30, -160, 34), (HX, 0, 30), 40),
    (c("inside") - 0.15, (HX + 30, -160, 34), (HX, 0, 30), 40),
    (c("inside") - 0.15, (HX + 9, -72, 29), (HX, 0, 27), 50, "cut"),                          # H: inside the glass, liquid + bubble
    (c("red") - 0.2, (HX + 6, -64, 28), (HX, 0, 27), 52),
    (c("red") - 0.2, (BX + 25, -190, 45), (BX, 0, 30), 40, "cut"),                            # B: five bulbs, red steps forward
    (c("when") - 0.15, (BX + 8, -120, 36), (BX, -8, 31), 44),
    (c("when") - 0.15, (70, -430, 120), (FIRE_X, FIRE_Y, 95), 28, "cut"),                     # R: a fire starts in the wastebasket
    (c("hot") - 0.1, (50, -420, 130), (FIRE_X, 10, 150), 28),
    (c("spreads") - 0.1, (60, -440, 80), (HX1 + 60, 0, 215), 22),                             # the hot layer spreads across the ceiling
    (c("the12") - 0.15, (60, -440, 80), (HX1 + 60, 0, 215), 22),
    (c("the12") - 0.15, (HX + 9, -72, 29), (HX, 0, 27), 50, "cut"),                           # H: liquid heats, bubble shrinks
    (c("now") - 0.2, (HX + 6, -60, 28), (HX, 0, 27), 54),
    (c("spikes") - 0.1, (HX + 7, -66, 28), (HX, 0, 26), 52),
    (c("the17") - 0.15, (HX + 7, -66, 28), (HX, 0, 26), 52),
    (c("the17") - 0.15, (HX + 70, -230, 25), (HX, 0, 10), 36, "cut"),                         # H: plug drops, jet hits the deflector
    (c("deflector") - 0.3, (HX + 40, -150, 15), (HX, 0, 6), 38),
    (c("it4") - 0.2, (HX + 40, -150, 15), (HX, 0, 6), 38),
    (c("it4") - 0.2, (HX + 90, -330, -10), (HX, 0, -20), 32, "cut"),                          # H wide: the umbrella of spray
    (c("umbrella") - 0.2, (HX + 70, -300, -10), (HX, 0, -25), 32),
    (c("umbrella") - 0.2, (-10, -390, 110), (HX1, 20, 120), 28, "cut"),                       # R: spray over the fire, fire goes out
    (c("but") - 0.2, (-20, -370, 115), (HX1, 20, 125), 28),
    (c("but") - 0.2, (40, -800, 150), (40, 0, 170), 24, "cut"),                               # R wide x-ray: the other heads
    (c("each") - 0.2, (60, -640, 190), (60, 0, 220), 24),
    (c("in2") - 0.2, (60, -640, 190), (60, 0, 220), 24),
    (c("in2") - 0.2, (-60, -330, 170), (HX1, 0, 205), 28, "cut"),                             # R: one head does the job
    (c("one3") - 0.2, (-40, -320, 175), (HX1, 0, 210), 28),
    (c("one3") - 0.2, (330, -360, 140), (400, 0, 200), 28, "cut"),                            # R: one room away, bulbs stay cold
    (c("cold") + 0.2, (470, -260, 150), (HX3, 0, 215), 30),
    (c("in3") - 0.15, (472, -245, 152), (HX3, 0, 217), 30),
    (c("in3") - 0.15, (200, -1250, 520), (200, 0, 120), 26, "cut"),                           # R outside: the whole cutaway home
    (c("is8") - 0.2, (200, -1150, 460), (200, 0, 125), 26),
    (c("is8") - 0.2, (HX2 + 6, -48, 175), (HX2, 0, CH - 3), 40, "cut"),                     # CTA: looking up at a head, slow pull back
    (DUR, (HX2 + 20, -150, 135), (HX2, 0, CH - 8), 34),
]
SHOTS.sort(key=lambda s: s[0])
cam_loc, cam_tgt, cam_lens = [], [], []
for t in TS:
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    l0, g0, n0 = Vector(SHOTS[k][1]), Vector(SHOTS[k][2]), SHOTS[k][3]
    if k + 1 < len(SHOTS) and not (len(SHOTS[k + 1]) > 4 and SHOTS[k + 1][4] == "cut"):
        t0_, t1 = SHOTS[k][0], SHOTS[k + 1][0]
        u = ease((t - t0_) / (t1 - t0_)) if t1 > t0_ else 1.0
        l0, g0, n0 = l0.lerp(Vector(SHOTS[k + 1][1]), u), g0.lerp(Vector(SHOTS[k + 1][2]), u), n0 + (SHOTS[k + 1][3] - n0) * u
    cam_loc.append(l0); cam_tgt.append(g0); cam_lens.append(n0)
for ax in range(3):
    bake(cam, "location", ax, [v[ax] for v in cam_loc]); bake(TGT, "location", ax, [v[ax] for v in cam_tgt])
bake_scalar(cam_d, "lens", cam_lens)
cam_d.dof.use_dof = True; cam_d.dof.focus_object = TGT
bake_scalar(cam_d, "dof.aperture_fstop", [max(5.6, min(22.0, 0.05 * (cl - ct).length)) for cl, ct in zip(cam_loc, cam_tgt)])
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
if "--no-rigid-bake" in ARGS: print("[fx] bake_rigid deferred")
else: fx.bake_rigid(max(1, F(SHATTER) - 3), min(FRAMES, F(c("the17") + 3.2)))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)
else: print("[fx] bake_fluid deferred to the laptop (--bake-fluid): the jet on the deflector at ~46-49 s; cloud stills use the glass jet + spray shell")

# ================= export =================
AP = {"r_h1": (HX1, 0, HEAD_TIP_Z + 2), "r_h2": (HX2, 0, HEAD_TIP_Z + 2), "r_h3": (HX3, 0, HEAD_TIP_Z + 2), "r_pipe": (HX1 + 60, 0, PIPE_Z), "r_fire": (FIRE_X, FIRE_Y, 60),
      "r_ceiling": (HX1 + 140, 0, CH - 2), "r_partition": (XP + 6, -200, 150),
      "h_plug": (HX + 6.5, 0, 39.5), "h_bulb": (HX + BR, 0, 27), "h_bubble": (HX + 1.6, 0, BZ1 - 3.2), "h_screw": (HX + 2.4, 0, 14.5), "h_deflector": (HX + 17, 0, 6.2),
      "h_water": (HX + 8, 0, 100), "h_frame": (HX + 14, 0, 34), "b_red": (BX, -10, 41)}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "smoke": round(c("and") - 0.4, 3), "fire": round(c("fire2"), 3), "fire_prev": round(FIRE_ON[0][0], 3),
          "spray_prev": round(SPRAY_PREV[0], 3), "bubble": [round(c("shrinks"), 3), round(c("shrinks2"), 3), round(T_GONE - 0.3, 3)], "spike": round(c("spikes"), 3),
          "shatter": round(SHATTER, 3), "plug_drop": round(T_DROP, 3), "jet": round(T_JET, 3), "slam": round(T_SLAM, 3), "spray": round(SPRAY_ON[1][0], 3),
          "fire_out": round(T_OUT, 3), "ghost": [round(c("movies") - 0.1, 3), round(c("dont") + 0.1, 3)], "red_step": round(c("red"), 3)}
json.dump({"fps": FPS, "frames": FRAMES, "duration": DUR, "vo_offset": VO, "cues": C, "events": events, "anchors": anchors},
          open(os.path.join(HERE, "timeline.json"), "w"))
print("EVENTS", events, "DUR", DUR, "FRAMES", FRAMES)
save = arg("--save")
if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
out = arg("--out", os.path.join(HERE, "checks"))
if not os.path.isabs(out): out = os.path.join(HERE, out)
fx.upgrade(os.path.join(HERE, "upgrade.json"))
if "--stills" in ARGS:
    os.makedirs(out, exist_ok=True)
    r.resolution_percentage = int(arg("--pct", "25"))
    import time
    for fr in [int(x) for x in arg("--stills").split(",")]:
        for wf in range(max(1, fr - int(arg("--warm", "0"))), fr): scene.frame_set(wf)      # particles need consecutive frames
        scene.frame_set(fr); r.filepath = os.path.join(out, f"still_{fr:04d}.png")
        t0 = time.time(); bpy.ops.render.render(write_still=True); print("STILL", fr, round(time.time() - t0, 1))
if "--anim" in ARGS:
    if "--range" in ARGS: scene.frame_start, scene.frame_end = [int(x) for x in arg("--range").split(",")]
    r.filepath = os.path.join(out, "f_"); bpy.ops.render.render(animation=True)
