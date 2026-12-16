"""feSteamEngine, third look (2026-12-16): a salvaged 1950s factory power unit (3x2x3 blocks).

Horizontal return-tubular boiler in a steel furnace casing across the back; a closed coal silo on each side that
drops straight into the furnace; an enclosed vertical twin-cylinder engine at the front with its flywheel in a guard.
Design: docs/superpowers/specs/2026-12-16-steam-engine-redesign-design.md

Ports (FluidNetwork.Ports / ConveyorPorts; Blender +X = the game's left, +Y = back, -Y = front):
    water (0,0,0) down, (+-1.5,0,0.5), (0,1.5,0.5); coal (+-1.5,0,1.5); steam (0,0,2) up; torque (0,-1.5,0.5) front
Names that drive code: FeSpin_SteamFlywheel, FeCrankPin/Crosshead/Conrod_1..2 (pistons) and _3..4 (slide valves, same
solver in KineticSpinner), FeSpin_x1.08_GovPulley, FeWorkSpin_x2_Governor, FeNeedle_Steam, FeFx_*.

Surfaces are public CC0 scans (ambientCG, Poly Haven), downloaded to Art/_textures by fetch_textures.py; the nodes
only place and layer them (edge wear, rust in the crevices, dust on top).

    blender -b --factory-startup --python Art/feHD2/build_steam_engine.py -- [--no-render] [--samples N]
    blender -b --factory-startup --python Art/feHD2/bake_feHD2.py -- feSteamEngine
"""
import glob
import math
import os
import random
import sys
from math import cos, sin, pi, radians

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_feHD2 as B  # noqa: E402
import build_power as W  # noqa: E402
from build_feHD2 import (T, R, AX, Part, empty, bm_cyl, bm_box, bm_prism, rivet,  # noqa: E402
                         grease_nipple, nameplate, shaft, coupling, pillow_block, AXZ,
                         _nt, _math, _range, _mix, _coords, _edge, _ao, _bump)
from build_power import look, seg, needle, skid, to_local  # noqa: E402

TEX = os.path.join(B.REPO, "Art", "_textures")

# ------------------------------------------------------------------------------------------- main dimensions
BY, BZ, BR = 0.68, 1.12, 0.46            # boiler drum: axis (y, z) and radius
FX, FY0, FY1, FZ1 = 1.08, 0.26, 1.10, 0.97   # furnace casing half width, front, back, top
CRANK_R, ROD_L = 0.11, 0.42
CYL_Y = (-0.48, -0.92)
ANGLES = (0.0, 90.0)
ECC_E, ECC_Y = 0.032, (-0.33, -0.79)     # slide-valve eccentrics
TILT = 16.0                              # the valve line leans from the crank axis towards -X
VALVE_L = 0.40
SX, SZ = -0.30, 1.68                     # steam main
GOV_Y, GOV_Z = -0.135, 1.80              # governor pulley
FW_Y, FW_R = -1.25, 0.34                 # flywheel
HZ = 0.22                                # feed-water header height


# =============================================================================================== materials
def tex_file(folder, kind):
    keys = {"color": ("_Color", "_Diffuse"), "rough": ("_Roughness", "_Rough"), "metal": ("_Metalness", "_Metal"),
            "height": ("_Displacement",)}[kind]
    for k in keys:
        f = glob.glob(os.path.join(TEX, folder, "*" + k + ".jpg"))
        if f:
            return f[0]
    if kind == "metal":
        return None
    raise FileNotFoundError("%s of %s: run Art/feHD2/fetch_textures.py" % (kind, folder))


class Scan:
    """One scanned material, box-projected in object space (tile = metres per repeat)."""

    def __init__(self, nt, folder, tile, seed=0.0, stretch=(1, 1, 1)):
        self.nt, self.folder = nt, folder
        self.map = nt.nodes.new("ShaderNodeMapping")
        nt.links.new(_coords(nt), self.map.inputs["Vector"])
        self.map.inputs["Scale"].default_value = [s / tile for s in stretch]
        self.map.inputs["Location"].default_value = (seed, seed * 0.37, seed * 0.71)

    def get(self, kind):
        f = tex_file(self.folder, kind)
        if f is None:
            return 0.0
        n = self.nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(f, check_existing=True)
        n.image.colorspace_settings.name = "sRGB" if kind == "color" else "Non-Color"
        n.projection = "BOX"
        n.projection_blend = 0.25
        self.nt.links.new(self.map.outputs[0], n.inputs["Vector"])
        if kind == "color":
            return n.outputs["Color"]
        bw = self.nt.nodes.new("ShaderNodeRGBToBW")
        self.nt.links.new(n.outputs["Color"], bw.inputs[0])
        return bw.outputs[0]


def mul_color(nt, a, b, fac=1.0):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    n.blend_type = "MULTIPLY"
    B._link(nt, fac, next(s for s in n.inputs if s.name == "Factor" and s.type == "VALUE"))
    B._link(nt, a, next(s for s in n.inputs if s.name == "A" and s.type == "RGBA"))
    B._link(nt, b, next(s for s in n.inputs if s.name == "B" and s.type == "RGBA"))
    return next(s for s in n.outputs if s.type == "RGBA")


def adjust(nt, c, hue=0.5, sat=1.0, val=1.0):
    n = nt.nodes.new("ShaderNodeHueSaturation")
    n.inputs["Hue"].default_value = hue
    n.inputs["Saturation"].default_value = sat
    n.inputs["Value"].default_value = val
    nt.links.new(c, n.inputs["Color"])
    return n.outputs[0]


def mat_scan(name, base, tile=0.8, hue=0.5, sat=1.0, val=1.0, tint=None, wear=0.5, rust=0.5, dust=0.4, metal=None,
             rough=(0.0, 1.0), bump=0.5, seed=0.0, edge_r=0.007, run=0.0):
    """Scanned base; scanned bare steel where edges are worn, scanned rust around the wear, in crevices and in runs,
    scanned dirt on top faces."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    b = Scan(nt, base, tile, seed)
    col = adjust(nt, b.get("color"), hue, sat, val)
    if tint:
        col = mul_color(nt, col, tint)
    ro = _range(nt, b.get("rough"), 0.0, 1.0, rough[0], rough[1])
    me = b.get("metal") if metal is None else metal
    he = b.get("height")
    # masks: the patchiness of both comes from scans too
    rs = Scan(nt, "Metal055C", 0.7, seed + 0.31)
    brk = Scan(nt, "Metal053C", 0.55, seed + 0.17).get("metal")         # 1 = bare, 0 = rust islands of the scan
    isl = _math(nt, "SUBTRACT", 1.0, brk)
    ao = _ao(nt, 0.05)
    cav = _math(nt, "SUBTRACT", 1.0, ao)
    if wear > 0:
        edge = _edge(nt, edge_r)
        wide = _edge(nt, edge_r * 2.6)
        st = Scan(nt, "Metal038", 0.5, seed)
        chip = _range(nt, _math(nt, "MULTIPLY", edge, _range(nt, isl, 0.0, 1.0, 0.45, 1.0)), 0.75 - 0.5 * wear,
                      0.95 - 0.5 * wear, 0.0, 1.0)
        halo = _math(nt, "MULTIPLY", wide, _math(nt, "MULTIPLY", isl, min(1.0, 1.5 * rust)))
    else:
        chip, halo = 0.0, 0.0
    run = Scan(nt, "Metal053C", 0.5, seed + 0.53, stretch=(1.0, 1.0, 0.30)).get("metal")       # vertical runs
    runs = _math(nt, "MULTIPLY", _range(nt, _math(nt, "SUBTRACT", 1.0, run), 0.45, 0.95, 0.0, 1.0), run)
    crev = _range(nt, _math(nt, "MULTIPLY", cav, _range(nt, isl, 0.0, 1.0, 0.7, 1.5)), 0.75 - 0.45 * rust,
                  1.05 - 0.35 * rust, 0.0, 1.0)
    rm = _math(nt, "MAXIMUM", _math(nt, "MAXIMUM", halo, runs), crev, clamp=True)
    rcol = adjust(nt, rs.get("color"), 0.5, 0.92, 0.75)
    col = _mix(nt, rm, col, rcol)
    ro = _range(nt, rm, 0.0, 1.0, ro, 0.88)
    me = _math(nt, "MULTIPLY", me, _math(nt, "SUBTRACT", 1.0, rm))
    if wear > 0:
        col = _mix(nt, chip, col, st.get("color"))
        ro = _range(nt, chip, 0.0, 1.0, ro, 0.42)
        me = _math(nt, "MAXIMUM", me, chip)
    if dust > 0:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        nz = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], nz.inputs[0])
        d = Scan(nt, "cracked_concrete_02", 1.3, seed + 0.2)
        dm = _math(nt, "MULTIPLY", _range(nt, nz.outputs["Z"], 0.5, 0.98, 0.0, dust),
                   _range(nt, d.get("height"), 0.25, 0.7, 1.0, 0.35))
        col = _mix(nt, dm, col, adjust(nt, d.get("color"), 0.5, 0.9, 0.55))
        ro = _range(nt, dm, 0.0, 1.0, ro, 0.95)
        me = _math(nt, "MULTIPLY", me, _math(nt, "SUBTRACT", 1.0, dm))
    g = _range(nt, ao, 0.1, 1.0, 0.35, 1.0)
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(g, comb.inputs[i])
    nt.links.new(mul_color(nt, col, comb.outputs[0]), bsdf.inputs["Base Color"])
    nt.links.new(ro, bsdf.inputs["Roughness"])
    nt.links.new(me, bsdf.inputs["Metallic"])
    h = _math(nt, "ADD", he, _math(nt, "MULTIPLY", rm, _math(nt, "MULTIPLY", rs.get("height"), 0.6)))
    if wear > 0:
        h = _math(nt, "SUBTRACT", h, _math(nt, "MULTIPLY", chip, 0.35))
    _bump(nt, bsdf, h, bump, 0.003)
    return mat


def materials():
    """Scan-based versions of the keys the shared helpers use, plus this model's own."""
    M = B.MATS
    if "se_ready" in M:
        return
    M["paint_green2"] = mat_scan("feSE_GreenPaint", "green_metal_rust", 1.1, sat=0.80, val=1.15, wear=0.75, rust=0.6,
                                 dust=0.45, metal=0.0, rough=(0.25, 0.95), seed=0.1, run=0.30)
    M["paint_red"] = mat_scan("feSE_RedPaint", "green_metal_rust", 0.5, sat=0.0, val=2.2, tint=(0.95, 0.07, 0.035),
                              wear=0.7, rust=0.45, dust=0.1, metal=0.0, seed=1.3)
    M["hazard"] = mat_scan("feSE_YellowPaint", "PaintedMetal009", 0.75, hue=0.465, sat=1.0, val=0.72, wear=0.6,
                           rust=0.4, dust=0.15, seed=2.2)
    M["paint_black"] = mat_scan("feSE_BurntSteel", "Metal025", 0.9, sat=0.75, val=0.72, wear=0.45, rust=0.35, dust=0.35,
                                rough=(0.25, 1.0), seed=0.7, run=0.12)
    M["frame"] = mat_scan("feSE_FrameSteel", "Metal046B", 0.8, val=0.75, wear=0.75, rust=0.6, dust=0.65, metal=0.3,
                          rough=(0.35, 1.0), seed=3.1)
    M["stack"] = mat_scan("feSE_StackSteel", "rusty_metal_04", 0.9, sat=0.8, val=0.7, wear=0.3, rust=0.5, dust=0.15,
                          seed=0.4)
    M["cladding"] = mat_scan("feSE_Cladding", "rusty_metal_sheet", 1.0, sat=0.7, val=0.60, wear=0.6, rust=0.6,
                             dust=0.4, metal=0.35, seed=0.9, run=0.35)
    M["iron"] = mat_scan("feSE_CastIron", "Metal046B", 0.45, val=1.7, wear=0.7, rust=0.4, dust=0.35, metal=0.55,
                         rough=(0.35, 1.0), bump=0.9, seed=1.9)
    M["steeldark"] = mat_scan("feSE_DarkSteel", "Metal046B", 0.4, val=1.0, wear=0.6, rust=0.4, dust=0.15, seed=4.0)
    M["bolt"] = mat_scan("feSE_Bolt", "Metal046B", 0.3, val=1.4, wear=0.5, rust=0.6, dust=0.1, seed=5.0, edge_r=0.003)
    M["spring"] = M["steeldark"]
    M["steel"] = mat_scan("feSE_MachinedSteel", "Metal038", 0.5, val=1.15, wear=0.0, rust=0.25, dust=0.0, seed=0.5,
                          bump=0.2)
    M["pipe"] = mat_scan("feSE_PipeSteel", "Metal039", 0.5, val=0.62, wear=0.35, rust=0.6, dust=0.25, seed=2.7,
                         rough=(0.2, 1.0), bump=0.3)
    M["bronze"] = mat_scan("feSE_Bronze", "Metal008", 0.5, sat=0.8, val=0.8, wear=0.0, rust=0.12, dust=0.10, seed=0.8,
                           rough=(0.25, 1.1), bump=0.2)
    M["brass"] = M["bronze"]
    M["copper"] = mat_scan("feSE_Copper", "Metal008", 0.4, hue=0.48, sat=1.0, val=0.6, wear=0.0, rust=0.15, dust=0.15,
                           seed=1.8, rough=(0.3, 1.1), bump=0.2)
    M["brassdark"] = M["steeldark"]
    M["tread"] = mat_scan("feSE_TreadPlate", "DiamondPlate008C", 0.55, val=0.8, wear=0.5, rust=0.5, dust=0.45,
                          seed=0.0, rough=(0.2, 1.0), bump=1.0)
    M["soot"] = mat_scan("feSE_Soot", "cracked_concrete_02", 0.7, sat=0.2, val=0.16, wear=0.0, rust=0.0, dust=0.0,
                         metal=0.0, seed=0.0)
    M["coal"] = mat_scan("feSE_Coal", "cracked_concrete_02", 0.3, sat=0.1, val=0.10, wear=0.0, rust=0.0, dust=0.0,
                         metal=0.0, rough=(-0.45, 0.6), bump=1.0, seed=0.6)
    M["dialface"] = mat_scan("feSE_DialFace", "cracked_concrete_02", 1.5, sat=0.35, val=2.6, wear=0.0, rust=0.12, dust=0.0,
                             metal=0.0, rough=(-0.2, 0.5), bump=0.0)
    M["markblack"] = B.mat_paint_flat("feSE_MarkBlack", (0.01, 0.01, 0.01))
    M["se_ready"] = M["steel"]


# =============================================================================================== geometry helpers
def hi():
    """True while the high mesh is built: small hardware is only there and reaches the game mesh as a normal map."""
    return B.BEVEL


def bm_lathe(profile, segs=48, M=B.I4, a0=0.0):
    """B.bm_lathe; the game mesh drops the closing disc rings nobody sees and uses fewer segments on small parts."""
    if not hi() and segs > 6:
        big = max(r for r, _ in profile)
        segs = min(segs, 16 if big < 0.03 else 20 if big < 0.06 else 32 if big < 0.13 else 48)      # (B.sg halves them)
    return B.bm_lathe(profile, segs, M, a0)


def hex_nut(P, mat, M, af=0.024, h=0.014, washer=True, stud=0.0):
    """Full nut, washer and stud end on the high mesh; a plain hexagon on the game mesh (the rest is baked)."""
    if hi():
        B.hex_nut(P, mat, M, af, h, washer, stud)
    else:
        h += 0.003 if washer else 0.0
        P.put(bm_cyl(af / 2 / cos(pi / 6), h, 6, M=T(0, 0, h / 2)), mat, M)


def flat_nut(P, mat, M, af=0.016):
    """Low nut for the bolts that are only baked: 10 mm in all, so that the bake rays (cage 12 mm) start outside it."""
    if hi():
        B.hex_nut(P, mat, M, min(af, 0.018), 0.0055, True, 0.0015)


def flange(P, at, d, r_pipe, r_fl, t, bolts, mat="steel", nut="bolt", af=0.016):
    """Weld-neck pipe flange: outer face at `at`, pipe along -d behind it, nuts on the back."""
    M = T(*at) @ look(d)
    if hi():
        prof = [(r_pipe, -t * 2.4), (r_pipe + 0.006, -t * 2.4), (r_pipe + 0.012, -t * 1.6), (r_fl * 0.66, -t), (r_fl - 0.002, -t),
                (r_fl, -t + 0.002), (r_fl, -0.002), (r_fl - 0.002, 0), (r_pipe, 0)]
    else:
        prof = [(r_pipe, -t * 2.4), (r_pipe + 0.008, -t * 2.2), (r_fl * 0.66, -t), (r_fl, -t), (r_fl, 0), (r_pipe, 0)]
    P.put(B.bm_lathe(prof, 36), mat, M)
    if hi():                                                                  # gasket line: concentric scored rings
        for rr in (0.45, 0.6):
            q = r_pipe + (r_fl - r_pipe) * rr * 0.7
            P.put(B.bm_lathe([(q - 0.0012, -0.002), (q + 0.0012, -0.002), (q + 0.0012, 0.0003), (q - 0.0012, 0.0003)], 36), mat, M)
    rb = (r_fl + r_pipe) / 2 + 0.006
    for k in range(bolts):
        a = 2 * pi * (k + 0.5) / bolts
        hex_nut(P, nut, M @ T(rb * cos(a), rb * sin(a), -t) @ R(180, "X"), af=af, h=af * 0.55, stud=af * 0.4)


def loft(q0, q1):
    """Closed solid between two quads (4 corners each, same order)."""
    bm = bmesh.new()
    a = [bm.verts.new(p) for p in q0]
    b = [bm.verts.new(p) for p in q1]
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def cull_hidden(ob):
    """Game mesh: drop the faces buried inside another closed solid of the same object (they are never seen and would
    waste atlas space). A face goes only when its centre and all its corners, pulled in a little, are inside one."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    liquid = {i for i, m in enumerate(ob.data.materials) if m.name.startswith("feHD_")}
    mark, solids = {}, []
    for v in bm.verts:
        if v in mark:
            continue
        stack, vs = [v], []
        mark[v] = len(solids)
        while stack:
            q = stack.pop()
            vs.append(q)
            for e in q.link_edges:
                o = e.other_vert(q)
                if o not in mark:
                    mark[o] = len(solids)
                    stack.append(o)
        faces = list({f for q in vs for f in q.link_faces})
        closed = all(e.is_manifold for q in vs for e in q.link_edges) and not any(f.material_index in liquid for f in faces)
        idx = {q: i for i, q in enumerate(vs)}
        lo = [min(q.co[i] for q in vs) for i in range(3)]
        up = [max(q.co[i] for q in vs) for i in range(3)]
        tree = BVHTree.FromPolygons([q.co.copy() for q in vs], [[idx[q] for q in f.verts] for f in faces]) if closed else None
        solids.append((tree, lo, up))
    ray = Vector((0.5477, 0.6133, 0.5690)).normalized()

    def inside(k, p):
        tree, lo, up = solids[k]
        if any(p[i] < lo[i] or p[i] > up[i] for i in range(3)):
            return False
        n, o = 0, p
        while n < 64:
            h = tree.ray_cast(o, ray)
            if h[0] is None:
                break
            n += 1
            o = h[0] + ray * 1e-5
        return n % 2 == 1

    gone = []
    for f in bm.faces:
        c = f.calc_center_median()
        me = mark[f.verts[0]]
        pts = [c] + [c.lerp(q.co, 0.97) for q in f.verts]
        for k, (tree, lo, up) in enumerate(solids):
            if k != me and tree is not None and inside(k, pts[0]) and all(inside(k, p) for p in pts[1:]):
                gone.append(f)
                break
    n = len(bm.faces)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    # and the faces that no ray from outside reaches (backs of plates, inside of the casing): the static mesh alone hides
    # them, so no movement can bring them into view
    bm.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm)
    rnd = random.Random(7)
    dark = []
    for f in bm.faces:
        nrm = f.normal
        tris = [(f.verts[0].co, f.verts[i].co, f.verts[i + 1].co) for i in range(1, len(f.verts) - 1)]
        seen = False
        for k in range(min(1200, max(300, int(f.calc_area() * 40000)))):
            a, b, c = tris[k % len(tris)]
            u, v = rnd.random(), rnd.random()
            if u + v > 1:
                u, v = 1 - u, 1 - v
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            if d.dot(nrm) < 0:
                d.negate()
            if tree.ray_cast(a + (b - a) * u + (c - a) * v + nrm * 2e-4, d)[0] is None:
                seen = True
                break
        if not seen and f.material_index not in liquid:
            dark.append(f)
    bmesh.ops.delete(bm, geom=dark, context="FACES")
    gone += dark
    bm.to_mesh(ob.data)
    bm.free()
    print("[feSE] %d of %d faces were hidden (%d out of sight)" % (len(gone), n, len(dark)), flush=True)


def rect(cx, cy, hx, hy, z):
    return [(cx - hx, cy - hy, z), (cx + hx, cy - hy, z), (cx + hx, cy + hy, z), (cx - hx, cy + hy, z)]


def sweep(path, r, segs):
    """Round tube along a dense path (parallel transport frames, no twist)."""
    bm = bmesh.new()
    n = len(path)
    t = (path[1] - path[0]).normalized()
    u = t.orthogonal().normalized()
    rings = []
    for i, p in enumerate(path):
        t1 = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        u = (t.rotation_difference(t1) @ u)
        u = (u - t1 * u.dot(t1)).normalized()
        t = t1
        v = t.cross(u)
        rings.append([bm.verts.new(p + (u * cos(2 * pi * k / segs) + v * sin(2 * pi * k / segs)) * r)
                      for k in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def tube(P, pts, r, mat="pipe", bend=None, segs=20, weld=True):
    """Pipe through the points with true long-radius bends, and a weld bead where each bend meets the straight."""
    pts = [Vector(p) for p in pts]
    bend = bend or r * 2.4
    path, beads = [pts[0]], []
    for a, c, b in zip(pts, pts[1:], pts[2:]):
        d0, d1 = (a - c), (b - c)
        l0, l1 = d0.length, d1.length
        d0.normalize()
        d1.normalize()
        ang = d0.angle(d1)                              # interior angle
        if ang > pi - 1e-3:
            path.append(c)
            continue
        cut = min(bend / math.tan(ang / 2), l0 * 0.49, l1 * 0.49)
        rad = cut * math.tan(ang / 2)
        ctr = c + (d0 + d1).normalized() * (rad / sin(ang / 2))
        s, e = c + d0 * cut, c + d1 * cut
        vs, ve = s - ctr, e - ctr
        tot = vs.angle(ve)
        ax = vs.cross(ve).normalized()
        k = max(3, int(round(math.degrees(tot) / (10 if B.SEG >= 1 else 22))))
        path += [ctr + Matrix.Rotation(tot * i / k, 3, ax) @ vs for i in range(k + 1)]
        beads += [(s, d0), (e, d1)]
    path.append(pts[-1])
    P.put(sweep(path, r, B.sg(segs) if hi() else (6 if r < 0.012 else 8 if r < 0.03 else 12)), mat)
    if weld and hi():
        for p, d in beads:
            P.put(bm_lathe([(r * 0.9, -0.005), (r + 0.0025, -0.0035), (r + 0.0035, 0), (r + 0.0025, 0.0035),
                            (r * 0.9, 0.005)], 24), "steeldark", T(*p) @ look(d))


def tee(P, at, r, dirs, mat="steeldark"):
    """Cast branch fitting: a body with a banded socket on every pipe that meets there."""
    P.put(bm_lathe([(0, -r * 1.45), (r * 0.8, -r * 1.25), (r * 1.3, -r * 0.6), (r * 1.45, 0), (r * 1.3, r * 0.6),
                    (r * 0.8, r * 1.25), (0, r * 1.45)], 20), mat, T(*at))
    for d in dirs:
        P.put(bm_lathe([(r * 1.22, 0), (r * 1.22, r * 1.7), (r * 1.4, r * 1.75), (r * 1.4, r * 2.3), (0, r * 2.3)], 20),
              mat, T(*at) @ look(d))


def handwheel(P, M, r=0.07, mat="paint_red"):
    """Valve wheel in the XY plane of M, with its nut."""
    n, m = 28 if hi() else 16, 8 if hi() else 4
    ring = [Vector((r * cos(2 * pi * k / n), r * sin(2 * pi * k / n), 0)) for k in range(n)]
    bm = bmesh.new()
    rows = []
    for p in ring:
        e = p.normalized()
        rows.append([bm.verts.new(p + (e * cos(2 * pi * j / m) + Vector((0, 0, 1)) * sin(2 * pi * j / m)) * r * 0.12)
                     for j in range(m)])
    for i in range(n):
        a, b = rows[i], rows[(i + 1) % n]
        for j in range(m):
            bm.faces.new((a[j], b[j], b[(j + 1) % m], a[(j + 1) % m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P.put(bm, mat, M)
    P.put(bm_cyl(r * 0.24, r * 0.3, 14), mat, M)
    for k in range(4):
        P.put(bm_box(r * 0.8, r * 0.17, r * 0.1, M=R(90 * k + 20, "Z") @ T(r * 0.56, 0, 0)), mat, M)
    hex_nut(P, "bolt", M @ T(0, 0, r * 0.15), af=r * 0.28, h=r * 0.14, washer=False)


def globe_valve(P, at, along, up, r, wheel=0.06, mat="steeldark"):
    """Flanged globe valve on a pipe: body, bonnet with its bolts, yoke, stem and handwheel."""
    at, up = Vector(at), Vector(up).normalized()
    M = T(*at) @ look(along)
    L = r * 2.4
    P.put(bm_lathe([(0, -L), (r * 1.15, -L), (r * 1.2, -L * 0.55), (r * 1.75, -L * 0.2), (r * 1.75, L * 0.2),
                    (r * 1.2, L * 0.55), (r * 1.15, L), (0, L)], 20), mat, M)
    for s in (-1, 1):
        P.put(bm_lathe([(0, -0.006), (r * 2.0, -0.006), (r * 2.0, 0.006), (0, 0.006)], 20), mat, M @ T(0, 0, s * L))
        if hi():
            for k in range(4):
                a = pi / 4 + k * pi / 2
                flat_nut(P, "bolt", M @ T(r * 1.6 * cos(a), r * 1.6 * sin(a), s * (L - 0.006)) @ (R(180, "X") if s > 0 else B.I4), af=0.012)
    Mu = T(*at) @ look(up)
    P.put(bm_lathe([(0, 0), (r * 1.1, 0), (r * 1.1, r * 1.9), (r * 1.55, r * 1.95), (r * 1.55, r * 2.3), (r * 0.7, r * 2.4),
                    (r * 0.5, r * 3.2), (0, r * 3.2)], 18), mat, Mu)
    P.put(bm_cyl(r * 0.2, r * 2.6, 10, M=T(0, 0, r * 4.0)), "steel", Mu)
    handwheel(P, Mu @ T(0, 0, r * 5.0), wheel)


def check_valve(P, at, d, r):
    """Swing check valve with its bolted cap on top and a flow arrow cast on the side."""
    M = T(*at) @ look(d)
    P.put(bm_lathe([(0, -0.055), (r * 1.45, -0.055), (r * 1.45, -0.042), (r * 1.2, -0.04), (r * 1.65, -0.015),
                    (r * 1.65, 0.015), (r * 1.2, 0.04), (r * 1.45, 0.042), (r * 1.45, 0.055), (0, 0.055)], 20),
          "bronze", M)
    P.put(bm_lathe([(0, 0), (r * 1.0, 0), (r * 1.0, r * 1.6), (r * 1.3, r * 1.62), (r * 1.3, r * 1.95), (0, r * 2.0)], 6),
          "bronze", T(*at))


def clamp(P, at, d, r, base_z, w=0.05):
    """Pipe saddle: block from the frame (base_z) up to the pipe, with a strap over it and two bolts."""
    at = Vector(at)
    h = at.z - base_z
    M = T(*at) @ (R(90, "Z") if abs(d[1]) > 0.5 else B.I4)
    P.put(bm_box(w, r * 3.4, h, M=T(0, 0, -h / 2)), "frame", M)
    P.put(bm_lathe([(r, -w * 0.3), (r + 0.006, -w * 0.3), (r + 0.006, w * 0.3), (r, w * 0.3)], 20), "steeldark",
          M @ AX("X"))
    if hi():
        for s in (-1, 1):
            flat_nut(P, "bolt", M @ T(0, s * r * 1.45, 0), af=0.012)


def drum_pt(x, a, r):
    """Point on a cylinder about the boiler axis; a = degrees from the top towards the front (-Y)."""
    return Vector((x, BY - r * sin(radians(a)), BZ + r * cos(radians(a))))


def curved_plate(x0, x1, a0, a1, r, t):
    """Sheet rolled around the drum."""
    bm = bmesh.new()
    n = max(4, int(abs(a1 - a0) / (6 if B.SEG >= 1 else 12)))
    rows = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        rows.append([bm.verts.new(drum_pt(x, a, rr)) for x, rr in ((x0, r), (x1, r), (x1, r + t), (x0, r + t))])
    for p, q in zip(rows, rows[1:]):
        for j in range(4):
            bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def drum_rivets(P, x, a0, a1, r, step=7.0, size=0.008):
    if hi():
        for k in range(int((a1 - a0) / step) + 1):
            a = a0 + step * k
            p = drum_pt(x, a, r)
            rivet(P, "bolt", T(*p) @ look(p - Vector((x, BY, BZ))), r=size)


def rivet_row(P, a, b, n, d, r=0.007, mat="bolt"):
    if hi():
        a, b = Vector(a), Vector(b)
        for k in range(n):
            rivet(P, mat, T(*(a + (b - a) * k / (n - 1))) @ look(d), r=r)


def angle_post(P, x, y, sx, sy, z0, z1, w=0.045, t=0.006, mat="frame"):
    """Angle iron standing at the corner (x, y); sx, sy = where its legs go."""
    P.put(bm_box(w, t, z1 - z0, M=T(x + sx * w / 2, y + sy * t / 2, (z0 + z1) / 2)), mat)
    P.put(bm_box(t, w - t, z1 - z0, M=T(x + sx * t / 2, y + sy * (w + t) / 2, (z0 + z1) / 2)), mat)


def flat(P, a, b, w, t, n, mat="frame"):
    """Flat bar from a to b, its wide face normal to n."""
    a, b, n = Vector(a), Vector(b), Vector(n).normalized()
    z = (b - a).normalized()
    x = n.cross(z).normalized()
    y = z.cross(x)
    M = Matrix(((x.x, y.x, z.x, 0), (x.y, y.y, z.y, 0), (x.z, y.z, z.z, 0), (0, 0, 0, 1)))
    P.put(bm_box(w, t, (b - a).length), mat, T(*((a + b) / 2)) @ M)


def patch(P, M, w, h, mat="cladding", t=0.006):
    """Welded repair plate on a flat wall: plate in the XY plane of M, weld bead around it."""
    P.put(bm_box(w, h, t, M=T(0, 0, t / 2)), mat, M)
    if hi():
        for s in (-1, 1):
            for a, b in (((-w / 2, s * h / 2), (w / 2, s * h / 2)), ((s * w / 2, -h / 2), (s * w / 2, h / 2))):
                n = int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.009)
                for k in range(n + 1):
                    x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
                    P.put(bm_lathe([(0, -0.001), (0.0055, 0.001), (0.004, 0.0045), (0, 0.0055)], 6), "steeldark",
                          M @ T(x, y, 0))


# =============================================================================================== sub-assemblies
def boiler(P):
    Mx = T(0, BY, BZ) @ AX("X")
    L = 1.10
    P.put(bm_lathe([(0, -L - 0.05), (0.2, -L - 0.042), (0.36, -L - 0.018), (0.43, -L + 0.012), (BR, -L + 0.05),
                    (BR, L - 0.05), (0.43, L - 0.012), (0.36, L + 0.018), (0.2, L + 0.042), (0, L + 0.05)], 64),
          "paint_black", Mx)
    for x in (-1.0, -0.36, 0.28, 1.0):                                  # butt straps with rivets
        P.put(bm_lathe([(BR - 0.005, x - 0.035), (BR + 0.009, x - 0.035), (BR + 0.009, x + 0.035),
                        (BR - 0.005, x + 0.035)], 64), "paint_black", Mx)
        for dx in (-0.02, 0.02):
            drum_rivets(P, x + dx, -105, 105, BR + 0.009)
    P.put(curved_plate(0.52, 0.94, 55, 84, BR, 0.009), "cladding")        # repair plate on the bare half
    for x in (0.54, 0.92):
        drum_rivets(P, x, 58, 82, BR + 0.009, 6.0, 0.006)
    # patched sheet cladding over the left half, strapped down
    r1 = BR + 0.020
    for x0, x1, a0, a1 in ((-0.95, -0.66, -112, 96), (-0.655, -0.40, -112, 70), (-0.32, 0.24, -112, 34)):
        P.put(curved_plate(x0, x1, a0, a1, r1, 0.006), "cladding")
        for x in (x0 + 0.018, x1 - 0.018):
            drum_rivets(P, x, a0 + 4, a1 - 3, r1 + 0.006, 13.0, 0.005)
        P.put(curved_plate(x0 + 0.004, x1 - 0.004, a1 - 4, a1, BR - 0.002, 0.024), "steeldark")      # closed lip
        P.put(curved_plate(x0 + 0.004, x1 - 0.004, a0, a0 + 4, BR - 0.002, 0.024), "steeldark")
    for x in (-0.80, -0.04):
        P.put(curved_plate(x - 0.016, x + 0.016, -112, 96 if x < -0.5 else 34, r1 + 0.006, 0.004), "steeldark")
    # ends: manhole on the left (+X), hand-hole and nameplate on the right
    for s in (1, -1):
        Me = T(s * (L + 0.035), BY, BZ) @ AX("X" if s > 0 else "-X")
        rr = 0.17 if s > 0 else 0.11
        P.put(bm_lathe([(0, -0.02), (rr, -0.02), (rr, 0.022), (rr - 0.012, 0.03), (0, 0.03)], 32), "paint_black", Me)
        if hi():
            for k in range(12 if s > 0 else 8):
                a = 2 * pi * k / (12 if s > 0 else 8)
                flat_nut(P, "bolt", Me @ T((rr - 0.025) * cos(a), (rr - 0.025) * sin(a), 0.03), af=0.02)
            for k in range(36):
                a = 2 * pi * k / 36
                rivet(P, "bolt", T(s * (L - 0.004), BY, BZ) @ AX("X" if s > 0 else "-X") @
                      T(0.415 * cos(a), 0.415 * sin(a), 0.002), r=0.009)
        P.put(bm_box(0.14, 0.022, 0.02, M=T(0, 0, 0.045)), "steeldark", Me)                     # grab handle
        for q in (-1, 1):
            P.put(bm_box(0.02, 0.02, 0.03, M=T(q * 0.06, 0, 0.032)), "steeldark", Me)
    # chimney on the +X end
    cx, z0 = 0.72, BZ + BR - 0.05
    Mc = T(cx, BY, 0)
    P.put(bm_lathe([(0, z0), (0.21, z0), (0.205, z0 + 0.065), (0.145, z0 + 0.10), (0, z0 + 0.10)], 32), "paint_black", Mc)
    P.put(bm_lathe([(0.116, 1.60), (0.128, 1.60), (0.128, 1.955), (0.140, 1.958), (0.140, 1.975), (0.116, 1.975)], 32),
          "stack", Mc)
    P.put(bm_cyl(0.117, 0.01, 24, M=T(0, 0, 1.87)), "soot", Mc)
    for z in (1.655, 1.86):
        P.put(bm_lathe([(0.126, z - 0.012), (0.135, z - 0.012), (0.135, z + 0.012), (0.126, z + 0.012)], 32), "steeldark", Mc)
    for k in range(3):                                                    # spark arrester bars
        P.put(bm_box(0.24, 0.008, 0.006, M=R(60 * k, "Z") @ T(0, 0, 1.966)), "steeldark", Mc)
    if hi():
        for k in range(14):
            a = 2 * pi * k / 14
            flat_nut(P, "bolt", Mc @ T(0.172 * cos(a), 0.172 * sin(a), z0 + 0.082), af=0.016)
    # twin spring safety valves on a common saddle
    for x in (0.10, 0.26):
        P.put(bm_lathe([(0, BZ + BR - 0.02), (0.05, BZ + BR - 0.02), (0.05, 1.61), (0.032, 1.62), (0.032, 1.68), (0.044, 1.69),
                        (0.044, 1.765), (0.03, 1.785), (0.012, 1.79), (0.012, 1.81), (0, 1.81)], 20), "bronze", T(x, BY, 0))
        P.put(bm_box(0.012, 0.16, 0.01, M=T(x, BY - 0.07, 1.80) @ R(6, "X")), "steeldark")
        P.put(bm_lathe([(0, 0), (0.02, 0), (0.02, 0.05), (0.028, 0.052), (0.028, 0.06), (0, 0.06)], 14), "bronze",
              T(x, BY + 0.03, 1.725) @ AX("Y"))                           # discharge nozzle


def furnace(P):
    """Riveted casing with I-beam buckstays. The firing hole is a real opening into a lined cavity with the fire bed."""
    t = 0.012
    hx0, hx1, hz0, hz1 = -0.79, -0.47, 0.42, 0.65
    z0, z1, yf = 0.115, FZ1, FY0
    for x0, x1, a, b in ((-FX, hx0, z0, z1), (hx1, FX, z0, z1), (hx0, hx1, z0, hz0), (hx0, hx1, hz1, z1)):
        P.put(bm_box(x1 - x0, t, b - a, M=T((x0 + x1) / 2, yf + t / 2, (a + b) / 2)), "paint_black")
    P.put(bm_box(2 * FX, t, z1 - z0, M=T(0, FY1 - t / 2, (z0 + z1) / 2)), "paint_black")
    for s in (-1, 1):
        P.put(bm_box(t, FY1 - FY0 - 2 * t, z1 - z0, M=T(s * (FX - t / 2), (FY0 + FY1) / 2, (z0 + z1) / 2)), "paint_black")
    P.put(bm_box(2 * FX + 0.03, FY1 - FY0 + 0.03, 0.02, M=T(0, (FY0 + FY1) / 2, 0.12)), "frame")
    for y, s in ((FY0, -1), (FY1, 1)):                                     # flashing angle where the drum sits in
        P.put(bm_box(2 * FX + 0.02, 0.05, 0.008, M=T(0, y - s * 0.02, z1)), "steeldark")
        P.put(bm_box(2 * FX + 0.02, 0.008, 0.045, M=T(0, y + s * 0.004, z1 - 0.02)), "steeldark")
    for s in (-1, 1):                                                      # end plates up to the drum heads
        P.put(bm_box(0.03, FY1 - FY0, 0.008, M=T(s * (FX - 0.01), (FY0 + FY1) / 2, z1)), "steeldark")
    # fire cavity
    ym = (hx0 + hx1) / 2
    d = 0.26
    P.put(bm_box(hx1 - hx0 + 0.04, 0.02, hz1 - hz0 + 0.04, M=T(ym, yf + d, (hz0 + hz1) / 2)), "soot")
    for x in (hx0 - 0.01, hx1 + 0.01):
        P.put(bm_box(0.02, d, hz1 - hz0 + 0.04, M=T(x, yf + d / 2 + t, (hz0 + hz1) / 2)), "soot")
    for z in (hz0 - 0.01, hz1 + 0.01):
        P.put(bm_box(hx1 - hx0 + 0.04, d, 0.02, M=T(ym, yf + d / 2 + t, z)), "soot")
    P.put(bm_box(hx1 - hx0, d - 0.04, 0.03, M=T(ym, yf + d / 2 + 0.03, hz0 + 0.02)), "fx_glow")
    rnd = random.Random(5)
    for k in range(26):
        s = rnd.uniform(0.028, 0.05)
        P.put(bm_box(s, s * 0.8, s * 0.7, M=T(rnd.uniform(hx0 + 0.03, hx1 - 0.03), rnd.uniform(yf + 0.05, yf + d - 0.03),
                                             hz0 + 0.037 + rnd.uniform(0, 0.012)) @ R(rnd.uniform(0, 90), "Z") @
                     R(rnd.uniform(-30, 30), "X")), "coal")
    # door frame, retaining bars, door swung open on its hinges
    for x in (hx0 - 0.02, hx1 + 0.02):
        P.put(bm_box(0.045, 0.028, hz1 - hz0 + 0.09, M=T(x, yf - 0.012, (hz0 + hz1) / 2)), "iron")
    for z in (hz0 - 0.02, hz1 + 0.02):
        P.put(bm_box(hx1 - hx0 + 0.085, 0.030, 0.045, M=T(ym, yf - 0.012, z)), "iron")
    for k in range(2):
        P.put(bm_box(hx1 - hx0 + 0.02, 0.014, 0.014, M=T(ym, yf - 0.002, hz0 + 0.035 + 0.035 * k)), "steeldark")
    hinge = Vector((hx0 - 0.035, yf - 0.038, 0))
    Md = T(*hinge) @ R(-104, "Z")
    w, h = hx1 - hx0 + 0.03, hz1 - hz0 + 0.03
    P.put(bm_box(w, 0.02, h, M=T(w / 2 + 0.012, 0, (hz0 + hz1) / 2)), "iron", Md)
    P.put(bm_box(w * 0.8, 0.02, h * 0.75, M=T(w / 2 + 0.012, 0.018, (hz0 + hz1) / 2)), "soot", Md)
    for z in (hz0 + 0.04, hz1 - 0.04):
        P.put(bm_box(w * 0.85, 0.008, 0.03, M=T(w * 0.43, -0.013, z)), "steeldark", Md)
        P.put(bm_cyl(0.011, 0.06, 12, M=T(hinge.x, hinge.y, z)), "steeldark")
        P.put(bm_box(0.026, 0.04, 0.034, M=T(hinge.x, yf - 0.018, z)), "steeldark")
        rivet_row(P, Md @ Vector((0.07, -0.017, z)), Md @ Vector((w * 0.78, -0.017, z)), 3,
                  Md.to_3x3() @ Vector((0, -1, 0)), 0.006)
    P.put(bm_box(0.018, 0.05, 0.018, M=T(w - 0.03, -0.03, (hz0 + hz1) / 2)), "steeldark", Md)
    P.put(bm_cyl(0.010, 0.12, 10, M=T(w - 0.03, -0.055, (hz0 + hz1) / 2)), "steeldark", Md)
    # ash door under it
    P.put(bm_box(0.36, 0.022, 0.15, M=T(ym, yf - 0.010, 0.27)), "iron")
    for k in range(4):
        P.put(bm_box(0.26, 0.012, 0.012, M=T(ym, yf - 0.024, 0.225 + 0.03 * k) @ R(30, "X")), "steeldark")
    P.put(bm_box(0.02, 0.03, 0.06, M=T(ym + 0.155, yf - 0.03, 0.27)), "steeldark")
    # buckstays (I-beams) with tie rods over the casing, front and back
    for y, s in ((FY0, -1), (FY1, 1)):
        for x in ((-0.30, 0.30, 0.78) if s < 0 else (-0.80, -0.28, 0.28, 0.80)):
            P.put(bm_box(0.062, 0.008, z1 - 0.14, M=T(x, y + s * 0.004, (z1 + 0.14) / 2)), "frame")
            P.put(bm_box(0.008, 0.040, z1 - 0.14, M=T(x, y + s * 0.024, (z1 + 0.14) / 2)), "frame")
            P.put(bm_box(0.062, 0.008, z1 - 0.14, M=T(x, y + s * 0.046, (z1 + 0.14) / 2)), "frame")
    for y, s in ((FY0, -1), (FY1, 1)):
        for z in (0.17, 0.40, 0.70, 0.91):
            for a, b in (((-1.05, -0.86), (0.36, 0.72), (0.84, 0.88)) if s < 0 else
                         ((-1.05, -0.86), (-0.74, -0.34), (-0.22, 0.22), (0.34, 0.74), (0.86, 1.05))):
                rivet_row(P, (a, y, z), (b, y, z), max(2, int((b - a) / 0.07)), (0, s, 0))
    for s in (-1, 1):
        for y in (FY0 + 0.05, FY1 - 0.05):
            rivet_row(P, (s * FX, y, 0.17), (s * FX, y, 0.92), 12, (s, 0, 0))
        for c in ((s * FX, FY0), (s * FX, FY1)):
            angle_post(P, c[0] + s * 0.006, c[1] + (-0.006 if c[1] < 0.5 else 0.006), -s, 1 if c[1] < 0.5 else -1,
                       0.13, z1, 0.05, 0.007, "steeldark")
    # clean-out doors at the back, repair plate at the side
    for x in (-0.54, 0.54):
        P.put(bm_box(0.30, 0.020, 0.24, M=T(x, FY1 + 0.010, 0.55)), "iron")
        P.put(bm_box(0.035, 0.018, 0.30, M=T(x, FY1 + 0.027, 0.55)), "steeldark")
        P.put(bm_cyl(0.013, 0.05, 12, M=T(x, FY1 + 0.045, 0.55) @ AX("Y")), "steel")
        P.put(bm_box(0.11, 0.014, 0.02, M=T(x, FY1 + 0.064, 0.55) @ R(25, "Y")), "steeldark")
        for s in (-1, 1):
            P.put(bm_box(0.05, 0.045, 0.02, M=T(x, FY1 + 0.020, 0.55 + s * 0.155)), "steeldark")
    patch(P, T(-FX, 0.78, 0.46) @ AX("-X"), 0.26, 0.24)
    patch(P, T(0.54, FY0, 0.78) @ AX("-Y"), 0.28, 0.16)


def silo(P, s):
    """Closed coal silo: belt mouth flush with the side face of the upper layer, hopper, slide gate, chute into the
    furnace wall; four angle legs down to the frame."""
    cx, cy, hx, hy, z0, z1 = s * 1.18, -0.04, 0.25, 0.24, 1.08, 1.72
    P.put(bm_box(2 * hx, 2 * hy, z1 - z0, M=T(cx, cy, (z0 + z1) / 2)), "paint_green2")
    tx = s * 1.02
    P.put(loft(rect(cx, cy, hx, hy, z0), rect(tx, cy, 0.10, 0.09, 0.86)), "paint_green2")
    for z, w in ((z0, 0.02), (1.31, 0.014)):                                # stiffener girts
        P.put(bm_box(2 * hx + 2 * w, 2 * hy + 2 * w, 0.03, M=T(cx, cy, z)), "frame")
    P.put(bm_box(2 * hx + 0.05, 2 * hy + 0.05, 0.016, M=T(cx, cy, z1 + 0.008)), "paint_green2")          # lid
    P.put(bm_box(0.26, 0.24, 0.014, M=T(cx, cy - 0.03, z1 + 0.023)), "steeldark")                         # hatch
    for q in (-1, 1):
        P.put(bm_cyl(0.010, 0.06, 10, M=T(cx + q * 0.08, cy + 0.095, z1 + 0.03) @ AX("X")), "steeldark")
        P.put(bm_box(0.012, 0.012, 0.03, M=T(cx + q * 0.04, cy - 0.11, z1 + 0.042)), "steeldark")
    P.put(bm_box(0.092, 0.012, 0.012, M=T(cx, cy - 0.11, z1 + 0.058)), "steeldark")
    for xx, yy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):                     # legs run up the corners of the box
        px, py = cx + xx * (hx + 0.004), cy + yy * (hy + 0.004)
        angle_post(P, px, py, -xx, -yy, 0.11, z1)
        P.put(bm_box(0.085, 0.07, 0.012, M=T(px - xx * 0.02, py - yy * 0.02, 0.121)), "frame")
        if hi():
            for z in (1.15, 1.25, 1.40, 1.52, 1.64):
                rivet(P, "bolt", T(px - xx * 0.024, py, z) @ AX("Y" if yy > 0 else "-Y"), r=0.006)
                rivet(P, "bolt", T(px, py - yy * 0.024, z) @ AX("X" if xx > 0 else "-X"), r=0.006)
    yb = cy - hy - 0.0065                                                  # front bracing
    for a, b in (((cx - hx + 0.02, 0.18), (cx + hx - 0.02, 0.82)), ((cx + hx - 0.02, 0.18), (cx - hx + 0.02, 0.82))):
        flat(P, (a[0], yb, a[1]), (b[0], yb, b[1]), 0.032, 0.006, (0, 1, 0))
    P.put(bm_cyl(0.035, 0.014, 16, M=T(cx, yb, 0.5) @ AX("Y")), "frame")
    # belt mouth: collar, flange flush with x = +-1.5, dark throat with coal and rubber strips
    xw, zc = s * 1.43, 1.5
    for dy, dz, sy, sz in ((-0.165, 0, 0.03, 0.36), (0.165, 0, 0.03, 0.36), (0, 0.165, 0.30, 0.03), (0, -0.165, 0.30, 0.03)):
        P.put(bm_box(0.064, sy, sz, M=T(s * 1.460, dy, zc + dz)), "steeldark")
    for dy, dz, sy, sz in ((-0.19, 0, 0.05, 0.43), (0.19, 0, 0.05, 0.43), (0, 0.19, 0.33, 0.05), (0, -0.19, 0.33, 0.05)):
        P.put(bm_box(0.012, sy, sz, M=T(s * 1.494, dy, zc + dz)), "frame")
    if hi():
        for dy in (-0.19, -0.095, 0.0, 0.095, 0.19):
            for dz in (-0.19, 0.19):
                flat_nut(P, "bolt", T(s * 1.488, dy, zc + dz) @ AX("-X" if s > 0 else "X"), af=0.016)
    P.put(bm_box(0.006, 0.30, 0.30, M=T(xw + s * 0.004, 0, zc)), "soot")
    rnd = random.Random(11 + s)
    for k in range(22):
        z = rnd.uniform(0, 0.07)
        q = rnd.uniform(0.026, 0.046)
        P.put(bm_box(q, q * 0.8, q * 0.75, M=T(s * rnd.uniform(1.44, 1.468), rnd.uniform(-0.125, 0.125), zc - 0.135 + z) @
                     R(rnd.uniform(0, 90), "Z") @ R(rnd.uniform(-35, 35), "X")), "coal")
    for k in range(5):
        P.put(bm_box(0.004, 0.052, 0.17, M=T(s * 1.474, -0.112 + 0.056 * k, zc + 0.065) @ R(s * (2 + k % 2 * 3), "Y")), "rubber")
    # slide gate and chute
    P.put(bm_box(0.26, 0.24, 0.020, M=T(tx, cy, 0.862)), "frame")
    P.put(bm_box(0.17, 0.16, 0.008, M=T(tx, cy - 0.17, 0.862)), "steel")
    P.put(bm_box(0.12, 0.016, 0.03, M=T(tx, cy - 0.25, 0.862)), "steeldark")
    q0 = rect(tx, cy, 0.10, 0.09, 0.853)
    q1 = [(tx - 0.10, FY0, 0.40), (tx + 0.10, FY0, 0.40), (tx + 0.10, FY0, 0.60), (tx - 0.10, FY0, 0.60)]
    P.put(loft(q0, q1), "paint_black")
    for dx, dz, sx, sz in ((-0.118, 0, 0.036, 0.27), (0.118, 0, 0.036, 0.27), (0, 0.118, 0.2, 0.036), (0, -0.118, 0.2, 0.036)):
        if abs(tx + dx) < FX - 0.005 or dx == 0:
            P.put(bm_box(sx, 0.014, sz, M=T(tx + dx, FY0 - 0.007, 0.50 + dz)), "steeldark")
    patch(P, T(cx - s * 0.06, cy - hy, 1.46) @ AX("-Y"), 0.20, 0.16)
    P.put(bm_box(0.13, 0.010, 0.11, M=T(cx + s * 0.10, cy - hy - 0.005, 1.20)), "steeldark")             # poke hole


def feed_water(P):
    """Four inlets, each flush with its face, into one ring header, then tank -> injector -> boiler."""
    r = 0.035
    flange(P, (0, 0, 0), (0, 0, -1), r, 0.10, 0.016, 6, af=0.015)
    tube(P, [(0, 0, 0.005), (0, 0, HZ)], r)
    for s in (1, -1):
        flange(P, (s * 1.5, 0, 0.5), (s, 0, 0), r, 0.10, 0.016, 6, af=0.015)
        check_valve(P, (s * 1.40, 0, 0.5), (s, 0, 0), r)
        tube(P, [(s * 1.495, 0, 0.5), (s * 1.25, 0, 0.5), (s * 1.25, 0, HZ)], r, bend=0.07)
        tube(P, [(s * 1.25, 0, HZ), (0, 0, HZ)], r)
    flange(P, (0, 1.5, 0.5), (0, 1, 0), r, 0.10, 0.016, 6, af=0.015)
    check_valve(P, (0, 1.40, 0.5), (0, 1, 0), r)
    tube(P, [(0, 1.495, 0.5), (0, 1.25, 0.5), (0, 1.25, HZ), (1.25, 1.25, HZ), (1.25, 0, HZ)], r, bend=0.075)
    tee(P, (1.25, 0, HZ), r, [(0, 0, 1), (-1, 0, 0), (0, 1, 0)])
    tee(P, (-1.25, 0, HZ), r, [(0, 0, 1), (1, 0, 0)])
    tee(P, (0, 0, HZ), r, [(1, 0, 0), (-1, 0, 0), (0, 0, -1)])
    tee(P, (0.80, 0, HZ), r, [(1, 0, 0), (-1, 0, 0), (0, -1, 0)])
    for x in (-0.25, 0.25):
        clamp(P, (x, 0, HZ), (1, 0, 0), r, 0.115)
    clamp(P, (0.6, 1.25, HZ), (1, 0, 0), r, 0.105)
    for y in (0.20, 1.06):
        clamp(P, (1.25, y, HZ), (0, 1, 0), r, 0.105)
    # into the tank
    tube(P, [(0.80, 0, HZ), (0.80, -0.365, HZ)], r)
    flange(P, (0.80, -0.362, HZ), (0, -1, 0), r, 0.075, 0.012, 4, af=0.013)
    # tank -> injector -> check valve -> nozzle on the drum front
    q = 0.022
    P.put(bm_lathe([(0, 0), (0.045, 0), (0.045, 0.012), (0, 0.012)], 16), "steeldark", T(0.62, -0.362, 0.38) @ AX("Y"))
    tube(P, [(0.62, -0.365, 0.38), (0.62, 0.07, 0.38), (0.62, 0.07, BZ), (0.62, BY - BR + 0.02, BZ)], q, "copper", bend=0.06)
    P.put(bm_lathe([(0, 0.52), (0.030, 0.52), (0.030, 0.55), (0.046, 0.57), (0.046, 0.64), (0.028, 0.68), (0.028, 0.72),
                    (0, 0.72)], 18), "bronze", T(0.62, 0.07, 0))
    a, b = Vector((0.62, 0.07, 0.61)), Vector((0.695, 0.027, 0.61))
    seg(P, a, b, 0.012, "bronze", 12)
    handwheel(P, T(*b) @ look(b - a), 0.034)
    check_valve(P, (0.62, 0.07, 0.90), (0, 0, 1), q)
    P.put(bm_lathe([(0, 0), (0.055, 0), (0.055, 0.014), (0.032, 0.02), (0, 0.02)], 20), "steeldark",
          T(0.62, BY - BR + 0.004, BZ) @ AX("-Y"))
    flat(P, (0.62, 0.095, 0.78), (0.62, FY0, 0.78), 0.03, 0.008, (0, 0, 1))                             # bracket
    P.put(bm_lathe([(q, -0.012), (q + 0.008, -0.012), (q + 0.008, 0.012), (q, 0.012)], 16), "steeldark", T(0.62, 0.07, 0.78))


def tank(P):
    x0, x1, y0, y1, z0, z1 = 0.52, 1.42, -1.42, -0.36, 0.12, 0.84
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    P.put(bm_box(x1 - x0, y1 - y0, z1 - z0, M=T(cx, cy, (z0 + z1) / 2)), "paint_green2")
    for z in (0.15, 0.49, 0.825):                                          # angle girts
        P.put(bm_box(x1 - x0 + 0.024, y1 - y0 + 0.024, 0.026, M=T(cx, cy, z)), "frame")
    for xx, yy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        sx, sy = (1 if xx == x0 else -1), (1 if yy == y0 else -1)
        angle_post(P, xx - sx * 0.006, yy - sy * 0.006, sx, sy, z0, z1 + 0.002, 0.045, 0.007)
    for x in (0.74, 0.97, 1.20):
        rivet_row(P, (x, y0, 0.20), (x, y0, 0.44), 5, (0, -1, 0), 0.006)
        rivet_row(P, (x, y0, 0.54), (x, y0, 0.78), 5, (0, -1, 0), 0.006)
    for y in (-1.16, -0.89, -0.62):
        rivet_row(P, (x1, y, 0.20), (x1, y, 0.44), 5, (1, 0, 0), 0.006)
        rivet_row(P, (x1, y, 0.54), (x1, y, 0.78), 5, (1, 0, 0), 0.006)
    # filler hatch with strap and wing nut
    P.put(bm_lathe([(0, z1 - 0.01), (0.15, z1 - 0.01), (0.15, z1 + 0.035), (0.165, z1 + 0.04), (0.165, z1 + 0.055), (0, z1 + 0.06)],
                   32), "steeldark", T(1.02, -0.92, 0))
    P.put(bm_box(0.40, 0.04, 0.010, M=T(1.02, -0.92, z1 + 0.066)), "frame")
    for q in (-1, 1):
        P.put(bm_box(0.012, 0.04, 0.07, M=T(1.02 + q * 0.195, -0.92, z1 + 0.034)), "frame")
    P.put(bm_cyl(0.011, 0.04, 10, M=T(1.02, -0.92, z1 + 0.085)), "steel")
    P.put(bm_box(0.09, 0.012, 0.022, M=T(1.02, -0.92, z1 + 0.092)), "steeldark")
    # level glass on the front
    gx, gy = 0.66, y0 - 0.034
    for z in (0.24, 0.72):
        P.put(bm_box(0.034, 0.05, 0.034, M=T(gx, y0 - 0.022, z)), "bronze")
        P.put(bm_lathe([(0, 0), (0.016, 0), (0.016, 0.022), (0, 0.022)], 6), "bronze", T(gx, gy, z - 0.008 + (0.02 if z < 0.5 else -0.026)))
    P.put(bm_cyl(0.010, 0.44, 12, M=T(gx, gy, 0.48)), "fx_liquid")
    for q in (-1, 1):
        P.put(bm_cyl(0.003, 0.46, 6, M=T(gx + q * 0.017, gy - 0.006, 0.48)), "steel")
    # drain cock
    P.put(bm_cyl(0.016, 0.07, 12, M=T(1.28, y0 - 0.025, 0.21) @ AX("Y")), "bronze")
    P.put(bm_box(0.07, 0.010, 0.014, M=T(1.28, y0 - 0.045, 0.232)), "paint_red")
    patch(P, T(1.10, y0, 0.65) @ AX("-Y"), 0.24, 0.18)
    patch(P, T(x1, -0.80, 0.34) @ AX("X"), 0.20, 0.22)


def deck(P):
    """Operator side: tread plate, yellow rail, lubricant drum with its line to the engine's lubricator."""
    P.put(bm_box(0.98, 1.06, 0.010, M=T(-0.935, -0.89, 0.125)), "tread")
    P.put(bm_box(0.98, 0.010, 0.045, M=T(-0.935, -1.424, 0.11)), "frame")
    posts = [(-1.405, -0.40), (-1.405, -0.90), (-1.405, -1.405), (-0.90, -1.405)]
    r = 0.016
    for x, y in posts:
        P.put(bm_cyl(0.034, 0.010, 16, M=T(x, y, 0.135)), "hazard")
        if (x, y) != posts[0] and (x, y) != posts[-1]:
            P.put(bm_cyl(r, 0.80, 12, M=T(x, y, 0.53)), "hazard")
    tube(P, [(-1.405, -0.40, 0.13), (-1.405, -0.40, 0.95), (-1.405, -1.405, 0.95), (-0.90, -1.405, 0.95), (-0.90, -1.405, 0.13)],
         r, "hazard", bend=0.06, segs=12)
    tube(P, [(-1.405, -0.40, 0.55), (-1.405, -1.405, 0.55), (-0.90, -1.405, 0.55)], r * 0.85, "hazard", bend=0.05, segs=12)
    # 60 L lubricant drum in a cradle strap
    dx, dy = -1.13, -1.10
    P.put(bm_lathe([(0, 0.13), (0.185, 0.13), (0.195, 0.14), (0.19, 0.15), (0.19, 0.30), (0.198, 0.31), (0.19, 0.32), (0.19, 0.49),
                    (0.198, 0.50), (0.19, 0.51), (0.19, 0.67), (0.195, 0.68), (0.195, 0.695), (0.183, 0.695), (0.180, 0.68),
                    (0, 0.68)], 36), "stack", T(dx, dy, 0))
    for a, rr in ((40, 0.12), (220, 0.12)):
        P.put(bm_cyl(0.026, 0.016, 12, M=T(dx + rr * cos(radians(a)), dy + rr * sin(radians(a)), 0.686)), "bronze")
    P.put(bm_lathe([(0.190, 0.40), (0.197, 0.40), (0.197, 0.43), (0.190, 0.43)], 36), "steeldark", T(dx, dy, 0))
    flat(P, (dx - 0.19, dy, 0.415), (-1.40, dy, 0.415), 0.03, 0.008, (0, 1, 0), "steeldark")
    flat(P, (-1.40, dy - 0.02, 0.415), (-1.40, dy - 0.02, 0.56), 0.03, 0.008, (1, 0, 0), "steeldark")
    # oil line: tap at the foot of the drum, along the deck, up to the lubricator box on the bed
    ox = dx + 0.185
    P.put(bm_cyl(0.015, 0.06, 12, M=T(ox + 0.015, dy, 0.19) @ AX("X")), "bronze")
    P.put(bm_box(0.012, 0.05, 0.010, M=T(ox + 0.02, dy, 0.208)), "paint_red")
    tube(P, [(ox + 0.03, dy, 0.19), (ox + 0.09, dy, 0.19), (ox + 0.09, dy, 0.145), (-0.37, dy, 0.145), (-0.37, dy, 0.47),
             (-0.335, dy, 0.47)], 0.0085, "copper", bend=0.03, segs=10, weld=False)
    for x in (-0.72, -0.48):
        P.put(bm_box(0.02, 0.05, 0.004, M=T(x, dy, 0.155)), "steeldark")
        for q in (-1, 1):
            P.put(bm_box(0.02, 0.012, 0.026, M=T(x, dy + q * 0.016, 0.142)), "steeldark")


def engine_frame(P):
    """Cast bed with an open crank pit, three bearings, windowed crankcase, guides carried by the frame, cylinders."""
    y0, y1 = -1.165, -0.165
    for s in (-1, 1):
        P.put(bm_box(0.09, y1 - y0, 0.26, M=T(s * 0.245, (y0 + y1) / 2, 0.24)), "iron")
        P.put(bm_box(0.055, y1 - y0 + 0.02, 0.03, M=T(s * 0.305, (y0 + y1) / 2, 0.125)), "iron")
        if hi():
            for y in (-1.08, -0.82, -0.56, -0.30):
                flat_nut(P, "bolt", T(s * 0.31, y, 0.14), af=0.022)
    P.put(bm_box(0.42, y1 - y0 - 0.02, 0.03, M=T(0, (y0 + y1) / 2, 0.135)), "soot")
    bearings = (-0.22, -0.70, -1.12)
    for y in bearings:
        P.put(bm_box(0.42, 0.09, 0.285, M=T(0, y, 0.2625)), "iron")
        pillow_block(P, y, floor=0.37, paint="iron", foot_w=0.09, depth=0.08, plate=False)
    # crankcase: six ribbed columns, side panels with windows, top deck
    ys = (-1.115, -0.70, -0.305)
    for s in (-1, 1):
        for y in ys:
            P.put(loft(rect(s * 0.25, y, 0.042, 0.045, 0.36), rect(s * 0.25, y, 0.034, 0.036, 1.20)), "iron")
            P.put(bm_box(0.018, 0.022, 0.78, M=T(s * 0.292, y, 0.77)), "iron")
        for a, b in zip(ys, ys[1:]):
            c, w = (a + b) / 2, b - a - 0.07
            P.put(bm_box(0.018, w, 0.23, M=T(s * 0.262, c, 0.475)), "iron")          # lower panel
            P.put(bm_box(0.022, w + 0.01, 0.03, M=T(s * 0.264, c, 0.60)), "iron")
            P.put(bm_box(0.018, w, 0.11, M=T(s * 0.255, c, 1.135)), "iron")          # upper panel
            P.put(bm_box(0.030, w + 0.02, 0.034, M=T(s * 0.250, c, 0.765)), "iron")  # girt that carries the guides
            if hi():
                for yy in (c - w / 2 + 0.03, c, c + w / 2 - 0.03):
                    flat_nut(P, "bolt", T(s * 0.271, yy, 0.42) @ AX("X" if s > 0 else "-X"), af=0.016)
                    flat_nut(P, "bolt", T(s * 0.264, yy, 1.135) @ AX("X" if s > 0 else "-X"), af=0.016)
    P.put(bm_box(0.62, 0.92, 0.045, M=T(0, -0.705, 1.212)), "iron")
    for y in CYL_Y:
        for s in (-1, 1):                                                   # crosshead guides: girt to deck
            P.put(bm_box(0.022, 0.07, 0.43, M=T(s * 0.091, y, 0.975)), "steel")
            P.put(bm_box(0.145, 0.045, 0.030, M=T(s * 0.172, y, 0.775)), "iron")
            P.put(bm_box(0.05, 0.08, 0.02, M=T(s * 0.108, y, 1.180)), "iron")
            if hi():
                flat_nut(P, "bolt", T(s * 0.102, y, 0.775) @ AX("X" if s < 0 else "X"), af=0.014)
        Mc = T(0, y, 0)
        P.put(bm_lathe([(0, 1.23), (0.165, 1.23), (0.165, 1.262), (0.142, 1.268), (0.142, 1.545), (0.162, 1.55), (0.162, 1.572),
                        (0.158, 1.576), (0.158, 1.598), (0.10, 1.612), (0.06, 1.63), (0, 1.63)], 40), "paint_green2", Mc)
        for k in range(10):
            a = 2 * pi * (k + 0.5) / 10
            hex_nut(P, "bolt", Mc @ T(0.137 * cos(a), 0.137 * sin(a), 1.597), af=0.02, h=0.012, stud=0.01, washer=hi())
        P.put(bm_lathe([(0, 1.135), (0.034, 1.135), (0.034, 1.15), (0.052, 1.155), (0.052, 1.17), (0.036, 1.175), (0.036, 1.20),
                        (0, 1.20)], 20), "bronze", Mc)                      # piston-rod gland
        # drain cock and its tail pipe on the +X side
        tube(P, [(0.13, y, 1.285), (0.215, y, 1.285), (0.215, y, 1.245)], 0.008, "copper", bend=0.02, segs=8, weld=False)
        P.put(bm_box(0.026, 0.022, 0.022, M=T(0.18, y, 1.285)), "bronze")
        P.put(bm_box(0.008, 0.008, 0.04, M=T(0.18, y, 1.31)), "paint_red")
    P.put(bm_box(0.17, 0.30, 0.22, M=T(0, -0.70, 1.41)), "paint_green2")           # cast bridge between the cylinders
    # slide-valve chest, square to the valve line (it leans TILT from the crank axis)
    Mv = T(0, -0.60, AXZ) @ R(-TILT, "Y")
    P.put(bm_box(0.13, 0.66, 0.27, M=T(0, 0, 0.945)), "paint_green2", Mv)
    P.put(bm_box(0.15, 0.68, 0.018, M=T(0, 0, 1.085)), "paint_green2", Mv)
    P.put(bm_box(0.014, 0.60, 0.21, M=T(-0.070, 0, 0.945)), "iron", Mv)
    for yy in (-0.27, -0.09, 0.09, 0.27):
        for zz in (0.86, 1.03):
            hex_nut(P, "bolt", Mv @ T(-0.077, yy, zz) @ AX("-X"), af=0.018, h=0.011, stud=0.008)
    for yy in (-0.84, -0.36):                                              # feet that carry the chest on the deck
        P.put(loft(rect(-0.215, yy, 0.055, 0.035, 1.225), rect(-0.225, yy, 0.045, 0.028, 1.32)), "iron")
    for y in CYL_Y:                                                         # steam passages chest -> cylinder
        P.put(bm_box(0.17, 0.15, 0.20, M=T(-0.13, y, 1.40)), "paint_green2")
    for y in ECC_Y:                                                         # valve spindle glands, through the deck
        Me = T(0, y, AXZ) @ R(-TILT, "Y")
        P.put(bm_lathe([(0.0095, 0.655), (0.026, 0.655), (0.026, 0.67), (0.018, 0.675), (0.018, 0.83), (0.0095, 0.83)], 16),
              "bronze", Me)
    # lubricator box on the -X side of the bed (oil line from the drum)
    P.put(bm_box(0.055, 0.12, 0.12, M=T(-0.305, -1.06, 0.47)), "steeldark")
    P.put(bm_box(0.065, 0.13, 0.012, M=T(-0.305, -1.06, 0.535)), "bronze")
    P.put(bm_cyl(0.013, 0.02, 12, M=T(-0.342, -1.04, 0.49) @ AX("X")), "fx_liquid")


def steam_lines(P):
    r = 0.035
    # main: drum nozzle -> stop valve -> governor -> valve chest
    P.put(bm_lathe([(0, BZ + BR - 0.02), (0.075, BZ + BR - 0.02), (0.075, BZ + BR + 0.028), (0, BZ + BR + 0.028)], 24),
          "paint_black", T(SX, BY, 0))
    Mv = T(0, 0, AXZ) @ R(-TILT, "Y")
    top = Mv @ Vector((0, 0, 1.094))
    tube(P, [(SX, BY, BZ + BR), (SX, BY, SZ), (SX, -0.62, SZ), (top.x, -0.62, SZ - 0.06), (top.x, -0.62, top.z - 0.01)], r,
         bend=0.065)
    P.put(bm_lathe([(0, -0.02), (0.075, -0.02), (0.075, 0.010), (0.045, 0.018), (0, 0.018)], 20), "steeldark",
          T(top.x, -0.62, top.z) @ R(-TILT * 0.5, "Y"))
    for k in range(6):
        a = 2 * pi * k / 6
        hex_nut(P, "bolt", T(top.x, -0.62, top.z) @ R(-TILT * 0.5, "Y") @ T(0.06 * cos(a), 0.06 * sin(a), 0.010), af=0.015, h=0.009)
    globe_valve(P, (SX, 0.16, SZ), (0, 1, 0), (0, 0, 1), r, wheel=0.075)
    # exhaust: cylinder casting -> straight up to the steam port over the centre; branch with a valve to the chimney
    e = 0.040
    flange(P, (0, -0.325, 1.41), (0, -1, 0), e, 0.085, 0.014, 6, af=0.014)
    tube(P, [(0, -0.325, 1.41), (0, 0, 1.41), (0, 0, 1.99)], e, bend=0.11)
    flange(P, (0, 0, 2.0), (0, 0, 1), e, 0.105, 0.018, 8, af=0.016)
    tee(P, (0, 0, 1.73), e, [(0, 0, 1), (0, 0, -1), (1, 0, 0)])
    tube(P, [(0, 0, 1.73), (0.72, 0, 1.73), (0.72, BY - 0.10, 1.73)], e, bend=0.11)
    globe_valve(P, (0.33, 0, 1.73), (1, 0, 0), (0, -0.5, 0.87), e * 0.92, wheel=0.07)
    P.put(bm_lathe([(0, 0), (0.07, 0), (0.07, 0.014), (0.048, 0.02), (0, 0.02)], 20), "steeldark", T(0.72, BY - 0.128, 1.73) @ AX("-Y"))
    # stay from the drum to the riser
    P.put(bm_lathe([(e, -0.016), (e + 0.008, -0.016), (e + 0.008, 0.016), (e, 0.016)], 20), "steeldark", T(0, 0, 1.56))
    flat(P, (0, e, 1.56), (0, 0.34, 1.44), 0.032, 0.008, (1, 0, 0), "steeldark")
    flat(P, (0, 0.33, 1.47), (0, 0.375, 1.485), 0.07, 0.07, (1, 0, 0), "steeldark")


def governor_body(P):
    """Static part of the Pickering governor: throttle body on the steam main, bevel box, pulley bracket and belt."""
    Mg = T(SX, -0.245, 0)
    P.put(bm_lathe([(0, -0.07), (0.052, -0.07), (0.06, -0.04), (0.06, 0.04), (0.052, 0.07), (0, 0.07)], 20), "iron",
          T(SX, -0.245, SZ) @ AX("Y"))
    P.put(bm_lathe([(0, SZ), (0.036, SZ), (0.036, 1.745), (0.045, 1.75), (0.045, 1.765), (0.034, 1.77), (0.034, 1.828),
                    (0.016, 1.838), (0, 1.838)], 18), "iron", Mg)
    P.put(bm_lathe([(0, 0), (0.020, 0), (0.020, 0.062), (0, 0.062)], 14), "iron", T(SX, -0.235, GOV_Z) @ AX("Y"))
    # flat belt: crankshaft pulley (r 0.070) up to the governor pulley (r 0.065)
    c0, c1 = Vector((0, AXZ)), Vector((SX, GOV_Z))
    r0, r1 = 0.0715, 0.0665
    d = c1 - c0
    L, base = d.length, math.atan2(d.y, d.x)
    off = math.acos((r0 - r1) / L)
    n = 14 if hi() else 8
    loop = [c0 + r0 * Vector((cos(a), sin(a))) for a in [base + off + (2 * pi - 2 * off) * k / n for k in range(n + 1)]]
    loop += [c1 + r1 * Vector((cos(a), sin(a))) for a in [base - off + 2 * off * k / n for k in range(n + 1)]]
    m = len(loop)
    bm = bmesh.new()
    rows = []
    for i, p in enumerate(loop):
        t = (loop[(i + 1) % m] - loop[i - 1]).normalized()
        o = Vector((t.y, -t.x))
        rows.append([bm.verts.new((q.x, y, q.y)) for q, y in ((p, GOV_Y - 0.013), (p, GOV_Y + 0.013), (p + o * 0.004, GOV_Y + 0.013),
                                                               (p + o * 0.004, GOV_Y - 0.013))])
    for i in range(m):
        a, b = rows[i], rows[(i + 1) % m]
        for j in range(4):
            bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P.put(bm, "rubber")


def flywheel_guard(P):
    """Yellow bar guard on the frame: hoop band over the wheel, radial bars and rings in front, open at the shaft."""
    R0, ya, yb = 0.385, -1.337, -1.187
    zb = 0.12
    low = math.degrees(math.asin((AXZ - zb) / R0))
    n = 30
    arc = [radians(-low + (180 + 2 * low) * k / n) for k in range(n + 1)]
    for y in (ya, yb):                                                     # two hoops and cross slats between them
        tube_pts = [Vector((R0 * cos(a), y, AXZ + R0 * sin(a))) for a in arc]
        P.put(sweep(tube_pts, 0.011, 10 if hi() else 6), "hazard")
    for k in range(13):
        a = radians(-low + 4 + (180 + 2 * low - 8) * k / 12)
        seg(P, (R0 * cos(a), ya, AXZ + R0 * sin(a)), (R0 * cos(a), yb, AXZ + R0 * sin(a)), 0.006, "hazard", 8 if hi() else 5)
    Mr = T(0, ya, AXZ) @ AX("Y")
    for rr in (0.088, 0.235):
        P.put(bm_lathe([(rr - 0.007, -0.005), (rr + 0.007, -0.005), (rr + 0.007, 0.005), (rr - 0.007, 0.005)], 36), "hazard", Mr)
    for k in range(16):
        a = 2 * pi * (k + 0.5) / 16
        r1 = R0 if sin(a) * R0 > zb - AXZ else (zb - AXZ) / sin(a)
        seg(P, (0.088 * cos(a), ya, AXZ + 0.088 * sin(a)), (r1 * cos(a), ya, AXZ + r1 * sin(a)), 0.006, "hazard", 8 if hi() else 5)
    xf = R0 * cos(radians(low))
    P.put(bm_box(2 * xf + 0.08, 0.035, 0.010, M=T(0, ya, zb + 0.004)), "hazard")
    for s in (-1, 1):
        P.put(bm_box(0.08, abs(yb - ya) + 0.05, 0.010, M=T(s * xf, (ya + yb) / 2, zb)), "hazard")
        for y in (ya + 0.04, yb - 0.04):
            hex_nut(P, "bolt", T(s * (xf + 0.018), y, zb + 0.005), af=0.018, h=0.011, washer=hi(), stud=0.006 if hi() else 0)


def instruments(P):
    """On the drum front, facing the operator: water column with its glass, pressure gauge on a siphon."""
    x = -0.60
    yc = 0.135
    for z in (1.00, 1.36):
        ys = BY - math.sqrt(BR * BR - (z - BZ) ** 2)
        tube(P, [(x, ys + 0.03, z), (x, yc, z)], 0.013, "pipe", segs=12)
        P.put(bm_lathe([(0, 0), (0.034, 0), (0.034, 0.012), (0, 0.012)], 14), "steeldark", T(x, ys - 0.018, z) @ AX("-Y"))
        P.put(bm_box(0.040, 0.040, 0.040, M=T(x, yc, z)), "bronze")
        P.put(bm_cyl(0.007, 0.05, 8, M=T(x - 0.035, yc, z) @ AX("X")), "bronze")
        P.put(bm_box(0.010, 0.012, 0.05, M=T(x - 0.06, yc, z - 0.012)), "paint_red")
        P.put(bm_lathe([(0, 0), (0.017, 0), (0.017, 0.024), (0, 0.024)], 6), "bronze", T(x, yc, z + (0.02 if z < 1.2 else -0.044)))
    P.put(bm_cyl(0.011, 0.30, 12, M=T(x, yc, 1.18)), "fx_liquid")
    for q in (-1, 1):
        P.put(bm_cyl(0.003, 0.34, 6, M=T(x + q * 0.018, yc - 0.012, 1.18)), "steel")
    gx, gy, gz = -0.44, 0.12, 1.44
    za = 1.30
    ys = BY - math.sqrt(BR * BR - (za - BZ) ** 2)
    tube(P, [(gx, ys + 0.03, za), (gx, gy + 0.05, za), (gx, gy + 0.05, gz), (gx, gy + 0.015, gz)], 0.010, "copper", bend=0.03, segs=10,
         weld=False)
    P.put(bm_lathe([(0, 0), (0.030, 0), (0.030, 0.012), (0, 0.012)], 14), "steeldark", T(gx, ys - 0.016, za) @ AX("-Y"))
    P.put(bm_box(0.026, 0.026, 0.032, M=T(gx, gy + 0.05, 1.37)), "bronze")
    P.put(bm_box(0.045, 0.010, 0.012, M=T(gx + 0.028, gy + 0.05, 1.37)), "paint_red")
    gM = T(gx, gy, gz) @ AX("-Y")
    g = 0.078                                                              # case, dial, marks, bezel (the dial shows)
    P.put(bm_lathe([(0, -0.028), (g * 0.96, -0.028), (g, -0.022), (g, 0.010), (g * 0.97, 0.014), (g * 0.88, 0.014), (g * 0.87, 0.002),
                    (0, 0.002)], 32), "steeldark", gM)
    P.put(bm_cyl(g * 0.865, 0.004, 32, M=T(0, 0, 0.003)), "dialface", gM)
    for k in range(25):
        a = radians(225 - 270 * k / 24)
        big = k % 3 == 0
        ln = g * (0.17 if big else 0.09)
        P.put(bm_box(0.0024 if big else 0.0012, ln, 0.0012, M=T((g * 0.80 - ln / 2) * cos(a), (g * 0.80 - ln / 2) * sin(a), 0.0054) @
                     R(math.degrees(a) - 90, "Z")), "paint_red" if k >= 20 else "markblack", gM)
    return gM


# =============================================================================================== moving parts
def crank_dir(a):
    return Vector((cos(radians(a)), 0, sin(radians(a))))


def solve(pin, line, L):
    """KineticSpinner.SolveLinks: the crosshead on the ray from the crank axis along `line`, at rod length L."""
    along = pin.dot(line)
    perp = (pin - line * along).length
    return line * (along + math.sqrt(L * L - perp * perp))


def moving(ob, gM):
    C = Vector((0, 0, AXZ))
    F = Part("FeSpin_SteamFlywheel")                                       # local frame: the crank axis
    for ya, yb in ((-1.40, -0.98), (-0.86, -0.54), (-0.42, -0.105)):         # open at the two throws: the rods pass there
        shaft(F, ya, yb)
    coupling(F, -1, face=1.5, hub_len=0.09)
    for n, (y, a) in enumerate(zip(CYL_Y, ANGLES)):
        Mk = R(-a, "Y")                                                    # +X -> crank direction
        for dy in (-0.07, 0.07):
            F.put(bm_prism([(-0.065, -0.115), (0.065, -0.115), (0.075, -0.03), (0.05, 0.02), (0.042, CRANK_R + 0.025),
                            (-0.042, CRANK_R + 0.025), (-0.05, 0.02), (-0.075, -0.03)], -0.018, 0.018,
                           M=T(0, y + dy, 0) @ Mk @ R(90, "Y") @ R(90, "X")), "steeldark")
        F.put(bm_cyl(0.032, 0.125, 24, M=T(0, y, 0) @ Mk @ T(CRANK_R, 0, 0) @ AX("Y")), "steel")
    ecc = []
    for y, a in zip(ECC_Y, ANGLES):                                        # valve eccentrics lead the cranks
        ea = a + 110.0 + TILT
        c = crank_dir(ea) * ECC_E + Vector((0, y, 0))
        ecc.append(c)
        F.put(bm_lathe([(0, -0.018), (0.094, -0.018), (0.094, 0.018), (0, 0.018)], 36), "steel", T(*c) @ AX("Y"))
    # flywheel: rim, hub, six oval spokes, key
    Mf = T(0, FW_Y, 0) @ AX("Y")
    r = FW_R
    F.put(bm_lathe([(r - 0.055, -0.045), (r - 0.006, -0.052), (r, -0.046), (r, 0.046), (r - 0.006, 0.052), (r - 0.055, 0.045),
                    (r - 0.065, 0.0)], 64), "iron", Mf)
    F.put(bm_lathe([(0.044, -0.055), (0.088, -0.055), (0.098, -0.036), (0.098, 0.036), (0.088, 0.055), (0.044, 0.055)], 32), "iron", Mf)
    for k in range(6):
        F.put(bm_cyl(0.030, r - 0.14, 14, r2=0.024, M=T(0, FW_Y, 0) @ R(60 * k + 12, "Y") @ T(0, 0, 0.085 + (r - 0.14) / 2) @
                     B.S(1, 0.6, 1)), "iron")
    F.put(bm_box(0.016, 0.07, 0.014, M=T(0, FW_Y - 0.03, 0.048)), "steeldark")
    # governor drive pulley
    F.put(bm_lathe([(0, -0.018), (0.076, -0.018), (0.076, -0.0145), (0.070, -0.0145), (0.070, 0.0145), (0.076, 0.0145),
                    (0.076, 0.018), (0, 0.018)], 32), "steeldark", T(0, GOV_Y, 0) @ AX("Y"))
    F.build(origin=tuple(C), parent=ob)

    info = []
    for n, (y, a) in enumerate(zip(CYL_Y, ANGLES), 1):
        pin = crank_dir(a) * CRANK_R
        cross = solve(pin, Vector((0, 0, 1)), ROD_L)
        off = C + Vector((0, y, 0))
        pw, cw = pin + off, cross + off
        empty("FeCrankPin_%d" % n, tuple(pw), parent=ob)
        ch = Part("FeCrosshead_%d" % n)
        ch.put(bm_box(0.156, 0.058, 0.095), "steel")
        for s in (-1, 1):
            ch.put(bm_box(0.010, 0.066, 0.10, M=T(s * 0.0735, 0, 0)), "bronze")         # slipper faces
        ch.put(bm_cyl(0.020, 0.094, 16, M=AX("Y")), "steeldark")
        ch.put(bm_lathe([(0, 0.045), (0.032, 0.045), (0.032, 0.07), (0.020, 0.075), (0.020, 0.50), (0, 0.50)], 20), "steel")
        ch.build(origin=tuple(cw), parent=ob)
        d = pw - cw
        Mr = look(d)
        rod = Part("FeConrod_%d" % n)
        for s in (-1, 1):                                                   # forked small end astride the crosshead
            rod.put(bm_lathe([(0.0, -0.005), (0.034, -0.005), (0.034, 0.005), (0.0, 0.005)], 20), "steel", T(0, s * 0.0375, 0) @ AX("Y"))
            rod.put(bm_box(0.040, 0.010, 0.085, M=T(0, s * 0.0375, 0.05)), "steel", Mr)
        rod.put(bm_box(0.044, 0.085, 0.030, M=T(0, 0, 0.098)), "steel", Mr)
        rod.put(bm_cyl(0.021, d.length - 0.155, 16, r2=0.026, M=T(0, 0, 0.105 + (d.length - 0.155) / 2) @ B.S(1, 0.75, 1)), "steel", Mr)
        rod.put(bm_lathe([(0.033, -0.032), (0.050, -0.032), (0.050, 0.032), (0.033, 0.032)], 24), "steel", T(*d) @ AX("Y"))
        rod.put(bm_lathe([(0.0325, -0.034), (0.037, -0.034), (0.037, 0.034), (0.0325, 0.034)], 24), "bronze", T(*d) @ AX("Y"))
        for s in (-1, 1):
            rod.put(bm_box(0.020, 0.044, 0.070, M=T(s * 0.052, 0, 0)), "steel", T(*d) @ Mr)
            hex_nut(rod, "bolt", T(*d) @ Mr @ T(s * 0.052, 0, 0.034), af=0.014, h=0.009, washer=hi())
        rod.build(origin=tuple(cw), parent=ob)
        info.append((pw, cw))
    # slide valves: eccentric strap + rod -> spindle (same solver: n = 3, 4; the line leans TILT)
    line = Vector((-sin(radians(TILT)), 0, cos(radians(TILT))))
    for n, (y, c) in enumerate(zip(ECC_Y, ecc), 3):
        e = Vector((c.x, 0, c.z))
        cross = solve(e, line, VALVE_L)
        off = C + Vector((0, y, 0))
        pw, cw = e + off, cross + off
        empty("FeCrankPin_%d" % n, tuple(pw), parent=ob)
        Ml = look(line)
        ch = Part("FeCrosshead_%d" % n)
        ch.put(bm_box(0.032, 0.012, 0.055), "steel", Ml)
        ch.put(bm_cyl(0.009, 0.044, 12, M=AX("Y")), "steeldark")
        ch.put(bm_lathe([(0, 0.02), (0.016, 0.02), (0.016, 0.045), (0.009, 0.05), (0.009, 0.46), (0, 0.46)], 14), "steel", Ml)
        ch.build(origin=tuple(cw), parent=ob)
        d = pw - cw
        Mr = look(d)
        rod = Part("FeConrod_%d" % n)
        rod.put(bm_lathe([(0.0955, -0.014), (0.113, -0.014), (0.113, 0.014), (0.0955, 0.014)], 36), "bronze", T(*d) @ AX("Y"))
        for s in (-1, 1):                                                   # strap bolts across the split
            rod.put(bm_box(0.022, 0.026, 0.034, M=T(s * 0.119, 0, 0)), "bronze", T(*d) @ Mr)
            hex_nut(rod, "bolt", T(*d) @ Mr @ T(s * 0.121, 0, 0.017), af=0.011, h=0.007, washer=False)
            rod.put(bm_box(0.028, 0.006, 0.06, M=T(0, s * 0.0115, 0.022)), "steel", Mr)                 # fork
        rod.put(bm_box(0.028, 0.029, 0.02, M=T(0, 0, 0.056)), "steel", Mr)
        L2 = d.length - 0.108 - 0.06
        rod.put(bm_cyl(0.011, L2, 12, M=T(0, 0, 0.06 + L2 / 2)), "steel", Mr)
        rod.build(origin=tuple(cw), parent=ob)

    # governor pulley (1.08 x the crankshaft: 0.070 / 0.065) and the spinning balls
    gp = Part("FeSpin_x1.08_GovPulley")
    gp.put(bm_lathe([(0, -0.018), (0.071, -0.018), (0.071, -0.0145), (0.065, -0.0145), (0.065, 0.0145), (0.071, 0.0145),
                     (0.071, 0.018), (0, 0.018)], 28), "steeldark", AX("Y"))
    gp.put(bm_cyl(0.010, 0.085, 12, M=T(0, -0.0175, 0) @ AX("Y")), "steel")
    hex_nut(gp, "bolt", T(0, 0.020, 0) @ AX("Y"), af=0.018, h=0.010, washer=False)
    for k in range(4):                                                     # lightening holes, so that it reads as turning
        a = pi / 2 * k
        gp.put(bm_cyl(0.010, 0.003, 12, M=T(0.040 * cos(a), 0.0185, 0.040 * sin(a)) @ AX("Y")), "soot")
    gp.build(origin=(SX, GOV_Y, GOV_Z), parent=ob)
    gv = Part("FeWorkSpin_x2_Governor")
    gv.put(bm_cyl(0.007, 0.150, 10, M=T(0, 0, 0.070)), "steel")
    for k in range(3):
        Mg = R(120 * k, "Z")
        for a, b in (((0.012, 0.020), (0.046, 0.066)), ((0.046, 0.066), (0.012, 0.112))):
            flat(gv, Mg @ Vector((a[0], 0, a[1])), Mg @ Vector((b[0], 0, b[1])), 0.010, 0.003, Mg.to_3x3() @ Vector((1, 0, 0.1)), "steel")
        gv.put(bm_lathe([(0, -0.019), (0.013, -0.014), (0.019, 0), (0.013, 0.014), (0, 0.019)], 14), "bronze", Mg @ T(0.048, 0, 0.066))
    for z in (0.016, 0.115):
        gv.put(bm_cyl(0.019, 0.012, 16, M=T(0, 0, z)), "bronze")
    to_local(gv, (0, 0, 0), (90, 0, 0))
    gv.build(origin=(SX, -0.245, 1.836), rot=(90, 0, 0), parent=ob)
    needle("FeNeedle_Steam", gM @ T(0, 0, 0.0085), ob, r=0.078, red=True)


# =============================================================================================== assembly
def build_steam_engine():
    materials()
    P = Part("feSteamEngine_Base")
    skid(P, -1.45, 1.45, -1.45, 1.45, h=0.12, cross=(-1.26, -0.27, 0.20, 1.06, 1.25), mat="frame", bolts=True)
    for x in (-0.25, 0.25):
        P.put(bm_box(0.08, 2.76, 0.11, M=T(x, 0, 0.055)), "frame")
    P.put(bm_box(0.08, 1.06, 0.11, M=T(-0.75, -0.87, 0.055)), "frame")
    P.put(bm_box(0.08, 1.06, 0.11, M=T(0.95, -0.87, 0.055)), "frame")
    boiler(P)
    furnace(P)
    for s in (1, -1):
        silo(P, s)
    feed_water(P)
    tank(P)
    deck(P)
    engine_frame(P)
    steam_lines(P)
    governor_body(P)
    flywheel_guard(P)
    gM = instruments(P)
    nameplate(P, T(0.272, -0.5, 0.49) @ R(90, "Z") @ R(180, "Z"), w=0.17, h=0.085)
    ob = P.build()
    if not hi():
        cull_hidden(ob)
    moving(ob, gM)
    empty("FeFx_Fire_1", (-0.63, FY0 + 0.14, 0.47), parent=ob)
    empty("FeFx_Smoke_1", (0.72, BY, 1.985), parent=ob)
    empty("FeFx_SteamVent_1", (0.72, BY, 1.99), parent=ob)
    for n, y in enumerate(CYL_Y, 1):
        empty("FeFx_Steam_%d" % n, (0.215, y, 1.24), parent=ob)
    return ob


W.BUILDERS["feSteamEngine"] = build_steam_engine
B.BUILDERS["feSteamEngine"] = build_steam_engine


if __name__ == "__main__":
    B.ARGV = ["feSteamEngine"] + [a for a in B.ARGV if a.startswith("--")] + \
             [a for a in B.ARGV if a.isdigit()]
    W.main()
