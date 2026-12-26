"""feHD2: second half of the "Energia e torque" batch: water and wind power, the bus and the modular steam plant.

    blender -b --factory-startup --python Art/feHD2/build_plant.py -- [block ...] [--samples N] [--out dir]

Shared elements and conventions: energy_common.py. Mechanical review: check_energy.py. Bake: bake_feHD2.py.
"""
import math
import os
import sys
from math import cos, sin, pi, radians, sqrt

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from energy_common import *  # noqa: E402,F401,F403
from energy_common import B, W, E, run  # noqa: E402
from build_energy import finish, firebox_door, coal_heap, pop_valve, gauge_glass, near_axis, SHAFT_Y  # noqa: E402

ALONG_X = (0, 0, -90)            # part rotation: local +Y (Unity forward, the spin axis) -> world +X
UPRIGHT = (90, 0, 0)             # local +Y -> world +Z


def plate_hole(P, x0, x1, y0, y1, cx, cy, r, z0, z1, mat, M=None, n=48):
    """Rectangular plate with a round hole (Z normal)."""
    n = n if hi() else n // 2
    bm = bmesh.new()
    rows = []
    corner = sorted(math.atan2(y - cy, x - cx) % (2 * pi) for x in (x0, x1) for y in (y0, y1))
    angs = sorted(set([2 * pi * k / n for k in range(n)] + corner))
    for a in angs:
        c, s = cos(a), sin(a)
        t = min(((x1 - cx) / c if c > 1e-9 else (x0 - cx) / c if c < -1e-9 else 9e9), ((y1 - cy) / s if s > 1e-9 else (y0 - cy) / s if s < -1e-9 else 9e9))
        rows.append([bm.verts.new((cx + q * c, cy + q * s, z)) for q, z in ((r, z0), (t, z0), (t, z1), (r, z1))])
    for p, q in zip(rows, rows[1:] + rows[:1]):
        for j in range(4):
            bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P.put(bm, mat, M)


def auger(P, y0, y1, r, ri, pitch, mat="steel", t=0.005):
    """Screw conveyor flight about local Y."""
    n = int((y1 - y0) / pitch * (20 if hi() else 10))
    bm = bmesh.new()
    rows = []
    for k in range(n + 1):
        y = y0 + (y1 - y0) * k / n
        a = 2 * pi * (y - y0) / pitch
        rows.append([bm.verts.new((q * cos(a), yy, q * sin(a))) for q, yy in ((ri, y - t / 2), (r, y - t / 2), (r, y + t / 2), (ri, y + t / 2))])
    for p, q in zip(rows, rows[1:]):
        for j in range(4):
            bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P.put(bm, mat)
    P.put(bm_cyl(ri + 0.002, y1 - y0, 16, M=T(0, (y0 + y1) / 2, 0) @ AX("Y")), mat)


def felloe(P, r0, r1, a, span, y0, y1, n=8):
    """Curved timber segment of a wheel rim, middle at angle a (degrees from +Z towards +X)."""
    pts = arc(0, 0, r1, 90 + span / 2, 90 - span / 2, n) + arc(0, 0, r0, 90 - span / 2, 90 + span / 2, n)
    wood(P, bm_prism(pts[::-1], y0, y1), R(a, "Y") @ XZ(0), "X")


# =============================================================================================== water wheel
def build_water_wheel():
    """Roda d'Agua (3 x 3 cells): timber paddle-and-bucket wheel with sole boards, two rims of bolted felloes on eight
    pairs of arms, cast rosettes on an octagonal axle with iron hoops and gudgeons, on two braced timber trestles.
    Contract: FeSpin_Wheel about the axle (0, 0, 1.5)."""
    materials()
    P = Part("feWaterWheel_Base")
    zc = 1.5
    for s in (-1, 1):
        y = s * 0.415
        wood(P, bm_box(2.76, 0.130, 0.130), T(0, y, 0.065), "X")                                        # sill
        for x in (-1.33, 1.33):
            P.put(bm_box(0.045, 0.138, 0.138, M=T(x, y, 0.066)), "steeldark")
        for sx in (-1, 1):
            beam(P, (sx * 1.02, y, 0.100), (sx * 0.150, y, 1.340), 0.120, 0.095, (0, 1, 0))             # rakers
            beam(P, (sx * 0.110, y, 0.110), (sx * 0.110, y, 1.340), 0.105, 0.080, (0, 1, 0))            # posts
            beam(P, (sx * 0.150, y, 0.560), (sx * 0.640, y, 0.560), 0.090, 0.060, (0, 1, 0))
            for x, z in ((1.00, 0.125), (0.640, 0.590), (0.200, 1.250)):                               # iron straps and bolts
                Mk = T(sx * x, y + s * 0.050, z)
                P.put(bm_box(0.062, 0.008, 0.170, M=Mk @ R(sx * -35, "Y")), "steeldark")
                for q in (-0.055, 0.055):
                    hex_nut(P, "bolt", Mk @ R(sx * -35, "Y") @ T(0, s * 0.004, q) @ AX("Y" if s > 0 else "-Y"), af=0.026, h=0.013)
        wood(P, bm_box(0.560, 0.060, 0.110), T(0, y, 1.385), "X")                                       # head beam
        for sx in (-1, 1):
            P.put(bm_box(0.040, 0.092, 0.118, M=T(sx * 0.240, y, 1.385)), "steeldark")
        M = T(0, y, zc)                                                                                # split plummer block
        P.put(bm_box(0.300, 0.056, 0.024, M=T(0, y, 1.450)), "iron")
        P.put(bm_lathe([(SH_R + 0.012, -0.029), (0.090, -0.029), (0.095, -0.024), (0.095, 0.024), (0.090, 0.029), (SH_R + 0.012, 0.029)], 40), "iron", M @ AX("Y"))
        P.put(bm_box(0.230, 0.054, 0.030, M=M @ T(0, 0, -0.022)), "iron")
        P.put(bm_box(0.230, 0.050, 0.022, M=M @ T(0, 0, 0.010)), "iron")
        bush(P, -0.033, 0.033, SH_R, M=M)
        for sx in (-1, 1):
            hex_nut(P, "bolt", T(sx * 0.103, y, zc + 0.021), af=0.026, h=0.016, stud=0.012)
            hex_nut(P, "bolt", T(sx * 0.130, y, 1.462), af=0.024, h=0.012)
        P.put(bm_lathe([(0, 0), (0.014, 0), (0.014, 0.018), (0.026, 0.022), (0.026, 0.052), (0.018, 0.058), (0, 0.058)], 20), "brass", T(0, y, zc + 0.092))
    for x in (-1.16, 1.16):                                                                            # cross ties, clear of the wheel
        wood(P, bm_box(0.110, 0.960, 0.100), T(x, 0, 0.180), "Y")
        for s in (-1, 1):
            hex_nut(P, "bolt", T(x, s * 0.415, 0.230), af=0.032, h=0.016, stud=0.014)
    for x in (-0.78, 0.78):
        wood(P, bm_box(0.090, 0.930, 0.085), T(x, 0, 0.165), "Y")
    ob = finish(P)

    F = Part("FeSpin_Wheel")
    shaft(F, -0.47, 0.47)
    for s in (-1, 1):
        coupling(F, s, hub_len=0.012)
    wood(F, bm_lathe([(0, -0.330), (0.125, -0.330), (0.125, 0.330), (0, 0.330)], 8, a0=pi / 8), AX("Y"))
    for y in (-0.310, -0.120, 0.120, 0.310):
        F.put(ring(0.131, 0.110, 0.030, 40), "steeldark", T(0, y, 0) @ AX("Y"))
    r0, r1 = 1.120, 1.420
    for s in (-1, 1):
        for k in range(8):
            felloe(F, r0, r1, 45 * k, 44.7, s * 0.262 - 0.024, s * 0.262 + 0.024)
            Mj = R(45 * k + 22.5, "Y")                                                                 # iron splice over each joint
            F.put(bm_box(0.200, 0.007, 0.055, M=Mj @ T(0, s * 0.2895, 1.335)), "steeldark")
            F.put(bm_box(0.200, 0.007, 0.055, M=Mj @ T(0, s * 0.2895, 1.195)), "steeldark")
            for x in (-0.075, 0.075):
                for z in (1.195, 1.335):
                    hex_nut(F, "bolt", Mj @ T(x, s * 0.293, z) @ AX("Y" if s > 0 else "-Y"), af=0.022, h=0.010, washer=False)
            Mk = R(45 * k, "Y")                                                                       # arm, mortised in the rosette and bolted to the rim
            wood(F, bm_frustum(0.055, 0.030, 0.042, 0.026, 0.150, 1.300), Mk @ T(0, s * 0.212, 0))
            for z in (1.180, 1.270):
                hex_nut(F, "bolt", Mk @ T(0, s * 0.286, z) @ AX("Y" if s > 0 else "-Y"), af=0.028, h=0.012)
            for q in (0.200, 0.280):
                hex_nut(F, "bolt", Mk @ T(0, s * 0.262, q) @ AX("Y" if s > 0 else "-Y"), af=0.026, h=0.012)
            F.put(bm_box(0.130, 0.090, 0.190, M=Mk @ T(0, s * 0.212, 0.225)), "iron")
        F.put(bm_lathe([(0.115, -0.050), (0.180, -0.050), (0.180, 0.050), (0.115, 0.050)], 48), "iron", T(0, s * 0.212, 0) @ AX("Y"))
        F.put(ring(0.330, 0.115, 0.018, 48), "iron", T(0, s * 0.253, 0) @ AX("Y"))
    n = 24
    for k in range(n):
        Mk = R(360 * k / n, "Y")
        wood(F, bm_box(2 * r0 * math.tan(pi / n) - 0.003, 0.480, 0.024), Mk @ T(0, 0, r0 + 0.010), "Y")      # sole board
        wood(F, bm_box(0.026, 0.480, 0.175), Mk @ T(0.0, 0, r0 + 0.100), "Y")                              # riser
        wood(F, bm_box(0.026, 0.480, 0.150), Mk @ T(0.032, 0, r0 + 0.226) @ R(28, "Y"), "Y")               # tilted paddle lip
        for y in (-0.200, 0.200):
            F.put(bm_box(0.006, 0.030, 0.130, M=Mk @ T(0.016, y, r0 + 0.110)), "steeldark")
    for k in range(4):                                                                                # tie rods from side to side
        p0, p1 = R(90 * k, "Y") @ Vector((0.030, 0.212, 0.760)), R(90 * k + 45, "Y") @ Vector((-0.030, -0.212, 0.760))
        rod(F, p0, p1, 0.009, "steel", 10)
        F.put(bm_cyl(0.015, 0.080, 6, M=T(*((p0 + p1) / 2)) @ look(p1 - p0)), "bolt")
    F.build(origin=(0, 0, zc), parent=ob)
    return ob


# =============================================================================================== windmill
def sail_canvas(P, M, x0, x1, z0, z1, twist, seed):
    """Weathered sail cloth: a slightly bellied sheet with a frayed trailing edge."""
    import random
    rnd = random.Random(seed)
    nx, nz = (8, 22) if hi() else (3, 8)
    bm = bmesh.new()
    lay = {}
    fray = [rnd.uniform(0.0, 0.020) for _ in range(23)]
    for s in (0, 1):
        for i in range(nx + 1):
            for j in range(nz + 1):
                u, v = i / nx, j / nz
                x = x0 + (x1 - fray[int(v * 22)] - x0) * u
                z = z0 + (z1 - z0) * v
                y = -0.010 - 0.016 * sin(pi * u) * (0.55 + 0.45 * abs(sin(pi * v * 6))) - 0.003 * s
                q = R(twist(z), "Z") @ Vector((x, y, 0))
                lay[s, i, j] = bm.verts.new((q.x, q.y, z))
    for i in range(nx):
        for j in range(nz):
            bm.faces.new((lay[0, i, j], lay[0, i + 1, j], lay[0, i + 1, j + 1], lay[0, i, j + 1]))
            bm.faces.new((lay[1, i, j], lay[1, i, j + 1], lay[1, i + 1, j + 1], lay[1, i + 1, j]))
    rim = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(nz)] + [(i, nz) for i in range(nx, 0, -1)] + [(0, j) for j in range(nz, 0, -1)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new((lay[(0,) + a], lay[(1,) + a], lay[(1,) + b], lay[(0,) + b]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P.put(bm, "sailcloth", M)


def build_windmill():
    """Moinho de Vento (1 cell + sails): the head of a post mill: braced timber frame with a shingled roof, windshaft in
    two iron bearings, wooden brake wheel with its band brake and lever, and four twisted lattice sails with cloth.
    Contracts: FeSpin_Shaft and FeSpin_WindSails on the same axis (z 0.5; the sails turn in front of the block)."""
    materials()
    P = Part("feWindmill_Base")
    for y in (-0.400, 0.380):
        wood(P, bm_box(0.900, 0.100, 0.090), T(0, y, 0.045), "X")
    for x in (-0.385, 0.385):
        wood(P, bm_box(0.100, 0.880, 0.080), T(x, -0.010, 0.110), "Y")
        for y in (-0.400, 0.380):
            hex_nut(P, "bolt", T(x, y, 0.150), af=0.028, h=0.015, stud=0.012)
            wood(P, bm_box(0.080, 0.080, 0.630), T(x, y, 0.460))
            P.put(bm_box(0.030, 0.088, 0.100, M=T(x, y, 0.190)), "steeldark")
        wood(P, bm_box(0.080, 0.880, 0.080), T(x, -0.010, 0.790), "Y")
        beam(P, (x, -0.350, 0.180), (x, 0.330, 0.740), 0.060, 0.045, (1, 0, 0))
        sx = 1 if x > 0 else -1
        for y, z in ((-0.330, 0.197), (0.310, 0.723)):
            hex_nut(P, "bolt", T(x + sx * 0.0225, y, z) @ AX("X" if sx > 0 else "-X"), af=0.024, h=0.012)
    for y in (-0.400, 0.380):
        wood(P, bm_box(0.690, 0.080, 0.110), T(0, y, 0.375), "X")                                       # bearing beam
        wood(P, bm_box(0.690, 0.070, 0.070), T(0, y, 0.790), "X")
        for sx in (-1, 1):
            beam(P, (sx * 0.345, y, 0.200), (sx * 0.190, y, 0.325), 0.055, 0.050, (0, 1, 0))
        M = T(0, y, AXZ)
        P.put(bm_box(0.270, 0.072, 0.022, M=T(0, y, 0.440)), "iron")
        P.put(bm_lathe([(SH_R + 0.012, -0.034), (0.088, -0.034), (0.092, -0.030), (0.092, 0.030), (0.088, 0.034), (SH_R + 0.012, 0.034)], 36), "iron", M @ AX("Y"))
        P.put(bm_box(0.215, 0.060, 0.040, M=M @ T(0, 0, -0.018)), "iron")
        bush(P, -0.038, 0.038, SH_R, M=M)
        for sx in (-1, 1):
            hex_nut(P, "bolt", T(sx * 0.098, y, AXZ + 0.002), af=0.022, h=0.014, stud=0.010)
            hex_nut(P, "bolt", T(sx * 0.120, y, 0.451), af=0.020, h=0.010)
        grease_nipple(P, T(0, y, AXZ + 0.090))
    # roof: rafters, ridge, boards
    wood(P, bm_box(0.050, 0.860, 0.050), T(0, -0.010, 0.950), "Y")
    for y in (-0.400, -0.010, 0.380):
        for sx in (-1, 1):
            beam(P, (sx * 0.430, y, 0.815), (0, y, 0.948), 0.045, 0.040, (0, 1, 0))
    ang = math.degrees(math.atan2(0.133, 0.430))
    for sx in (-1, 1):
        for k in range(5):
            t = (k + 0.5) / 5
            x, z = 0.478 * (1 - t), 0.832 + 0.143 * t
            wood(P, bm_box(0.112, 0.930 - 0.012 * (k % 2), 0.013), T(sx * x, -0.010 + 0.005 * (k % 3), z) @ R(sx * (ang + 4), "Y"), "Y")
    P.put(bm_box(0.075, 0.935, 0.005, M=T(0.030, -0.010, 0.979) @ R(ang, "Y")), "steeldark")
    P.put(bm_box(0.075, 0.935, 0.005, M=T(-0.030, -0.010, 0.979) @ R(-ang, "Y")), "steeldark")
    # band brake round the brake wheel, anchored on the frame, with its lever
    by, br = 0.020, 0.268
    band(P, T(0, by, AXZ) @ R(90, "X"), br + 0.004, -205, 25, 0.045, 0.006, "steeldark", 40)
    for a in (-205, 25):
        q = Vector((cos(radians(a)) * (br + 0.024), 0, -sin(radians(a)) * (br + 0.024)))
        P.put(bm_box(0.030, 0.045, 0.024, M=T(q.x, by, AXZ + q.z)), "steeldark")
    qa = Vector((-0.254, by, AXZ - 0.118))
    rod(P, qa, (-0.385, by, AXZ - 0.118), 0.010, "steel")
    rod(P, (0.254, by, AXZ - 0.118), (0.345, by, 0.330), 0.009, "steel")
    wood(P, bm_box(0.036, 0.560, 0.045), T(0.345, 0.150, 0.330), "Y")                                   # lever, pivoted on the side frame
    P.put(bm_cyl(0.010, 0.090, 12, M=T(0.365, 0.380, 0.330) @ AX("X")), "steel")
    P.put(bm_box(0.012, 0.050, 0.060, M=T(0.348, 0.350, 0.330)), "steeldark")
    ob = finish(P)

    F = Part("FeSpin_Shaft")
    shaft(F, -0.500, 0.47)
    coupling(F, 1, hub_len=0.022)
    wood(F, bm_lathe([(0, -0.340), (0.088, -0.340), (0.088, 0.320), (0, 0.320)], 8, a0=pi / 8), AX("Y"))
    for y in (-0.325, -0.150, 0.180, 0.305):
        F.put(ring(0.094, 0.080, 0.022, 36), "steeldark", T(0, y, 0) @ AX("Y"))
    for k in range(6):
        felloe(F, 0.205, br, 60 * k, 59.7, by - 0.030, by + 0.030)
        felloe(F, 0.195, br - 0.012, 60 * k + 30, 59.7, by + 0.028, by + 0.052)
        for a in (-20, 20):
            hex_nut(F, "bolt", R(60 * k + a, "Y") @ T(0, by - 0.030, 0.236) @ AX("-Y"), af=0.018, h=0.009, washer=False)
    for s in (-1, 1):                                                                                  # clasp arms
        for a in (0, 90):
            wood(F, bm_box(0.050, 0.036, 0.440), R(a, "Y") @ T(s * 0.095, by + (0.006 if a else -0.006), 0))
    for k in range(30):                                                                                # hornbeam cogs
        wood(F, bm_frustum(0.012, 0.009, 0.008, 0.007, 0, 0.044), R(12 * k, "Y") @ T(0, by + 0.050, 0.226) @ AX("Y"))
    F.build(origin=(0, 0, AXZ), parent=ob)

    # sails: two stocks through the iron poll end, whips clamped on them, lattice with weather (twist), cloth
    G = Part("FeSpin_WindSails")
    G.put(bm_lathe([(0, 0.010), (0.085, 0.010), (0.085, -0.010), (0.070, -0.016), (0, -0.016)], 36), "iron", AX("Y"))
    G.put(bm_box(0.170, 0.190, 0.170, M=T(0, -0.110, 0)), "iron")
    for s in (-1, 1):
        G.put(ring(0.128, 0.0, 0.018, 36), "iron", T(0, -0.110 + s * 0.096, 0) @ AX("Y"))
    G.put(bm_lathe([(0, 0), (0.060, 0), (0.054, 0.020), (0.030, 0.034), (0, 0.038)], 28), "iron", T(0, -0.214, 0) @ AX("-Y"))
    bolts_ring(G, T(0, -0.215, 0) @ AX("-Y"), 0.100, 8, 0.022)
    twist = lambda z: 21 - 15 * (z - 0.3) / 1.2  # noqa: E731
    for k in range(4):
        Mk = R(90 * k, "Y")
        ys = -0.070 if k % 2 == 0 else -0.150
        My = Mk @ T(0, ys, 0)
        wood(G, bm_frustum(0.033, 0.033, 0.026, 0.026, 0.080, 0.780), My)                               # stock
        wood(G, bm_frustum(0.022, 0.017, 0.015, 0.012, 0.250, 1.500), Mk @ T(0, ys - 0.046, 0))         # whip
        for z in (0.300, 0.500, 0.720):
            G.put(bm_box(0.080, 0.112, 0.016, M=Mk @ T(0, ys - 0.021, z)), "steeldark")
            hex_nut(G, "bolt", Mk @ T(0, ys - 0.077, z) @ AX("-Y"), af=0.020, h=0.010, washer=False)
        G.put(bm_box(0.086, 0.074, 0.030, M=My @ T(0, 0, 0.140)), "steeldark")
        Ms = Mk @ T(0, ys - 0.056, 0)
        nb = 12
        zs = [0.330 + 1.150 * j / (nb - 1) for j in range(nb)]
        for z in zs:                                                                                  # sail bars, through the whip
            wood(G, bm_box(0.375, 0.010, 0.016), Ms @ R(twist(z), "Z") @ T(0.1275, 0, z), "X")
        for x, w in ((0.305, 0.016), (0.210, 0.011), (0.115, 0.011), (-0.052, 0.014)):                     # hemlath and uplongs
            for z0, z1 in zip(zs, zs[1:]):
                p0, p1 = R(twist(z0), "Z") @ Vector((x, 0.009, 0)), R(twist(z1), "Z") @ Vector((x, 0.009, 0))
                e = Vector((0, 0, 0.004))
                beam(G, Ms @ (p0 + Vector((0, 0, z0)) - e), Ms @ (p1 + Vector((0, 0, z1)) + e), w, 0.010, Ms.to_3x3() @ (R(twist(z0), "Z") @ Vector((0, 1, 0))))
        sail_canvas(G, Ms, 0.014, 0.300, 0.350, 1.470, twist, 5 + k)
        for z in zs[1::2]:                                                                            # lacing on the hemlath
            q = Ms @ (R(twist(z), "Z") @ Vector((0.297, -0.006, 0)) + Vector((0, 0, z - 0.030)))
            G.put(ring(0.013, 0.009, 0.005, 12), "markblack", T(*q) @ Mk @ R(20, "Z"))
    G.build(origin=(0, -0.520, AXZ), parent=ob)
    return ob


# =============================================================================================== bus
def build_bus():
    """Barramento: open slate switchboard: copper bars on porcelain behind the slate, one knife switch and fuse per
    dynamo, volt and ammeter, glass-wool cable tails to four incoming insulators, the big outgoing one on top.
    Contract: WireOffset on the outgoing terminal."""
    materials()
    P = Part("feBus_Base")
    base_plate(P, 0.44, 0.32, 0.030, "frame", 0.045)
    hw, y0 = 0.350, -0.050
    for sx in (-1, 1):
        for y in (y0 + 0.014, 0.230):
            E.angle_post(P, sx * hw, y, -sx, 1 if y < 0.1 else -1, 0.030, 0.800 if y < 0.1 else 0.560, 0.042, 0.006, "paint_grey2")
        flat(P, (sx * (hw - 0.003), y0 + 0.030, 0.780), (sx * (hw - 0.003), 0.225, 0.550), 0.034, 0.006, (1, 0, 0), "paint_grey2")
        flat(P, (sx * (hw - 0.003), y0 + 0.030, 0.120), (sx * (hw - 0.003), 0.225, 0.120), 0.034, 0.006, (1, 0, 0), "paint_grey2")
        for z in (0.120, 0.550):
            hex_nut(P, "bolt", T(sx * hw, 0.205, z) @ AX("X" if sx > 0 else "-X"), af=0.018, h=0.010, washer=False)
    for z in (0.110, 0.780):
        P.put(bm_box(2 * hw, 0.030, 0.040, M=T(0, y0 + 0.027, z)), "paint_grey2")
    P.put(bm_box(2 * hw, 0.030, 0.034, M=T(0, 0.215, 0.543)), "paint_grey2")
    for z0, z1 in ((0.150, 0.500), (0.508, 0.800)):                                                     # two slate slabs
        box(P, -hw + 0.004, hw - 0.004, y0 - 0.014, y0 + 0.014, z0, z1, "slate")
        for sx in (-1, 1):
            for z in (z0 + 0.030, z1 - 0.030):
                P.put(bm_lathe([(0, 0), (0.014, 0), (0.012, 0.007), (0, 0.010)], 18), "brass", T(sx * (hw - 0.024), y0 - 0.014, z) @ AX("-Y"))
    f = y0 - 0.014
    for x, a in ((-0.185, 35), (0.185, -12)):
        dial(P, T(x, f - 0.024, 0.655) @ AX("-Y"), 0.095, red=20, case="brass")
        pointer(P, T(x, f - 0.024, 0.655) @ AX("-Y"), 0.095, a)
        P.put(bm_cyl(0.080, 0.012, 32, M=T(x, f - 0.004, 0.655) @ AX("Y")), "brass")
    P.put(bm_lathe([(0, 0), (0.026, 0), (0.026, 0.010), (0.018, 0.014), (0.018, 0.030), (0, 0.040)], 24), "fx_glow", T(0, f, 0.700) @ AX("-Y"))
    P.put(ring(0.030, 0.0, 0.016, 28), "brass", T(0, f - 0.006, 0.700) @ AX("Y"))
    nameplate(P, T(0, f + 0.0015, 0.590), w=0.100, h=0.036)
    xs = (-0.246, -0.082, 0.082, 0.246)
    for i, x in enumerate(xs):                                                                         # double pole knife switches + fuses
        opened = i == 3
        for sx in (-1, 1):
            xx = x + sx * 0.026
            for z in (0.440, 0.345):
                P.put(bm_box(0.022, 0.012, 0.030, M=T(xx, f - 0.006, z)), "copper")
                for t in (-1, 1):
                    P.put(bm_box(0.004, 0.026, 0.024, M=T(xx + t * 0.0055, f - 0.022, z)), "copper")
            Mb = T(xx, f - 0.024, 0.345) @ R(52 if opened else 0, "X")
            P.put(bm_box(0.006, 0.018, 0.140, M=Mb @ T(0, 0, 0.060)), "copper")
            P.put(bm_cyl(0.005, 0.022, 10, M=T(xx, f - 0.024, 0.345) @ AX("X")), "bolt")
            for z in (0.290, 0.190):                                                                  # fuse clips, porcelain link
                P.put(bm_box(0.026, 0.022, 0.020, M=T(xx, f - 0.011, z)), "brass")
            P.put(bm_lathe([(0, -0.050), (0.010, -0.050), (0.010, -0.034), (0.014, -0.030), (0.014, 0.030), (0.010, 0.034), (0.010, 0.050), (0, 0.050)], 16), "porcelain",
                  T(xx, f - 0.026, 0.240))
            P.put(bm_box(0.012, 0.008, 0.060, M=T(xx, f - 0.004, 0.317)), "copper")
            P.put(bm_cyl(0.006, 0.070, 10, M=T(xx, y0 + 0.015, 0.440) @ AX("Y")), "copper")             # studs through the slate
            P.put(bm_cyl(0.006, 0.070, 10, M=T(xx, y0 + 0.015, 0.190) @ AX("Y")), "copper")
        Mb = T(x, f - 0.024, 0.345) @ R(52 if opened else 0, "X")
        P.put(bm_box(0.070, 0.016, 0.018, M=Mb @ T(0, 0, 0.128)), "markblack")
        P.put(bm_lathe([(0, 0), (0.007, 0), (0.007, 0.012), (0.012, 0.020), (0.010, 0.050), (0, 0.054)], 16), "markblack", Mb @ T(0, -0.006, 0.128) @ AX("-Y"))
    # rear: two bars over all circuits
    yb = y0 + 0.052
    for zz in (0.470, 0.405):
        P.put(bm_box(0.640, 0.008, 0.036, M=T(0, yb, zz)), "copper")
        for x in (-0.300, 0.0, 0.300):
            P.put(bm_lathe([(0, 0), (0.016, 0), (0.016, 0.010), (0.011, 0.014), (0.016, 0.020), (0.016, 0.035), (0, 0.035)], 18), "porcelain", T(x, y0 + 0.014, zz) @ AX("Y"))
            hex_nut(P, "bolt", T(x, yb + 0.004, zz) @ AX("Y"), af=0.016, h=0.008, washer=False)
    for x in xs:
        P.put(bm_box(0.020, 0.006, 0.050, M=T(x - 0.026, yb - 0.004, 0.450)), "copper")
        P.put(bm_box(0.020, 0.006, 0.050, M=T(x + 0.026, yb - 0.004, 0.425)), "copper")
    for z in (0.470, 0.405):                                                                           # riser to the outgoing terminal
        sx = 1 if z > 0.45 else -1
        P.put(bm_box(0.030, 0.006, 0.420 if sx > 0 else 0.485, M=T(sx * 0.055, yb + 0.006, z + (0.210 if sx > 0 else 0.2425))), "copper")
    # incoming insulators on the rear rail with their tails
    for x in xs:
        insulator(P, x, 0.215, 0.560, h=0.130, r=0.028)
        tube(P, [(x, 0.215, 0.692), (x, 0.262, 0.670), (x, 0.262, 0.250), (x - 0.026, 0.120, 0.190), (x - 0.026, y0 + 0.046, 0.190)], 0.008, "rubber", bend=0.030, segs=12, weld=False)
        tube(P, [(x + 0.026, y0 + 0.046, 0.190), (x + 0.026, 0.080, 0.190), (x + 0.026, 0.080, 0.032)], 0.007, "rubber", bend=0.022, segs=12, weld=False)
    # top bracket, big outgoing insulator, small neutral one
    P.put(bm_box(0.170, 0.330, 0.014, M=T(0, -0.085, 0.807)), "paint_grey2")
    for sx in (-1, 1):
        flat(P, (sx * 0.068, -0.225, 0.800), (sx * 0.068, y0 - 0.010, 0.735), 0.026, 0.006, (1, 0, 0), "paint_grey2")
        hex_nut(P, "bolt", T(sx * 0.070, y0 - 0.010, 0.814), af=0.018, h=0.010)
    insulator(P, 0, -0.200, 0.814, h=0.150, r=0.046)
    P.put(bm_box(0.142, 0.026, 0.006, M=T(0, yb + 0.012, 0.888)), "copper")
    tube(P, [(0, yb + 0.012, 0.888), (0, -0.060, 0.920), (0, -0.196, 0.972)], 0.011, "copper", bend=0.03, segs=14, weld=False)
    for sx in (-1, 1):
        P.put(bm_box(0.024, 0.040, 0.090, M=T(sx * 0.055, yb + 0.004, 0.848)), "slate")
    hazard_edge(P, -0.44, 0.44, -0.3215, 0.015, 0.026)
    ob = finish(P)
    empty("WireOffset", (0, -0.200, 0.985), parent=ob)
    return ob


# =============================================================================================== boiler drum
def build_boiler_drum():
    """Tambor de Caldeira: one riveted section of a horizontal boiler: bolted blank covers on the ends (the next section
    bolts on), lagged shell, steam dome with the outlet flange on top, manhole, gauge glass with a float bead, twin
    safety valves, a donkey feed pump, on a closed casing that takes the heat of the firebox below.
    Contracts: FeNeedle_Steam, FeSurface_r0.22_Level (float in the glass), FeWorkSpin_x1.5_FeedPump, FeFx_Steam_1."""
    materials()
    P = Part("feBoilerDrum_Base")
    c, r = 0.500, 0.360
    X = T(0, 0, c) @ AX("X")
    # casing below: sheet with angles, seat plate
    P.put(bm_box(0.920, 0.620, 0.022, M=T(0, 0, 0.011)), "iron")
    P.put(bm_frustum(0.440, 0.298, 0.440, 0.298, 0.020, 0.330), "paint_black")
    for sx in (-1, 1):
        for sy in (-1, 1):
            E.angle_post(P, sx * 0.446, sy * 0.303, -sx, -sy, 0.020, 0.330, 0.036, 0.008, "steeldark")
            hex_nut(P, "bolt", T(sx * 0.380, sy * 0.302, 0.022), af=0.018, h=0.010, washer=False)
    for z in (0.050, 0.290):
        rivet_row(P, (-0.40, -0.297, z), (0.40, -0.297, z), 15, (0, -1, 0), 0.007)
        rivet_row(P, (-0.40, 0.297, z), (0.40, 0.297, z), 15, (0, 1, 0), 0.007)
    P.put(bm_box(0.180, 0.020, 0.110, M=T(-0.200, -0.303, 0.165)), "iron")                              # soot door
    for z in (0.135, 0.195):
        P.put(bm_box(0.080, 0.010, 0.014, M=T(-0.255, -0.316, z)), "steeldark")
    P.put(bm_cyl(0.010, 0.040, 12, M=T(-0.135, -0.325, 0.165) @ AX("Y")), "steel")
    # shell
    P.put(bm_lathe([(0, -0.470), (r, -0.470), (r, 0.470), (0, 0.470)], 72), "paint_black", X)
    P.put(bm_lathe([(r, -0.350), (r + 0.022, -0.350), (r + 0.022, 0.350), (r, 0.350)], 72), "cladding", X)
    for x in (-0.335, -0.115, 0.115, 0.335):
        P.put(ring(r + 0.0265, r + 0.018, 0.026, 72), "brass", T(x, 0, c) @ AX("X"))
        P.put(bm_box(0.026, 0.046, 0.014, M=T(x, 0, c) @ R(-62, "X") @ T(0, 0, r + 0.030)), "brass")
    for s in (-1, 1):
        Ms = T(0, 0, c) @ AX("X" if s > 0 else "-X")
        P.put(bm_lathe([(r - 0.01, 0.418), (r + 0.048, 0.418), (r + 0.050, 0.421), (r + 0.050, 0.452), (r - 0.01, 0.452)], 72), "steeldark", Ms)
        P.put(bm_lathe([(0, 0.455), (r + 0.050, 0.455), (r + 0.050, 0.484), (r + 0.047, 0.487), (r - 0.02, 0.487), (r - 0.04, 0.481), (0, 0.481)], 72), "iron", Ms)
        bolts_ring(P, Ms @ T(0, 0, 0.487), r + 0.024, 24, 0.018, small=True)
        for k in range(24 if hi() else 0):
            a = 2 * pi * (k + 0.5) / 24
            hex_nut(P, "bolt", Ms @ T((r + 0.026) * cos(a), (r + 0.026) * sin(a), 0.419) @ R(180, "X"), af=0.018, h=0.010, washer=False)
        fluid_port(P, (s * 0.5, 0, c), (s, 0, 0), 0.030)
        rivet_belt = [(s * 0.375, 48), (s * 0.398, 48)]
        for x, n in rivet_belt:
            for k in range(n if hi() else 0):
                a = 2 * pi * k / n
                rivet(P, "bolt", T(x, r * cos(a), c + r * sin(a)) @ look((0, cos(a), sin(a))), r=0.0065)
        fluid_port(P, (0, s * 0.5, c), (0, s, 0), 0.130)
        P.put(bm_lathe([(PIPE_R, 0), (0.094, 0), (0.094, 0.016), (0.068, 0.022), (PIPE_R, 0.022)], 36), "steeldark", T(0, s * (r + 0.018), c) @ AX("Y" if s > 0 else "-Y"))
    # dome with the outlet
    P.put(bm_lathe([(0, 0.830), (0.176, 0.830), (0.176, 0.866), (0.150, 0.872), (0.134, 0.884), (0.134, 0.930), (0.122, 0.956), (0.094, 0.972), (0, 0.972)], 56), "paint_black")
    bolts_ring(P, T(0, 0, 0.868), 0.162, 14, 0.016)
    fluid_port(P, (0, 0, 1.0), (0, 0, 1), 0.040)
    for x in (-0.255, 0.255):
        pop_valve(P, x, 0.0, c + r + 0.018, 1.30)
        P.put(ring(0.034, 0.0, 0.016, 28), "bronze", T(x, 0, c + r + 0.022))
    # manhole on the upper front
    Mm = T(-0.225, 0, c) @ R(52, "X") @ T(0, 0, r + 0.020)
    P.put(bm_lathe([(0, 0), (0.090, 0), (0.090, 0.014), (0.076, 0.018), (0.070, 0.026), (0, 0.030)], 44), "iron", Mm @ S(1, 0.78, 1))
    P.put(bm_box(0.024, 0.176, 0.020, M=Mm @ T(0, 0, 0.040)), "iron")
    hex_nut(P, "bolt", Mm @ T(0, 0, 0.050), af=0.030, h=0.018, stud=0.012)
    # gauge glass and pressure gauge
    gx, z0, z1 = 0.235, 0.360, 0.640
    wall = -sqrt((r + 0.022) ** 2 - 0.14 ** 2) + 0.004
    gauge_glass(P, gx, -0.420, z0, z1, wall, r=0.0095, liquid=False)
    Mg = T(-0.250, -0.432, 0.440) @ AX("-Y")
    dial(P, Mg, 0.066)
    tube(P, [(-0.250, wall + 0.020, 0.335), (-0.250, -0.408, 0.335), (-0.250, -0.408, 0.400)], 0.009, "copper", bend=0.022, segs=12, weld=False)
    P.put(bm_box(0.030, 0.060, 0.030, M=T(-0.250, -0.385, 0.440)), "bronze")
    nameplate(P, T(-0.225, -0.2935 - 0.0055, 0.258), w=0.110, h=0.040)
    # donkey pump on the back bracket: eccentric, plunger pump, line to the boiler
    px, py = 0.270, 0.395
    P.put(bm_box(0.180, 0.180, 0.012, M=T(px, 0.370, 0.040)), "paint_green2")
    for sx in (-1, 1):
        plate_yz(P, [(0.285, 0.046), (0.450, 0.046), (0.285, 0.013)][::-1], px + sx * 0.070 - 0.004, px + sx * 0.070 + 0.004, "paint_green2")
    P.put(bm_box(0.075, 0.085, 0.110, M=T(px, 0.355, 0.100)), "paint_green2")
    P.put(bm_lathe([(0.0125, 0), (0.030, 0), (0.030, 0.022), (0.0125, 0.022)], 24), "bronze", T(px, 0.392, 0.150) @ AX("Y"))
    P.put(bm_box(0.075, 0.060, 0.060, M=T(px, 0.366, 0.160)), "paint_green2")
    P.put(bm_lathe([(0, 0.185), (0.026, 0.185), (0.026, 0.235), (0.032, 0.238), (0.032, 0.248), (0, 0.250)], 24), "bronze", T(px, 0.355, 0))
    tube(P, [(px, 0.355, 0.245), (px, 0.355, 0.300), (px, 0.440, 0.330), (px, 0.440, 0.480), (px, 0.350, 0.480)], 0.012, "copper", bend=0.028, segs=14)
    P.put(ring(0.026, 0.0, 0.014, 24), "bronze", T(px, 0.366, 0.480) @ AX("Y"))
    tube(P, [(px - 0.030, 0.355, 0.090), (px - 0.120, 0.355, 0.090), (px - 0.120, 0.355, 0.012), (px - 0.120, 0.290, 0.012)], 0.010, "copper", bend=0.022, segs=12)
    ob = finish(P)

    F = Part("FeWorkSpin_x1.5_FeedPump")
    F.put(bm_cyl(0.0115, 0.070, 18, M=T(0, 0.022, 0) @ AX("Y")), "steel")
    flywheel(F, 0.088, 0.024, 0.040, rim=0.018, hub=0.022, spokes=5)
    hex_nut(F, "bolt", T(0, 0.056, 0) @ AX("Y"), af=0.018, h=0.008, washer=False)
    F.build(origin=(px, 0.392, 0.150), parent=ob)
    needle("FeNeedle_Steam", Mg @ T(0, 0, 0.0085), ob, r=0.066, red=True)
    L = Part("FeSurface_r0.22_Level")
    L.put(bm_lathe([(0, -0.009), (0.0078, -0.007), (0.0078, 0.007), (0, 0.009)], 16), "mark_red")
    L.build(origin=(gx, -0.420, z0 + 0.030), parent=ob, bevel=0)
    empty("FeFx_Steam_1", (0.255, 0.0, 0.985), parent=ob)
    return ob


# =============================================================================================== boiler firebox
def build_boiler_firebox():
    """Fornalha de Caldeira: brick furnace held by rolled buckstays and tie rods, twin fire doors over an ash pit, coal
    hopper with a screw stoker on one side, forced-draught fan behind it, gas ring fed from the back, seat plate for the
    drum on top. Contracts: FeWorkSpin_x0.6_Stoker, FeWorkSpin_x6_Blower, FeFx_Fire_1, FeFx_Smoke_1."""
    materials()
    P = Part("feBoilerFirebox_Base")
    bx0, bx1, by0, by1 = -0.420, 0.190, -0.390, 0.390
    P.put(bm_box(0.960, 0.940, 0.045, M=T(0, 0, 0.0225)), "frame")
    box(P, bx0, bx1, by0, by1, 0.040, 0.930, "brick")
    box(P, bx0 - 0.012, bx1 + 0.012, by0 - 0.012, by1 + 0.012, 0.040, 0.110, "firebrick")
    # seat plate: rim, soot inside
    plate_hole(P, -0.480, 0.480, -0.460, 0.460, 0, 0, 0.270, 0.955, 1.000, "iron")
    P.put(bm_cyl(0.275, 0.020, 40, M=T(0, 0, 0.955)), "soot")
    P.put(bm_box(0.900, 0.860, 0.030, M=T(0, 0, 0.940)), "steeldark")
    # buckstays: channels at the corners and in the middle of the sides, tie rods over the brick
    for x in (bx0 - 0.018, bx1 + 0.018):
        for y in (-0.300, 0.300):
            P.put(bm_box(0.012, 0.070, 0.900, M=T(x - 0.012 * (1 if x < 0 else -1), y, 0.490)), "paint_green2")
            for q in (-0.032, 0.032):
                P.put(bm_box(0.034, 0.007, 0.900, M=T(x, y + q, 0.490)), "paint_green2")
            for z in (0.180, 0.860):
                hex_nut(P, "bolt", T(x + (-0.018 if x < 0 else 0.018), y, z) @ AX("-X" if x < 0 else "X"), af=0.026, h=0.014, stud=0.010)
    for x in (bx0 + 0.035, bx1 - 0.035):
        P.put(bm_box(0.070, 0.012, 0.900, M=T(x, by0 - 0.034, 0.490)), "paint_green2")
        for q in (-0.032, 0.032):
            P.put(bm_box(0.007, 0.034, 0.900, M=T(x + q, by0 - 0.018, 0.490)), "paint_green2")
        P.put(bm_box(0.070, 0.026, 0.900, M=T(x, by1 + 0.012, 0.490)), "paint_green2")
        for z in (0.150, 0.865):
            hex_nut(P, "bolt", T(x, by0 - 0.040, z) @ AX("-Y"), af=0.024, h=0.013)
    for x in (0.448,):                                                                                # posts carrying the plate on the open side
        for y in (-0.430, 0.430):
            E.angle_post(P, x + 0.012, y + (0.012 if y > 0 else -0.012), -1, -1 if y > 0 else 1, 0.045, 0.956, 0.050, 0.008, "paint_green2")
    # front plate with the doors
    cx = (bx0 + bx1) / 2
    fy = by0 - 0.012
    P.put(bm_box(0.480, 0.024, 0.520, M=T(cx, by0 - 0.004, 0.580)), "iron")
    for sx in (-1, 1):
        firebox_door(P, cx + sx * 0.118, fy - 0.002, 0.620, 0.165, 0.225)
    P.put(bm_box(0.480, 0.060, 0.016, M=T(cx, fy - 0.028, 0.452)), "iron")                               # dead plate
    for sx in (-1, 1):
        P.put(bm_box(0.200, 0.014, 0.130, M=T(cx + sx * 0.112, fy - 0.004, 0.350)), "iron")             # ash doors with a rose damper
        P.put(bm_lathe([(0, 0), (0.044, 0), (0.044, 0.008), (0, 0.010)], 32), "steeldark", T(cx + sx * 0.112, fy - 0.011, 0.350) @ AX("-Y"))
        for k in range(6):
            P.put(bm_box(0.010, 0.003, 0.022, M=T(cx + sx * 0.112, fy - 0.0200, 0.350) @ R(60 * k, "Y") @ T(0, 0, 0.027)), "fx_glow")
        P.put(bm_cyl(0.007, 0.020, 12, M=T(cx + sx * 0.112, fy - 0.028, 0.350) @ AX("Y")), "steel")
    nameplate(P, T(cx, by0 - 0.0165, 0.808), w=0.140, h=0.046)
    P.put(bm_box(0.460, 0.030, 0.060, M=T(cx, by0 - 0.012, 0.200)), "firebrick")
    # flue behind, up the back edge (it clears the drum above)
    P.put(bm_box(0.170, 0.020, 0.170, M=T(-0.215, by1 + 0.008, 0.660)), "iron")
    tube(P, [(-0.215, by1, 0.660), (-0.215, by1 + 0.052, 0.660), (-0.215, by1 + 0.052, 0.940)], 0.048, "stack", bend=0.050, segs=28)
    P.put(ring(0.054, 0.040, 0.022, 32), "steeldark", T(-0.215, by1 + 0.052, 0.930))
    P.put(bm_cyl(0.0435, 0.004, 24, M=T(-0.215, by1 + 0.052, 0.936)), "soot")
    # gas: flange, cock, ring main into the brick
    fluid_port(P, (0, 0.5, 0.5), (0, 1, 0), 0.115)
    P.put(ring(0.090, 0.0, 0.020, 36), "steeldark", T(0, by1 + 0.008, 0.500) @ AX("Y"))
    tube(P, [(0.040, by1 + 0.055, 0.500), (0.110, by1 + 0.055, 0.500), (0.110, by1 + 0.055, 0.300), (0.110, by1 - 0.010, 0.300)], 0.012, "copper", bend=0.026, segs=12)
    P.put(bm_box(0.026, 0.026, 0.026, M=T(0.110, by1 + 0.055, 0.400)), "brass")
    P.put(bm_box(0.008, 0.008, 0.060, M=T(0.110, by1 + 0.073, 0.415)), "paint_red")
    # hopper and stoker trough
    hx0, hx1, hy0, hy1 = 0.232, 0.452, -0.380, -0.020
    sy, sz, sr = -0.200, 0.235, 0.050
    for a in ((hx0, hx0 + 0.008, hy0, hy1), (hx0, hx1, hy0, hy0 + 0.008), (hx0, hx1, hy1 - 0.008, hy1)):
        box(P, *a, 0.480, 0.830, "paint_grey2")
    box(P, hx1 - 0.008, hx1, hy0, hy1, 0.480, 0.700, "paint_grey2")
    for y in (hy0, hy1):
        P.put(bm_box(hx1 - hx0 + 0.016, 0.016, 0.022, M=T((hx0 + hx1) / 2, y, 0.826)), "steeldark")
    P.put(bm_box(0.016, hy1 - hy0, 0.022, M=T(hx1, (hy0 + hy1) / 2, 0.700)), "steeldark")
    P.put(bm_frustum(0.085, 0.052, 0.110, 0.180, 0.300, 0.484, cx=(hx0 + hx1) / 2, cy=sy), "paint_grey2")
    coal_heap(P, hx0 + 0.008, hx1 - 0.008, hy0 + 0.008, hy1 - 0.008, 0.660, lumps=34, top=0.070)
    for s in (-1, 1):                                                                                 # open trough: the screw is seen working
        P.put(bm_box(0.262, 0.007, 0.062, M=T(0.313, sy + s * (sr + 0.010), sz)), "paint_grey2")
        for x in (0.262, 0.402):
            P.put(bm_box(0.020, 0.010, 0.060, M=T(x, sy + s * (sr + 0.004), 0.290)), "paint_grey2")
    P.put(bm_box(0.262, 0.127, 0.008, M=T(0.313, sy, sz - 0.062)), "paint_grey2")
    P.put(bm_box(0.262, 0.112, 0.040, M=T(0.313, sy, sz - 0.080)), "steeldark")
    for x in (0.230, 0.420):
        P.put(bm_box(0.040, 0.110, 0.140, M=T(x, sy, 0.110)), "steeldark")
    P.put(ring(0.090, 0.056, 0.020, 36), "iron", T(bx1 + 0.010, sy, sz) @ AX("X"))
    P.put(bm_lathe([(0.0145, -0.012), (0.040, -0.012), (0.040, 0.014), (0.0145, 0.014)], 24), "iron", T(0.440, sy, sz) @ AX("X"))
    P.put(bm_box(0.018, 0.127, 0.060, M=T(0.440, sy, sz - 0.052)), "iron")
    # forced-draught fan: scroll with a wire inlet, duct into the ash pit, motor behind
    fx, fy2, fz, fr = 0.335, 0.215, 0.235, 0.135
    P.put(bm_lathe([(0.082, -0.050), (0.132, -0.050), (0.136, -0.046), (0.136, 0.046), (0.132, 0.050), (0, 0.050), (0, 0.044), (0.126, 0.044), (0.126, -0.044), (0.082, -0.044)], 56),
          "paint_blue", T(fx, fy2, fz) @ AX("-X"))
    P.put(bm_box(0.094, 0.150, 0.110, M=T(0.240, fy2 + 0.040, 0.105)), "paint_blue")
    P.put(bm_box(0.020, 0.170, 0.130, M=T(bx1 + 0.018, fy2 + 0.040, 0.110)), "steeldark")
    for k in range(3):
        P.put(ring(0.030 + 0.022 * k, 0.0275 + 0.022 * k, 0.003, 32), "steel", T(fx + 0.053, fy2, fz) @ AX("X"))
    for k in range(4):
        P.put(bm_box(0.003, 0.180, 0.005, M=T(fx + 0.054, fy2, fz) @ R(45 * k, "X")), "steel")
    bolts_ring(P, T(fx + 0.050, fy2, fz) @ AX("X"), 0.110, 8, 0.013)
    P.put(bm_box(0.080, 0.120, 0.055, M=T(fx + 0.020, fy2, 0.072)), "steeldark")
    P.put(bm_lathe([(0, 0), (0.046, 0), (0.050, 0.006), (0.050, 0.066), (0, 0.066)], 32), "paint_grey2", T(fx - 0.050, fy2, fz) @ AX("-X"))
    # control box with a cable to the fan
    P.put(bm_box(0.060, 0.110, 0.140, M=T(0.250, 0.180, 0.620)), "paint_grey2")
    P.put(bm_box(0.030, 0.030, 0.030, M=T(0.212, 0.180, 0.620)), "steeldark")
    P.put(bm_cyl(0.012, 0.010, 18, M=T(0.284, 0.155, 0.650) @ AX("X")), "mark_green")
    P.put(bm_cyl(0.012, 0.010, 18, M=T(0.284, 0.205, 0.650) @ AX("X")), "mark_red")
    tube(P, [(0.250, 0.180, 0.555), (0.250, 0.180, 0.440), (0.262, fy2, 0.400), (0.262, fy2, fz + 0.046)], 0.007, "rubber", bend=0.03, segs=10, weld=False)
    hazard_edge(P, -0.48, 0.48, -0.4715, 0.024, 0.036)
    ob = finish(P)

    F = Part("FeWorkSpin_x0.6_Stoker")
    auger(F, -0.130, 0.095, sr - 0.004, 0.014, 0.056)
    F.put(bm_cyl(0.0135, 0.300, 18, M=T(0, 0.000, 0) @ AX("Y")), "steel")
    hex_nut(F, "bolt", T(0, 0.148, 0) @ AX("Y"), af=0.026, h=0.010, washer=False)
    F.build(origin=(0.313, sy, sz), rot=ALONG_X, parent=ob)
    G = Part("FeWorkSpin_x6_Blower")
    G.put(bm_cyl(0.010, 0.092, 16, M=T(0, -0.009, 0) @ AX("Y")), "steel")
    G.put(ring(0.112, 0.0, 0.003, 40), "iron", T(0, -0.034, 0) @ AX("Y"))
    G.put(ring(0.112, 0.076, 0.003, 40), "iron", T(0, 0.028, 0) @ AX("Y"))
    G.put(bm_lathe([(0, -0.034), (0.030, -0.034), (0.022, 0.010), (0.012, 0.024), (0, 0.026)], 24), "iron", AX("Y"))
    for k in range(18):
        G.put(bm_box(0.003, 0.064, 0.034, M=R(20 * k, "Y") @ T(0, -0.003, 0.094) @ R(24, "Y")), "steel")
    G.build(origin=(fx, fy2, fz), rot=ALONG_X, parent=ob)
    empty("FeFx_Fire_1", (cx, fy - 0.040, 0.560), parent=ob)
    empty("FeFx_Smoke_1", (-0.215, by1 + 0.052, 0.950), parent=ob)
    return ob


# =============================================================================================== steam turbine
def link_x(ob, n, C, pin, cross, crosshead, **kw):
    """link() for a crank whose axis is world X: same parts, geometry turned -90 degrees about Z (no object rotation)."""
    import energy_common as C0
    keep = Part.build
    Rz = Matrix.Rotation(radians(-90), 4, "Z")

    def turned(self, *a, **k):
        self.bm.transform(Rz)
        return keep(self, *a, **k)
    pl = Rz.inverted() @ (Vector(pin) - Vector(C))
    cl = Rz.inverted() @ (Vector(cross) - Vector(C))
    Part.build = turned
    try:
        C0.link(ob, n, pl, cl, crosshead, **kw)
    finally:
        Part.build = keep
    for name, at in (("FeCrankPin_%d", pin), ("FeCrosshead_%d", cross), ("FeConrod_%d", cross)):
        next(o for o in ob.children if o.name == name % n).location = Vector(at)


def build_steam_turbine():
    """Turbina a Vapor: a geared De Laval impulse turbine: the small wheel spins eight times faster than the output
    shaft and drives it through a pinion and a wide bull gear, seen through the guard of the gear case. Governor column,
    throttle and stop valve on the steam pipe (back), exhaust to the front, plunger oil pump worked by an eccentric.
    Contracts: FeSpin_PumpCrank (output shaft along X), FeSpin_x8_Rev_Rotor, link 1 (oil pump), FeSpin_x2_Governor,
    FeNeedle_Steam, FeFx_Steam_1 / 2."""
    materials()
    P = Part("feSteamTurbine_Base")
    paint, c, cd = "paint_green2", AXZ, 0.270
    zt = c + cd
    W.skid(P, -0.455, 0.455, -0.400, 0.400, h=0.080, cross=(0.0,), mat="frame")
    P.put(bm_box(0.860, 0.740, 0.012, M=T(0, 0, 0.084)), "tread")
    zd = 0.090

    def stand(x, w, d=0.060):
        M = T(x, 0, c) @ AX("X")
        P.put(bm_lathe([(SH_R + 0.012, -d / 2), (0.084, -d / 2), (0.088, -d / 2 + 0.004), (0.088, d / 2 - 0.004), (0.084, d / 2), (SH_R + 0.012, d / 2)], 40), paint, M)
        P.put(bm_lathe([(SH_R + 0.0015, -d / 2 - 0.004), (SH_R + 0.013, -d / 2 - 0.004), (SH_R + 0.013, d / 2 + 0.004), (SH_R + 0.0015, d / 2 + 0.004)], 36), "bronze", M)
        for sy in (-1, 1):
            P.put(bm_box(d * 0.86, 0.052, 0.034, M=T(x, sy * 0.094, c - 0.004)), paint)
            hex_nut(P, "bolt", T(x, sy * 0.102, c + 0.013), af=0.020, h=0.012, stud=0.009)
        P.put(bm_frustum(d * 0.42, w, d * 0.40, 0.080, zd, c - 0.066, cx=x), paint)
        P.put(bm_box(d + 0.030, 2 * w + 0.050, 0.016, M=T(x, 0, zd + 0.008)), paint)
        for sy in (-1, 1):
            hex_nut(P, "bolt", T(x, sy * (w + 0.012), zd + 0.016), af=0.018, h=0.010, washer=False)
        grease_nipple(P, T(x, 0, c + 0.086))
    stand(-0.395, 0.135)
    stand(0.395, 0.135)
    # gear case: two cheeks and a wrapper; the front upper quarter is open behind a guard of bars
    gx0, gx1, R1 = -0.240, -0.060, 0.268
    hood = [(-R1, zd + 0.02), (-R1, c + 0.080)] + arc(0, zt - 0.055, 0.205, 158, 22, 16) + [(R1, c + 0.080), (R1, zd + 0.02)]
    for x0, x1, xi in ((gx0, gx0 + 0.014, 0), (gx1 - 0.014, gx1, 1)):                                    # cheeks with the shaft bores
        bm = bmesh.new()
        m = 48 if hi() else 24
        # outline sampled by angle about the shaft, joined to the bore
        cs = Vector((0, c))
        rows = []
        for k in range(m):
            a = 2 * pi * k / m
            d = Vector((cos(a), sin(a)))
            t = 9.0
            for p, q in zip(hood, hood[1:] + hood[:1]):
                p, q = Vector(p) - cs, Vector(q) - cs
                e = q - p
                den = d.x * e.y - d.y * e.x
                if abs(den) > 1e-9:
                    tt, u = (p.x * e.y - p.y * e.x) / den, (p.x * d.y - p.y * d.x) / den
                    if tt > 0 and -1e-6 <= u <= 1 + 1e-6:
                        t = min(t, tt)
            rows.append([bm.verts.new((x, rr * d.x, c + rr * d.y)) for rr, x in ((SH_R + 0.004, x0), (t, x0), (t, x1), (SH_R + 0.004, x1))])
        for p, q in zip(rows, rows[1:] + rows[:1]):
            for j in range(4):
                bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        P.put(bm, paint)
        s = 1 if xi else -1
        xf = x1 if xi else x0
        Mx = T(xf, 0, c) @ AX("X" if s > 0 else "-X")
        P.put(bm_lathe([(SH_R + 0.0015, 0), (0.094, 0), (0.094, 0.010), (SH_R + 0.022, 0.014), (SH_R + 0.016, 0.022), (SH_R + 0.0015, 0.022)], 40), "iron", Mx)
        bolts_ring(P, Mx @ T(0, 0, 0.010), 0.082, 8, 0.014)
        My = T(xf, 0, zt) @ AX("X" if s > 0 else "-X")
        P.put(bm_lathe([(0.0205 if xi else 0.0, 0), (0.052, 0), (0.052, 0.012), (0.034, 0.018), (0.0205 if xi else 0.0, 0.018)], 32), "iron", My)
        bolts_ring(P, My @ T(0, 0, 0.012), 0.043, 6, 0.012)
    # wrapper: strips between the cheeks, except the guarded opening (front = -Y, from the shaft height to the top)
    for p, q in zip(hood, hood[1:]):
        p, q = Vector(p), Vector(q)
        mid = (p + q) / 2
        if mid.x < -0.02 and mid.y > c + 0.02:
            continue
        d = q - p
        P.put(bm_box(gx1 - gx0, d.length + 0.003, 0.012, M=T((gx0 + gx1) / 2, mid.x, mid.y) @ R(math.degrees(math.atan2(d.y, d.x)), "X") @ T(0, 0, -0.006)), paint)
    P.put(bm_box(gx1 - gx0 + 0.050, 2 * R1 + 0.050, 0.020, M=T((gx0 + gx1) / 2, 0, zd + 0.010)), paint)
    box(P, gx0 - 0.012, gx1 + 0.012, -R1 - 0.016, -R1 + 0.010, c + 0.002, c + 0.022, paint)
    for x in (gx0 + 0.02, (gx0 + gx1) / 2, gx1 - 0.02):
        hex_nut(P, "bolt", T(x, -R1 - 0.006, c + 0.022), af=0.014, h=0.008, washer=False)
    guard = [(-R1, c + 0.020), (-R1, c + 0.080)] + arc(0, zt - 0.055, 0.205, 158, 92, 8)
    for x in (gx0 + 0.007, -0.195, -0.150, -0.105, gx1 - 0.007):
        for p, q in zip(guard, guard[1:]):
            rod(P, (x, *p), (x, *q), 0.0035, "paint_yellow_guard", 6)
    for q in guard[1::3]:
        rod(P, (gx0, *q), (gx1, *q), 0.0035, "paint_yellow_guard", 6)
    # turbine casing: ribbed drum, end bearing with its foot
    tx0, tx1, tr = 0.085, 0.250, 0.186
    Mt = T(0, 0, zt) @ AX("X")
    P.put(bm_lathe([(0.026, tx0), (0.060, tx0), (0.066, tx0 + 0.012), (tr - 0.020, tx0 + 0.018), (tr - 0.004, tx0 + 0.026), (tr, tx0 + 0.036), (tr, 0.150), (tr + 0.018, 0.151),
                    (tr + 0.018, 0.181), (tr, 0.182), (tr, tx1 - 0.030), (tr - 0.012, tx1 - 0.016), (0.070, tx1 - 0.010), (0.060, tx1), (0.026, tx1)], 64), "paint_black", Mt)
    P.put(ring(tr + 0.0195, tr + 0.010, 0.003, 64), "copper", T(0.166, 0, zt) @ AX("X"))
    bolts_ring(P, T(0.181, 0, zt) @ AX("X"), tr + 0.008, 20, 0.013)
    for k in range(8):
        P.put(bm_box(0.026, 0.010, 0.100, M=T(tx1 - 0.014, 0, zt) @ R(45 * k + 22.5, "X") @ T(0, 0, 0.115)), "paint_black")
    P.put(bm_lathe([(0.0215, 0.248), (0.044, 0.248), (0.044, 0.300), (0.034, 0.306), (0.0215, 0.306)], 32), "bronze", Mt)
    for sy in (-1, 1):                                                                               # pedestals under the casing
        P.put(bm_box(0.060, 0.050, 0.500, M=T(0.166, sy * 0.176, 0.345)), paint)
        P.put(bm_box(0.100, 0.090, 0.016, M=T(0.166, sy * 0.176, zd + 0.008)), paint)
        P.put(bm_box(0.070, 0.070, 0.024, M=T(0.166, sy * 0.176, 0.600)), paint)
        for q in (-1, 1):
            hex_nut(P, "bolt", T(0.166 + q * 0.038, sy * 0.176, zd + 0.016), af=0.015, h=0.009, washer=False)
    nameplate(P, T(0.166, -0.2015, 0.450), w=0.050, h=0.034)
    # steam in at the back: stop valve, governor throttle, nozzle chest on the casing
    fluid_port(P, (0, 0.5, 0.5), (0, 1, 0), 0.060)
    tube(P, [(0, 0.445, 0.5), (0, 0.385, 0.5), (0, 0.385, 0.850), (0.120, 0.385, 0.850)], 0.042, "pipe", bend=0.060, segs=24)
    globe_valve(P, (0, 0.385, 0.655), (0, 0, 1), (-1, 0.12, 0), 0.034, wheel=0.055)
    P.put(bm_lathe([(0, -0.052), (0.056, -0.052), (0.056, -0.040), (0.050, -0.030), (0.062, 0), (0.050, 0.030), (0.056, 0.040), (0.056, 0.052), (0, 0.052)], 32), "iron", T(0.166, 0.385, 0.850) @ AX("X"))
    P.put(bm_lathe([(0, 0.040), (0.036, 0.040), (0.036, 0.056), (0.020, 0.062), (0.020, 0.090), (0, 0.092)], 28), "iron", T(0.166, 0.385, 0.850))
    P.put(bm_box(0.090, 0.150, 0.080, M=T(0.166, 0.265, 0.850)), "iron")
    P.put(bm_box(0.110, 0.018, 0.100, M=T(0.166, 0.330, 0.850)), "iron")
    P.put(bm_box(0.080, 0.150, 0.070, M=T(0.166, 0.150, 0.850)), "paint_black")
    # exhaust: hood below the casing, out to the front flange
    P.put(bm_lathe([(0, 0), (0.084, 0), (0.084, 0.014), (0.062, 0.018), (0.062, 0.060), (0, 0.060)], 36), "paint_black", T(0.166, -0.165, zt) @ AX("-Y"))
    bolts_ring(P, T(0.166, -0.180, zt) @ AX("-Y"), 0.074, 8, 0.013)
    tube(P, [(0.166, -0.200, zt), (0.166, -0.330, zt), (0.166, -0.330, 0.500), (0.0, -0.330, 0.500), (0.0, -0.460, 0.500)], PIPE_R, "pipe", bend=0.075, segs=28)
    fluid_port(P, (0, -0.5, 0.5), (0, -1, 0), 0.050)
    # governor column at the back, lever to the throttle
    vx, vy = -0.348, 0.255
    P.put(bm_lathe([(0, zd), (0.052, zd), (0.052, zd + 0.014), (0.030, zd + 0.024), (0.026, 0.520), (0.040, 0.532), (0.040, 0.556), (0.0125, 0.560), (0, 0.560)], 32), paint, T(vx, vy, 0))
    bolts_ring(P, T(vx, vy, zd + 0.014), 0.042, 4, 0.012)
    P.put(bm_box(0.060, 0.190, 0.044, M=T(-0.395, 0.170, 0.420)), paint)                                # closed bevel drive from the shaft end
    P.put(bm_box(0.076, 0.060, 0.090, M=T(-0.362, vy, 0.420)), paint)
    P.put(bm_box(0.060, 0.050, 0.070, M=T(-0.395, 0.098, 0.445)), paint)
    # gauge on the gear case, oil sight, lubricator pipes
    Mg = T(-0.330, -0.290, 0.640) @ AX("-Y")
    dial(P, Mg, 0.068)
    P.put(bm_cyl(0.012, 0.520, 14, M=T(-0.330, -0.262, 0.350)), "steeldark")
    P.put(bm_lathe([(0, zd), (0.036, zd), (0.036, zd + 0.010), (0.012, zd + 0.020), (0, zd + 0.020)], 24), "steeldark", T(-0.330, -0.262, 0))
    tube(P, [(-0.330, -0.262, 0.605), (-0.330, -0.262, 0.810), (-0.270, -0.150, 0.880), (0.120, -0.060, 0.955), (0.166, -0.010, 0.955)], 0.006, "copper", bend=0.03, segs=10, weld=False)
    P.put(bm_cyl(0.022, 0.014, 20, M=T(-0.170, -R1 - 0.004, 0.300) @ AX("-Y")), "brass")
    P.put(bm_cyl(0.015, 0.016, 20, M=T(-0.170, -R1 - 0.005, 0.300) @ AX("-Y")), "glass")
    # plunger oil pump under the eccentric, line to the gear case
    ex = -0.300
    P.put(bm_box(0.074, 0.080, 0.020, M=T(ex, 0, zd + 0.010)), "iron")
    P.put(bm_lathe([(0, zd + 0.01), (0.026, zd + 0.01), (0.026, 0.176), (0.0105, 0.176), (0.0105, 0.150), (0, 0.150)], 24), "bronze", T(ex, 0, 0))
    tube(P, [(ex, -0.020, 0.135), (ex, -0.095, 0.135), (ex, -0.095, 0.245), (gx0 + 0.006, -0.095, 0.245)], 0.0065, "copper", bend=0.022, segs=10)
    hazard_edge(P, -0.455, 0.455, -0.4015, 0.040, 0.034)
    ob = finish(P)

    C = Vector((0, 0, c))
    F = Part("FeSpin_PumpCrank")
    shaft(F, -0.47, 0.47)
    for s in (-1, 1):
        coupling(F, s, hub_len=0.018)
    gear(F, 96, 0.240, 0.110, -0.150, (0, 1), True, 0.0, (0.085, 0.120), 0.35, 6, mat="steel")
    e = 0.018
    F.put(bm_cyl(0.0700, 0.024, 44, M=T(0, ex, -e) @ AX("Y")), "steeldark")
    F.build(origin=tuple(C), rot=ALONG_X, parent=ob)
    pin = C + Vector((ex, 0, -e))
    LX = 0.215
    cross = Vector((ex, 0, pin.z - LX))

    def plunger(ch):
        ch.put(bm_box(0.020, 0.014, 0.024), "steel")
        ch.put(bm_cyl(0.005, 0.026, 12, M=AX("Y")), "steeldark")
        ch.put(bm_cyl(0.0095, 0.100, 16, M=T(0, 0, -0.058)), "steel")
    link_x(ob, 1, C, pin, cross, plunger, rod_w=0.014, y_w=0.012, big_r=0.084, pin_r=0.0715, big_w=0.018, small_r=0.007)
    G = Part("FeSpin_x8_Rev_Rotor")
    G.put(bm_lathe([(0, -0.232), (0.017, -0.232), (0.019, -0.228), (0.019, 0.372), (0.017, 0.376), (0, 0.376)], 24), "steel", AX("Y"))
    gear(G, 12, 0.030, 0.112, -0.150, (0, -1), False, 0.0, (0, 0), 0.5, 0, mat="steel")
    for y in (-0.004, 0.026):                                                                        # flexible coupling in the gap
        G.put(ring(0.052, 0.0, 0.022, 36), "steeldark", T(0, y, 0) @ AX("Y"))
    G.put(ring(0.046, 0.0, 0.010, 36), "rubber", T(0, 0.011, 0) @ AX("Y"))
    for k in range(6):
        hex_nut(G, "bolt", R(60 * k, "Y") @ T(0, -0.015, 0.037) @ AX("-Y"), af=0.012, h=0.007, washer=False)
    G.put(ring(0.070, 0.0, 0.012, 40), "steel", T(0, 0.326, 0) @ AX("Y"))                                # overspeed disc and cooling fan
    G.put(ring(0.030, 0.0, 0.040, 28), "steeldark", T(0, 0.346, 0) @ AX("Y"))
    for k in range(10):
        G.put(bm_box(0.004, 0.026, 0.040, M=R(36 * k, "Y") @ T(0, 0.345, 0.048)), "steeldark")
    G.build(origin=(0, 0, zt), rot=ALONG_X, parent=ob)
    gv = Part("FeSpin_x2_Governor")
    flyballs(gv, 0.260, 0.150, 0.066, 0.070, 2, 0.028, 0.0095, z0=0.0)
    to_local(gv, (0, 0, 0), UPRIGHT)
    gv.build(origin=(vx, vy, 0.561), rot=UPRIGHT, parent=ob)
    needle("FeNeedle_Steam", Mg @ T(0, 0, 0.0085), ob, r=0.068, red=True)
    empty("FeFx_Steam_1", (0.166, 0.385, 0.945), parent=ob)
    empty("FeFx_Steam_2", (0.270, 0, zt + 0.060), parent=ob)
    return ob


# =============================================================================================== condenser
def build_condenser():
    """Condensadora (2 x 2 cells): forced-draught air-cooled condenser: steam manifold (back, top) to the headers of two
    finned coils on the long sides, an axial fan in a cowl that pulls the air through them, sloping drains to a receiver
    with a level glass, water out at the front. Contracts (CondenserVisual.cs): FeFan_Condenser, FeLevelLiquid (scaled
    from its bottom), FeNeedle_Steam; WireOffset, FeFx_Steam_1, FeFx_Drip_1."""
    materials()
    P = Part("feCondenser_Base")
    paint = "paint_blue"
    W.skid(P, -0.97, 0.97, -0.460, 0.460, h=0.100, cross=(0.0,), mat="frame")
    P.put(bm_box(1.90, 0.88, 0.012, M=T(0, 0, 0.104)), "tread")
    zd = 0.110
    fx, x0, x1, hy = 0.335, -0.260, 0.930, 0.440
    for x in (x0, x1):
        for sy in (-1, 1):
            E.angle_post(P, x, sy * hy, 1 if x == x0 else -1, -sy, zd, 1.600, 0.050, 0.007, paint)
            hex_nut(P, "bolt", T(x + (0.030 if x == x0 else -0.030), sy * (hy - 0.030), zd), af=0.022, h=0.012)
            P.put(bm_box(0.090, 0.090, 0.010, M=T(x + (0.030 if x == x0 else -0.030), sy * (hy - 0.034), zd + 0.003)), paint)
    for sy in (-1, 1):
        for z in (0.640, 1.560):
            P.put(bm_box(x1 - x0, 0.007, 0.050, M=T((x0 + x1) / 2, sy * (hy - 0.0035), z)), paint)
            P.put(bm_box(x1 - x0, 0.040, 0.007, M=T((x0 + x1) / 2, sy * (hy - 0.020), z + 0.022)), paint)
        flat(P, (x0 + 0.02, sy * (hy - 0.010), 0.150), (x1 - 0.02, sy * (hy - 0.010), 0.620), 0.036, 0.006, (0, 1, 0), paint)
        flat(P, (x0 + 0.02, sy * (hy - 0.017), 0.620), (x1 - 0.02, sy * (hy - 0.017), 0.150), 0.036, 0.006, (0, 1, 0), paint)
        hex_nut(P, "bolt", T(fx, sy * (hy - 0.006), 0.385) @ AX("Y" if sy > 0 else "-Y"), af=0.026, h=0.012)
    for x in (x0 + 0.004, x1 - 0.004):                                                                 # end sheets of the plenum
        P.put(bm_box(0.006, 2 * hy - 0.02, 0.900, M=T(x, 0, 1.130)), paint)
        for z in (0.720, 1.130, 1.540):
            rivet_row(P, (x + (-0.003 if x < 0 else 0.003), -hy + 0.06, z), (x + (-0.003 if x < 0 else 0.003), hy - 0.06, z), 11, (-1 if x < 0 else 1, 0, 0), 0.006)
    # coils
    yc = 0.375
    for sy in (-1, 1):
        y = sy * yc
        for z, r in ((1.500, 0.048), (0.720, 0.040)):
            P.put(bm_lathe([(0, x0 - 0.012), (r, x0 - 0.012), (r, x1 - 0.030), (r * 0.7, x1 - 0.014), (0, x1 - 0.012)], 32), "steeldark", T(0, y, z) @ AX("X"))
        nt = 16
        for k in range(nt):
            x = x0 + 0.050 + (x1 - x0 - 0.110) * k / (nt - 1)
            for q in (-0.017, 0.017):
                P.put(bm_cyl(0.0095, 0.760, 10, M=T(x + q * 0.8, y + q, 1.110)), "copper")
        nf = 46 if hi() else 24
        for k in range(nf):
            P.put(bm_box(x1 - x0 - 0.040, 0.072, 0.0022 if hi() else 0.004, M=T((x0 + x1) / 2, y, 0.785 + 0.650 * k / (nf - 1))), "steel")
        for x in (x0 + 0.022, x1 - 0.022):
            P.put(bm_box(0.006, 0.080, 0.690, M=T(x, y, 1.110)), "steeldark")
    # deck with the fan cowl, grille, motor on a bridge below
    zk = 1.600
    plate_hole(P, x0 - 0.010, x1 + 0.010, -hy - 0.006, hy + 0.006, fx, 0, 0.402, zk - 0.012, zk, paint)
    Mf = T(fx, 0, 0)
    P.put(bm_lathe([(0.402, zk - 0.012), (0.402, zk + 0.200), (0.418, zk + 0.216), (0.428, zk + 0.214), (0.428, zk + 0.206), (0.414, zk + 0.196), (0.411, zk), (0.411, zk - 0.012)], 72), paint, Mf)
    P.put(bm_lathe([(0.408, zk - 0.001), (0.434, zk - 0.001), (0.434, zk + 0.008), (0.408, zk + 0.008)], 72), paint, Mf)
    bolts_ring(P, Mf @ T(0, 0, zk + 0.216), 0.421, 12, 0.012, small=True)
    for k in range(7):
        P.put(ring(0.050 + 0.058 * k, 0.0455 + 0.058 * k, 0.0045, 48), "steel", Mf @ T(0, 0, zk + 0.2235))
    for k in range(4):
        P.put(bm_box(0.846, 0.007, 0.007, M=Mf @ R(45 * k + 22.5, "Z") @ T(0, 0, zk + 0.2185)), "steel")
    P.put(disc(0.052, 0.008, 28), "paint_yellow", Mf @ T(0, 0, zk + 0.2275))
    for x in (fx - 0.090, fx + 0.090):
        P.put(bm_box(0.040, 0.660, 0.040, M=T(x, 0, 1.250)), "steeldark")
        for sy in (-1, 1):
            P.put(bm_box(0.060, 0.012, 0.360, M=T(x, sy * (hy - 0.115), 1.415)), "steeldark")
    P.put(bm_box(0.260, 0.240, 0.012, M=Mf @ T(0, 0, 1.276)), "steeldark")
    P.put(bm_lathe([(0, 1.282), (0.086, 1.282), (0.092, 1.290), (0.092, 1.500), (0.080, 1.516), (0.040, 1.524), (0, 1.524)], 40), "paint_grey2", Mf)
    for k in range(16):
        P.put(bm_box(0.010, 0.005, 0.190, M=Mf @ R(22.5 * k, "Z") @ T(0.095, 0, 1.396)), "paint_grey2")
    # steam in: flange at the back, manifold across the end, stop valve, vent
    px, pz = -0.500, 1.500
    fluid_port(P, (px, 0.5, pz), (0, 1, 0), 0.060)
    tube(P, [(px, 0.460, pz), (px, -yc, pz), (x0 - 0.010, -yc, pz)], 0.050, "pipe", bend=0.075, segs=26)
    tee(P, (px, yc, pz), 0.044, [(1, 0, 0)])
    seg(P, (px + 0.050, yc, pz), (x0 - 0.010, yc, pz), 0.040, "pipe", 24)
    globe_valve(P, (px, 0.120, pz), (0, 1, 0), (0, 0, 1), 0.040, wheel=0.075)
    for sy in (-1, 1):
        P.put(ring(0.074, 0.030, 0.018, 32), "steeldark", T(x0 - 0.018, sy * yc, pz) @ AX("X"))
        bolts_ring(P, T(x0 - 0.027, sy * yc, pz) @ AX("-X"), 0.062, 8, 0.012)
    # receiver, with dished ends on three legs
    rx, rr = -0.500, 0.230
    Mr = T(rx, 0, 0)
    P.put(bm_lathe([(0, 0.215), (rr * 0.55, 0.228), (rr * 0.9, 0.262), (rr, 0.300), (rr, 0.950), (rr * 0.9, 0.988), (rr * 0.55, 1.022), (0, 1.035)], 56), "paint_grey2", Mr)
    for z in (0.305, 0.945):
        P.put(ring(rr + 0.004, rr - 0.01, 0.012, 56), "steeldark", Mr @ T(0, 0, z))
    for a in (45, 135, 225, 315):
        Mk = Mr @ R(a, "Z") @ T(rr - 0.012, 0, 0)
        P.put(bm_box(0.012, 0.056, 0.300, M=Mk @ T(0.006, 0, 0.260)), "steeldark")
        P.put(bm_box(0.052, 0.010, 0.300, M=Mk @ T(0.026, 0, 0.260)), "steeldark")
        P.put(bm_box(0.090, 0.090, 0.012, M=Mk @ T(0.018, 0, zd + 0.005)), "steeldark")
        hex_nut(P, "bolt", Mk @ T(0.044, 0.026, zd + 0.011), af=0.018, h=0.010)
    # drains from the lower headers
    for sy in (-1, 1):
        tube(P, [(x0 - 0.008, sy * yc, 0.720), (-0.330, sy * yc, 0.712), (-0.390, sy * 0.150, 0.690)], 0.026, "pipe", bend=0.055, segs=20)
        P.put(ring(0.052, 0.020, 0.014, 28), "steeldark", T(x0 - 0.016, sy * yc, 0.720) @ AX("X"))
    # water out
    fluid_port(P, (px, -0.5, 0.5), (0, -1, 0), 0.280)
    P.put(ring(0.092, 0.050, 0.020, 36), "steeldark", T(px, -rr - 0.004, 0.500) @ AX("Y"))
    globe_valve(P, (px, -0.360, 0.5), (0, 1, 0), (0.0, 0, 1), 0.044, wheel=0.060)
    # level glass (what CondenserVisual scales) on the end face, readable from the side and the front
    lx, lz0, lz1 = rx - rr - 0.040, 0.360, 0.900
    for z in (lz0 - 0.018, lz1 + 0.018):
        P.put(bm_box(0.056, 0.062, 0.036, M=T(lx, 0, z)), "bronze")
        P.put(bm_cyl(0.014, 0.060, 14, M=T(lx + 0.040, 0, z) @ AX("X")), "bronze")
        P.put(bm_box(0.008, 0.034, 0.008, M=T(lx - 0.006, -0.046, z)), "paint_red")
    for sy in (-1, 1):
        P.put(bm_cyl(0.005, lz1 - lz0 + 0.020, 10, M=T(lx - 0.014, sy * 0.026, (lz0 + lz1) / 2)), "brass")
    P.put(bm_box(0.004, 0.044, lz1 - lz0 + 0.010, M=T(lx + 0.024, 0, (lz0 + lz1) / 2)), "dialface")
    for k in range(11 if hi() else 0):
        P.put(bm_box(0.002, 0.016 if k % 5 else 0.026, 0.003, M=T(lx + 0.0215, 0.012, lz0 + 0.02 + 0.05 * k)), "markblack")
    # pressure gauge, safety valve and vent on the receiver
    Mg = T(px + 0.130, -0.285, 0.850) @ AX("-Y")
    dial(P, Mg, 0.066)
    tube(P, [(px + 0.130, -0.170, 0.780), (px + 0.130, -0.258, 0.780), (px + 0.130, -0.258, 0.815)], 0.009, "copper", bend=0.020, segs=12, weld=False)
    P.put(bm_box(0.026, 0.110, 0.026, M=T(px + 0.130, -0.215, 0.850)), "bronze")
    nameplate(P, T(px - 0.010, -0.2325, 0.700), w=0.090, h=0.050)
    P.put(bm_lathe([(0, 0), (0.034, 0), (0.034, 0.014), (0, 0.014)], 24), "bronze", Mr @ T(0, 0, 1.030))
    pop_valve(P, rx, 0, 1.040, 1.5)
    # control panel and cable to the motor, insulators on the deck corner
    P.put(bm_box(0.300, 0.130, 0.400, M=T(0.700, -0.340, 0.330)), "paint_grey2")
    P.put(bm_box(0.270, 0.010, 0.370, M=T(0.700, -0.408, 0.330)), "paint_grey2")
    for z in (0.215, 0.445):
        P.put(bm_box(0.012, 0.016, 0.046, M=T(0.568, -0.413, z)), "steeldark")
    dial(P, T(0.650, -0.418, 0.430) @ AX("-Y"), 0.040, case="brass", n=13, red=11)
    pointer(P, T(0.650, -0.418, 0.430) @ AX("-Y"), 0.040, 15)
    P.put(bm_cyl(0.014, 0.012, 18, M=T(0.745, -0.418, 0.450) @ AX("Y")), "mark_green")
    P.put(bm_cyl(0.014, 0.012, 18, M=T(0.790, -0.418, 0.450) @ AX("Y")), "mark_red")
    P.put(bm_box(0.034, 0.030, 0.070, M=T(0.768, -0.426, 0.330)), "markblack")
    tube(P, [(0.780, -0.340, 0.525), (0.780, -0.340, 0.600), (0.780, 0.0, 0.640), (0.780, 0.0, 1.300), (fx + 0.080, 0, 1.300)], 0.010, "rubber", bend=0.04, segs=12, weld=False)
    P.put(bm_box(0.110, 0.100, 0.012, M=T(0.870, 0.385, zk + 0.004)), "slate")
    insulator(P, 0.870, 0.385, zk + 0.010, h=0.150, r=0.030)
    tube(P, [(0.870, 0.385, zk + 0.158), (0.905, 0.360, zk + 0.120), (0.905, 0.360, zk - 0.004)], 0.008, "rubber", bend=0.022, segs=10, weld=False)
    # steam trap with its drip, under the front header
    P.put(bm_lathe([(0, 0.560), (0.030, 0.560), (0.034, 0.566), (0.034, 0.618), (0.026, 0.626), (0.012, 0.632), (0.012, 0.690), (0, 0.690)], 24), "bronze", T(0.080, -yc, 0))
    tube(P, [(0.080, -yc, 0.565), (0.080, -yc, 0.500)], 0.008, "copper", segs=12, weld=False)
    P.put(bm_box(0.160, 0.110, 0.012, M=T(0.080, -yc, 0.118)), "steeldark")
    for s in (-1, 1):
        P.put(bm_box(0.160, 0.006, 0.030, M=T(0.080, -yc + s * 0.052, 0.130)), "steeldark")
        P.put(bm_box(0.006, 0.110, 0.030, M=T(0.080 + s * 0.077, -yc, 0.130)), "steeldark")
    hazard_edge(P, -0.97, 0.97, -0.4615, 0.050, 0.040)
    ob = finish(P)

    F = Part("FeFan_Condenser")
    F.put(bm_lathe([(0, 1.500 - 1.690), (0.018, 1.500 - 1.690), (0.018, 0.030), (0, 0.030)], 20), "steel")
    F.put(bm_lathe([(0, -0.052), (0.080, -0.052), (0.092, -0.040), (0.092, 0.024), (0.070, 0.050), (0.030, 0.062), (0, 0.064)], 40), "iron")
    bolts_ring(F, T(0, 0, 0.040), 0.062, 6, 0.014)
    for k in range(6):                                                                               # cast blades: broad, twisted
        bm = bmesh.new()
        m = 8 if hi() else 4
        rows = []
        for j in range(m + 1):
            u = j / m
            rad, half, pit = 0.080 + 0.306 * u, 0.060 + 0.034 * sin(pi * (0.25 + 0.6 * u)), radians(40 - 18 * u)
            row = []
            for v, th in ((-1, 0.0015), (-0.35, 0.006), (0.35, 0.006), (1, 0.0015)):
                row.append((v * half, th, 0.010 * (1 - v * v)))
            pts = [(q, h + t) for q, t, h in row] + [(q, h - t) for q, t, h in reversed(row)]
            rows.append([bm.verts.new((rad, q * cos(pit) - h * sin(pit), q * sin(pit) + h * cos(pit))) for q, h in pts])
        for p, q in zip(rows, rows[1:]):
            for j in range(8):
                bm.faces.new((p[j], p[(j + 1) % 8], q[(j + 1) % 8], q[j]))
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        F.put(bm, "paint_yellow", R(60 * k, "Z"))
    to_local(F, (0, 0, 0), UPRIGHT)
    F.build(origin=(fx, 0, 1.690), rot=UPRIGHT, parent=ob)
    needle("FeNeedle_Steam", Mg @ T(0, 0, 0.0085), ob, r=0.066, red=True)
    L = Part("FeLevelLiquid")
    L.put(bm_cyl(0.017, lz1 - lz0, 20, M=T(0, 0, (lz1 - lz0) / 2)), "fx_liquid")
    L.build(origin=(lx, 0, lz0), parent=ob, bevel=0)
    empty("WireOffset", (0.870, 0.385, zk + 0.190), parent=ob)
    empty("FeFx_Steam_1", (rx, 0, 1.160), parent=ob)
    empty("FeFx_Drip_1", (0.080, -yc, 0.495), parent=ob)
    return ob


# =============================================================================================== gas burner
def build_gas_burner():
    """Queimador a Gas: a cast burner head on a stand: refractory quarl with ring burner facing the machine in front, air
    shutter and mixer behind it, gas train (cock, regulator, gauge) from the back flange, and a chute with a small
    basket for solid fuel. Contracts: fx_glow (burner ports and quarl), FeFx_Fire_1, FeFx_Smoke_1."""
    materials()
    P = Part("feGasBurner_Base")
    paint, zc = "paint_oxide", 0.500
    base_plate(P, 0.400, 0.420, 0.030, "frame", 0.045)
    for sx in (-1, 1):                                                                                # two cast side frames with a tie
        for y in (-0.300, 0.060):
            P.put(bm_frustum(0.030, 0.045, 0.024, 0.032, 0.030, 0.330, cx=sx * 0.215, cy=y), paint)
            P.put(bm_box(0.090, 0.120, 0.014, M=T(sx * 0.215, y, 0.037)), paint)
            for q in (-1, 1):
                hex_nut(P, "bolt", T(sx * 0.215 + q * 0.0, y + q * 0.050, 0.044), af=0.016, h=0.009, washer=False)
        P.put(bm_box(0.044, 0.430, 0.040, M=T(sx * 0.215, -0.120, 0.330)), paint)
    rod(P, (-0.215, -0.120, 0.200), (0.215, -0.120, 0.200), 0.010, "steel", 12)
    for x in (-0.215, 0.215):
        P.put(bm_box(0.040, 0.360, 0.030, M=T(x, -0.120, 0.200)), paint)
    # drum of the furnace mouth, quarl, burner ring
    Mq = T(0, 0, zc) @ AX("-Y")                                                                      # local z = distance towards the front
    P.put(bm_lathe([(0, -0.060), (0.262, -0.060), (0.268, -0.054), (0.268, 0.420), (0.240, 0.420), (0.240, 0.205), (0, 0.205)], 64), "paint_black", Mq)
    P.put(bm_lathe([(0.262, 0.395), (0.300, 0.395), (0.302, 0.398), (0.302, 0.428), (0.300, 0.430), (0.235, 0.430), (0.235, 0.395)], 64), "iron", Mq)
    bolts_ring(P, Mq @ T(0, 0, 0.430), 0.284, 16, 0.018)
    P.put(bm_lathe([(0.244, 0.425), (0.232, 0.434), (0.206, 0.434), (0.196, 0.424), (0.140, 0.290), (0.140, 0.200), (0.244, 0.200)], 56), "quarl", Mq)
    P.put(bm_cyl(0.142, 0.010, 40, M=Mq @ T(0, 0, 0.215)), "soot")
    P.put(ring(0.118, 0.082, 0.034, 48), "iron", Mq @ T(0, 0, 0.236))
    P.put(bm_lathe([(0, 0.215), (0.044, 0.215), (0.044, 0.262), (0.030, 0.272), (0, 0.272)], 32), "iron", Mq)
    for k in range(4):
        P.put(bm_box(0.060, 0.016, 0.020, M=Mq @ R(45 + 90 * k, "Z") @ T(0.063, 0, 0.234)), "iron")
    for k in range(20):                                                                              # burner ports with their cones
        a = 2 * pi * k / 20
        P.put(bm_cyl(0.0085, 0.026, 8, r2=0.002, M=Mq @ T(0.100 * cos(a), 0.100 * sin(a), 0.264)), "fx_glow")
    for k in range(6):
        a = 2 * pi * k / 6
        P.put(bm_cyl(0.0065, 0.020, 8, r2=0.002, M=Mq @ T(0.020 * cos(a), 0.020 * sin(a), 0.280)), "fx_glow")
    P.put(ring(0.137, 0.130, 0.006, 48), "fx_glow", Mq @ T(0, 0, 0.222))
    P.put(bm_cyl(0.004, 0.110, 10, M=Mq @ T(-0.070, 0.128, 0.290)), "porcelain")                       # spark electrode
    for sx in (-1, 1):                                                                               # saddles
        P.put(bm_box(0.050, 0.300, 0.060, M=T(sx * 0.205, -0.140, 0.362)), paint)
    # stiffening bands, sight hole, nameplate
    for z in (0.020, 0.300):
        P.put(ring(0.274, 0.262, 0.028, 64), "steeldark", Mq @ T(0, 0, z))
    Ms = T(0, -0.160, zc) @ R(38, "Y") @ T(0, 0, 0.262)
    P.put(bm_lathe([(0, 0), (0.036, 0), (0.036, 0.034), (0.042, 0.036), (0.042, 0.048), (0.024, 0.050), (0.024, 0.044), (0, 0.044)], 32), "brass", Ms)
    P.put(bm_cyl(0.023, 0.004, 24, M=Ms @ T(0, 0, 0.046)), "fx_glow")
    # back: mixer bell with the rotating air shutter
    Mb = T(0, 0, zc) @ AX("Y")
    P.put(bm_lathe([(0, 0.055), (0.150, 0.055), (0.150, 0.070), (0.088, 0.078), (0.080, 0.120), (0.080, 0.215), (0.098, 0.220), (0.098, 0.236), (0, 0.236)], 48), "iron", Mb)
    bolts_ring(P, Mb @ T(0, 0, 0.070), 0.130, 8, 0.018)
    P.put(ring(0.087, 0.078, 0.070, 40), "bronze", Mb @ T(0, 0, 0.165))
    for k in range(8):
        P.put(bm_box(0.004, 0.026, 0.048, M=Mb @ R(45 * k, "Z") @ T(0.0865, 0, 0.165)), "soot")
    rod(P, Mb @ Vector((-0.085, 0.0, 0.165)), Mb @ Vector((-0.150, 0.0, 0.165)), 0.006, "steel", 10)
    ball(P, Mb @ Vector((-0.152, 0.0, 0.165)), 0.012, "markblack", 14)
    fluid_port(P, (0, 0.5, zc), (0, 1, 0), 0.280)
    P.put(bm_lathe([(0, -0.050), (0.072, -0.050), (0.072, -0.036), (0.062, -0.030), (0.074, 0), (0.062, 0.030), (0.072, 0.036), (0.072, 0.050), (0, 0.050)], 32), "bronze", Mb @ T(0, 0, 0.330))
    P.put(bm_cyl(0.016, 0.060, 16, M=T(0, 0.330, zc + 0.090)), "bronze")
    P.put(bm_box(0.170, 0.024, 0.010, M=T(0.055, 0.330, zc + 0.122)), "paint_red")
    hex_nut(P, "bolt", T(0, 0.330, zc + 0.127), af=0.020, h=0.010, washer=False)
    # regulator with its impulse line and gauge beside the train
    P.put(bm_lathe([(0, -0.030), (0.030, -0.030), (0.034, -0.012), (0.078, -0.006), (0.078, 0.006), (0.034, 0.014), (0.026, 0.060), (0.014, 0.068), (0, 0.070)], 36), "paint_grey2",
          T(-0.180, 0.330, zc))
    bolts_ring(P, T(-0.180, 0.330, zc + 0.006), 0.068, 8, 0.012)
    seg(P, (-0.060, 0.330, zc - 0.018), (-0.180, 0.330, zc - 0.018), 0.012, "brass", 14)
    tube(P, [(-0.180, 0.330, zc - 0.028), (-0.180, 0.330, 0.400), (-0.180, 0.180, 0.380), (-0.120, 0.075, 0.440)], 0.008, "copper", bend=0.03, segs=12)
    Mg = T(0.170, 0.330, zc + 0.030) @ AX("X")
    dial(P, Mg, 0.048)
    pointer(P, Mg, 0.048, -25)
    seg(P, (0.060, 0.330, zc + 0.010), (0.150, 0.330, zc + 0.030), 0.009, "brass", 12)
    # chute for coal on top of the drum
    cy = -0.080
    P.put(bm_box(0.180, 0.180, 0.050, M=T(0, cy, 0.768)), "iron")
    for s in (-1, 1):
        P.put(bm_box(0.007, 0.200, 0.130, M=T(s * 0.116, cy, 0.858) @ R(s * 14, "Y")), "paint_grey2")
        P.put(bm_box(0.236, 0.007, 0.130, M=T(0, cy + s * 0.100, 0.858)), "paint_grey2")
        P.put(bm_box(0.290, 0.014, 0.018, M=T(0, cy + s * 0.100, 0.925)), "steeldark")
        P.put(bm_box(0.014, 0.206, 0.018, M=T(s * 0.134, cy, 0.925)), "steeldark")
    P.put(bm_box(0.200, 0.190, 0.010, M=T(0, cy, 0.796)), "paint_grey2")
    coal_heap(P, -0.110, 0.110, cy - 0.095, cy + 0.095, 0.870, lumps=20, top=0.045)
    rod(P, (0.060, cy, 0.768), (0.190, cy, 0.768), 0.008, "steel", 10)                                   # slide gate handle
    P.put(bm_box(0.016, 0.070, 0.014, M=T(0.190, cy, 0.768)), "steeldark")
    # flue nipple
    P.put(bm_lathe([(0, 0.735), (0.060, 0.735), (0.060, 0.775), (0.046, 0.780), (0.046, 0.900), (0.054, 0.904), (0.054, 0.922), (0.040, 0.922), (0.040, 0.890), (0, 0.890)], 32), "stack",
          T(0, -0.290, 0))
    nameplate(P, T(0, -0.1355, 0.200), w=0.090, h=0.044)
    P.put(bm_box(0.100, 0.012, 0.054, M=T(0, -0.128, 0.200)), paint)
    hazard_edge(P, -0.400, 0.400, -0.4215, 0.015, 0.026)
    ob = finish(P)
    empty("FeFx_Fire_1", (0, -0.330, zc - 0.040), parent=ob)
    empty("FeFx_Smoke_1", (0, -0.290, 0.925), parent=ob)
    return ob


BUILDERS = {"feWaterWheel": build_water_wheel, "feWindmill": build_windmill, "feBus": build_bus, "feBoilerDrum": build_boiler_drum,
            "feBoilerFirebox": build_boiler_firebox, "feSteamTurbine": build_steam_turbine, "feCondenser": build_condenser,
            "feGasBurner": build_gas_burner}
B.BUILDERS.update(BUILDERS)

FL = 0.085                       # ring where a pipe flange face is probed
SPEC = {
    "feWaterWheel": dict(cells=(-1.5, 1.5, -.5, .5, 0, 3), names=["FeSpin_Wheel"], ports=[("shaft +Y", (0, .5, 1.5), (0, 1, 0), .06), ("shaft -Y", (0, -.5, 1.5), (0, -1, 0), .06)],
                         ok=[("Wheel", "static", lambda p: near_axis(0.075, 0, 1.5)(p) and abs(p.y) > 0.36)]),
    "feWindmill": dict(names=["FeSpin_Shaft", "FeSpin_WindSails"], free="Sails", ports=SHAFT_Y[:1],
                       ok=[("Shaft", "static", lambda p: near_axis(0.075)(p) and abs(p.y) > 0.33), ("Shaft", "WindSails", lambda p: p.y < -0.49 and near_axis(0.1)(p))]),
    "feBus": dict(names=["WireOffset"]),
    "feBoilerDrum": dict(names=["FeNeedle_Steam", "FeFx_Steam_1"], ports=[("+X", (.5, 0, .5), (1, 0, 0), FL), ("-X", (-.5, 0, .5), (-1, 0, 0), FL), ("+Y", (0, .5, .5), (0, 1, 0), FL),
                                                                       ("-Y", (0, -.5, .5), (0, -1, 0), FL), ("steam", (0, 0, 1), (0, 0, 1), FL)],
                         ok=[("FeedPump", "static", lambda p: near_axis(0.03, 0.27, 0.15)(p)), ("Surface", "static", None)]),
    "feBoilerFirebox": dict(names=["FeFx_Fire_1", "FeFx_Smoke_1"], ports=[("gas", (0, .5, .5), (0, 1, 0), FL)],
                            ok=[("Stoker", "static", lambda p: math.hypot(p.y + 0.2, p.z - 0.235) < 0.017 or p.x < 0.192), ("Blower", "static", lambda p: math.hypot(p.y - 0.215, p.z - 0.235) < 0.012)]),
    "feSteamTurbine": dict(names=["FeNeedle_Steam", "FeCrankPin_1", "FeCrosshead_1", "FeConrod_1"],
                           ports=[("+X", (.5, 0, .5), (1, 0, 0), .06), ("-X", (-.5, 0, .5), (-1, 0, 0), .06), ("steam", (0, .5, .5), (0, 1, 0), FL), ("exhaust", (0, -.5, .5), (0, -1, 0), FL)],
                           ok=[("PumpCrank", "Conrod_1", None), ("Crosshead_1", "Conrod_1", None), ("Crosshead_1", "static", lambda p: p.z < 0.18), ("PumpCrank", "Rotor", lambda p: abs(p.y) < 0.05),
                               ("PumpCrank", "static", lambda p: math.hypot(p.y, p.z - 0.5) < 0.062), ("Rotor", "static", lambda p: math.hypot(p.y, p.z - 0.77) < 0.0225),
                               ("Governor", "static", lambda p: p.z < 0.564)]),
    "feCondenser": dict(cells=(-1, 1, -.5, .5, 0, 2), names=["FeFan_Condenser", "FeLevelLiquid", "FeNeedle_Steam", "WireOffset", "FeFx_Steam_1", "FeFx_Drip_1"],
                        ports=[("steam", (-.5, .5, 1.5), (0, 1, 0), FL), ("water", (-.5, -.5, .5), (0, -1, 0), FL)],
                        ok=[("Fan", "static", lambda p: p.z < 1.53 and math.hypot(p.x - 0.335, p.y) < 0.03), ("LevelLiquid", "static", None)]),
    "feGasBurner": dict(names=["FeFx_Fire_1", "FeFx_Smoke_1"], ports=[("gas", (0, .5, .5), (0, 1, 0), FL)]),
}


if __name__ == "__main__":
    run(BUILDERS, "Art/feHD2/build_plant.py")
