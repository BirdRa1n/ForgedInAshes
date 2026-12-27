"""Batch "Esteiras e itens", part 2: what stands beside the belts. Belt storage, vault, chute, depot, funnel, mechanical
arm and deployer, rebuilt from code to the standard of the Steam Engine (README.md).

    blender -b --factory-startup --python Art/feHD2/build_logistics.py -- [block ...] [--out dir]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from belt_common import *  # noqa: E402,F401,F403
from belt_common import B, W, E, C  # noqa: E402
from build_belts import ALONG_X, UPRIGHT, SIDES, leg_angle  # noqa: E402

FACES = ((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))


def face(P, k):
    """Frame of side k (0 front, 1 +X, 2 back, 3 -X): written as if it were the front (-Y)."""
    return Sub(P, R(90 * k, "Z"))


def nut(P, p, d="Z", af=0.016, h=0.009):
    hex_nut(P, "bolt", T(*p) @ AX(d), af=af, h=h, washer=False)


# =============================================================================================== belt storage
def build_crate():
    """Armazem de Esteira: riveted iron bin with a belt port on each of its four sides and a hinged lid."""
    materials()
    P = Part("feBeltCrate_Base")
    w, z0, z1, paint = 0.430, 0.050, 0.800, "paint_green2"
    box(P, -w, w, -w, w, z0, z0 + 0.02, "frame")
    for k in range(4):
        Q = face(P, k)
        h = 0.1895                                                                   # wall round the port
        box(Q, -w, w, -w, -w + 0.012, z0, 0.1305, paint)
        box(Q, -w, w, -w, -w + 0.012, 0.3695, z1, paint)
        for s in (-1, 1):
            box(Q, *sorted((s * h, s * w)), -w, -w + 0.012, 0.1305, 0.3695, paint)
        belt_port(Q, (0, -0.5, BP_Z), (0, -1, 0), 0.110, "in")
        for x in (-0.255, 0.0, 0.255):                                               # pressed swages over the port
            a, b = 0.440, 0.740
            Q.put(loft([(x - 0.040, -w + 0.001, a), (x + 0.040, -w + 0.001, a), (x + 0.040, -w + 0.001, b), (x - 0.040, -w + 0.001, b)],
                       [(x - 0.024, -w - 0.012, a + 0.02), (x + 0.024, -w - 0.012, a + 0.02), (x + 0.024, -w - 0.012, b - 0.02), (x - 0.024, -w - 0.012, b - 0.02)]), paint)
        box(Q, -w, w, -w - 0.013, -w, 0.408, 0.432, "frame")                          # hoop
        rivet_row(Q, (-0.38, -w - 0.013, 0.420), (0.38, -w - 0.013, 0.420), 9, (0, -1, 0), r=0.007)
        for s in (-1, 1):                                                            # corner angle
            box(Q, *sorted((s * (w - 0.050), s * (w + 0.010))), -w - 0.010, -w, 0.0, z1, "frame")
            rivet_row(Q, (s * (w - 0.022), -w - 0.010, 0.10), (s * (w - 0.022), -w - 0.010, 0.76), 8, (0, -1, 0), r=0.007)
        box(Q, -w - 0.016, w + 0.016, -w - 0.022, -w, z1 - 0.028, z1, "frame")
        # leg pad
        box(Q, -w - 0.016, -w + 0.070, -w - 0.016, -w + 0.070, 0, 0.012, "frame")
    # lid: raised panel, hinges at the back, hasp and lift handles
    box(P, -0.440, 0.440, -0.440, 0.440, z1 + 0.002, z1 + 0.022, paint)
    P.put(loft(rect(0, 0, 0.375, 0.375, z1 + 0.021), rect(0, 0, 0.345, 0.345, z1 + 0.042)), paint)
    for k in range(4):
        rivet_row(face(P, k), (-0.40, -0.412, z1 + 0.022), (0.40, -0.412, z1 + 0.022), 10, (0, 0, 1), r=0.006)
    for s in (-1, 1):
        x = s * 0.270
        P.put(bm_cyl(0.013, 0.120, 16, M=T(x, 0.453, z1 + 0.004) @ AX("X")), "steel")
        for q in (-0.046, 0.0, 0.046):
            P.put(bm_cyl(0.018, 0.026, 16, M=T(x + q, 0.453, z1 + 0.004) @ AX("X")), "steeldark")
        flat(P, (x, 0.450, z1 + 0.026), (x, 0.250, z1 + 0.026), 0.050, 0.008, (0, 0, 1), "steeldark")
        box(P, x - 0.025, x + 0.025, 0.225, 0.300, z1 + 0.026, z1 + 0.048, "steeldark")
        for y in (0.245, 0.280):
            nut(P, (x, y, z1 + 0.048))
        for q in (-0.050, 0.050):                                                    # handle on the front half
            P.put(bm_cyl(0.007, 0.036, 10, M=T(s * 0.200 + q, -0.240, z1 + 0.058)), "steel")
            P.put(bm_cyl(0.016, 0.005, 16, M=T(s * 0.200 + q, -0.240, z1 + 0.044)), "steeldark")
        rod(P, (s * 0.200 - 0.055, -0.240, z1 + 0.076), (s * 0.200 + 0.055, -0.240, z1 + 0.076), 0.009, "steel", 12)
    box(P, -0.028, 0.028, -0.470, -0.300, z1 + 0.022, z1 + 0.030, "steeldark")          # hasp, staple and padlock
    box(P, -0.028, 0.028, -0.474, -0.466, z1 - 0.075, z1 + 0.030, "steeldark")
    tube(P, [(-0.012, -0.474, z1 - 0.045), (-0.012, -0.489, z1 - 0.045), (0.012, -0.489, z1 - 0.045), (0.012, -0.474, z1 - 0.045)], 0.004, "steel", bend=0.006, segs=8, weld=False)
    box(P, -0.024, 0.024, -0.494, -0.473, z1 - 0.100, z1 - 0.056, "brass")
    nameplate(P, T(0, -w - 0.0115, 0.590) @ R(180, "Z"), 0.13, 0.070)
    return finish(P)


# =============================================================================================== vault
def build_vault():
    """Cofre Modular: strongroom module. Walls out to the block faces, so that vaults side by side read as one; round
    door with radial bolts, crane hinge and handwheel; belt ports in the other three sides."""
    materials()
    P = Part("feItemVault_Base")
    w, zt, paint = 0.468, 0.975, "paint_blue"
    yd = -0.400                                                                      # door wall
    # frame of the module: flanged edges where the next vault is bolted on
    for sx in (-1, 1):
        for sy in (-1, 1):
            y0, y1 = sorted((sy * 0.420, sy * 0.499)) if sy > 0 else (-0.460, -0.390)
            box(P, *sorted((sx * 0.420, sx * 0.499)), y0, y1, 0, 1.0, "frame")
            for z in (0.12, 0.34, 0.66, 0.88):
                nut(P, (sx * 0.460, y0 if sy < 0 else y1 - 0.008, z), "-Y" if sy < 0 else "Y", h=0.007)
    for z0, z1 in ((0, 0.060), (0.940, 1.0)):
        for s in (-1, 1):
            box(P, *sorted((s * 0.420, s * 0.499)), -0.39, 0.42, z0, z1, "frame")
        box(P, -0.42, 0.42, 0.420, 0.499, z0, z1, "frame")
        box(P, -0.42, 0.42, -0.460, -0.390, z0, z1, "frame")
    box(P, -0.45, 0.45, -0.42, 0.45, 0.010, 0.030, "frame")
    box(P, -0.44, 0.44, -0.41, 0.44, zt - 0.012, zt, paint)                             # roof with a cross of ribs
    box(P, -0.44, 0.44, -0.022, 0.022, zt, 0.996, paint)
    box(P, -0.022, 0.022, -0.41, 0.44, zt, 0.993, paint)
    for s in (-1, 1):
        rivet_row(P, (-0.38, s * 0.21 + 0.015, zt), (0.38, s * 0.21 + 0.015, zt), 9, (0, 0, 1), r=0.008)
    for k in (1, 2, 3):                                                              # sides and back
        Q = face(P, k)
        x0, x1 = (-0.42, 0.42) if k == 2 else ((-0.39, 0.42) if k == 1 else (-0.42, 0.39))
        for a, b, c, d in ((x0, x1, 0.06, 0.1305), (x0, x1, 0.3695, 0.94), (x0, -0.1895, 0.1305, 0.3695), (0.1895, x1, 0.1305, 0.3695)):
            box(Q, a, b, -w, -w + 0.014, c, d, paint)
        belt_port(Q, (0, -0.5, BP_Z), (0, -1, 0), 0.090, "in")
        box(Q, x0, x1, -w - 0.016, -w, 0.640, 0.680, "frame")
        for x in (-0.30, 0.0, 0.30):
            box(Q, x - 0.018, x + 0.018, -w - 0.012, -w, 0.425, 0.940, paint)
        for z in (0.45, 0.60, 0.72, 0.90):
            rivet_row(Q, (-0.36, -w, z), (0.36, -w, z), 7, (0, -1, 0), r=0.008)
    # front wall and the round door
    cz = 0.500
    box(P, -0.42, 0.42, yd, yd + 0.02, 0.060, 0.940, paint)
    F = Sub(P, T(0, yd, cz) @ R(90, "X"))                                             # XY = the wall, +Z towards the viewer
    F.put(bm_lathe([(0.330, 0), (0.385, 0), (0.385, 0.018), (0.378, 0.026), (0.342, 0.026), (0.330, 0.016)], 64), "frame")
    bolts_ring(F, T(0, 0, 0.026), 0.360, 16, 0.018)
    F.put(bm_lathe([(0, 0), (0.326, 0), (0.326, 0.020), (0.318, 0.030), (0.262, 0.030), (0.254, 0.022), (0.150, 0.022), (0.142, 0.032), (0, 0.032)], 64), "steeldark")
    bolts_ring(F, T(0, 0, 0.030), 0.290, 24, 0.014, small=True)
    for k in range(8):                                                               # radial lock bolts with their guides
        G = Sub(F, R(45 * k + 22.5, "Z"))
        G.put(bm_cyl(0.011, 0.255, 14, M=T(0.210, 0, 0.036) @ AX("X")), "steel")
        for x in (0.175, 0.300):
            G.put(bm_box(0.026, 0.042, 0.032, M=T(x, 0, 0.034)), "iron")
    F.put(bm_lathe([(0, 0.030), (0.092, 0.030), (0.092, 0.046), (0.084, 0.052), (0, 0.052)], 40), "iron")
    bolts_ring(F, T(0, 0, 0.052), 0.074, 8, 0.012, small=True)
    F.put(bm_cyl(0.017, 0.030, 18, M=T(0, 0, 0.062)), "steel")
    F.put(bm_lathe([(0, 0.066), (0.030, 0.066), (0.034, 0.072), (0.034, 0.082), (0.026, 0.090), (0, 0.090)], 24), "bronze")
    F.put(bm_lathe([(0.118 + 0.0095 * cos(2 * pi * j / 10), 0.080 + 0.0095 * sin(2 * pi * j / 10)) for j in range(10)], 48), "bronze")
    for k in range(5):
        F.put(bm_cyl(0.0075, 0.090, 12, r2=0.0060, M=R(72 * k + 90, "Z") @ T(0.072, 0, 0.079) @ AX("X")), "bronze")
        F.put(bm_lathe([(0, 0), (0.010, 0.003), (0.011, 0.020), (0.007, 0.030), (0, 0.032)], 14), "bronze", R(72 * k + 90, "Z") @ T(0.124, 0, 0.080) @ AX("X"))
    # crane hinge on the left
    for z in (-0.150, 0.150):
        F.put(bm_prism([(-0.335, z - 0.032), (-0.140, z - 0.018), (-0.140, z + 0.018), (-0.335, z + 0.032)], 0.022, 0.042), "iron")
        F.put(bm_box(0.060, 0.090, 0.046, M=T(-0.385, z, 0.023)), "iron")
        for x, y in ((-0.300, 0), (-0.215, 0)):
            F.put(bm_cyl(0.010, 0.004, 6, M=T(x, z + y, 0.043)), "bolt")
    F.put(bm_cyl(0.017, 0.430, 18, M=T(-0.366, 0, 0.046) @ AX("Y")), "steel")
    for s in (-1, 1):
        F.put(bm_lathe([(0, 0), (0.021, 0), (0.021, 0.012), (0.008, 0.020), (0, 0.020)], 18), "steeldark", T(-0.366, s * 0.208, 0.046) @ AX("Y" if s > 0 else "-Y"))
    nameplate(P, T(0, yd - 0.001, 0.910) @ R(180, "Z"), 0.13, 0.044)
    for s in (-1, 1):                                                                # corner patches of the front wall
        for z in (0.115, 0.885):
            P.put(bm_prism([(0, 0), (s * 0.10, 0), (s * 0.10, 0.10 * (1 if z > 0.5 else -1))], 0, 0.006, M=T(s * 0.320, yd, z - (0.05 if z > 0.5 else -0.05)) @ R(90, "X")), "frame")
    return finish(P)


# =============================================================================================== chute
def build_chute():
    """Calha Vertical: square drop tube with bolted flanges at both ends; through the barred window one sees the
    baffles that break the fall."""
    materials()
    P = Part("feItemChute_Base")
    w, t, paint = 0.260, 0.010, "paint_grey2"
    wx, wz0, wz1 = 0.130, 0.330, 0.700                                                # window
    for k in range(4):
        Q = face(P, k)
        a, b = (-w, w) if k % 2 == 0 else (-w + t, w - t)
        if k == 0:
            box(Q, a, b, -w, -w + t, 0, wz0, paint)
            box(Q, a, b, -w, -w + t, wz1, 1, paint)
            for s in (-1, 1):
                box(Q, *sorted((s * wx, s * w)), -w, -w + t, wz0, wz1, paint)
        else:
            box(Q, a, b, -w, -w + t, 0, 1, paint)
        for z0, z1 in ((0, 0.012), (0.988, 1.0)):                                    # flanges: angle iron, bolts to the next one
            box(Q, -w - 0.050, w, -w - 0.050, -w, z0, z1, "frame")
            box(Q, -w - 0.007, w, -w - 0.007, -w, *((z1, z1 + 0.036) if z0 == 0 else (z0 - 0.036, z0)), "frame")
            for x in (-0.24, -0.08, 0.08, 0.24):
                nut(Q, (x, -w - 0.029, z1 if z0 == 0 else z0), "Z" if z0 == 0 else "-Z", af=0.018, h=0.010)
        if k:
            for z in (0.200, 0.500, 0.800):                                          # stiffening ribs
                Q.put(loft(rect(0, -w - 0.005, w, 0.006, z - 0.018), rect(0, -w - 0.005, w, 0.006, z + 0.018)), paint)
            for x in (-0.15, 0.15):
                box(Q, x - 0.008, x + 0.008, -w - 0.010, -w, 0.060, 0.940, paint)
        rivet_row(Q, (-w + 0.022, -w, 0.07), (-w + 0.022, -w, 0.93), 13, (0, -1, 0), r=0.006)
        rivet_row(Q, (w - 0.022, -w, 0.07), (w - 0.022, -w, 0.93), 13, (0, -1, 0), r=0.006)
    for z, s in ((0.86, 1), (0.60, -1), (0.34, 1), (0.125, -1)):                      # cascade: plates leaning in from the two sides
        P.put(bm_box(0.300, 0.500, 0.008, M=T(s * 0.135, 0, z) @ R(-38 * s, "Y")), "steel")
        P.put(bm_box(0.012, 0.500, 0.030, M=T(s * 0.012, 0, z - 0.098) @ R(-38 * s, "Y")), "rubber")
    # window: frame, bars, glass behind them; hinged with two latches
    y = -w
    for s in (-1, 1):
        box(P, *sorted((s * (wx - 0.006), s * (wx + 0.028))), y - 0.014, y, wz0 - 0.028, wz1 + 0.028, "steeldark")
        box(P, -wx, wx, y - 0.014, y, *sorted(((wz0 if s < 0 else wz1) + s * 0.028, (wz0 if s < 0 else wz1) - s * 0.006)), "steeldark")
        P.put(bm_cyl(0.009, 0.060, 12, M=T(-wx - 0.034, y - 0.010, (wz0 + wz1) / 2 + s * 0.120)), "steel")
        z = (wz0 + wz1) / 2 + s * 0.120
        box(P, wx + 0.010, wx + 0.066, y - 0.024, y - 0.014, z - 0.010, z + 0.010, "steel")
        P.put(bm_cyl(0.012, 0.020, 14, M=T(wx + 0.058, y - 0.010, z) @ AX("Y")), "bolt")
        for x in (-0.10, 0.0, 0.10):
            flat_nut(P, "bolt", T(x, y - 0.014, (wz0 if s < 0 else wz1) + s * 0.012) @ AX("-Y"), af=0.012)
    for x in (-0.078, -0.026, 0.026, 0.078):
        rod(P, (x, y - 0.006, wz0 - 0.004), (x, y - 0.006, wz1 + 0.004), 0.006, "steel")
    for s in (-1, 1):                                                                # which way things go
        arrow(P, T(s * 0.200, y, 0.840) @ R(90, "X") @ R(90, "Z"), w=0.050, h=0.060, mat="hazard")
        arrow(P, T(s * 0.200, y, 0.800) @ R(90, "X") @ R(90, "Z"), w=0.050, h=0.060, mat="hazard")
    nameplate(P, T(0, y, 0.845) @ R(180, "Z"), 0.12, 0.060)
    return finish(P)


# =============================================================================================== depot
def build_depot():
    """Deposito: work bench that holds one stack in view: plank top in an angle-iron frame, turned steel pan in the
    middle with three centring stops, a shelf with bins below. FeItemAnchor over the pan."""
    materials()
    P = Part("feDepot_Base")
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.put(bm_box(0.100, 0.100, 0.012, M=T(sx * 0.390, sy * 0.390, 0.006)), "frame")
            for q in (-1, 1):
                nut(P, (sx * (0.390 + q * 0.034), sy * (0.390 - q * 0.034), 0.012), af=0.018, h=0.010)
            leg_angle(P, (sx * 0.405, sy * 0.405, 0.010), (sx * 0.405, sy * 0.405, 0.800), (-sx, -sy), w=0.055, t=0.007)
    for k in range(4):
        Q = face(P, k)
        box(Q, -0.440, 0.440, -0.440, -0.430, 0.735, 0.850, FRAME)                      # apron and rim round the planks
        box(Q, -0.430, 0.430, -0.432, -0.395, 0.735, 0.743, FRAME)
        rivet_row(Q, (-0.40, -0.440, 0.765), (0.40, -0.440, 0.765), 9, (0, -1, 0), r=0.007)
        box(Q, -0.400, 0.400, -0.412, -0.404, 0.200, 0.245, "frame")                    # shelf rail
        for s in (-1, 1):
            flat(Q, (s * 0.392, -0.416, 0.560), (s * 0.235, -0.416, 0.745), 0.030, 0.007, (0, 1, 0), "steeldark")
            nut(Q, (s * 0.385, -0.4195, 0.570), "-Y", h=0.006)
        for s in (-1, 1):
            arrow(Q, T(s * 0.30, -0.440, 0.812) @ R(90, "X") @ R(-90, "Z"), w=0.034, h=0.046, mat="hazard")
    for i in range(6):                                                               # bench planks and shelf boards
        x = -0.358 + 0.1432 * i
        wood(P, bm_box(0.139, 0.856, 0.042), T(x, 0, 0.789), axis="Y")
        for y in (-0.39, 0.39):
            P.put(bm_cyl(0.008, 0.003, 12, M=T(x, y, 0.8105)), "bolt")
    for i in range(5):
        wood(P, bm_box(0.814, 0.150, 0.022), T(0, -0.320 + 0.160 * i, 0.256), axis="X")
    P.put(bm_lathe([(0, 0.808), (0.300, 0.808), (0.300, 0.819), (0.294, 0.824), (0.284, 0.824), (0.278, 0.818), (0.140, 0.818), (0.136, 0.8165), (0, 0.8165)], 64), "steel")
    for k in range(3):                                                               # centring stops in radial slots
        G = Sub(P, R(120 * k + 90, "Z"))
        G.put(bm_box(0.120, 0.020, 0.0025, M=T(0.215, 0, 0.8185)), "soot")
        G.put(bm_box(0.040, 0.032, 0.016, M=T(0.262, 0, 0.827)), "steeldark")
        G.put(bm_cyl(0.011, 0.034, 14, M=T(0.250, 0, 0.850)), "steel")
        G.put(bm_cyl(0.015, 0.014, 14, M=T(0.250, 0, 0.850)), "rubber")
        nut(G, (0.274, 0, 0.835), af=0.013, h=0.007)
    # shelf: two open bins and a stack of plates
    for x, paint in ((-0.195, "paint_red"), (0.120, "paint_blue")):
        y0, y1, z0, z1 = -0.360, -0.020, 0.267, 0.420
        box(P, x - 0.140, x + 0.140, y0, y1, z0, z0 + 0.008, paint)
        for s in (-1, 1):
            plate_yz(P, [(y0, z0), (y1, z0), (y1, z1), (y0 + 0.09, z1), (y0, z0 + 0.075)], *sorted((x + s * 0.132, x + s * 0.140)), paint)
        box(P, x - 0.132, x + 0.132, y1 - 0.008, y1, z0, z1, paint)
        box(P, x - 0.132, x + 0.132, y0, y0 + 0.008, z0, z0 + 0.075, paint)
        for i in range(7):                                                           # nuts and bushes in the bins
            px, py = x - 0.095 + 0.063 * (i % 4), y0 + 0.06 + 0.075 * (i // 4) + 0.02 * (i % 2)
            P.put(ring(0.026, 0.013, 0.030, 6 if paint == "paint_red" else 18), "steeldark" if i % 3 else "bronze", T(px, py, z0 + 0.024) @ R(13 * i, "X"))
    for i in range(4):
        P.put(bm_box(0.500, 0.200, 0.010, M=T(0.02 + 0.006 * (i % 2), 0.220, 0.272 + 0.0105 * i) @ R(3 * (i - 1.5), "Z")), "steeldark")
    ob = finish(P)
    empty("FeItemAnchor", (0, 0, 0.86), parent=ob)
    return ob


# =============================================================================================== funnel
def hollow(P, q0, q1, t, mat):
    """Four-sided transition piece between two openings, each (cx, cz, half width, half height, y)."""
    def corners(q, d):
        cx, cz, a, b, y = q
        return [(cx - a - d, y, cz - b - d), (cx + a + d, y, cz - b - d), (cx + a + d, y, cz + b + d), (cx - a - d, y, cz + b + d)]
    i0, i1, o0, o1 = corners(q0, 0), corners(q1, 0), corners(q0, t), corners(q1, t)
    for k in range(4):
        j = (k + 1) % 4
        P.put(loft([i0[k], i0[j], o0[j], o0[k]], [i1[k], i1[j], o1[j], o1[k]]), mat)


def frame_y(P, y, cx, cz, a, b, f, t, mat="frame", n=3):
    """Flange frame on the plane y round an opening of half sizes a x b."""
    for s in (-1, 1):
        box(P, *sorted((cx + s * a, cx + s * (a + f))), y - t / 2, y + t / 2, cz - b - f, cz + b + f, mat)
        box(P, cx - a, cx + a, y - t / 2, y + t / 2, *sorted((cz + s * b, cz + s * (b + f))), mat)
        for k in range(n):
            q = (k - (n - 1) / 2) / max(1, (n - 1) / 2) * 0.86
            nut(P, (cx + s * (a + f * 0.55), y - t / 2, cz + q * b), "-Y", af=0.014, h=0.007)
            nut(P, (cx + q * a, y - t / 2, cz + s * (b + f * 0.55)), "-Y", af=0.014, h=0.007)


def build_funnel():
    """Funil: a hopper bolted to the machine or crate behind it, a star-wheel feeder that meters what goes out, and the
    spout Belt.cs picks: open chute onto a belt, closed one into a duct's mouth, or straight."""
    materials()
    P = Part("feFunnel_Base")
    paint, c = "paint_yellow", AXZ
    frame_y(P, 0.492, 0, c, 0.330, 0.330, 0.060, 0.016, n=5)
    hollow(P, (0, c, 0.330, 0.330, 0.500), (0, c, 0.330, 0.330, 0.400), 0.008, paint)
    hollow(P, (0, c, 0.330, 0.330, 0.401), (0, c, 0.128, 0.128, 0.080), 0.008, paint)
    for k in range(6):                                                               # grating over the intake
        x = -0.275 + 0.110 * k
        box(P, x - 0.004, x + 0.004, 0.452, 0.482, c - 0.332, c + 0.332, "steeldark")
    for z in (-0.165, 0.0, 0.165):
        P.put(bm_cyl(0.007, 0.664, 10, M=T(0, 0.466, c + z) @ AX("X")), "steel")
    for k in range(4):                                                               # ribs along the hopper's edges, struts to the frame
        G = Sub(P, T(0, 0, c) @ R(90 * k, "Y"))
        flat(G, (0, 0.415, 0.342), (0, 0.095, 0.142), 0.012, 0.026, (0, 1, 1), paint)
        rivet_row(G, (-0.24, 0.410, 0.338), (0.24, 0.410, 0.338), 7, (0, 0.3, 1), r=0.006)
        rod(G, (0.352, 0.484, 0.352), (0.135, 0.062, 0.148), 0.009, "steel", 12)
    # star feeder: cast box on the neck, shaft across with a hand crank and a ratchet wheel
    frame_y(P, 0.076, 0, c, 0.128, 0.128, 0.032, 0.012)
    frame_y(P, 0.062, 0, c, 0.128, 0.128, 0.032, 0.012, "iron", n=0)
    hollow(P, (0, c, 0.128, 0.128, 0.060), (0, c, 0.128, 0.128, -0.096), 0.012, "paint_green2")
    frame_y(P, -0.092, 0, c, 0.128, 0.128, 0.032, 0.012, "iron")
    Q = Sub(P, T(0, -0.016, c) @ AX("X"))
    Q.put(bm_cyl(0.018, 0.400, 18, M=T(0, 0, 0.0)), "steel")
    Q.put(bm_cyl(0.034, 0.240, 24), "steeldark")
    for k in range(6):
        Q.put(bm_box(0.040, 0.006, 0.244, M=R(60 * k + 30, "Z") @ T(0.050, 0, 0)), "steeldark")
        Q.put(bm_box(0.008, 0.010, 0.244, M=R(60 * k + 30, "Z") @ T(0.0715, 0, 0)), "rubber")
    for s in (-1, 1):
        G = Sub(P, T(s * 0.140, -0.016, c) @ AX("X" if s > 0 else "-X"))
        G.put(bm_lathe([(0.019, 0), (0.058, 0), (0.058, 0.010), (0.036, 0.016), (0.034, 0.030), (0.019, 0.030)], 32), "iron")
        bolts_ring(G, T(0, 0, 0.010), 0.047, 4, 0.012)
    G = Sub(P, T(0.180, -0.016, c) @ AX("X"))                                          # ratchet, pawl
    G.put(bm_ring_outline(B.ratchet_outline(16, 0.048, 0.008), 0.017, -0.006, 0.006), "steeldark")
    G.put(bm_prism([(0.040, 0.040), (0.052, 0.034), (0.074, 0.078), (0.062, 0.086)], -0.005, 0.005), "steel")
    G.put(bm_cyl(0.008, 0.062, 12, M=T(0.068, 0.080, -0.022)), "bolt")
    G = Sub(P, T(-0.192, -0.016, c) @ AX("-X"))                                        # crank
    G.put(ring(0.026, 0.010, 0.020, 24), "iron")
    G.put(bm_prism(hull([(0, 0, 0.018), (0, -0.105, 0.012)]), -0.005, 0.005), "iron")
    G.put(bm_cyl(0.006, 0.070, 12, M=T(0, -0.105, 0.030)), "steel")
    wood(G, bm_lathe([(0, 0), (0.012, 0), (0.016, 0.018), (0.013, 0.042), (0.015, 0.050), (0, 0.054)], 18), T(0, -0.105, 0.012))
    nameplate(P, T(0, 0.000, c + 0.1405) @ R(90, "X") @ R(180, "Z"), 0.11, 0.050)
    ob = finish(P)
    # onto an open belt: chute down to just over the band
    K = Part("FeFunnelSpoutBelt")
    a0, a1 = (-0.099, 0.376), (-0.545, 0.196)                                         # floor line (y, z)
    frame_y(K, -0.104, 0, c, 0.128, 0.128, 0.032, 0.012, n=0)
    K.put(loft([(-0.128, a0[0], a0[1] - 0.008), (0.128, a0[0], a0[1] - 0.008), (0.128, a0[0], a0[1]), (-0.128, a0[0], a0[1])],
               [(-0.146, a1[0], a1[1] - 0.008), (0.146, a1[0], a1[1] - 0.008), (0.146, a1[0], a1[1]), (-0.146, a1[0], a1[1])]), "steel")
    for s in (-1, 1):
        K.put(loft([(s * 0.128, a0[0], 0.368), (s * 0.136, a0[0], 0.368), (s * 0.136, a0[0], 0.632), (s * 0.128, a0[0], 0.632)],
                   [(s * 0.146, a1[0], 0.188), (s * 0.154, a1[0], 0.188), (s * 0.154, a1[0], 0.300), (s * 0.146, a1[0], 0.300)]), paint)
        rod(K, (s * 0.132, -0.104, 0.632), (s * 0.150, -0.545, 0.300), 0.007, "steel")
        for y in (-0.545,):
            box(K, *sorted((s * 0.146, s * 0.158)), y - 0.004, y + 0.012, 0.186, 0.304, "frame")
    K.put(loft([(-0.128, -0.099, 0.624), (0.128, -0.099, 0.624), (0.128, -0.099, 0.632), (-0.128, -0.099, 0.632)],
               [(-0.137, -0.300, 0.474), (0.137, -0.300, 0.474), (0.137, -0.300, 0.482), (-0.137, -0.300, 0.482)]), paint)
    K.put(bm_cyl(0.007, 0.290, 10, M=T(0, -0.300, 0.484) @ AX("X")), "steel")
    for k in range(4):                                                               # strip curtain under the hood
        K.put(bm_box(0.060, 0.004, 0.110, M=T(-0.099 + 0.066 * k, -0.300 - 0.002 * (k % 2), 0.424)), "rubber")
    finish(K, parent=ob)
    # into a duct's mouth (0.36 x 0.22, centre z 0.25)
    K = Part("FeFunnelSpoutDuct")
    frame_y(K, -0.104, 0, c, 0.128, 0.128, 0.032, 0.012, n=0)
    hollow(K, (0, c, 0.128, 0.128, -0.099), (0, 0.262, 0.160, 0.094, -0.420), 0.008, paint)
    hollow(K, (0, 0.262, 0.160, 0.094, -0.420), (0, 0.25, 0.160, 0.092, -0.545), 0.008, paint)
    frame_y(K, -0.489, 0, 0.253, 0.168, 0.100, 0.034, 0.012)
    for s in (-1, 1):
        rod(K, (s * 0.150, -0.110, 0.360), (s * 0.186, -0.483, 0.180), 0.008, "steel")
    finish(K, parent=ob)
    # straight ahead
    K = Part("FeFunnelSpout")
    frame_y(K, -0.104, 0, c, 0.128, 0.128, 0.032, 0.012, n=0)
    hollow(K, (0, c, 0.128, 0.128, -0.099), (0, c, 0.112, 0.112, -0.500), 0.008, paint)
    frame_y(K, -0.493, 0, c, 0.120, 0.120, 0.030, 0.012)
    for y in (-0.23, -0.36):
        frame_y(K, y, 0, c, 0.131 - 0.04 * (-0.1 - y), 0.131 - 0.04 * (-0.1 - y), 0.010, 0.014, paint, n=0)
    finish(K, parent=ob)
    return ob


# =============================================================================================== mechanical arm
def build_arm():
    """Braco Mecanico: electric pick-and-place arm. Cast pedestal with the slewing ring and its geared motor; on the
    turntable a jib with a parallel linkage that keeps the hand upright, spindle actuator, counterweight and a
    three-finger grab. FeArmYaw turns about the vertical: at rest the hand is over the front."""
    materials()
    P = Part("feMechArm_Base")
    paint = "paint_yellow"
    P.put(bm_lathe([(0, 0), (0.300, 0), (0.300, 0.016), (0.292, 0.022), (0.215, 0.022), (0.180, 0.050), (0.165, 0.120), (0.172, 0.150), (0, 0.150)], 56), "paint_green2")
    bolts_ring(P, T(0, 0, 0.022), 0.265, 8, 0.024)
    for k in range(8):
        P.put(bm_prism([(0.160, 0.140), (0.250, 0.022), (0.160, 0.022)], -0.006, 0.006, M=R(45 * k + 22.5 + 22.5, "Z") @ R(90, "X")), "paint_green2")
    out, _, _ = gear_outline(48, 0.160, flank=3)
    P.put(bm_ring_outline(out, 0.110, 0.150, 0.172), "steeldark")                         # slewing ring (fixed), teeth outside
    P.put(ring(0.128, 0.090, 0.012, 48), "bronze", T(0, 0, 0.178))
    # terminal box with the wire's insulator
    box(P, 0.180, 0.290, 0.050, 0.170, 0.020, 0.150, "steeldark")
    box(P, 0.186, 0.284, 0.044, 0.051, 0.034, 0.136, "paint_grey2")
    for x in (0.196, 0.274):
        for z in (0.044, 0.126):
            P.put(bm_cyl(0.005, 0.004, 6, M=T(x, 0.043, z) @ AX("Y")), "bolt")
    insulator(P, 0.235, 0.110, 0.150, h=0.070, r=0.024)
    tube(P, [(0.200, 0.110, 0.100), (0.150, 0.080, 0.100)], 0.010, "rubber", segs=10, weld=False)
    hazard_edge(P, -0.05, 0.05, -0.298, 0.011, h=0.016, t=0.004)
    ob = finish(P)
    O = (0, 0, 0.200)
    A = Part("FeArmYaw")
    A.put(bm_lathe([(0, 0.186), (0.168, 0.186), (0.176, 0.192), (0.176, 0.208), (0.168, 0.214), (0, 0.214)], 48), "iron")
    bolts_ring(A, T(0, 0, 0.214), 0.155, 10, 0.014)
    # slewing motor on the turntable, its pinion on the fixed ring
    mx, my = 0.0, 0.1786
    g_out, _, _ = gear_outline(8, 0.0265, flank=3, phase=pi / 8 * 0)
    A.put(bm_ring_outline(g_out, 0.006, 0.151, 0.171), "steel", T(mx, my, 0) @ R(-90 + 22.5, "Z"))
    A.put(bm_cyl(0.010, 0.060, 14, M=T(mx, my, 0.195)), "steel")
    box(A, -0.036, 0.036, 0.135, 0.222, 0.204, 0.222, "iron")
    A.put(bm_lathe([(0, 0.222), (0.038, 0.222), (0.040, 0.226), (0.040, 0.330), (0.034, 0.342), (0, 0.342)], 28), "paint_blue", T(mx, my, 0))
    for k in range(10 if hi() else 6):
        A.put(bm_box(0.008, 0.004, 0.086, M=T(mx, my, 0.278) @ R(36 * k if hi() else 60 * k, "Z") @ T(0.042, 0, 0)), "paint_blue")
    # cheeks
    Sx, Sy, Sz = 0.062, 0.020, 0.350                                                  # shoulder
    L0, L1 = Vector((0, 0.020, 0.350)), Vector((0, 0.120, 0.730))                       # lower arm
    H = Vector((0, -0.430, 0.640))                                                    # wrist
    for s in (-1, 1):
        plate_yz(A, [(-0.105, 0.214), (0.100, 0.214), (0.090, 0.300), (0.066, 0.372), (0.020, 0.392), (-0.020, 0.372), (-0.060, 0.290)],
                 *sorted((s * 0.056, s * 0.070)), paint)
        A.put(ring(0.030, 0.012, 0.012, 24), "iron", T(s * 0.074, *L0.yz) @ AX("X"))
        nut(A, (s * 0.080, *L0.yz), "X" if s > 0 else "-X", af=0.022)
        # lower arm and boom: pairs of plates
        flat(A, L0 + Vector((s * 0.038, 0, 0)), L1 + Vector((s * 0.038, 0, 0)), 0.058, 0.010, (1, 0, 0), paint)
        for c in (L0, L1):
            A.put(bm_cyl(0.036, 0.010, 28, M=T(c.x + s * 0.038, c.y, c.z) @ AX("X")), paint)
        d = (H - L1).normalized()
        b0 = L1 - d * 0.150
        flat(A, b0 + Vector((s * 0.022, 0, 0)), H + Vector((s * 0.022, 0, 0)), 0.050, 0.009, (1, 0, 0), paint)
        A.put(bm_cyl(0.030, 0.009, 24, M=T(s * 0.022, H.y, H.z) @ AX("X")), paint)
        A.put(bm_cyl(0.034, 0.009, 24, M=T(s * 0.022, L1.y, L1.z) @ AX("X")), paint)
        # counterweight slabs on the tail
        A.put(bm_box(0.022, 0.120, 0.110, M=T(s * 0.040, *(L1 - d * 0.150).yz) @ look(d) @ R(90, "Y") @ R(90, "Z")), "iron")
    d = (H - L1).normalized()
    cw = L1 - d * 0.150
    A.put(bm_cyl(0.009, 0.120, 14, M=T(0, cw.y, cw.z) @ AX("X")), "bolt")
    for t in (0.30, 0.55, 0.80):                                                     # spacers between the boom plates
        c = L1 + (H - L1) * t
        A.put(bm_cyl(0.008, 0.050, 12, M=T(*c) @ AX("X")), "steel")
    for t in (0.35, 0.70):
        c = L0 + (L1 - L0) * t
        A.put(bm_cyl(0.010, 0.082, 12, M=T(*c) @ AX("X")), "steel")
    A.put(bm_cyl(0.013, 0.170, 18, M=T(*L0) @ AX("X")), "steel")
    A.put(bm_cyl(0.013, 0.100, 18, M=T(*L1) @ AX("X")), "steel")
    A.put(bm_cyl(0.011, 0.070, 18, M=T(*H) @ AX("X")), "steel")
    # parallel linkage: cheek -> elbow plate -> hand bracket
    o0, o1 = Vector((0, 0.058, 0.0)), Vector((0, 0.0, 0.058))
    e0, e1 = L1 + o0, L1 + o1
    A.put(bm_cyl(0.008, 0.130, 12, M=T(*(L0 + o0)) @ AX("X")), "bolt")
    plate_yz(A, hull([(L1.y, L1.z, 0.020), (e0.y, e0.z, 0.013), (e1.y, e1.z, 0.013)]), -0.006, 0.006, "steeldark")
    for a, b in ((L0 + o0, e0), (e1, H + o1)):
        rod(A, a, b, 0.007, "steel", 12)
        for c in (a, b):
            A.put(bm_cyl(0.013, 0.018, 16, M=T(*c) @ AX("X")), "bronze")
            A.put(bm_cyl(0.006, 0.030, 10, M=T(*c) @ AX("X")), "bolt")
    # spindle actuator from the turntable to the boom
    a, b = Vector((0, -0.085, 0.250)), L1 + (H - L1) * 0.30
    m = a + (b - a) * 0.52
    dn = (b - a).normalized()
    seg(A, a, m, 0.022, "paint_green2", 24)
    seg(A, m - dn * 0.012, m + dn * 0.012, 0.026, "iron", 24)
    seg(A, m, b, 0.011, "steel", 18)
    for c, r in ((a, 0.020), (b, 0.016)):
        A.put(bm_cyl(r, 0.034, 18, M=T(*c) @ AX("X")), "iron")
    A.put(bm_cyl(0.008, 0.120, 12, M=T(*a) @ AX("X")), "bolt")
    A.put(bm_box(0.090, 0.040, 0.036, M=T(0, a.y, 0.226)), "iron")
    # hand: bracket, rotary head, three fingers with pads
    A.put(bm_prism(hull([(H.y, H.z, 0.020), (H.y, H.z + 0.058, 0.013), (H.y, H.z - 0.075, 0.018)]), -0.008, 0.008, M=YZ(0)), "steeldark")
    A.put(bm_lathe([(0, 0.440), (0.036, 0.440), (0.040, 0.446), (0.040, 0.540), (0.034, 0.550), (0.020, 0.556), (0.020, 0.585), (0, 0.585)], 28), "paint_green2", T(0, H.y, 0))
    A.put(bm_lathe([(0, 0.405), (0.058, 0.405), (0.062, 0.410), (0.062, 0.432), (0.056, 0.440), (0, 0.440)], 36), "iron", T(0, H.y, 0))
    A.put(bm_cyl(0.012, 0.050, 14, M=T(0, H.y, 0.385)), "steel")
    A.put(bm_lathe([(0, 0.348), (0.022, 0.348), (0.022, 0.366), (0, 0.366)], 20), "bronze", T(0, H.y, 0))
    for k in range(3):
        G = Sub(A, T(0, H.y, 0) @ R(120 * k + 90, "Z"))                               # radial plane XZ; reaches 62 mm
        pts = [(0.052, 0.402), (0.068, 0.330), (0.046, 0.245)]
        for a_, b_, ww in ((pts[0], pts[1], 0.020), (pts[1], pts[2], 0.016)):
            flat(G, (a_[0], 0, a_[1]), (b_[0], 0, b_[1]), ww, 0.012, (0, 1, 0), "steeldark")
        flat(G, (0.018, 0, 0.356), (0.062, 0, 0.352), 0.012, 0.006, (0, 1, 0), "steel")
        for q in pts[:2]:
            G.put(bm_cyl(0.011, 0.020, 14, M=T(q[0], 0, q[1]) @ AX("Y")), "bolt")
        G.put(bm_box(0.010, 0.026, 0.044, M=T(0.042, 0, 0.258) @ R(14, "Y")), "rubber")
    # cable along the arm
    tube(A, [(0, my, 0.340), (0, my, 0.385), (0.050, 0.110, 0.420), (0.050, 0.150, 0.690), (0.034, 0.080, 0.790), (0.034, -0.380, 0.690), (0.034, H.y + 0.010, 0.530)],
         0.0065, "rubber", bend=0.04, segs=8, weld=False)
    to_local(A, O, UPRIGHT)
    A.build(origin=O, rot=UPRIGHT, parent=ob, bevel=0.0015)
    empty("WireOffset", (0.235, 0.110, 0.250), parent=ob)
    return ob


# =============================================================================================== deployer
def build_deployer():
    """Aplicador: sets blocks and seeds down in front. The torque shaft runs through a closed gear case whose pinion
    lowers a rack; the carriage on two guide columns carries the grab (FeHead_Ram: the code sends it 0.18 m down and
    back). What it holds lies in the magazine on top (FeItemAnchor)."""
    materials()
    P = Part("feDeployer_Base")
    paint, c = "paint_green2", AXZ
    box(P, -0.440, 0.440, -0.330, 0.420, 0, 0.022, "frame")
    for sx in (-1, 1):
        for y in (-0.290, 0.375):
            hex_nut(P, "bolt", T(sx * 0.395, y, 0.022), af=0.026, h=0.015, stud=0.012)
    # gear case
    hx, y0, y1, z1 = 0.200, -0.120, 0.280, 0.640
    box(P, -hx - 0.030, hx + 0.030, y0 - 0.020, y1 + 0.030, 0.022, 0.044, paint)
    P.put(bm_prism([(y0, 0.040), (y1, 0.040), (y1, 0.560), (y1 - 0.060, z1), (y0, z1)], -hx, hx, M=YZ(0)), paint)
    for s in (-1, 1):
        x = s * hx
        Q = alongX(P, s)
        P.put(bm_lathe([(SH_R + 0.0015, 0), (0.120, 0), (0.120, 0.012), (0.095, 0.018), (0.090, 0.040), (SH_R + 0.0015, 0.040)], 40), paint, T(x, 0, c) @ AX("X" if s > 0 else "-X"))
        bolts_ring(P, T(x + s * 0.012, 0, c) @ AX("X" if s > 0 else "-X"), 0.107, 8, 0.016)
        bush(Q, hx + 0.036, hx + 0.046, M=T(0, 0, c))
        for y in (-0.090, 0.235):                                                    # ribs
            box(P, *sorted((x, x + s * 0.014)), y - 0.008, y + 0.008, 0.044, 0.600, paint)
        box(P, *sorted((x, x + s * 0.010)), -0.095, 0.240, 0.330, 0.345, paint)
        bearing_stand(Q, 0, 0.355, c, 0.022, 0.075, 0.050, 0.060, paint)
    box(P, -0.120, 0.120, y1 - 0.002, y1 + 0.010, 0.120, 0.420, "steeldark")            # inspection cover at the back
    for x in (-0.100, 0.100):
        for z in (0.140, 0.270, 0.400):
            nut(P, (x, y1 + 0.010, z), "Y", af=0.015, h=0.007)
    P.put(bm_cyl(0.022, 0.010, 20, M=T(-0.150, y1 + 0.003, 0.200) @ AX("Y")), "brass")   # oil sight
    P.put(bm_cyl(0.015, 0.004, 20, M=T(-0.150, y1 + 0.009, 0.200) @ AX("Y")), "glass")
    nameplate(P, T(0, y1 + 0.001, 0.500), 0.13, 0.060)
    # pinion housing and the rack's guide on the front
    box(P, -0.062, 0.062, -0.168, y0 + 0.002, 0.420, 0.580, paint)
    for s in (-1, 1):
        blind = T(s * 0.062, -0.145, c) @ AX("X" if s > 0 else "-X")
        P.put(bm_lathe([(0, 0), (0.034, 0), (0.034, 0.008), (0.018, 0.014), (0, 0.014)], 24), paint, blind)
        bolts_ring(P, blind @ T(0, 0, 0.007), 0.026, 4, 0.010, small=True)
        box(P, *sorted((s * 0.030, s * 0.048)), -0.205, -0.166, 0.435, 0.565, "iron")
    # guide columns with their brackets
    yc = -0.235
    for s in (-1, 1):
        x = s * 0.140
        P.put(bm_cyl(0.014, 0.640, 20, M=T(x, yc, 0.372)), "steel")
        for z in (0.075, 0.675):
            box(P, x - 0.030, x + 0.030, yc - 0.030, y0 + 0.004, z - 0.020, z + 0.020, paint)
            P.put(ring(0.024, 0.013, 0.050, 24), paint, T(x, yc, z))
            nut(P, (x + s * 0.030, yc + 0.018, z), "X" if s > 0 else "-X", af=0.014, h=0.007)
        for z in (0.118, 0.110):
            P.put(bm_cyl(0.022, 0.006, 20, M=T(x, yc, z)), "rubber")
    # magazine: tray with lips, fed from the back or the sides, sloping lip over the grab
    box(P, -0.250, 0.250, -0.130, 0.330, 0.690, 0.700, "steel")
    for x in (-0.150, 0.150):
        box(P, x - 0.018, x + 0.018, -0.090, 0.200, z1 - 0.002, 0.692, "frame")
    for s in (-1, 1):
        box(P, *sorted((s * 0.242, s * 0.252)), -0.130, 0.330, 0.690, 0.765, "paint_yellow")
        P.put(bm_cyl(0.008, 0.460, 12, M=T(s * 0.247, 0.100, 0.767) @ AX("Y")), "steel")
        rivet_row(P, (s * 0.252, -0.10, 0.715), (s * 0.252, 0.30, 0.715), 6, (s, 0, 0), r=0.006)
    box(P, -0.250, 0.250, 0.322, 0.332, 0.690, 0.735, "paint_yellow")
    for k in range(5):                                                               # gravity rollers in the tray
        P.put(bm_cyl(0.010, 0.480, 16, M=T(0, -0.080 + 0.090 * k, 0.708) @ AX("X")), "steeldark")
    P.put(loft([(-0.250, -0.128, 0.690), (0.250, -0.128, 0.690), (0.250, -0.128, 0.700), (-0.250, -0.128, 0.700)],
               [(-0.120, -0.215, 0.715), (0.120, -0.215, 0.715), (0.120, -0.215, 0.722), (-0.120, -0.215, 0.722)]), "steel")
    hazard_edge(P, -0.40, 0.40, -0.331, 0.011, h=0.018, t=0.004)
    ob = finish(P)
    F = Part("FeSpin_DriveShaft")
    for s in (-1, 1):
        shaft(F, *sorted((s * 0.150, s * 0.470)))
        coupling(F, s, hub_len=0.050)
        F.put(ring(0.070, 0.05, 0.018, 28), "steeldark", T(0, s * 0.268, 0) @ AX("Y"))
    F.build(origin=(0, 0, c), rot=ALONG_X, parent=ob)
    # carriage
    H = Part("FeHead_Ram")
    O = (0, yc, 0.560)
    G = Sub(H, T(0, 0, 0))
    for s in (-1, 1):
        G.put(ring(0.030, 0.0145, 0.090, 28), "iron", T(s * 0.140, 0, 0))
        for z in (-0.047, 0.047):
            G.put(ring(0.024, 0.0145, 0.008, 24), "bronze", T(s * 0.140, 0, z))
        grease_nipple(G, T(s * 0.168, 0, 0) @ AX("X" if s > 0 else "-X"))
    G.put(bm_box(0.230, 0.026, 0.070, M=T(0, -0.008, 0)), "iron")
    G.put(bm_box(0.040, 0.012, 0.350, M=T(0, 0.046, -0.100)), "steel")                    # rack
    G.put(bm_box(0.040, 0.036, 0.040, M=T(0, 0.022, 0.015)), "iron")
    if hi():
        for k in range(22):
            G.put(bm_box(0.034, 0.003, 0.008, M=T(0, 0.0530, -0.265 + 0.0155 * k)), "steeldark")
    # jib and grab: spindle box, two jaws on a cross slide
    G.put(bm_prism([(-0.018, -0.034), (-0.018, 0.034), (-0.150, 0.026), (-0.150, -0.010)], -0.020, 0.020, M=YZ(0)), "paint_yellow")
    G.put(bm_box(0.300, 0.044, 0.036, M=T(0, -0.150, 0.004)), "paint_yellow")
    for z in (-0.008, 0.016):
        G.put(bm_cyl(0.007, 0.330, 14, M=T(0, -0.178, z) @ AX("X")), "steel")
    for s in (-1, 1):
        G.put(bm_box(0.014, 0.030, 0.052, M=T(s * 0.157, -0.170, 0.004)), "iron")
        G.put(bm_box(0.030, 0.034, 0.050, M=T(s * 0.120, -0.178, 0.004)), "steeldark")
        G.put(loft([(s * 0.108, -0.225, -0.010), (s * 0.120, -0.225, -0.010), (s * 0.120, -0.160, -0.010), (s * 0.108, -0.160, -0.010)],
                   [(s * 0.108, -0.255, -0.150), (s * 0.120, -0.255, -0.150), (s * 0.120, -0.140, -0.150), (s * 0.108, -0.140, -0.150)]), "steeldark")
        G.put(bm_box(0.008, 0.105, 0.070, M=T(s * 0.105, -0.196, -0.110)), "rubber")
        for z in (-0.085, -0.135):
            nut(G, (s * 0.120, -0.196, z), "X" if s > 0 else "-X", af=0.012, h=0.006)
    handwheel(G, T(0.166, -0.178, 0.004) @ AX("X"), 0.026, "steeldark")
    H.build(origin=O, parent=ob, bevel=0.0015)
    empty("FeItemAnchor", (0, 0.10, 0.80), parent=ob)
    return ob


BUILDERS = {"feBeltCrate": build_crate, "feItemVault": build_vault, "feItemChute": build_chute, "feDepot": build_depot, "feFunnel": build_funnel,
            "feMechArm": build_arm, "feDeployer": build_deployer}

_V, _H = (-1.25, -1.9, 1.05), (1.35, 1.7, 0.9)
LOOKS = {"feFunnel": {"front": (_V, "Spout$|SpoutDuct"), "back": (_H, "Spout$|SpoutBelt"), "straight": (_V, "SpoutBelt|SpoutDuct")}}

SPEC = {
    "feBeltCrate": {},
    "feItemVault": {},
    "feItemChute": {},
    "feDepot": dict(names=["FeItemAnchor"]),
    "feFunnel": dict(names=["FeFunnelSpout", "FeFunnelSpoutBelt", "FeFunnelSpoutDuct"], free="Spout", seed=lambda lo, up: up.y > 0.498),
    "feMechArm": dict(names=["FeArmYaw", "WireOffset"], cells=(-.5, .5, -.5, .5, 0, 1),
                      ok=[("ArmYaw", "static", lambda p: p.z < 0.19 and math.hypot(p.x, p.y) < 0.17)]),
    "feDeployer": dict(names=["FeHead_Ram", "FeSpin_DriveShaft", "FeItemAnchor"], ports=SIDES,
                       ok=[("DriveShaft", "static", lambda p: abs(p.x) < 0.40 and math.hypot(p.y, p.z - AXZ) < 0.075),
                           ("Head", "static", lambda p: abs(abs(p.x) - 0.14) < 0.016 or (abs(p.x) < 0.035 and -0.20 < p.y < -0.16))]),
}


if __name__ == "__main__":
    run(BUILDERS, "Art/feHD2/build_logistics.py", LOOKS)
