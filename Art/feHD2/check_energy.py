"""Mechanical review of the "Energia e torque" models by measurement (no rendering, a few seconds per block).

1. every separate piece touches another one, in a chain that reaches the floor (nothing floats);
2. one full turn of every moving part with the rules of KineticSpinner.cs / FxVisual.cs / Crank.cs (same slider-crank
   equations): what each part touches and where. Contacts allowed by a real machine are listed in OK; the rest fails;
3. ports: a flat face where the pipe / shaft / belt of the neighbour block arrives (4 mm);
4. contract names, zero root transform, cell limits.

    blender -b --factory-startup --python Art/feHD2/check_energy.py -- [block ...]
"""
import math
import os
import re
import sys
from math import radians

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import energy_common as C  # noqa: E402
import build_energy  # noqa: E402

B = C.B
MODULES = [build_energy]
for _m in ("build_plant", "build_belts", "build_logistics", "build_shops", "build_shops2"):
    try:
        MODULES.append(__import__(_m))
    except ImportError:
        pass
ALL = {k: v for m in MODULES for k, v in m.BUILDERS.items()}
SPEC = {k: v for m in MODULES for k, v in m.SPEC.items()}
TOL = 0.0025

_real = C.materials


def flat_materials():
    """The check needs no textures: every key becomes a plain colour."""
    keys = ("frame stack tread pipe copper cladding dialface markblack paint_oxide paint_yellow paint_yellow_guard sailcloth quarl "
            "en_ready se_ready band digit lamp leather cloth clothblue concrete paper bark sawdust ware amber fluid_g fluid_r enamel pcb screen trace").split()
    for k in keys:
        B.MATS.setdefault(k, B.mat_paint_flat("c_" + k, (.2, .2, .2)))


for m in MODULES:
    m.materials = flat_materials


def islands(bm):
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        st, vs = [v], []
        seen.add(v.index)
        while st:
            q = st.pop()
            vs.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w.index not in seen:
                    seen.add(w.index)
                    st.append(w)
        idx = {v.index: i for i, v in enumerate(vs)}
        fs = {f for v in vs for f in v.link_faces}
        co = [v.co.copy() for v in vs]
        out.append((co, [[idx[v.index] for v in f.verts] for f in fs], Vector([min(c[i] for c in co) for i in range(3)]),
                    Vector([max(c[i] for c in co) for i in range(3)])))
    return out


def inside(tree, p):
    n, d, o = 0, Vector((0.5773, 0.5774, 0.5775)), p.copy()
    for _ in range(64):
        h = tree.ray_cast(o, d)
        if h[0] is None:
            break
        n += 1
        o = h[0] + d * 1e-5
    return n % 2 == 1


def floating(bm, fail, ground=None):
    info = islands(bm)
    trees = [BVHTree.FromPolygons(c, f) for c, f, _, _ in info]

    def touch(a, b):
        if any(info[a][2][i] > info[b][3][i] + TOL or info[b][2][i] > info[a][3][i] + TOL for i in range(3)):
            return False
        if trees[a].overlap(trees[b]):
            return True
        for p, q in ((a, b), (b, a)):
            if inside(trees[q], info[p][0][0]):
                return True
            for c in info[p][0]:
                if trees[q].find_nearest(c, TOL)[0] is not None:
                    return True
        for i in range(6):                                   # flat on flat with no corner near: nudge and test again
            d = Vector([(-1) ** i * TOL if j == i // 2 else 0 for j in range(3)])
            if BVHTree.FromPolygons([c + d for c in info[a][0]], info[a][1]).overlap(trees[b]):
                return True
        return False
    n = len(info)
    seen = {i for i in range(n) if (ground(info[i][2], info[i][3]) if ground else info[i][2].z < 0.004)}
    todo = list(seen)
    rest = set(range(n)) - seen
    while todo:
        a = todo.pop()
        for b in [b for b in rest if touch(a, b)]:
            rest.discard(b)
            todo.append(b)
    print("  pieces %d, floating %d" % (n, len(rest)))
    for i in sorted(rest)[:12]:
        c, s = (info[i][2] + info[i][3]) / 2, info[i][3] - info[i][2]
        fail("floating piece at (%.3f, %.3f, %.3f) size (%.3f, %.3f, %.3f)" % (*c, *s))


def cut(pa, pb):
    """A point where two polygons cross (an edge of one through the other)."""
    for p, q in ((pa, pb), (pb, pa)):
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            d = b - a
            for j in range(1, len(q) - 1):
                h = intersect_ray_tri(q[0], q[j], q[j + 1], d, a, True)
                if h is not None and 0 <= (h - a).dot(d) <= d.length_squared:
                    return h
    return sum(pa, Vector()) / len(pa)


def spin_rate(name, spec):
    """Turns per turn of the main shaft (sign = direction about the block's own axis)."""
    if name in spec.get("rates", {}):
        return spec["rates"][name]
    if not re.match(r"Fe(Spin|WorkSpin|Fan)", name):
        return None
    m = 1.0
    for t in name.split("_"):
        if re.match(r"^x[\d.]+$", t):
            m = float(t[1:])
    return -m if "Rev" in name.split("_") else m


def inside_out(bm, fail):
    """Closed pieces whose faces point inwards: invisible in Cycles, but the game mesh loses them (cull_hidden)."""
    for co, faces, lo, up in islands(bm):
        edges = {}
        for f in faces:
            for a, b in zip(f, f[1:] + f[:1]):
                edges[frozenset((a, b))] = edges.get(frozenset((a, b)), 0) + 1
        if any(n != 2 for n in edges.values()):
            continue
        vol = 0.0
        for f in faces:
            p = [co[i] - co[0] for i in f]
            vol += sum(p[0].dot(p[i].cross(p[i + 1])) for i in range(1, len(p) - 1))
        if vol < -1e-10:
            fail("inside out: piece at (%.3f, %.3f, %.3f) size (%.3f, %.3f, %.3f)" % (*((lo + up) / 2), *(up - lo)))


def check(blk):
    bad = []

    def fail(msg):
        bad.append(msg)
        print("  FAIL", msg)
    print("==", blk)
    spec = SPEC.get(blk, {})
    B.SEG, B.BEVEL = 1.0, True
    B.reset_scene()
    root = ALL[blk]()
    bpy.context.view_layer.update()
    obs = {o.name: o for o in root.children_recursive}
    moving = {n: o for n, o in obs.items() if o.type == "MESH" and
              (spin_rate(n, spec) is not None or re.match(r"Fe(Crosshead|Conrod|Rock|Needle|Surface|Level|Lever|Head|ArmYaw)", n))}
    st = bmesh.new()
    for o in [root] + [o for n, o in obs.items() if o.type == "MESH" and n not in moving]:
        if o.type == "MESH":
            me = o.data.copy()
            me.transform(o.matrix_world)
            st.from_mesh(me)
    full = st.copy()
    for o in moving.values():
        me = o.data.copy()
        me.transform(o.matrix_world)
        full.from_mesh(me)
    floating(full, fail, spec.get("seed"))      # seed: what holds the block when it is not the floor
    inside_out(full, fail)
    st.faces.ensure_lookup_table()
    stat = BVHTree.FromBMesh(st)
    # ------------------------------------------------------------------ one turn
    poly = {n: ([v.co.copy() for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons]) for n, o in moving.items()}
    crank = next((o for n, o in moving.items() if n.startswith("FeSpin") and ("Flywheel" in n or "Crank" in n)), None)
    links = []
    if crank:
        c0, ax = crank.matrix_world.translation.copy(), (crank.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
        for k in range(1, 9):
            if "FeCrosshead_%d" % k in obs:
                x0, p0 = (obs[a + str(k)].matrix_world.translation.copy() for a in ("FeCrosshead_", "FeCrankPin_"))
                c = c0 + ax * (x0 - c0).dot(ax)
                links.append((k, p0, x0, c, (x0 - c).normalized(), (x0 - p0).length))
    rocks = []
    if crank:
        for k in range(1, 5):
            if "FeRock_%d" % k in obs:
                q = [obs[a + str(k)].matrix_world.translation.copy() for a in ("FeRock_", "FeRockPin_", "FeRockEnd_")]
                rocks.append((k, *q, (obs["FeRock_%d" % k].matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized(), (q[2] - q[1]).length))
    hits, travel, swing = {}, {}, {}
    ok = [(re.compile(a), re.compile(b), f) for a, b, f in spec.get("ok", [])]

    def allowed(a, b, p):
        return any((x.search(a) and y.search(b) or x.search(b) and y.search(a)) and (f is None or f(p)) for x, y, f in ok)
    for deg in range(0, 360, 15):
        tr = {}
        for n, o in moving.items():
            rate = spin_rate(n, spec)
            if rate is not None:
                tr[n] = o.matrix_world @ Matrix.Rotation(radians(deg * rate), 4, "Y")
            elif n.startswith("FeLever"):                        # FxVisual: +-35 degrees about the block's X
                tr[n] = o.matrix_world @ Matrix.Rotation(radians(35 * math.cos(radians(deg))) * spec.get("lever", 1), 4, "X")
            elif n.startswith("FeArmYaw"):                       # back <-> front, half a turn
                tr[n] = o.matrix_world @ Matrix.Rotation(radians(-90 + 90 * math.cos(radians(deg))), 4, "Y")
            elif n.startswith("FeHead"):                         # MachineItems: 0.18 down
                tr[n] = Matrix.Translation((0, 0, -0.09 + 0.09 * math.cos(radians(deg)))) @ o.matrix_world
        for k, p0, x0, c, D, L in links:
            Rm = Matrix.Rotation(radians(deg), 3, ax)
            pin = c0 + Rm @ (p0 - c0)
            w = pin - c
            al = w.dot(D)
            x = c + D * (al + math.sqrt(max(0, L * L - (w - D * al).length_squared)))
            travel.setdefault(k, []).append((x - c).length)
            q = (p0 - x0).normalized().rotation_difference((pin - x).normalized()).to_matrix().to_4x4()
            tr["FeCrosshead_%d" % k] = Matrix.Translation(x) @ Matrix.Translation(-x0) @ obs["FeCrosshead_%d" % k].matrix_world
            tr["FeConrod_%d" % k] = Matrix.Translation(x) @ q @ Matrix.Translation(-x0) @ obs["FeConrod_%d" % k].matrix_world
        for k, piv, p0, e0, axr, L in rocks:                         # KineticSpinner.SolveRocks: beam angle that keeps the rod length
            pin = c0 + Matrix.Rotation(radians(deg), 3, ax) @ (p0 - c0)

            def gap(t):
                return (piv + Matrix.Rotation(t, 3, axr) @ (e0 - piv) - pin).length - L  # noqa: B023
            cand = [radians(q / 2) for q in range(-80, 81)]
            roots = [(a + b) / 2 for a, b in zip(cand, cand[1:]) if (gap(a) <= 0) != (gap(b) <= 0)]
            if not roots:
                fail("rock %d: no solution at %d degrees" % (k, deg))
                continue
            t = min(roots, key=lambda v: abs(v - swing.get(k, [0.0])[-1]))
            lo_, hi_ = t - radians(0.25), t + radians(0.25)
            for _ in range(20):
                m = (lo_ + hi_) / 2
                lo_, hi_ = (m, hi_) if (gap(m) <= 0) == (gap(lo_) <= 0) else (lo_, m)
            swing.setdefault(k, []).append(lo_)
            end = piv + Matrix.Rotation(lo_, 3, axr) @ (e0 - piv)
            q = (e0 - p0).normalized().rotation_difference((end - pin).normalized()).to_matrix().to_4x4()
            tr["FeRock_%d" % k] = Matrix.Translation(piv) @ Matrix.Rotation(lo_, 4, axr) @ Matrix.Translation(-piv) @ obs["FeRock_%d" % k].matrix_world
            tr["FeRockRod_%d" % k] = Matrix.Translation(pin) @ q @ Matrix.Translation(-p0) @ obs["FeRockRod_%d" % k].matrix_world
        tree = {n: BVHTree.FromPolygons([M @ v for v in poly[n][0]], poly[n][1]) for n, M in tr.items()}
        names = list(tree)
        for i, a in enumerate(names):
            for o in tree[a].overlap(stat):
                p = cut([tr[a] @ poly[a][0][j] for j in poly[a][1][o[0]]], [v.co for v in st.faces[o[1]].verts])
                if not allowed(a, "static", p):
                    hits.setdefault((a, "static"), {}).setdefault((round(p.x, 2), round(p.y, 2), round(p.z, 2)), set()).add(deg)
            for b in names[i + 1:]:
                for o in tree[a].overlap(tree[b]):
                    q = cut([tr[a] @ poly[a][0][j] for j in poly[a][1][o[0]]], [tr[b] @ poly[b][0][j] for j in poly[b][1][o[1]]])
                    if not allowed(a, b, q):
                        hits.setdefault((a, b), {}).setdefault((round(q.x, 2), round(q.y, 2), round(q.z, 2)), set()).add(deg)
    for k, t in travel.items():
        print("  link %d: stroke %.3f (%.3f .. %.3f)" % (k, max(t) - min(t), min(t), max(t)))
    for k, t in swing.items():
        print("  rock %d: %.1f .. %.1f degrees" % (k, math.degrees(min(t)), math.degrees(max(t))))
    for (a, b), pts in hits.items():
        fail("%s / %s: %s" % (a, b, sorted(((p, len(d)) for p, d in pts.items()), key=lambda q: -q[1])[:6]))
    # ------------------------------------------------------------------ ports and shaft ends
    full.faces.ensure_lookup_table()
    ft = BVHTree.FromBMesh(full)
    for name, p, d, r in spec.get("ports", []):
        p, d = Vector(p), Vector(d)
        u = Vector((0, 0, 1)) if abs(d.z) < 0.5 else Vector((1, 0, 0))
        v = d.cross(u)
        gaps = []
        for k in range(4):
            q = p + (u * math.cos(k * math.pi / 2 + 0.3) + v * math.sin(k * math.pi / 2 + 0.3)) * r + d * 0.2
            h = ft.ray_cast(q, -d, 0.6)
            gaps.append(None if h[0] is None else round(h[3] - 0.2, 4))
        if not all(g is not None and abs(g) < 0.004 for g in gaps):
            fail("port %s: face gaps %s" % (name, gaps))
    # ------------------------------------------------------------------ contract
    for k in spec.get("names", []):
        if k not in obs:
            fail("missing " + k)
    if root.location.length > 1e-6 or Vector(root.rotation_euler).length > 1e-6:
        fail("root transform is not zero")
    x0, x1, y0, y1, z0, z1 = spec.get("cells", (-.5, .5, -.5, .5, 0, 1))
    co = [o.matrix_world @ v.co for o in [root] + [o for n, o in obs.items() if o.type == "MESH" and not re.search(spec.get("free", "^$"), n)]
          if o.type == "MESH" for v in o.data.vertices]
    lo, hi = Vector([min(c[i] for c in co) for i in range(3)]), Vector([max(c[i] for c in co) for i in range(3)])
    print("  bounds", [round(v, 3) for v in lo], [round(v, 3) for v in hi])
    if lo.x < x0 - .003 or lo.y < y0 - .003 or lo.z < z0 - .003 or hi.x > x1 + .003 or hi.y > y1 + .003 or hi.z > z1 + .003:
        fail("outside its cells")
    print("  RESULT %s: %s" % (blk, "%d problem(s)" % len(bad) if bad else "ok"), flush=True)


for b in [a for a in B.ARGV if a in ALL] or list(ALL):
    check(b)
