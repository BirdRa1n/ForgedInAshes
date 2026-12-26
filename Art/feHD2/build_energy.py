"""Energia e torque, part 1: torque instruments and small engines (1 block each, the Coal Generator 2 x 2).

    blender -b --factory-startup --python Art/feHD2/build_energy.py -- [block ...] [--samples N] [--out dir]

Every moving part follows a contract of KineticSpinner.cs / FxVisual.cs / Crank.cs (names, pivots, axis = local +Y);
the docstring of each builder lists its own. Mechanics are measured by check_energy.py.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from energy_common import *  # noqa: E402,F401,F403
from energy_common import B, W, E  # noqa: E402


def finish(P, cull=True):
    """Static mesh: hidden faces are dropped on the game mesh."""
    ob = P.build()
    if cull and not hi():
        cull_hidden(ob)
    return ob


# =============================================================================================== speed box
def build_speed_box():
    """Caixa de Velocidade: constant-mesh gearbox, input and output on one axis. The input gear (40 teeth) drives the
    layshaft (20) below at twice the speed; the layshaft drives three gears that run loose on the output shaft at
    4 : 1, 2 : 1 and 1 : 2 of the input, and the shift forks slide the splined dog sleeves that lock one of them to
    the shaft. So every gear turns at its true speed whatever ratio is chosen (block meta: x2, x4, x0.5).
    All pairs have 60 teeth in all: centre distance 0.19.
    Contracts: FeSpinIn_SpeedBox (+Y), FeSpinOut_SpeedBox (-Y, x ratio), FeSpin_x2_Rev_Layshaft, FeSpin_x4/x2/x0.5_Gear."""
    materials()
    P = Part("feSpeedBox_Base")
    c, D = AXZ, 0.19
    zl = c - D
    paint = "paint_green2"
    base_plate(P, 0.29, 0.36, 0.028)
    # end walls: one casting outline up to the split line, half round above it
    out = [(-0.235, 0.028), (0.235, 0.028), (0.235, c), (0.205, c)] + arc(0, c, 0.205, 0, 180, 24)[1:-1] + [(-0.205, c), (-0.235, c)]
    for s in (-1, 1):
        y0, y1 = (0.285, 0.315) if s > 0 else (-0.315, -0.285)
        plate_xz(P, out, y0, y1, paint)
        # cast ribs from the bearing boss
        for a in (35, 90, 145):
            P.put(bm_box(0.11, 0.014, 0.016, M=T(0, s * 0.318, c) @ R(-a, "Y") @ T(0.14, 0, 0)), paint)
        bearing_cap(P, s * 0.315, s, ro=0.095, t=0.050, mat=paint)
        blind_cap(P, 0, s * 0.315, zl, s, r=0.048, t=0.022, mat=paint)
        for sx in (-1, 1):                                       # foot flange of the wall
            P.put(bm_box(0.05, 0.05, 0.02, M=T(sx * 0.20, s * 0.335, 0.038)), paint)
    # tub: sides with an inspection opening each, bottom with the oil
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.215, sx * 0.235))
        box(P, x0, x1, -0.285, 0.285, 0.028, 0.150, paint)
        box(P, x0, x1, -0.285, 0.285, 0.425, c, paint)
        for ya, yb in ((-0.285, -0.225), (0.225, 0.285), (-0.02, 0.02)):
            box(P, x0, x1, ya, yb, 0.150, 0.425, paint)
        xs = sx * 0.237
        for ya, yb in ((-0.225, -0.02), (0.02, 0.225)):                          # window frames with a bar guard
            for z in (0.156, 0.419):
                P.put(bm_box(0.008, yb - ya + 0.03, 0.022, M=T(xs, (ya + yb) / 2, z)), "steeldark")
            for y in (ya + 0.004, yb - 0.004):
                P.put(bm_box(0.008, 0.022, 0.27, M=T(xs, y, 0.2875)), "steeldark")
            for k in range(4):
                rod(P, (xs, ya, 0.205 + 0.055 * k), (xs, yb, 0.205 + 0.055 * k), 0.0045)
            for y in (ya + 0.004, yb - 0.004):
                for z in (0.156, 0.419):
                    hex_nut(P, "bolt", T(xs + sx * 0.004, y, z) @ AX("X" if sx > 0 else "-X"), af=0.012, h=0.006, washer=False)
        # split flange
        P.put(bm_box(0.040, 0.60, 0.018, M=T(sx * 0.232, 0, c - 0.009)), paint)
        P.put(bm_box(0.040, 0.60, 0.016, M=T(sx * 0.232, 0, c + 0.008)), "paint_yellow_guard")
        for k in range(6):
            hex_nut(P, "bolt", T(sx * 0.238, -0.25 + 0.10 * k, c + 0.016), af=0.017, h=0.010, stud=0.007)
    box(P, -0.215, 0.215, -0.285, 0.285, 0.028, 0.120, "iron")
    # guard over the gears: three hoops and bars, bolted to the split flange
    Mc = T(0, 0, c) @ R(90, "X")
    for y in (-0.255, 0.0, 0.255):
        band(P, T(0, y, c) @ R(90, "X"), 0.205, 0, 180, 0.030, 0.007, "paint_yellow_guard", 28)
    for k in range(9):
        a = radians(22 + 17 * k)
        rod(P, (0.203 * cos(a), -0.29, c + 0.203 * sin(a)), (0.203 * cos(a), 0.29, c + 0.203 * sin(a)), 0.0045)
    # shift gear: two forks on one rail, lever in a turret with a gate plate
    rx, rz = 0.150, c + 0.105
    rod(P, (rx, -0.285, rz), (rx, 0.285, rz), 0.009, "steel", 14)
    for y in (0.0, -0.1375):
        P.put(ring(0.018, 0.0, 0.040, 20), "bronze", T(rx, y, rz) @ AX("Y"))
        a = math.degrees(math.atan2(rz - c, rx))
        band(P, T(0, y, c) @ R(90, "X"), 0.049, a - 82, a + 82, 0.012, 0.016, "bronze", 18)
        d0, d1 = Vector((0.060 * cos(radians(a)), 0, 0.060 * sin(radians(a)))), Vector((rx, 0, rz - c))
        flat(P, d0 + Vector((0, y, c)), d1 + Vector((0, y, c)), 0.022, 0.010, (0, 1, 0), "bronze")
    tx, tz = 0.150, c + 0.150
    P.put(bm_box(0.052, 0.070, 0.050, M=T(tx, 0, tz + 0.012)), paint)
    P.put(bm_lathe([(0.012, 0), (0.026, 0), (0.024, 0.026), (0.012, 0.034)], 24), paint, T(tx, 0, tz + 0.037))
    rod(P, (tx, 0, rz), (tx + 0.012, -0.030, c + 0.335), 0.0075, "steel", 14)
    ball(P, (tx + 0.013, -0.033, c + 0.348), 0.021, "markblack")
    P.put(bm_box(0.007, 0.16, 0.060, M=T(tx + 0.030, 0, tz + 0.010)), "brass")                     # gate plate: x4 / x2 / x0.5
    for y in (-0.055, 0.0, 0.055):
        P.put(bm_box(0.003, 0.006, 0.034, M=T(tx + 0.034, y, tz + 0.012)), "markblack")
    # oil: filler, level glass, drain; nameplate
    P.put(bm_lathe([(0, 0), (0.020, 0), (0.020, 0.020), (0.013, 0.024), (0, 0.024)], 6), "brass", T(-0.236, 0.235, c + 0.016))
    P.put(ring(0.024, 0.0, 0.010, 24), "brass", T(-0.237, -0.255, 0.115) @ AX("X"))
    P.put(bm_cyl(0.016, 0.012, 20, M=T(-0.238, -0.255, 0.115) @ AX("X")), "glass")
    hex_nut(P, "brass", T(-0.236, 0.19, 0.062) @ AX("-X"), af=0.024, h=0.012)
    nameplate(P, T(-0.2355, 0.0, 0.088) @ R(90, "Z"), w=0.15, h=0.062)
    hazard_edge(P, -0.235, 0.235, -0.3165, 0.052, 0.030)
    ob = finish(P)

    o = (0, 0, c)
    gi = Part("FeSpinIn_SpeedBox")
    shaft(gi, 0.172, 0.47)
    coupling(gi, +1, hub_len=0.065)
    gear(gi, 40, D * 2 / 3, 0.044, 0.20, (0, -1), True, 0.0, (0.072, 0.056), 0.5, 6)
    gi.build(origin=o, parent=ob)
    go = Part("FeSpinOut_SpeedBox")
    shaft(go, -0.47, -0.245)
    coupling(go, -1, hub_len=0.065)
    go.put(bm_lathe([(0, -0.25), (0.028, -0.25), (0.028, 0.170), (0, 0.170)], 28), "steel", AX("Y"))
    for y in (0.0, -0.1375):                                                      # dog sleeves on splines, fork groove
        go.put(bm_lathe([(0.028, y - 0.026), (0.046, y - 0.026), (0.046, y - 0.009), (0.038, y - 0.008), (0.038, y + 0.008),
                         (0.046, y + 0.009), (0.046, y + 0.026), (0.028, y + 0.026)], 32), "steel", AX("Y"))
        for k in range(6):
            go.put(bm_box(0.008, 0.074, 0.005, M=R(60 * k, "Y") @ T(0, y, 0.029)), "steeldark")
            for s in (-1, 1):
                go.put(bm_box(0.011, 0.010, 0.012, M=R(60 * k + 30, "Y") @ T(0, y + s * 0.030, 0.038)), "steel")
    go.build(origin=o, parent=ob)
    for name, N, y in (("FeSpin_x4_GearHigh", 20, 0.07), ("FeSpin_x2_GearMid", 30, -0.07), ("FeSpin_x0.5_GearLow", 48, -0.205)):
        g = Part(name)
        gear(g, N, D * N / 60, 0.044, y, (0, -1), True, 0.034, (0.050 if N > 20 else 0.0, 0.050), 0.5, 6 if N > 30 else 0)
        g.put(ring(0.0345, 0.0292, 0.050, 28), "bronze", T(0, y, 0) @ AX("Y"))
        for s in (-1, 1):
            if N == 48 and s < 0:
                continue
            for k in range(6):                                                     # dog teeth facing the sleeve
                g.put(bm_box(0.011, 0.006, 0.010, M=R(60 * k, "Y") @ T(0, y + s * 0.0245, 0.040)), "steel")
        g.build(origin=o, parent=ob)
    la = Part("FeSpin_x2_Rev_Layshaft")
    la.put(bm_lathe([(0, -0.312), (0.022, -0.312), (0.022, 0.312), (0, 0.312)], 28), "steel", AX("Y"))
    for N, y in ((20, 0.20), (40, 0.07), (30, -0.07), (12, -0.205)):
        gear(la, N, D * N / 60, 0.044, y, (0, 1), False, 0.0, (0.038 if N > 20 else 0.0, 0.052), 0.5, 5 if N > 20 else 0)
    la.build(origin=(0, 0, zl), parent=ob)
    return ob


# =============================================================================================== torque regulator
def build_torque_regulator():
    """Regulador de Torque: adjustable slipping clutch. The input bell carries steel plates, the output hub friction
    discs between them; six springs press the stack. The handwheel screw moves a yoke with a thrust ring that loads
    the springs: more load, more torque before the plates slip (scale 25 / 50 / 75 / 100 %). A flyball governor on a
    closed bevel box over the input shaft eases the yoke when the line overspeeds.
    Contracts: FeSpinIn_Regulator (+Y), FeSpinOut_Regulator (-Y), FeSpin_x1.5_Governor (local +Y up)."""
    materials()
    P = Part("feTorqueRegulator_Base")
    c, paint = AXZ, "paint_blue"
    base_plate(P, 0.27, 0.42, 0.030)
    for sx in (-1, 1):
        box(P, *sorted((sx * 0.165, sx * 0.235)), -0.41, 0.41, 0.030, 0.070, "frame")
    for y in (-0.345, 0.345):
        pillow_block(P, y, c, 0.070, paint, foot_w=0.10, depth=0.080)
    # bevel box of the governor, on its own column
    gy = 0.205
    P.put(bm_lathe([(SH_R + 0.0015, -0.090), (0.078, -0.090), (0.082, -0.078), (0.105, -0.070), (0.112, -0.050), (0.112, 0.050),
                    (0.105, 0.070), (0.082, 0.078), (0.078, 0.090), (SH_R + 0.0015, 0.090)], 40), paint, T(0, gy, c) @ AX("Y"))
    P.put(bm_box(0.27, 0.020, 0.030, M=T(0, gy, c)), paint)
    for sx in (-1, 1):
        for yy in (-0.0, ):
            hex_nut(P, "bolt", T(sx * 0.124, gy + yy, c + 0.015), af=0.016, h=0.010, stud=0.006)
    P.put(bm_frustum(0.13, 0.055, 0.080, 0.045, 0.070, c - 0.080, cy=gy), paint)
    P.put(bm_box(0.29, 0.13, 0.018, M=T(0, gy, 0.079)), paint)
    anchors(P, [(-0.125, gy), (0.125, gy)], 0.088)
    P.put(bm_lathe([(0.012, 0.095), (0.060, 0.095), (0.052, 0.125), (0.034, 0.140), (0.034, 0.185), (0.026, 0.192), (0.012, 0.192)], 28), paint,
          T(0, gy, c))
    P.put(ring(0.019, 0.0115, 0.012, 20), "bronze", T(0, gy, c + 0.194))
    grease_nipple(P, T(0, gy - 0.034, c + 0.165) @ AX("-Y"))
    # guard hoop over the clutch bell (yellow, open sides)
    for y in (-0.105, 0.085):
        band(P, T(0, y, c) @ R(90, "X"), 0.196, -8, 188, 0.022, 0.006, "paint_yellow_guard", 28)
        for sx in (-1, 1):
            box(P, *sorted((sx * 0.194, sx * 0.202)), y - 0.011, y + 0.011, 0.070, c - 0.026, "paint_yellow_guard")
    for k in range(5):
        a = radians(30 + 30 * k)
        rod(P, (0.199 * cos(a), -0.115, c + 0.199 * sin(a)), (0.199 * cos(a), 0.095, c + 0.199 * sin(a)), 0.0045)
    # throw-out yoke: cross shaft low in two brackets, two arms past the thrust ring up to a tie bar
    yt, zt, zp = -0.243, c + 0.235, 0.215
    P.put(ring(0.094, 0.0605, 0.026, 40), "bronze", T(0, yt, c) @ AX("Y"))
    P.put(ring(0.100, 0.090, 0.016, 40), "steel", T(0, yt, c) @ AX("Y"))
    rod(P, (-0.20, yt, zp), (0.20, yt, zp), 0.012, "steel", 16)
    for sx in (-1, 1):
        box(P, *sorted((sx * 0.170, sx * 0.196)), yt - 0.030, yt + 0.030, 0.070, zp + 0.022, paint)
        x = sx * 0.125
        plate_yz(P, [(yt - 0.020, zp - 0.022), (yt + 0.020, zp - 0.022), (yt + 0.017, c), (yt + 0.013, zt + 0.012), (yt - 0.013, zt + 0.012),
                     (yt - 0.017, c)], x - 0.007, x + 0.007, "paint_red")
        P.put(bm_cyl(0.011, 0.050, 16, M=T(sx * 0.115, yt, c) @ AX("X")), "steel")                    # trunnion
        hex_nut(P, "bolt", T(sx * 0.133, yt, c) @ AX("X" if sx > 0 else "-X"), af=0.018, h=0.009)
        P.put(ring(0.020, 0.012, 0.030, 20), "bronze", T(sx * 0.155, yt, zp) @ AX("X"))
    P.put(bm_box(0.264, 0.022, 0.022, M=T(0, yt, zt)), "paint_red")
    # setting screw: post at the front, nut block on the tie bar, handwheel facing the player, scale with a pointer
    sxx = 0.105
    P.put(bm_box(0.038, 0.030, zt - 0.070 + 0.030, M=T(0.215, -0.355, (zt + 0.100) / 2)), paint)
    P.put(bm_box(0.150, 0.030, 0.040, M=T(0.155, -0.355, zt)), paint)
    P.put(bm_box(0.034, 0.034, 0.034, M=T(sxx, yt, zt)), "bronze")
    rod(P, (sxx, -0.420, zt), (sxx, -0.170, zt), 0.0085, "steel", 16)
    if hi():
        P.put(bm_helix(0.0082, 0.0018, 26, 0.115, 16, 6, T(sxx, -0.335, zt) @ AX("Y")), "steel")
    handwheel(P, T(sxx, -0.425, zt) @ AX("-Y"), 0.070)
    P.put(bm_box(0.004, 0.150, 0.040, M=T(sxx + 0.052, -0.270, zt + 0.030)), "brass")
    P.put(bm_box(0.004, 0.030, 0.012, M=T(sxx + 0.048, -0.340, zt + 0.012)), "brass")
    for k in range(4):
        P.put(bm_box(0.003, 0.004 if k < 3 else 0.007, 0.026, M=T(sxx + 0.055, -0.325 + 0.035 * k, zt + 0.030)), "markblack")
    P.put(bm_box(0.036, 0.004, 0.008, M=T(sxx + 0.034, -0.250, zt + 0.018)), "paint_red")
    # governor linkage: bell crank from the sleeve to the yoke
    gz = c + 0.200
    zs = gz + 0.045
    rod(P, (0.0, gy - 0.026, zs - 0.007), (0.0, 0.120, zs - 0.007), 0.0055)
    P.put(bm_box(0.020, 0.024, 0.024, M=T(0.0, 0.118, zs - 0.007)), "bronze")
    rod(P, (0.0, 0.118, zs - 0.007), (0.0, yt, zt), 0.0055)
    P.put(bm_box(0.010, 0.016, zs - 0.007 - (c + 0.204), M=T(0.0, 0.085, (zs - 0.007 + c + 0.204) / 2)), "steeldark")
    nameplate(P, T(-0.2355, 0.0, 0.051) @ R(90, "Z"), w=0.09, h=0.034)
    hazard_edge(P, -0.26, 0.26, -0.4215, 0.015, 0.026)
    ob = finish(P)

    o = (0, 0, c)
    gi = Part("FeSpinIn_Regulator")
    shaft(gi, 0.062, 0.47)
    coupling(gi, +1, hub_len=0.065)
    gi.put(bm_lathe([(0, 0.052), (0.150, 0.052), (0.168, 0.060), (0.170, 0.070), (0.166, 0.078), (0.090, 0.082), (0.075, 0.104), (0, 0.104)], 56),
           "iron", AX("Y"))
    gi.put(ring(0.171, 0.152, 0.014, 56), "iron", T(0, -0.098, 0) @ AX("Y"))
    for k in range(9):                                                            # bell fingers: the plates show between them
        gi.put(bm_box(0.040, 0.158, 0.012, M=R(40 * k, "Y") @ T(0, -0.022, 0.163)), "iron")
        hex_nut(gi, "bolt", R(40 * k, "Y") @ T(0, -0.105, 0.160) @ AX("-Y"), af=0.013, h=0.007, washer=False)
    for y in (0.020, -0.020, -0.060):                                             # driven steel plates with their tabs
        gi.put(ring(0.150, 0.085, 0.009, 48), "steel", T(0, y, 0) @ AX("Y"))
        for k in range(9):
            gi.put(bm_box(0.022, 0.008, 0.016, M=R(40 * k, "Y") @ T(0, y, 0.152)), "steel")
    gi.build(origin=o, parent=ob)
    go = Part("FeSpinOut_Regulator")
    shaft(go, -0.47, 0.030)
    coupling(go, -1, hub_len=0.065)
    go.put(ring(0.080, 0.050, 0.120, 40), "steeldark", T(0, -0.020, 0) @ AX("Y"))
    for y in (0.040, 0.0, -0.040):                                                # friction discs (organic lining)
        go.put(ring(0.144, 0.078, 0.022, 48), "friction", T(0, y, 0) @ AX("Y"))
    go.put(ring(0.146, 0.060, 0.016, 48), "iron", T(0, -0.076, 0) @ AX("Y"))       # pressure plate
    go.put(ring(0.128, 0.056, 0.016, 48), "iron", T(0, -0.212, 0) @ AX("Y"))       # spring carrier against the thrust ring
    for k in range(6):
        Mk = R(60 * k, "Y") @ T(0, 0, 0.102)
        go.put(bm_helix(0.015, 0.0032, 7, 0.120, 18 if hi() else 8, 8 if hi() else 4, Mk @ T(0, -0.144, 0) @ AX("Y")), "spring")
        go.put(bm_cyl(0.007, 0.150, 10, M=Mk @ T(0, -0.145, 0) @ AX("Y")), "steel")
        hex_nut(go, "bolt", Mk @ T(0, -0.219, 0) @ AX("-Y"), af=0.014, h=0.006, washer=False)
    go.build(origin=o, parent=ob)
    gv = Part("FeSpin_x1.5_Governor")
    flyballs(gv, 0.225, 0.110, 0.090, 0.045, 2, 0.033, 0.0095, z0=-0.03)
    to_local(gv, (0, 0, 0), (90, 0, 0))
    gv.build(origin=(0, gy, gz), rot=(90, 0, 0), parent=ob)
    return ob


# =============================================================================================== torque gauge
def build_torque_gauge():
    """Medidor de Torque: a closed bevel housing that joins the shafts of all six sides, with an instrument desk on
    its front top edge: torque on the left dial, a revolution counter on the right one, whose hand is geared to the
    shaft (one turn of the hand = four of the shaft) and really turns.
    Contracts: FeSpin_Gauge1..6 (hubs, local +Y outwards), FeSpin_x0.25_GaugeDial."""
    materials()
    P = Part("feTorqueGauge_Base")
    c, h, paint = AXZ, 0.215, "paint_cream"
    # chamfered cast housing: three crossed prisms leave the eight corners cut
    k = 0.060
    octo = [(-h, -h + k), (-h + k, -h), (h - k, -h), (h, -h + k), (h, h - k), (h - k, h), (-h + k, h), (-h, h - k)]
    P.put(bm_prism(octo, -h + 0.012, h - 0.012, M=T(0, 0, c)), paint)
    P.put(bm_prism([(x * 0.90, y * 0.90) for x, y in octo], -h, h, M=T(0, 0, c)), paint)
    P.put(bm_prism([(x * 1.07, y * 1.07) for x, y in octo], -0.013, 0.013, M=T(0, 0, c)), paint)          # split flange
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = Vector((sx, sy, 0)) * (h - k / 2 + 0.006)
            hex_nut(P, "bolt", T(q.x, q.y, c + 0.013), af=0.018, h=0.011, stud=0.007)
            for t in (-1, 1):
                q = Vector((sx * (h + 0.006), t * 0.10, 0)) if sy > 0 else Vector((t * 0.10, sx * (h + 0.006), 0))
                hex_nut(P, "bolt", T(q.x, q.y, c + 0.013), af=0.015, h=0.009, washer=False)
    faces = {"Y": R(0, "Z"), "-Y": R(180, "Z"), "X": R(-90, "Z"), "-X": R(90, "Z"), "Z": R(90, "X"), "-Z": R(-90, "X")}
    for key, Mf in faces.items():
        M = T(0, 0, c) @ Mf
        P.put(bm_lathe([(SH_R + 0.0015, h - 0.004), (0.128, h - 0.004), (0.124, h + 0.014), (0.100, h + 0.018), (0.094, h + 0.052),
                        (0.088, h + 0.060), (SH_R + 0.0015, h + 0.060)], 44), paint, M @ AX("Y"))
        P.put(bm_lathe([(SH_R + 0.0015, h + 0.05), (0.066, h + 0.05), (0.066, h + 0.066), (SH_R + 0.0015, h + 0.066)], 36), "bronze", M @ AX("Y"))
        bolts_ring(P, M @ T(0, h + 0.016, 0) @ AX("Y"), 0.112, 6, 0.015)
        grease_nipple(P, M @ R(45, "Y") @ T(0, h + 0.038, 0.097))
    # four legs: angle irons from the lower corners to pads on the floor
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = Vector((sx * 0.175, sy * 0.175, c - 0.10))
            b = Vector((sx * 0.285, sy * 0.285, 0.018))
            n = Vector((sx, -sy, 0))
            flat(P, a, b, 0.046, 0.012, n, "frame")
            flat(P, a + Vector((sx, sy, 0)) * 0.012, b + Vector((sx, sy, 0)) * 0.012, 0.012, 0.046, n, "frame")
            box(P, b.x - 0.050, b.x + 0.050, b.y - 0.050, b.y + 0.050, 0, 0.016, "frame")
            hex_nut(P, "bolt", T(b.x - sx * 0.026, b.y + sy * 0.026, 0.016), af=0.022, h=0.013, stud=0.010)
            P.put(bm_box(0.075, 0.075, 0.060, M=T(sx * 0.172, sy * 0.172, c - 0.115)), paint)
        rod(P, (sx * 0.265, -0.265, 0.075), (sx * 0.265, 0.265, 0.075), 0.010, "frame", 12)
    # instrument desk over the front top edge, on two brackets
    n = Vector((0, -1, 1)).normalized()
    ctr = Vector((0, -0.268, c + 0.268))
    Md = T(*ctr) @ Matrix(((1, 0, 0, 0), (0, n.z, n.y, 0), (0, -n.y, n.z, 0), (0, 0, 0, 1)))
    for sx in (-1, 1):
        x = sx * 0.165
        P.put(bm_box(0.200, 0.190, 0.020, M=T(x, 0, -0.034)), paint, Md)
        P.put(bm_box(0.040, 0.090, 0.075, M=T(sx * 0.150, 0, -0.075)), paint, Md)
        for qx in (-1, 1):
            for qy in (-1, 1):
                hex_nut(P, "bolt", Md @ T(x + qx * 0.086, qy * 0.081, -0.024), af=0.013, h=0.006, washer=False)
        dial(P, Md @ T(x, 0, 0.004), 0.082, full=sx > 0, case="brass")
    P.put(bm_box(0.150, 0.030, 0.016, M=T(0, 0.080, -0.034)), paint, Md)
    pointer(P, Md @ T(-0.165, 0, 0.004), 0.082, -38)
    P.put(bm_cyl(0.004, 0.012, 12, M=T(0.165, 0, 0.0115)), "steel", Md)                          # spindle of the counter hand
    # drive of the counter: flexible shaft from the top bearing cap to the case; torque capsule line to the other dial
    tube(P, [(0.070, -0.070, c + h + 0.030), (0.105, -0.105, c + h + 0.090), (0.165, -0.150, c + h + 0.110), (0.165, -0.205, c + h + 0.075)], 0.0085,
         "markblack", bend=0.04, segs=12, weld=False)
    tube(P, [(-0.070, -0.070, c + h + 0.030), (-0.105, -0.105, c + h + 0.090), (-0.165, -0.150, c + h + 0.110), (-0.165, -0.205, c + h + 0.075)], 0.006,
         "copper", bend=0.04, segs=12, weld=False)
    for sx in (-1, 1):
        P.put(bm_lathe([(0, 0), (0.014, 0), (0.014, 0.018), (0.010, 0.026), (0, 0.026)], 6), "brass",
              T(sx * 0.070, -0.070, c + h + 0.012))
    nameplate(P, T(0.145, -h - 0.0005, c + 0.105) @ R(180, "Z"), w=0.085, h=0.045)
    hex_nut(P, "brass", T(0.14, -0.14, c - h + 0.002) @ AX("-Z"), af=0.022, h=0.010)
    ob = finish(P)
    rots = [(0, 0, 0), (0, 0, 180), (0, 0, -90), (0, 0, 90), (90, 0, 0), (-90, 0, 0)]
    for i, rot in enumerate(rots, 1):
        g = Part("FeSpin_Gauge%d" % i)
        shaft(g, 0.20, 0.47)
        coupling(g, +1, hub_len=0.070)
        g.build(origin=(0, 0, c), rot=rot, parent=ob)
    hand = Part("FeSpin_x0.25_GaugeDial")                                        # local +Y = the face normal, +Z = up the face
    hand.put(bm_prism([(-0.0028, -0.022), (0.0028, -0.022), (0.0042, 0.0), (0.0008, 0.060), (-0.0008, 0.060), (-0.0042, 0.0)], -0.0008, 0.0008,
                      M=R(90, "X")), "paint_red")
    hand.put(bm_cyl(0.0065, 0.005, 14, M=AX("Y")), "bolt")
    ang = math.degrees(math.atan2(n.z, -n.y))
    hand.build(origin=tuple(Md @ Vector((0.165, 0, 0.0145))), rot=(ang, 0, 180), parent=ob, bevel=0.0)
    return ob


# =============================================================================================== hand crank
def build_crank():
    """Manivela: hand-cranked dynamo. The crank turns a heavy flywheel on a steel A-frame; at the back a flat belt
    (0.10 : 0.045, Crank.cs PulleyRatio) speeds up a small DC dynamo that charges the battery on the tray.
    Contracts (Crank.cs): feCrank_Rotor (0, 0, 0.62), feCrank_DynamoPulley (0, 0.42, 0.17), feCrank_Module and
    feCrank_Battery (shown with their items), WireOffset."""
    materials()
    P = Part("feCrank_Base")
    za, zd, yp = 0.62, 0.17, 0.42
    paint = "paint_green2"
    # sole frame: two channels, cross planks bolted on
    for sx in (-1, 1):
        box(P, *sorted((sx * 0.400, sx * 0.460)), -0.470, 0.470, 0.0, 0.040, "frame")
    for k, y in enumerate((-0.385, -0.225, -0.065, 0.095, 0.255, 0.405)):
        wood(P, bm_box(0.960, 0.150 if k < 5 else 0.130, 0.024), T(0, y, 0.052) @ R((-0.5, 0.3, -0.2, 0.4, -0.3, 0.2)[k], "Z"), "X")
        for sx in (-1, 1):
            for dy in (-0.035, 0.035):
                rivet(P, "bolt", T(sx * 0.430, y + dy, 0.064), r=0.008)
    zf = 0.064
    # A-frames of angle iron with a gusset head and the bearing on it
    for y, s in ((-0.265, -1), (0.285, 1)):
        for sx in (-1, 1):
            a, b = Vector((sx * 0.330, y, zf + 0.008)), Vector((sx * 0.052, y, za - 0.050))
            flat(P, a, b, 0.044, 0.007, (0, 1, 0), paint)
            n = Vector((0, 0, 1)).cross((b - a).normalized())
            flat(P, a + Vector((sx * 0.018, -s * 0.018, 0)), b + Vector((sx * 0.018, -s * 0.018, 0)), 0.036, 0.007, ((b - a).cross(Vector((0, 1, 0)))), paint)
            P.put(bm_box(0.095, 0.075, 0.010, M=T(sx * 0.330, y, zf + 0.005)), "steeldark")
            for q in (-1, 1):
                hex_nut(P, "bolt", T(sx * 0.330 + q * 0.034, y - 0.020 * s * -1, zf + 0.010), af=0.018, h=0.010)
        flat(P, (-0.205, y - s * 0.010, 0.300), (0.205, y - s * 0.010, 0.300), 0.036, 0.007, (0, 1, 0), paint)
        plate_xz(P, [(-0.095, za - 0.115), (0.095, za - 0.115), (0.070, za - 0.032), (-0.070, za - 0.032)], *sorted((y + s * 0.004, y + s * 0.012)), paint)
        for sx in (-1, 1):
            for z in (0.300, za - 0.090):
                x = sx * (0.190 if z < 0.4 else 0.068)
                hex_nut(P, "bolt", T(x, y + s * (0.004 if z < 0.4 else 0.012), z) @ AX("Y" if s > 0 else "-Y"), af=0.015, h=0.008, washer=False)
        P.put(bm_box(0.160, 0.070, 0.014, M=T(0, y, za - 0.040)), paint)
        bearing_stand(P, 0, y, za, za - 0.04, 0.05, 0.05, 0.058, "iron", r=0.024)
        P.put(bm_box(0.080, 0.050, 0.030, M=T(0, y, za - 0.030)), "iron")
    for sx in (-1, 1):
        rod(P, (sx * 0.200, -0.262, 0.300), (sx * 0.200, 0.282, 0.300), 0.008, "steel", 12)
    # dynamo: yoke barrel between the frames, end shields, pole bolts, feet, brush end open at the front
    M = T(0, 0, zd) @ AX("Y")
    r = 0.080
    P.put(bm_lathe([(r * 0.8, 0.020), (r, 0.020), (r + 0.004, 0.026), (r + 0.004, 0.204), (r, 0.210), (r * 0.8, 0.210)], 40), "paint_blue", M)
    P.put(bm_lathe([(0, 0.205), (r + 0.001, 0.205), (r - 0.002, 0.222), (0.045, 0.236), (0.030, 0.252), (0, 0.252)], 40), "iron", M)
    P.put(bm_lathe([(0, -0.092), (0.028, -0.092), (0.032, -0.082), (0.060, -0.074), (0.062, -0.060), (0, -0.060)], 32), "iron", M)
    for k in range(3):
        a = 30 + 120 * k
        P.put(bm_box(0.014, 0.090, 0.010, M=T(0, 0, zd) @ R(a, "Y") @ T(0, -0.022, 0.060)), "iron")
    P.put(bm_lathe([(0, -0.062), (0.030, -0.062), (0.030, -0.014), (0, -0.014)], 28), "copper", M)                     # commutator
    for k in range(18 if hi() else 0):
        P.put(bm_box(0.0015, 0.046, 0.002, M=T(0, 0, zd) @ R(20 * k, "Y") @ T(0, -0.038, 0.0300)), "markblack")
    P.put(bm_lathe([(0.032, 0.0), (0.066, 0.0), (0.068, 0.022), (0.032, 0.022)], 32), "winding", M)
    for sx in (-1, 1):                                                                                       # brush holders
        P.put(bm_box(0.026, 0.024, 0.018, M=T(sx * 0.044, -0.038, zd)), "brass")
        P.put(bm_box(0.012, 0.016, 0.012, M=T(sx * 0.032, -0.038, zd)), "soot")
        rod(P, (sx * 0.052, -0.038, zd), (sx * 0.052, 0.022, zd), 0.004, "brass", 8)
    for k in range(4):
        Mk = T(0, 0.115, zd) @ R(45 + 90 * k, "Y") @ T(0, 0, r + 0.003)
        hex_nut(P, "bolt", Mk, af=0.018, h=0.009, washer=False)
    for y in (0.055, 0.175):
        P.put(bm_box(0.210, 0.030, 0.012, M=T(0, y, zf + 0.006)), "iron")
        for sx in (-1, 1):
            plate_xz(P, [(sx * 0.095, zf + 0.010), (sx * 0.030, zf + 0.010), (sx * 0.030, zd - r + 0.004), (sx * 0.062, zd - 0.045)][::sx], y - 0.010, y + 0.010, "iron")
            hex_nut(P, "bolt", T(sx * 0.093, y, zf + 0.012), af=0.016, h=0.009, washer=False)
    P.put(bm_box(0.080, 0.055, 0.032, M=T(0.052, 0.115, zd + r + 0.004) @ R(28, "Y")), "slate")
    # outboard bearing of the dynamo pulley
    P.put(bm_frustum(0.045, 0.022, 0.028, 0.018, zf, zd - 0.012, cy=0.340), "iron")
    P.put(ring(0.030, 0.0135, 0.036, 24), "iron", T(0, 0.340, zd) @ AX("Y"))
    P.put(ring(0.0175, 0.0128, 0.042, 20), "bronze", T(0, 0.340, zd) @ AX("Y"))
    belt(P, (0, za), 0.1015, (0, zd), 0.0465, yp, w=0.030, t=0.004)
    # belt guard: yellow hoop frame at the back
    # line insulator on its post (wire anchor), cable from the dynamo
    ix, iy = 0.35, -0.22
    P.put(bm_box(0.080, 0.080, 0.010, M=T(ix, iy, zf + 0.005)), "steeldark")
    P.put(bm_box(0.034, 0.034, 0.360, M=T(ix, iy, zf + 0.180)), paint)
    P.put(bm_box(0.060, 0.060, 0.010, M=T(ix, iy, zf + 0.365)), "steeldark")
    insulator(P, ix, iy, zf + 0.370, h=0.160, r=0.034)
    tube(P, [(0.060, 0.115, zd + 0.095), (0.110, 0.080, zd + 0.110), (0.165, -0.060, 0.135), (0.200, iy, 0.120), (ix, iy + 0.024, 0.150),
             (ix, iy + 0.024, 0.415), (ix, iy, 0.455 + 0.010)], 0.008, "rubber", bend=0.035, segs=12, weld=False)
    # charging panel on the other side: ammeter and cut-out switch, facing the player
    qx, qy, qz = -0.350, -0.300, 0.540
    P.put(bm_box(0.080, 0.080, 0.010, M=T(qx, qy + 0.05, zf + 0.005)), "steeldark")
    P.put(bm_box(0.034, 0.034, 0.400, M=T(qx, qy + 0.05, zf + 0.200)), paint)
    P.put(bm_box(0.170, 0.060, 0.230, M=T(qx, qy + 0.005, qz)), paint)
    P.put(bm_box(0.182, 0.008, 0.242, M=T(qx, qy - 0.028, qz)), "slate")
    dial(P, T(qx, qy - 0.034, qz + 0.040) @ AX("-Y"), 0.062, red=21, case="brass")
    pointer(P, T(qx, qy - 0.034, qz + 0.040) @ AX("-Y"), 0.062, 38)
    for sx in (-1, 1):
        P.put(bm_box(0.012, 0.018, 0.026, M=T(qx + sx * 0.030, qy - 0.040, qz - 0.052)), "copper")
        P.put(bm_box(0.012, 0.018, 0.020, M=T(qx + sx * 0.030, qy - 0.040, qz - 0.096)), "copper")
        P.put(bm_box(0.007, 0.010, 0.066, M=T(qx + sx * 0.030, qy - 0.046, qz - 0.074)), "copper")
        for z in (qz + 0.108, qz - 0.108):
            hex_nut(P, "bolt", T(qx + sx * 0.078, qy - 0.032, z) @ AX("-Y"), af=0.012, h=0.006, washer=False)
    P.put(bm_box(0.080, 0.012, 0.014, M=T(qx, qy - 0.052, qz - 0.094)), "markblack")
    tube(P, [(-0.060, 0.022, zd), (-0.110, -0.060, 0.110), (-0.250, -0.160, 0.090), (qx + 0.030, qy + 0.040, 0.110), (qx + 0.030, qy + 0.040, 0.440)],
         0.007, "rubber", bend=0.035, segs=12, weld=False)
    hazard_edge(P, -0.470, 0.470, -0.4635, 0.052, 0.022)
    nameplate(P, T(0, -0.2580, 0.300), w=0.110, h=0.032)
    ob = finish(P)

    F = Part("feCrank_Rotor")                                                    # pivot on the axle, axis = local +Y
    F.put(bm_lathe([(0, -0.405), (0.021, -0.405), (0.0225, -0.402), (0.0225, 0.452), (0.021, 0.455), (0, 0.455)], 28), "steel", AX("Y"))
    flywheel(F, 0.275, 0.060, 0.0, rim=0.052, hub=0.052, spokes=6, a0=15)
    pulley(F, 0.100, 0.034, yp, spokes=5, hub=0.036, mat="iron")
    for y in (-0.222, 0.236):
        F.put(ring(0.036, 0.0, 0.016, 24), "steeldark", T(0, y, 0) @ AX("Y"))
    # crank arm (forged, tapered) with the loose wooden grip on its pin
    ya, th = -0.385, 0.165
    n = 10
    arm = [(0.034 * cos(t), 0.034 * sin(t)) for t in [pi * k / n for k in range(n + 1)]] + \
          [(0.021 * cos(t), -th + 0.021 * sin(t)) for t in [pi + pi * k / n for k in range(n + 1)]]
    F.put(bm_prism(arm, -0.010, 0.010, M=T(0, ya, 0) @ R(-90, "X") @ R(180, "X") @ R(180, "Z")), "steeldark")
    F.put(ring(0.036, 0.0, 0.036, 28), "steeldark", T(0, ya, 0) @ AX("Y"))
    hex_nut(F, "bolt", T(0, -0.402, 0) @ AX("-Y"), af=0.030, h=0.014, washer=True)
    F.put(bm_cyl(0.008, 0.115, 14, M=T(0, -0.438, th) @ AX("Y")), "steel")
    wood(F, bm_lathe([(0.008, 0.0), (0.017, 0.002), (0.0205, 0.020), (0.0190, 0.045), (0.0215, 0.070), (0.016, 0.085), (0.008, 0.087)], 24),
         T(0, -0.398, th) @ AX("-Y"))
    hex_nut(F, "bolt", T(0, -0.486, th) @ AX("-Y"), af=0.017, h=0.008, washer=False)
    F.build(origin=(0, 0, za), parent=ob)
    D = Part("feCrank_DynamoPulley")
    pulley(D, 0.045, 0.034, 0.0, mat="iron")
    D.put(bm_lathe([(0, -0.175), (0.0120, -0.175), (0.0120, 0.030), (0, 0.030)], 20), "steel", AX("Y"))
    hex_nut(D, "bolt", T(0, 0.021, 0) @ AX("Y"), af=0.022, h=0.012, washer=True)
    for k in range(3):                                                            # holes, so that it reads as turning
        D.put(bm_cyl(0.008, 0.002, 14, M=R(120 * k, "Y") @ T(0, 0.0212, 0.030) @ AX("Y")), "soot")
    D.build(origin=(0, yp, zd), parent=ob)

    bx, by = 0.35, 0.02
    N = Part("feCrank_Module")                                                   # battery tray of angle iron
    N.put(bm_box(0.220, 0.300, 0.008, M=T(bx, by, zf + 0.014)), "steeldark")
    for sx in (-1, 1):
        for sy in (-1, 1):
            E.angle_post(N, bx + sx * 0.112, by + sy * 0.152, -sx, -sy, zf, 0.330, 0.024, 0.005, "paint_yellow_guard")
    for z in (0.090, 0.325):
        for sy in (-1, 1):
            N.put(bm_box(0.224, 0.005, 0.022, M=T(bx, by + sy * 0.150, z)), "paint_yellow_guard")
        for sx in (-1, 1):
            N.put(bm_box(0.005, 0.300, 0.022, M=T(bx + sx * 0.110, by, z)), "paint_yellow_guard")
    N.put(bm_box(0.060, 0.022, 0.050, M=T(bx - 0.060, by - 0.163, 0.300)), "slate")
    for sx in (-1, 1):
        hex_nut(N, "brass", T(bx - 0.060 + sx * 0.016, by - 0.174, 0.300) @ AX("-Y"), af=0.013, h=0.007, washer=True)
    N.build(parent=ob)
    A = Part("feCrank_Battery")
    A.put(bm_box(0.172, 0.250, 0.150, M=T(bx, by, zf + 0.018 + 0.075)), "markblack")
    A.put(bm_box(0.180, 0.258, 0.022, M=T(bx, by, zf + 0.018 + 0.158)), "slate")
    for k in range(6):
        A.put(bm_cyl(0.012, 0.010, 14, M=T(bx, by - 0.095 + 0.038 * k, zf + 0.190)), "paint_yellow_guard")
    A.put(bm_box(0.004, 0.150, 0.080, M=T(bx - 0.087, by, zf + 0.090)), "paint_red")
    zt = zf + 0.187
    for sy, m in ((-0.100, "paint_red"), (0.100, "markblack")):
        A.put(bm_cyl(0.010, 0.026, 14, M=T(bx + 0.056, by + sy, zt + 0.013)), "steeldark")
        A.put(bm_box(0.030, 0.024, 0.018, M=T(bx + 0.056, by + sy, zt + 0.018)), "copper")
    tube(A, [(bx + 0.056, by - 0.100, zt + 0.020), (bx + 0.040, by - 0.120, zt + 0.055), (bx - 0.044, by - 0.150, 0.330), (bx - 0.044, by - 0.178, 0.302)], 0.006,
         "paint_red", bend=0.02, segs=10, weld=False)
    tube(A, [(bx + 0.056, by + 0.100, zt + 0.020), (bx + 0.020, by + 0.090, zt + 0.060), (bx - 0.076, by - 0.120, 0.345), (bx - 0.076, by - 0.178, 0.302)], 0.006,
         "markblack", bend=0.02, segs=10, weld=False)
    A.build(parent=ob)
    empty("WireOffset", (ix, iy, 0.660), parent=ob)
    return ob


# =============================================================================================== coal engine
def firebox_door(P, x, y, z, w, h, mat="iron", glow=True):
    """Cast fire door on a wall facing -Y: frame, leaf with a sliding draught grid (the fire shows in the slits),
    strap hinges and a latch."""
    P.put(bm_box(w + 0.050, 0.014, h + 0.050, M=T(x, y - 0.007, z)), mat)
    P.put(bm_box(w, 0.016, h, M=T(x, y - 0.022, z)), mat)
    n = 5
    for k in range(n):
        xx = x + (k - (n - 1) / 2) * w * 0.155
        P.put(bm_box(w * 0.060, 0.006, h * 0.46, M=T(xx, y - 0.0305, z - h * 0.05)), "fx_glow" if glow else "soot")
        P.put(bm_box(w * 0.050, 0.010, h * 0.52, M=T(xx + w * 0.0775, y - 0.033, z - h * 0.05)), mat)
    for dz in (-1, 1):
        P.put(bm_box(w * 0.92, 0.012, h * 0.075, M=T(x - w * 0.10, y - 0.034, z + dz * h * 0.33)), "steeldark")
        P.put(bm_cyl(0.009, h * 0.17, 14, M=T(x - w * 0.5 - 0.012, y - 0.026, z + dz * h * 0.33)), "steeldark")
    P.put(bm_box(0.040, 0.010, 0.014, M=T(x + w * 0.47, y - 0.036, z + h * 0.05)), "steeldark")
    rod(P, (x + w * 0.40, y - 0.038, z + h * 0.05), (x + w * 0.40, y - 0.066, z + h * 0.05), 0.005)
    ball(P, (x + w * 0.40, y - 0.070, z + h * 0.05), 0.011, "steel", 14)
    if hi():
        for sx in (-1, 1):
            for sz in (-1, 1):
                flat_nut(P, "bolt", T(x + sx * (w / 2 + 0.013), y - 0.014, z + sz * (h / 2 + 0.013)) @ AX("-Y"), af=0.013)


def coal_heap(P, x0, x1, y0, y1, z, seed=3, lumps=26, top=0.05):
    """Coal in a bin: a filled bed with loose lumps on it."""
    import random
    rnd = random.Random(seed)
    box(P, x0, x1, y0, y1, z - 0.03, z, "coal")
    for k in range(lumps):
        x, y = x0 + (x1 - x0) * rnd.uniform(0.14, 0.86), y0 + (y1 - y0) * rnd.uniform(0.10, 0.90)
        u = 1 - max(abs(2 * (x - x0) / (x1 - x0) - 1), abs(2 * (y - y0) / (y1 - y0) - 1))
        s = rnd.uniform(0.020, 0.036)
        P.put(bm_lathe([(0, -s), (s * 0.8, -s * 0.5), (s, s * 0.2), (s * 0.55, s * 0.8), (0, s * 0.9)], 5), "coal",
              T(x, y, z + top * u * 0.9 + s * 0.2) @ R(rnd.uniform(0, 360), "Z") @ R(rnd.uniform(-60, 60), "X"))


def pop_valve(P, x, y, z, s=1.0):
    """Spring safety valve with its easing lever."""
    P.put(bm_lathe([(0, 0), (0.016 * s, 0), (0.016 * s, 0.014 * s), (0.011 * s, 0.017 * s), (0.013 * s, 0.045 * s), (0.017 * s, 0.050 * s), (0.017 * s, 0.062 * s),
                    (0.009 * s, 0.070 * s), (0, 0.072 * s)], 18), "bronze", T(x, y, z))
    P.put(bm_box(0.060 * s, 0.006 * s, 0.006 * s, M=T(x + 0.018 * s, y, z + 0.074 * s)), "steel")


def gauge_glass(P, x, y, z0, z1, wall, r=0.008, liquid=True):
    """Water gauge in front of a wall at `wall` (y): two cocks, the glass, guard rods and a drain."""
    for z in (z0, z1):
        P.put(bm_cyl(0.009, abs(wall - y) + 0.01, 12, M=T(x, (wall + y) / 2, z) @ AX("Y")), "bronze")
        P.put(bm_box(0.026, 0.026, 0.026, M=T(x, y, z)), "bronze")
        P.put(bm_box(0.007, 0.008, 0.036, M=T(x + 0.022, y, z - 0.010)), "paint_red")
        P.put(bm_cyl(0.004, 0.020, 8, M=T(x + 0.014, y, z) @ AX("X")), "bronze")
    P.put(bm_cyl(r, z1 - z0 - 0.024, 12, M=T(x, y, (z0 + z1) / 2)), "fx_liquid" if liquid else "glass")
    for sx in (-1, 1):
        rod(P, (x + sx * 0.012, y - 0.008, z0), (x + sx * 0.012, y - 0.008, z1), 0.002, "steel", 6)
    P.put(bm_cyl(0.005, 0.030, 8, M=T(x, y, z0 - 0.026)), "bronze")


def build_coal_engine():
    """Motor a Carvao: vertical fire-tube boiler and a vertical single-cylinder steam engine on one bed plate. The
    slide valve has its own eccentric, so the engine shows crank, connecting rod, crosshead, piston rod and valve gear
    at work; the flywheel sits at the back, the shaft leaves through both faces.
    Contracts: FeSpin_EngineCrank, links 1 (piston) and 2 (valve), FeNeedle_Steam, FeFx_Fire_1, FeFx_Smoke_1."""
    materials()
    P = Part("feCoalEngine_Base")
    c = AXZ
    zb = 0.045
    P.put(bm_box(0.96, 0.96, zb, M=T(0, 0, zb / 2)), "frame")
    P.put(bm_box(0.90, 0.90, 0.006, M=T(0, 0, zb + 0.001)), "tread")
    anchors(P, [(sx * 0.445, sy * 0.445) for sx in (-1, 1) for sy in (-1, 1)], zb)
    hazard_edge(P, -0.48, 0.48, -0.482, zb / 2, 0.036)
    zb += 0.004
    # ---------------------------------------------------------------- boiler
    bx, by, br = -0.305, 0.075, 0.160
    Mb = T(bx, by, 0)
    P.put(bm_lathe([(0, zb), (br + 0.018, zb), (br + 0.018, zb + 0.016), (br + 0.004, zb + 0.020), (br + 0.004, 0.360), (0, 0.360)], 56), "paint_black", Mb)
    P.put(bm_lathe([(br - 0.010, 0.345), (br + 0.013, 0.345), (br + 0.013, 0.385), (br - 0.010, 0.385)], 56), "paint_black", Mb)
    P.put(bm_lathe([(0, 0.380), (br, 0.380), (br, 0.790), (0, 0.790)], 56), "cladding", Mb)
    for z in (0.440, 0.590, 0.740):
        P.put(bm_lathe([(br - 0.002, z - 0.011), (br + 0.004, z - 0.011), (br + 0.004, z + 0.011), (br - 0.002, z + 0.011)], 56), "steeldark", Mb)
        P.put(bm_box(0.026, 0.014, 0.022, M=Mb @ R(-50, "Z") @ T(0, -br - 0.006, z)), "steeldark")
    P.put(bm_lathe([(br - 0.02, 0.785), (br + 0.013, 0.785), (br + 0.013, 0.812), (br * 0.93, 0.820), (br * 0.72, 0.848), (br * 0.40, 0.862), (0, 0.866)], 56),
          "paint_black", Mb)
    if hi():
        for z in (0.355, 0.375, 0.799):
            for k in range(30):
                rivet(P, "bolt", Mb @ R(12 * k, "Z") @ T(0, -br - 0.013, z) @ AX("-Y"), r=0.006)
    P.put(bm_lathe([(0.044, 0.855), (0.066, 0.855), (0.066, 0.868), (0.050, 0.874), (0.050, 0.962), (0.058, 0.966), (0.058, 0.985), (0.044, 0.985),
                    (0.040, 0.95), (0.040, 0.87)], 36), "stack", Mb)
    P.put(bm_cyl(0.043, 0.004, 24, M=T(bx, by, 0.930)), "soot")
    ys = by - sqrt(br * br - 0.075 ** 2)
    P.put(bm_box(0.170, 0.070, 0.190, M=T(bx, by - br + 0.020, 0.225)), "paint_black")
    fy = by - br - 0.015
    firebox_door(P, bx, fy, 0.235, 0.115, 0.115)
    P.put(bm_box(0.130, 0.030, 0.055, M=T(bx, fy + 0.002, 0.092)), "iron")                  # ash pan with its damper
    P.put(bm_box(0.050, 0.020, 0.008, M=T(bx, fy - 0.020, 0.100)), "steel")
    gauge_glass(P, bx - 0.070, by - br - 0.030, 0.470, 0.650, by - sqrt(br * br - 0.0049) + 0.004)
    pop_valve(P, bx - 0.085, by + 0.045, 0.838, 0.85)
    Mg = T(bx + 0.045, by - br - 0.045, 0.700) @ AX("-Y")
    dial(P, Mg, 0.052)
    tube(P, [(bx + 0.045, by - br + 0.010, 0.625), (bx + 0.045, by - br - 0.030, 0.625), (bx + 0.045, by - br - 0.030, 0.670), (bx + 0.045, by - br - 0.018, 0.690)],
         0.0065, "copper", bend=0.015, segs=10, weld=False)
    # ---------------------------------------------------------------- engine
    yc, yv = -0.030, 0.082
    CR, L1, EC, L2 = 0.055, 0.175, 0.020, 0.205
    bearing_stand(P, 0, -0.235, c, zb, 0.115, 0.062, 0.080, "paint_green2")
    bearing_stand(P, 0, 0.185, c, zb, 0.105, 0.062, 0.070, "paint_green2")
    P.put(bm_box(0.250, 0.500, 0.050, M=T(0.030, -0.025, zb + 0.025)), "paint_green2")
    # C-shaped column on the +X side: carries guides and cylinder; two turned steel columns on the other side
    for y0, y1 in ((yc - 0.052, yc - 0.034), (yc + 0.034, yc + 0.052)):
        plate_xz(P, [(0.100, zb + 0.04), (0.185, zb + 0.04), (0.170, 0.420), (0.150, 0.600), (0.150, 0.772), (0.050, 0.772), (0.050, 0.745), (0.088, 0.680),
                     (0.105, 0.590), (0.105, 0.400)], y0, y1, "paint_green2")
    P.put(bm_box(0.014, 0.070, 0.36, M=T(0.160, yc, 0.300) @ R(-3, "Y")), "paint_green2")
    P.put(bm_box(0.012, 0.070, 0.18, M=T(0.146, yc, 0.680)), "paint_green2")
    for y in (yc - 0.043, yc + 0.043):
        P.put(bm_lathe([(0.016, zb + 0.05), (0.016, zb + 0.075), (0.0095, zb + 0.085), (0.0095, 0.755), (0.014, 0.760), (0.014, 0.772)], 18), "steel", T(-0.096, y, 0))
        P.put(bm_cyl(0.016, 0.03, 18, M=T(-0.096, y, zb + 0.060)), "steel")
    for sx in (-1, 1):                                                                    # crosshead guides
        P.put(bm_box(0.010, 0.036, 0.152, M=T(sx * 0.0380, yc, 0.689)), "steel")
    for z in (0.623, 0.752):
        P.put(bm_box(0.070, 0.016, 0.018, M=T(0.070, yc - 0.024, z)), "paint_green2")
        P.put(bm_box(0.070, 0.016, 0.018, M=T(0.070, yc + 0.024, z)), "paint_green2")
        for s in (-1, 1):
            P.put(bm_box(0.090, 0.010, 0.018, M=T(0, yc + s * 0.0225, z)), "paint_green2")
    P.put(bm_box(0.300, 0.205, 0.018, M=T(0.026, 0.022, 0.781)), "paint_green2")
    cy = T(0, yc, 0)
    P.put(bm_lathe([(0.009, 0.752), (0.020, 0.752), (0.020, 0.772), (0.009, 0.772)], 6), "bronze", cy)              # gland
    P.put(bm_lathe([(0, 0.790), (0.078, 0.790), (0.078, 0.804), (0.064, 0.808), (0.064, 0.932), (0.078, 0.936), (0.078, 0.950), (0, 0.950)], 44), "paint_green2", cy)
    P.put(bm_lathe([(0.062, 0.812), (0.069, 0.812), (0.069, 0.928), (0.062, 0.928)], 44), "cladding", cy)
    P.put(bm_lathe([(0, 0.948), (0.076, 0.948), (0.076, 0.961), (0.050, 0.966), (0.046, 0.976), (0, 0.978)], 44), "iron", cy)
    bolts_ring(P, cy @ T(0, 0, 0.961), 0.065, 8, 0.013)
    # valve chest with its cover, spindle gland
    P.put(bm_box(0.092, 0.075, 0.130, M=T(0, yv - 0.008, 0.868)), "paint_green2")
    P.put(bm_box(0.106, 0.012, 0.144, M=T(0, yv + 0.034, 0.868)), "iron")
    for sx in (-1, 1):
        for k in range(3):
            hex_nut(P, "bolt", T(sx * 0.043, yv + 0.040, 0.812 + 0.056 * k) @ AX("Y"), af=0.012, h=0.007, washer=False)
    P.put(bm_lathe([(0.006, 0.765), (0.014, 0.765), (0.014, 0.810), (0.006, 0.810)], 6), "bronze", T(0, yv, 0))
    # steam pipe: crown -> stop valve -> chest; exhaust: chest -> up the stack (blast pipe)
    r = 0.014
    P.put(bm_lathe([(0, 0), (0.026, 0), (0.026, 0.014), (0, 0.014)], 24), "steeldark", T(bx + 0.080, by + 0.035, 0.842))
    tube(P, [(bx + 0.080, by + 0.035, 0.840), (bx + 0.080, by + 0.035, 0.905), (-0.130, yv, 0.905), (-0.040, yv, 0.905)], r, "pipe", bend=0.026, segs=16)
    P.put(ring(0.026, 0.0, 0.012, 24), "steeldark", T(-0.051, yv, 0.905) @ AX("X"))
    globe_valve(P, (-0.115, yv + 0.0005, 0.905), (1, 0, 0), (0, 0.25, 1), 0.012, wheel=0.030)
    tube(P, [(0.030, yv + 0.036, 0.830), (0.030, yv + 0.085, 0.830), (-0.120, 0.215, 0.845), (bx + 0.030, by + 0.075, 0.905), (bx + 0.022, by + 0.028, 0.905)], 0.012, "pipe",
         bend=0.028, segs=14)
    # oilers: cylinder lubricator with its glass, drip cup
    P.put(bm_lathe([(0, 0), (0.007, 0), (0.007, 0.016), (0.016, 0.018), (0.016, 0.044), (0.010, 0.050), (0, 0.050)], 18), "brass", T(0.026, yc, 0.974 - 0.045))
    # ---------------------------------------------------------------- coal bin and water tank on the +X side
    x0, x1, y0, y1, zt = 0.262, 0.465, -0.415, -0.020, 0.300
    for a in ((x0, x0 + 0.010, y0, y1), (x1 - 0.010, x1, y0, y1), (x0, x1, y1 - 0.010, y1)):
        box(P, *a, zb, zt, "paint_grey2")
    box(P, x0, x1, y0, y0 + 0.010, zb, zt - 0.080, "paint_grey2")
    for x in (x0, x1):
        for y in (y0, y1):
            E.angle_post(P, x + (-0.003 if x == x0 else 0.003), y + (-0.003 if y == y0 else 0.003), 1 if x == x0 else -1, 1 if y == y0 else -1, zb, zt + 0.006, 0.026, 0.005, "frame")
    coal_heap(P, x0 + 0.010, x1 - 0.010, y0 + 0.010, y1 - 0.010, zt - 0.075, lumps=34, top=0.060)
    ty0, ty1, tz = 0.020, 0.430, 0.370
    box(P, x0, x1, ty0, ty1, zb, tz, "paint_blue")
    box(P, x0 - 0.008, x1 + 0.008, ty0 - 0.008, ty1 + 0.008, tz - 0.004, tz + 0.012, "paint_blue")
    P.put(bm_lathe([(0, 0), (0.036, 0), (0.036, 0.018), (0.024, 0.024), (0, 0.024)], 24), "brass", T((x0 + x1) / 2, 0.320, tz + 0.012))
    rivet_row(P, (x0 - 0.001, ty0 + 0.02, 0.09), (x0 - 0.001, ty1 - 0.02, 0.09), 12, (-1, 0, 0), 0.005)
    rivet_row(P, (x0 - 0.001, ty0 + 0.02, 0.33), (x0 - 0.001, ty1 - 0.02, 0.33), 12, (-1, 0, 0), 0.005)
    # feed pump on the tank, line under the engine to the boiler with its check valve
    px, py = 0.215, 0.300
    P.put(bm_lathe([(0, zb), (0.034, zb), (0.034, zb + 0.012), (0.022, zb + 0.018), (0.022, 0.190), (0.028, 0.194), (0.028, 0.206), (0, 0.206)], 24), "bronze", T(px, py, 0))
    tube(P, [(x0 + 0.01, py, 0.110), (px, py, 0.110)], 0.010, "copper", segs=12)
    tube(P, [(px, py, 0.160), (px, 0.385, 0.160), (bx, 0.385, 0.160), (bx, 0.385, 0.420), (bx, by + br - 0.01, 0.420)], 0.010, "copper", bend=0.03, segs=12)
    check_valve(P, (bx, 0.385, 0.300), (0, 0, 1), 0.012)
    rod(P, (px, py, 0.200), (px, py, 0.266), 0.006)
    P.put(bm_box(0.012, 0.150, 0.014, M=T(px, py - 0.045, 0.250) @ R(14, "X")), "paint_red")
    nameplate(P, T(0.030, -0.278, zb + 0.026), w=0.100, h=0.036)
    ob = finish(P)

    C = Vector((0, 0, c))
    F = Part("FeSpin_EngineCrank")
    shaft(F, -0.47, yc - 0.030)
    shaft(F, yc + 0.030, 0.47)
    coupling(F, -1, hub_len=0.065)
    coupling(F, +1, hub_len=0.065)
    pin1 = crank_throw(F, yc, 90, CR, web_t=0.020, gap=0.032, pin_r=0.015, web_w=0.050)
    flywheel(F, 0.225, 0.052, 0.300, rim=0.044, hub=0.080, bore=0.0, spokes=6)
    ea = 90 + 110
    e = Vector((EC * cos(radians(ea)), yv, EC * sin(radians(ea))))
    F.put(ring(0.0795, 0.0, 0.018, 40), "steel", T(*e) @ AX("Y"))
    F.build(origin=tuple(C), parent=ob)

    up = Vector((0, 0, 1))
    pw = C + Vector((0, yc, 0)) + pin1
    cw = C + Vector((0, yc, 0)) + solve(pin1, up, L1)

    def head(ch):
        ch.put(bm_box(0.065, 0.026, 0.036), "steel")
        ch.put(bm_cyl(0.008, 0.034, 14, M=AX("Y")), "steeldark")
        ch.put(bm_lathe([(0, 0.016), (0.013, 0.016), (0.013, 0.028), (0.0085, 0.032), (0.0085, 0.190), (0, 0.190)], 18), "steel")
    link(ob, 1, pw, cw, head, rod_w=0.020, y_w=0.013, big_r=0.026, pin_r=0.015, big_w=0.028, small_r=0.009)
    e0 = Vector((e.x, 0, e.z))
    pw2 = C + e
    cw2 = C + Vector((0, yv, 0)) + solve(e0, up, L2)

    def spindle(ch):
        ch.put(bm_box(0.018, 0.012, 0.028), "steel")
        ch.put(bm_cyl(0.005, 0.022, 12, M=AX("Y")), "steeldark")
        ch.put(bm_lathe([(0, 0.012), (0.0062, 0.012), (0.0062, 0.150), (0, 0.150)], 14), "steel")
    link(ob, 2, pw2, cw2, spindle, rod_w=0.013, y_w=0.012, big_r=0.092, pin_r=0.0797, big_w=0.016, small_r=0.006, mat="steel")
    needle("FeNeedle_Steam", Mg @ T(0, 0, 0.0085), ob, r=0.052, red=True)
    empty("FeFx_Fire_1", (bx, fy - 0.030, 0.215), parent=ob)
    empty("FeFx_Smoke_1", (bx, by, 0.990), parent=ob)
    return ob


# =============================================================================================== petrol engine
def build_gas_engine():
    """Motor a Gasolina: horizontal hit-and-miss farm engine: open crank, twin flywheels, water hopper cast on the
    cylinder, half-speed cam gear with the pushrod to the exhaust rocker, drip oilers, tank in the frame.
    Contracts: FeSpin_EngineCrank, link 1 (piston), FeSpin_x0.5_Rev_CamGear, fx_liquid (hopper water), FeFx_Smoke_1."""
    materials()
    P = Part("feGasEngine_Base")
    c, paint = AXZ, "paint_oxide"
    for y in (-0.165, 0.165):                                                              # timber skids with iron straps
        wood(P, bm_box(0.94, 0.085, 0.085), T(0, y, 0.0425), "X")
        for x in (-0.420, 0.420):
            P.put(bm_box(0.040, 0.091, 0.091, M=T(x, y, 0.0430)), "steeldark")
    for x in (-0.300, 0.310):
        P.put(bm_box(0.070, 0.50, 0.030, M=T(x, 0, 0.100)), "frame")
        for y in (-0.165, 0.165):
            hex_nut(P, "bolt", T(x, y, 0.115), af=0.024, h=0.014, stud=0.012)
    # cast frame: open box with side cheeks up to the bearings, crank pit in the middle
    z0 = 0.115
    cheek = [(-0.200, z0), (0.400, z0), (0.400, 0.330), (0.330, 0.400), (0.120, 0.420), (0.085, c), (-0.085, c), (-0.120, 0.400), (-0.180, 0.330)]
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.112, s * 0.140))
        plate_xz(P, cheek, y0, y1, paint)
        P.put(bm_box(0.640, 0.055, 0.020, M=T(0.100, s * 0.150, z0 + 0.010)), paint)
        for k in range(4):
            hex_nut(P, "bolt", T(-0.180 + 0.185 * k, s * 0.166, z0 + 0.020), af=0.018, h=0.011, washer=False)
        bearing_stand(P, 0, s * 0.165, c, c - 0.05, 0.05, 0.05, 0.090, paint)
        P.put(bm_box(0.190, 0.080, 0.050, M=T(0, s * 0.165, c - 0.050)), paint)
        plate_xz(P, [(-0.085, c - 0.075), (0.085, c - 0.075), (0.050, c - 0.200), (-0.050, c - 0.200)], *sorted((s * 0.140, s * 0.190)), paint)
        for xx in (-0.150, 0.170, 0.290):                                                   # cast pockets
            P.put(bm_box(0.085, 0.004, 0.110, M=T(xx, s * 0.1405, 0.225)), paint)
    P.put(bm_box(0.560, 0.226, 0.018, M=T(0.100, 0, z0 + 0.009)), paint)
    P.put(bm_box(0.022, 0.226, 0.200, M=T(-0.182, 0, 0.225)), paint)
    P.put(bm_box(0.022, 0.226, 0.260, M=T(0.389, 0, 0.255)), paint)
    # cylinder with jacket and open hopper, head, bolts
    Mx = T(0, 0, c) @ AX("X")
    P.put(bm_lathe([(0.0545, 0.128), (0.080, 0.128), (0.084, 0.134), (0.084, 0.156), (0.0545, 0.156)], 40), paint, Mx)
    P.put(bm_lathe([(0.0545, 0.150), (0.072, 0.150), (0.072, 0.410), (0.0545, 0.410)], 40), paint, Mx)
    x0, x1, hz = 0.170, 0.385, 0.735
    for s in (-1, 1):                                                                       # water jacket around the open bore
        P.put(bm_box(x1 - x0, 0.040, 0.150, M=T((x0 + x1) / 2, s * 0.075, c - 0.010)), paint)
        P.put(bm_box(x1 - x0, 0.112, 0.030, M=T((x0 + x1) / 2, 0, c - 0.010 + s * 0.065 + 0.005)), paint)
    P.put(bm_box(0.180, 0.150, 0.090, M=T(0.290, 0, 0.395)), paint)
    q0, q1 = rect((x0 + x1) / 2, 0, (x1 - x0) / 2, 0.095, c + 0.060), rect((x0 + x1) / 2, 0, (x1 - x0) / 2 + 0.018, 0.112, hz - 0.02)
    P.put(loft(q0, q1), paint)
    xm, hw, hy = (x0 + x1) / 2, (x1 - x0) / 2 + 0.018, 0.112
    for sx in (-1, 1):
        P.put(bm_box(0.014, 2 * hy, 0.030, M=T(xm + sx * (hw - 0.007), 0, hz - 0.010)), paint)
        P.put(bm_box(2 * hw, 0.014, 0.030, M=T(xm, sx * (hy - 0.007), hz - 0.010)), paint)
    P.put(bm_box(2 * hw - 0.026, 2 * hy - 0.026, 0.004, M=T(xm, 0, hz - 0.016)), "fx_liquid")
    for s in (-1, 1):                                                                       # raised maker's panel
        P.put(bm_box(0.130, 0.005, 0.050, M=T(xm, s * 0.0965, c + 0.005)), paint)
        P.put(bm_box(0.100, 0.003, 0.010, M=T(xm, s * 0.1000, c + 0.012)), "brass")
        P.put(bm_box(0.070, 0.003, 0.007, M=T(xm, s * 0.1000, c - 0.008)), "brass")
    P.put(bm_lathe([(0, 0.385), (0.092, 0.385), (0.092, 0.400), (0, 0.400)], 40), "iron", Mx)
    P.put(bm_lathe([(0, 0.400), (0.088, 0.400), (0.088, 0.428), (0.080, 0.434), (0, 0.434)], 40), paint, Mx)
    bolts_ring(P, Mx @ T(0, 0, 0.434), 0.074, 6, 0.017)
    # exhaust valve and rocker on the head, atmospheric intake valve cage, spark plug
    P.put(bm_box(0.018, 0.022, 0.060, M=T(0.444, -0.040, c + 0.010)), paint)
    P.put(bm_box(0.012, 0.098, 0.016, M=T(0.468, -0.062, c + 0.012) @ R(3, "Z")), "steel")
    P.put(bm_cyl(0.006, 0.030, 10, M=T(0.460, -0.040, c + 0.012)), "bolt")
    P.put(bm_cyl(0.005, 0.040, 10, M=T(0.450, -0.014, c + 0.012) @ AX("X")), "steel")
    P.put(bm_helix(0.010, 0.0018, 5, 0.026, 14 if hi() else 7, 6 if hi() else 3, T(0.447, -0.014, c + 0.012) @ AX("X")), "spring")
    P.put(bm_lathe([(0, 0), (0.012, 0), (0.012, 0.010), (0.007, 0.012), (0.007, 0.034), (0.003, 0.036), (0.003, 0.044), (0, 0.044)], 6), "porcelain",
          T(0.432, 0.040, c + 0.034) @ AX("X"))
    # pushrod: from the cam roller lever to the rocker
    camx, camz = 0.21 * cos(radians(31)), c - 0.21 * sin(radians(31))
    rod(P, (0.300, -0.196, c - 0.020), (0.466, -0.108, c + 0.012), 0.0065, "steel", 12)
    P.put(bm_box(0.018, 0.020, 0.090, M=T(0.300, -0.202, c - 0.050)), "steeldark")
    P.put(bm_cyl(0.008, 0.075, 12, M=T(0.300, -0.170, c - 0.085) @ AX("Y")), "steel")
    P.put(bm_box(0.040, 0.030, 0.040, M=T(0.300, -0.140, c - 0.085)), paint)
    P.put(bm_box(0.080, 0.060, 0.080, M=T(camx, -0.165, camz)), paint)                        # cam stud boss
    # mixer (carburettor) under the head, fuel line from the tank in the frame, exhaust and muffler
    P.put(bm_lathe([(0, 0), (0.020, 0), (0.020, 0.012), (0.014, 0.016), (0.014, 0.044), (0.022, 0.052), (0.022, 0.070), (0, 0.070)], 24), "brass",
          T(0.415, 0.030, c - 0.155))
    P.put(bm_cyl(0.016, 0.050, 20, M=T(0.415, 0.030, c - 0.070)), "iron")
    tube(P, [(0.415, 0.030, c - 0.145), (0.415, 0.090, c - 0.200), (0.415, 0.140 + 0.022, 0.230), (-0.100, 0.162, 0.230), (-0.215, 0.120, 0.210), (-0.270, 0.080, 0.190)], 0.005,
         "copper", bend=0.02, segs=10, weld=False)
    ex, ey = 0.412, 0.150
    tube(P, [(0.417, 0.070, c), (0.417, ey, c), (0.417, ey, 0.700)], 0.017, "stack", bend=0.036, segs=18)
    P.put(bm_lathe([(0, 0.690), (0.022, 0.690), (0.042, 0.706), (0.042, 0.860), (0.022, 0.876), (0.0165, 0.880), (0.0165, 0.955), (0, 0.955)], 32), "stack", T(0.417, ey, 0))
    for z in (0.735, 0.830):
        P.put(ring(0.0445, 0.040, 0.010, 32), "steeldark", T(0.417, ey, z))
    P.put(bm_box(0.046, 0.040, 0.004, M=T(0.424, ey, 0.966) @ R(-26, "Y")), "steeldark")
    # fuel tank at the crank end
    P.put(bm_lathe([(0, -0.118), (0.060, -0.114), (0.074, -0.104), (0.078, -0.096), (0.078, 0.096), (0.074, 0.104), (0.060, 0.114), (0, 0.118)], 36), "paint_red",
          T(-0.300, 0, 0.200) @ AX("Y"))
    for y in (-0.070, 0.070):
        P.put(ring(0.0805, 0.077, 0.018, 36), "steeldark", T(-0.300, y, 0.200) @ AX("Y"))
        P.put(bm_box(0.110, 0.018, 0.030, M=T(-0.300, y, 0.123)), "steeldark")
    P.put(bm_lathe([(0, 0), (0.020, 0), (0.022, 0.010), (0.016, 0.016), (0, 0.016)], 20), "brass", T(-0.300, 0, 0.276))
    # drip oilers: cylinder and mains; splash guard over the crank; magneto on the frame
    for x, y, z in ((0.150, 0, c + 0.080), ):
        P.put(bm_lathe([(0, 0), (0.006, 0), (0.006, 0.030), (0.018, 0.034), (0.018, 0.040), (0, 0.040)], 18), "brass", T(x, y, z))
        P.put(bm_cyl(0.0165, 0.040, 18, M=T(x, y, z + 0.060)), "glass")
        P.put(bm_lathe([(0, 0.080), (0.018, 0.080), (0.018, 0.086), (0.006, 0.092), (0.006, 0.100), (0, 0.100)], 18), "brass", T(x, y, z))
    band(P, T(0, 0, c) @ R(90, "X"), 0.128, 78, 165, 0.170, 0.004, paint, 22)
    for s in (-1, 1):
        flat(P, (-0.055, s * 0.080, c + 0.114), (-0.074, s * 0.125, c + 0.012), 0.018, 0.004, (1, 0, 0), "steeldark")
    P.put(bm_box(0.075, 0.050, 0.070, M=T(0.190, 0.170, 0.330)), "markblack")
    P.put(bm_lathe([(0.018, -0.006), (0.036, -0.006), (0.036, 0.006), (0.018, 0.006)], 20), "steeldark", T(0.190, 0.198, 0.330) @ AX("Y"))
    tube(P, [(0.215, 0.170, 0.364), (0.240, 0.180, 0.420), (0.400, 0.128, 0.440), (0.462, 0.070, c + 0.020), (0.474, 0.042, c + 0.036)], 0.0045, "rubber", bend=0.03, segs=10,
         weld=False)
    nameplate(P, T(0.090, -0.1405, 0.300) @ R(180, "Z"), w=0.110, h=0.050)
    ob = finish(P)

    CR, L1 = 0.055, 0.190
    C = Vector((0, 0, c))
    F = Part("FeSpin_EngineCrank")
    shaft(F, -0.47, -0.034)
    shaft(F, 0.034, 0.47)
    for s in (-1, 1):
        coupling(F, s, hub_len=0.040)
        flywheel(F, 0.335, 0.056, s * 0.325, rim=0.050, hub=0.088, spokes=6, a0=14)
    pin = crank_throw(F, 0, 0, CR, web_t=0.022, gap=0.034, pin_r=0.017, web_w=0.056)
    gear(F, 28, 0.07, 0.022, -0.232, (cos(radians(31)), -sin(radians(31))), True, 0.0)
    for k in range(2):                                                                     # governor weights on the front wheel
        Mk = R(180 * k + 74, "Y")
        F.put(bm_box(0.034, 0.030, 0.090, M=Mk @ T(0.0, -0.302, 0.190)), "bronze")
        F.put(bm_cyl(0.006, 0.040, 10, M=Mk @ T(0.0, -0.302, 0.230) @ AX("Y")), "bolt")
        a, b = Mk @ Vector((0.012, -0.294, 0.150)), Mk @ Vector((0.026, -0.294, 0.070))
        rod(F, a, b, 0.004, "steel", 8)
    F.build(origin=tuple(C), parent=ob)
    cw = C + solve(pin, Vector((1, 0, 0)), L1)

    def piston(ch):
        ch.put(bm_lathe([(0.036, -0.034), (0.0515, -0.034), (0.0530, -0.032), (0.0530, 0.050), (0.0515, 0.052), (0, 0.052), (0, 0.022), (0.036, 0.022)], 40), "steel", AX("X"))
        for x in (0.026, 0.036, 0.045):
            ch.put(ring(0.0536, 0.050, 0.004, 40), "steeldark", T(x, 0, 0) @ AX("X"))
        ch.put(bm_cyl(0.010, 0.084, 14, M=AX("Y")), "steeldark")
    link(ob, 1, C + pin, cw, piston, rod_w=0.024, y_w=0.020, big_r=0.029, pin_r=0.017, big_w=0.030, small_r=0.011)
    G = Part("FeSpin_x0.5_Rev_CamGear")
    gear(G, 56, 0.14, 0.020, 0.0, (-cos(radians(31)), sin(radians(31))), False, 0.0, (0.030, 0.026), 0.5, 5, mat="iron")
    G.put(bm_prism([(0.034 * cos(t) * (1.42 if abs(t) < 0.5 else 1.0), 0.034 * sin(t)) for t in [-pi + 2 * pi * k / 24 for k in range(24)]], -0.007, 0.007,
                   M=T(0, 0.018, 0) @ R(90, "X")), "steel")
    G.put(bm_cyl(0.012, 0.070, 18, M=T(0, 0.012, 0) @ AX("Y")), "steel")
    hex_nut(G, "bolt", T(0, -0.013, 0) @ AX("-Y"), af=0.024, h=0.010, washer=False)
    G.build(origin=(camx, -0.232, camz), parent=ob)
    empty("FeFx_Smoke_1", (0.417, ey, 0.975), parent=ob)
    return ob


# =============================================================================================== bottled-gas engine
def build_gas_motor():
    """Motor a Gas: vertical air-cooled twin (cranks at 180 degrees) running on two gas bottles. The inspection doors
    of the crankcase are off, so crank, rods and pistons show; the flywheel at the back is the cooling fan inside its
    scroll, the front pulley drives the charging generator.
    Contracts: FeSpin_EngineCrank, links 1 and 2, FeSpin_x2_Generator, FeFx_Smoke_1."""
    materials()
    P = Part("feGasMotor_Base")
    c, paint = AXZ, "paint_yellow"
    ex = 0.0
    P.put(bm_box(0.96, 0.92, 0.024, M=T(0, 0, 0.012)), "frame")
    for y in (-0.400, 0.400):
        P.put(bm_box(0.96, 0.050, 0.050, M=T(0, y, 0.045)), "frame")
    for x in (-0.445, 0.185):
        P.put(bm_box(0.050, 0.76, 0.050, M=T(x, 0, 0.045)), "frame")
    anchors(P, [(sx * 0.440, sy * 0.400) for sx in (-1, 1) for sy in (-1, 1)], 0.070)
    # crankcase: sump, end walls with the mains, posts, deck; open sides with the door frames
    hx, hy, z0, z1 = 0.135, 0.185, 0.330, 0.640
    P.put(bm_box(2 * hx + 0.030, 2 * hy + 0.030, 0.016, M=T(ex, 0, z0 + 0.052)), paint)
    P.put(bm_frustum(0.085, 0.150, hx, hy, 0.215, z0 + 0.052), paint)
    P.put(bm_frustum(0.050, 0.120, 0.075, 0.140, 0.185, 0.217), "iron")
    for s in (-1, 1):
        y0, y1 = sorted((s * (hy - 0.022), s * hy))
        box(P, -hx, hx, y0, y1, z0, z1, paint)
        bearing_cap(P, s * hy, s, ro=0.090, t=0.030, mat=paint)
        for sx in (-1, 1):
            box(P, *sorted((sx * (hx - 0.020), sx * hx)), *sorted((s * hy, s * (hy - 0.050))), z0, z1, paint)
            # engine feet on the frame
            P.put(bm_frustum(0.030, 0.026, 0.040, 0.030, 0.070, z0 + 0.050, cx=sx * 0.150, cy=s * 0.145), paint)
            P.put(bm_box(0.090, 0.080, 0.012, M=T(sx * 0.160, s * 0.145, 0.052)), paint)
            P.put(bm_box(0.080, 0.080, 0.030, M=T(sx * 0.155, s * 0.145, 0.037)), "frame")
            hex_nut(P, "bolt", T(sx * 0.192, s * 0.145, 0.058), af=0.018, h=0.011)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (hx - 0.020), sx * hx))
        box(P, x0, x1, -hy, hy, z0 + 0.040, z0 + 0.078, paint)
        box(P, x0, x1, -hy, hy, z1 - 0.040, z1, paint)
        for k in range(4):
            for z in (z0 + 0.066, z1 - 0.020):
                hex_nut(P, "bolt", T(sx * hx, -0.150 + 0.10 * k, z) @ AX("X" if sx > 0 else "-X"), af=0.013, h=0.008, washer=False)
    for sx in (-1, 1):                                                                        # deck, open under each barrel
        box(P, *sorted((sx * 0.044, sx * (hx + 0.012))), -hy - 0.010, hy + 0.010, z1 - 0.004, z1 + 0.012, paint)
    for ya, yb in ((-hy - 0.010, -0.131), (-0.043, 0.043), (0.131, hy + 0.010)):
        box(P, -0.044, 0.044, ya, yb, z1 - 0.004, z1 + 0.012, paint)
    # finned barrels and heads, rocker boxes, tie nuts
    CY = (-0.087, 0.087)
    for y in CY:
        Mc = T(ex, y, 0)
        P.put(bm_lathe([(0.0415, 0.618), (0.052, 0.618), (0.052, 0.838), (0.0415, 0.838)], 36), "iron", Mc)
        P.put(bm_lathe([(0.050, 0.650), (0.066, 0.650), (0.066, 0.664), (0.050, 0.664)], 36), "iron", Mc)
        for k in range(9):
            P.put(ring(0.079, 0.050, 0.006, 36, 0.001), "iron", T(ex, y, 0.680 + 0.0175 * k))
        P.put(bm_box(0.158, 0.156, 0.016, M=T(ex, y, 0.846)), "paint_grey2")
        for k in range(4):
            P.put(bm_box(0.164, 0.162, 0.006, M=T(ex, y, 0.862 + 0.013 * k)), "paint_grey2")
        P.put(bm_box(0.120, 0.120, 0.060, M=T(ex, y, 0.878)), "paint_grey2")
        P.put(bm_box(0.104, 0.120, 0.034, M=T(ex, y, 0.922)), paint)
        P.put(bm_box(0.116, 0.132, 0.008, M=T(ex, y, 0.908)), paint)
        hex_nut(P, "brass", T(ex, y, 0.939), af=0.018, h=0.010)
        for sx in (-1, 1):
            for sy in (-1, 1):
                rod(P, (ex + sx * 0.068, y + sy * 0.068, z1), (ex + sx * 0.068, y + sy * 0.068, 0.915), 0.005, "steel", 8)
                hex_nut(P, "bolt", T(ex + sx * 0.068, y + sy * 0.068, 0.904), af=0.014, h=0.010, washer=False)
        P.put(bm_lathe([(0, 0), (0.010, 0), (0.010, 0.008), (0.006, 0.010), (0.006, 0.030), (0.0085, 0.032), (0.0085, 0.048), (0, 0.048)], 8), "porcelain",
              T(ex + 0.050, y - 0.030, 0.895) @ R(48, "Y"))
    # intake manifold (+X) with the gas mixer; exhaust manifold (-X) with the muffler
    for y in CY:
        P.put(bm_box(0.012, 0.056, 0.044, M=T(0.084, y, 0.876)), "iron")
        tube(P, [(0.085, y, 0.876), (0.135, y, 0.876), (0.135, 0.0, 0.876)], 0.014, "paint_grey2", bend=0.022, segs=16, weld=False)
        P.put(bm_box(0.012, 0.056, 0.044, M=T(-0.084, y, 0.876)), "iron")
    P.put(bm_lathe([(0, 0), (0.018, 0), (0.018, 0.010), (0.013, 0.014), (0.017, 0.050), (0.028, 0.060), (0.028, 0.092), (0, 0.092)], 26), "brass",
          T(0.135, 0, 0.862) @ AX("-Z"))
    P.put(bm_lathe([(0, 0), (0.034, 0), (0.036, 0.004), (0.036, 0.034), (0.034, 0.038), (0, 0.038)], 26), "paint_black", T(0.135, 0, 0.770) @ AX("-Z"))
    mx = -0.150
    for y in CY:
        tube(P, [(-0.085, y, 0.876), (mx, y, 0.876), (mx, y + 0.045, 0.876)], 0.017, "stack", bend=0.026, segs=16, weld=False)
    P.put(bm_lathe([(0, -0.130), (0.026, -0.128), (0.040, -0.115), (0.040, 0.215), (0.026, 0.228), (0, 0.230)], 32), "stack", T(mx - 0.030, 0.010, 0.850) @ AX("Y"))
    for y in (-0.080, 0.200):
        P.put(ring(0.0425, 0.039, 0.012, 32), "steeldark", T(mx - 0.030, y, 0.850) @ AX("Y"))
        P.put(bm_box(0.050, 0.010, 0.040, M=T(-0.120, y * 0.6, 0.826)), "steeldark")
    tube(P, [(mx - 0.030, 0.200, 0.875), (mx - 0.030, 0.200, 0.970)], 0.015, "stack", segs=16)
    # fan scroll at the back (stationary), air duct up to the barrels
    yf = 0.300
    P.put(ring(0.232, 0.204, 0.100, 48), "paint_black", T(0, yf - 0.012, c) @ AX("Y"))
    P.put(ring(0.232, 0.090, 0.010, 48), "paint_black", T(0, yf - 0.062, c) @ AX("Y"))
    P.put(ring(0.232, 0.150, 0.006, 48), "paint_black", T(0, yf + 0.041, c) @ AX("Y"))
    for k in range(12 if hi() else 12):
        a = radians(30 * k + 8)
        rod(P, (0.066 * cos(a), yf + 0.046, c + 0.066 * sin(a)), (0.170 * cos(a), yf + 0.046, c + 0.170 * sin(a)), 0.003, "steel", 6)
    for rr in (0.070, 0.105, 0.140, 0.168):
        P.put(ring(rr + 0.003, rr - 0.003, 0.006, 40, 0.001), "steel", T(0, yf + 0.046, c) @ AX("Y"))
    P.put(loft([(-0.110, 0.240, 0.700), (0.110, 0.240, 0.700), (0.110, 0.345, 0.700), (-0.110, 0.345, 0.700)],
               [(-0.100, 0.172, 0.850), (0.100, 0.172, 0.850), (0.100, 0.215, 0.850), (-0.100, 0.215, 0.850)]), "paint_black")
    for sx in (-1, 1):
        P.put(bm_box(0.050, 0.060, 0.220, M=T(sx * 0.110, yf - 0.010, 0.178)), "paint_black")
    # charging generator on a bracket, belt from the crank pulley
    gx, gz, yb = -0.285, 0.655, -0.318
    P.put(bm_lathe([(0, 0.029), (0.040, 0.029), (0.056, 0.034), (0.058, 0.040), (0.058, 0.176), (0.050, 0.188), (0, 0.190)], 32), "paint_blue", T(gx, yb, gz) @ AX("Y"))
    for y in (0.060, 0.155):
        P.put(ring(0.0605, 0.057, 0.014, 32), "steeldark", T(gx, yb + y, gz) @ AX("Y"))
    P.put(bm_box(0.150, 0.110, 0.014, M=T(-0.205, yb + 0.105, gz - 0.066) @ R(0, "Y")), "steeldark")
    P.put(bm_box(0.020, 0.090, 0.050, M=T(gx, yb + 0.105, gz - 0.050)), "steeldark")
    plate_xz(P, [(-0.140, gz - 0.072), (-0.265, gz - 0.072), (-0.140, gz - 0.190)], yb + 0.098, yb + 0.112, "steeldark")
    belt(P, (0, c), 0.0815, (gx, gz), 0.0415, yb, w=0.024, t=0.004)
    # gas bottles in their rack
    P.put(bm_box(0.250, 0.62, 0.014, M=T(0.345, 0, 0.052)), "frame")
    for y in (-0.165, 0.165):
        Mb = T(0.345, y, 0.059)
        P.put(bm_lathe([(0.080, 0), (0.084, 0), (0.084, 0.034), (0.080, 0.034)], 36), "steeldark", Mb)
        P.put(bm_lathe([(0, 0.014), (0.072, 0.020), (0.096, 0.042), (0.104, 0.072), (0.104, 0.268), (0.1055, 0.270), (0.1055, 0.282), (0.104, 0.284), (0.104, 0.440), (0.096, 0.474),
                        (0.070, 0.500), (0.030, 0.512), (0, 0.514)], 44), "paint_red" if y < 0 else "paint_grey2", Mb)
        band(P, Mb @ T(0, 0, 0.545), 0.062, 40, 320, 0.090, 0.004, "steeldark", 26)
        P.put(bm_lathe([(0, 0.508), (0.018, 0.508), (0.018, 0.522), (0.011, 0.526), (0.011, 0.562), (0, 0.562)], 16), "brass", Mb)
        handwheel(P, Mb @ T(0, 0, 0.562), 0.024, "brass")
        P.put(bm_cyl(0.007, 0.040, 10, M=Mb @ T(-0.022, 0, 0.545) @ AX("X")), "brass")
        for z in (0.200, 0.440):
            band(P, T(0.345, y, z), 0.106, -92, 92, 0.026, 0.004, paint, 26)
            for s in (-1, 1):
                P.put(bm_box(0.120, 0.004, 0.026, M=T(0.292, y + s * 0.108, z)), paint)
    for y in (-0.292, 0.0, 0.292):
        P.put(bm_box(0.026, 0.026, 0.450, M=T(0.222, y, 0.284)), "frame")
    for z in (0.200, 0.440):
        P.put(bm_box(0.012, 0.61, 0.028, M=T(0.234, 0, z)), "frame")
    # regulator with gauge, copper pigtails, hose to the mixer
    rx, rz = 0.232, 0.660
    P.put(bm_box(0.026, 0.026, 0.180, M=T(0.222, 0, 0.590)), "frame")
    P.put(bm_lathe([(0, -0.012), (0.036, -0.012), (0.036, -0.004), (0.040, -0.003), (0.040, 0.003), (0.036, 0.004), (0.036, 0.010), (0.014, 0.022), (0.012, 0.050), (0, 0.050)], 28),
          "paint_blue", T(rx, 0, rz + 0.020) @ AX("X"))
    for y in (-0.165, 0.165):
        s = 1 if y > 0 else -1
        tube(P, [(0.306, y, 0.604), (0.270, y, 0.604), (0.250, y - s * 0.040, 0.660), (0.236, s * 0.050, 0.690), (rx, s * 0.026, rz + 0.020)], 0.0055, "copper", bend=0.02, segs=10,
             weld=False)
    dial(P, T(rx + 0.004, -0.004, rz + 0.092) @ AX("-Y"), 0.026, case="brass")
    pointer(P, T(rx + 0.004, -0.004, rz + 0.092) @ AX("-Y"), 0.026, 30)
    P.put(bm_cyl(0.005, 0.040, 10, M=T(rx + 0.004, 0.006, rz + 0.060)), "brass")
    tube(P, [(rx - 0.010, 0, rz + 0.020), (0.180, 0, rz + 0.020), (0.180, 0.0, 0.812), (0.160, 0, 0.812)], 0.0085, "rubber", bend=0.028, segs=12, weld=False)
    # magneto / oil filter side fittings, dipstick
    P.put(bm_lathe([(0, 0), (0.030, 0), (0.032, 0.006), (0.032, 0.070), (0.026, 0.080), (0, 0.082)], 26), "paint_red", T(-0.110, 0.0, 0.330) @ R(-90, "Y") @ T(0, 0, 0.012))
    rod(P, (0.105, 0.172, 0.40), (0.150, 0.200, 0.560), 0.0045)
    P.put(ring(0.013, 0.008, 0.005, 18), "steel", T(0.153, 0.202, 0.570) @ AX("Y"))
    hazard_edge(P, -0.48, 0.48, -0.427, 0.046, 0.034)
    nameplate(P, T(0.0, -hy - 0.0005, z1 - 0.022), w=0.100, h=0.030)
    ob = finish(P)

    CR, L1 = 0.042, 0.135
    C = Vector((0, 0, c))
    F = Part("FeSpin_EngineCrank")
    shaft(F, -0.47, -0.122)
    shaft(F, 0.122, 0.47)
    F.put(bm_cyl(0.030, 0.110, 24, M=AX("Y")), "steel")
    for s in (-1, 1):
        coupling(F, s, hub_len=0.055)
    pins = [crank_throw(F, y, a, CR, web_t=0.016, gap=0.026, pin_r=0.014, web_w=0.048) for y, a in zip(CY, (90, 270))]
    pulley(F, 0.080, 0.028, yb, spokes=0, mat="steeldark")
    # fan flywheel: disc with curved blades
    F.put(ring(0.185, 0.0, 0.012, 48), "iron", T(0, yf - 0.030, 0) @ AX("Y"))
    F.put(ring(0.075, 0.0, 0.066, 32), "iron", T(0, yf - 0.002, 0) @ AX("Y"))
    for k in range(16):
        F.put(bm_box(0.005, 0.050, 0.070, M=R(22.5 * k, "Y") @ T(0, yf - 0.002, 0.150) @ R(28, "Y")), "steeldark")
    F.put(ring(0.196, 0.110, 0.005, 48, 0.001), "iron", T(0, yf + 0.025, 0) @ AX("Y"))
    F.build(origin=tuple(C), parent=ob)

    def piston(ch):
        ch.put(bm_lathe([(0.028, -0.026), (0.0385, -0.026), (0.0400, -0.024), (0.0400, 0.040), (0.0385, 0.042), (0, 0.042), (0, 0.016), (0.028, 0.016)], 36), "steel")
        for z in (0.020, 0.028, 0.036):
            ch.put(ring(0.0405, 0.037, 0.003, 36, 0.0005), "steeldark", T(0, 0, z))
        ch.put(bm_cyl(0.007, 0.062, 12, M=AX("Y")), "steeldark")
    for n, (y, pin) in enumerate(zip(CY, pins), 1):
        off = C + Vector((0, y, 0))
        link(ob, n, off + pin, off + solve(pin, Vector((0, 0, 1)), L1), piston, rod_w=0.020, y_w=0.016, big_r=0.024, pin_r=0.014, big_w=0.022, small_r=0.008)
    G = Part("FeSpin_x2_Generator")
    pulley(G, 0.040, 0.026, 0.0, mat="steeldark")
    G.put(bm_cyl(0.009, 0.060, 14, M=T(0, 0.012, 0) @ AX("Y")), "steel")
    hex_nut(G, "bolt", T(0, -0.017, 0) @ AX("-Y"), af=0.018, h=0.009, washer=False)
    for k in range(8):                                                                    # cooling fan behind the pulley
        G.put(bm_box(0.012, 0.007, 0.022, M=R(45 * k, "Y") @ T(0, 0.0205, 0.046) @ R(25, "Z")), "steeldark")
    G.put(ring(0.040, 0.0, 0.004, 24), "steeldark", T(0, 0.0195, 0) @ AX("Y"))
    G.build(origin=(gx, yb, gz), parent=ob)
    empty("FeFx_Smoke_1", (mx - 0.030, 0.200, 0.978), parent=ob)
    return ob


# =============================================================================================== coal generator
def rivet_belt(P, M, r, z, n, size=0.007, a0=0.0, a1=360.0):
    """Rivets round a shell (axis Z of M)."""
    if hi():
        for k in range(n):
            a = radians(a0 + (a1 - a0) * k / n)
            rivet(P, "bolt", M @ T(r * cos(a), r * sin(a), z) @ look((cos(a), sin(a), 0)), r=size)


def build_coal_generator():
    """Gerador a Carvao (2 x 2 cells): vertical boiler fed by the belt on the left; an enclosed high-speed steam engine
    (the kind that drove ship and mill dynamos: crank and rods run in oil inside the case) with its flywheel at the
    back; an open 2 : 1 gear pair at the front drives a DC dynamo that charges the cells in the cabinet below, which the
    belt on the front takes away.
    Contracts (FxVisual.cs): feCoalGen_Crank (0.12, 0, 0.95), feCoalGen_DynamoRotor (0.42, 0, 0.95) at -2 x,
    FeWorkSpin_x3_Governor, FeNeedle_Steam, feCoalGen_PortIn_1 / PortOut_1, WireOffset, FeFx_Fire_1, FeFx_Smoke_1."""
    materials()
    P = Part("feCoalGen_Base")
    paint = "paint_green2"
    W.skid(P, -0.99, 0.99, -0.47, 0.47, h=0.10, cross=(-0.16, 0.16), mat="frame")
    P.put(bm_box(1.96, 0.92, 0.014, M=T(0, 0, 0.107)), "tread")
    zd = 0.114
    # ---------------------------------------------------------------- boiler
    bx, by, br = -0.560, 0.050, 0.345
    Mb = T(bx, by, 0)
    P.put(bm_lathe([(0, zd), (br + 0.030, zd), (br + 0.030, zd + 0.022), (br + 0.006, zd + 0.028), (br + 0.006, 0.640), (0, 0.640)], 72), "paint_black", Mb)
    P.put(bm_lathe([(br - 0.01, 0.600), (br + 0.018, 0.600), (br + 0.018, 0.680), (br - 0.01, 0.680)], 72), "paint_black", Mb)
    P.put(bm_lathe([(0, 0.670), (br, 0.670), (br, 1.420), (0, 1.420)], 72), "cladding", Mb)
    for z in (0.780, 1.045, 1.310):
        P.put(bm_lathe([(br - 0.002, z - 0.016), (br + 0.005, z - 0.016), (br + 0.005, z + 0.016), (br - 0.002, z + 0.016)], 72), "steeldark", Mb)
        P.put(bm_box(0.040, 0.020, 0.032, M=Mb @ R(-128, "Z") @ T(br + 0.008, 0, z) @ R(90, "Z")), "steeldark")
    P.put(bm_lathe([(br - 0.02, 1.405), (br + 0.020, 1.405), (br + 0.020, 1.450), (br * 0.96, 1.462), (br * 0.80, 1.508), (br * 0.55, 1.545), (0.110, 1.560), (0, 1.560)], 72),
          "paint_black", Mb)
    for z, n in ((0.618, 44), (0.662, 44), (1.428, 44)):
        rivet_belt(P, Mb, br + 0.018 if z < 1 else br + 0.020, z, n)
    P.put(bm_lathe([(0.086, 1.545), (0.128, 1.545), (0.128, 1.562), (0.100, 1.572), (0.096, 1.600), (0.092, 1.900), (0.106, 1.908), (0.106, 1.940), (0.086, 1.940)], 44),
          "stack", Mb)
    P.put(bm_cyl(0.088, 0.004, 28, M=T(bx, by, 1.880)), "soot")
    for k in range(4):                                                                     # rain cap on straps
        a = radians(45 + 90 * k)
        P.put(bm_box(0.012, 0.004, 0.062, M=T(bx + 0.101 * cos(a), by + 0.101 * sin(a), 1.950) @ R(45 + 90 * k + 90, "Z")), "steeldark")
    P.put(bm_lathe([(0, 1.990), (0.135, 1.958), (0.135, 1.953), (0, 1.984)], 40), "stack", Mb)
    # front: fire door, ash door, washout plugs
    fy = by - br - 0.004
    P.put(bm_box(0.330, 0.130, 0.400, M=T(bx, fy + 0.050, 0.350)), "paint_black")
    firebox_door(P, bx, fy - 0.015, 0.425, 0.190, 0.160)
    P.put(bm_box(0.220, 0.014, 0.110, M=T(bx, fy - 0.022, 0.220)), "iron")
    P.put(bm_box(0.180, 0.010, 0.070, M=T(bx, fy - 0.033, 0.220)), "iron")
    P.put(bm_box(0.060, 0.022, 0.012, M=T(bx, fy - 0.046, 0.235)), "steel")
    for a in (-150, -28):
        Mk = Mb @ R(a, "Z") @ T(br + 0.004, 0, 0.545) @ AX("X")
        P.put(bm_lathe([(0, 0), (0.026, 0), (0.026, 0.010), (0.014, 0.012), (0.014, 0.026), (0, 0.026)], 4), "bronze", Mk)
    gauge_glass(P, bx - 0.120, by - br - 0.030, 0.860, 1.160, by - sqrt(br * br - 0.0144) + 0.004, r=0.010)
    Mg = T(bx + 0.090, by - br - 0.055, 1.150) @ AX("-Y")
    dial(P, Mg, 0.082)
    tube(P, [(bx + 0.090, by - br + 0.020, 0.980), (bx + 0.090, by - br - 0.036, 0.980), (bx + 0.090, by - br - 0.036, 1.110), (bx + 0.090, by - br - 0.024, 1.140)], 0.009,
         "copper", bend=0.022, segs=12, weld=False)
    nameplate(P, T(bx, by - br + 0.0035, 1.245), w=0.130, h=0.060)
    pop_valve(P, bx - 0.190, by + 0.050, 1.520, 1.25)
    pop_valve(P, bx - 0.150, by + 0.150, 1.520, 1.25)
    # belt port with the coal: duct, stoker chute into the firebox
    belt_port(P, (-1.0, 0, BP_Z), (-1, 0, 0), 0.115, "in")
    # ---------------------------------------------------------------- engine
    ex, cz = 0.120, 0.950
    P.put(bm_box(0.330, 0.500, 0.030, M=T(ex, -0.020, zd + 0.015)), paint)
    P.put(bm_frustum(0.150, 0.225, 0.130, 0.200, zd + 0.03, 0.720, cx=ex, cy=-0.020), paint)
    for s in (-1, 1):
        for x in (ex - 0.140, ex + 0.140):
            hex_nut(P, "bolt", T(x, -0.020 + s * 0.232, zd + 0.030), af=0.026, h=0.015, stud=0.012)
    P.put(bm_box(0.170, 0.012, 0.330, M=T(ex, -0.232, 0.430) @ R(-1.6, "X")), "iron")                  # bed door
    for sx in (-1, 1):
        for z in (0.300, 0.430, 0.560):
            hex_nut(P, "bolt", T(ex + sx * 0.074, -0.238 + (z - 0.43) * 0.03, z) @ AX("-Y"), af=0.015, h=0.008, washer=False)
    P.put(bm_box(0.290, 0.440, 0.022, M=T(ex, -0.020, 0.727)), paint)
    P.put(bm_box(0.250, 0.400, 0.440, M=T(ex, -0.020, 0.950)), paint)                                 # crankcase
    P.put(bm_box(0.274, 0.424, 0.022, M=T(ex, -0.020, 1.171)), paint)
    for s in (-1, 1):
        y = -0.020 + s * 0.200
        P.put(bm_lathe([(0.0365, 0), (0.105, 0), (0.105, 0.014), (0.070, 0.022), (0.062, 0.052), (0.0365, 0.052)], 40), "iron", T(ex, y, cz) @ AX("Y" if s > 0 else "-Y"))
        P.put(ring(0.050, 0.0365, 0.010, 32), "bronze", T(ex, y + s * 0.054, cz) @ AX("Y"))
        bolts_ring(P, T(ex, y, cz) @ AX("Y" if s > 0 else "-Y") @ T(0, 0, 0.014), 0.089, 8, 0.017)
        for x in (-1, 1):
            for z in (0.727, 1.182):
                hex_nut(P, "bolt", T(ex + x * 0.118, -0.020 + s * 0.200, z + 0.011 if z < 1 else z), af=0.018, h=0.011, washer=False)
    for y in (-0.110, 0.070):                                                                # oval inspection doors, gap side
        P.put(bm_box(0.012, 0.130, 0.220, M=T(ex - 0.130, y, 0.950)), "iron")
        P.put(bm_box(0.016, 0.026, 0.180, M=T(ex - 0.138, y, 0.950)), "iron")
        hex_nut(P, "bolt", T(ex - 0.146, y, 0.950) @ AX("-X"), af=0.024, h=0.014)
    P.put(bm_cyl(0.022, 0.014, 20, M=T(ex - 0.095, -0.222, 0.780) @ AX("-Y")), "brass")                  # oil level glass
    P.put(bm_cyl(0.015, 0.016, 20, M=T(ex - 0.095, -0.223, 0.780) @ AX("-Y")), "glass")
    # distance piece, cylinder, cover, valve chest
    Mc = T(ex, 0.015, 0)
    P.put(bm_lathe([(0, 1.18), (0.125, 1.18), (0.120, 1.200), (0.090, 1.212), (0.084, 1.270), (0.110, 1.284), (0.132, 1.288), (0.132, 1.306), (0, 1.306)], 48), paint, Mc)
    P.put(bm_lathe([(0, 1.300), (0.116, 1.300), (0.116, 1.600), (0, 1.600)], 48), "cladding", Mc)
    for z in (1.345, 1.560):
        P.put(ring(0.1195, 0.113, 0.018, 48), "brass", Mc @ T(0, 0, z))
    P.put(bm_lathe([(0, 1.594), (0.134, 1.594), (0.134, 1.612), (0.128, 1.616), (0.128, 1.630), (0.080, 1.640), (0.074, 1.656), (0, 1.660)], 48), "iron", Mc)
    bolts_ring(P, Mc @ T(0, 0, 1.630), 0.112, 10, 0.019)
    P.put(bm_box(0.150, 0.110, 0.240, M=T(ex, -0.135, 1.450)), paint)
    P.put(bm_box(0.170, 0.016, 0.260, M=T(ex, -0.196, 1.450)), "iron")
    for sx in (-1, 1):
        for k in range(4):
            hex_nut(P, "bolt", T(ex + sx * 0.072, -0.204, 1.345 + 0.070 * k) @ AX("-Y"), af=0.016, h=0.009, washer=False)
    P.put(bm_cyl(0.013, 0.170, 16, M=T(ex, -0.130, 1.255)), "steel")
    P.put(bm_box(0.080, 0.080, 0.030, M=T(ex, -0.130, 1.190)), paint)
    # steam main: crown, stop valve, over to the governor throttle on the chest; exhaust to the stack
    r = 0.028
    sx0, sy0 = bx + 0.190, by - 0.110
    P.put(bm_lathe([(0, 1.490), (0.050, 1.490), (0.050, 1.525), (0, 1.525)], 28), "steeldark", T(sx0, sy0, 0))
    tube(P, [(sx0, sy0, 1.500), (sx0, sy0, 1.740), (ex, -0.135, 1.740), (ex, -0.135, 1.560)], r, "pipe", bend=0.060, segs=20)
    globe_valve(P, (-0.130, -0.075 - 0.028, 1.740), (1, -0.02, 0), (0, -0.55, 0.8), 0.026, wheel=0.056)
    P.put(bm_lathe([(0, 1.565), (0.052, 1.565), (0.052, 1.582), (0.040, 1.588), (0.044, 1.640), (0.030, 1.660), (0, 1.660)], 28), "iron", T(ex, -0.135, 0))
    tube(P, [(ex, 0.110, 1.420), (ex, 0.215, 1.420), (-0.200, 0.215, 1.420), (-0.200, 0.215, 1.700), (bx + 0.080, by + 0.040, 1.700)], 0.032, "pipe", bend=0.070, segs=20)
    P.put(ring(0.062, 0.0, 0.016, 28), "steeldark", T(ex, 0.138, 1.420) @ AX("Y"))
    # governor bracket beside the chest
    gvx, gvy, gvz = ex + 0.178, -0.185, 1.520
    P.put(bm_box(0.120, 0.034, 0.050, M=T(ex + 0.125, gvy + 0.008, gvz - 0.045)), paint)
    P.put(bm_lathe([(0, -0.075), (0.034, -0.075), (0.034, -0.015), (0.022, -0.006), (0.022, 0.012), (0, 0.012)], 22), "iron", T(gvx, gvy, gvz))
    # ---------------------------------------------------------------- dynamo on the cabinet
    dx, r = 0.420, 0.128
    x0, x1, y0, y1, z1 = 0.300, 0.950, -0.300, 0.255, 0.740
    P.put(bm_box(x1 - x0, y1 - y0, z1 - zd, M=T((x0 + x1) / 2, (y0 + y1) / 2, (z1 + zd) / 2)), "paint_grey2")
    P.put(bm_box(x1 - x0 + 0.020, y1 - y0 + 0.020, 0.016, M=T((x0 + x1) / 2, (y0 + y1) / 2, z1 + 0.004)), "paint_grey2")
    for x in (x0, x1):
        for y in (y0, y1):
            E.angle_post(P, x + (-0.003 if x == x0 else 0.003), y + (-0.003 if y == y0 else 0.003), 1 if x == x0 else -1, 1 if y == y0 else -1, zd, z1, 0.036, 0.006, "steeldark")
    for k in range(6):                                                                      # ventilation louvres on the end
        P.put(bm_box(0.004, 0.300, 0.030, M=T(x1 + 0.004, -0.020, 0.300 + 0.052 * k) @ R(28, "Y")), "steeldark")
    belt_port(P, (0.5, -0.5, BP_Z), (0, -1, 0), 0.205, "out")
    # meters and the battery switch above the port
    P.put(bm_box(0.420, 0.012, 0.240, M=T(0.660, y0 - 0.006, 0.575)), "slate")
    for sx in (-1, 1):
        for z in (0.475, 0.675):
            hex_nut(P, "bolt", T(0.660 + sx * 0.192, y0 - 0.012, z) @ AX("-Y"), af=0.014, h=0.007, washer=False)
    for x, a in ((0.540, 42), (0.690, -20)):
        dial(P, T(x, y0 - 0.020, 0.585) @ AX("-Y"), 0.066, red=21, case="brass")
        pointer(P, T(x, y0 - 0.020, 0.585) @ AX("-Y"), 0.066, a)
    for k in range(2):
        for z in (0.610, 0.525):
            P.put(bm_box(0.014, 0.020, 0.024, M=T(0.795 + 0.034 * k, y0 - 0.022, z)), "copper")
        P.put(bm_box(0.008, 0.012, 0.110, M=T(0.795 + 0.034 * k, y0 - 0.034, 0.572)), "copper")
    P.put(bm_box(0.056, 0.014, 0.016, M=T(0.812, y0 - 0.036, 0.632)), "markblack")
    # dynamo yoke, feet, end shields, brush gear
    My = T(dx, 0, cz) @ AX("Y")
    P.put(bm_lathe([(r * 0.80, -0.170), (r, -0.170), (r + 0.006, -0.162), (r + 0.006, 0.062), (r, 0.070), (r * 0.80, 0.070)], 48), "paint_blue", My)
    P.put(bm_lathe([(0.0275, -0.262), (0.050, -0.262), (0.055, -0.250), (0.060, -0.205), (r * 0.7, -0.190), (r + 0.002, -0.176), (r + 0.002, -0.166), (0.0275, -0.166)], 48), "iron", My)
    P.put(ring(0.040, 0.0262, 0.010, 28), "bronze", T(dx, -0.264, cz) @ AX("Y"))
    P.put(bm_lathe([(0.0275, 0.180), (0.052, 0.180), (0.052, 0.225), (0.0275, 0.225)], 32), "iron", My)
    P.put(ring(0.040, 0.0262, 0.056, 28), "bronze", T(dx, 0.202, cz) @ AX("Y"))
    for k in range(4):
        Mk = T(dx, 0, cz) @ R(45 + 90 * k, "Y")
        P.put(bm_box(0.026, 0.150, 0.014, M=Mk @ T(0, 0.130, 0.090) @ R(-21, "X")), "iron")
        P.put(bm_box(0.090, 0.200, 0.030, M=Mk @ T(0, -0.050, r * 0.76)), "winding")
        P.put(bm_box(0.060, 0.170, 0.016, M=Mk @ T(0, -0.050, r * 0.76 - 0.022)), "steeldark")
        hex_nut(P, "bolt", Mk @ T(0, -0.050, r + 0.005), af=0.022, h=0.012, washer=False)
        Mq = T(dx, 0.118, cz) @ R(90 * k, "Y")                                                 # brush holders
        P.put(bm_box(0.020, 0.026, 0.026, M=Mq @ T(0, 0, 0.066)), "brass")
        P.put(bm_box(0.012, 0.018, 0.014, M=Mq @ T(0, 0, 0.0545)), "soot")
        rod(P, Mq @ Vector((0, 0, 0.072)), Mq @ Vector((0, -0.055, 0.105)), 0.0045, "brass", 8)
    for y in (-0.130, 0.030):
        plate_xz(P, [(dx - 0.110, z1 + 0.010), (dx + 0.110, z1 + 0.010), (dx + 0.085, cz - 0.080), (dx + 0.055, cz - 0.108), (dx - 0.055, cz - 0.108), (dx - 0.085, cz - 0.080)],
                 y - 0.014, y + 0.014, "paint_blue")
        P.put(bm_box(0.290, 0.050, 0.014, M=T(dx, y, z1 + 0.018)), "paint_blue")
        for sx in (-1, 1):
            hex_nut(P, "bolt", T(dx + sx * 0.128, y, z1 + 0.025), af=0.020, h=0.012, washer=False)
    P.put(bm_box(0.150, 0.110, 0.014, M=T(dx, -0.020, cz + r + 0.018)), "slate")
    P.put(bm_box(0.060, 0.060, 0.016, M=T(dx, -0.020, cz + r + 0.006)), "paint_blue")
    insulator(P, dx, 0.0, cz + r + 0.025, h=0.160, r=0.032)
    insulator(P, dx + 0.052, -0.052, cz + r + 0.025, h=0.070, r=0.022)
    tube(P, [(dx + 0.052, -0.052, cz + r + 0.120), (dx + 0.110, -0.070, cz + r + 0.090), (dx + 0.170, -0.100, 0.960), (dx + 0.170, -0.100, z1 + 0.012)], 0.008, "rubber", bend=0.04,
         segs=12, weld=False)
    P.put(bm_lathe([(0, 0), (0.016, 0), (0.016, 0.014), (0.011, 0.020), (0, 0.020)], 6), "brass", T(dx + 0.170, -0.100, z1 + 0.012))
    # feed tank on the cabinet, hand feed pump, line round the back to the boiler
    tx0, tx1, tz = 0.660, 0.935, 1.120
    P.put(bm_box(tx1 - tx0, 0.460, tz - z1 - 0.012, M=T((tx0 + tx1) / 2, -0.010, (tz + z1 + 0.012) / 2)), "paint_blue")
    P.put(bm_box(tx1 - tx0 + 0.018, 0.478, 0.014, M=T((tx0 + tx1) / 2, -0.010, tz)), "paint_blue")
    P.put(bm_lathe([(0, 0), (0.045, 0), (0.045, 0.020), (0.030, 0.028), (0, 0.028)], 28), "brass", T((tx0 + tx1) / 2, -0.090, tz + 0.007))
    for y in (-0.241, 0.221):
        rivet_row(P, (tx0 + 0.02, y, tz - 0.030), (tx1 - 0.02, y, tz - 0.030), 9, (0, y, 0), 0.006)
        rivet_row(P, (tx0 + 0.02, y, z1 + 0.045), (tx1 - 0.02, y, z1 + 0.045), 9, (0, y, 0), 0.006)
    tube(P, [(0.880, 0.200, 0.820), (0.880, 0.410, 0.820), (0.880, 0.410, 0.170), (-0.150, 0.410, 0.170), (-0.150, 0.410, 0.500), (-0.150, 0.190, 0.500), (-0.260, 0.140, 0.500)], 0.014,
         "copper", bend=0.040, segs=14)
    check_valve(P, (-0.150, 0.410, 0.330), (0, 0, 1), 0.016)
    for x in (0.250, 0.640):
        P.put(bm_box(0.030, 0.050, 0.044, M=T(x, 0.410, 0.136)), "steeldark")
    # gear guard: hoops over both wheels on two struts
    for s in (-1, 1):
        y = -0.360 + s * 0.045
        band(P, T(ex, y, cz) @ R(90, "X"), 0.224, 28, 205, 0.012, 0.006, "paint_yellow_guard", 28)
        band(P, T(dx, y, cz) @ R(90, "X"), 0.124, -40, 118, 0.012, 0.006, "paint_yellow_guard", 20)
    for a in (40, 80, 120, 160, 200):
        q = Vector((ex + 0.227 * cos(radians(a)), 0, cz + 0.227 * sin(radians(a))))
        P.put(bm_box(0.006, 0.100, 0.018, M=T(q.x, -0.360, q.z) @ R(-a, "Y")), "paint_yellow_guard")
    for a in (-30, 20, 70):
        q = Vector((dx + 0.127 * cos(radians(a)), 0, cz + 0.127 * sin(radians(a))))
        P.put(bm_box(0.006, 0.100, 0.018, M=T(q.x, -0.360, q.z) @ R(-a, "Y")), "paint_yellow_guard")
    flat(P, (ex - 0.115, -0.315, cz + 0.196), (ex - 0.100, -0.216, cz + 0.165), 0.022, 0.006, (1, 0, 0), "paint_yellow_guard")
    flat(P, (ex + 0.040, -0.315, cz + 0.224), (ex + 0.040, -0.226, cz + 0.215), 0.022, 0.006, (1, 0, 0), "paint_yellow_guard")
    flat(P, (dx + 0.112, -0.315, cz + 0.058), (dx + 0.098, -0.170, cz + 0.070), 0.022, 0.006, (0, 0, 1), "paint_yellow_guard")
    hazard_edge(P, -0.99, 0.99, -0.4715, 0.050, 0.040)
    ob = finish(P)

    F = Part("feCoalGen_Crank")
    F.put(bm_lathe([(0, -0.405), (0.033, -0.405), (0.035, -0.402), (0.035, 0.392), (0.033, 0.395), (0, 0.395)], 32), "steel", AX("Y"))
    gear(F, 40, 0.20, 0.048, -0.360, (1, 0), True, 0.0, (0.062, 0.070), 0.45, 6, mat="iron")
    hex_nut(F, "bolt", T(0, -0.402, 0) @ AX("-Y"), af=0.050, h=0.020)
    flywheel(F, 0.370, 0.066, 0.335, rim=0.060, hub=0.068, spokes=6)
    hex_nut(F, "bolt", T(0, 0.392, 0) @ AX("Y"), af=0.050, h=0.020)
    F.build(origin=(ex, 0, cz), parent=ob)
    D = Part("feCoalGen_DynamoRotor")
    D.put(bm_lathe([(0, -0.400), (0.024, -0.400), (0.026, -0.398), (0.026, 0.234), (0.024, 0.236), (0, 0.236)], 28), "steel", AX("Y"))
    gear(D, 20, 0.10, 0.052, -0.360, (-1, 0), False, 0.0, (0.045, 0.066), 0.5, 0, mat="steel")
    hex_nut(D, "bolt", T(0, -0.398, 0) @ AX("-Y"), af=0.036, h=0.016)
    W.armature(D, -0.135, 0.030, 0.060, slots=14)
    W.commutator(D, 0.090, 0.148, 0.048, bars=20)
    D.build(origin=(dx, 0, cz), parent=ob)
    gv = Part("FeWorkSpin_x3_Governor")
    flyballs(gv, 0.215, 0.110, 0.080, 0.050, 2, 0.028, 0.009, z0=0.0)
    to_local(gv, (0, 0, 0), (90, 0, 0))
    gv.build(origin=(gvx, gvy, gvz + 0.006), rot=(90, 0, 0), parent=ob)
    needle("FeNeedle_Steam", Mg @ T(0, 0, 0.0085), ob, r=0.082, red=True)
    empty("feCoalGen_PortIn_1", (-1.0, 0, BP_Z), parent=ob).rotation_euler = (0, radians(-90), 0)
    empty("feCoalGen_PortOut_1", (0.5, -0.5, BP_Z), parent=ob).rotation_euler = (radians(90), 0, 0)
    empty("WireOffset", (dx, 0.0, cz + r + 0.215), parent=ob)
    empty("FeFx_Fire_1", (bx, fy - 0.050, 0.400), parent=ob)
    empty("FeFx_Smoke_1", (bx, by, 1.960), parent=ob)
    return ob


BUILDERS = {"feSpeedBox": build_speed_box, "feTorqueRegulator": build_torque_regulator, "feTorqueGauge": build_torque_gauge,
            "feCrank": build_crank, "feCoalEngine": build_coal_engine, "feGasEngine": build_gas_engine, "feGasMotor": build_gas_motor,
            "feCoalGenerator": build_coal_generator}
B.BUILDERS.update(BUILDERS)

# What check_energy.py may find: contacts that the real machine has (a shaft in its bearings, a pin in its eye, teeth in
# mesh), ports, names of the code contracts. A contact without a rule here is a failure.
SHAFT_Y = [("shaft +Y", (0, 0.5, AXZ), (0, 1, 0), 0.06), ("shaft -Y", (0, -0.5, AXZ), (0, -1, 0), 0.06)]
LINKS = lambda *n: [a + str(k) for k in n for a in ("FeCrankPin_", "FeCrosshead_", "FeConrod_")]  # noqa: E731
JOINTS = [("Conrod_1", "Crosshead_1", None), ("Conrod_2", "Crosshead_2", None), ("Conrod", "EngineCrank", None)]


def near_axis(r, x=0.0, z=AXZ):
    return lambda p: math.hypot(p.x - x, p.z - z) < r


SPEC = {
    "feSpeedBox": dict(names=["FeSpinIn_SpeedBox", "FeSpinOut_SpeedBox"], ports=SHAFT_Y,
                       ok=[("Spin(In|Out)_", "static", near_axis(0.075)), ("Layshaft", "static", lambda p: abs(p.y) > 0.28),
                           ("Layshaft", "Gear|SpinIn", None), ("Gear", "SpinOut", None), ("SpinIn", "SpinOut", None)]),
    "feTorqueRegulator": dict(names=["FeSpinIn_Regulator", "FeSpinOut_Regulator"], ports=SHAFT_Y,
                              ok=[("SpinIn", "SpinOut", None), ("Spin(In|Out)", "static", near_axis(0.075)),
                                  ("Governor", "static", lambda p: p.z < 0.76)]),
    "feTorqueGauge": dict(names=["FeSpin_Gauge%d" % k for k in range(1, 7)] + ["FeSpin_x0.25_GaugeDial"],
                          ports=SHAFT_Y + [("shaft +X", (0.5, 0, AXZ), (1, 0, 0), 0.06), ("shaft -X", (-0.5, 0, AXZ), (-1, 0, 0), 0.06),
                                           ("shaft up", (0, 0, 1), (0, 0, 1), 0.06), ("shaft down", (0, 0, 0), (0, 0, -1), 0.06)],
                          ok=[("GaugeDial", "static", None), ("Gauge\\d", "static", lambda p: max(abs(p.x), abs(p.y), abs(p.z - AXZ)) < 0.29), ("Gauge\\d", "Gauge\\d", None)]),
    "feCrank": dict(names=["feCrank_Rotor", "feCrank_DynamoPulley", "feCrank_Module", "feCrank_Battery", "WireOffset"],
                    rates={"feCrank_Rotor": 1.0, "feCrank_DynamoPulley": 2.222},
                    ok=[("Rotor", "static", near_axis(0.05, 0, 0.62)), ("Rotor|Pulley", "static", lambda p: p.y > 0.39),
                        ("Pulley", "static", near_axis(0.03, 0, 0.17))]),
    "feCoalEngine": dict(names=["FeSpin_EngineCrank", "FeNeedle_Steam", "FeFx_Fire_1", "FeFx_Smoke_1"] + LINKS(1, 2), ports=SHAFT_Y,
                         ok=JOINTS + [("EngineCrank", "static", lambda p: near_axis(0.075)(p) and (-0.29 < p.y < -0.18 or 0.13 < p.y < 0.24)),
                                      ("Crosshead", "static", lambda p: p.z > 0.72 or abs(p.x) > 0.02)]),
    "feGasEngine": dict(names=["FeSpin_EngineCrank", "FeFx_Smoke_1"] + LINKS(1), ports=SHAFT_Y,
                        ok=JOINTS + [("EngineCrank", "static", lambda p: near_axis(0.08)(p) and 0.10 < abs(p.y) < 0.23), ("CamGear", "EngineCrank", lambda p: p.x < 0.10),
                                     ("CamGear", "static", lambda p: math.hypot(p.x - 0.18, p.z - 0.392) < 0.04), ("Crosshead", "static", lambda p: p.x > 0.12)]),
    "feGasMotor": dict(names=["FeSpin_EngineCrank", "FeFx_Smoke_1"] + LINKS(1, 2), ports=SHAFT_Y,
                       ok=JOINTS + [("EngineCrank", "static", lambda p: near_axis(0.085)(p) and 0.14 < abs(p.y) < 0.24), ("Crosshead", "static", lambda p: p.z > 0.60),
                                    ("EngineCrank|Generator", "static", lambda p: abs(p.y + 0.318) < 0.02),
                                    ("Generator", "static", near_axis(0.02, -0.285, 0.655))]),
    "feCoalGenerator": dict(cells=(-1, 1, -.5, .5, 0, 2), rates={"feCoalGen_Crank": 1.0, "feCoalGen_DynamoRotor": -2.0},
                            names=["feCoalGen_Crank", "feCoalGen_DynamoRotor", "feCoalGen_PortIn_1", "feCoalGen_PortOut_1", "WireOffset", "FeFx_Fire_1", "FeFx_Smoke_1"],
                            ports=[("coal in", (-1, 0, .25), (-1, 0, 0), 0.0)][:0],
                            ok=[("_Crank", "DynamoRotor", lambda p: p.y < -0.33), ("_Crank", "static", lambda p: near_axis(0.06, 0.12, 0.95)(p) and -0.29 < p.y < 0.26),
                                ("DynamoRotor", "static", lambda p: near_axis(0.056, 0.42, 0.95)(p)), ("Governor", "static", lambda p: p.z < 1.56)]),
}


if __name__ == "__main__":
    run(BUILDERS, "Art/feHD2/build_energy.py")
