"""Batch "Bancadas e oficinas", part 2: Charcoal Kiln, Loom and Tannery, Refinery, Laboratory, Kitchen and Distillery,
Electronics Bench and Robotics Workshop, rebuilt from code to the standard of the Steam Engine (README.md).

    blender -b --factory-startup --python Art/feHD2/build_shops2.py -- [block ...] [--out dir]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shop_common import *  # noqa: E402,F401,F403
from shop_common import B, W, E, C  # noqa: E402
from build_shops import about_x, about_y, about_z, socket, LINKS, WIDE2  # noqa: E402

WIDE3 = (-1.5, 1.5, -.5, .5, 0, 2)


def log_pile(P, x0, y0, y1, z, rows, r=0.045):
    """Split firewood stacked along Y."""
    for j, n in enumerate(rows):
        for i in range(n):
            k = i * 7 + j * 3
            rr = r * (0.88 + 0.03 * (k % 5))
            x, zz = x0 + r * (1 + j) + 2 * r * i, z + r * 0.93 + j * r * 1.52
            dy = 0.010 * ((k % 5) - 2)
            P.put(bm_cyl(rr, y1 - y0, 14, M=T(x, (y0 + y1) / 2 + dy, zz) @ R(31 * k, "Y") @ AX("Y")), "bark")
            for s in (-1, 1):
                wood(P, bm_cyl(rr * 0.88, 0.003, 14), T(x, (y1 if s > 0 else y0) + dy + s * 0.0008, zz) @ AX("Y"))


# =============================================================================================== charcoal kiln
def build_kiln():
    """Carvoeira: brick kiln with a plastered barrel vault, braced by buckstays and tie rods; arched iron door, air holes
    with sliding plates, loading hatch on top, flue with a damper into a square chimney; firewood and charcoal outside."""
    materials()
    P = Part("feM_Kiln_Base")
    x0, x1, yc, h, zs = -0.930, 0.520, 0.072, 0.360, 0.820
    box(P, -0.980, 0.980, yc - h - 0.195, yc + h + 0.040, 0, 0.055, "concrete")
    wall_ = [(yc - h, 0.054), (yc + h, 0.054), (yc + h, zs)] + arc(yc, zs, h, 0, 180, 20)[1:-1] + [(yc - h, zs)]
    plate_yz(P, wall_, x0, x1, "brick")
    vault = arc(yc, zs, h + 0.030, 2, 178, 24) + arc(yc, zs, h - 0.030, 178, 2, 24)
    plate_yz(P, vault, x0 + 0.105, x1 - 0.105, "refractory")
    for a, b in ((x0 - 0.012, x0 + 0.110), (x1 - 0.110, x1 + 0.012)):                    # brick arches at the ends
        plate_yz(P, arc(yc, zs, h + 0.048, 0, 180, 24) + arc(yc, zs, h - 0.040, 180, 0, 24), a, b, "firebrick")
    yf = yc - h
    box(P, x0 - 0.014, x1 + 0.014, yf - 0.014, yc + h + 0.014, zs - 0.075, zs + 0.002, "firebrick")
    # door: voussoirs, frame, arched leaf with straps and a bar latch
    dx, dw, dz = -0.300, 0.230, 0.420
    n = 11
    for k in range(n):
        a = 180 * (k + 0.5) / n
        P.put(bm_frustum(0.030, 0.020, 0.039, 0.020, dw + 0.012, dw + 0.092, M=T(dx, yf - 0.010, dz) @ R(90 - a, "Y")), "firebrick")
    for s in (-1, 1):
        for k in range(4):
            box(P, *sorted((dx + s * (dw + 0.012), dx + s * (dw + 0.092 - 0.020 * (k % 2)))), yf - 0.030, yf + 0.010, 0.056 + 0.091 * k, 0.143 + 0.091 * k, "firebrick")
    leaf = [(dx - dw, 0.070), (dx + dw, 0.070), (dx + dw, dz)] + [(x, z) for x, z in arc(dx, dz, dw, 0, 180, 20)[1:-1]] + [(dx - dw, dz)]
    plate_xz(P, leaf, yf - 0.018, yf + 0.006, "iron")
    rim = arc(dx, dz, dw, 0, 180, 20) + arc(dx, dz, dw - 0.026, 180, 0, 20)
    plate_xz(P, rim, yf - 0.026, yf - 0.017, "steeldark")
    for z in (0.190, 0.430):
        box(P, dx - dw - 0.050, dx + dw - 0.030, yf - 0.030, yf - 0.018, z - 0.022, z + 0.022, "steeldark")
        P.put(bm_cyl(0.014, 0.075, 16, M=T(dx - dw - 0.050, yf - 0.034, z)), "steel")
        for q in (-0.150, -0.050, 0.060, 0.150):
            nut(P, (dx + q, yf - 0.030, z), "-Y", af=0.020, h=0.008)
    for s in (-1, 1):
        box(P, *sorted((dx + s * (dw - 0.030), dx + s * (dw - 0.006))), yf - 0.025, yf - 0.017, 0.074, dz, "steeldark")
    box(P, dx + 0.060, dx + dw + 0.070, yf - 0.052, yf - 0.040, 0.300, 0.326, "steel")
    for q in (0.080, dw - 0.020, dw + 0.060):
        box(P, dx + q - 0.011, dx + q + 0.011, yf - 0.062, yf - 0.016, 0.286, 0.340, "steeldark")
    ball(P, (dx + 0.050, yf - 0.046, 0.313), 0.018, "steel")
    P.put(bm_lathe([(0, 0), (0.034, 0), (0.034, 0.010), (0.020, 0.014), (0, 0.014)], 28), "steeldark", T(dx, yf - 0.018, 0.560) @ AX("-Y"))        # peep hole cover
    # air holes along the foot, two open
    for k, x in enumerate((-0.800, -0.660, 0.040, 0.180, 0.320, 0.450)):
        box(P, x - 0.032, x + 0.032, yf - 0.003, yf + 0.004, 0.085, 0.150, "soot")
        box(P, x - 0.046, x + 0.046, yf - 0.012, yf - 0.002, 0.150, 0.166, "steeldark")
        o = 0.030 if k in (1, 3) else 0.0
        box(P, x - 0.038 + o, x + 0.038 + o, yf - 0.009, yf - 0.0025, 0.078, 0.151, "steeldark")
        P.put(bm_cyl(0.007, 0.022, 12, M=T(x + o, yf - 0.018, 0.112) @ AX("Y")), "steel")
    # buckstays with tie rods over the vault and through the foot
    for x in (x0 + 0.055, -0.640, 0.030, 0.270, x1 - 0.055):
        for s in (-1, 1):
            y = yc + s * (h + 0.014)
            if s < 0 and x == -0.640:
                continue
            a, b = sorted((y, y + s * 0.034))
            box(P, x - 0.028, x + 0.028, a, b, 0.055, 1.270 if x in (x0 + 0.055, x1 - 0.055) else 0.880, "paint_black")
            nut(P, (x, y + s * 0.034, 0.200), "Y" if s > 0 else "-Y", af=0.028, h=0.016)
        if x in (x0 + 0.055, x1 - 0.055):
            rod(P, (x, yc - h - 0.060, 1.245), (x, yc + h + 0.060, 1.245), 0.011, "steel", 14)
            for s in (-1, 1):
                nut(P, (x, yc + s * (h + 0.048), 1.245), "Y" if s > 0 else "-Y", af=0.028, h=0.016)
    for s in (-1, 1):
        y = yc + s * (h + 0.022)
        box(P, x0, x1, y - 0.010, y + 0.010, 0.660, 0.705, "paint_black")
    # hatch on the crown
    zt = zs + h + 0.030
    P.put(bm_lathe([(0, zt - 0.040), (0.125, zt - 0.040), (0.125, zt + 0.020), (0, zt + 0.020)], 40), "steeldark", T(-0.200, yc, 0))
    P.put(bm_lathe([(0, zt + 0.020), (0.142, zt + 0.020), (0.142, zt + 0.032), (0.090, zt + 0.046), (0, zt + 0.050)], 40), "iron", T(-0.200, yc, 0))
    tube(P, [(-0.245, yc, zt + 0.044), (-0.245, yc, zt + 0.090), (-0.155, yc, zt + 0.090), (-0.155, yc, zt + 0.044)], 0.008, "steel", bend=0.018, segs=10, weld=False)
    # flue and chimney
    cx, cy, cw = 0.770, 0.170, 0.150
    box(P, x1 - 0.010, cx, cy - 0.100, cy + 0.100, 0.054, 0.420, "brick")
    box(P, x1 - 0.010, cx, cy - 0.112, cy + 0.112, 0.418, 0.450, "firebrick")
    box(P, cx - cw - 0.030, cx + cw + 0.030, cy - cw - 0.030, cy + cw + 0.030, 0.054, 0.200, "firebrick")
    P.put(bm_frustum(cw, cw, cw * 0.86, cw * 0.86, 0.199, 1.640, cx=cx, cy=cy), "brick")
    for z, q in ((1.638, 0.150), (1.675, 0.168), (1.712, 0.150)):
        box(P, cx - q, cx + q, cy - q, cy + q, z, z + 0.0385, "firebrick")
    P.put(bm_lathe([(0.078, 1.748), (0.092, 1.748), (0.084, 1.900), (0.072, 1.900)], 32), "stack", T(cx, cy, 0))
    P.put(bm_lathe([(0, 1.975), (0.130, 1.930), (0.130, 1.938), (0, 1.984)], 32), "stack", T(cx, cy, 0))
    for k in range(3):
        q = R(120 * k + 30, "Z")
        rod(P, T(cx, cy, 0) @ q @ Vector((0.080, 0, 1.860)), T(cx, cy, 0) @ q @ Vector((0.095, 0, 1.944)), 0.006, "steeldark")
    for z in (0.560, 1.050, 1.500):                                                    # corner straps
        q = cw - 0.021 * (z - 0.2) / 1.44 + 0.006
        box(P, cx - q, cx + q, cy - q, cy + q, z, z + 0.030, "paint_black")
    dz_ = 0.780                                                                       # damper slide with chain wheel
    box(P, cx - 0.130, cx + 0.130, cy - 0.205, cy - 0.132, dz_, dz_ + 0.012, "steeldark")
    box(P, cx - 0.150, cx + 0.150, cy - 0.158, cy - 0.128, dz_ - 0.016, dz_ + 0.028, "iron")
    rod(P, (cx - 0.050, cy - 0.212, dz_ + 0.006), (cx + 0.050, cy - 0.212, dz_ + 0.006), 0.009, "steel")
    # wood, charcoal, rake
    log_pile(P, 0.560, -0.450, -0.090, 0.054, (4, 3, 2))
    P.put(bm_lathe([(0, 0.120), (0.040, 0.112), (0.110, 0.060), (0.170, 0.020), (0.200, 0), (0, 0)], 18), "soot", T(0.260, -0.375, 0.0545) @ S(1.25, 0.46, 1))
    for k in range(26):
        a, q = 2.4 * k, 0.045 + 0.0062 * k
        s = 0.022 + 0.006 * (k % 3)
        px, py = 0.260 + 1.20 * q * cos(a), -0.375 + 0.42 * q * sin(a)
        zz = 0.055 + max(0.010, 0.112 - 0.62 * q)
        P.put(bm_box(s * 1.6, s, s * 0.9, M=T(px, py, zz) @ R(53 * k, "Z") @ R(23 * k, "X")), "coal")
    rod(P, (-0.905, -0.450, 0.070), (-0.840, -0.318, 0.930), 0.011, "steel", 12)
    box(P, -0.985, -0.825, -0.468, -0.436, 0.0545, 0.092, "iron")
    nameplate(P, T(0.150, yf - 0.0005, 0.560) @ R(180, "Z"), 0.13, 0.070)
    return finish(P)


# =============================================================================================== loom
def build_loom():
    """Tear e Curtume: power loom. Bevel box on the socket shaft, crankshaft across the frame; two cranks and rods swing the
    sley with the reed (FeRock_1), warp from the beam at the back through the healds, cloth over the breast beam to its
    roll; a laced hide dries on the frame above."""
    materials()
    P = Part("feM_Loom_Base")
    paint, xe = "paint_green2", 0.870
    yk, zk = 0.300, AXZ                                                               # crankshaft
    zw = 0.965                                                                        # warp line
    for s in (-1, 1):
        a, b = sorted((s * (xe - 0.018), s * (xe + 0.018)))
        for pts in ([(-0.440, 0), (-0.330, 0), (-0.300, 0.200), (-0.300, 0.900), (-0.320, 1.000), (-0.420, 1.000), (-0.400, 0.880), (-0.385, 0.200)],
                    [(0.330, 0), (0.450, 0), (0.440, 0.200), (0.455, 1.020), (0.340, 1.020), (0.340, 0.200)]):
            plate_yz(P, pts, a, b, paint)
        for z0, z1 in ((0.120, 0.200), (0.460, 0.540), (0.830, 0.900)):
            box(P, a, b, -0.340, 0.360, z0, z1, paint)
        flat(P, (s * xe, -0.310, 0.200), (s * xe, 0.080, 0.480), 0.036, 0.028, (1, 0, 0), paint)
        for y in (-0.385, 0.390):
            box(P, s * xe - 0.050, s * xe + 0.050, y - 0.060, y + 0.060, 0, 0.022, paint)
            nut(P, (s * (xe + 0.034), y, 0.022), af=0.022, h=0.013)
            nut(P, (s * (xe - 0.034), y, 0.022), af=0.022, h=0.013)
        G = alongX(P, 1, s * xe, 0, 0)
        for q in (-1, 1):                                                             # crankshaft bearings
            Mb = alongX(P, q, s * xe, yk, 0)
            bearing_cap(Mb, 0.018, 1, zc=zk, r=0.030, ro=0.062, t=0.022, mat=paint, nipple=False)
        # arch
        box(P, a, b, 0.170, 0.230, 0.895, 1.880, paint)
        flat(P, (s * xe, -0.250, 0.890), (s * xe, 0.170, 1.420), 0.040, 0.026, (1, 0, 0), paint)
        flat(P, (s * xe, 0.390, 1.010), (s * xe, 0.215, 1.420), 0.036, 0.026, (1, 0, 0), paint)
    for y, z in ((-0.370, 0.160), (0.390, 0.160)):                                    # cross rails
        box(P, -xe, xe, y - 0.018, y + 0.018, z - 0.035, z + 0.035, paint)
    for z in (1.800, 1.880):
        box(P, -xe - 0.018, xe + 0.018, 0.160, 0.240, z - 0.030, z, paint)
    # warp path: back rest, healds in two frames, breast beam
    P.put(bm_cyl(0.028, 2 * xe, 24, M=T(0, 0.400, zw - 0.026) @ AX("X")), "steel")
    P.put(bm_cyl(0.034, 2 * xe, 24, M=T(0, -0.365, zw - 0.036) @ AX("X")), "steel")
    hw, sh = 0.600, 0.040
    fy = (0.165, 0.225)

    def sheet(a, b, mat, w=hw, t=0.0016):
        a, b = Vector((0, *a)), Vector((0, *b))
        d = (b - a).normalized()
        n_ = Vector((0, -d.z, d.y)) * t
        P.put(loft([a + Vector((-w, 0, 0)), a + Vector((w, 0, 0)), a + Vector((w, 0, 0)) + n_, a + Vector((-w, 0, 0)) + n_],
                   [b + Vector((-w, 0, 0)), b + Vector((w, 0, 0)), b + Vector((w, 0, 0)) + n_, b + Vector((-w, 0, 0)) + n_]), mat)
        if hi():                                                                      # single threads, baked onto the sheet
            m = 60
            for k in range(m + 1):
                x = -w + 2 * w * k / m
                rod(P, a + Vector((x, 0, 0)) + n_ * 0.6, b + Vector((x, 0, 0)) + n_ * 0.6, 0.0019, mat, 6)
    for i, s in enumerate((1, -1)):                                                   # open shed
        y, z = fy[i], zw + s * sh
        sheet((0.400, zw + 0.001 * s), (y, z), "cloth")
        sheet((y, z), (-0.105, zw + 0.0005 * s), "cloth")
        wood(P, bm_box(2 * hw + 0.110, 0.022, 0.040), T(0, y, z + 0.270), axis="X")
        wood(P, bm_box(2 * hw + 0.110, 0.022, 0.040), T(0, y, z - 0.190), axis="X")
        for q in (-1, 1):
            wood(P, bm_box(0.034, 0.022, 0.440), T(q * (hw + 0.036), y, z + 0.040))
            rod(P, (q * 0.420, y, z + 0.288), (q * 0.420, y, 1.700), 0.005, "steel")            # hanger, strap and roller
            box(P, q * 0.420 - 0.016, q * 0.420 + 0.016, y - 0.003, y + 0.003, 1.690, 1.800, "leather")
        m = 34 if hi() else 17
        for k in range(m):
            x = -hw + 0.018 + (2 * hw - 0.036) * k / (m - 1)
            P.put(bm_cyl(0.0014 if hi() else 0.0022, 0.424, 6 if hi() else 4, M=T(x, y, z + 0.040)), "steel")
    sheet((0.4640, 0.760), (0.4275, zw - 0.022), "cloth", hw - 0.010)
    sheet((-0.105, zw), (-0.365, zw - 0.0015), "clothblue", hw - 0.010, 0.0024)
    sheet((-0.3995, zw - 0.036), (-0.3795, 0.640), "clothblue", hw - 0.012, 0.0022)
    P.put(bm_prism(arc(-0.365, zw - 0.036, 0.0362, 90, 180, 10) + arc(-0.365, zw - 0.036, 0.0335, 180, 90, 10), -hw + 0.011, hw - 0.011, M=YZ(0)), "clothblue")
    for x in (-0.42, -0.36, 0.30):
        box(P, x - 0.012, x + 0.012, -0.360, -0.110, zw + 0.0005, zw + 0.0036, "cloth")
    # bevel box and its foot, rocker shaft of the sley
    bevel_box(P, 0.500, yk, zk, 0.090, paint)
    P.put(bm_lathe([(0.031, 0), (0.062, 0), (0.062, 0.022), (0.031, 0.030)], 28), paint, T(0.590 - 0.002, yk, zk) @ AX("X"))
    P.put(bm_frustum(0.100, 0.090, 0.080, 0.075, 0.0, 0.412, cx=0.500, cy=yk), paint)
    box(P, 0.380, 0.620, 0.195, 0.405, 0, 0.018, paint)
    for x in (0.396, 0.604):
        for y in (0.215, 0.385):
            nut(P, (x, y, 0.018))
    for s in (-1, 1):
        box(P, *sorted((s * 0.800, s * (xe - 0.017))), -0.060, 0.000, 0.090, 0.150, paint)
        rod(P, (s * 0.690, -0.030, 0.120), (s * 0.830, -0.030, 0.120), 0.016, "steel", 18)
    # guard over the cranks' belt side: hand wheel end cap; brake lever, take-up ratchet and pawl
    rod(P, (-0.830, -0.300, 0.880), (-0.830, -0.420, 1.140), 0.009, "steel", 14)
    ball(P, (-0.830, -0.424, 1.150), 0.020, "paint_red")
    box(P, -0.852, -0.812, -0.330, -0.290, 0.840, 0.905, "steeldark")
    # hide laced in its frame at the back, over the warp
    y, z0, z1, w = 0.262, 1.250, 1.760, 0.640
    for z in (z0, z1):
        wood(P, bm_box(2 * w + 0.500, 0.040, 0.044), T(0, y, z), axis="X")
    for s in (-1, 1):
        wood(P, bm_box(0.044, 0.038, z1 - z0 + 0.130), T(s * w, y + 0.002, (z0 + z1) / 2))
    hide = [(-0.500, 1.340), (-0.420, 1.400), (-0.250, 1.330), (-0.060, 1.345), (0.100, 1.325), (0.300, 1.340), (0.430, 1.390), (0.520, 1.330), (0.560, 1.380), (0.480, 1.460),
            (0.500, 1.560), (0.570, 1.650), (0.520, 1.690), (0.400, 1.640), (0.200, 1.680), (0.060, 1.670), (0.030, 1.710), (-0.050, 1.710), (-0.080, 1.670), (-0.260, 1.680),
            (-0.430, 1.630), (-0.540, 1.690), (-0.585, 1.640), (-0.500, 1.550), (-0.490, 1.450), (-0.570, 1.380)]
    plate_xz(P, hide, y - 0.004, y + 0.004, "leather")
    for k, (x, z) in enumerate(hide):
        if k % 2 and k not in (17, 19):
            continue
        cand = [Vector((x, 0, z1 - 0.018)), Vector((x, 0, z0 + 0.018)), Vector((w - 0.018, 0, z)), Vector((-w + 0.018, 0, z))]
        q = min(cand, key=lambda c: (c - Vector((x, 0, z))).length)
        p = Vector((x, 0, z))
        rod(P, (p.x + 0.02 * (0 - p.x), y, p.z + 0.02 * (1.5 - p.z)), (q.x, y, q.z), 0.0030, "cloth", 6)
    # yarn cones in a crate below, shuttle on the breast shelf
    crate(P, -0.560, -0.060, -0.340, -0.090, 0.0005, 0.200)
    for k in range(6):
        P.put(bm_lathe([(0, 0), (0.050, 0), (0.056, 0.030), (0.030, 0.150), (0.014, 0.156), (0.012, 0.176), (0, 0.176)], 22), ("cloth", "clothblue", "leather")[k % 3],
              T(-0.485 + 0.078 * k * 1.0, -0.215 + 0.045 * (-1) ** k, 0.0140))
    nameplate(P, T(-0.200, -0.3885, 0.160) @ R(180, "Z"), 0.13, 0.050)
    ob = finish(P)
    # crankshaft
    xs, e, rd = 0.740, 0.024, 0.052
    F = Part("FeSpin_CrankShaft")
    F.put(bm_lathe([(0, -0.960), (0.028, -0.960), (0.030, -0.957), (0.030, 0.927), (0.028, 0.930), (0, 0.930)], 30), "steel", AX("X"))
    for s in (-1, 1):
        F.put(bm_cyl(rd, 0.030, 40, M=T(s * xs, -e, 0) @ AX("X")), "steel")
        for q in (-1, 1):
            F.put(bm_cyl(rd + 0.008, 0.005, 40, M=T(s * xs + q * 0.0185, -e, 0) @ AX("X")), "steeldark")
    handwheel(F, T(-0.948, 0, 0) @ AX("-X"), 0.120, "iron")
    spin(None, F, (0, yk, zk), ALONG_X, ob)
    # sley
    piv, pin, end = Vector((0, -0.030, 0.120)), Vector((0, yk - e, zk)), Vector((0, 0.000, zk))

    def sley(G):
        for s in (-1, 1):
            x = s * xs
            G.put(ring(0.034, 0.017, 0.044, 28), "iron", T(x, 0, 0) @ AX("X"))
            G.put(loft(rect(x, 0, 0.010, 0.030, 0.026), rect(x, -0.010, 0.010, 0.040, 0.720)), "iron")
            q = end - piv
            G.put(ring(0.024, 0.0, 0.026, 24), "iron", T(x, q.y, q.z) @ AX("X"))
            G.put(bm_cyl(0.011, 0.070, 16, M=T(x, q.y, q.z) @ AX("X")), "steel")
        wood(G, bm_box(1.620, 0.110, 0.060), T(0, -0.010, 0.775), axis="X")             # race board
        wood(G, bm_box(1.560, 0.034, 0.036), T(0, 0.028, 0.978), axis="X")             # hand rail over the reed
        G.put(bm_box(1.560, 0.010, 0.014, M=T(0, 0.028, 0.811)), "steel")
        for s in (-1, 1):
            G.put(bm_box(0.020, 0.014, 0.160, M=T(s * 0.640, 0.028, 0.885)), "steel")
            G.put(bm_box(0.022, 0.030, 0.170, M=T(s * 0.770, 0.028, 0.885)), "steeldark")
            for y in (-0.060, 0.012):                                                  # shuttle boxes
                G.put(bm_box(0.130, 0.008, 0.044, M=T(s * 0.725, y, 0.825)), "steel")
            G.put(bm_box(0.012, 0.076, 0.050, M=T(s * 0.796, -0.024, 0.828)), "leather")
        m = 90 if hi() else 24
        for k in range(m):
            x = -0.625 + 1.250 * k / (m - 1)
            G.put(bm_box(0.0014 if hi() else 0.004, 0.007, 0.150, M=T(x, 0.028, 0.888)), "steel")
        G.put(bm_prism(hull([(-0.075, 0, 0.003), (0, 0, 0.015), (0.075, 0, 0.003)]), 0.806, 0.832, M=T(0.715, -0.026, 0)), "leather")          # shuttle in its box
        G.put(bm_cyl(0.010, 0.060, 12, M=T(0.715, -0.026, 0.832) @ AX("X")), "cloth")

    def rods(G, d):
        M = look(d)
        for s in (-1, 1):
            x = s * xs
            G.put(ring(rd + 0.020, rd + 0.001, 0.026, 40), "iron", T(x, 0, 0) @ AX("X"))
            G.put(loft([(x + a_, b_, rd + 0.016) for a_, b_ in ((-0.008, -0.016), (0.008, -0.016), (0.008, 0.016), (-0.008, 0.016))],
                       [(x + a_, b_, d.length - 0.034) for a_, b_ in ((-0.008, -0.011), (0.008, -0.011), (0.008, 0.011), (-0.008, 0.011))]), "iron", T(x, 0, 0) @ M @ T(-x, 0, 0))
            for q in (-1, 1):                                                          # fork round the sword
                flat(G, Vector((x + q * 0.022, 0, 0)) + d * (1 - 0.045 / d.length), Vector((x + q * 0.022, 0, 0)) + d * (1 + 0.012 / d.length), 0.026, 0.008, (1, 0, 0), "iron")
            G.put(bm_box(0.052, 0.012, 0.026, M=T(x, 0, 0) @ M @ T(0, 0, d.length - 0.040)), "iron")
    rock(ob, 1, piv, pin, end, sley, rods)
    # warp beam and cloth roll
    for name, y, z, r, mat in (("FeSpin_x0.05_WarpBeam", 0.375, 0.760, 0.090, "cloth"), ("FeSpin_x0.0501_ClothRoll", -0.300, 0.640, 0.078, "clothblue")):
        F = Part(name)
        F.put(bm_lathe([(0, -0.915), (0.018, -0.915), (0.018, 0.915), (0, 0.915)], 20), "steel", AX("X"))
        F.put(bm_cyl(r, 2 * hw - 0.020, 48, M=AX("X")), mat)
        for s in (-1, 1):
            F.put(ring(r + 0.030, 0.017, 0.010, 48), "iron", T(s * (hw + 0.004), 0, 0) @ AX("X"))
            for k in range(5):
                F.put(bm_cyl(0.017, 0.0015, 16, M=T(s * (hw + 0.0095), 0, 0) @ R(72 * k, "X") @ T(0, 0, r * 0.70) @ AX("X")), "soot")
        F.put(bm_ring_outline(B.ratchet_outline(24, 0.062, 0.008), 0.017, -0.007, 0.007), "steeldark", T(-0.904, 0, 0) @ AX("X"))
        spin(None, F, (0, y, z), ALONG_X, ob)
    drive(ob, 0.5, 0.350)
    return ob


# =============================================================================================== refinery
def build_refinery():
    """Refinaria: the socket shaft drives a plunger pump (crank, rod, crosshead) that feeds the fired heater; from there to
    the column, overhead vapour through the condenser to the receiver drum, products to the barrels."""
    materials()
    P = Part("feM_Refinery_Base")
    W.skid(P, -1.490, 1.490, -0.470, 0.470, h=0.080, cross=(0.0,), mat="frame")
    box(P, -1.420, 1.420, -0.400, 0.400, 0.070, 0.0815, "tread")
    zb = 0.081
    # column with skirt, shell courses, manway, ladder
    cx, cy, r = -1.120, 0.080, 0.190
    P.put(bm_lathe([(0, zb), (0.255, zb), (0.255, zb + 0.016), (r + 0.024, zb + 0.020), (r, zb + 0.300), (0, zb + 0.300)], 48), "steeldark", T(cx, cy, 0))
    bolts_ring(P, T(cx, cy, zb + 0.016), 0.236, 10, 0.020)
    P.put(bm_lathe([(0, 0.360), (r, 0.380), (r, 1.760), (r * 0.90, 1.815), (r * 0.55, 1.850), (0, 1.862)], 48), "paint_grey2", T(cx, cy, 0))
    for z in (0.640, 1.060, 1.480):
        P.put(bm_lathe([(r - 0.002, z - 0.020), (r + 0.032, z - 0.020), (r + 0.032, z + 0.020), (r - 0.002, z + 0.020)], 48), "steeldark", T(cx, cy, 0))
        if hi():
            for k in range(20):
                q = T(cx, cy, z) @ R(18 * k, "Z") @ T(r + 0.021, 0, 0)
                for s in (-1, 1):
                    flat_nut(P, "bolt", q @ T(0, 0, s * 0.020) @ (B.I4 if s > 0 else R(180, "X")), af=0.014)
    P.put(bm_lathe([(0, 0), (0.085, 0), (0.085, 0.040), (0.105, 0.042), (0.105, 0.064), (0.040, 0.074), (0, 0.074)], 36), "steeldark", T(cx, cy - r + 0.012, 0.860) @ AX("-Y"))
    bolts_ring(P, T(cx, cy - r - 0.052, 0.860) @ AX("-Y"), 0.092, 10, 0.013)
    for s in (-1, 1):                                                                 # ladder on the left
        rod(P, (cx - r - 0.075, cy - 0.060 + s * 0.095, zb), (cx - r - 0.075, cy - 0.060 + s * 0.095, 1.800), 0.010, "paint_yellow", 12)
    for k in range(8):
        rod(P, (cx - r - 0.075, cy - 0.155, 0.280 + 0.200 * k), (cx - r - 0.075, cy + 0.035, 0.280 + 0.200 * k), 0.008, "paint_yellow", 10)
    for z in (0.720, 1.560):
        for s in (-1, 1):
            rod(P, (cx - r - 0.075, cy - 0.060 + s * 0.095, z), (cx - 0.100, cy - 0.060 + s * 0.095, z), 0.008, "steeldark")
    # pump: bed, bearings, cylinder, valve chest, air vessel
    yp, xc = -0.100, -0.470
    box(P, -0.720, 0.170, -0.215, 0.030, zb - 0.002, 0.120, "paint_green2")
    for y in (0.300, 0.075, -0.255):
        bearing_stand(P, 0, y, AXZ, zb, 0.090, 0.055, 0.050, "paint_green2")
    P.put(bm_frustum(0.090, 0.075, 0.070, 0.060, 0.119, 0.415, cx=xc - 0.070, cy=yp), "paint_green2")
    P.put(bm_cyl(0.074, 0.230, 36, M=T(xc - 0.085, yp, AXZ) @ AX("X")), "paint_green2")
    for x in (xc + 0.030, xc - 0.200):
        P.put(bm_cyl(0.094, 0.018, 36, M=T(x, yp, AXZ) @ AX("X")), "iron")
        bolts_ring(P, T(x + (0.009 if x > xc else -0.009), yp, AXZ) @ AX("X" if x > xc else "-X"), 0.083, 8, 0.014, small=True)
    P.put(bm_lathe([(0.0135, 0), (0.040, 0), (0.040, 0.016), (0.026, 0.024), (0.0135, 0.024)], 26), "bronze", T(xc + 0.039, yp, AXZ) @ AX("X"))
    for z in (AXZ - 0.046, AXZ + 0.046):                                              # crosshead guides
        box(P, xc + 0.036, -0.135, yp - 0.028, yp + 0.028, *sorted((z, z + (0.014 if z > AXZ else -0.014))), "steel")
    for x in (-0.390, -0.150):
        for s in (-1, 1):
            box(P, x - 0.012, x + 0.012, *sorted((yp + s * 0.026, yp + s * 0.044)), 0.119, AXZ + 0.062, "paint_green2")
    box(P, xc - 0.170, xc + 0.000, yp - 0.060, yp + 0.060, AXZ + 0.066, AXZ + 0.170, "paint_green2")
    for x in (xc - 0.130, xc - 0.040):
        P.put(bm_lathe([(0, 0), (0.030, 0), (0.030, 0.012), (0.014, 0.018), (0, 0.018)], 6), "brass", T(x, yp - 0.060, AXZ + 0.120) @ AX("-Y"))
    P.put(bm_lathe([(0, AXZ + 0.169), (0.032, AXZ + 0.169), (0.032, AXZ + 0.196), (0.062, AXZ + 0.230), (0.062, AXZ + 0.310), (0.040, AXZ + 0.348), (0, AXZ + 0.360)], 32), "copper", T(xc - 0.085, yp, 0))
    # fired heater with stack and burner
    hx0, hx1, hy0, hy1 = 0.780, 1.400, -0.250, 0.330
    box(P, hx0, hx1, hy0, hy1, 0.180, 0.980, "firebrick")
    box(P, hx0 - 0.018, hx1 + 0.018, hy0 - 0.018, hy1 + 0.018, zb - 0.001, 0.182, "paint_black")
    box(P, hx0 - 0.018, hx1 + 0.018, hy0 - 0.018, hy1 + 0.018, 0.978, 1.010, "paint_black")
    for x in (hx0, hx1):
        for y in (hy0, hy1):
            box(P, x - 0.024, x + 0.024, y - 0.024, y + 0.024, 0.180, 0.990, "paint_black")
    for z in (0.440, 0.720):
        for y, s in ((hy0, -1), (hy1, 1)):
            box(P, hx0, hx1, *sorted((y, y + s * 0.016)), z - 0.018, z + 0.018, "paint_black")
        for x, s in ((hx0, -1), (hx1, 1)):
            box(P, *sorted((x, x + s * 0.016)), hy0, hy1, z - 0.018, z + 0.018, "paint_black")
    mx = (hx0 + hx1) / 2
    P.put(bm_frustum(0.240, 0.220, 0.100, 0.100, 1.009, 1.220, cx=mx, cy=0.040), "stack")
    P.put(bm_lathe([(0.080, 1.215), (0.092, 1.215), (0.092, 1.880), (0.104, 1.886), (0.104, 1.910), (0.080, 1.910)], 36), "stack", T(mx, 0.040, 0))
    for z in (1.330, 1.620):
        P.put(ring(0.100, 0.091, 0.024, 36), "steeldark", T(mx, 0.040, z))
    P.put(bm_lathe([(0, 0), (0.110, 0), (0.110, 0.022), (0.070, 0.030), (0.070, 0.090), (0.052, 0.100), (0, 0.100)], 36), "iron", T(mx, hy0, 0.580) @ AX("-Y"))
    bolts_ring(P, T(mx, hy0 - 0.022, 0.580) @ AX("-Y"), 0.092, 8, 0.015)
    tube(P, [(mx, hy0 - 0.090, 0.580), (mx, hy0 - 0.140, 0.580), (mx, hy0 - 0.140, 0.130), (0.560, hy0 - 0.140, 0.130)], 0.016, "pipe", segs=14)
    globe_valve(P, (mx, hy0 - 0.140, 0.360), (0, 0, 1), (0, -1, 0), 0.016, 0.034)
    box(P, 0.560 - 0.020, 0.560 + 0.030, hy0 - 0.165, hy0 - 0.115, zb - 0.001, 0.160, "steeldark")
    P.put(bm_lathe([(0, 0), (0.034, 0), (0.034, 0.012), (0, 0.014)], 24), "steeldark", T(mx + 0.190, hy0, 0.840) @ AX("-Y"))
    # rack over the pump: receiver drum, condenser
    for x in (-0.700, 0.640):
        for y in (-0.330, 0.300):
            box(P, x - 0.025, x + 0.025, y - 0.025, y + 0.025, zb - 0.001, 1.640, "frame")
        for z in (0.950, 1.600):
            box(P, x - 0.024, x + 0.024, -0.330, 0.300, z, z + 0.045, "frame")
        flat(P, (x, -0.310, 0.560), (x, 0.280, 0.950), 0.030, 0.008, (1, 0, 0), "frame")
    for y in (-0.330, 0.300):
        for z in (0.950, 1.600):
            box(P, -0.700, 0.640, y - 0.022, y + 0.022, z + 0.001, z + 0.044, "frame")
    dy, dz, dr = -0.015, 1.180, 0.160
    for x in (-0.420, 0.360):                                                         # saddles across the rack
        box(P, x - 0.034, x + 0.034, -0.330, 0.300, 0.951, 0.985, "frame")
        plate_yz(P, [(dy - 0.140, 0.984), (dy + 0.140, 0.984), (dy + 0.125, 1.090), (dy - 0.125, 1.090)], x - 0.012, x + 0.012, "steeldark")
        P.put(ring(dr + 0.007, dr - 0.001, 0.044, 44), "steeldark", T(x, dy, dz) @ AX("X"))
    P.put(bm_lathe([(0, -0.580), (0.090, -0.570), (0.140, -0.535), (dr, -0.480), (dr, 0.480), (0.140, 0.535), (0.090, 0.570), (0, 0.580)], 48), "paint_oxide", T(-0.030, dy, dz) @ AX("X"))
    for x in (-0.190, 0.130):
        P.put(ring(dr + 0.003, dr - 0.001, 0.012, 44), "paint_oxide", T(x, dy, dz) @ AX("X"))
    ky, kz = -0.015, 1.735
    P.put(bm_cyl(0.080, 1.060, 40, M=T(-0.030, ky, kz) @ AX("X")), "paint_green2")
    for x in (-0.560, 0.500):
        s = -1 if x < 0 else 1
        P.put(bm_cyl(0.104, 0.018, 40, M=T(x, ky, kz) @ AX("X")), "steeldark")
        P.put(bm_lathe([(0.0, 0), (0.104, 0), (0.104, 0.018), (0.082, 0.020), (0.078, 0.070), (0.040, 0.092), (0, 0.096)], 40), "steeldark", T(x + s * 0.010, ky, kz) @ AX("X" if s > 0 else "-X"))
        bolts_ring(P, T(x + s * 0.028, ky, kz) @ AX("X" if s > 0 else "-X"), 0.093, 10, 0.014)
    for x in (-0.400, 0.340):
        box(P, x - 0.030, x + 0.030, -0.330, 0.300, 1.601, 1.632, "frame")
        plate_yz(P, [(ky - 0.075, 1.631), (ky + 0.075, 1.631), (ky + 0.068, 1.700), (ky - 0.068, 1.700)], x - 0.010, x + 0.010, "steeldark")
    # piping
    pr = 0.024
    tube(P, [(cx, cy, 1.850), (cx, cy, 1.940), (-0.460, cy - 0.095, 1.940), (-0.460, cy - 0.095, 1.810)], 0.030, "pipe", bend=0.060)       # overhead vapour
    flange(P, (cx, cy, 1.900), (0, 0, 1), 0.030, 0.056, 0.012, 6, "steeldark", af=0.012)
    tube(P, [(0.380, ky, 1.660), (0.380, ky, 1.510), (0.100, ky, 1.510), (0.100, ky, 1.335)], pr, "pipe", bend=0.055)                       # condensate to the drum
    globe_valve(P, (0.240, ky, 1.510), (1, 0, 0), (0, -1, 0), pr, 0.050)
    tube(P, [(-0.555, yp, 0.850), (-0.555, yp, 0.900), (-0.555, 0.375, 0.900), (hx0 + 0.150, 0.375, 0.900), (hx0 + 0.150, 0.300, 0.900)], pr, "pipe", bend=0.055)    # feed to the heater
    P.put(bm_lathe([(0, 0), (0.030, 0), (0.030, 0.025), (0, 0.025)], 20), "steeldark", T(-0.555, yp, 0.835))
    tube(P, [(hx1 - 0.150, 0.300, 0.780), (hx1 - 0.150, 0.420, 0.780), (hx1 - 0.150, 0.420, 1.300), (cx + 0.100, 0.420, 1.300), (cx + 0.040, 0.420, 1.300), (cx + 0.040, 0.240, 1.300)], pr, "stack", bend=0.055)  # hot line to the column
    for x in (-0.700, 0.640):
        box(P, x - 0.012, x + 0.012, 0.320, 0.440, 1.262, 1.277, "steeldark")
        box(P, x - 0.012, x + 0.012, 0.322, 0.400, 0.862, 0.877, "steeldark")
    tube(P, [(cx + r - 0.010, cy - 0.060, 0.480), (cx + 0.300, cy - 0.060, 0.480), (cx + 0.300, cy - 0.060, 0.220), (-0.700, yp, 0.220), (-0.640, yp, 0.220), (-0.640, yp, 0.440)], pr, "pipe", bend=0.045)  # bottoms back to suction
    tube(P, [(0.250, dy, 1.030), (0.250, dy, 0.900), (0.420, dy, 0.900), (0.420, -0.330, 0.900), (0.420, -0.330, 0.700)], pr, "copper", bend=0.050)     # product tap
    globe_valve(P, (0.420, -0.330, 0.800), (0, 0, 1), (0, -1, 0), pr, 0.046)
    # level gauges, thermometer panel
    for x, y, z0, z1 in ((cx + 0.090, cy - r + 0.012, 1.150, 1.400),):
        for z in (z0, z1):
            P.put(bm_cyl(0.010, 0.060, 12, M=T(x, y - 0.020, z) @ AX("Y")), "brass")
            P.put(bm_lathe([(0, -0.016), (0.014, -0.016), (0.014, 0.016), (0, 0.016)], 6), "brass", T(x, y - 0.046, z))
        P.put(bm_cyl(0.007, z1 - z0, 14, M=T(x, y - 0.046, (z0 + z1) / 2)), "ware")
        P.put(bm_cyl(0.0074, (z1 - z0) * 0.5, 14, M=T(x, y - 0.046, z0 + (z1 - z0) * 0.26)), "amber")
    box(P, -0.620, -0.120, -0.372, -0.352, 1.010, 1.185, "slate")
    for x in (-0.600, -0.140):
        box(P, x - 0.012, x + 0.012, -0.354, -0.330, 0.990, 1.185, "frame")
    for k, a in enumerate((-60, 25, 70)):
        Md = wall(-0.530 + 0.160 * k, -0.386, 1.098)
        dial(P, Md, 0.058, 20 - 3 * k)
        pointer(P, Md, 0.058, a, k == 1)
    # barrels and cans
    for x, y, m in ((0.395, -0.335, "paint_blue"),):
        P.put(bm_lathe([(0, 0), (0.118, 0), (0.124, 0.006), (0.124, 0.014), (0.118, 0.020), (0.118, 0.150), (0.125, 0.158), (0.118, 0.166), (0.118, 0.290), (0.125, 0.298), (0.118, 0.306),
                        (0.118, 0.440), (0.124, 0.446), (0.124, 0.454), (0.116, 0.456), (0.114, 0.446), (0, 0.446)], 40), m, T(x, y, zb))
        P.put(bm_lathe([(0, 0), (0.022, 0), (0.022, 0.010), (0, 0.012)], 8), "brass", T(x - 0.060, y, zb + 0.446))
        P.put(bm_lathe([(0.026, 0.440), (0.030, 0.440), (0.060, 0.500), (0.054, 0.500)], 24), "cladding", T(x + 0.025, y + 0.005, zb))
    for k in range(2):                                                                # jerry cans
        q = T(-0.950 + 0.130 * k, -0.330, zb) @ R(90, "Z")
        P.put(bm_box(0.170, 0.090, 0.230, M=T(0, 0, 0.115)), "paint_red" if k else "paint_green2", q)
        for s in (-1, 1):
            flat(P, q @ Vector((-0.060, s * 0.0460, 0.035)), q @ Vector((0.060, s * 0.0460, 0.195)), 0.016, 0.004, q.to_3x3() @ Vector((0, 1, 0)), "steeldark")
            flat(P, q @ Vector((0.060, s * 0.0460, 0.035)), q @ Vector((-0.060, s * 0.0460, 0.195)), 0.016, 0.004, q.to_3x3() @ Vector((0, 1, 0)), "steeldark")
            rod(P, q @ Vector((-0.045, s * 0.022, 0.256)), q @ Vector((0.045, s * 0.022, 0.256)), 0.007, "steeldark")
            for e in (-0.045, 0.045):
                rod(P, q @ Vector((e, s * 0.022, 0.226)), q @ Vector((e, s * 0.022, 0.258)), 0.006, "steeldark")
        P.put(bm_cyl(0.020, 0.030, 18, M=T(-0.070, 0, 0.238) @ R(-25, "Y")), "steel", q)
    nameplate(P, T(cx, cy - r + 0.0002, 0.560) @ R(180, "Z"), 0.070, 0.050)
    ob = finish(P)
    # crank
    th, a, L = 0.050, 125, 0.200
    F = Part("FeSpin_PumpCrank")
    shaft(F, 0.040, 0.47)
    coupling(F, 1, hub_len=0.050)
    F.put(bm_lathe([(0, -0.150), (SH_R, -0.150), (SH_R, -0.395), (0, -0.395)][::-1], 36), "steel", AX("Y"))
    F.put(bm_cyl(0.040, 0.100, 28, M=T(0, 0.000, 0) @ AX("Y")), "steel")
    crank_throw(F, yp, a, th, web_t=0.024, gap=0.044, pin_r=0.022, web_w=0.090)
    flywheel(F, 0.255, 0.060, -0.345, rim=0.048, hub=0.080, spokes=6)
    hex_nut(F, "bolt", T(0, -0.394, 0) @ AX("-Y"), af=0.060, h=0.022)
    F.build(origin=(0, 0, AXZ), parent=ob)
    pin = Vector((th * cos(radians(a)), yp, AXZ + th * sin(radians(a))))
    cross = Vector((pin.x - sqrt(L * L - (pin.z - AXZ) ** 2), yp, AXZ))

    def head(H):
        H.put(bm_box(0.070, 0.046, 0.088, M=T(-0.036, 0, 0)), "iron")
        for s in (-1, 1):
            H.put(bm_prism(hull([(0, 0, 0.022), (-0.030, 0, 0.026)]), *sorted((s * 0.0125, s * 0.0230)), M=XZ(0)), "iron")
        H.put(bm_cyl(0.0095, 0.050, 16, M=AX("Y")), "steel")
        H.put(bm_cyl(0.0130, 0.190, 18, M=T(-0.160, 0, 0) @ AX("X")), "steel")
    link(ob, 1, pin, cross, head, rod_w=0.030, y_w=0.020, big_r=0.038, pin_r=0.0225, big_w=0.034, small_r=0.0100, mat="iron")
    return ob


# =============================================================================================== laboratory
def flask(P, x, y, z, r=0.050, neck=0.070, mat="ware", liquid=None):
    """Round-bottomed flask (centre of the bulb at z) with an optional band of liquid."""
    n = 10 if hi() else 6
    prof = [(r * sin(pi * k / n * 0.90), z - r * cos(pi * k / n * 0.90)) for k in range(n + 1)]
    rn = prof[-1][0]
    prof += [(rn, z + r + neck), (rn + 0.004, z + r + neck + 0.003), (0, z + r + neck + 0.003)]
    P.put(bm_lathe(prof, 26), mat, T(x, y, 0))
    if liquid:
        P.put(bm_lathe([(0, z - r - 0.0006)] + [((r + 0.0008) * sin(pi * k / n), z - (r + 0.0008) * cos(pi * k / n)) for k in range(1, n // 2 + 1)] + [(0, z)], 26), liquid, T(x, y, 0))


def erlenmeyer(P, x, y, z, r=0.040, h=0.100, liquid="fluid_g"):
    P.put(bm_lathe([(0, z), (r, z), (r + 0.001, z + 0.006), (r * 0.36, z + h * 0.74), (r * 0.36, z + h), (r * 0.44, z + h + 0.003), (0, z + h + 0.003)], 24), "ware", T(x, y, 0))
    P.put(bm_lathe([(0, z + 0.001), (r + 0.0008, z + 0.001), (r + 0.0018, z + 0.006), (r * 0.72, z + h * 0.36), (0, z + h * 0.36)], 24), liquid, T(x, y, 0))


def build_lab():
    """Laboratorio: long enamelled bench. In the middle a tablet press driven by belt from the socket shaft (crank, rod, punch);
    fume hood with a distillation on the left; centrifuge, microscope, bottles and test tubes on the right."""
    materials()
    P = Part("feM_Lab_Base")
    z = 0.860
    bench(P, -1.480, 1.480, -0.440, 0.280, z, top="enamel", shelf=0, legs=(-1.445, -0.480, 0.480, 1.445))
    # cabinets under the bench, open bay in the middle for the shaft
    for x0, x1 in ((-1.400, -0.540), (0.540, 1.400)):
        box(P, x0, x1, -0.385, 0.240, 0.060, 0.820, "paint_cream")
        box(P, x0 + 0.03, x1 - 0.03, -0.350, 0.210, 0, 0.061, "steeldark")
        m = (x0 + x1) / 2
        for a, b, s in ((x0 + 0.010, m - 0.004, 1), (m + 0.004, x1 - 0.010, -1)):
            box(P, a, b, -0.399, -0.384, 0.075, 0.810, "paint_cream")
            box(P, a + 0.040, b - 0.040, -0.403, -0.398, 0.120, 0.765, "paint_cream")
            hx = b - 0.024 if s > 0 else a + 0.024
            rod(P, (hx, -0.418, 0.420), (hx, -0.418, 0.560), 0.006, "steel", 10)
            for zz in (0.425, 0.555):
                rod(P, (hx, -0.418, zz), (hx, -0.398, zz), 0.005, "steel", 8)
            for zz in (0.180, 0.700):
                P.put(bm_cyl(0.007, 0.050, 12, M=T(a if s > 0 else b, -0.402, zz)), "steel")
    box(P, 0.665, 0.855, -0.4050, -0.402, 0.570, 0.630, "paint_red")                   # red cross on the right cabinet
    for q in (0.535, 0.665):
        box(P, 0.730, 0.790, -0.4050, -0.402, q - 0.036, q + 0.036, "paint_red")
    # fume hood
    x0, x1, y0, y1, zt = -1.450, -0.560, -0.330, 0.265, 1.800
    for x in (x0, x1):
        box(P, x - 0.018, x + 0.018, y0, y1, z - 0.001, zt, "paint_cream")
    box(P, x0, x1, y1 - 0.020, y1, z - 0.001, zt, "paint_cream")
    box(P, x0 - 0.018, x1 + 0.018, y0 + 0.004, y1 + 0.004, zt - 0.012, zt + 0.012, "paint_cream")
    box(P, x0, x1, y0 - 0.004, y0 + 0.020, 1.590, zt, "paint_cream")
    P.put(bm_frustum(0.260, 0.200, 0.095, 0.095, zt + 0.010, zt + 0.110, cx=-1.005, cy=-0.020), "cladding")
    P.put(bm_cyl(0.085, 0.080, 32, M=T(-1.005, -0.020, zt + 0.145)), "cladding")
    box(P, x0 + 0.018, x1 - 0.018, y1 - 0.045, y1 - 0.019, 0.880, 1.780, "enamel")
    # sash half open
    s0 = 1.260
    for a, b, c, d in ((x0 + 0.018, x1 - 0.018, s0, s0 + 0.034), (x0 + 0.018, x1 - 0.018, 1.580, 1.606), (x0 + 0.018, x0 + 0.046, s0, 1.600), (x1 - 0.046, x1 - 0.018, s0, 1.600),
                       (-1.012, -0.998, s0 + 0.03, 1.590)):
        box(P, a, b, y0 + 0.004, y0 + 0.020, c, d, "steel")
    for x in (x0 + 0.032, x1 - 0.032):
        rod(P, (x, y0 + 0.012, z), (x, y0 + 0.012, 1.600), 0.005, "steel")
    P.put(bm_box(0.120, 0.014, 0.018, M=T(-1.005, y0 - 0.004, s0 + 0.018)), "steeldark")
    for k in range(3):                                                                # service taps on the left post
        P.put(bm_cyl(0.012, 0.026, 14, M=T(x1 + 0.0, y0 - 0.010, 0.960 + 0.070 * k) @ AX("Y")), ("paint_red", "paint_blue", "paint_yellow")[k])
    # distillation inside: burner, tripod, flask, condenser, receiver
    bx, by = -1.280, -0.080
    P.put(bm_lathe([(0, z), (0.042, z), (0.040, z + 0.010), (0.010, z + 0.016), (0.010, z + 0.078), (0, z + 0.078)], 24), "steeldark", T(bx, by, 0))
    P.put(ring(0.060, 0.050, 0.006, 32), "steeldark", T(bx, by, z + 0.130))
    P.put(bm_cyl(0.054, 0.002, 28, M=T(bx, by, z + 0.1335)), "cladding")
    for k in range(3):
        q = R(120 * k + 20, "Z")
        rod(P, Vector((bx, by, z)) + q @ Vector((0.072, 0, 0)), Vector((bx, by, z + 0.130)) + q @ Vector((0.054, 0, 0)), 0.004, "steeldark")
    flask(P, bx, by, z + 0.190, 0.056, 0.090, liquid="fluid_g")
    P.put(bm_lathe([(0, 0), (0.018, 0), (0.021, 0.022), (0, 0.022)], 16), "leather", T(bx, by, z + 0.334))
    a, b = Vector((bx + 0.010, by, z + 0.315)), Vector((-0.830, by, z + 0.215))
    m0, m1 = a + (b - a) * 0.25, a + (b - a) * 0.92
    seg(P, a, b, 0.007, "ware", 14)
    seg(P, m0, m1, 0.019, "ware", 20)
    for p in (m0, m1):
        ball(P, p, 0.020, "ware", 16)
    for t, s in ((0.32, -1), (0.85, 1)):
        p = a + (b - a) * t
        tube(P, [p, p + Vector((0, 0, s * 0.050)), p + Vector((0, 0.120, s * 0.055)), p + Vector((0, 0.250, s * 0.055))], 0.006, "rubber", bend=0.020, segs=10, weld=False)
    tube(P, [b, b + Vector((0.030, 0, -0.008)), b + Vector((0.030, 0, -0.095))], 0.007, "ware", bend=0.016, segs=12, weld=False)
    erlenmeyer(P, -0.800, by, z, 0.046, 0.115, "fluid_r")
    P.put(bm_box(0.120, 0.080, 0.010, M=T(-1.020, by + 0.060, z + 0.005)), "steeldark")                 # clamp stand
    rod(P, (-1.020, by + 0.080, z), (-1.020, by + 0.080, z + 0.420), 0.006, "steel", 12)
    rod(P, (-1.020, by + 0.085, a.z + (b.z - a.z) * 0.58), (-1.020, by - 0.022, a.z + (b.z - a.z) * 0.58), 0.005, "steel")
    bottle(P, -0.660, 0.100, z, 0.036, 0.150)
    bottle(P, -0.660, 0.010, z, 0.030, 0.120, "ware")
    # tablet press
    paint, zc, yr = "paint_green2", 1.450, -0.110
    box(P, -0.170, 0.170, -0.260, 0.240, z - 0.001, z + 0.030, paint)
    for sx in (-1, 1):
        for y in (-0.230, 0.210):
            nut(P, (sx * 0.145, y, z + 0.030), af=0.018, h=0.011)
    plate_yz(P, [(-0.180, z + 0.029), (0.200, z + 0.029), (0.200, 1.500), (0.160, 1.545), (0.000, 1.545), (-0.040, 1.500), (-0.040, 1.180), (0.020, 1.120), (0.020, 1.020), (-0.180, 1.020)], -0.060, 0.060, paint)
    for s in (-1, 1):
        box(P, *sorted((s * 0.060, s * 0.068)), 0.060, 0.180, 1.100, 1.360, paint)
    bearing_cap(P, 0.200, 1, zc=zc, r=0.026, ro=0.056, t=0.022, mat=paint, n=5, nipple=False)
    bearing_cap(P, -0.040, -1, zc=zc, r=0.026, ro=0.056, t=0.016, mat=paint, n=5, nipple=False)
    box(P, -0.090, 0.090, -0.190, 0.000, 1.019, 1.046, "steel")                         # die table
    P.put(bm_lathe([(0.013, 0), (0.034, 0), (0.034, 0.006), (0.013, 0.006)], 28), "steeldark", T(0, yr, 1.0455))
    for q in (-1, 1):                                                                  # punch guides on the column
        box(P, *sorted((q * 0.021, q * 0.046)), yr - 0.022, -0.036, 1.190, 1.265, "bronze")
    P.put(bm_lathe([(0.010, 1.160), (0.016, 1.160), (0.062, 1.270), (0.062, 1.330), (0.056, 1.330), (0.056, 1.272)], 28), "steel", T(0.112, yr + 0.020, 0))      # powder hopper and feed shoe
    P.put(bm_cyl(0.055, 0.006, 26, M=T(0.112, yr + 0.020, 1.300)), "paper")
    tube(P, [(0.112, yr + 0.020, 1.164), (0.112, yr + 0.020, 1.070), (0.050, yr, 1.062)], 0.012, "steel", bend=0.030, segs=12, weld=False)
    P.put(bm_box(0.060, 0.044, 0.024, M=T(0.052, yr, 1.058)), "bronze")
    flat(P, (0.060, 0.090, 1.310), (0.112, yr + 0.080, 1.310), 0.016, 0.006, (0, 0, 1), "steeldark")
    P.put(loft([(-0.090, yr - 0.050, 1.040), (-0.090, yr + 0.050, 1.040), (-0.090, yr + 0.050, 1.046), (-0.090, yr - 0.050, 1.046)],
               [(-0.230, yr - 0.040, 0.930), (-0.230, yr + 0.040, 0.930), (-0.230, yr + 0.040, 0.936), (-0.230, yr - 0.040, 0.936)]), "steel")                     # tablet slide
    box(P, -0.400, -0.215, -0.210, -0.010, z, z + 0.012, "steel")
    for a_, b_, c_, d_ in ((-0.400, -0.394, -0.210, -0.010), (-0.221, -0.215, -0.210, -0.010), (-0.400, -0.215, -0.210, -0.204), (-0.400, -0.215, -0.016, -0.010)):
        box(P, a_, b_, c_, d_, z, z + 0.036, "steel")
    for k in range(40 if hi() else 16):
        P.put(bm_lathe([(0, -0.004), (0.009, -0.003), (0.010, 0), (0.009, 0.003), (0, 0.004)], 12), "enamel" if k % 5 else "fluid_r",
              T(-0.380 + 0.0165 * ((k * 5) % 9), -0.190 + 0.020 * ((k * 3) % 8), z + 0.0148 + 0.0020 * (k % 3)) @ R(17 * (k % 4), "X"))
    # belt
    yb = 0.385
    belt(P, (0, AXZ), 0.080, (0, zc), 0.160, yb, w=0.034)
    belt_guard(P, (0, AXZ), 0.082, (0, zc), 0.162, 0.350, 0.418)
    bearing_stand(P, 0, 0.312, AXZ, 0.0, 0.085, 0.050, 0.050, paint)
    box(P, -0.030, 0.030, 0.410, 0.418, 0, 0.396, "paint_yellow_guard")
    for zz in (0.920, 1.200):
        q = 0.082 + 0.080 * (zz - AXZ) / (zc - AXZ)
        for s in (-1, 1):
            box(P, *sorted((s * (q + 0.012), s * (q + 0.034))), 0.274, 0.360, zz - 0.012, zz + 0.012, "paint_yellow_guard")
    for s in (-1, 1):
        box(P, *sorted((s * 0.120, s * 0.170)), 0.262, 0.276, z - 0.02, 1.230, "paint_yellow_guard")
    # right: shelf with bottles
    for x in (0.330, 1.440):
        box(P, x - 0.012, x + 0.012, 0.240, 0.264, z - 0.001, 1.760, "steel")
    for zz in (1.230, 1.520):
        box(P, 0.310, 1.460, 0.110, 0.262, zz, zz + 0.016, "paint_cream")
        rod(P, (0.318, 0.116, zz + 0.044), (1.452, 0.116, zz + 0.044), 0.004, "steel")
        for x in (0.330, 0.885, 1.440):
            flat(P, (x, 0.250, zz - 0.090), (x, 0.130, zz + 0.001), 0.018, 0.005, (1, 0, 0), "steel")
            rod(P, (x, 0.116, zz + 0.012), (x, 0.116, zz + 0.046), 0.004, "steel")
        for k in range(9):
            j = k + (5 if zz > 1.4 else 0)
            x = 0.400 + 0.120 * k
            if j % 5 == 3:
                can(P, x, 0.185, zz + 0.016, 0.040, 0.095, ("paint_blue", "paint_red")[j % 2])
            else:
                bottle(P, x, 0.185, zz + 0.016, 0.030 + 0.004 * (j % 3), 0.130 + 0.022 * (j % 4), ("amber", "ware", "fluid_g")[j % 3])
    # test tubes
    for zz in (z + 0.012, z + 0.070):
        wood(P, bm_box(0.230, 0.060, 0.010), T(0.420, -0.250, zz), axis="X")
    for s in (-1, 1):
        wood(P, bm_box(0.012, 0.060, 0.080), T(0.420 + s * 0.118, -0.250, z + 0.0405))
    for k in range(7):
        x = 0.420 - 0.093 + 0.031 * k
        P.put(bm_lathe([(0, z + 0.017), (0.007, z + 0.021), (0.009, z + 0.030), (0.009, z + 0.128), (0.011, z + 0.130), (0, z + 0.130)], 16), "ware", T(x, -0.250, 0))
        P.put(bm_lathe([(0.0088, z + 0.077), (0.0096, z + 0.077), (0.0096, z + 0.082 + 0.008 * (k % 4)), (0.0088, z + 0.082 + 0.008 * (k % 4))], 16), ("fluid_r", "fluid_g", "amber")[k % 3], T(x, -0.250, 0))
    # microscope
    M = T(0.700, -0.100, z) @ R(-20, "Z")
    P.put(bm_prism([(-0.055, -0.100), (0.055, -0.100), (0.060, 0.070), (-0.060, 0.070)], 0, 0.018), "markblack", M)
    P.put(bm_prism([(0.070, 0.016), (0.070, 0.160), (0.030, 0.240), (0.000, 0.240), (0.034, 0.150), (0.034, 0.016)], -0.016, 0.016, M=YZ(0)), "markblack", M)
    P.put(bm_box(0.090, 0.095, 0.010, M=T(0, -0.012, 0.100)), "markblack", M)
    P.put(bm_box(0.024, 0.040, 0.030, M=T(0, 0.030, 0.092)), "steeldark", M)
    q = T(0, 0.004, 0.225) @ R(18, "X")
    P.put(bm_cyl(0.017, 0.130, 22, M=q @ T(0, 0, 0.040)), "brass", M)
    P.put(bm_cyl(0.013, 0.050, 20, M=q @ T(0, 0, 0.125)), "markblack", M)
    P.put(bm_cyl(0.022, 0.020, 22, M=q @ T(0, 0, -0.030)), "steel", M)
    for s in (-1, 1):
        P.put(bm_cyl(0.0075, 0.042, 14, M=q @ T(s * 0.010, 0, -0.050) @ R(-16 * s, "Y")), "brass", M)
        P.put(bm_cyl(0.017, 0.012, 20, M=T(s * 0.024, 0.045, 0.170) @ AX("X")), "steel", M)
    P.put(bm_cyl(0.020, 0.005, 20, M=T(0, -0.020, 0.045) @ R(35, "X")), "ware", M)
    P.put(bm_box(0.006, 0.020, 0.036, M=T(0, -0.008, 0.032)), "steel", M)
    erlenmeyer(P, 0.500, 0.020, z, 0.038, 0.095, "fluid_r")
    erlenmeyer(P, 0.400, 0.000, z, 0.046, 0.120, "fluid_g")
    # centrifuge: tub, lid swung up
    kx, ky = 1.120, -0.110
    P.put(bm_lathe([(0, z), (0.170, z), (0.180, z + 0.012), (0.180, z + 0.190), (0.172, z + 0.200), (0.150, z + 0.200), (0.150, z + 0.090), (0, z + 0.080)], 52), "paint_cream", T(kx, ky, 0))
    P.put(bm_lathe([(0.180 - 0.002, z + 0.150), (0.184, z + 0.150), (0.184, z + 0.164), (0.180 - 0.002, z + 0.164)], 52), "steel", T(kx, ky, 0))
    lid = T(kx, ky + 0.186, z + 0.206) @ R(-80, "X") @ T(0, -0.180, 0)
    P.put(bm_lathe([(0, 0), (0.176, 0), (0.178, 0.006), (0.165, 0.020), (0.060, 0.034), (0, 0.036)], 48), "paint_cream", lid)
    P.put(bm_cyl(0.052, 0.0015, 32, M=T(0, 0, -0.0005)), "ware", lid)
    P.put(bm_cyl(0.010, 0.120, 14, M=T(kx, ky + 0.186, z + 0.200) @ AX("X")), "steel")
    box(P, kx - 0.050, kx + 0.050, ky + 0.170, ky + 0.196, z + 0.150, z + 0.198, "steel")
    box(P, kx - 0.075, kx + 0.075, ky - 0.196, ky - 0.160, z + 0.030, z + 0.110, "steeldark")
    P.put(bm_lathe([(0, 0), (0.020, 0), (0.018, 0.016), (0, 0.016)], 20), "markblack", T(kx - 0.035, ky - 0.196, z + 0.070) @ AX("-Y"))
    P.put(bm_cyl(0.008, 0.008, 14, M=T(kx + 0.020, ky - 0.198, z + 0.082) @ AX("Y")), "paint_red")
    P.put(bm_cyl(0.008, 0.008, 14, M=T(kx + 0.046, ky - 0.198, z + 0.082) @ AX("Y")), "mark_green")
    tube(P, [(kx + 0.150, ky + 0.070, z + 0.030), (kx + 0.230, ky + 0.140, z + 0.010), (1.390, 0.230, z + 0.010), (1.390, 0.252, 1.100)], 0.006, "rubber", bend=0.030, segs=8, weld=False)
    for k in range(3):                                                                # mortar, books
        box(P, 1.340 - 0.002 * k, 1.440, -0.330 + 0.006 * k, -0.200, z + 0.028 * k, z + 0.027 + 0.028 * k, ("paint_red", "clothblue", "leather")[k])
    ob = finish(P)
    # moving parts
    th, a, L = 0.028, 40, 0.150
    F = Part("FeSpin_x0.5_PressCrank")
    F.put(bm_lathe([(0, -0.066), (0.025, -0.066), (0.025, 0.420), (0, 0.420)], 28), "steel", AX("Y"))
    F.put(bm_cyl(0.050, 0.020, 36, M=T(0, -0.076, 0) @ AX("Y")), "steeldark")
    F.put(bm_cyl(0.012, 0.050, 18, M=T(th * cos(radians(a)), -0.108, th * sin(radians(a))) @ AX("Y")), "steel")
    pulley(F, 0.160, 0.040, yb, spokes=5, hub=0.050, mat="iron")
    hex_nut(F, "bolt", T(0, 0.418, 0) @ AX("Y"), af=0.034, h=0.012)
    F.build(origin=(0, 0, zc), parent=ob)
    pin = Vector((th * cos(radians(a)), yr, zc + th * sin(radians(a))))
    cross = Vector((0, yr, pin.z - sqrt(L * L - pin.x ** 2)))

    def punch(H):
        for s in (-1, 1):
            H.put(bm_prism(hull([(0, 0, 0.016), (0, -0.030, 0.018)]), *sorted((s * 0.0105, s * 0.0190)), M=XZ(0)), "iron")
        H.put(bm_cyl(0.0075, 0.044, 14, M=AX("Y")), "steel")
        H.put(bm_cyl(0.0190, 0.150, 24, M=T(0, 0, -0.105)), "steel")
        H.put(bm_cyl(0.0095, 0.060, 16, M=T(0, 0, -0.200)), "steel")
    link(ob, 1, pin, cross, punch, rod_w=0.022, y_w=0.017, big_r=0.022, pin_r=0.0125, big_w=0.024, small_r=0.0080, mat="iron")

    def dp(F):
        pulley(F, 0.080, 0.040, yb, bore=0.05)
    drive(ob, 0.0, 0.270, dp)
    F = Part("FeSpin_x8_Rotor")
    F.put(bm_cyl(0.014, 0.070, 18, M=T(0, 0, -0.030)), "steel")
    F.put(bm_lathe([(0, -0.012), (0.100, -0.004), (0.112, 0.004), (0.112, 0.016), (0.060, 0.022), (0.022, 0.034), (0, 0.036)], 40), "steel")
    for k in range(8):
        q = R(45 * k, "Z") @ T(0.092, 0, 0.012) @ R(28, "Y")
        F.put(bm_cyl(0.0125, 0.060, 16, M=q), "steeldark")
        F.put(bm_cyl(0.0090, 0.050, 14, M=q @ T(0, 0, 0.030)), "ware" if k % 2 else "fluid_r")
    spin(None, F, (kx, ky, z + 0.135), UPRIGHT, ob, 0.001)
    return ob


# =============================================================================================== kitchen
def build_kitchen():
    """Cozinha e Destilaria: cast-iron range. The socket shaft turns a stirrer over the big pot through a gear post and an
    overhead arm; copper still with its worm tub, frying pan, oven, fire door and ash drawer, stovepipe."""
    materials()
    P = Part("feM_Kitchen_Base")
    x0, x1, y0, y1, zt = -0.450, 0.450, -0.420, 0.130, 0.560
    box(P, x0, x1, y0, y1, 0.070, zt - 0.030, "iron")
    box(P, x0 - 0.018, x1 + 0.018, y0 - 0.022, y1 + 0.012, zt - 0.031, zt, "iron")
    box(P, x0 - 0.012, x1 + 0.012, y0 - 0.014, y1 + 0.006, 0.055, 0.082, "iron")
    for sx in (-1, 1):                                                                # cabriole feet
        for y in (y0 + 0.050, y1 - 0.050):
            P.put(bm_lathe([(0, 0), (0.026, 0), (0.030, 0.010), (0.016, 0.026), (0.022, 0.050), (0.036, 0.058), (0, 0.058)], 20), "iron", T(sx * 0.390, y, 0))
    rod(P, (x0 + 0.03, y0 - 0.055, zt - 0.055), (x1 - 0.03, y0 - 0.055, zt - 0.055), 0.008, "steel", 14)
    for x in (x0 + 0.05, 0.0, x1 - 0.05):
        P.put(bm_cyl(0.006, 0.060, 10, M=T(x, y0 - 0.028, zt - 0.055) @ AX("Y")), "steel")
    box(P, -0.110, 0.030, y0 - 0.068, y0 - 0.062, zt - 0.240, zt - 0.050, "cloth")          # towel over the rail
    box(P, -0.110, 0.030, y0 - 0.048, y0 - 0.042, zt - 0.190, zt - 0.050, "cloth")
    box(P, -0.110, 0.030, y0 - 0.068, y0 - 0.042, zt - 0.050, zt - 0.044, "cloth")
    box(P, -0.111, 0.031, y0 - 0.0688, y0 - 0.0612, zt - 0.215, zt - 0.200, "clothblue")
    # oven door (left), fire door and ash drawer (right)
    ox0, ox1 = -0.400, 0.060
    box(P, ox0, ox1, y0 - 0.016, y0 + 0.004, 0.110, 0.450, "iron")
    P.put(loft([(ox0 + 0.030, y0 - 0.0155, 0.140), (ox1 - 0.030, y0 - 0.0155, 0.140), (ox1 - 0.030, y0 - 0.0155, 0.420), (ox0 + 0.030, y0 - 0.0155, 0.420)],
               [(ox0 + 0.045, y0 - 0.024, 0.155), (ox1 - 0.045, y0 - 0.024, 0.155), (ox1 - 0.045, y0 - 0.024, 0.405), (ox0 + 0.045, y0 - 0.024, 0.405)]), "enamel")
    Md = wall((ox0 + ox1) / 2, y0 - 0.026, 0.290)
    P.put(bm_lathe([(0, 0), (0.042, 0), (0.042, 0.008), (0.036, 0.010), (0.034, 0.004), (0, 0.004)], 32), "steel", Md)
    P.put(bm_cyl(0.034, 0.002, 28, M=T(0, 0, 0.0045)), "dialface", Md)
    P.put(bm_box(0.003, 0.028, 0.002, M=R(-40, "Z") @ T(0, 0.010, 0.0062)), "paint_red", Md)
    for z in (0.170, 0.390):
        P.put(bm_cyl(0.010, 0.050, 14, M=T(ox0 - 0.004, y0 - 0.014, z)), "steel")
    box(P, ox1 - 0.030, ox1 + 0.030, y0 - 0.034, y0 - 0.016, 0.330, 0.346, "steel")
    ball(P, (ox1 - 0.030, y0 - 0.040, 0.338), 0.013, "steel", 16)
    for z0, z1 in ((0.290, 0.460), (0.110, 0.260)):
        box(P, 0.120, 0.400, y0 - 0.016, y0 + 0.004, z0, z1, "iron")
        box(P, 0.136, 0.384, y0 - 0.021, y0 - 0.015, z0 + 0.016, z1 - 0.016, "paint_black")
    for k in range(5):
        box(P, 0.175 + 0.036 * k, 0.193 + 0.036 * k, y0 - 0.0235, y0 - 0.020, 0.330, 0.420, "soot")
    P.put(bm_cyl(0.010, 0.150, 14, M=T(0.402, y0 - 0.014, 0.375)), "steel")
    box(P, 0.112, 0.160, y0 - 0.036, y0 - 0.020, 0.368, 0.382, "steel")
    rod(P, (0.200, y0 - 0.044, 0.185), (0.320, y0 - 0.044, 0.185), 0.007, "steel", 12)
    for x in (0.205, 0.315):
        P.put(bm_cyl(0.005, 0.030, 10, M=T(x, y0 - 0.032, 0.185) @ AX("Y")), "steel")
    # rings in the top
    pots = ((0.0, -0.130, 0.165), (-0.310, -0.210, 0.105), (0.315, -0.230, 0.110))
    for x, y, r in pots:
        P.put(bm_lathe([(r - 0.010, zt - 0.004), (r + 0.012, zt - 0.004), (r + 0.012, zt + 0.003), (r - 0.010, zt + 0.003)], 44), "steeldark", T(x, y, 0))
        P.put(bm_cyl(r - 0.006, 0.004, 40, M=T(x, y, zt + 0.0005)), "steeldark")
    # big pot with stew
    x, y, r = pots[0]
    P.put(bm_lathe([(0, zt + 0.002), (r - 0.010, zt + 0.002), (r, zt + 0.014), (r, zt + 0.200), (r + 0.010, zt + 0.204), (r + 0.010, zt + 0.210), (r - 0.006, zt + 0.210),
                    (r - 0.006, zt + 0.020), (0, zt + 0.014)], 52), "steel", T(x, y, 0))
    P.put(bm_cyl(r - 0.005, 0.010, 48, M=T(x, y, zt + 0.135)), "fluid_r")
    for k in range(12):
        a, q = 2.4 * k, 0.042 + 0.0085 * k
        P.put(bm_box(0.022, 0.018, 0.016, M=T(x + q * cos(a), y + q * sin(a), zt + 0.139) @ R(40 * k, "Z") @ R(20, "X")), ("sawdust", "leather", "fluid_g")[k % 3])
    for s in (-1, 1):
        band(P, T(x + s * (r - 0.008), y, zt + 0.165) @ R(90 if s < 0 else -90, "Z"), 0.034, 10, 170, 0.010, 0.010, "steel", 14)
    # copper still: pot, onion head, swan neck, worm tub with its spout
    x, y, r = pots[1]
    P.put(bm_lathe([(0, zt + 0.002), (r - 0.006, zt + 0.002), (r, zt + 0.014), (r, zt + 0.110), (r * 0.72, zt + 0.150), (r * 0.44, zt + 0.162), (r * 0.44, zt + 0.180), (r * 0.70, zt + 0.205),
                    (r * 0.74, zt + 0.240), (r * 0.52, zt + 0.280), (r * 0.22, zt + 0.305), (0, zt + 0.310)], 44), "copper", T(x, y, 0))
    P.put(ring(r * 0.50, r * 0.42, 0.014, 32), "brass", T(x, y, zt + 0.170))
    tx, ty = -0.340, 0.330
    tube(P, [(x, y, zt + 0.300), (x, y, 0.955), (tx, ty - 0.060, 0.900), (tx, ty - 0.060, 0.560)], 0.015, "copper", bend=0.060, segs=16, weld=False)
    for k in range(16):                                                               # staves
        a = 360 * k / 16
        wood(P, loft([(0.096, -0.0205, 0), (0.114, -0.0225, 0), (0.114, 0.0225, 0), (0.096, 0.0205, 0)], [(0.114, -0.0240, 0.600), (0.132, -0.0262, 0.600), (0.132, 0.0262, 0.600), (0.114, 0.0240, 0.600)]),
             T(tx, ty, 0.004) @ R(a, "Z"))
    for z, q in ((0.080, 0.1165), (0.300, 0.1235), (0.530, 0.1300)):
        P.put(ring(q + 0.0040, q - 0.004, 0.026, 44), "steeldark", T(tx, ty, z))
    P.put(bm_cyl(0.105, 0.030, 32, M=T(tx, ty, 0.030)), "steeldark")
    P.put(bm_cyl(0.112, 0.004, 32, M=T(tx, ty, 0.550)), "glass")
    rod(P, (tx + 0.090, ty - 0.040, 0.120), (tx + 0.190, ty - 0.080, 0.105), 0.010, "copper", 14)
    P.put(bm_cyl(0.015, 0.024, 16, M=T(tx + 0.140, ty - 0.060, 0.1125) @ look((0.10, -0.04, -0.015))), "brass")
    P.put(bm_cyl(0.004, 0.040, 10, M=T(tx + 0.140, ty - 0.060, 0.138)), "brass")
    bottle(P, tx + 0.190, ty - 0.085, 0.0, 0.036, 0.096, "ware", label=False)
    # frying pan
    x, y, r = pots[2]
    P.put(bm_lathe([(0, zt + 0.002), (r * 0.82, zt + 0.002), (r, zt + 0.036), (r - 0.007, zt + 0.036), (r * 0.80, zt + 0.010), (0, zt + 0.010)], 40), "steeldark", T(x, y, 0))
    flat(P, (x + r * 0.62, y - r * 0.70, zt + 0.030), (x + 0.150, y - 0.215, zt + 0.054), 0.022, 0.008, (0, 0, 1), "steeldark")
    P.put(bm_prism(hull([(-0.030, 0.010, 0.030), (0.026, -0.006, 0.034)]), zt + 0.009, zt + 0.026, M=T(x, y, 0)), "leather")
    P.put(bm_cyl(0.012, 0.004, 16, M=T(x - 0.020, y + 0.010, zt + 0.0265)), "enamel")
    # stovepipe
    px, py = 0.355, 0.045
    P.put(bm_lathe([(0, zt - 0.002), (0.078, zt - 0.002), (0.078, zt + 0.012), (0.056, zt + 0.022), (0, zt + 0.022)], 32), "iron", T(px, py, 0))
    P.put(bm_lathe([(0.044, zt + 0.010), (0.052, zt + 0.010), (0.052, 0.992), (0.044, 0.992)], 32), "stack", T(px, py, 0))
    for z in (0.700, 0.900):
        P.put(ring(0.056, 0.051, 0.018, 32), "stack", T(px, py, z))
    P.put(bm_cyl(0.005, 0.130, 10, M=T(px, py, 0.790) @ AX("Y")), "steel")
    P.put(ring(0.016, 0.010, 0.005, 16), "steel", T(px, py - 0.070, 0.790) @ AX("X"))
    # gear post and overhead arm
    paint, gy = "paint_green2", 0.255
    box(P, -0.110, 0.110, gy - 0.095, gy + 0.075, 0, 0.022, paint)
    P.put(bm_frustum(0.085, 0.070, 0.070, 0.060, 0.021, 0.420, cy=gy - 0.010), paint)
    box(P, -0.090, 0.090, gy - 0.090, gy + 0.075, 0.405, 0.598, paint)
    bearing_cap(P, gy + 0.075, 1, zc=AXZ, ro=0.086, t=0.024, mat=paint)
    P.put(bm_lathe([(0, 0.597), (0.060, 0.597), (0.060, 0.610), (0.036, 0.626), (0.032, 0.900), (0, 0.900)], 28), paint, T(0, gy - 0.010, 0))
    ay = pots[0][1]
    P.put(bm_prism(hull([(gy - 0.010, 0.920, 0.048), (ay, 0.920, 0.038)]), -0.034, 0.034, M=YZ(0)), paint)
    for s in (-1, 1):
        for y_ in (gy + 0.010, 0.060, ay + 0.005):
            nut(P, (s * 0.034, y_, 0.945), "X" if s > 0 else "-X", af=0.013, h=0.006)
    P.put(bm_lathe([(0, 0.830), (0.026, 0.830), (0.032, 0.850), (0.032, 0.900), (0, 0.900)], 26), paint, T(0, ay, 0))
    for k in range(3):                                                                # ladle, whisk and spoon on the arm
        y_ = 0.010 + 0.052 * k
        rod(P, (0.030, y_, 0.900), (0.060, y_, 0.900), 0.0035, "steel")
        rod(P, (0.055, y_, 0.904), (0.055, y_, 0.736), 0.0035, "steel")
        P.put(bm_lathe([(0, -0.020), (0.018, -0.014), (0.024, 0), (0.021, 0), (0.016, -0.010), (0, -0.016)], 20) if k != 1 else bm_cyl(0.016, 0.030, 12), "steel", T(0.055, y_, 0.750) @ S(1, 1, 1 if k != 2 else 0.6))
    nameplate(P, T(0.0905, gy - 0.008, 0.460) @ R(-90, "Z"), 0.080, 0.045)
    # coal scuttle and logs behind
    P.put(bm_lathe([(0, 0), (0.075, 0), (0.100, 0.200), (0.106, 0.206), (0.096, 0.206), (0.090, 0.170), (0, 0.170)], 28), "steeldark", T(0.300, 0.330, 0))
    for k in range(9):
        P.put(bm_box(0.046, 0.040, 0.036, M=T(0.300 + 0.052 * cos(2.4 * k) * (k > 0), 0.330 + 0.052 * sin(2.4 * k) * (k > 0), 0.176 + 0.010 * (k % 3)) @ R(50 * k, "Z") @ R(28 * k, "X")), "coal")
    ob = finish(P)
    drive(ob, 0.0, 0.240)
    F = Part("FeSpin_x0.6_Stirrer")
    z0 = 0.830
    F.put(bm_lathe([(0, 0.590 - z0), (0.009, 0.590 - z0), (0.009, 0.040), (0, 0.040)], 16), "steel")
    F.put(bm_lathe([(0.008, 0.770 - z0), (0.018, 0.770 - z0), (0.018, 0.800 - z0), (0.008, 0.800 - z0)], 20), "bronze")
    for s in (-1, 1):
        flat(F, (0, 0, 0.600 - z0), (s * 0.120, 0, 0.600 - z0), 0.012, 0.010, (0, 1, 0), "steel")
        wood(F, bm_box(0.012, 0.030, 0.110), T(s * 0.118, 0, 0.650 - z0) @ R(20 * s, "Z"))
        rod(F, (s * 0.118, 0, 0.700 - z0), (0, 0, 0.740 - z0), 0.004, "steel")
    spin(None, F, (0, ay, z0), UPRIGHT, ob, 0.001)
    return ob


# =============================================================================================== electronics
def board(P, M, w, h, seed=0):
    """Circuit board on the XY plane of M: tracks, chips, resistors, valves' little brothers."""
    P.put(bm_box(w, h, 0.003, M=T(0, 0, 0.0015)), "pcb", M)
    n = int(w * h / 0.0016)
    for k in range(n):
        j = k * 7 + seed
        x, y = (((j * 37) % 97) / 97 - 0.5) * w * 0.80, (((j * 53) % 89) / 89 - 0.5) * h * 0.76
        q = M @ T(x, y, 0.003)
        c = j % 5
        if c == 0:
            P.put(bm_box(0.020, 0.009, 0.005, M=T(0, 0, 0.0022)), "markblack", q)
        elif c == 1:
            P.put(bm_cyl(0.0055, 0.014, 12, M=T(0, 0, 0.0065)), "clothblue", q)
        elif c == 2:
            P.put(bm_cyl(0.0028, 0.013, 8, M=T(0, 0, 0.0025) @ AX("X")), "leather", q)
        elif c == 3:
            P.put(bm_box(0.010, 0.010, 0.010, M=T(0, 0, 0.0045)), "steel", q)
        else:
            P.put(bm_cyl(0.004, 0.003, 10, M=T(0, 0, 0.0012)), "brass", q)
    for s in (-1, 1):
        for t in (-1, 1):
            P.put(bm_cyl(0.003, 0.0035, 10, M=T(s * (w / 2 - 0.006), t * (h / 2 - 0.006), 0.002)), "steel", M)


def build_electronics():
    """Bancada Eletronica: coil winder driven by belt from the socket shaft (faceplate with the coil, wire from the spool
    overhead through the tensioner), oscilloscope, meters, soldering iron, boards, reels and component drawers."""
    materials()
    P = Part("feM_Electronics_Base")
    z = 0.860
    bench(P, -0.980, 0.980, -0.440, 0.280, z)
    box(P, -0.940, 0.160, -0.415, -0.080, z - 0.001, z + 0.004, "rubber")
    pegboard(P, -0.950, 0.230, 0.245, 1.180, 1.790, mat="paint_grey2", foot=z)
    # component drawers
    for i in range(6):
        for j in range(4):
            a, b, c = -0.940 + 0.080 * i, 1.420 + 0.058 * j, 0.130
            box(P, a + 0.003, a + 0.077, c - 0.004, c + 0.010, b + 0.003, b + 0.055, "ware" if (i + j) % 3 else "amber")
            P.put(bm_cyl(0.006, 0.014, 10, M=T(a + 0.040, c - 0.009, b + 0.022) @ AX("Y")), "markblack")
    box(P, -0.946, -0.454, 0.138, 0.246, 1.412, 1.660, "steeldark")
    hang(P, -0.390, 0.245, 1.700, "ddDDpppSS", 0.062)
    # reels of wire on a rod
    rod(P, (-0.420, 0.170, 1.480), (0.200, 0.170, 1.480), 0.008, "steel", 14)
    for x in (-0.420, 0.200):
        flat(P, (x, 0.246, 1.480), (x, 0.160, 1.480), 0.024, 0.006, (1, 0, 0), "steeldark")
    for k in range(5):
        x, m = -0.345 + 0.116 * k, ("copper", "paint_red", "copper", "paint_blue", "winding")[k]
        for s in (-1, 1):
            P.put(ring(0.056, 0.008, 0.005, 32), "steeldark" if k % 2 else "leather", T(x + s * 0.036, 0.170, 1.480) @ AX("X"))
        P.put(bm_cyl(0.044 - 0.004 * (k % 3), 0.068, 32, M=T(x, 0.170, 1.480) @ AX("X")), m)
    # test gear on a low shelf
    wood(P, bm_box(0.900, 0.250, 0.022), T(-0.490, 0.110, 1.190), axis="X")
    for x in (-0.920, -0.060):
        wood(P, bm_box(0.022, 0.240, 0.320), T(x, 0.110, z + 0.1595))
    # oscilloscope
    ox0, ox1, oy, oz0, oz1 = -0.900, -0.590, -0.040, 0.872, 1.140
    box(P, ox0, ox1, oy, 0.200, oz0, oz1, "paint_green2")
    box(P, ox0 + 0.008, ox1 - 0.008, oy - 0.008, oy + 0.002, oz0 + 0.008, oz1 - 0.008, "paint_grey2")
    for x in (ox0 + 0.04, ox1 - 0.04):
        for y in (oy + 0.03, 0.170):
            P.put(bm_cyl(0.012, 0.014, 14, M=T(x, y, oz0 - 0.0055)), "rubber")
    Ms = wall(ox0 + 0.110, oy - 0.008, oz1 - 0.108)
    P.put(bm_lathe([(0.068, 0), (0.086, 0), (0.084, 0.018), (0.072, 0.018)], 44), "markblack", Ms)
    P.put(bm_lathe([(0, 0.004), (0.040, 0.0035), (0.071, 0.001), (0, 0)], 40), "screen", Ms)
    pts = [(-0.056 + 0.112 * k / 26, 0.026 * sin(2 * pi * k / 13) * (1 - 0.3 * (k / 26))) for k in range(27)]
    for a, b in zip(pts, pts[1:]):
        rod(P, Ms @ Vector((*a, 0.0044)), Ms @ Vector((*b, 0.0044)), 0.0016, "trace", 6)
    for i in range(3):
        for j in range(2):
            q = wall(ox0 + 0.226 + 0.030 * i, oy - 0.008, oz1 - 0.052 - 0.056 * j)
            P.put(bm_lathe([(0, 0), (0.012, 0), (0.010, 0.014), (0, 0.014)], 16), "markblack", q)
            P.put(bm_box(0.002, 0.009, 0.002, M=R(40 * i - 50 * j, "Z") @ T(0, 0.004, 0.0145)), "enamel", q)
    for i in range(5):
        P.put(bm_lathe([(0, 0), (0.010, 0), (0.010, 0.012), (0.004, 0.014), (0, 0.014)], 16), "brass", wall(ox0 + 0.050 + 0.052 * i, oy - 0.008, oz0 + 0.040))
    tube(P, [(ox0 + 0.206, oy - 0.018, oz0 + 0.040), (ox0 + 0.206, oy - 0.090, oz0 + 0.020), (-0.560, -0.200, z + 0.010), (-0.380, -0.250, z + 0.010)], 0.004, "rubber", bend=0.030, segs=8, weld=False)
    rod(P, (-0.385, -0.248, z + 0.010), (-0.300, -0.275, z + 0.022), 0.006, "markblack")
    # bench supply with two meters
    bx0, bx1 = -0.540, -0.270
    box(P, bx0, bx1, -0.010, 0.190, 0.872, 1.060, "paint_blue")
    for x in (bx0 + 0.03, bx1 - 0.03):
        box(P, x - 0.012, x + 0.012, 0.010, 0.170, z - 0.0005, 0.873, "rubber")
    for k in range(2):
        Md = wall(bx0 + 0.075 + 0.120 * k, -0.018, 1.000)
        P.put(bm_box(0.096, 0.080, 0.018, M=T(0, 0, 0)), "markblack", Md)
        P.put(bm_box(0.084, 0.052, 0.002, M=T(0, 0.008, 0.0095)), "dialface", Md)
        P.put(bm_box(0.002, 0.044, 0.002, M=T(0, -0.014, 0.0110) @ R(30 - 55 * k, "Z") @ T(0, 0.020, 0)), "paint_red", Md)
        P.put(bm_lathe([(0, 0), (0.015, 0), (0.012, 0.016), (0, 0.016)], 18), "markblack", wall(bx0 + 0.075 + 0.120 * k, -0.010, 0.920))
        P.put(bm_lathe([(0, 0), (0.008, 0), (0.008, 0.016), (0, 0.018)], 14), "paint_red" if k else "steeldark", wall(bx0 + 0.120 + 0.028 * k, -0.010, 0.900))
    # soldering station
    sx, sy = 0.070, -0.010
    box(P, sx - 0.070, sx + 0.070, sy - 0.040, sy + 0.080, z, z + 0.080, "paint_red")
    P.put(bm_lathe([(0, 0), (0.018, 0), (0.015, 0.016), (0, 0.016)], 20), "markblack", wall(sx - 0.025, sy - 0.040, z + 0.040))
    P.put(bm_cyl(0.006, 0.006, 12, M=T(sx + 0.035, sy - 0.042, z + 0.050) @ AX("Y")), "fx_glow")
    P.put(bm_box(0.090, 0.070, 0.010, M=T(sx, sy - 0.130, z + 0.008)), "steeldark")
    P.put(bm_helix(0.014, 0.0022, 7, 0.080, M=T(sx, sy - 0.120, z + 0.014) @ R(38, "X")), "steel")
    q = T(sx, sy - 0.120, z + 0.014) @ R(38, "X")
    P.put(bm_lathe([(0, -0.005), (0.004, 0.004), (0.004, 0.072), (0.0125, 0.076), (0.013, 0.150), (0.008, 0.160), (0, 0.160)], 16), "clothblue", q)
    e = q @ Vector((0, 0, 0.158))
    tube(P, [e, e + Vector((0, -0.030, 0.030)), (sx + 0.095, sy - 0.120, z + 0.070), (sx + 0.095, sy + 0.030, z + 0.030), (sx + 0.066, sy + 0.030, z + 0.030)], 0.0045, "rubber", bend=0.030, segs=8, weld=False)
    P.put(bm_lathe([(0, 0), (0.026, 0), (0.028, 0.014), (0.022, 0.018), (0, 0.014)], 22), "brass", T(sx - 0.115, sy - 0.130, z + 0.004))
    # boards in work, valves
    board(P, T(-0.250, -0.270, z + 0.004) @ R(8, "Z"), 0.180, 0.130)
    board(P, T(-0.560, -0.310, z + 0.004) @ R(-6, "Z"), 0.220, 0.120, 31)
    board(P, T(-0.810, -0.260, z + 0.004) @ R(4, "Z"), 0.120, 0.160, 57)
    for k in range(3):
        x = -0.060 + 0.050 * k
        P.put(bm_lathe([(0, 0), (0.015, 0), (0.015, 0.016), (0.0165, 0.022), (0.0165, 0.052), (0.008, 0.066), (0, 0.070)], 20), "ware", T(x, -0.370, z + 0.004))
        P.put(bm_lathe([(0, -0.0006), (0.0156, -0.0006), (0.0156, 0.016), (0, 0.016)], 20), "markblack", T(x, -0.370, z + 0.004))
    lamp(P, (-0.200, 0.180, 1.200), (-0.140, 0.080, 1.330), (-0.260, -0.090, 1.360), (-0.05, -0.35, -1))
    # coil winder
    x, zc, paint = 0.500, 1.120, "paint_green2"
    box(P, x - 0.220, x + 0.220, -0.300, 0.250, z - 0.001, z + 0.020, paint)
    for sx_ in (-1, 1):
        for y in (-0.270, 0.220):
            nut(P, (x + sx_ * 0.195, y, z + 0.020), af=0.018, h=0.011)
    P.put(bm_prism([(x - 0.095, z + 0.019), (x + 0.095, z + 0.019), (x + 0.082, zc + 0.030)] + arc(x, zc + 0.010, 0.080, 15, 165, 14) + [(x - 0.082, zc + 0.030)], 0.020, 0.235, M=XZ(0)), paint)
    bearing_cap(P, 0.235, 1, zc=zc, x=x, r=0.024, ro=0.060, t=0.022, mat=paint, n=5, nipple=False)
    bearing_cap(P, 0.020, -1, zc=zc, x=x, r=0.024, ro=0.060, t=0.022, mat=paint, n=5, nipple=False)
    box(P, x - 0.058, x + 0.058, 0.014, 0.022, 0.920, 0.985, "markblack")                  # turns counter
    for k in range(4):
        box(P, x - 0.050 + 0.026 * k, x - 0.028 + 0.026 * k, 0.0115, 0.0145, 0.934, 0.970, "dialface")
        box(P, x - 0.042 + 0.026 * k, x - 0.037 + 0.026 * k, 0.0100, 0.0120, 0.940, 0.964, "markblack")
    yb = 0.385
    belt(P, (x, AXZ), 0.110, (x, zc), 0.080, yb, w=0.034)
    belt_guard(P, (x, AXZ), 0.112, (x, zc), 0.082, 0.350, 0.418)
    bearing_stand(P, x, 0.312, AXZ, 0.0, 0.085, 0.050, 0.050, paint)
    box(P, x - 0.030, x + 0.030, 0.410, 0.418, 0, 0.366, "paint_yellow_guard")
    for s in (-1, 1):
        box(P, *sorted((x + s * 0.106, x + s * 0.140)), 0.262, 0.360, z - 0.035, z - 0.010, "paint_yellow_guard")
    # mast with the supply spool, tension pulleys, guide on its traverse screw
    mx, ys, zs = 0.800, -0.105, 1.560
    P.put(bm_cyl(0.016, 0.760, 20, M=T(mx, 0.060, z + 0.380)), "steel")
    P.put(bm_lathe([(0, z), (0.050, z), (0.050, z + 0.012), (0.026, z + 0.020), (0.024, z + 0.050), (0, z + 0.050)], 28), "iron", T(mx, 0.060, 0))
    box(P, mx - 0.024, mx + 0.024, 0.030, 0.090, zs - 0.030, zs + 0.030, "iron")
    P.put(bm_lathe([(0.0105, 0), (0.024, 0), (0.024, 0.030), (0.0105, 0.030)], 22), "iron", T(mx, 0.032, zs) @ AX("-Y"))
    p1 = Vector((0.700, ys, 1.290))
    flat(P, (mx, 0.050, 1.290), (p1.x, 0.050, 1.290), 0.022, 0.010, (0, 1, 0), "steeldark")
    rod(P, (p1.x, 0.054, p1.z), (p1.x, ys - 0.012, p1.z), 0.006, "steel")
    P.put(bm_lathe([(0.0, -0.010), (0.030, -0.010), (0.024, 0), (0.030, 0.010), (0, 0.010)], 28), "brass", T(*p1) @ AX("Y"))
    g = Vector((0.640, ys, 1.140))
    rod(P, (g.x, 0.030, 1.080), (g.x, -0.230, 1.080), 0.007, "steel", 14)
    box(P, g.x - 0.018, g.x + 0.018, -0.245, -0.228, z + 0.019, 1.100, "iron")
    box(P, g.x - 0.018, g.x + 0.018, 0.026, 0.042, z + 0.019, 1.100, "iron")
    box(P, g.x - 0.014, g.x + 0.014, ys - 0.016, ys + 0.016, 1.066, 1.094, "brass")
    rod(P, (g.x, ys, 1.090), tuple(g), 0.0045, "steel")
    P.put(ring(0.008, 0.004, 0.006, 16), "porcelain", T(*g) @ AX("X"))
    for a, b in (((mx - 0.052, ys, zs - 0.020), (p1.x + 0.022, ys, p1.z + 0.016)), ((p1.x - 0.022, ys, p1.z - 0.012), tuple(g)), (tuple(g), (x + 0.040, ys, zc + 0.068))):
        rod(P, a, b, 0.0016, "copper", 6)
    # finished coils, motor cores under the bench
    for k in range(3):
        c = T(0.350 + 0.004 * k, -0.360, z + 0.0125 + 0.0245 * k)
        P.put(ring(0.044, 0.022, 0.018, 32), "winding", c)
        for s in (-1, 1):
            P.put(ring(0.047, 0.020, 0.003, 32), "paper", c @ T(0, 0, s * 0.0105))
    drawers(P, -0.900, -0.460, -0.400, 0.220, 0.2005, 0.815, 6, "paint_grey2")
    crate(P, -0.360, 0.120, -0.360, 0.100, 0.202, 0.200)
    for k in range(6):
        c = T(-0.270 + 0.150 * (k % 3), -0.240 + 0.210 * (k // 3), 0.2155)
        P.put(ring(0.062, 0.030, 0.090, 28), "steeldark" if k % 2 else "winding", c @ T(0, 0, 0.0455))
        P.put(bm_cyl(0.012, 0.130, 14, M=c @ T(0, 0, 0.0655)), "steel")
        P.put(ring(0.031, 0.011, 0.020, 24), "leather", c @ T(0, 0, 0.0455))
    ob = finish(P)
    F = Part("FeSpin_x1.375_Winder")
    F.put(bm_lathe([(0, -0.200), (0.010, -0.200), (0.010, -0.060), (0.023, -0.055), (0.023, 0.420), (0, 0.420)], 24), "steel", AX("Y"))
    F.put(bm_lathe([(0, -0.050), (0.092, -0.050), (0.094, -0.046), (0.094, -0.036), (0, -0.036)], 44), "steel", AX("Y"))
    for k in range(3):
        F.put(bm_box(0.012, 0.002, 0.056, M=R(120 * k, "Y") @ T(0, -0.0505, 0.060)), "soot")
    for y0, y1 in ((-0.066, -0.060), (-0.156, -0.150)):
        F.put(bm_lathe([(0.009, y0), (0.085, y0), (0.085, y1), (0.009, y1)], 40), "leather", AX("Y"))
    F.put(bm_cyl(0.066, 0.086, 44, M=T(0, -0.108, 0) @ AX("Y")), "winding")
    F.put(bm_lathe([(0.009, -0.178), (0.026, -0.178), (0.030, -0.157), (0.009, -0.157)], 24), "steeldark", AX("Y"))
    F.put(bm_cyl(0.006, 0.070, 12, M=T(0, -0.170, 0) @ AX("X")), "steel")
    pulley(F, 0.080, 0.040, yb, bore=0.022)
    hex_nut(F, "bolt", T(0, 0.418, 0) @ AX("Y"), af=0.032, h=0.012)
    F.build(origin=(x, 0, zc), parent=ob, bevel=0.001)
    F = Part("FeSpin_x1.4_WireSpool")
    F.put(bm_lathe([(0, -0.170), (0.010, -0.170), (0.010, 0.050), (0, 0.050)], 18), "steel", AX("Y"))
    for y0, y1 in ((-0.066, -0.060), (-0.150, -0.144)):
        F.put(bm_lathe([(0.009, y0), (0.078, y0), (0.078, y1), (0.009, y1)], 40), "steeldark", AX("Y"))
        for k in range(5):
            F.put(bm_cyl(0.012, 0.0015, 14, M=R(72 * k, "Y") @ T(0, y0 - 0.0004, 0.034) @ AX("Y")), "soot")
    F.put(bm_cyl(0.056, 0.080, 40, M=T(0, -0.105, 0) @ AX("Y")), "copper")
    hex_nut(F, "bolt", T(0, -0.150, 0) @ AX("-Y"), af=0.026, h=0.012)
    F.build(origin=(mx, 0, zs), parent=ob, bevel=0.001)

    def dp(F):
        pulley(F, 0.110, 0.040, yb, bore=0.05)
    drive(ob, x, 0.270, dp)
    return ob


# =============================================================================================== robotics
def build_robotics():
    """Oficina de Robotica: the socket shaft turns the work positioner through a worm box under the bench, with a drone being
    assembled on it; an articulated arm welds over it; control cabinet with screen, turret on its tripod, spare arms."""
    materials()
    P = Part("feM_Robotics_Base")
    z = 0.860
    bench(P, -0.980, 0.980, -0.440, 0.280, z, top="steeldark")
    hazard_edge(P, -0.97, 0.97, -0.4415, z - 0.022, 0.022)
    # worm box under the bench
    wx, wy, paint = 0.500, -0.090, "paint_green2"
    box(P, wx - 0.095, wx + 0.095, wy - 0.095, wy + 0.095, AXZ - 0.095, AXZ + 0.095, paint)
    P.put(bm_frustum(0.110, 0.110, 0.085, 0.085, 0.200, AXZ - 0.094, cx=wx, cy=wy), paint)
    bearing_cap(P, wy + 0.095, 1, zc=AXZ, x=wx, ro=0.088, mat=paint)
    blind_cap(P, wx, wy - 0.095, AXZ, -1, r=0.070, t=0.020, mat=paint, n=6)
    P.put(bm_lathe([(0.027, AXZ + 0.094), (0.070, AXZ + 0.094), (0.070, AXZ + 0.110), (0.040, AXZ + 0.126), (0.027, AXZ + 0.126)], 32), paint, T(wx, wy, 0))
    bolts_ring(P, T(wx, wy, AXZ + 0.110), 0.057, 6, 0.013)
    bearing_stand(P, wx, 0.330, AXZ, 0.0, 0.085, 0.050, 0.050, paint)
    P.put(bm_lathe([(0.027, z - 0.040), (0.100, z - 0.040), (0.100, z + 0.012), (0.086, z + 0.024), (0.027, z + 0.024)], 40), "iron", T(wx, wy, 0))
    bolts_ring(P, T(wx, wy, z + 0.020), 0.076, 8, 0.012)
    # arm: pedestal, shoulder, upper arm, elbow, forearm, wrist, torch
    ax, ay = -0.120, 0.060
    arm = "paint_yellow"
    P.put(bm_lathe([(0, z), (0.140, z), (0.140, z + 0.020), (0.112, z + 0.030), (0.105, z + 0.090), (0.118, z + 0.100), (0.118, z + 0.122), (0, z + 0.122)], 48), "iron", T(ax, ay, 0))
    bolts_ring(P, T(ax, ay, z + 0.020), 0.127, 8, 0.018)
    S0, S1, S2 = Vector((ax, ay, z + 0.250)), Vector((ax + 0.020, ay - 0.010, z + 0.620)), Vector((0.385, -0.070, z + 0.600))
    d = Vector((S2.x - ax, S2.y - ay, 0)).normalized()                                # plane of the arm
    sd = Vector((-d.y, d.x, 0))
    S1 = S0 + d * -0.060 + Vector((0, 0, 0.370))
    Ma = Matrix((d, sd, Vector((0, 0, 1)))).transposed().to_4x4()
    Ma.translation = Vector((ax, ay, 0))
    P.put(bm_lathe([(0, z + 0.121), (0.108, z + 0.121), (0.108, z + 0.160), (0.090, z + 0.172), (0, z + 0.172)], 44), arm, T(ax, ay, 0))
    for s in (-1, 1):
        P.put(bm_prism(hull([(0, z + 0.250, 0.064), (-0.060, z + 0.180, 0.030), (0.070, z + 0.180, 0.030)]), *sorted((s * 0.050, s * 0.082)), M=XZ(0)), arm, Ma)

    def joint(c, r, w, mat="steeldark", cap=arm):
        M = T(*c) @ look(sd)
        P.put(bm_cyl(r, w, 32, M=M), mat)
        for s in (-1, 1):
            q = M @ T(0, 0, s * w / 2) @ (B.I4 if s > 0 else R(180, "X"))
            P.put(bm_lathe([(0, 0), (r * 0.86, 0), (r * 0.80, 0.010), (r * 0.30, 0.014), (0, 0.014)], 28), cap, q)
            bolts_ring(P, q @ T(0, 0, 0.008), r * 0.62, 6, 0.010, small=True)
    joint(S0, 0.058, 0.180)

    def beam_(a, b, w0, w1, t, mat=arm):
        dd = b - a
        x = dd.normalized()
        y = sd
        zz = x.cross(y)
        M = Matrix((zz, y, x)).transposed().to_4x4()
        M.translation = a
        P.put(loft(rect(0, 0, w0, t, 0), rect(0, 0, w1, t, dd.length)), mat, M)
        return M
    M1 = beam_(S0, S1, 0.050, 0.040, 0.036)
    for s in (-1, 1):
        P.put(bm_box(0.030, 0.004, 0.220, M=T(0, s * 0.037, 0.190)), "steeldark", M1)
    joint(S1, 0.052, 0.130)
    el = S1 + (S2 - S1).normalized() * 0.020 + Vector((0, 0, 0.030))
    M2 = beam_(S1 - (S2 - S1).normalized() * 0.110, S2, 0.046, 0.030, 0.034)
    P.put(bm_lathe([(0, 0), (0.036, 0), (0.038, 0.004), (0.038, 0.090), (0.030, 0.100), (0, 0.100)], 28), "paint_blue", T(*(S1 - (S2 - S1).normalized() * 0.100)) @ look(-(S2 - S1)))
    joint(S2, 0.036, 0.086)
    wr = S2 + Vector((0.040, -0.004, -0.090))
    seg(P, S2, wr, 0.024, "steeldark", 24)
    P.put(bm_lathe([(0, -0.012), (0.034, -0.012), (0.036, 0.006), (0.030, 0.016), (0, 0.016)], 28), "steel", T(*wr) @ look(wr - S2))
    tip = wr + Vector((0.040, -0.006, -0.105))
    seg(P, wr, wr + (tip - wr) * 0.75, 0.012, "copper", 18)
    seg(P, wr + (tip - wr) * 0.70, tip, 0.0065, "brass", 14)
    seg(P, tip, tip + (tip - wr).normalized() * 0.018, 0.0018, "steel", 8)
    tube(P, [Vector((ax, ay, z + 0.140)) - d * 0.095, Vector((ax, ay, z + 0.200)) - d * 0.150, S1 - d * 0.150 + Vector((0, 0, -0.080)), S1 - d * 0.040 + Vector((0, 0, 0.130)),
             S2 + Vector((-0.060, 0, 0.110)), wr + Vector((0.030, 0, 0.040))], 0.011, "rubber", bend=0.070, segs=12, weld=False)
    q = S1 + (S2 - S1) * 0.45
    rod(P, q, q + Vector((0, 0, 0.115)), 0.006, "steeldark")
    # control cabinet with screen
    cx0, cx1, cy0, cy1 = -0.950, -0.560, -0.060, 0.230
    box(P, cx0, cx1, cy0, cy1, z - 0.0005, 1.500, "paint_grey2")
    box(P, cx0 + 0.010, cx1 - 0.010, cy0 - 0.010, cy0 + 0.002, z + 0.012, 1.490, "paint_grey2")
    box(P, cx0 + 0.045, cx1 - 0.045, cy0 - 0.018, cy0 - 0.009, 1.200, 1.455, "markblack")
    box(P, cx0 + 0.060, cx1 - 0.060, cy0 - 0.0195, cy0 - 0.017, 1.215, 1.440, "screen")
    for k in range(7):
        w = (0.180, 0.110, 0.150, 0.070, 0.200, 0.130, 0.090)[k]
        box(P, cx0 + 0.072, cx0 + 0.072 + w, cy0 - 0.0208, cy0 - 0.0190, 1.414 - 0.027 * k, 1.420 - 0.027 * k, "trace")
    for i in range(5):
        for j in range(2):
            m = ("paint_red", "mark_green", "enamel", "paint_yellow", "enamel")[(i + j) % 5]
            P.put(bm_lathe([(0, 0), (0.012, 0), (0.012, 0.007), (0, 0.009)], 16), m, wall(cx0 + 0.070 + 0.062 * i, cy0 - 0.010, 1.150 - 0.045 * j))
    P.put(bm_lathe([(0, 0), (0.014, 0), (0.014, 0.012), (0.030, 0.018), (0.030, 0.030), (0, 0.036)], 24), "paint_red", wall(cx1 - 0.060, cy0 - 0.010, 1.030))
    for k in range(5):
        box(P, cx0 + 0.050, cx0 + 0.230, cy0 - 0.0135, cy0 - 0.0095, 0.920 + 0.022 * k, 0.930 + 0.022 * k, "soot")
    P.put(bm_cyl(0.012, 0.060, 16, M=T(cx0 + 0.060, 0.090, 1.528)), "steel")
    for k, m in enumerate(("mark_green", "paint_yellow", "paint_red")):
        P.put(bm_cyl(0.022, 0.036, 22, M=T(cx0 + 0.060, 0.090, 1.576 + 0.038 * k)), m)
    P.put(bm_cyl(0.024, 0.008, 22, M=T(cx0 + 0.060, 0.090, 1.6735)), "markblack")
    tube(P, [(cx1 - 0.004, 0.150, z + 0.060), (cx1 + 0.090, 0.170, z + 0.060), (ax - 0.090, ay + 0.050, z + 0.060)], 0.014, "rubber", bend=0.040, segs=12, weld=False)
    # teach pendant on the bench
    M = T(-0.420, -0.300, z) @ R(14, "Z")
    P.put(bm_box(0.200, 0.120, 0.026, M=T(0, 0, 0.0128)), "paint_yellow", M)
    P.put(bm_box(0.090, 0.070, 0.002, M=T(-0.040, 0.010, 0.0265)), "screen", M)
    for i in range(3):
        for j in range(3):
            P.put(bm_box(0.012, 0.012, 0.005, M=T(0.036 + 0.020 * i, -0.018 + 0.022 * j, 0.0275)), "enamel" if (i, j) != (2, 2) else "paint_red", M)
    tube(P, [M @ Vector((-0.095, 0, 0.012)), M @ Vector((-0.170, 0.020, 0.012)), (-0.640, -0.170, z + 0.012), (-0.640, cy0 + 0.004, z + 0.030)], 0.006, "rubber", bend=0.040, segs=8, weld=False)
    # turret on its tripod (left front)
    tx, ty, tz = -0.780, -0.255, z + 0.190
    for k in range(3):
        q = Vector((tx, ty, tz - 0.040))
        e = Vector((tx, ty, z + 0.004)) + R(120 * k + 90, "Z") @ Vector((0.120, 0, 0))
        rod(P, q, e, 0.009, "steeldark", 12)
        ball(P, e + Vector((0, 0, 0.006)), 0.012, "rubber", 14)
    P.put(bm_lathe([(0, tz - 0.060), (0.030, tz - 0.060), (0.034, tz - 0.030), (0.050, tz - 0.020), (0.050, tz - 0.004), (0, tz - 0.004)], 28), "steeldark", T(tx, ty, 0))
    M = T(tx, ty, tz) @ R(-62, "Z")
    P.put(bm_box(0.150, 0.090, 0.090, M=T(0.0, 0, 0.040)), "paint_green2", M)
    P.put(bm_box(0.060, 0.070, 0.060, M=T(-0.030, 0.076, 0.030)), "paint_green2", M)
    for s in (-1, 1):
        P.put(bm_cyl(0.009, 0.170, 14, M=T(0.150, s * 0.020, 0.040) @ AX("X")), "steeldark", M)
        P.put(bm_cyl(0.013, 0.040, 14, M=T(0.100, s * 0.020, 0.040) @ AX("X")), "steel", M)
    P.put(bm_cyl(0.017, 0.030, 22, M=T(0.085, 0, 0.076) @ AX("X")), "markblack", M)
    P.put(bm_cyl(0.013, 0.004, 20, M=T(0.101, 0, 0.076) @ AX("X")), "fluid_r", M)
    # right back: parts wall
    pegboard(P, 0.660, 0.950, 0.245, 1.000, 1.800, mat="paint_grey2", foot=z)
    hang(P, 0.700, 0.245, 1.755, "wdp", 0.080)
    for x in (0.690, 0.920):
        flat(P, (x, 0.246, 1.200), (x, 0.130, 1.268), 0.022, 0.005, (1, 0, 0), "frame")
    box(P, 0.655, 0.955, 0.100, 0.246, 1.268, 1.280, "frame")
    bins(P, 0.665, 0.100, 1.2795, 2, w=0.140, d=0.140, h=0.090)
    board(P, wall(0.805, 0.2445, 1.450), 0.200, 0.120, 11)
    lamp(P, (0.880, 0.120, z), (0.900, 0.060, 1.030), (0.905, -0.040, 1.170), (-0.6, 0.1, -1))
    # under the bench: servo crates, spare forearm
    drawers(P, -0.900, -0.460, -0.400, 0.220, 0.2005, 0.815, 4, "paint_blue")
    crate(P, -0.360, 0.180, -0.360, 0.100, 0.202, 0.200)
    for k in range(3):
        c = T(-0.090, -0.250 + 0.120 * k, 0.2535) @ R(5 * (k - 1), "Z") @ AX("X")
        P.put(bm_lathe([(0, -0.190), (0.040, -0.190), (0.042, -0.180), (0.042, 0.060), (0.026, 0.080), (0.026, 0.180), (0.036, 0.186), (0.036, 0.200), (0, 0.200)], 28), ("paint_yellow", "steeldark", "paint_blue")[k], c)
        P.put(bm_cyl(0.012, 0.050, 16, M=c @ T(0, 0, 0.220)), "steel")
    ob = finish(P)
    # positioner with the drone
    F = Part("FeSpin_x0.2_Positioner")
    zt = 1.010
    F.put(bm_lathe([(0, 0.600 - zt), (0.026, 0.600 - zt), (0.026, -0.030), (0.060, -0.022), (0.150, -0.014), (0.156, -0.010), (0.156, 0), (0, 0)], 48), "steel")
    for k in range(4):
        F.put(bm_box(0.120, 0.010, 0.0014, M=R(45 + 90 * k, "Z") @ T(0.085, 0, 0.0002)), "soot")
    for k in range(4):                                                                # clamps under the hull
        q = R(90 * k, "Z")
        F.put(bm_box(0.020, 0.028, 0.040, M=q @ T(0.066, 0, 0.0195)), "iron")
        nut(F, tuple(q @ Vector((0.108, 0, 0.0))), af=0.016, h=0.010)
        F.put(bm_box(0.052, 0.022, 0.008, M=q @ T(0.090, 0, 0.0040)), "iron")
    F.put(loft(rect(0, 0, 0.090, 0.058, 0.038), rect(0, 0, 0.104, 0.070, 0.066)), "paint_grey2")
    F.put(loft(rect(0, 0, 0.104, 0.070, 0.0655), rect(0, 0, 0.070, 0.045, 0.098)), "paint_grey2")
    F.put(bm_box(0.080, 0.050, 0.004, M=T(0, 0, 0.0995)), "pcb")
    for k in range(5):
        F.put(bm_box(0.012, 0.010, 0.007, M=T(-0.028 + 0.014 * k, 0.010 * (-1) ** k, 0.1045)), "markblack" if k % 2 else "steel")
    F.put(bm_lathe([(0, 0), (0.022, 0), (0.022, 0.012), (0.016, 0.018), (0, 0.018)], 24), "markblack", T(0.100, 0, 0.058) @ AX("X"))
    F.put(bm_cyl(0.014, 0.003, 20, M=T(0.1185, 0, 0.058) @ AX("X")), "ware")
    for k in range(4):
        q = R(45 + 90 * k, "Z")
        a, b = q @ Vector((0.060, 0, 0.070)), q @ Vector((0.215, 0, 0.082))
        flat(F, a, b, 0.026, 0.014, (0, 0, 1), "steeldark")
        F.put(bm_lathe([(0, 0.070), (0.020, 0.070), (0.022, 0.074), (0.022, 0.100), (0.016, 0.106), (0.006, 0.106), (0.006, 0.120), (0, 0.120)], 22), "paint_red" if k % 2 else "paint_blue", T(b.x, b.y, 0))
        F.put(bm_lathe([(0.082, 0.096), (0.088, 0.096), (0.088, 0.116), (0.082, 0.116)], 36), "markblack", T(b.x, b.y, 0))
        F.put(bm_box(0.160, 0.013, 0.003, M=T(b.x, b.y, 0.114) @ R(35 * k, "Z") @ R(12, "X")), "markblack")
        for j in range(3):
            qq = T(b.x, b.y, 0.098) @ R(120 * j + 20, "Z")
            F.put(bm_box(0.066, 0.005, 0.004, M=qq @ T(0.052, 0, 0.0)), "steeldark")
    spin(None, F, (wx, wy, zt), UPRIGHT, ob, 0.001)
    drive(ob, wx, -0.030)
    return ob


BUILDERS = {"feM_Kiln": build_kiln, "feM_Loom": build_loom, "feM_Refinery": build_refinery, "feM_Lab": build_lab, "feM_Kitchen": build_kitchen,
            "feM_Electronics": build_electronics, "feM_Robotics": build_robotics}

SPEC = {
    "feM_Kiln": dict(cells=WIDE2),
    "feM_Loom": dict(cells=WIDE2, names=["FeSpin_DriveShaft", "FeSpin_CrankShaft", "FeRock_1", "FeRockPin_1", "FeRockEnd_1", "FeRockRod_1"], ports=socket(0.5),
                     ok=[("DriveShaft", "static", about_y(0.5, AXZ, 0.075)), ("DriveShaft", "CrankShaft", None), ("CrankShaft", "static", about_x(0.300, AXZ, 0.040)), ("RockRod", "CrankShaft|Rock_1", None),
                         ("Rock_1", "static", lambda p: about_x(-0.030, 0.120, 0.040)(p) or (abs(p.x) < 0.62 and 0.93 < p.z < 1.03)), ("WarpBeam", "static", lambda p: about_x(0.375, 0.760, 0.030)(p) or (abs(p.x) < 0.6 and p.y > 0.42)),
                         ("ClothRoll", "static", lambda p: about_x(-0.300, 0.640, 0.030)(p) or (abs(p.x) < 0.6 and p.y < -0.36))]),
    "feM_Refinery": dict(cells=WIDE3, names=["FeSpin_PumpCrank"] + LINKS(1), ports=socket(0.0),
                         ok=[("PumpCrank", "static", about_y(0, AXZ, 0.075)), ("Conrod", "PumpCrank", None), ("Conrod", "Crosshead", None), ("Crosshead", "static", lambda p: p.x < -0.40 or abs(p.z - AXZ) > 0.040)]),
    "feM_Lab": dict(cells=WIDE3, names=["FeSpin_DriveShaft", "FeSpin_x0.5_PressCrank"] + LINKS(1), ports=socket(0.0),
                    ok=[("DriveShaft", "static", about_y(0, AXZ, 0.088)), ("PressCrank", "static", lambda p: about_y(0, 1.450, 0.032)(p) or about_y(0, 1.450, 0.168, 0.35, 0.42)(p)),
                        ("Conrod", "PressCrank", None), ("Conrod", "Crosshead", None), ("Crosshead", "static", about_z(0, -0.110, 0.024)), ("Rotor", "static", about_z(1.120, -0.110, 0.020))]),
    "feM_Kitchen": dict(names=["FeSpin_DriveShaft"], ports=socket(0.0),
                        ok=[("DriveShaft", "static", about_y(0, AXZ, 0.075)), ("Stirrer", "static", lambda p: about_z(0, -0.130, 0.030)(p) and p.z > 0.82 or 0.68 < p.z < 0.72)]),
    "feM_Electronics": dict(cells=WIDE2, names=["FeSpin_DriveShaft"], ports=socket(0.5),
                            ok=[("DriveShaft", "static", about_y(0.5, AXZ, 0.118)), ("Winder", "static", lambda p: about_y(0.5, 1.120, 0.030)(p) or about_y(0.5, 1.120, 0.088, 0.36, 0.41)(p) or (p.x > 0.52 and abs(p.y + 0.105) < 0.01)),
                                ("WireSpool", "static", lambda p: about_y(0.8, 1.560, 0.026)(p) or abs(p.y + 0.105) < 0.004)]),
    "feM_Robotics": dict(cells=WIDE2, names=["FeSpin_DriveShaft"], ports=socket(0.5),
                         ok=[("DriveShaft", "static", about_y(0.5, AXZ, 0.075)), ("Positioner", "static", about_z(0.5, -0.090, 0.030)), ("Positioner", "DriveShaft", None)]),
}


if __name__ == "__main__":
    run(BUILDERS, "Art/feHD2/build_shops2.py")
