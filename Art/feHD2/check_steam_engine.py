"""Mechanical review of the Steam Engine model, by measurement (no rendering).

1. every separate piece of the static mesh touches another one, in a chain that reaches the frame (nothing floats);
2. the ports of FluidNetwork.Ports / ConveyorPorts have a face at the right place and direction;
3. one full turn with the same equations as KineticSpinner.SolveLinks: rods keep their length, crossheads stay on
   their guides, and no moving part cuts into a static part or into another moving part;
4. contract names, root transform and the 3x3x2 cell limits.

    blender -b --factory-startup --python Art/feHD2/check_steam_engine.py -- [file.blend]      (default: builds it)
"""
import math
import os
import sys
from math import radians

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_feHD2 as B  # noqa: E402
import build_steam_engine as E  # noqa: E402

TOL = 0.0025
bad = []


def fail(msg):
    bad.append(msg)
    print("FAIL", msg)


files = [a for a in B.ARGV if a.endswith(".blend")]
if files:
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(files[0]))
else:
    E.materials = lambda: [B.MATS.setdefault(k, B.mat_paint_flat("c_" + k, (.2, .2, .2))) for k in
                           "frame stack tread pipe copper cladding dialface markblack".split()]
    B.SEG, B.BEVEL = 1.0, True
    B.reset_scene()
    E.build_steam_engine()
bpy.context.view_layer.update()
root = bpy.data.objects["feSteamEngine_Base"]
obs = {o.name: o for o in root.children_recursive}


def mesh_bm(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    return bm


# ------------------------------------------------------------------ 1. floating pieces
bm = mesh_bm(root)
static = bm.copy()
for o in obs.values():                       # the moving parts (built pose) must be carried by something too
    if o.type == "MESH":
        me = o.data.copy()
        me.transform(o.matrix_world)
        bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.verts.index_update()
island, isl = {}, []
for v in bm.verts:
    if v.index in island:
        continue
    st, k = [v], len(isl)
    island[v.index] = k
    vs = []
    while st:
        q = st.pop()
        vs.append(q)
        for e in q.link_edges:
            w = e.other_vert(q)
            if w.index not in island:
                island[w.index] = k
                st.append(w)
    isl.append(vs)
info = []
for vs in isl:
    idx = {v.index: i for i, v in enumerate(vs)}
    faces = {f for v in vs for f in v.link_faces}
    co = [v.co.copy() for v in vs]
    lo = Vector([min(c[i] for c in co) for i in range(3)])
    hi = Vector([max(c[i] for c in co) for i in range(3)])
    info.append((co, [[idx[v.index] for v in f.verts] for f in faces], lo, hi))
trees = [BVHTree.FromPolygons(c, f) for c, f, _, _ in info]


def inside(tree, p):
    n, d = 0, Vector((0.5773, 0.5774, 0.5775))
    o = p.copy()
    for _ in range(64):
        h = tree.ray_cast(o, d)
        if h[0] is None:
            break
        n += 1
        o = h[0] + d * 1e-5
    return n % 2 == 1


def touch(a, b):
    if any(info[a][2][i] > info[b][3][i] + TOL or info[b][2][i] > info[a][3][i] + TOL for i in range(3)):
        return False
    if trees[a].overlap(trees[b]):
        return True
    for p, q in ((a, b), (b, a)):
        if inside(trees[q], info[p][0][0]):
            return True
        for c in info[p][0]:
            h = trees[q].find_nearest(c, TOL)
            if h[0] is not None:
                return True
    return False


n = len(isl)
seen = {i for i in range(n) if info[i][2].z < 0.004}
todo = list(seen)
while todo:
    a = todo.pop()
    for b in range(n):
        if b not in seen and touch(a, b):
            seen.add(b)
            todo.append(b)
print("pieces: %d, connected to the frame: %d" % (n, len(seen)))
for i in range(n):
    if i not in seen:
        c = (info[i][2] + info[i][3]) / 2
        fail("floating piece at (%.3f, %.3f, %.3f) size (%.3f, %.3f, %.3f)" % (*c, *(info[i][3] - info[i][2])))

# ------------------------------------------------------------------ 2. ports
bm = static
bm.faces.ensure_lookup_table()
st = BVHTree.FromBMesh(bm)
for name, p, d, r in (("water bottom", (0, 0, 0), (0, 0, -1), 0.06), ("water left", (1.5, 0, .5), (1, 0, 0), 0.06),
                      ("water right", (-1.5, 0, .5), (-1, 0, 0), 0.06), ("water back", (0, 1.5, .5), (0, 1, 0), 0.06),
                      ("steam top", (0, 0, 2), (0, 0, 1), 0.06), ("coal left", (1.5, 0, 1.5), (1, 0, 0), 0.19),
                      ("coal right", (-1.5, 0, 1.5), (-1, 0, 0), 0.19)):
    p, d = Vector(p), Vector(d)
    u = Vector((0, 0, 1)) if abs(d.z) < 0.5 else Vector((1, 0, 0))
    v = d.cross(u)
    gaps = []
    for k in range(4):
        q = p + (u * math.cos(k * math.pi / 2) + v * math.sin(k * math.pi / 2)) * r + d * 0.2
        h = st.ray_cast(q, -d, 0.5)
        gaps.append(None if h[0] is None else round(h[3] - 0.2, 4))
    ok = all(g is not None and abs(g) < 0.004 for g in gaps)
    print("port %-13s face gaps %s %s" % (name, gaps, "ok" if ok else ""))
    if not ok:
        fail("port " + name)
fly = obs["FeSpin_SteamFlywheel"]
ymin = min((fly.matrix_world @ v.co).y for v in fly.data.vertices)
print("port torque        shaft end y %.4f, axis (%.3f, %.3f)" % (ymin, fly.matrix_world.translation.x, fly.matrix_world.translation.z))
if abs(ymin + 1.5) > 0.004 or abs(fly.matrix_world.translation.x) > 1e-4 or abs(fly.matrix_world.translation.z - .5) > 1e-4:
    fail("port torque")

# ------------------------------------------------------------------ 3. one turn
C = fly.matrix_world.translation.copy()


def poly(ob):
    return [v.co.copy() for v in ob.data.vertices], [list(p.vertices) for p in ob.data.polygons]


P = {k: poly(o) for k, o in obs.items() if o.type == "MESH"}
links = []
for k in range(1, 9):
    if "FeCrosshead_%d" % k in obs:
        x0, p0 = (obs[a + str(k)].matrix_world.translation.copy() for a in ("FeCrosshead_", "FeCrankPin_"))
        c = C + Vector((0, x0.y - C.y, 0))
        links.append((k, p0, x0, c, (x0 - c).normalized(), (x0 - p0).length))


def tree(name, M):
    c, f = P[name]
    return BVHTree.FromPolygons([M @ v for v in c], f)


# contacts that a real machine has: the shaft in its three bearings, piston rods / valve spindles through their glands
# into the cylinder / chest, pins in their eyes, the governor spindle in its box, pulley spindle in its bracket
def expected(a, b, p):
    if b != "static":
        return {a[-1], b[-1]} <= {b[-1]} and "Conrod" in a + b and "Crosshead" in a + b or \
            ("Flywheel" in a and b in ("FeConrod_1", "FeConrod_2"))       # crank pin in its brass
    if "Flywheel" in a:
        return abs(p.x) < 0.13 and any(abs(p.y - y) < 0.06 for y in (-0.22, -0.70, -1.12)) and abs(p.z - 0.5) < 0.12
    if a in ("FeCrosshead_1", "FeCrosshead_2"):
        return p.z > 1.12
    if a in ("FeCrosshead_3", "FeCrosshead_4"):
        return p.z > 1.10
    return a in ("FeWorkSpin_x2_Governor", "FeSpin_x1.08_GovPulley") and p.z > 1.7


hits, travel = {}, {k[0]: [] for k in links}
for deg in range(0, 360, 10):
    Rm = Matrix.Rotation(radians(deg), 4, "Y")
    tr = {}
    M0 = Matrix.Translation(C) @ Rm
    tr[fly.name] = tree(fly.name, M0)
    g = obs["FeSpin_x1.08_GovPulley"]
    tr[g.name] = tree(g.name, g.matrix_world @ Matrix.Rotation(radians(deg * 1.08), 4, "Y"))
    v = obs["FeWorkSpin_x2_Governor"]
    tr[v.name] = tree(v.name, v.matrix_world @ Matrix.Rotation(radians(deg * 2), 4, "Y"))
    for k, p0, x0, c, D, L in links:
        pin = C + Rm.to_3x3() @ (p0 - C)
        w = pin - c
        al = w.dot(D)
        x = c + D * (al + math.sqrt(max(0, L * L - (w - D * al).length_squared)))
        travel[k].append((x - c).length)
        if abs((x - pin).length - L) > 1e-5:
            fail("rod %d changes length" % k)
        q = (p0 - x0).normalized().rotation_difference((pin - x).normalized()).to_matrix().to_4x4()
        tr["FeCrosshead_%d" % k] = tree("FeCrosshead_%d" % k, Matrix.Translation(x))
        tr["FeConrod_%d" % k] = tree("FeConrod_%d" % k, Matrix.Translation(x) @ q)
    names = list(tr)
    for i, a in enumerate(names):
        ov = tr[a].overlap(st)
        if ov:
            fs = {o[1] for o in ov}
            hits.setdefault((a, "static"), {}).setdefault(deg, fs)
        for b in names[i + 1:]:
            ov = tr[a].overlap(tr[b])
            if ov:
                hits.setdefault((a, b), {})[deg] = len(ov)
                if deg == 0 and "Flywheel" in a:
                    c, f = P[a]
                    q = [sum((c[i] for i in f[o[0]]), Vector()) / len(f[o[0]]) + C for o in ov]
                    print("  ", a, b, [tuple(round(v, 3) for v in x) for x in q[:6]])
bm.faces.ensure_lookup_table()
for k, t in travel.items():
    print("link %d: stroke %.3f m (%.3f .. %.3f from the crank axis)" % (k, max(t) - min(t), min(t), max(t)))
for (a, b), d in sorted(hits.items()):
    if b == "static":
        pts = {}
        for deg, fs in d.items():
            for f in fs:
                c = bm.faces[f].calc_center_median()
                pts.setdefault((round(c.x, 1), round(c.y, 2), round(c.z, 1)), set()).add(
                    root.data.materials[bm.faces[f].material_index].name)
        print("contact %-26s static  %2d/36 angles, around %s" % (a, len(d), [(k, sorted(v)) for k, v in sorted(pts.items())][:14]))
    else:
        print("contact %-26s %-26s %2d/36 angles" % (a, b, len(d)))

# ------------------------------------------------------------------ 4. contract
need = ["FeSpin_SteamFlywheel", "FeWorkSpin_x2_Governor", "FeNeedle_Steam", "FeFx_Fire_1", "FeFx_Smoke_1", "FeFx_SteamVent_1",
        "FeFx_Steam_1", "FeFx_Steam_2"] + [a + str(k) for a in ("FeCrankPin_", "FeCrosshead_", "FeConrod_") for k in (1, 2, 3, 4)]
for k in need:
    if k not in obs:
        fail("missing " + k)
if root.location.length > 1e-6 or Vector(root.rotation_euler).length > 1e-6:
    fail("root transform is not zero")
lo, hi = B.bounds([root])
for (a, b), d in hits.items():
    pts = [bm.faces[f].calc_center_median() for fs in d.values() for f in fs] if b == "static" else [C]
    wrong = [p for p in pts if not expected(a, b, p)]
    if wrong:
        fail("collision %s / %s, e.g. at (%.2f, %.2f, %.2f)" % (a, b, *wrong[0]))
print("bounds", [round(x, 4) for x in lo], [round(x, 4) for x in hi])
if max(abs(lo.x), abs(lo.y), hi.x, hi.y) > 1.5025 or lo.z < -0.0025 or hi.z > 2.0025:
    fail("outside the 3x3x2 cells")
print("RESULT", "%d problem(s)" % len(bad) if bad else "ok")
