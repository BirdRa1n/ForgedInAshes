"""Shared parts of the "Energia e torque" batch (build_energy.py / build_plant.py): materials and machine elements.

Everything here is plain geometry on top of the feHD2 toolkit (build_feHD2 = B, build_power = W, build_steam_engine = E).
Blender axes: +X = the block's left in game, +Y = back, -Y = front, +Z = up, origin on the floor, 1 unit = 1 block.
"""
import math
import os
import sys
from math import cos, sin, pi, radians, sqrt

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_feHD2 as B  # noqa: E402
import build_power as W  # noqa: E402
import build_steam_engine as E  # noqa: E402
from build_feHD2 import (T, R, S, AX, Part, empty, bm_cyl, bm_box, bm_prism, bm_frustum,  # noqa: E402,F401
                         bm_ring_outline, bm_helix, gear_outline, polar, rivet, grease_nipple, nameplate,
                         shaft, coupling, set_collar, pillow_block, AXZ, SH_R, FL_R)
from build_power import look, seg, needle, to_local, insulator, cable, gland, louvres  # noqa: E402,F401
from build_steam_engine import (hi, bm_lathe, hex_nut, flat_nut, flange, loft, cull_hidden, rect, sweep,  # noqa: E402,F401
                                tube, tee, handwheel, globe_valve, check_valve, rivet_row, flat, patch, solve)

PIPE_R, PIPE_FL = 0.057, 0.112           # Fluid Pipe: radius and flange radius (build_power.build_pipe)


def materials():
    """Scan materials of the Steam Engine plus the paints this batch needs (same scans, other colours)."""
    E.materials()
    M = B.MATS
    if "en_ready" in M:
        return
    ms = E.mat_scan
    M["paint_green"] = M["paint_green2"]
    M["paint_blue"] = ms("feEN_BluePaint", "green_metal_rust", 0.9, sat=0.0, val=1.35, tint=(0.22, 0.36, 0.50), wear=0.7,
                         rust=0.55, dust=0.35, metal=0.0, rough=(0.25, 0.95), seed=6.3, run=0.25)
    M["paint_grey2"] = ms("feEN_GreyPaint", "green_metal_rust", 1.0, sat=0.0, val=1.55, tint=(0.60, 0.63, 0.62), wear=0.7,
                          rust=0.55, dust=0.40, metal=0.0, rough=(0.25, 0.95), seed=7.7, run=0.25)
    M["paint_grey"] = M["paint_grey2"]
    M["paint_cream"] = ms("feEN_CreamPaint", "green_metal_rust", 0.8, sat=0.0, val=2.5, tint=(0.80, 0.70, 0.48), wear=0.65,
                          rust=0.55, dust=0.40, metal=0.0, rough=(0.25, 0.95), seed=8.4, run=0.3)
    M["paint_oxide"] = ms("feEN_OxidePaint", "green_metal_rust", 0.9, sat=0.0, val=1.45, tint=(0.62, 0.17, 0.10), wear=0.7,
                          rust=0.5, dust=0.35, metal=0.0, rough=(0.3, 0.95), seed=9.6, run=0.25)
    M["paint_yellow"] = ms("feEN_OchrePaint", "green_metal_rust", 0.9, sat=0.0, val=1.9, tint=(0.74, 0.43, 0.075), wear=0.65,
                           rust=0.5, dust=0.35, metal=0.0, rough=(0.3, 0.95), seed=11.2, run=0.3)
    M["paint_yellow_guard"] = M["hazard"]
    M["wood"] = mat_timber("feEN_Timber")
    M["sailcloth"] = mat_grimy("feEN_SailCloth", (0.300, 0.235, 0.150), (0.110, 0.078, 0.046), 160.0)
    M["quarl"] = mat_grimy("feEN_Quarl", (0.200, 0.150, 0.105), (0.022, 0.018, 0.015), 45.0)
    M["en_ready"] = M["steel"]


def mat_grimy(name, clean, dirty, fine):
    """Rough non-metal with large stains: sail cloth, burnt castable."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = B._nt(mat)
    p = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    big, small = B._noise(nt, p, 5.0, 5.0, 0.65), B._noise(nt, p, fine, 3.0, 0.6)
    col = B._mix(nt, B._range(nt, big, 0.40, 0.68, 0.0, 0.85), clean, dirty)
    col = B._mix(nt, B._range(nt, small, 0.40, 0.75, 0.0, 0.40), col, dirty)
    nt.links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    B._bump(nt, bsdf, small, 0.35, 0.001)
    return mat


def mat_timber(name):
    """Weathered sawn timber. The grain runs along Z of the vector stored per vertex by wood() (attribute "grain"),
    so every piece has its own grain whatever way it lies."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = B._nt(mat)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "grain"
    g = at.outputs["Vector"]

    def stretched(sx, sz):
        m = nt.nodes.new("ShaderNodeVectorMath")
        m.operation = "MULTIPLY"
        nt.links.new(g, m.inputs[0])
        m.inputs[1].default_value = (sx, sx, sz)
        return m.outputs[0]
    fibre = B._noise(nt, stretched(95.0, 3.2), 1.0, 5.0, 0.65)
    ring_ = B._noise(nt, stretched(16.0, 0.9), 1.0, 3.0, 0.55)
    stain = B._noise(nt, stretched(4.5, 2.2), 1.0, 5.0, 0.6)
    crack = B._range(nt, B._noise(nt, stretched(60.0, 1.1), 1.0, 2.0, 0.5), 0.27, 0.34, 1.0, 0.0)
    col = B._mix(nt, B._range(nt, ring_, 0.32, 0.68, 0.0, 1.0), (0.040, 0.024, 0.014), (0.098, 0.060, 0.034))
    col = B._mix(nt, B._range(nt, fibre, 0.35, 0.70, 0.0, 0.55), col, (0.135, 0.092, 0.058))
    col = B._mix(nt, B._range(nt, stain, 0.48, 0.72, 0.0, 0.75), col, (0.098, 0.086, 0.073))        # silvered by the weather
    col = B._mix(nt, B._range(nt, stain, 0.42, 0.26, 0.0, 0.70), col, (0.016, 0.012, 0.009))        # damp, oil
    col = B._mix(nt, crack, col, (0.006, 0.004, 0.003))
    col = B._mix(nt, B._math(nt, "MULTIPLY", B._edge(nt, 0.006), 0.45), col, (0.17, 0.12, 0.075))
    col = B._mix(nt, B._math(nt, "MULTIPLY", B._range(nt, B._ao(nt, 0.05), 0.35, 0.85, 1.0, 0.0), 0.55), col, (0.012, 0.009, 0.007))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(B._range(nt, fibre, 0.3, 0.7, 0.92, 0.70), bsdf.inputs["Roughness"])
    h = B._math(nt, "SUBTRACT", B._math(nt, "MULTIPLY", fibre, 0.5), crack)
    B._bump(nt, bsdf, h, 0.55, 0.0015)
    return mat


# ------------------------------------------------------------------------------------------- basic shapes
_grain = [0]


def wood(P, bm, M=None, axis="Z"):
    """Timber piece: `bm` in its own frame, grain along `axis` of that frame; each piece gets another cut of the log."""
    if "grain" not in P.bm.verts.layers.float_vector:
        P.bm.verts.layers.float_vector.new("grain")
    _grain[0] += 1
    o = Vector((0.37 * (_grain[0] % 17), 0.61 * (_grain[0] % 11), 1.3 * (_grain[0] % 7)))
    lay = bm.verts.layers.float_vector.new("grain")
    for v in bm.verts:
        q = v.co
        v[lay] = o + (Vector((q.x, q.y, q.z)) if axis == "Z" else Vector((q.y, q.z, q.x)) if axis == "X" else Vector((q.z, q.x, q.y)))
    P.put(bm, "wood", M)


def beam(P, a, b, w, t, n=(0, 0, 1)):
    """Squared timber from a to b: t thick along n, w across."""
    a, b, n = Vector(a), Vector(b), Vector(n).normalized()
    z = (b - a).normalized()
    x = n.cross(z).normalized()
    y = z.cross(x)
    M = Matrix(((x.x, y.x, z.x, 0), (x.y, y.y, z.y, 0), (x.z, y.z, z.z, 0), (0, 0, 0, 1)))
    wood(P, bm_box(w, t, (b - a).length), T(*((a + b) / 2)) @ M)


def ring(ro, ri, h, segs=48, c=0.002):
    """Flat ring about Z, centred on z = 0, with small chamfers."""
    c = min(c, h * 0.3, (ro - ri) * 0.3)
    h /= 2
    return bm_lathe([(ri, -h), (ro - c, -h), (ro, -h + c), (ro, h - c), (ro - c, h), (ri, h)], segs)


def disc(r, h, segs=40, c=0.002):
    c = min(c, h * 0.3)
    h /= 2
    return bm_lathe([(0, -h), (r - c, -h), (r, -h + c), (r, h - c), (r - c, h), (0, h)], segs)


def XZ(y):
    """Frame for an outline given as (x, z) in world: extrudes towards +Y from y."""
    return Matrix(((1, 0, 0, 0), (0, 0, 1, y), (0, 1, 0, 0), (0, 0, 0, 1)))


def YZ(x):
    """Frame for an outline given as (y, z): extrudes towards +X from x."""
    return Matrix(((0, 0, 1, x), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def arc(cx, cy, r, a0, a1, n):
    """Points on an arc (degrees); half the points on the game mesh."""
    n = n if hi() else max(3, n // 2)
    return [(cx + r * cos(radians(a0 + (a1 - a0) * k / n)), cy + r * sin(radians(a0 + (a1 - a0) * k / n)))
            for k in range(n + 1)]


def plate_xz(P, pts, y0, y1, mat):
    """World plate standing across Y: outline (x, z), from y0 to y1."""
    P.put(bm_prism(pts, 0, y1 - y0, M=XZ(y0)), mat)


def plate_yz(P, pts, x0, x1, mat):
    P.put(bm_prism(pts, 0, x1 - x0, M=YZ(x0)), mat)


def box(P, x0, x1, y0, y1, z0, z1, mat, M=None):
    P.put(bm_box(x1 - x0, y1 - y0, z1 - z0, M=T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)), mat, M)


def band(P, M, r, a0, a1, w, t, mat, n=20):
    """Curved flat bar about local Z of M: inner radius r, thickness t, width w along Z, angles from +X in degrees."""
    n = n if hi() else max(4, n // 2)
    bm = bmesh.new()
    rows = []
    for k in range(n + 1):
        a = radians(a0 + (a1 - a0) * k / n)
        rows.append([bm.verts.new((q * cos(a), q * sin(a), z)) for q, z in
                     ((r, -w / 2), (r + t, -w / 2), (r + t, w / 2), (r, w / 2))])
    for p, q in zip(rows, rows[1:]):
        for j in range(4):
            bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P.put(bm, mat, M)


def rod(P, a, b, r=0.006, mat="steel", segs=10):
    seg(P, a, b, r, mat, segs if hi() else 6)


def ball(P, c, r, mat="bronze", segs=20):
    n = 8 if hi() else 5
    P.put(bm_lathe([(r * sin(pi * k / n), -r * cos(pi * k / n)) for k in range(n + 1)], segs), mat, T(*c))


def bolts_ring(P, M, r, n, af=0.018, a0=0.0, small=False):
    """n bolts on a circle in the XY plane of M, heads towards +Z."""
    for k in range(n):
        a = 2 * pi * (k + 0.5) / n + a0
        Mk = M @ T(r * cos(a), r * sin(a), 0)
        if small:
            flat_nut(P, "bolt", Mk, af=af)
        else:
            hex_nut(P, "bolt", Mk, af=af, h=af * 0.55, washer=False)


def anchors(P, pts, z):
    for x, y in pts:
        hex_nut(P, "bolt", T(x, y, z), af=0.026, h=0.015, stud=0.012)


# ------------------------------------------------------------------------------------------- machine elements
def gear(P, N, rp, w, y, toward=(0, -1), tooth=True, bore=0.0, hub=(0.0, 0.0), web=0.55, holes=0, mat="steel", M=None):
    """Spur gear about local Y at y. A tooth (or a gap) points in the world direction `toward` (x, z), so that two
    gears that mesh are built in mesh. Larger gears get a rim, a thinner web with lightening holes and a hub."""
    th = math.atan2(-toward[1], toward[0]) + (0 if tooth else pi / N)
    out, ra, rf = gear_outline(N, rp, flank=4, phase=th)
    My = T(0, y, 0) @ AX("Y")
    if M is not None:
        My = M @ My
    hub_r, hub_w = hub
    rim = rf - 0.014
    if rim < hub_r + 0.02:
        P.put(bm_ring_outline(out, max(bore, 0.004), -w / 2, w / 2), mat, My)
    else:
        P.put(bm_ring_outline(out, rim, -w / 2, w / 2), mat, My)
        P.put(ring(rim + 0.002, bore, w * web, 40), mat, My)
        if holes:
            rm = (rim + max(hub_r, bore)) / 2
            for k in range(holes):
                a = 2 * pi * k / holes
                for s in (-1, 1):
                    P.put(bm_cyl((rim - max(hub_r, bore)) * 0.27, 0.002, 18, M=T(rm * cos(a), rm * sin(a), s * w * web / 2)), "soot", My)
    if hub_r:
        P.put(ring(hub_r, bore, hub_w, 28), mat, My)
    return ra


def bush(P, y0, y1, r=SH_R, zc=AXZ, M=None):
    """Bronze bush around a shaft along Y (static)."""
    M = M if M is not None else T(0, 0, zc)
    P.put(bm_lathe([(r + 0.0015, y0), (r + 0.011, y0), (r + 0.011, y1), (r + 0.0015, y1)], 36), "bronze", M @ AX("Y"))


def bearing_cap(P, y, s, zc=AXZ, r=SH_R, ro=0.092, t=0.028, mat="iron", x=0.0, n=6, nipple=True):
    """Bolted bearing cover on a wall at y, facing s (+1 = +Y), with its bush, bolts and grease nipple."""
    M = T(x, y, zc) @ AX("Y" if s > 0 else "-Y")
    P.put(bm_lathe([(r + 0.0015, 0), (ro - 0.002, 0), (ro, 0.003), (ro, t * 0.55), (ro - 0.004, t * 0.62), (r + 0.022, t * 0.62),
                    (r + 0.018, t), (r + 0.0015, t)], 40), mat, M)
    P.put(bm_lathe([(r + 0.0015, t - 0.002), (r + 0.010, t - 0.002), (r + 0.010, t + 0.004), (r + 0.0015, t + 0.004)], 32), "bronze", M)
    bolts_ring(P, M @ T(0, 0, t * 0.6), (ro + r + 0.02) / 2, n, 0.016)
    if nipple:
        grease_nipple(P, T(x, y + s * t * 0.8, zc + r + 0.016))


def blind_cap(P, x, y, z, s, r=0.05, t=0.02, mat="iron", n=4):
    M = T(x, y, z) @ AX("Y" if s > 0 else "-Y")
    P.put(bm_lathe([(0, 0), (r, 0), (r, t * 0.6), (r * 0.5, t), (0, t)], 28), mat, M)
    bolts_ring(P, M @ T(0, 0, t * 0.72), r * 0.76, n, 0.013)


def dial(P, M, r=0.075, red=20, n=25, full=False, case="steeldark"):
    """Instrument: case, printed face, marks and bezel; face normal = +Z of M, up = +Y of M. full: marks all round
    (revolution counter) instead of 270 degrees. The pointer pivot is M @ (0, 0, 0.0085)."""
    P.put(bm_lathe([(0, -0.028), (r * 0.96, -0.028), (r, -0.022), (r, 0.010), (r * 0.97, 0.014), (r * 0.88, 0.014),
                    (r * 0.87, 0.002), (0, 0.002)], 40), case, M)
    P.put(bm_cyl(r * 0.865, 0.004, 40, M=T(0, 0, 0.003)), "dialface", M)
    n1 = n if not full else 40
    for k in range(n1 if hi() else 0):
        a = radians(225 - 270 * k / (n1 - 1)) if not full else 2 * pi * k / n1
        big = k % (3 if not full else 4) == 0
        ln = r * (0.17 if big else 0.09)
        P.put(bm_box(0.0024 if big else 0.0012, ln, 0.0012, M=T((r * 0.80 - ln / 2) * cos(a), (r * 0.80 - ln / 2) * sin(a), 0.0054) @
                     R(math.degrees(a) - 90, "Z")), "paint_red" if (not full and k >= red) else "markblack", M)
    # maker's marks on the face, so that it reads as printed
    if hi():
        P.put(bm_box(r * 0.42, r * 0.035, 0.0008, M=T(0, -r * 0.34, 0.0053)), "markblack", M)
        P.put(bm_box(r * 0.26, r * 0.03, 0.0008, M=T(0, -r * 0.44, 0.0053)), "markblack", M)


def pointer(P, M, r, deg, red=True):
    """Fixed pointer on a dial (deg clockwise from 12 o'clock)."""
    P.put(bm_box(0.0036, r * 0.86, 0.0016, M=R(-deg, "Z") @ T(0, r * 0.27, 0.0085)), "paint_red" if red else "markblack", M)
    P.put(bm_cyl(0.006, 0.005, 12, M=T(0, 0, 0.0085)), "bolt", M)


def flyballs(P, z_top, z_ball, r_ball_at, z_sleeve, n=2, rb=0.034, r_sp=0.010, z0=0.0, mat="bronze"):
    """Watt governor (z up, about the Z axis): spindle, head, arms with balls, links down to the sliding sleeve."""
    P.put(bm_cyl(r_sp, z_top + 0.02 - z0, 14, M=T(0, 0, (z_top + 0.02 + z0) / 2)), "steel")
    P.put(bm_lathe([(0, z_top - 0.016), (0.024, z_top - 0.016), (0.026, z_top), (0.018, z_top + 0.012), (0, z_top + 0.026)], 20), mat)
    P.put(bm_lathe([(r_sp, z_sleeve - 0.024), (0.030, z_sleeve - 0.024), (0.030, z_sleeve - 0.015), (0.020, z_sleeve - 0.012),
                    (0.020, z_sleeve - 0.004), (0.030, z_sleeve - 0.001), (0.030, z_sleeve + 0.010), (r_sp, z_sleeve + 0.010)], 24), mat)
    for k in range(n):
        M = R(360 * k / n, "Z")
        for s in (-1, 1):
            flat(P, M @ Vector((0.018, s * 0.010, z_top - 0.004)), M @ Vector((r_ball_at, s * 0.010, z_ball)), 0.010, 0.004,
                 M.to_3x3() @ Vector((0, 1, 0)), "steel")
        flat(P, M @ Vector((r_ball_at * 0.62, 0, z_ball + (z_top - z_ball) * 0.40)), M @ Vector((0.024, 0, z_sleeve + 0.004)), 0.009, 0.005,
             M.to_3x3() @ Vector((0, 1, 0)), "steel")
        ball(P, M @ Vector((r_ball_at, 0, z_ball)), rb, mat)
        P.put(bm_cyl(0.004, 0.028, 8, M=M @ T(r_ball_at * 0.62, 0, z_ball + (z_top - z_ball) * 0.40) @ AX("Y")), "bolt")


def belt(P, c0, r0, c1, r1, y, w=0.026, t=0.004, mat="rubber", n=16):
    """Open flat belt round two pulleys in the XZ plane: c = (x, z), r = running radius, centred on y."""
    n = n if hi() else n // 2
    c0, c1 = Vector(c0), Vector(c1)
    d = c1 - c0
    L, base = d.length, math.atan2(d.y, d.x)
    off = math.acos((r0 - r1) / L)
    loop = [c0 + r0 * Vector((cos(a), sin(a))) for a in [base + off + (2 * pi - 2 * off) * k / n for k in range(n + 1)]]
    loop += [c1 + r1 * Vector((cos(a), sin(a))) for a in [base - off + 2 * off * k / n for k in range(n + 1)]]
    m = len(loop)
    bm = bmesh.new()
    rows = []
    for i, p in enumerate(loop):
        tg = (loop[(i + 1) % m] - loop[i - 1]).normalized()
        o = Vector((tg.y, -tg.x))
        rows.append([bm.verts.new((q.x, yy, q.y)) for q, yy in ((p, y - w / 2), (p, y + w / 2), (p + o * t, y + w / 2), (p + o * t, y - w / 2))])
    for i in range(m):
        a, b = rows[i], rows[(i + 1) % m]
        for j in range(4):
            bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P.put(bm, mat)


def pulley(P, r, w, y, bore=0.0, M=None, mat="steeldark", spokes=0, hub=0.03):
    """Flat-belt pulley about local Y, running radius r, two low flanges."""
    My = (M if M is not None else B.I4) @ T(0, y, 0) @ AX("Y")
    h = w / 2
    ri = r - 0.014 if spokes else bore
    P.put(bm_lathe([(ri, -h - 0.004), (r + 0.006, -h - 0.004), (r + 0.006, -h), (r, -h), (r, h), (r + 0.006, h), (r + 0.006, h + 0.004),
                    (ri, h + 0.004)], 40), mat, My)
    if spokes:
        P.put(ring(hub, bore, w + 0.012, 24), mat, My)
        for k in range(spokes):
            P.put(bm_box(ri - hub + 0.008, w * 0.5, w * 0.35, M=R(360 * k / spokes, "Z") @ T((ri + hub) / 2, 0, 0)), mat, My)


def flywheel(P, r, w, y, rim=0.05, hub=0.05, bore=0.0, spokes=6, mat="iron", a0=0.0, curved=False):
    """Cast flywheel about local Y: heavy rim with a turned face, oval tapered spokes, hub with key."""
    My = T(0, y, 0) @ AX("Y")
    h = w / 2
    P.put(bm_lathe([(r - rim, -h * 0.8), (r - 0.005, -h), (r, -h + 0.005), (r, h - 0.005), (r - 0.005, h), (r - rim, h * 0.8),
                    (r - rim - 0.008, 0)], 64), mat, My)
    P.put(bm_lathe([(r - 0.001, -h * 0.72), (r + 0.0015, -h * 0.72), (r + 0.0015, h * 0.72), (r - 0.001, h * 0.72)], 64), "steel", My)
    P.put(bm_lathe([(bore, -h * 1.15), (hub * 0.88, -h * 1.15), (hub, -h * 0.8), (hub, h * 0.8), (hub * 0.88, h * 1.15), (bore, h * 1.15)], 32),
          mat, My)
    L = r - rim - hub + 0.012
    for k in range(spokes):
        P.put(bm_cyl(w * 0.30, L, 14, r2=w * 0.23, M=T(0, y, 0) @ R(360 * k / spokes + a0, "Y") @ T(0, 0, hub - 0.006 + L / 2) @ S(1, 0.62, 1)), mat)
    P.put(bm_box(0.012, w * 1.32, 0.010, M=T(0, y, max(bore, hub * 0.6))), "steeldark")


def hazard_edge(P, x0, x1, y, z, h=0.035, t=0.004):
    """Yellow strip on a front edge."""
    P.put(bm_box(x1 - x0, t, h, M=T((x0 + x1) / 2, y, z)), "hazard")


def base_plate(P, hx, hy, t=0.03, mat="frame", inset=0.05, cx=0.0, cy=0.0):
    """Steel sole plate with four anchor bolts."""
    P.put(bm_box(2 * hx, 2 * hy, t, M=T(cx, cy, t / 2)), mat)
    anchors(P, [(cx + sx * (hx - inset), cy + sy * (hy - inset)) for sx in (-1, 1) for sy in (-1, 1)], t)


def link(ob, n, pin, cross, crosshead, rod_w=0.020, y_w=0.018, big_r=0.024, pin_r=0.014, big_w=None, small_r=0.013, mat="steel",
         strap="bronze"):
    """Contract of KineticSpinner's slider-crank: FeCrankPin_n, FeCrosshead_n (geometry from `crosshead(part, dir)`,
    local frame at the crosshead pin) and FeConrod_n (pivot at the crosshead pin, pointing to the crank pin)."""
    pin, cross = Vector(pin), Vector(cross)
    empty("FeCrankPin_%d" % n, tuple(pin), parent=ob)
    ch = Part("FeCrosshead_%d" % n)
    crosshead(ch)
    ch.build(origin=tuple(cross), parent=ob)
    d = pin - cross
    Mr = look(d)
    L = d.length
    big_w = big_w or y_w
    c = Part("FeConrod_%d" % n)
    c.put(ring(small_r + 0.008, 0.0, y_w, 20), mat, AX("Y"))
    L1 = L - small_r - big_r - 0.004
    c.put(bm_cyl(rod_w * 0.42, L1, 12, r2=rod_w * 0.55, M=T(0, 0, small_r + L1 / 2 + 0.002) @ S(1, 0.7, 1)), mat, Mr)
    c.put(ring(big_r, pin_r, big_w, 28), mat, T(*d) @ AX("Y"))
    c.put(ring(pin_r + 0.004, pin_r + 0.0005, big_w + 0.003, 24), strap, T(*d) @ AX("Y"))
    for s in (-1, 1):
        c.put(bm_box(0.012, big_w * 0.8, big_r * 1.5, M=T(s * big_r * 0.98, 0, 0)), mat, T(*d) @ Mr)
        hex_nut(c, "bolt", T(*d) @ Mr @ T(s * big_r * 0.98, 0, big_r * 0.75), af=0.010, h=0.006, washer=False)
    c.build(origin=tuple(cross), parent=ob, bevel=0.0012)


def crank_throw(F, y, a, r, web_t=0.022, gap=0.034, pin_r=0.014, web_w=0.05, counter=True, mat="steeldark"):
    """One crank throw on a spinning part (local frame = crank axis): two webs with counterweights and the pin.
    a = angle of the pin in degrees from +X towards +Z."""
    Mk = T(0, y, 0) @ R(-a, "Y")
    w = web_w / 2
    pts = ([(r + w * 0.85 * cos(t), w * 0.85 * sin(t)) for t in [radians(-90 + 180 * k / 8) for k in range(9)]] +
           ([(-w * 0.5, w * 1.5)] + [(-w * 0.6 + w * 1.9 * cos(t), w * 1.9 * sin(t)) for t in [radians(115 + 130 * k / 8) for k in range(9)]] +
            [(-w * 0.5, -w * 1.5)] if counter else
            [(w * cos(t), w * sin(t)) for t in [radians(90 + 180 * k / 8) for k in range(9)]]))
    for s in (-1, 1):
        F.put(bm_prism(pts, -web_t / 2, web_t / 2, M=T(0, s * (gap + web_t) / 2, 0) @ R(90, "X")), mat, Mk)
    F.put(bm_cyl(pin_r, gap + web_t, 20, M=T(r, 0, 0) @ AX("Y")), "steel", Mk)
    return Vector((r * cos(radians(a)), 0, r * sin(radians(a))))


def fluid_port(P, at, d, back=0.06, mat="steeldark", bolts=8, r=PIPE_R):
    """Flange that mates with the Fluid Pipe: outer face at `at`, stub `back` long behind it."""
    flange(P, at, d, r, PIPE_FL, 0.018, bolts, mat)
    d = Vector(d).normalized()
    seg(P, Vector(at) - d * back, Vector(at) - d * 0.004, r + 0.0005, "pipe", 28)


def bearing_stand(P, x, y, zc, z0, hx0, hx1, d, paint, r=SH_R, foot=True):
    """Narrow cast pedestal with a split bearing, shaft along Y: half widths hx0 (foot) and hx1 (under the cap)."""
    ro = r + 0.030
    P.put(bm_lathe([(r + 0.004, -d / 2), (ro - 0.004, -d / 2), (ro, -d / 2 + 0.004), (ro, d / 2 - 0.004), (ro - 0.004, d / 2), (r + 0.004, d / 2)],
                   36), paint, T(x, y, zc) @ AX("Y"))
    bush(P, -d / 2 - 0.004, d / 2 + 0.004, r, M=T(x, y, zc))
    P.put(bm_box(2 * ro + 0.050, d * 0.86, 0.012, M=T(x, y, zc + 0.002)), paint)
    P.put(bm_box(2 * ro + 0.020, d * 0.84, ro * 0.6, M=T(x, y, zc - ro * 0.4)), paint)
    for sx in (-1, 1):
        hex_nut(P, "bolt", T(x + sx * (ro + 0.012), y, zc + 0.008), af=0.017, h=0.012, stud=0.009)
    grease_nipple(P, T(x, y, zc + ro - 0.002))
    zt = zc - ro * 0.55
    if zt - z0 > 0.04:
        P.put(bm_frustum(hx0, d * 0.42, hx1, d * 0.38, z0, zt, cx=x, cy=y), paint)
        if foot:
            P.put(bm_box(2 * hx0 + 0.030, d + 0.030, 0.016, M=T(x, y, z0 + 0.008)), paint)
            for sx in (-1, 1):
                hex_nut(P, "bolt", T(x + sx * (hx0 + 0.004), y - d * 0.42, z0 + 0.016), af=0.015, h=0.009, washer=False)


BP_W, BP_H, BP_Z = 0.36, 0.22, 0.25          # belt port opening (Art/CONVEYOR_PORTS.md)


def belt_port(P, at, d, depth, kind, mat="frame"):
    """Conveyor port flush with the block face: duct back to the machine, bolted frame, green (in) / orange (out) top bar."""
    n, up = Vector(d).normalized(), Vector((0, 0, 1))
    M = Matrix((n.cross(up), n, up)).transposed().to_4x4()
    M.translation = Vector(at)
    hw, hh, f = BP_W / 2, BP_H / 2, 0.040
    for s in (-1, 1):
        P.put(bm_box(0.010, depth, BP_H + 0.02, M=T(s * (hw + 0.005), -depth / 2, 0)), mat, M)
        P.put(bm_box(BP_W + 0.02, depth, 0.010, M=T(0, -depth / 2, s * (hh + 0.005))), mat, M)
        P.put(bm_box(0.007, 0.024, BP_H + 0.014, M=T(s * (hw + 0.0035), -0.012, 0)), "steeldark", M)
        P.put(bm_box(BP_W, 0.024, 0.007, M=T(0, -0.012, s * (hh + 0.0035))), "steeldark", M)
        P.put(bm_box(f, 0.018, BP_H + 2 * f, M=T(s * (hw + f / 2), -0.014, 0)), "steeldark", M)
        P.put(bm_box(BP_W, 0.018, f, M=T(0, -0.014, s * (hh + f / 2))), "steeldark" if s < 0 else ("mark_green" if kind == "in" else "hazard"), M)
        for k in range(3):
            rivet(P, "bolt", M @ T(s * (hw + f / 2), -0.0055, (k - 1) * 0.12) @ AX("Y"), r=0.0075)
    P.put(bm_box(BP_W, 0.006, BP_H, M=T(0, -depth + 0.003, 0)), "soot", M)
    if kind == "in":
        P.put(bm_box(BP_W - 0.01, depth * 0.95, 0.008, M=T(0, -depth / 2, -hh + 0.022) @ R(8, "X")), "steel", M)
    else:                                                                       # hinged rubber flap
        P.put(bm_box(BP_W - 0.02, 0.008, 0.10, M=T(0, -0.050, hh - 0.055)), "rubber", M)
        P.put(bm_cyl(0.008, BP_W, 10, M=T(0, -0.050, hh - 0.006) @ AX("X")), "steel", M)


VIEWS = {"front": (-1.25, -1.9, 1.05), "back": (1.35, 1.7, 0.9)}


def show_only(root, hide=None):
    """Previews: hides the parts that match the regular expression `hide` (parts the game shows one at a time)."""
    import re
    for o in root.children_recursive:
        o.hide_render = bool(hide and re.search(hide, o.name))
        m = re.match(r"Fe(CurveSet|Merge)_([LR])", o.name)         # BeltParts.Apply lifts overlapping bands a few mm
        if m:
            o.location.z = 0.0 if not hide else {"CurveSetL": 0.003, "CurveSetR": 0.006, "MergeL": 0.004, "MergeR": 0.008}["".join(m.groups())]


def run(builders, source, looks=None):
    """Command line of a batch module: writes Art/<block>/hd2 (blend, previews, report); with --out <dir> only quick
    previews go there (nothing in the repo changes). --views x,y,z;x,y,z replaces the two standard views. looks:
    {block: {view: (direction, regular expression of the parts to hide)}} for models made of alternative parts."""
    import json
    argv = B.ARGV
    val = lambda k: argv[argv.index(k) + 1] if k in argv else None  # noqa: E731
    quick = val("--out")
    views = VIEWS
    if val("--views"):
        views = {"v%d" % i: tuple(float(c) for c in v.split(",")) for i, v in enumerate(val("--views").split(";"))}
    for blk in [a for a in argv if a in builders] or list(builders):
        sc = B.reset_scene()
        root = builders[blk]()
        bpy.context.view_layer.update()
        total, parts = B.report(root)
        print("[energy] %s: %d triangles (with bevels)" % (blk, total), flush=True)
        out = os.path.abspath(quick) if quick else os.path.join(B.REPO, "Art", blk, "hd2")
        os.makedirs(out, exist_ok=True)
        if B.RENDER:
            B.setup_render(sc, (860, 700) if quick else (1400, 1050))
            roots = [o for o in [root] + list(root.children_recursive) if o.type == "MESH"]
            target = Vector([float(c) for c in val("--target").split(",")]) if val("--target") else None
            for k, d in (looks or {}).get(blk, views).items():
                if isinstance(d[1], str):
                    d, hide = d
                    show_only(root, hide)
                    roots = [o for o in [root] + list(root.children_recursive) if o.type == "MESH" and not o.hide_render]
                B.shoot(sc, os.path.join(out, "%s_%s.png" % (blk, k) if quick else "preview_%s.png" % k), d, roots,
                        fill=float(val("--fill") or 0.90), target=target)
        show_only(root)
        if quick:
            continue
        with open(os.path.join(out, "relatorio_hd2.json"), "w", encoding="utf-8") as f:
            json.dump({"block": blk, "triangles": total, "parts": parts, "builder": source}, f, indent=1)
        for ob in list(bpy.data.objects):
            if ob.name.startswith("feHD2_"):
                bpy.data.objects.remove(ob)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, blk + "_hd2.blend"), compress=True)
