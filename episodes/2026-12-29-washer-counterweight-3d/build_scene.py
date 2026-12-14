# Why your washing machine has a block of concrete inside (3d-104): "Your washing machine is carrying a block of concrete, and it's there on purpose."
# Stations: (R) a laundry room at the origin, real scale (1 unit = 1 cm): tile floor, plaster walls, a dryer, shelf, basket; one front-load washer whose
#   cabinet goes x-ray: base frame, outer tub hanging on two springs (top) and braced by two dampers (bottom), stainless drum with lifters, door + gasket,
#   two concrete counterweights bolted to the tub (an arc block on top, an arc block under the door). The towels end up as one heavy lump; the lump yanks
#   the tub (cyan force arrow), a light tub slams the cabinet and the washer walks; blocks fly in and bolt on; the drum rocks to spread the load; a bolt
#   works loose, the top block cracks (rigid shards), banging + walking.
# (S) studio at x = SX: two open test rigs side by side (light tub vs tub + concrete, same yank); a concrete block dropped on the floor (rigid + dust +
#   gravel scatter); a hollow plastic block that fills with water (Mantaflow short shot, laptop bake).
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
random.seed(104)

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

# ---------- extra helpers ----------
def arc_prism(name, r0, r1, a0, a1, y0, y1, m_, seg=24):
    """Arc block around the Y axis (the tub axis): radii r0..r1, angles a0..a1 (deg, from +X toward +Z), from y0 to y1."""
    bm = bmesh.new(); A = [math.radians(a0 + (a1 - a0) * i / seg) for i in range(seg + 1)]
    pts = [(r1 * math.cos(a), r1 * math.sin(a)) for a in A] + [(r0 * math.cos(a), r0 * math.sin(a)) for a in reversed(A)]
    f_ = [bm.verts.new((x, y0, z)) for x, z in pts]; b_ = [bm.verts.new((x, y1, z)) for x, z in pts]; n = len(pts)
    bm.faces.new(f_); bm.faces.new(b_[::-1])
    for i in range(n): bm.faces.new([f_[i], b_[i], b_[(i + 1) % n], f_[(i + 1) % n]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.5, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    return mesh_obj(name, bm, m_)
def helix_pts(r, L, turns, n=160):
    return [(r * math.cos(2 * math.pi * turns * i / n), L * i / n, r * math.sin(2 * math.pi * turns * i / n)) for i in range(n + 1)]
def tube_y(name, r, depth, cy, m_, seg=64, r2=None, back_cap=False):
    """Open tube along Y (no front cap, optional back cap), centred at y = cy."""
    bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth); vs = res["verts"]
    bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-90), 3, "X")); bmesh.ops.translate(bm, verts=vs, vec=(0, cy, 0))
    if back_cap:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / seg), cy + depth / 2, r * math.sin(2 * math.pi * i / seg))) for i in range(seg)]; bm.faces.new(ring)
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.6)
    o = mesh_obj(name, bm, m_)
    try: o.data.shade_smooth()
    except Exception: pass
    return o
def par(o, p):
    o.parent = p; o.matrix_parent_inverse = Matrix.Identity(4); return o
def stretch(o, target, L0):
    k = o.constraints.new("STRETCH_TO"); k.target = target; k.rest_length = L0; k.volume = "NO_VOLUME"; k.keep_axis = "PLANE_X"; return k
def bsdf_of(m_): return next(n for n in m_.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def alpha_keys(bsdf, ks):
    inp = bsdf.inputs["Alpha"]
    for t, v in ks: inp.default_value = v; inp.keyframe_insert("default_value", frame=F(t))

# ---------- materials ----------
M_TILE = pbr("granite_tile", 1.5, 0.2, "Tile")
M_WALL = pbr("painted_plaster_wall", 1.0, 0.15, "Plaster")
M_CONC = pbr("brushed_concrete", 3.0, 0.45, "Concrete", bright=0.8); B_CONC = bsdf_of(M_CONC); B_CONC.inputs["Emission Color"].default_value = (*GOLD, 1)
M_FRAME = pbr("metal_plate", 2.0, 0.3, "Frame")
M_STUDIO = pbr("concrete_floor_worn_001", 0.5, 0.3, "StudioFloor", bright=0.35)
M_ENAMEL, B_ENAMEL = mat("Enamel", (0.90, 0.90, 0.91), 0.22)
M_PANEL = mat("ControlPanel", (0.10, 0.11, 0.12), 0.3)[0]
M_TUB, B_TUB = mat("OuterTub", (0.50, 0.52, 0.55), 0.45)
M_DRUM, B_DRUM = mat("Drum", (0.80, 0.82, 0.85), 0.18, 1.0)
M_RUBBER = mat("Rubber", (0.05, 0.05, 0.055), 0.6)[0]
M_CHROME = mat("Chrome", (0.92, 0.93, 0.95), 0.08, 1.0)[0]
m_, nt_, b_ = new_mat("Glass"); b_.inputs["Base Color"].default_value = (0.92, 0.96, 1.0, 1); b_.inputs["Roughness"].default_value = 0.03
b_.inputs["Transmission Weight"].default_value = 1.0; b_.inputs["IOR"].default_value = 1.5; M_GLASS = m_
M_SPRING, B_SPRING = mat("Spring", (0.55, 0.55, 0.57), 0.3, 1.0, emit_rgb=GOLD)
M_DAMP, B_DAMP = mat("Damper", (0.12, 0.12, 0.13), 0.45, emit_rgb=CYAN)
M_TOWEL = mat("Towel", (0.22, 0.45, 0.72), 0.95)[0]; M_TOWEL2 = mat("Towel2", (0.86, 0.78, 0.60), 0.95)[0]
M_LUMP, B_LUMP = mat("Lump", (0.70, 0.22, 0.18), 0.92, emit_rgb=RED)
M_BOLT, B_BOLT = mat("Bolt", (0.75, 0.76, 0.78), 0.25, 1.0, emit_rgb=RED)
M_CRACK, B_CRACK = emat("Crack", RED, 0.0)
M_ARROWC, B_ARROWC = emat("ArrowCyan", CYAN, 0.0)
M_GOLDRING, _ = emat("GoldRing", GOLD, 6.0)
M_PLASTIC, B_PLASTIC = mat("HollowPlastic", (0.86, 0.90, 0.95), 0.12, emit_rgb=CYAN, alpha=0.32)
M_FILL, B_FILL = mat("FillWater", (0.35, 0.65, 1.0), 0.05, emit_rgb=(0.3, 0.6, 1.0), alpha=0.75); B_FILL.inputs["Emission Strength"].default_value = 0.6
M_WATER = mat("Water", (0.75, 0.88, 1.0), 0.04, emit_rgb=(0.6, 0.85, 1.0))[0]
M_DROP, B_DROP = mat("Drop", (0.85, 0.95, 1.0), 0.05, emit_rgb=(0.7, 0.88, 1.0)); B_DROP.inputs["Emission Strength"].default_value = 1.5
M_WOODF = mat("Shelf", (0.42, 0.30, 0.18), 0.5)[0]
M_BOTTLE = mat("Bottle", (0.20, 0.55, 0.65), 0.35)[0]; M_BOTTLE2 = mat("Bottle2", (0.92, 0.55, 0.20), 0.35)[0]
M_BASKET = mat("Basket", (0.85, 0.85, 0.82), 0.6)[0]
M_BACK = mat("StudioBack", (0.035, 0.04, 0.05), 0.8)[0]
M_GROUND = mat("Ground", (0.05, 0.06, 0.07), 0.8)[0]
M_DUST = mat("Dust", (0.55, 0.53, 0.50), 0.9, alpha=0.35)[0]
M_INVIS = mat("Invisible", (1, 1, 1), 0.5, alpha=0.0)[0]

# =====================================================================================================
# timing (all cues are words of the take)
# =====================================================================================================
T_PREV = (c("without") - 0.05, c("behind") - 0.05)            # hook preview: no concrete, the washer shakes and walks
T_FLY0, T_BOLT = c("makers") - 0.05, c("bolt") + 0.15         # blocks fly in and land
T_LOOSE, T_CRACK = c("bolt2"), c("cracks") + 0.1
T_ROCK = (c("rocks"), c("and9"))
T_SPLIT = c("spread2")
STUDIO = [(c("same") - 0.05, c("the15") - 0.05), (c("why") - 0.05, c("if") - 0.05), (c("that2") - 0.05, c("follow") - 0.05)]
T_DROP = c("why") + 0.15

# spin speed (rev/s, visual: real spin is up to ~1,200 rpm) and imbalance amplitude (cm, before the cabinet clamps it)
def omega_room(t):
    if t < c("behind") - 0.05: return 1.4
    if t < c("whips"): return 0.0
    if t < c("a3") - 0.05: return 1.6 * ease((t - c("whips")) / 0.8)
    if t < c("so2") - 0.05: return 1.6
    if t < c("the15") - 0.05: return 0.0
    if t < c("if") - 0.05: return 1.6
    if t < c("stops"): return 1.4
    if t < c("tries"): return 1.4 * (1 - ease((t - c("stops")) / 0.5))
    if t < c("follow") - 0.05: return 1.6 * ease((t - c("tries")) / 0.8) if t < c("but") else 1.6
    return 1.2
def amp_room(t):
    if t < T_PREV[0]: return 0.5
    if t < T_PREV[1]: return 7.0 * ease((t - T_PREV[0]) / 0.4)
    if t < c("whips"): return 0.0
    if t < c("a3") - 0.05: return 2.2 * ease((t - c("whips")) / 1.2)
    if t < c("so2") - 0.05: return 7.0
    if t < c("the15") - 0.05: return 0.0
    if t < c("if") - 0.05: return 0.6
    if t < c("stops"): return 2.0
    if t < c("tries"): return 0.0
    if t < c("but") - 0.05: return 0.4
    if t < T_CRACK: return 0.6
    if t < c("loud") - 0.05: return 0.6 + 2.0 * ease((t - T_CRACK) / 0.8)
    if t < c("follow") - 0.05: return 7.0
    return 0.4
CLX, CLZ = 4.0, 2.6          # clearance tub <-> cabinet (x), tub <-> base (z)
_phi, PHI = 0.0, []
for t in TS: PHI.append(_phi); _phi += 2 * math.pi * omega_room(t) / FPS
def phi_room(t):
    i = min(len(TS) - 1, max(0, int(round(t * FPS))))
    p = PHI[i]
    if T_ROCK[0] <= t < T_ROCK[1]: p += 1.0 * math.sin(2 * math.pi * (t - T_ROCK[0]) / 1.1) * env(t, T_ROCK[0], T_ROCK[1], 0.3, 0.3)
    return p
def u_of(p): return Vector((-math.sin(p), 0.0, -math.cos(p)))       # direction from the drum axis to the lump
def off_room(t):
    u = u_of(phi_room(t)) * amp_room(t)
    x, z = max(-CLX, min(CLX, u.x)), max(-CLZ, min(CLZ, u.z))
    if c("hangs") - 0.05 <= t < c("springs"): z += 0.7 * math.sin(2 * math.pi * (t - c("hangs")) / 0.7) * env(t, c("hangs"), c("springs"), 0.2, 0.3)
    if c("so") - 0.05 <= t < c("now"): x += 1.4 * math.sin(2 * math.pi * (t - c("so")) / 1.3) * env(t, c("so"), c("now"), 0.2, 0.3)
    return Vector((x, 0.0, z))
def banging(t): u = u_of(phi_room(t)) * amp_room(t); return abs(u.x) > CLX or u.z < -CLZ
def walk_room(t):
    """Cabinet offset when the washer walks (preview, light tub, failure); resets on the next cut."""
    v = Vector((0, 0, 0)); yaw = 0.0
    for t0, t1, dx in ((c("shake"), T_PREV[1], -24.0), (c("walk"), c("so2") - 0.05, -32.0), (c("starts"), c("that2") - 0.05, -20.0)):
        if t0 <= t < t1:
            p = clamp01((t - t0) / max(0.5, (t1 - t0)))
            v = Vector((dx * p, -0.25 * abs(dx) * p, 0)); yaw = math.radians(2.0) * math.sin(9 * t)
    if banging(t): v += Vector((0.35 * math.sin(40 * t), 0, 0.2 * abs(math.sin(31 * t))))
    return v, yaw

# =====================================================================================================
# washer builder (cm): cabinet 60 x 60 x 87, front at y = -30, tub axis along y, tub centre z = 44
# =====================================================================================================
TZ, TR = 44.0, 24.0
def build_washer(name, origin, cabinet=True):
    W = {}
    cab = empty(name + "Cab", origin); W["cab"] = cab
    par(box(name + "Base", -29, 29, -29, 29, 2, 5, M_FRAME, bevel=0.4), cab)
    for i, (x_, y_) in enumerate([(-25, -25), (25, -25), (-25, 25), (25, 25)]): par(cyl(name + f"Foot{i}", 2.2, 2.0, (x_, y_, 1.0), M_RUBBER, seg=16), cab)
    if cabinet:
        pan = []
        pan.append(box(name + "SideL", -30, -29.2, -30, 30, 2, 85, M_ENAMEL, bevel=0.3)); pan.append(box(name + "SideR", 29.2, 30, -30, 30, 2, 85, M_ENAMEL, bevel=0.3))
        pan.append(box(name + "Back", -30, 30, 29.2, 30, 2, 85, M_ENAMEL)); pan.append(box(name + "Top", -30.3, 30.3, -30.6, 30.3, 85, 87, M_ENAMEL, bevel=0.6))
        fp = box(name + "Front", -30, 30, -30.6, -29.8, 2, 77, M_ENAMEL, bevel=0.3)
        hole = cyl(name + "FrontHole", 17.8, 6, (0, -30.2, TZ), M_ENAMEL, seg=64, axis="Y")
        bo = fp.modifiers.new("Hole", "BOOLEAN"); bo.object = hole; bo.operation = "DIFFERENCE"; bpy.context.view_layer.objects.active = fp
        try: bpy.ops.object.modifier_apply(modifier=bo.name)
        except Exception as e: print("boolean apply", e)
        bpy.data.objects.remove(hole); pan.append(fp)
        for o in pan: par(o, cab)
        par(box(name + "Panel", -30, 30, -30.8, -29.8, 77, 85, M_PANEL, bevel=0.4), cab)
        par(cyl(name + "Knob", 2.8, 1.6, (14, -31.4, 81), M_CHROME, seg=32, axis="Y"), cab)
        par(box(name + "Drawer", -27, -12, -31.0, -30.6, 78.5, 83.5, M_ENAMEL, bevel=0.3), cab)
        ring_ = torus(name + "DoorRing", 17.5, 2.4, M_CHROME); ring_.rotation_euler = (math.radians(90), 0, 0); ring_.location = (0, -32.0, TZ); par(ring_, cab)
        gl = sphere(name + "DoorGlass", 15.5, M_GLASS, loc=(0, -31.5, TZ)); gl.scale = (1, 0.28, 1); par(gl, cab); W["glass"] = gl
        W["panels"] = pan
    else:
        for i, (x_, y_) in enumerate([(-28, -28), (28, -28), (-28, 28), (28, 28)]): par(box(name + f"Post{i}", x_ - 1.2, x_ + 1.2, y_ - 1.2, y_ + 1.2, 5, 86, M_FRAME), cab)
        par(box(name + "TopBarL", -29, 29, 6, 10, 84, 87, M_FRAME), cab); par(box(name + "TopBarF", -29, 29, -29, -25, 84, 87, M_FRAME), cab)
    tub = empty(name + "Tub", (0, 0, TZ), cab); W["tub"] = tub
    W["shell"] = par(tube_y(name + "Shell", TR, 40, -2, M_TUB, back_cap=True), tub)
    par(disc_with_holes(name + "TubFront", TR, 0.8, [(0, 0, 17.2)], M_TUB), tub).rotation_euler = (math.radians(90), 0, 0); bpy.data.objects[name + "TubFront"].location = (0, -21.6, 0)
    par(tube_y(name + "Gasket", 17.0, 8.5, -26.0, M_RUBBER, seg=48, r2=17.6), tub)
    for i, a in enumerate((25, 155)):                                           # spring lugs on top of the tub
        par(box(name + f"Lug{i}", -1.5, 1.5, 6, 10, -1, 2, M_TUB), tub).location = (TR * math.cos(math.radians(a)) * 0.95, 0, TR * math.sin(math.radians(a)) * 0.95)
    drum = empty(name + "Drum", (0, 0, 0), tub); drum.rotation_mode = "XYZ"; W["drum"] = drum
    par(tube_y(name + "DrumWall", 21.5, 35, -2, M_DRUM, back_cap=True), drum)
    for k in range(3):
        a = 2 * math.pi * k / 3
        lf = box(name + f"Lifter{k}", -2.2, 2.2, -19, 15, -21.6, -18.2, M_DRUM, bevel=0.6); lf.rotation_euler = (0, a, 0); par(lf, drum)
    lump = sphere(name + "Lump", 1.0, M_LUMP, loc=(0, -6, -14.5), sub=3); lump.scale = (9, 10, 6.5); par(lump, drum); W["lump"] = lump
    W["blobs"] = []
    for k in range(4):
        a = 2 * math.pi * k / 4
        b = sphere(name + f"Blob{k}", 1.0, M_TOWEL if k % 2 else M_TOWEL2, loc=(-15.5 * math.sin(a), -6, -15.5 * math.cos(a)), sub=2); b.scale = (6, 8, 4); b.rotation_euler = (0, a, 0)
        par(b, drum); W["blobs"].append(b)
    top = arc_prism(name + "TopBlock", TR - 0.3, TR + 6.5, 58, 122, -16, 12, M_CONC); par(top, tub); W["top"] = top
    front = arc_prism(name + "FrontBlock", 17.6, TR + 1.0, 215, 325, -27.5, -22.2, M_CONC); par(front, tub); W["front"] = front
    W["bolts"] = []
    for k, (bx, by) in enumerate([(-9, -11), (9, -11), (-9, 7), (9, 7)]):
        b = cyl(name + f"BoltT{k}", 1.3, 1.2, (0, 0, 0), M_BOLT, seg=6); b.location = (bx, by, TR + 7.0); par(b, top); W["bolts"].append(b)
    for k, a in enumerate((240, 270, 300)):
        b = cyl(name + f"BoltF{k}", 1.3, 1.2, (0, 0, 0), M_BOLT, seg=6, axis="Y"); b.location = (21 * math.cos(math.radians(a)), -28.2, 21 * math.sin(math.radians(a))); par(b, front)
        W["bolts"].append(b)
    # springs (cabinet top -> tub top lugs) and dampers (base -> tub bottom), stretched to anchors on the tub
    W["springs"], W["dampers"] = [], []
    for s_ in (-1, 1):
        top_pt = Vector((s_ * 22.0, 8.0, 84.0)); att = empty(name + f"SprAtt{s_}", (s_ * TR * 0.86, 8.0, TR * 0.45 + 3), tub)
        L0 = (top_pt - (Vector((0, 0, TZ)) + att.location)).length
        sp = curve_obj(name + f"Spring{s_}", helix_pts(1.8, L0, 9), 0.32, M_SPRING); sp.location = top_pt; par(sp, cab); stretch(sp, att, L0); W["springs"].append(sp)
        par(cyl(name + f"SprHook{s_}", 0.6, 3, (s_ * 22.0, 8.0, 85.0), M_FRAME, seg=8), cab)
        bot = Vector((s_ * 14.0, 0.0, 5.0)); att2 = empty(name + f"DmpAtt{s_}", (s_ * 9.0, 0.0, -TR + 1.0), tub)
        L1 = ((Vector((0, 0, TZ)) + att2.location) - bot).length
        d = empty(name + f"Damper{s_}", bot, cab); stretch(d, att2, L1)
        body = cyl(name + f"DmpBody{s_}", 1.7, L1 * 0.6, (0, L1 * 0.3, 0), M_DAMP, seg=20, axis="Y"); par(body, d)
        rod = cyl(name + f"DmpRod{s_}", 0.7, L1 * 0.5, (0, L1 * 0.75, 0), M_CHROME, seg=12, axis="Y"); par(rod, d)
        W["dampers"].append((d, body, rod))
    return W

# =====================================================================================================
# (R) laundry room
# =====================================================================================================
box("RFloor", -260, 300, -320, 40, -2, 0, M_TILE)
box("RBackWall", -260, 300, 34, 46, 0, 260, M_WALL)
box("RLeftWall", -272, -260, -320, 46, 0, 260, M_WALL)
box("RBaseB", -260, 300, 32.5, 34, 0, 10, M_WOODF)
box("RGround", -2000, 2000, -2000, 2000, -6, -2, M_GROUND)
WR = build_washer("R", (0, 0, 0), cabinet=True)
DRY = box("RDryer", 34, 94, -30, 30, 2, 87, M_ENAMEL, bevel=0.6); box("RDryerPanel", 34, 94, -30.8, -29.8, 77, 85, M_PANEL, bevel=0.4)
dr_ = torus("RDryerDoor", 18, 2.2, M_CHROME); dr_.rotation_euler = (math.radians(90), 0, 0); dr_.location = (64, -31.2, 44)
box("RShelf", -40, 100, 10, 33, 150, 153, M_WOODF, bevel=0.5)
for i, (x_, m__) in enumerate([(-28, M_BOTTLE), (-12, M_BOTTLE2), (8, M_BOTTLE), (60, M_BOTTLE2)]): box(f"RBottle{i}", x_, x_ + 11, 16, 27, 153, 178 - 3 * i, m__, bevel=1.5)
box("RBasketB", -150, -90, -60, -20, 0, 32, M_BASKET, bevel=2)
for i in range(4): sphere(f"RBasketTowel{i}", 1.0, M_TOWEL if i % 2 else M_TOWEL2, loc=(-140 + 14 * i, -40 + 4 * (i % 2), 33)).scale = (11, 13, 5)

# x-ray: cabinet panels (most of the video), tub + drum (whenever we look inside)
XR_CAB = [(c("block") - 0.1, c("follow") - 0.05)]
ks = [(0.0, 1.0)]
for t0, t1 in XR_CAB: ks += [(t0, 1.0), (t0 + 0.5, 0.1), (t1 - 0.05, 0.1), (t1, 1.0)]
alpha_keys(B_ENAMEL, ks)
alpha_keys(B_TUB, [(0, 1.0), (c("the4") - 0.1, 1.0), (c("the4") + 0.4, 0.28), (c("follow") - 0.1, 0.28), (c("follow"), 1.0)])
windows(WR["glass"], [(0, c("now") - 0.1), (c("follow") - 0.05, DUR)])         # door glass off while we look inside
IN_L, IN_LD = point("RDrumLight", (0, -14, 0), 0.0, (0.85, 0.92, 1.0), radius=6.0); par(IN_L, WR["tub"])
glow_l = [(0, 0.0), (c("now") - 0.1, 0.0), (c("now") + 0.3, 1.0), (c("follow") - 0.1, 1.0), (c("follow"), 0.0)]
for t_, v_ in glow_l: IN_LD.energy = 400.0 * v_; IN_LD.keyframe_insert("energy", frame=F(t_))
alpha_keys(B_DRUM, [(0, 1.0), (c("now") - 0.1, 1.0), (c("now") + 0.4, 0.45), (c("follow") - 0.1, 0.45), (c("follow"), 1.0)])

# motion: cabinet walk, tub offset, drum angle
cab_v = [walk_room(t) for t in TS]
for ax in range(3): bake(WR["cab"], "location", ax, [v[0][ax] for v in cab_v])
WR["cab"].rotation_mode = "XYZ"; bake(WR["cab"], "rotation_euler", 2, [v[1] for v in cab_v])
offs = [Vector((0, 0, TZ)) + off_room(t) for t in TS]
for ax in range(3): bake(WR["tub"], "location", ax, [v[ax] for v in offs])
bake(WR["drum"], "rotation_euler", 1, [phi_room(t) for t in TS])

# towels drop into the drum (world objects that end inside the drum), then one heavy lump; later the drum spreads it into four blobs
TOWELS = []
for k in range(5):
    tw = sphere(f"RTowelIn{k}", 1.0, M_TOWEL if k % 2 else M_TOWEL2, sub=2); tw.scale = (6, 7, 4)
    t0 = c("load") + 0.15 * k; p0 = Vector((-8 + 4 * k, -75, 52 + 3 * (k % 2))); p1 = Vector((-6 + 3 * k, -6, TZ - 12 + 2 * (k % 3)))
    bake_loc(tw, lambda t, t0=t0, p0=p0, p1=p1: p0.lerp(p1, ease((t - t0) / 0.7)) + Vector((0, 0, 9 * math.sin(math.pi * clamp01((t - t0) / 0.7)))))
    windows(tw, [(t0, c("one") + 0.2)]); TOWELS.append(tw)
bake_scale(WR["lump"], lambda t: Vector((9, 10, 6.5)) * max(0.02, pop(t, c("one"), 0.3)))
windows(WR["lump"], [(c("one"), T_SPLIT)])
for k, b in enumerate(WR["blobs"]):
    windows(b, [(T_SPLIT, c("follow") - 0.05)])
glow(B_LUMP, [(0, 0.0), (c("heavy") - 0.1, 0.0), (c("heavy") + 0.2, 3.0), (c("whips"), 0.6), (c("too"), 0.6), (c("big") + 0.1, 3.5), (T_SPLIT, 0.0), (DUR, 0.0)])

# concrete lifecycle: shown in the hook, gone for the "why" build-up, flies in on "makers ... bolt", top block cracks later
windows(WR["top"], [(0, T_PREV[0]), (T_FLY0, T_CRACK)])
windows(WR["front"], [(0, T_PREV[0]), (T_FLY0, DUR)])
bake_loc(WR["top"], lambda t: Vector((0, 0, 70 * (1 - ease((t - T_FLY0) / (T_BOLT - T_FLY0))))) if T_FLY0 - 0.1 < t < T_BOLT + 0.1 else Vector((0, 0, 0)))
bake_loc(WR["front"], lambda t: Vector((0, -70 * (1 - ease((t - T_FLY0 - 0.15) / (T_BOLT - T_FLY0))), 0)) if T_FLY0 - 0.1 < t < T_BOLT + 0.3 else Vector((0, 0, 0)))
for b in WR["bolts"]:
    base_ = b.location.copy(); axz = b.name.startswith("RBoltT")
    def bl(t, base_=base_, axz=axz):
        d = 3.0 * (1 - ease((t - c("straight")) / 0.45))
        return base_ + (Vector((0, 0, d)) if axz else Vector((0, -d, 0)))
    bake_loc(b, bl)
    b.rotation_mode = "XYZ"; bake(b, "rotation_euler", 2 if axz else 1, [6 * math.pi * (1 - ease((t - c("straight")) / 0.45)) for t in TS])
LOOSE = WR["bolts"][5]                       # the middle front bolt works loose
lb0 = LOOSE.location.copy()
bake_loc(LOOSE, lambda t: lb0 + Vector((0, -3.0 * (1 - ease((t - c("straight")) / 0.45)), 0)) if t < T_LOOSE else lb0 + Vector((0, -2.6 * ease((t - T_LOOSE) / 0.9), 0)))
bake(LOOSE, "rotation_euler", 1, [6 * math.pi * (1 - ease((t - c("straight")) / 0.45)) if t < T_LOOSE else -4 * math.pi * ease((t - T_LOOSE) / 0.9) for t in TS])
glow(B_BOLT, [(0, 0.0), (T_LOOSE - 0.1, 0.0), (T_LOOSE + 0.2, 0.0), (DUR, 0.0)])
M_BOLTR, B_BOLTR = mat("BoltLoose", (0.75, 0.76, 0.78), 0.25, 1.0, emit_rgb=RED); LOOSE.data.materials[0] = M_BOLTR
glow(B_BOLTR, [(0, 0.0), (T_LOOSE - 0.1, 0.0), (T_LOOSE + 0.2, 5.0), (c("that2") - 0.1, 5.0), (c("that2"), 0.0), (DUR, 0.0)])
glow(B_CONC, [(0, 0.0), (c("block") - 0.1, 0.0), (c("block") + 0.2, 0.35), (c("purpose") + 0.4, 0.15), (T_PREV[0], 0.0),
              (c("concrete2") - 0.1, 0.0), (c("concrete2") + 0.2, 0.35), (c("pounds") + 0.4, 0.35), (c("same") + 0.2, 0.0), (c("heavier") - 0.1, 0.0), (c("heavier") + 0.2, 0.4), (c("the15") - 0.1, 0.2), (c("the15"), 0.0),
              (c("concrete3") - 0.1, 0.0), (c("concrete3") + 0.2, 0.3), (c("if"), 0.0), (DUR, 0.0)])
# crack lines on the top block, then the block breaks into rigid shards that fall down the tub
for k, (x0_, x1_) in enumerate([(-12, 3), (-2, 13), (-6, 8)]):
    cr = box(f"RCrack{k}", x0_, x1_, -1.0 + 6 * (k - 1), -0.4 + 6 * (k - 1), TR + 6.4, TR + 6.9, M_CRACK); cr.rotation_euler = (0, 0, math.radians(18 * (k - 1))); par(cr, WR["top"])
glow(B_CRACK, [(0, 0.0), (c("cracks") - 0.15, 0.0), (c("cracks") + 0.05, 9.0), (T_CRACK, 9.0)])
def tub_world(t): v, _ = walk_room(t); return v + Vector((0, 0, TZ)) + off_room(t)
TW = tub_world(T_CRACK)
SHARDS = []
for i in range(4):
    for j in range(3):
        a0 = 60 + 15 * i; a1 = a0 + 14.2
        sh = arc_prism(f"RShard{i}{j}", TR + 0.2, TR + 6.3, a0, a1, -16 + 9.3 * j, -16 + 9.3 * j + 9.0, M_CONC, seg=3)
        sh.location = TW; sh.rotation_euler = (random.uniform(-0.03, 0.03), random.uniform(-0.03, 0.03), 0)
        SHARDS.append(sh)
fx.rigid(SHARDS, passive=[WR["shell"]], mass=0.6, friction=0.5, bounce=0.25)
for sh in SHARDS: windows(sh, [(T_CRACK, c("that2") - 0.05)])
BASE_PASSIVE = [o for o in WR["cab"].children if o.name == "RBase"]
fx.rigid([], passive=BASE_PASSIVE + [bpy.data.objects["RFloor"]], mass=1.0)
try:
    WR["shell"].rigid_body.kinematic = True
    for o in BASE_PASSIVE: o.rigid_body.kinematic = True
    for o in SHARDS:
        o.rigid_body.kinematic = True; o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.rigid_body.kinematic = False; o.keyframe_insert("rigid_body.kinematic", frame=F(T_CRACK + 0.2)); linearize(o)
except Exception as e: print("[fx] shard kinematic skipped", e)

# cyan "yank" arrow from the drum axis toward the lump (in front of the tub face), gold rings on springs/dampers, red rings where the tub slams
def arrow_for(name, W_, phi_fn, wins, L=19.0):
    a = arrow(name, (0, 0, 0), (0, 0, 1), L, 0.9, M_ARROWC); a.rotation_mode = "XYZ"; a.rotation_quaternion = (1, 0, 0, 0)
    par(a, W_["tub"]); a.location = (0, -29.0, 0)
    bake(a, "rotation_euler", 1, [phi_fn(t) + math.pi for t in TS]); windows(a, wins); return a
ARROW_R = arrow_for("RYank", WR, phi_room, [(c("yanks") - 0.25, c("a3") - 0.05), (c("too") - 0.1, c("stops") + 0.3)])
glow(B_ARROWC, [(0, 6.0), (DUR, 6.0)])
glow(B_SPRING, [(0, 0.0), (c("springs") - 0.1, 0.0), (c("springs") + 0.2, 3.0), (c("and2") + 0.3, 0.3), (c("springs2") - 0.1, 0.3), (c("springs2") + 0.2, 3.0), (c("cabinet2"), 0.0), (DUR, 0.0)])
glow(B_DAMP, [(0, 0.0), (c("dampers") - 0.1, 0.0), (c("dampers") + 0.2, 3.0), (c("so") + 0.3, 0.3), (c("dampers2") - 0.1, 0.3), (c("dampers2") + 0.2, 3.0), (c("cabinet2"), 0.0), (DUR, 0.0)])
BANGS, prev = [], False
for t in TS:
    b = banging(t) and (T_PREV[0] < t < T_PREV[1] or c("a3") < t < c("so2") or c("loud") < t < c("that2"))
    if b and not prev and (not BANGS or t - BANGS[-1] > 0.28): BANGS.append(round(t, 3))
    prev = b
ring_burst("RBangRing", (0, -31, TZ), BANGS[::2][:18], R0=6, R1=34, dur=0.35, m_=M_REDRING, axis="Y")
ring_burst("RStillRing", (0, -32, TZ), [c("still"), c("fault") - 0.1], R0=10, R1=30, dur=0.6, axis="Y")
ring_burst("RFiftyRing", (0, -10, TZ + TR + 4), [c("fiftyfive")], R0=4, R1=30, dur=0.6, m_=M_GOLDRING, axis="Z")

# dust from the feet while the washer walks (particles)
FEET_E = disc_mesh("RFeetDust", 30.0, M_INVIS, (0, -10, 0.3)); par(FEET_E, WR["cab"])
pm_ = fx.particles(FEET_E, "dust", F(c("shake")), F(c("that2")), count=500)
if pm_:
    ps = pm_.particle_system.settings; ps.normal_factor = 25; ps.factor_random = 1.2; ps.particle_size = 0.45; ps.size_random = 0.7; ps.lifetime = 30
    ps.effector_weights.gravity = 0.05; ps.instance_object.data.materials[0] = M_DUST
FEET_E.show_instancer_for_render = False
windows(FEET_E, [(c("shake"), T_PREV[1]), (c("walk"), c("so2") - 0.05), (c("starts"), c("that2") - 0.05)])
ROOM_OBJS = [o for o in scene.objects if o.name.startswith("R") and o.type in ("MESH", "CURVE") and o.parent is None and not o.name.startswith(("RShard", "RTowelIn"))]

# =====================================================================================================
# (S) studio at x = SX: rigs (light vs heavy), concrete drop, hollow plastic block
# =====================================================================================================
SX = 900.0
box("SFloor", SX - 400, SX + 400, -400, 200, -1, 0, M_STUDIO)
box("SBack", SX - 400, SX + 400, 200, 210, 0, 500, M_BACK)
WL = build_washer("SL", (SX - 34, 0, 0), cabinet=False)
WH = build_washer("SH", (SX + 34, 0, 0), cabinet=False)
for o in tuple(WL["bolts"]) + (WL["top"], WL["front"]) + tuple(WL["blobs"]) + tuple(WH["blobs"]): bpy.data.objects.remove(o)      # light rig: no concrete
M_TUBS, B_TUBS = mat("OuterTubStudio", (0.50, 0.52, 0.55), 0.45, alpha=0.3); M_DRUMS = mat("DrumStudio", (0.80, 0.82, 0.85), 0.18, 1.0, alpha=0.45)[0]
for W_ in (WL, WH):
    W_["shell"].data.materials[0] = M_TUBS
    for o in W_["drum"].children:
        if "DrumWall" in o.name or "Lifter" in o.name: o.data.materials[0] = M_DRUMS
S0, S1 = STUDIO[0]
_ps, PHS = 0.0, []
for t in TS: PHS.append(_ps); _ps += 2 * math.pi * (1.6 if S0 - 0.5 < t < S1 + 0.5 else 0.0) / FPS
phi_s = lambda t: PHS[min(len(TS) - 1, int(round(t * FPS)))]
for W_, A in ((WL, 7.0), (WH, 0.8)):
    def so(t, A=A):
        u = u_of(phi_s(t)) * A * ease((t - S0) / 0.5); return Vector((max(-CLX, min(CLX, u.x)), 0, TZ + max(-CLZ, min(CLZ, u.z))))
    vals = [so(t) for t in TS]
    for ax in range(3): bake(W_["tub"], "location", ax, [v[ax] for v in vals])
    bake(W_["drum"], "rotation_euler", 1, [phi_s(t) for t in TS])
    arrow_for(W_["cab"].name + "Yank", W_, phi_s, [(S0 + 0.3, S1)])
    windows(W_["cab"], [STUDIO[0]])
glow(B_CONC, [])  # (concrete glow keys above also light the heavy rig's blocks)
# concrete block drop (rigid) + dust + gravel scatter
BLOCK = box("SDropBlock", -18, 18, -11, 11, -7, 7, M_CONC, bevel=0.8); BLOCK.location = (SX, -20, 62)
FLOORP = box("SDropFloor", SX - 120, SX + 120, -120, 80, -1, 0, M_INVIS)
fx.rigid([BLOCK], passive=[FLOORP], mass=25.0, friction=0.8, bounce=0.05)
windows(BLOCK, [STUDIO[1]])
try:
    BLOCK.rigid_body.kinematic = True; BLOCK.keyframe_insert("rigid_body.kinematic", frame=1)
    BLOCK.rigid_body.kinematic = False; BLOCK.keyframe_insert("rigid_body.kinematic", frame=F(T_DROP)); linearize(BLOCK)
except Exception as e: print("[fx] block kinematic skipped", e)
T_IMPACT = T_DROP + math.sqrt(2 * 55 / 981.0)
DUST_E = disc_mesh("SDropDust", 22.0, M_INVIS, (SX, -20, 0.5))
pm_ = fx.particles(DUST_E, "dust", F(T_IMPACT), F(T_IMPACT + 0.25), count=400)
if pm_:
    ps = pm_.particle_system.settings; ps.normal_factor = 70; ps.factor_random = 1.5; ps.particle_size = 0.35; ps.size_random = 0.8; ps.lifetime = 40
    ps.effector_weights.gravity = 0.15; ps.instance_object.data.materials[0] = M_DUST
DUST_E.show_instancer_for_render = False; windows(DUST_E, [STUDIO[1]])
GRAVP = disc_mesh("SGravelPatch", 70.0, M_INVIS, (SX, -20, 0.05))
M_GRAVEL = mat("Gravel", (0.30, 0.29, 0.27), 0.8)[0]
GRAV = sphere("SGravel", 1.0, M_GRAVEL, sub=1); GRAV.scale = (0.8, 0.6, 0.45)
fx.scatter(GRAVP, GRAV, density=0.012, scale_min=0.3, scale_max=1.0, seed=7)
windows(GRAVP, [STUDIO[1]])
ring_burst("SDropRing", (SX, -20, 1.0), [T_IMPACT], R0=10, R1=42, dur=0.5, m_=M_GOLDRING, axis="Z")
# hollow plastic block that fills with water once it's in the home (Mantaflow short shot on the laptop; animated level in the cloud)
PB = empty("SPlastic", (SX, -10, 0))
for nm_, b_ in (("Bot", (-20, 20, -10, 10, 0, 1.2)), ("Top", (-20, 20, -10, 10, 14.8, 16)), ("L", (-20, -18.8, -10, 10, 0, 16)), ("Rt", (18.8, 20, -10, 10, 0, 16)),
                ("F", (-20, 20, -10, -8.8, 0, 16)), ("Bk", (-20, 20, 8.8, 10, 0, 16))):
    par(box("SPl" + nm_, *b_, M_PLASTIC, bevel=0.3), PB)
par(cyl("SPlCap", 2.2, 2.0, (12, 0, 17), M_PLASTIC, seg=24), PB)
FILL = box("SPlWater", -18.6, 18.6, -8.6, 8.6, 0, 13.4, M_FILL); par(FILL, PB); FILL.location = (0, 0, 1.3)
T_F0, T_F1 = c("filled") - 0.1, c("home") + 0.4
bake_scale(FILL, lambda t: (1, 1, max(0.01, ease((t - T_F0) / (T_F1 - T_F0)))))
SPOUT = cyl("SSpout", 1.4, 6, (SX + 12, -10, 28), M_CHROME, seg=24)
HOSE = curve_obj("SHose", [(SX + 12, -10, 31), (SX + 12, -10, 50), (SX + 30, -5, 80), (SX + 60, 20, 160)], 1.2, M_RUBBER)
SP_E = disc_mesh("SSpoutE", 1.2, M_INVIS, (SX + 12, -10, 24.8), down=True)
pm_ = fx.particles(SP_E, "rain", F(T_F0 - 0.2), F(T_F1), count=1500)
if pm_:
    ps = pm_.particle_system.settings; ps.normal_factor = 60; ps.factor_random = 0.1; ps.particle_size = 0.35; ps.lifetime = 10; ps.instance_object.data.materials[0] = M_DROP
SP_E.show_instancer_for_render = False
for o in (PB, SPOUT, SP_E): windows(o, [STUDIO[2]])
windows(SPOUT, [(c("gets") - 0.1, STUDIO[2][1])]); windows(HOSE, [(c("gets") - 0.1, STUDIO[2][1])]); windows(SP_E, [(c("gets") - 0.1, STUDIO[2][1])])
bake_scale(PB, lambda t: (lambda s: (s, s, s))(max(0.02, pop(t, STUDIO[2][0] + 0.05, 0.3))))
glow(B_PLASTIC, [(0, 0.0), (c("plastic") - 0.1, 0.0), (c("plastic") + 0.2, 2.0), (c("block3") + 0.4, 0.2), (DUR, 0.2)])
FL_DOM = box("SFluidDomain", SX - 18.6, SX + 18.6, -18.6, -1.4, 1.3, 28, M_INVIS); FL_DOM.display_type = "WIRE"
FL_IN = sphere("SFluidInflow", 1.0, M_INVIS, loc=(SX + 12, -10, 22), sub=1)
fx.fluid_domain(FL_DOM, FL_IN, eff=[], res=64, start=F(T_F0), end=F(T_F1 + 0.5), cache_dir=os.path.join(HERE, "cache_fluid"))
FL_DOM.hide_render = not FLUID_BAKE; FL_IN.hide_render = True
if FLUID_BAKE: FILL.hide_render = True

# =====================================================================================================
# light + world
# =====================================================================================================
fx.hdri("interior", strength=0.55, show_background=False)
area("RKey", (-140, -190, 190), 160, 1.6e5, (1.0, 0.95, 0.88), (0, 0, 45))
area("RFill", (160, -170, 90), 140, 5.0e4, (0.80, 0.88, 1.0), (0, 0, 45))
area("RTopL", (0, -20, 230), 120, 6.0e4, (1.0, 0.97, 0.92), (0, 0, 0))
area("RInner", (0, -60, 44), 30, 2.0e3, (0.75, 0.88, 1.0), (0, 0, 44))
area("SKey", (SX - 180, -260, 200), 220, 2.4e5, (1.0, 0.94, 0.86), (SX, 0, 40))
area("SRim", (SX, 160, 120), 200, 1.0e5, (1.0, 1.0, 1.0), (SX, 0, 40))
area("SFill", (SX + 220, -200, 60), 180, 6.0e4, (0.75, 0.85, 1.0), (SX, 0, 40))
fx.glare(threshold=1.0, strength=0.4, size=7)

# =====================================================================================================
# camera (shots: (t, loc, target, lens[, "cut"]))
# =====================================================================================================
cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
TGT = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(TGT)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = TGT; tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
cam_d.clip_start = 0.5; cam_d.clip_end = 60000
SHOTS = [
    (0.0, (-95, -190, 105), (0, 0, 52), 30),                                                    # hook: the washer in the laundry room, push in
    (c("block") - 0.1, (-62, -140, 96), (0, 0, 56), 30),                                        # cabinet goes x-ray: the concrete on the tub
    (T_PREV[0] - 0.05, (-40, -100, 98), (0, 0, 64), 32),
    (T_PREV[0], (-120, -235, 105), (-20, 0, 45), 28, "cut"),                                    # preview: no concrete, shakes + walks
    (T_PREV[1], (-128, -228, 100), (-28, 0, 45), 28),
    (T_PREV[1], (-120, -135, 80), (0, 0, 46), 30, "cut"),                                       # x-ray: the drum hangs
    (c("springs") - 0.15, (-100, -115, 88), (0, 0, 55), 30),
    (c("springs") - 0.15, (-125, -70, 104), (0, 6, 70), 32, "cut"),                               # springs from the top
    (c("and2") - 0.1, (-118, -66, 100), (0, 6, 68), 32),
    (c("and2") - 0.1, (-85, -55, 26), (0, 0, 16), 32, "cut"),                                   # dampers from below
    (c("so") - 0.1, (-82, -58, 28), (0, 0, 17), 32),
    (c("so") - 0.1, (-75, -150, 70), (0, 0, 46), 30, "cut"),                                    # it can float
    (c("now") - 0.1, (-70, -140, 70), (0, 0, 46), 30),
    (c("now") - 0.1, (-24, -125, 66), (0, -10, 44), 34, "cut"),                                 # towels go in, one heavy lump
    (c("whips") - 0.1, (-20, -112, 62), (0, -10, 44), 36),
    (c("yanks") - 0.3, (-20, -108, 60), (0, -10, 44), 36),
    (c("yanks") - 0.3, (-85, -140, 64), (0, 0, 44), 30, "cut"),                                 # the yank moves the tub
    (c("a3") - 0.1, (-80, -135, 62), (0, 0, 44), 30),
    (c("a3") - 0.1, (-120, -235, 105), (-20, 0, 45), 28, "cut"),                                # light tub: slams, walks
    (c("so2") - 0.1, (-130, -228, 100), (-30, 0, 45), 28),
    (c("so2") - 0.1, (-100, -160, 100), (0, 0, 50), 30, "cut"),                                  # concrete flies in and bolts on
    (c("same") - 0.1, (-88, -145, 96), (0, 0, 49), 31),
    (c("same") - 0.1, (SX, -275, 66), (SX, 0, 46), 28, "cut"),                                  # studio: same yank, light vs heavy
    (c("the15") - 0.1, (SX, -262, 64), (SX, 0, 46), 28),
    (c("the15") - 0.1, (-95, -135, 62), (0, 0, 42), 30, "cut"),                                 # springs + dampers soak up the rest
    (c("why") - 0.1, (-85, -125, 60), (0, 0, 42), 30),
    (c("why") - 0.1, (SX + 55, -170, 55), (SX, -20, 14), 34, "cut"),                            # heavy and cheap: the block drops
    (c("if") - 0.1, (SX + 45, -150, 48), (SX, -20, 12), 35),
    (c("if") - 0.1, (-26, -122, 64), (0, -10, 44), 34, "cut"),                                  # too big: stops, rocks, spreads
    (c("that") - 0.1, (-50, -135, 68), (0, -6, 44), 32),
    (c("but") - 0.1, (-70, -150, 70), (0, 0, 44), 30),
    (c("but") - 0.1, (-34, -78, 26), (0, -26, 22), 38, "cut"),                                  # a bolt works loose
    (c("or") - 0.1, (-30, -72, 26), (0, -26, 22), 38),
    (c("or") - 0.1, (-46, -66, 108), (0, 0, 74), 34, "cut"),                                    # the block cracks
    (c("loud") - 0.1, (-44, -64, 104), (0, 0, 72), 34),
    (c("loud") - 0.1, (-120, -235, 105), (-20, 0, 45), 28, "cut"),                              # banging, walking
    (c("that2") - 0.1, (-130, -228, 100), (-26, 0, 45), 28),
    (c("that2") - 0.1, (SX + 40, -150, 52), (SX, -10, 12), 34, "cut"),                           # hollow plastic block fills with water
    (c("follow") - 0.1, (SX + 30, -135, 46), (SX, -10, 10), 35),
    (c("follow") - 0.1, (-70, -175, 92), (0, 0, 46), 30, "cut"),                                   # CTA: the washer, slow pull back
    (DUR, (-115, -260, 118), (0, 0, 48), 30),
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
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 8; scene.cycles.transparent_max_bounces = 24; scene.cycles.volume_bounces = 0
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
else: fx.bake_rigid(max(1, F(T_DROP) - 3), min(FRAMES, F(c("that2")) + 2))
if FLUID_BAKE: fx.bake_fluid(FL_DOM)
else: print("[fx] bake_fluid deferred to the laptop (--bake-fluid): water filling the hollow plastic block ~70-72 s; cloud stills use the animated water box")

# ---------- export cues (hero_from_scene.py stops here) ----------
# ================= export =================
def wp(o, off=(0, 0, 0)): return lambda t: o.matrix_world @ Vector(off)
AP = {"r_drum": wp(WR["tub"], (0, -20, 12)), "r_tub": wp(WR["tub"], (-TR, -4, 6)), "r_springL": wp(WR["springs"][0], (0, 6, 0)), "r_damperL": wp(WR["dampers"][0][0], (0, 6, 0)),
      "r_lump": wp(WR["lump"]), "r_top": wp(WR["top"], (0, -4, TR + 6)), "r_front": wp(WR["front"], (0, -28, -21)), "r_bolt": wp(LOOSE), "r_cabinet": wp(WR["cab"], (-30, -30, 70)),
      "r_door": wp(WR["cab"], (0, -32, TZ + 18)), "s_light": wp(WL["tub"], (0, -24, TR + 10)), "s_heavy": wp(WH["tub"], (0, -24, TR + 10)),
      "s_block": (SX, -20, 16), "s_plastic": (SX - 14, -20, 16), "r_shell": wp(WR["tub"], (-TR + 2, -10, -8))}
anchors = {k: [] for k in AP}
for fr in range(1, FRAMES + 1):
    scene.frame_set(fr); t = (fr - 1) / FPS
    for k, p_ in AP.items():
        p = world_to_camera_view(scene, cam, Vector(p_(t) if callable(p_) else p_))
        anchors[k].append([round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)] if p.z > 0 else [-9999, -9999])
events = {"cuts": [round(s[0], 3) for s in SHOTS if len(s) > 4], "bangs": BANGS, "preview": [round(T_PREV[0], 3), round(T_PREV[1], 3)],
          "spin": [0.0, round(c("whips"), 3), round(c("the15"), 3), round(c("if"), 3), round(c("tries"), 3), round(c("follow"), 3)],
          "stop": [round(c("behind"), 3), round(c("so2"), 3), round(c("stops"), 3)], "towels": [round(c("load") + 0.15 * k + 0.7, 3) for k in range(5)],
          "lump": round(c("one"), 3), "fly": round(T_FLY0, 3), "land": round(T_BOLT, 3), "bolts": round(c("straight"), 3),
          "rock": [round(T_ROCK[0], 3), round(T_ROCK[1], 3)], "split": round(T_SPLIT, 3), "loose": round(T_LOOSE, 3), "crack": round(T_CRACK, 3),
          "walk": [round(c("shake"), 3), round(c("walk"), 3), round(c("starts"), 3)], "drop": round(T_DROP, 3), "impact": round(T_IMPACT, 3),
          "fill": [round(T_F0, 3), round(T_F1, 3)], "plastic": round(STUDIO[2][0] + 0.05, 3)}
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
