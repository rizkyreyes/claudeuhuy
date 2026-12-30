# After build_scene.py: lists surfaces that lie exactly on a face of a volume box. Cycles then flickers the surface to black.
# blender -b -y -P build_scene.py -P ../../pipeline3d/kit/coplanar.py -- --cpu
import bpy
from mathutils import Vector
def is_vol(o):
    return any(m and m.use_nodes and any(n.type == "OUTPUT_MATERIAL" and n.inputs["Volume"].is_linked and not n.inputs["Surface"].is_linked for n in m.node_tree.nodes) for m in o.data.materials)
M = [o for o in bpy.data.objects if o.type == "MESH" and o.data.polygons]
V = [o for o in M if is_vol(o)]
print("COPLANAR volumes", [o.name for o in V])
for v in V:
    c = [v.matrix_world @ Vector(p) for p in v.bound_box]; lo = [min(p[i] for p in c) for i in range(3)]; hi = [max(p[i] for p in c) for i in range(3)]
    tol = max(1e-3, 2e-4 * max(hi[i] - lo[i] for i in range(3)) * .2)
    for o in M:
        if o in V or len(o.data.polygons) > 200000: continue
        b = [o.matrix_world @ Vector(p) for p in o.bound_box]; bl = [min(p[i] for p in b) for i in range(3)]; bh = [max(p[i] for p in b) for i in range(3)]
        if any(bh[i] < lo[i] - tol or bl[i] > hi[i] + tol for i in range(3)): continue
        W = [o.matrix_world @ q.co for q in o.data.vertices]; hit = {}
        for p in o.data.polygons:
            P = [W[i] for i in p.vertices]
            for ax in range(3):
                for nm, pl in (("lo", lo[ax]), ("hi", hi[ax])):
                    if all(abs(q[ax] - pl) < tol for q in P):
                        r = [i for i in range(3) if i != ax]; a = 1.0
                        for i in r: a *= max(0, min(hi[i], max(q[i] for q in P)) - max(lo[i], min(q[i] for q in P)))
                        if a > 0: hit["xyz"[ax] + nm] = hit.get("xyz"[ax] + nm, 0) + a
        for k, a in hit.items(): print("COPLANAR", v.name, k, "with", o.name, "area %.2f" % a, "hidden" if o.hide_render else "")
print("COPLANAR done")
