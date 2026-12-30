"""Measured checks of the metal works game models (Art/<block>/hd/<block>_HD.blend), like check_steam_engine.py:

    blender -b --factory-startup --python Art/feHD2/check_metalworks.py [-- <block> ...]

1. every name the DLL and FeBuild.cs look for is there (FxVisual, CasterVisual, CondenserVisual, PipeArms);
2. the root has a zero transform;
3. the model stays inside its cells, at rest AND in its working pose (furnace tilted, caster gate open), because the
   collider and the neighbour blocks are measured at rest;
4. each port has a face of the model within 4 mm of the port point (casting a ray inwards);
5. moving parts do not hit the frame in their working pose (sampled vertices inside another part's mesh).
Prints RESULT ok / RESULT FAIL.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

SPEC = {
    "feM_Foundry": dict(
        cells=((-1, 1), (-0.5, 0.5), (0, 2)),
        names=["FeTilt_a28_Furnace", "FeTiltSpin_t3_Wheel", "FeSpin_x3_Blower", "FeFlow_Spout", "FeFlow_Pour_Fall",
               "FeFlow_T_Still", "FeFx_Fire_1", "FeFx_Smoke_1"] + ["FeOut_%d" % n for n in range(6)] +
              ["FeShut_%d" % n for n in range(6)],
        # metal ports, FluidNetwork.Ports order (Smelter), at the launder metal level
        ports=[((-1, 0, 0.45), (1, 0, 0)), ((-0.5, -0.5, 0.45), (0, 1, 0)), ((-0.5, 0.5, 0.45), (0, -1, 0)),
               ((1, 0, 0.45), (-1, 0, 0)), ((0.5, -0.5, 0.45), (0, 1, 0)), ((0.5, 0.5, 0.45), (0, -1, 0))],
        moving=["FeTilt_a28_Furnace"], pins=0.09),     # trunnions turn in their bearings
    "feMetalChute": dict(
        cells=((-0.5, 0.5), (-0.5, 0.5), (0, 1)),
        names=["FeArm_" + d for d in ("PX", "NX", "PY", "NY", "PZ", "NZ")] +
              ["FeDam_" + d for d in ("PX", "NX", "NY", "PZ", "NZ")] + ["FeFlow_C_Still"],
        ports=[((-0.5, 0, 0.45), (1, 0, 0)), ((0.5, 0, 0.45), (-1, 0, 0)), ((0, -0.5, 0.45), (0, 1, 0)),
               ((0, 0.5, 0.45), (0, -1, 0))],
        moving=[]),
    "feCaster": dict(
        cells=((-0.5, 0.5), (-0.5, 0.5), (0, 1)),
        names=["FeTilt_a-70_Gate", "FeFlow_In", "FeFlow_Pour_Fall", "FeCastMetal", "FeCastReady", "FeFx_Splash_1",
               "FeFx_Steam_1"],
        ports=[((-0.16, 0.5, 0.45), (0, -1, 0))],
        moving=["FeTilt_a-70_Gate"], pins=0.03),       # gate pin in its hinge cheeks
    "feCondenser": dict(
        cells=((-1, 1), (-0.5, 0.5), (0, 2)),
        names=["FeFan_1", "FeFan_2", "FeFan_x4_PumpCoupling", "FeNeedle_Steam", "FeLevelLiquid", "WireOffset",
               "FeFx_Steam_1", "FeFx_Drip_1"],
        ports=[((-0.5, 0.5, 1.5), (0, -1, 0)), ((-0.5, -0.5, 0.5), (0, 1, 0))],
        moving=[]),
}
BLOCKS = [a for a in ARGV if a in SPEC] or list(SPEC)
TOL = 0.004
fails = []


def fail(msg):
    fails.append(msg)
    print("  FAIL", msg, flush=True)


def turn(o, deg):
    """FxVisual turns FeTilt about the local Unity +Z = Blender local -Y."""
    o.matrix_basis = o.matrix_basis @ Matrix.Rotation(-math.radians(deg), 4, "Y")


def work_pose():
    for o in bpy.data.objects:
        for tok in o.name.split("_"):
            if o.name.startswith("FeTiltSpin") and tok[:1] == "t":
                turn(o, 360.0 * float(tok[1:]))
            elif o.name.startswith("FeTilt_") and tok[:1] == "a" and tok[1:].lstrip("-").replace(".", "").isdigit():
                turn(o, float(tok[1:]))
    bpy.context.view_layer.update()


def visible_meshes(skip_flow=True):
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        if skip_flow and (o.name.startswith("FeFlow") or o.name.startswith("FeCast") or o.name.startswith("FePour")):
            continue
        out.append(o)
    return out


def bounds(objs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    worst = {}
    for o in objs:
        mw = o.matrix_world
        for v in o.data.vertices:
            p = mw @ v.co
            for i in range(3):
                if p[i] < lo[i]:
                    lo[i] = p[i]
                    worst[(i, 0)] = o.name
                if p[i] > hi[i]:
                    hi[i] = p[i]
                    worst[(i, 1)] = o.name
    return lo, hi, worst


def check_cells(blk, cells, label):
    lo, hi, worst = bounds(visible_meshes())
    for i, (a, b) in enumerate(cells):
        if lo[i] < a - 0.002:
            fail("%s %s: %s below %.3f at %.3f (%s)" % (blk, label, "xyz"[i], a, lo[i], worst[(i, 0)]))
        if hi[i] > b + 0.002:
            fail("%s %s: %s above %.3f at %.3f (%s)" % (blk, label, "xyz"[i], b, hi[i], worst[(i, 1)]))
    print("  %s bounds %s .. %s" % (label, tuple(round(c, 3) for c in lo), tuple(round(c, 3) for c in hi)))


def bvh_of(objs):
    import bmesh
    bm = bmesh.new()
    for o in objs:
        m = o.data.copy()
        m.transform(o.matrix_world)
        bm.from_mesh(m)
        bpy.data.meshes.remove(m)
    return BVHTree.FromBMesh(bm)


for blk in BLOCKS:
    sp = SPEC[blk]
    path = os.path.join(REPO, "Art", blk, "hd", blk + "_HD.blend")
    print("[check]", blk, flush=True)
    if not os.path.exists(path):
        fail("%s: no %s" % (blk, path))
        continue
    bpy.ops.wm.open_mainfile(filepath=path)
    obs = bpy.data.objects
    roots = [o for o in obs if o.parent is None and o.type in ("EMPTY", "MESH") and o.name.startswith(blk)]
    for r in roots:
        if r.location.length > 1e-5 or Vector(r.rotation_euler).length > 1e-5:
            fail("%s: root %s is not at the origin / not unrotated" % (blk, r.name))
    for n in sp["names"]:
        if n not in obs and not any(o.name.startswith(n + ".") for o in obs):
            fail("%s: missing %s" % (blk, n))
    # arms / outlets as the game shows them at rest: chute with every arm, foundry with every gate down
    for o in obs:
        if o.name.startswith("FeOut_"):
            for x in [o] + list(o.children_recursive):
                x.hide_render = True
    bpy.context.view_layer.update()
    check_cells(blk, sp["cells"], "rest")
    tree = bvh_of(visible_meshes(skip_flow=False))
    for p, d in sp["ports"]:
        p, d = Vector(p), Vector(d)
        if abs(p.z - 0.45) < 1e-3 and blk != "feCondenser":
            # an open launder end: the trough floor must lie under the metal level right at the face, and its end
            # (flange) must reach the face
            hit = tree.ray_cast(p + d * 0.01, Vector((0, 0, -1)), 0.15)
            near = tree.find_nearest(p + Vector((0, 0, -0.06)), 0.08)
            ok = hit[0] is not None and near[0] is not None and abs((near[0] - p).dot(d)) < 0.012
        else:
            # a pipe flange: rays parallel to the port axis through the flange ring (the bore itself is empty)
            u = d.orthogonal().normalized()
            v = d.cross(u)
            ok = False
            for k in range(12):
                a = 2 * math.pi * k / 12
                for r in (0.06, 0.075, 0.09):
                    q = p + (u * math.cos(a) + v * math.sin(a)) * r
                    hit = tree.ray_cast(q - d * 0.03, d, 0.06)
                    if hit[0] is not None and abs((hit[0] - p).dot(d)) < TOL:
                        ok = True
        if not ok:
            fail("%s: nothing meets the port %s" % (blk, tuple(round(c, 3) for c in p)))
    if sp["moving"]:
        work_pose()
        check_cells(blk, sp["cells"], "working pose")
        for name in sp["moving"]:
            mv = obs[name]
            own = set([mv] + list(mv.children_recursive))
            others = [o for o in visible_meshes() if o not in own]
            t_oth = bvh_of(others)
            org = mv.matrix_world.translation
            axis = (mv.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()   # FxVisual's local Unity Z
            hits = 0
            where = None
            for o in own:
                if o.type != "MESH" or o.hide_render or o.name.startswith("FeFlow"):
                    continue
                mw = o.matrix_world
                for v in list(o.data.vertices)[::7]:
                    p = mw @ v.co
                    loc, nrm, idx, dist = t_oth.find_nearest(p, 0.02)
                    on_axis = ((p - org) - axis * (p - org).dot(axis)).length < sp.get("pins", 0)
                    if loc is not None and (p - loc).dot(nrm) < -0.003 and not on_axis:
                        hits += 1
                        where = where or (o.name, tuple(round(c, 3) for c in p))
            if hits:
                fail("%s: %s overlaps the frame at %d sampled points, first %s" % (blk, name, hits, where))
            else:
                print("  %s clear in its working pose" % name)

print("RESULT", "ok" if not fails else "FAIL (%d)" % len(fails), flush=True)
