"""Batch "Bancadas e oficinas", part 1: metal, wood and machines. Parts Press, Weapon and Tool Assembler, Mod Bench,
Metal Shop, Sawmill, Concrete Mixer and Garage, rebuilt from code to the standard of the Steam Engine (README.md).

    blender -b --factory-startup --python Art/feHD2/build_shops.py -- [block ...] [--out dir]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shop_common import *  # noqa: E402,F401,F403
from shop_common import B, W, E, C  # noqa: E402


# =============================================================================================== press
def build_press():
    """Prensa de Pecas: overhung-crank power press. Belt from the socket shaft to the flywheel, shaft through the crown,
    crank disc, connecting rod and ram in adjustable gibs over a die set; blanks on the left, pressed parts in a crate."""
    materials()
    P = Part("feM_Press_Base")
    paint, cx, zc, yr = "paint_green2", -0.10, 1.55, -0.125
    box(P, -0.62, 0.70, -0.40, 0.42, 0, 0.030, "frame")
    anchors(P, [(x, y) for x in (-0.57, 0.65) for y in (-0.35, 0.37)], 0.030)
    # bed, bolster, columns, crown
    box(P, cx - 0.405, cx + 0.405, -0.290, 0.200, 0.030, 0.600, paint)
    box(P, cx - 0.430, cx + 0.430, -0.310, 0.215, 0.030, 0.075, paint)
    for x in (-0.26, 0.0, 0.26):                                                      # ribs and a cover on the bed front
        box(P, cx + x - 0.010, cx + x + 0.010, -0.304, -0.289, 0.075, 0.585, paint)
    box(P, cx - 0.21, cx - 0.05, -0.298, -0.289, 0.180, 0.420, "steeldark")
    for x in (-0.195, -0.065):
        for z in (0.195, 0.405):
            nut(P, (cx + x, -0.298, z), "-Y", af=0.013, h=0.006)
    box(P, cx - 0.300, cx + 0.300, -0.285, 0.080, 0.598, 0.655, "steel")
    for y in (-0.225, -0.025):                                                        # T slots
        box(P, cx - 0.301, cx + 0.301, y - 0.008, y + 0.008, 0.640, 0.6562, "soot")
    for s in (-1, 1):
        a, b = sorted((cx + s * 0.275, cx + s * 0.405))
        plate_yz(P, [(-0.215, 0.598), (0.200, 0.598), (0.200, 1.330), (-0.150, 1.330), (-0.215, 1.260)], a, b, paint)
        xo = cx + s * 0.405
        for y in (-0.170, 0.160):
            box(P, *sorted((xo, xo + s * 0.012)), y - 0.012, y + 0.012, 0.600, 1.250 if y < 0 else 1.700, paint)
        box(P, *sorted((xo, xo + s * 0.010)), -0.170, 0.160, 0.900, 0.918, paint)
        for y0, y1 in ((-0.212, -0.196), (-0.054, -0.038)):                           # gibs with their set screws
            box(P, *sorted((cx + s * 0.195, cx + s * 0.277)), y0, y1, 0.830, 1.300, "steel")
        box(P, *sorted((cx + s * 0.226, cx + s * 0.277)), -0.200, -0.050, 0.830, 1.300, "bronze")
        for z in (0.90, 1.05, 1.20):
            nut(P, (cx + s * 0.236, -0.212, z), "-Y", af=0.015, h=0.008)
    P.put(bm_prism([(cx - 0.405, 1.328), (cx + 0.405, 1.328), (cx + 0.405, 1.720), (cx + 0.330, 1.800), (cx - 0.330, 1.800), (cx - 0.405, 1.720)], -0.030, 0.200, M=XZ(0)), paint)
    bearing_cap(P, -0.030, -1, zc=zc, x=cx, ro=0.110, t=0.026, mat=paint, n=8, nipple=False)
    bearing_cap(P, 0.200, 1, zc=zc, x=cx, ro=0.110, t=0.036, mat=paint, n=8)
    for a in (40, 90, 140, 215, 325):
        P.put(bm_box(0.150, 0.012, 0.014, M=T(cx, -0.033, zc) @ R(-a, "Y") @ T(0.180, 0, 0)), paint)
    for s in (-1, 1):                                                                 # lifting eyes, oil cups
        band(P, T(cx + s * 0.250, 0.085, 1.812) @ R(90, "X"), 0.018, 0, 360, 0.012, 0.010, "steeldark", 24)
        P.put(bm_lathe([(0, 0), (0.007, 0), (0.007, 0.012), (0.014, 0.016), (0.014, 0.034), (0, 0.036)], 16), "brass", T(cx + s * 0.075, 0.085, 1.799))
        tube(P, [(cx + s * 0.075, 0.075, 1.803), (cx + s * 0.075, -0.040, 1.803), (cx + s * 0.075, -0.040, 1.655)], 0.004, "copper", bend=0.018, segs=8, weld=False)
    nameplate(P, T(cx + 0.270, -0.030, 1.700) @ R(180, "Z"), 0.13, 0.060)
    # die: lower half with guide posts and the strip being pressed
    box(P, cx - 0.170, cx + 0.170, -0.215, -0.035, 0.655, 0.690, "steeldark")
    box(P, cx - 0.085, cx + 0.085, -0.180, -0.070, 0.690, 0.722, "steel")
    for s in (-1, 1):
        P.put(bm_cyl(0.011, 0.150, 16, M=T(cx + s * 0.145, -0.125, 0.762)), "steel")
        for y in (-0.232, -0.018):
            box(P, cx + s * 0.140 - 0.014, cx + s * 0.140 + 0.014, y - 0.026, y + 0.026, 0.655, 0.700, "iron")
            nut(P, (cx + s * 0.140, y, 0.700), af=0.018, h=0.012)
    box(P, cx - 0.350, cx + 0.225, -0.170, -0.080, 0.7222, 0.7262, "steeldark")
    P.put(bm_cyl(0.030, 0.0012, 28, M=T(cx + 0.115, -0.125, 0.7264)), "soot")                 # hole left by the last stroke
    # barrier in front of the die, palm buttons
    for z in (0.76, 0.81, 0.86, 0.91):
        rod(P, (cx - 0.330, -0.262, z), (cx + 0.330, -0.262, z), 0.006, "paint_yellow_guard", 10)
    for s in (-1, 1):
        box(P, cx + s * 0.330 - 0.010, cx + s * 0.330 + 0.010, -0.272, -0.206, 0.725, 0.940, "paint_yellow_guard")
        box(P, cx + s * 0.300 - 0.050, cx + s * 0.300 + 0.050, -0.352, -0.288, 0.500, 0.585, "steeldark")
        P.put(bm_lathe([(0, 0), (0.026, 0), (0.026, 0.010), (0.012, 0.012), (0.012, 0.018), (0.030, 0.022), (0.030, 0.032), (0.018, 0.042), (0, 0.044)], 24), "paint_red" if s < 0 else "paint_green2",
              T(cx + s * 0.300, -0.320, 0.584))
        tube(P, [(cx + s * 0.300, -0.320, 0.505), (cx + s * 0.300, -0.320, 0.110), (cx + s * 0.300, -0.300, 0.110)], 0.008, "rubber", segs=8, weld=False)
    hazard_edge(P, cx - 0.300, cx + 0.300, -0.2865, 0.626, 0.030)
    # bearing of the socket shaft
    bearing_stand(P, 0.5, 0.120, AXZ, 0.030, 0.095, 0.055, 0.070, paint)
    # belt with its guard
    yb = 0.300
    belt(P, (0.5, AXZ), 0.110, (cx, zc), 0.300, yb, w=0.050)
    belt_guard(P, (0.5, AXZ), 0.112, (cx, zc), 0.302, 0.250, 0.396, bars="back")
    box(P, 0.470, 0.530, 0.388, 0.396, 0.030, 0.366, "paint_yellow_guard")
    for z in (1.250, 1.780):
        box(P, cx - 0.316, cx - 0.286, 0.199, 0.258, z - 0.015, z + 0.015, "paint_yellow_guard")
    # stand with blanks (left)
    for x in (-0.955, -0.655):
        for y in (-0.330, 0.050):
            box(P, x - 0.016, x + 0.016, y - 0.016, y + 0.016, 0, 0.640, "frame")
    for z in (0.150, 0.640):
        box(P, -0.975, -0.635, -0.350, 0.070, z, z + 0.012, "frame")
    for k in range(7):
        P.put(bm_box(0.290, 0.330, 0.0075, M=T(-0.805 + 0.004 * (k % 3), -0.140, 0.6562 + 0.0080 * k) @ R(1.5 * ((k * 7) % 5 - 2), "Z")), "steeldark")
    for k in range(3):
        P.put(bm_cyl(0.017, 0.340, 16, M=T(-0.880 + 0.040 * k, -0.140, 0.179) @ AX("Y")), "steel")
    can(P, -0.720, -0.060, 0.162, 0.038, 0.110, "paint_red")
    # crate with pressed parts (right)
    crate(P, 0.420, 0.900, -0.440, -0.080, 0.0305, 0.220)
    for k in range(14):
        q = T(0.500 + 0.080 * (k % 5), -0.360 + 0.100 * (k // 5), 0.187 + 0.004 * (k % 3)) @ R(47 * k, "Z") @ R(8 + 5 * (k % 4), "X")
        P.put(ring(0.040, 0.014, 0.010, 24) if k % 3 else bm_box(0.080, 0.050, 0.008), "steel" if k % 2 else "steeldark", q)
    box(P, 0.430, 0.890, -0.430, -0.090, 0.060, 0.182, "steeldark")
    ob = finish(P)
    # crankshaft with the flywheel
    F = Part("FeSpin_x0.3667_CrankFlywheel")
    F.put(bm_lathe([(0, -0.062), (SH_R, -0.062), (SH_R, 0.352), (SH_R - 0.004, 0.356), (0, 0.356)], 40), "steel", AX("Y"))
    F.put(bm_lathe([(0, -0.096), (0.146, -0.096), (0.150, -0.092), (0.150, -0.066), (0.146, -0.062), (0, -0.062)], 48), "steeldark", AX("Y"))
    a, th = 35, 0.075
    F.put(bm_cyl(0.024, 0.066, 24, M=T(th * cos(radians(a)), -0.125, th * sin(radians(a))) @ AX("Y")), "steel")
    hex_nut(F, "bolt", T(th * cos(radians(a)), -0.156, th * sin(radians(a))) @ AX("-Y"), af=0.034, h=0.014)
    F.put(bm_box(0.120, 0.012, 0.060, M=R(-a, "Y") @ T(-0.080, -0.100, 0)), "iron")                      # counterweight
    flywheel(F, 0.300, 0.080, yb, rim=0.055, hub=0.085, spokes=6)
    hex_nut(F, "bolt", T(0, 0.355, 0) @ AX("Y"), af=0.060, h=0.022)
    F.build(origin=(cx, 0, zc), parent=ob)
    pin = Vector((cx + th * cos(radians(a)), yr, zc + th * sin(radians(a))))
    L = 0.340
    cross = Vector((cx, yr, pin.z - sqrt(L * L - (pin.x - cx) ** 2)))

    def ram(H):
        for s in (-1, 1):
            H.put(bm_prism(hull([(0, 0, 0.032), (0, -0.080, 0.060)]), *sorted((s * 0.022, s * 0.040)), M=XZ(0)), "iron")
        H.put(bm_cyl(0.013, 0.100, 20, M=AX("Y")), "steel")
        H.put(bm_box(0.448, 0.138, 0.200, M=T(0, 0, -0.170)), paint)
        H.put(bm_box(0.340, 0.180, 0.034, M=T(0, 0, -0.286)), "steeldark")                              # upper shoe, bushes, punch
        H.put(bm_box(0.120, 0.080, 0.048, M=T(0, 0, -0.326)), "steel")
        for s in (-1, 1):
            H.put(ring(0.022, 0.0125, 0.070, 24), "bronze", T(s * 0.145, 0, -0.300))
            nut(H, (s * 0.090, -0.090, -0.286), "-Y", af=0.014, h=0.007)
        H.put(bm_box(0.300, 0.004, 0.030, M=T(0, -0.070, -0.240)), "hazard")
        H.put(bm_box(0.110, 0.004, 0.050, M=T(0, -0.070, -0.160)), "brass")
    link(ob, 1, pin, cross, lambda H: ram(H), rod_w=0.060, y_w=0.036, big_r=0.044, pin_r=0.0245, big_w=0.040, small_r=0.0135, mat="iron")

    def dp(F):
        pulley(F, 0.110, 0.056, yb, bore=0.05)
        F.put(ring(0.075, 0.05, 0.070, 28), "steeldark", T(0, yb, 0) @ AX("Y"))
    drive(ob, 0.5, 0.060, dp)
    return ob


# =============================================================================================== assembler
def pillar_machine(P, ob_parts, x, ys, zt, paint, base_z):
    """Static part of a belt-driven pillar machine on a bench: column, foot, belt with guard and shaft bearing."""
    top_drive(P, x, ys + 0.02, zt, paint)
    P.put(bm_cyl(0.043, zt - 0.10 - base_z, 32, M=T(x, ys + 0.160, (zt - 0.10 + base_z) / 2)), "steel")
    P.put(bm_lathe([(0, 0), (0.090, 0), (0.090, 0.016), (0.066, 0.026), (0.062, 0.070), (0.044, 0.074), (0, 0.074)], 36), paint, T(x, ys + 0.160, base_z))
    box(P, x - 0.150, x + 0.150, ys - 0.160, ys + 0.255, base_z, base_z + 0.018, paint)
    for sx in (-1, 1):
        for y in (ys - 0.130, ys + 0.225):
            nut(P, (x + sx * 0.120, y, base_z + 0.018), af=0.018, h=0.011)
    yb = 0.385
    belt(P, (x, AXZ), 0.110, (x, zt), 0.070, yb, w=0.036)
    belt_guard(P, (x, AXZ), 0.112, (x, zt), 0.072, 0.350, 0.418)
    bearing_stand(P, x, 0.312, AXZ, 0.0, 0.085, 0.050, 0.050, "paint_green2")
    box(P, x - 0.030, x + 0.030, 0.410, 0.418, 0, 0.366, "paint_yellow_guard")
    P.put(bm_box(0.060, 0.090, 0.016, M=T(x, 0.330, zt + 0.092)), "paint_yellow_guard")
    P.put(bm_box(0.060, 0.090, 0.010, M=T(x, 0.265, zt + 0.087)), "paint_yellow_guard")


def pillar_moving(ob, x, ys, zt, tool):
    def dp(F):
        pulley(F, 0.110, 0.042, 0.385, bore=0.05)
    drive(ob, x, 0.270, dp)
    F = Part("FeSpin_x1.5714_TopShaft")
    F.put(bm_lathe([(0, ys + 0.150), (0.020, ys + 0.150), (0.020, 0.420), (0, 0.420)], 28), "steel", AX("Y"))
    pulley(F, 0.070, 0.042, 0.385, bore=0.019)
    hex_nut(F, "bolt", T(0, 0.418, 0) @ AX("Y"), af=0.030, h=0.012)
    F.build(origin=(x, 0, zt), parent=ob)
    S_ = Part("FeSpin_x3.1429_Spindle")
    S_.put(bm_lathe([(0, -0.350), (0.026, -0.350), (0.028, -0.346), (0.028, -0.240), (0, -0.240)], 28), "steel")
    tool(S_)
    spin(None, S_, (x, ys, zt), UPRIGHT, ob, 0.001)


def build_assembler():
    """Montadora de Armas e Ferramentas: gunsmith's bench. Pillar drill driven by belt from the socket shaft, vise, tool
    wall, a rifle in its cradle, an axe being hafted, parts bins and drawers."""
    materials()
    P = Part("feM_Assembler_Base")
    z = 0.860
    bench(P, -0.980, 0.980, -0.440, 0.280, z)
    pegboard(P, -0.950, 0.230, 0.245, 1.000, 1.760, foot=z)
    box(P, -0.950, 0.230, 0.130, 0.246, 1.735, 1.750, "frame")
    hang(P, -0.890, 0.245, 1.690, "hhwwwSSS", 0.072)
    hang(P, -0.270, 0.245, 1.690, "ddDDpp", 0.062)
    hang(P, -0.905, 0.245, 1.330, "wwdD", 0.060)
    M = wall(0.120, 0.245, 1.330)
    hook(P, M)
    handsaw(P, M @ T(-0.035, 0, 0.006))
    for x in (-0.560, -0.180):                                                        # shelf over the bench: bins
        flat(P, (x, 0.246, 1.050), (x, 0.130, 1.118), 0.022, 0.005, (1, 0, 0), "frame")
    wood(P, bm_box(0.640, 0.150, 0.018), T(-0.360, 0.172, 1.127), axis="X")
    bins(P, -0.670, 0.102, 1.1362, 5, w=0.122, d=0.140, h=0.080)
    vise(P, -0.780, -0.270, z)
    # rifle in the cradle
    RM = T(-0.260, -0.140, z + 0.160) @ R(-6, "Z")
    rifle(P, RM)
    for q, h in ((-0.215, 0.090), (0.215, 0.136)):
        wood(P, bm_prism([(-0.055, 0), (0.055, 0), (0.055, h + 0.020), (0.020, h + 0.020), (0.020, h - 0.004), (-0.020, h - 0.004), (-0.020, h + 0.020), (-0.055, h + 0.020)], -0.012, 0.012,
                         M=YZ(0)), RM @ T(q, 0, -0.160))
    wood(P, bm_box(0.460, 0.050, 0.016), RM @ T(0, 0, -0.152), axis="X")
    # axe: head on a new handle, held by a clamp block
    AM = T(0.060, -0.340, z + 0.0158) @ R(8, "Z")
    wood(P, bm_box(0.460, 0.032, 0.022), AM, axis="X")
    P.put(bm_prism([(-0.030, -0.034), (0.030, -0.034), (0.024, 0.050), (0.050, 0.115), (-0.050, 0.115), (-0.024, 0.050)], -0.016, 0.016, M=T(-0.200, 0, 0)), "steeldark", AM)
    # drill press
    x, ys, zt = 0.500, 0.050, 1.700
    paint = "paint_green2"
    pillar_machine(P, None, x, ys, zt, paint, z)
    P.put(ring(0.066, 0.042, 0.070, 32), paint, T(x, ys + 0.160, 1.055))
    P.put(bm_box(0.080, 0.130, 0.040, M=T(x, ys + 0.070, 1.055)), paint)
    P.put(bm_lathe([(0, 0), (0.135, 0), (0.140, 0.004), (0.140, 0.026), (0.135, 0.030), (0, 0.030)], 44), "steel", T(x, ys, 1.055))
    for k in range(4):
        P.put(bm_box(0.090, 0.012, 0.0014, M=T(x, ys, 1.0850) @ R(45 + 90 * k, "Z") @ T(0.075, 0, 0)), "soot")
    box(P, x - 0.075, x + 0.075, ys - 0.045, ys + 0.045, 1.085, 1.110, "paint_blue")      # drill vise with a receiver in it
    for s in (-1, 1):
        box(P, x - 0.075, x + 0.075, *sorted((ys + s * 0.022, ys + s * 0.042)), 1.109, 1.140, "paint_blue")
    box(P, x - 0.090, x + 0.090, ys - 0.022, ys + 0.022, 1.110, 1.150, "steeldark")
    rod(P, (x, ys - 0.040, 1.122), (x, ys - 0.120, 1.122), 0.007, "steel")
    rod(P, (x - 0.040, ys - 0.115, 1.122), (x + 0.040, ys - 0.115, 1.122), 0.004, "steel")
    for k in range(3):                                                                # feed handles
        a = radians(90 + 120 * k)
        p = Vector((x - 0.095, ys, zt - 0.190))
        q = p + Vector((-0.030, 0.150 * cos(a), 0.150 * sin(a)))
        rod(P, p, q, 0.006, "steel", 12)
        ball(P, q, 0.014, "markblack", 14)
    P.put(bm_cyl(0.024, 0.050, 20, M=T(x - 0.075, ys, zt - 0.190) @ AX("X")), "steel")
    nameplate(P, T(x, ys - 0.0445, zt - 0.232) @ R(180, "Z"), 0.050, 0.030)
    # under the bench
    drawers(P, -0.900, -0.460, -0.400, 0.220, 0.2005, 0.735, 4)
    box(P, -0.900, -0.460, -0.300, 0.200, 0.733, 0.818, "frame")
    crate(P, -0.380, 0.020, -0.360, 0.120, 0.202, 0.230)
    for k in range(4):                                                                # barrels and handles waiting
        P.put(bm_cyl(0.014, 0.460, 16, M=T(-0.320 + 0.050 * k, -0.120, 0.250) @ R(4 * k - 6, "Z") @ AX("Y")), "steeldark")
        wood(P, bm_lathe([(0, -0.22), (0.014, -0.22), (0.011, 0), (0.016, 0.22), (0, 0.22)], 14), T(-0.110 + 0.034 * k, -0.120, 0.245) @ R(5 - 3 * k, "Z") @ AX("Y"))
    can(P, 0.150, -0.250, 0.201, 0.050, 0.140, "paint_blue")
    can(P, 0.265, -0.180, 0.201, 0.042, 0.120, "paint_red")
    lamp(P, (0.215, 0.040, z), (0.140, 0.100, 1.180), (0.020, -0.050, 1.330), (-0.35, -0.2, -1))
    ob = finish(P)

    def chuck(S_):
        S_.put(bm_lathe([(0, -0.440), (0.016, -0.440), (0.030, -0.410), (0.030, -0.370), (0.024, -0.352), (0, -0.345)], 28), "steeldark")
        for k in range(3):
            S_.put(bm_cyl(0.004, 0.012, 8, M=R(120 * k, "Z") @ T(0.029, 0, -0.385) @ AX("X")), "soot")
        S_.put(bm_lathe([(0, -0.540), (0.007, -0.532), (0.007, -0.440), (0, -0.440)], 12), "steel")
        if hi():
            for s in (0, 180):
                S_.put(bm_box(0.004, 0.016, 0.080, M=R(s, "Z") @ T(0.0, 0, -0.486) @ R(24, "X")), "steel")
    pillar_moving(ob, x, ys, zt, chuck)
    return ob


# =============================================================================================== mod bench
def build_modbench():
    """Bancada de Mods: steel bench with a vertical milling machine (belt from the socket shaft) cutting a rail into a
    receiver, a scoped rifle on its rest, a fitted tray of attachments, magnifier lamp, blueprint and stock shelf."""
    materials()
    P = Part("feM_ModBench_Base")
    z = 0.860
    bench(P, -0.980, 0.980, -0.440, 0.280, z, top="steeldark")
    # rubber mat, rifle on two rests
    box(P, -0.900, 0.080, -0.420, -0.110, z - 0.001, z + 0.006, "rubber")
    RM = T(-0.420, -0.200, z + 0.170) @ R(4, "Z")
    rifle(P, RM, scope=True)
    for q, h in ((-0.215, 0.100), (0.210, 0.146)):
        P.put(bm_box(0.060, 0.110, 0.012, M=T(q, 0, -0.158)), "steeldark", RM)
        for s in (-1, 1):
            flat(P, RM @ Vector((q, s * 0.045, -0.155)), RM @ Vector((q, s * 0.020, -0.170 + h)), 0.024, 0.006, RM.to_3x3() @ Vector((0, 1, 0.3 * s)), "steel")
        P.put(bm_box(0.032, 0.052, 0.012, M=T(q, 0, -0.170 + h)), "rubber", RM)
    # attachment tray with cut-outs
    tx0, tx1, ty0, ty1 = -0.900, -0.240, -0.075, 0.105
    box(P, tx0, tx1, ty0, ty1, z, z + 0.030, "paint_green2")
    box(P, tx0 + 0.012, tx1 - 0.012, ty0 + 0.012, ty1 - 0.012, z + 0.028, z + 0.032, "rubber")
    Mz = T(0, 0, z + 0.042)
    P.put(bm_lathe([(0, -0.085), (0.016, -0.085), (0.016, -0.050), (0.010, -0.044), (0.010, 0.040), (0.018, 0.055), (0.018, 0.085), (0, 0.085)], 22), "markblack", Mz @ T(-0.790, 0.055, 0.006) @ AX("X"))
    P.put(bm_lathe([(0, -0.080), (0.017, -0.080), (0.019, -0.076), (0.019, 0.076), (0.017, 0.080), (0, 0.080)], 22), "steeldark", Mz @ T(-0.590, 0.060, 0.008) @ AX("X"))
    P.put(bm_lathe([(0, -0.030), (0.013, -0.030), (0.016, 0.010), (0.019, 0.030), (0, 0.030)], 20), "steel", Mz @ T(-0.440, 0.060, 0.008) @ AX("X"))
    for k in range(3):
        P.put(bm_box(0.026, 0.075, 0.020, M=T(-0.850 + 0.050 * k, -0.018, 0)), "steeldark", Mz)
        P.put(bm_box(0.020, 0.012, 0.008, M=T(-0.850 + 0.050 * k, 0.024, 0.002)), "brass", Mz)
    P.put(bm_prism(hull([(-0.030, 0, 0.012), (0.030, 0.006, 0.014)]), -0.010, 0.012), "rubber", Mz @ T(-0.640, -0.010, 0))
    P.put(bm_prism(hull([(-0.030, 0, 0.012), (0.034, -0.004, 0.012)]), -0.010, 0.012), "leather", Mz @ T(-0.530, -0.012, 0))
    for k in range(5):
        P.put(bm_box(0.100, 0.0016, 0.004, M=T(-0.370, -0.036 + 0.018 * k, -0.007)), "steel", Mz)
    # wall: blueprint and a shelf of boxed kits
    for x in (-0.950, 0.215):
        box(P, x - 0.014, x + 0.014, 0.236, 0.262, z, 1.800, "frame")
    for zz in (1.030, 1.440, 1.776):
        box(P, -0.964, 0.229, 0.232, 0.246, zz, zz + 0.024, "frame")
    box(P, -0.940, 0.205, 0.244, 0.250, 1.040, 1.460, "paint_grey2")
    box(P, -0.860, -0.300, 0.2405, 0.2445, 1.075, 1.420, "clothblue")
    for a, b in (((-0.800, 1.260), (-0.380, 1.260)), ((-0.800, 1.225), (-0.560, 1.225)), ((-0.560, 1.225), (-0.560, 1.150)), ((-0.800, 1.260), (-0.800, 1.180)), ((-0.380, 1.285), (-0.380, 1.235)),
                 ((-0.840, 1.110), (-0.320, 1.110)), ((-0.840, 1.395), (-0.600, 1.395)), ((-0.450, 1.350), (-0.330, 1.350)), ((-0.450, 1.310), (-0.330, 1.310))):
        rod(P, (a[0], 0.2405, a[1]), (b[0], 0.2405, b[1]), 0.0022, "paper", 6)
    P.put(ring(0.040, 0.036, 0.003, 32), "paper", T(-0.680, 0.2405, 1.335) @ AX("Y"))
    hang(P, -0.240, 0.244, 1.400, "ddDDSSp", 0.058)
    wood(P, bm_box(1.180, 0.190, 0.022), T(-0.368, 0.140, 1.474), axis="X")
    for x in (-0.900, 0.160):
        flat(P, (x, 0.240, 1.340), (x, 0.060, 1.462), 0.022, 0.006, (1, 0, 0), "frame")
    for k, (w, h, m) in enumerate(((0.200, 0.120, "paint_green2"), (0.150, 0.090, "paper"), (0.180, 0.150, "paint_grey2"), (0.130, 0.080, "paper"))):
        x = (-0.830, -0.620, -0.420, -0.240)[k]
        box(P, x - w / 2, x + w / 2, 0.070, 0.220, 1.4852, 1.485 + h, m)
        box(P, x - w / 2 - 0.004, x + w / 2 + 0.004, 0.066, 0.224, 1.485 + h * 0.72, 1.485 + h + 0.004, m)
        box(P, x - 0.020, x + 0.020, 0.062, 0.068, 1.485 + h * 0.64, 1.485 + h * 0.86, "steel")
    HM = T(0.030, 0.140, 1.485)                                                         # helmet with a head lamp
    P.put(bm_lathe([(0.108, 0), (0.114, 0.002), (0.108, 0.060), (0.080, 0.112), (0.040, 0.134), (0, 0.140), (0, 0.130), (0.076, 0.106), (0.100, 0.060)], 40), "paint_green2", HM)
    P.put(bm_lathe([(0, 0), (0.024, 0), (0.026, 0.026), (0.022, 0.030), (0, 0.028)], 22), "steeldark", HM @ T(0, -0.094, 0.066) @ AX("-Y"))
    P.put(bm_cyl(0.019, 0.003, 20, M=HM @ T(0, -0.1235, 0.066) @ AX("Y")), "dialface")
    # milling machine
    x, ys, zt = 0.500, 0.030, 1.640
    paint = "paint_blue"
    pillar_machine(P, None, x, ys, zt, paint, z)
    box(P, x - 0.070, x + 0.070, ys - 0.080, ys + 0.120, z + 0.017, z + 0.085, paint)       # knee, saddle, table
    box(P, x - 0.090, x + 0.090, ys - 0.100, ys + 0.085, z + 0.085, z + 0.108, "steel")
    box(P, x - 0.260, x + 0.260, ys - 0.070, ys + 0.070, z + 0.108, z + 0.140, "steel")
    for y in (-0.040, 0.0, 0.040):
        box(P, x - 0.2605, x + 0.2605, ys + y - 0.006, ys + y + 0.006, z + 0.128, z + 0.1412, "soot")
    handwheel(P, T(x - 0.290, ys, z + 0.122) @ AX("-X"), 0.045, "steeldark")
    rod(P, (x - 0.255, ys, z + 0.122), (x - 0.292, ys, z + 0.122), 0.009, "steel")
    handwheel(P, T(x, ys - 0.140, z + 0.050) @ AX("-Y"), 0.045, "steeldark")
    rod(P, (x, ys - 0.075, z + 0.050), (x, ys - 0.142, z + 0.050), 0.009, "steel")
    box(P, x - 0.130, x + 0.130, ys - 0.018, ys + 0.018, z + 0.140, z + 0.196, "steeldark")   # receiver and its clamps
    for k in range(9):
        box(P, x - 0.110 + 0.016 * k, x - 0.102 + 0.016 * k, ys - 0.0125, ys + 0.0125, z + 0.195, z + 0.202, "steel")
    for s in (-1, 1):
        flat(P, (x + s * 0.112, ys, z + 0.203), (x + s * 0.200, ys, z + 0.203), 0.026, 0.010, (0, 0, 1), "iron")
        rod(P, (x + s * 0.155, ys, z + 0.138), (x + s * 0.155, ys, z + 0.226), 0.006, "steel")
        nut(P, (x + s * 0.155, ys, z + 0.208), af=0.018, h=0.010)
        box(P, x + s * 0.193 - 0.010, x + s * 0.193 + 0.010, ys - 0.012, ys + 0.012, z + 0.140, z + 0.199, "iron")
    for k in range(18):                                                                # chips
        a = 2.4 * k
        P.put(bm_box(0.012, 0.004, 0.003, M=T(x + 0.080 * cos(a) * (0.5 + 0.05 * k), ys - 0.045 + 0.018 * sin(a), z + 0.1422) @ R(50 * k, "Z")), "steel")
    tube(P, [(x + 0.110, ys + 0.150, 1.300), (x + 0.110, ys + 0.020, 1.300), (x + 0.045, ys - 0.012, 1.150)], 0.007, "copper", bend=0.030, segs=10, weld=False)
    box(P, x + 0.040, x + 0.120, ys + 0.140, ys + 0.164, 1.290, 1.312, "steeldark")
    can(P, 0.820, 0.150, z, 0.050, 0.150, "paint_red")
    nameplate(P, T(x, ys - 0.0445, zt - 0.232) @ R(180, "Z"), 0.050, 0.030)
    drawers(P, -0.900, -0.460, -0.400, 0.220, 0.2005, 0.800, 5, "paint_red")
    drawers(P, 0.300, 0.720, -0.400, 0.180, 0.2005, 0.800, 3, "paint_grey2")
    crate(P, -0.360, 0.180, -0.340, 0.100, 0.202, 0.180)
    for k in range(3):
        P.put(bm_box(0.420, 0.110, 0.050, M=T(-0.090, -0.255 + 0.130 * k, 0.2405)), ("steeldark", "paint_green2", "steel")[k])
    # magnifier lamp
    base, el, hd = Vector((-0.050, 0.120, z)), Vector((0.030, 0.050, 1.230)), Vector((-0.110, -0.170, 1.290))
    P.put(bm_lathe([(0, 0), (0.050, 0), (0.050, 0.012), (0.016, 0.022), (0.014, 0.050), (0, 0.050)], 28), "steeldark", T(*base))
    for p, q in ((base + Vector((0, 0, 0.045)), el), (el, hd + Vector((0.050, 0.055, 0.0)))):
        rod(P, p, q, 0.007, "steel", 12)
    ball(P, el, 0.016, "steeldark", 16)
    Mm = T(*hd) @ look((0.10, 0.30, 1))
    P.put(ring(0.080, 0.060, 0.026, 40), "enamel", Mm)
    P.put(bm_cyl(0.061, 0.008, 36, M=Mm), "ware")
    ob = finish(P)

    def mill(S_):
        S_.put(bm_lathe([(0, -0.400), (0.019, -0.400), (0.026, -0.386), (0.026, -0.352), (0, -0.346)], 28), "steeldark")
        S_.put(bm_cyl(0.0085, 0.182, 14, M=T(0, 0, -0.4870)), "steel")
        for k in range(4):
            S_.put(bm_box(0.005, 0.0205, 0.046, M=R(90 * k, "Z") @ T(0, 0, -0.553) @ R(12, "X")), "steel")
    pillar_moving(ob, x, ys, zt, mill)
    return ob


# =============================================================================================== metal shop
def build_metalshop():
    """Serralheria: press brake with two eccentrics (bevel box on the socket shaft, belt to the spoked wheel, cross shaft,
    straps, blade in gibs over a V die), anvil on its stump, sheet rack and a finished hatch."""
    materials()
    P = Part("feM_MetalShop_Base")
    paint, zc = "paint_oxide", 1.550
    xa, xb = -0.215, 0.745                                                            # side frames (centre)
    prof = [(-0.150, 0.026), (0.150, 0.026), (0.175, 0.300), (0.150, 1.300), (0.150, 1.640), (0.110, 1.700), (-0.110, 1.700), (-0.150, 1.640), (-0.150, 1.300), (-0.150, 0.760)]
    for x in (xa, xb):
        plate_yz(P, prof, x - 0.022, x + 0.022, paint)
        box(P, x - 0.060, x + 0.060, -0.300, 0.300, 0, 0.026, paint)
        for y in (-0.255, 0.255):
            nut(P, (x, y, 0.026), af=0.026, h=0.016)
        for s in (-1, 1):
            plate_yz(P, [(s * 0.150, 0.026), (s * 0.280, 0.026), (s * 0.155, 0.240)], x - 0.010, x + 0.010, paint)
        G = alongX(P, 1, x, 0, 0)
        for s in (-1, 1):
            bearing_cap(G, s * 0.022, s, zc=zc, r=0.040, ro=0.080, t=0.024, mat=paint)
    for y, z in ((0.110, 0.250), (0.110, 1.120), (0.122, 1.370)):                         # ties between the frames
        P.put(bm_cyl(0.020, xb - xa + 0.080, 20, M=T((xa + xb) / 2, y, z) @ AX("X")), "steel")
        for x, d in ((xa - 0.022, "-X"), (xb + 0.022, "X")):
            nut(P, (x, y, z), d, af=0.048, h=0.022)
    # lower beam and die, sheet, work supports, back gauge
    box(P, xa + 0.020, xb - 0.020, -0.045, 0.045, 0.180, 0.800, paint)
    for k in range(5):
        x = xa + 0.140 + 0.170 * k
        box(P, x - 0.008, x + 0.008, -0.062, 0.062, 0.200, 0.780, paint)
    box(P, xa + 0.020, xb - 0.020, -0.075, 0.075, 0.780, 0.802, paint)
    for s in (-1, 1):
        P.put(bm_prism([(s * 0.034, 0.800), (s * 0.034, 0.860), (s * 0.018, 0.860), (0, 0.836), (0, 0.800)], xa + 0.050, xb - 0.050, M=YZ(0)), "steel")
        for k in range(6):
            nut(P, (xa + 0.120 + 0.144 * k, s * 0.034, 0.818), "Y" if s > 0 else "-Y", af=0.013, h=0.007)
    box(P, 0.020, 0.520, -0.330, 0.115, 0.8600, 0.8640, "steeldark")
    for x in (0.080, 0.460):
        flat(P, (x, -0.060, 0.700), (x, -0.300, 0.832), 0.030, 0.010, (1, 0, 0), "frame")
        box(P, x - 0.014, x + 0.014, -0.340, -0.060, 0.832, 0.8595, "frame")
        rod(P, (x, 0.060, 0.790), (x, 0.200, 0.845), 0.008, "steel")
    box(P, 0.000, 0.540, 0.116, 0.130, 0.800, 0.900, "steel")
    for x in (0.080, 0.460):
        rod(P, (x, 0.040, 0.815), (x, 0.190, 0.815), 0.008, "steel")
    # gibs
    for x, s in ((xa + 0.022, 1), (xb - 0.022, -1)):
        for q in (-1, 1):
            box(P, *sorted((x, x + s * 0.060)), *sorted((q * 0.0235, q * 0.050)), 0.930, 1.330, "steel")
            for z in (0.97, 1.13, 1.29):
                nut(P, (x + s * 0.030, q * 0.050, z), "Y" if q > 0 else "-Y", af=0.014, h=0.008)
    hazard_edge(P, xa + 0.05, xb - 0.05, -0.0775, 0.791, 0.020)
    nameplate(P, T(0.265, -0.0455, 0.560) @ R(180, "Z"), 0.13, 0.060)
    # foot bar
    rod(P, (xa + 0.02, -0.300, 0.110), (xb - 0.02, -0.300, 0.110), 0.012, "steel", 16)
    for x in (xa, xb):
        flat(P, (x, -0.300, 0.110), (x, 0.010, 0.140), 0.026, 0.052, (1, 0, 0), "steeldark")
    # drive: bevel box, cross shaft bearing, belt in its guard
    bevel_box(P, 0.500, 0.300, AXZ, 0.090, "paint_green2")
    P.put(bm_frustum(0.110, 0.090, 0.080, 0.075, 0.0, 0.412, cx=0.500, cy=0.300), "paint_green2")
    box(P, 0.380, 0.620, 0.200, 0.400, 0, 0.020, "paint_green2")
    for x in (0.400, 0.600):
        for y in (0.220, 0.380):
            nut(P, (x, y, 0.020))
    xbelt, yk = 0.905, 0.300
    BX = alongX(P, 1, xbelt, 0, 0)                                                      # local (x, y, z) = world (-y, x, z)
    belt(BX, (-yk, AXZ), 0.090, (0.0, zc), 0.220, 0.0, w=0.040)
    bearing_stand(alongX(P, 1, 0, yk, 0), 0, 0.810, AXZ, 0, 0.080, 0.050, 0.050, "paint_green2")
    belt_guard(BX, (-yk, AXZ), 0.092, (0.0, zc), 0.222, -0.050, 0.050)
    box(P, 0.850, 0.856, yk - 0.020, yk + 0.020, 0, 0.386, "paint_yellow_guard")
    for z in (1.330, 1.640):
        box(P, xb + 0.020, 0.862, -0.180, -0.150, z - 0.012, z + 0.012, "paint_yellow_guard")
        box(P, xb - 0.020, xb + 0.022, -0.180, -0.145, z - 0.012, z + 0.012, "paint_yellow_guard")
    # anvil on its stump
    ax, ay = -0.690, -0.170
    wood(P, bm_lathe([(0, 0), (0.165, 0), (0.160, 0.030), (0.150, 0.440), (0.146, 0.450), (0, 0.450)], 28), T(ax, ay, 0))
    for z in (0.100, 0.370):
        P.put(ring(0.166 - 0.026 * z, 0.140, 0.030, 40), "steeldark", T(ax, ay, z))
    P.put(bm_frustum(0.110, 0.080, 0.060, 0.045, 0.449, 0.510, cx=ax, cy=ay), "iron")
    P.put(bm_frustum(0.055, 0.042, 0.110, 0.052, 0.509, 0.570, cx=ax, cy=ay), "iron")
    box(P, ax - 0.130, ax + 0.150, ay - 0.052, ay + 0.052, 0.569, 0.640, "iron")
    box(P, ax - 0.129, ax + 0.149, ay - 0.050, ay + 0.050, 0.638, 0.6415, "steel")
    P.put(bm_cyl(0.044, 0.150, 24, r2=0.008, M=T(ax - 0.200, ay, 0.606) @ AX("-X")), "steel")
    box(P, ax + 0.110, ax + 0.124, ay - 0.007, ay + 0.007, 0.640, 0.6422, "soot")
    HM = T(ax + 0.010, ay - 0.005, 0.6362) @ R(60, "Z")
    hammer(P, HM @ T(0, 0.080, 0), 0.300)
    for k in range(3):                                                                # tongs and a rack ring on the stump
        q = T(ax, ay, 0.385) @ R(-125 + 35 * k, "Z")
        P.put(bm_cyl(0.005, 0.040, 8, M=q @ T(0.170, 0, 0) @ AX("X")), "steel")
        rod(P, q @ Vector((0.184, -0.012, 0.030)), q @ Vector((0.190, 0.016, -0.270)), 0.005, "steeldark", 8)
        rod(P, q @ Vector((0.184, 0.012, 0.030)), q @ Vector((0.190, -0.016, -0.270)), 0.005, "steeldark", 8)
    # rack with sheets, angle and the hatch
    for x in (-0.960, -0.330):
        box(P, x - 0.018, x + 0.018, 0.120, 0.460, 0, 0.026, "frame")
        for y in (0.170, 0.440):
            box(P, x - 0.016, x + 0.016, y - 0.014, y + 0.014, 0.025, 1.250 if y > 0.3 else 0.330, "frame")
    for z in (0.080, 0.620, 1.220):
        box(P, -0.976, -0.314, 0.426, 0.454, z, z + 0.028, "frame")
    box(P, -0.976, -0.314, 0.156, 0.184, 0.300, 0.328, "frame")
    box(P, -0.976, -0.314, 0.270, 0.424, 0.012, 0.0265, "frame")
    for k in range(4):
        y = 0.4225 - 0.0062 * k
        P.put(bm_box(0.560 - 0.030 * k, 0.006, 1.080 - 0.170 * k, M=T(-0.645 + 0.012 * k, y, 0.026 + (1.080 - 0.170 * k) / 2)), ("steeldark", "cladding", "steel", "cladding")[k])
    hx, hy, hz = -0.640, 0.225, 0.320
    F = Sub(P, T(hx, hy, hz) @ R(82, "X"))
    F.put(bm_lathe([(0, 0), (0.262, 0), (0.262, 0.018), (0.250, 0.030), (0.205, 0.030), (0.195, 0.022), (0, 0.022)], 52), "paint_grey2")
    bolts_ring(F, T(0, 0, 0.030), 0.228, 12, 0.018)
    F.put(bm_lathe([(0, 0.020), (0.040, 0.020), (0.036, 0.050), (0, 0.052)], 24), "iron")
    F.put(bm_cyl(0.012, 0.060, 14, M=T(0, 0, 0.070)), "steel")
    handwheel(F, T(0, 0, 0.088), 0.110, "paint_red")
    ob = finish(P)
    # cross shaft: eccentrics, spoked wheel
    xs, e, rd, a = (0.010, 0.520), 0.050, 0.080, -55
    F = Part("FeSpin_x0.4091_CrankShaft")
    F.put(bm_lathe([(0, xa - 0.075), (0.036, xa - 0.075), (0.040, xa - 0.071), (0.040, 0.950), (0.036, 0.954), (0, 0.954)], 36), "steel", AX("X"))
    dy, dz = e * cos(radians(a)), e * sin(radians(a))
    for x in xs:
        F.put(bm_cyl(rd, 0.036, 48, M=T(x, dy, dz) @ AX("X")), "steel")
        for s in (-1, 1):
            F.put(bm_cyl(rd + 0.010, 0.006, 48, M=T(x + s * 0.0215, dy, dz) @ AX("X")), "steeldark")
    G = Sub(F, R(-90, "Z"))
    pulley(G, 0.220, 0.046, xbelt, spokes=6, hub=0.070, mat="iron")
    hex_nut(G, "bolt", T(0, 0.952, 0) @ AX("Y"), af=0.050, h=0.018)
    spin(None, F, (0, 0, zc), ALONG_X, ob)
    L = 0.300
    pz = zc + dz
    cz = pz - sqrt(L * L - dy * dy)

    def ram(H):
        x0, x1 = xa + 0.026 - xs[0], xb - 0.026 - xs[0]
        H.put(bm_box(x1 - x0, 0.044, 0.235, M=T((x0 + x1) / 2, 0, -0.1700)), paint)
        for k in range(4):
            H.put(bm_box(0.120, 0.050, 0.012, M=T(x0 + 0.210 + 0.180 * k, 0, -0.100)), paint)
        H.put(bm_prism([(-0.013, 0.012), (0.013, 0.012), (0.013, -0.020), (0.0015, -0.040), (-0.0015, -0.040), (-0.013, -0.020)], x0 + 0.045, x1 - 0.045, M=T(0, 0, -0.2850) @ YZ(0)), "steel")
        for q in (0.0, xs[1] - xs[0]):
            for s in (-1, 1):
                H.put(bm_prism(hull([(0, 0, 0.026), (0, -0.075, 0.030)]), *sorted((q + s * 0.018, q + s * 0.032)), M=YZ(0)), "iron")
        H.put(bm_cyl(0.0135, 0.074, 18, M=AX("X")), "steel")
        H.put(bm_box(0.700, 0.004, 0.030, M=T((x0 + x1) / 2, -0.0235, -0.262)), "hazard")
    eccentric(ob, 1, None, xs[0], rd, (xs[0], dy, pz), (xs[0], 0, cz), ram, wide=0.032)
    eccentric(ob, 2, None, xs[1], rd, (xs[1], dy, pz), (xs[1], 0, cz), lambda H: H.put(bm_cyl(0.0135, 0.074, 18, M=AX("X")), "steel"), wide=0.032)
    F = Part("FeSpin_CrossShaft")
    F.put(bm_lathe([(0, 0.560), (0.038, 0.560), (0.040, 0.564), (0.040, 0.944), (0.036, 0.948), (0, 0.948)], 32), "steel", AX("X"))
    pulley(Sub(F, R(-90, "Z")), 0.090, 0.046, xbelt, bore=0.036)
    spin(None, F, (0, yk, AXZ), ALONG_X, ob)
    drive(ob, 0.5, 0.350)
    return ob


# =============================================================================================== sawmill
def build_sawmill():
    """Serraria: rip saw bench. Step-up gear case on the socket shaft, the blade on its output end; a log on the carriage
    beside it, riving knife and hood, cut boards, sawdust."""
    materials()
    P = Part("feM_Sawmill_Base")
    zt, yb, c, r = 0.640, -0.060, AXZ, 0.400
    for sx in (-1, 1):
        for y in (-0.440, 0.360):
            wood(P, bm_box(0.075, 0.075, 0.560), T(sx * 0.445, y, 0.280 + 0.012))
            P.put(bm_box(0.095, 0.095, 0.014, M=T(sx * 0.445, y, 0.007)), "frame")
        wood(P, bm_box(0.055, 0.740, 0.075), T(sx * 0.445, -0.040, 0.160), axis="Y")
        wood(P, bm_box(0.060, 0.890, 0.085), T(sx * 0.445, -0.030, 0.565), axis="Y")
        box(P, sx * 0.445 - 0.028, sx * 0.445 + 0.028, -0.188, 0.073, 0.606, 0.6285, "frame")
        for y in (-0.440, 0.360):
            nut(P, (sx * 0.4825, y, 0.555), "X" if sx > 0 else "-X", af=0.020, h=0.011)
    for y in (-0.440, 0.360):
        wood(P, bm_box(0.830, 0.055, 0.085), T(0, y, 0.565), axis="X")
    # table: planks at the sides, steel plates along the cut
    for y0, y1 in ((-0.470, -0.330), (-0.327, -0.190), (0.075, 0.225), (0.228, 0.385)):
        wood(P, bm_box(0.970, y1 - y0, 0.032), T(0, (y0 + y1) / 2, zt - 0.0165), axis="X")
    for y0, y1 in ((-0.188, yb - 0.010), (yb + 0.010, 0.073)):
        box(P, -0.485, 0.485, y0, y1, zt - 0.012, zt + 0.001, "steel")
        for x in (-0.445, 0.445):
            P.put(bm_cyl(0.008, 0.003, 12, M=T(x, (y0 + y1) / 2, zt + 0.0015)), "bolt")
    for x in (-0.455, 0.455):
        box(P, x - 0.028, x + 0.028, yb - 0.012, yb + 0.012, zt - 0.012, zt + 0.0008, "steel")
    # carriage: rails, two bolsters with rollers, dogs in the log
    for y in (-0.400, -0.215):
        box(P, -0.480, 0.480, y - 0.008, y + 0.008, zt - 0.002, zt + 0.012, "steeldark")
    ly, lz, lr = -0.150, zt + 0.136, 0.098
    for x in (-0.390, -0.050):
        box(P, x - 0.035, x + 0.035, -0.430, -0.100, zt + 0.024, zt + 0.046, "paint_green2")
        for y in (-0.400, -0.215):
            P.put(bm_cyl(0.018, 0.020, 18, M=T(x, y, zt + 0.0290) @ AX("Y")), "steeldark")
        box(P, x - 0.022, x + 0.022, -0.430, -0.395, zt + 0.045, zt + 0.195, "paint_green2")
        P.put(bm_prism([(-0.396, zt + 0.165), (-0.396, zt + 0.185), (-0.232, zt + 0.178), (-0.226, zt + 0.150)], x - 0.009, x + 0.009, M=YZ(0)), "steel")
        P.put(bm_cyl(0.010, 0.070, 14, M=T(x, -0.413, zt + 0.215)), "steel")
        rod(P, (x - 0.045, -0.413, zt + 0.242), (x + 0.045, -0.413, zt + 0.242), 0.006, "steel")
    log = [(ly + lr * cos(radians(t)), lz + lr * sin(radians(t))) for t in range(-150, 211, 15)]
    ycut = yb - 0.012
    out = [(min(y, ycut), z) for y, z in log]
    keep = []
    for q in out:
        if not keep or (Vector(q) - Vector(keep[-1])).length > 1e-4:
            keep.append(q)
    if (Vector(keep[0]) - Vector(keep[-1])).length < 1e-4:
        keep.pop()
    xl, xr = -0.482, 0.060
    P.put(bm_prism(keep, xl, xr, M=YZ(0)), "bark")
    zs = [z for y, z in keep if abs(y - ycut) < 1e-4]
    wood(P, bm_box(xr - xl - 0.002, 0.003, (max(zs) - min(zs)) * 0.98), T((xl + xr) / 2, ycut + 0.0008, (max(zs) + min(zs)) / 2), axis="X")
    for s in (-1, 1):
        ends = [(ly + (y - ly) * 0.90, lz + (z - lz) * 0.90) for y, z in keep]
        xe = xr if s > 0 else xl
        wood(P, bm_prism(ends, *sorted((xe - s * 0.002, xe + s * 0.003)), M=YZ(0)), axis="X")
        for q in (0.35, 0.6):
            P.put(ring(lr * q + 0.002, lr * q - 0.001, 0.002, 36), "bark", T(xe + s * 0.0035, ly, lz) @ AX("X"))
    for k in range(3):
        P.put(bm_cyl(0.015, 0.024, 12, r2=0.011, M=T(-0.30 + 0.13 * k, ly - lr * 0.72 - 0.004, lz + lr * 0.62) @ R(48, "X")), "bark")
    # riving knife, hood on its arm, fence, boards
    P.put(bm_prism(arc(0, c, r + 0.014, 16, 37, 8) + arc(0, c, r + 0.052, 37, 16, 8), yb - 0.0015, yb + 0.0015, M=XZ(0)), "steel")
    box(P, 0.405, 0.455, yb - 0.014, yb + 0.014, zt - 0.040, zt - 0.010, "steeldark")
    Mh = T(0, yb, c) @ R(90, "X")
    P.put(bm_prism(arc(0, 0, r + 0.030, 40, 140, 14) + arc(0, 0, r - 0.075, 140, 40, 14), -0.015, -0.012), "paint_yellow_guard", Mh)
    band(P, Mh @ T(0, 0, -0.004), r + 0.027, 40, 140, 0.026, 0.004, "paint_yellow_guard", 24)
    box(P, -0.015, 0.015, yb + 0.010, 0.330, c + r + 0.026, c + r + 0.040, "paint_yellow_guard")
    box(P, -0.015, 0.015, 0.318, 0.332, zt - 0.010, c + r + 0.040, "paint_yellow_guard")
    box(P, -0.045, 0.045, 0.290, 0.360, zt - 0.002, zt + 0.010, "paint_yellow_guard")
    for q in (-1, 1):
        nut(P, (q * 0.032, 0.325, zt + 0.010), af=0.014, h=0.008)
    for k in range(4):
        for s in (-1, 1):
            if k == 3 and s < 0:
                continue
            wood(P, bm_box(0.400 - 0.012 * k, 0.130, 0.026), T(s * 0.255 + 0.006 * k, 0.170 + 0.005 * (k % 2), zt + 0.0135 + 0.0272 * k), axis="X")
    # gear case on a cross beam
    paint = "paint_green2"
    box(P, -0.110, 0.110, 0.085, 0.300, c - 0.120, c + 0.112, paint)
    box(P, -0.140, 0.140, 0.080, 0.305, c - 0.012, c + 0.002, paint)
    for sx in (-1, 1):
        for y in (0.110, 0.190, 0.275):
            nut(P, (sx * 0.127, y, c + 0.002), af=0.014, h=0.008)
    bearing_cap(P, 0.300, 1, zc=c, ro=0.095, mat=paint)
    bearing_cap(P, 0.085, -1, zc=c, r=0.030, ro=0.075, t=0.050, mat=paint)
    for x in (-0.090, 0.090):
        box(P, x - 0.025, x + 0.025, 0.070, 0.340, c - 0.165, c - 0.119, "frame")
    for y in (0.080, 0.325):
        box(P, -0.445, 0.445, y - 0.022, y + 0.022, c - 0.210, c - 0.164, "frame")
    for sx in (-1, 1):
        for y in (0.080, 0.325):
            box(P, sx * 0.445 - 0.024, sx * 0.445 + 0.024, y - 0.022, y + 0.022, 0.190, c - 0.165, "frame")
    P.put(bm_cyl(0.017, 0.008, 18, M=T(-0.112, 0.190, c - 0.040) @ AX("X")), "brass")
    nameplate(P, T(0.111, 0.190, c - 0.060) @ R(-90, "Z"), 0.11, 0.050)
    # sawdust under the blade, off-cuts
    P.put(bm_lathe([(0, 0.098), (0.030, 0.092), (0.080, 0.058), (0.140, 0.022), (0.200, 0.006), (0.230, 0), (0, 0)], 26), "sawdust", T(-0.060, -0.110, 0) @ S(1.35, 0.9, 1))
    P.put(bm_lathe([(0, 0.020), (0.050, 0.014), (0.090, 0), (0, 0)], 18), "sawdust", T(-0.330, yb + 0.058, zt + 0.0005) @ S(1.3, 0.55, 1))
    for k in range(3):
        wood(P, bm_box(0.200, 0.036, 0.022), T(0.260 + 0.02 * k, -0.330 + 0.045 * k, 0.012 + 0.020 * (k == 1)) @ R(20 * k - 15, "Z"), axis="X")
    ob = finish(P)
    F = Part("FeSpin_x6_Blade")
    out = B.ratchet_outline(36 if hi() else 30, r, 0.022)
    F.put(bm_ring_outline(out, 0.028, -0.0022, 0.0022), "steel", T(0, yb, 0) @ AX("-Y"))
    for k in range(6):                                                                # expansion slots and holes
        for s in (-1, 1):
            F.put(bm_box(0.004, 0.0006, 0.070, M=T(0, yb + s * 0.0023, 0) @ R(60 * k, "Y") @ T(0, 0, r - 0.065)), "soot")
            F.put(bm_cyl(0.009, 0.0006, 14, M=T(0, yb + s * 0.0023, 0) @ R(60 * k, "Y") @ T(0, 0, r - 0.104) @ AX("Y")), "soot")
            F.put(bm_cyl(0.024, 0.0006, 20, M=T(0, yb + s * 0.0023, 0) @ R(60 * k + 30, "Y") @ T(0, 0, r * 0.52) @ AX("Y")), "soot")
    F.put(bm_lathe([(0, yb - 0.032), (0.026, yb - 0.032), (0.028, yb - 0.030), (0.028, 0.100), (0, 0.100)], 28), "steel", AX("Y"))
    for a, b in ((yb - 0.014, yb - 0.002), (yb + 0.002, yb + 0.014)):
        F.put(bm_lathe([(0.027, a), (0.070, a), (0.070, b), (0.027, b)], 36), "steeldark", AX("Y"))
    hex_nut(F, "bolt", T(0, yb - 0.014, 0) @ AX("-Y"), af=0.050, h=0.022, washer=False)
    F.build(origin=(0, 0, c), parent=ob, bevel=0.0008)
    drive(ob, 0.0, 0.250)
    return ob


# =============================================================================================== mixer
def build_mixer():
    """Misturadora de Concreto: tilted drum on the output of a gear case that the socket shaft drives; cement bags, mortar
    trough, shovel and water can."""
    materials()
    P = Part("feM_Mixer_Base")
    paint = "paint_green2"
    O = Vector((0, 0.235, 0.440))
    tilt = 35.0
    for sx in (-1, 1):                                                                # sledge frame
        box(P, *sorted((sx * 0.330, sx * 0.390)), -0.455, 0.455, 0, 0.055, "frame")
        for y in (-0.420, 0.420):
            nut(P, (sx * 0.360, y, 0.055), af=0.022, h=0.013)
    for y in (0.060, 0.390):
        box(P, -0.335, 0.335, y - 0.030, y + 0.030, 0.004, 0.052, "frame")
    P.put(bm_frustum(0.170, 0.200, 0.120, 0.110, 0.050, 0.350, cy=0.225), paint)
    for sx in (-1, 1):
        for s in (-1, 1):
            flat(P, (sx * 0.330, 0.225 + s * 0.165, 0.050), (sx * 0.105, 0.225 + s * 0.060, 0.350), 0.040, 0.010, (0, 1, 0), "frame")
    plate_yz(P, [(0.120, 0.345), (0.345, 0.345), (0.345, 0.620), (0.262, 0.620), (0.120, 0.500)], -0.125, 0.125, paint)
    box(P, -0.150, 0.150, 0.112, 0.352, 0.476, 0.492, paint)
    for sx in (-1, 1):
        for y in (0.140, 0.232, 0.325):
            nut(P, (sx * 0.138, y, 0.492), af=0.014, h=0.008)
        box(P, *sorted((sx * 0.125, sx * 0.138)), 0.225, 0.239, 0.350, 0.610, paint)
    bearing_cap(P, 0.345, 1, zc=AXZ, ro=0.095, t=0.034, mat=paint)
    d = Vector((0, -cos(radians(tilt)), sin(radians(tilt))))
    M = T(*O) @ look(d)
    P.put(bm_lathe([(0.047, 0.040), (0.105, 0.040), (0.105, 0.150), (0.092, 0.160), (0.070, 0.166), (0.047, 0.166)], 36), paint, M)          # nose of the case round the trunnion
    bolts_ring(P, M @ T(0, 0, 0.158), 0.083, 6, 0.013, small=True)
    P.put(bm_lathe([(0, 0), (0.030, 0), (0.030, 0.012), (0.014, 0.020), (0, 0.020)], 6), "brass", T(-0.060, 0.300, 0.619))
    nameplate(P, T(0.1255, 0.300, 0.420) @ R(-90, "Z"), 0.080, 0.045)
    rod(P, (0.100, 0.310, 0.615), (0.215, 0.330, 0.830), 0.009, "steel", 14)              # clutch lever
    ball(P, (0.217, 0.330, 0.835), 0.021, "paint_red", 16)
    P.put(bm_cyl(0.022, 0.030, 18, M=T(0.100, 0.310, 0.622)), "steeldark")
    # trough with fresh concrete under the mouth
    x0, x1, y0, y1 = -0.270, 0.270, -0.480, -0.190
    box(P, x0, x1, y0, y1, 0.0005, 0.014, "cladding")
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        q = (b - a).normalized()
        n = Vector((-q.y, q.x, 0)) * 0.008
        P.put(loft([a + Vector((0, 0, 0.004)), b + Vector((0, 0, 0.004)), b + n + Vector((0, 0, 0.004)), a + n + Vector((0, 0, 0.004))],
                   [a + Vector((0, 0, 0.170)), b + Vector((0, 0, 0.170)), b + n + Vector((0, 0, 0.170)), a + n + Vector((0, 0, 0.170))]), "cladding")
        rod(P, a + n * 0.5 + Vector((0, 0, 0.170)), b + n * 0.5 + Vector((0, 0, 0.170)), 0.008, "steeldark")
    box(P, x0 + 0.004, x1 - 0.004, y0 + 0.004, y1 - 0.004, 0.012, 0.080, "concrete")
    P.put(bm_lathe([(0, 0.145), (0.040, 0.138), (0.090, 0.108), (0.140, 0.084), (0.150, 0.078), (0, 0.070)], 22), "concrete", T(0.0, -0.335, 0) @ S(1.45, 0.90, 1))
    # shovel standing in the trough against the frame
    a, b = Vector((0.090, -0.350, 0.105)), Vector((0.430, 0.000, 0.500))
    wood(P, bm_cyl(0.013, (b - a).length, 14), T(*((a + b) / 2)) @ look(b - a))
    q = T(*a) @ look(b - a)
    P.put(bm_prism([(-0.075, 0.040), (-0.070, -0.090), (0, -0.140), (0.070, -0.090), (0.075, 0.040), (0.020, 0.075), (-0.020, 0.075)], -0.003, 0.003, M=q @ R(90, "X") @ R(180, "Y")), "steel")
    P.put(bm_cyl(0.017, 0.100, 14, M=q @ T(0, 0, 0.070)), "steel")
    P.put(bm_cyl(0.012, 0.110, 14, M=T(*b) @ AX("Y")), "leather")
    flat(P, (0.360, -0.020, 0.050), (0.408, -0.020, 0.462), 0.030, 0.008, (1, 0, 0), "frame")
    # cement bags (left), water can (right)
    for k, (yy, zz, a) in enumerate(((0.155, 0.055, 0), (0.160, 0.122, 5), (0.150, 0.189, -4))):
        Mb = T(-0.330, yy, zz) @ R(90 + a, "Z")
        P.put(loft(rect(0, 0, 0.185, 0.090, 0.0), rect(0, 0, 0.205, 0.112, 0.034)), "paper", Mb)
        P.put(loft(rect(0, 0, 0.205, 0.112, 0.033), rect(0, 0, 0.180, 0.088, 0.068)), "paper", Mb)
        P.put(bm_box(0.120, 0.090, 0.002, M=T(0, 0, 0.0685)), "paint_blue", Mb)
    P.put(bm_lathe([(0, 0), (0.085, 0), (0.100, 0.200), (0.104, 0.206), (0.096, 0.206), (0.092, 0.190), (0, 0.190)], 32), "cladding", T(0.385, 0.200, 0.056))
    P.put(bm_cyl(0.092, 0.003, 32, M=T(0.385, 0.200, 0.247)), "glass")
    box(P, 0.300, 0.470, 0.120, 0.280, 0.0005, 0.057, "frame")
    band(P, T(0.385, 0.200, 0.246) @ R(90, "X"), 0.098, 8, 172, 0.007, 0.006, "steel", 20)
    ob = finish(P)
    # drum: local +Y = axis towards the mouth
    F = Part("FeSpin_x0.4_Drum")
    A = AX("Y")
    F.put(bm_lathe([(0, 0.060), (0.045, 0.060), (0.045, 0.200), (0, 0.200)], 32), "steel", A)
    prof = [(0.040, 0.186), (0.150, 0.190), (0.205, 0.215), (0.270, 0.310), (0.292, 0.345), (0.292, 0.470), (0.180, 0.680), (0.190, 0.690), (0.186, 0.698), (0.170, 0.690),
            (0.281, 0.466), (0.281, 0.350), (0.260, 0.312), (0.196, 0.224), (0.146, 0.199), (0.040, 0.197)]
    F.put(bm_lathe(prof, 56), "paint_yellow", A)
    for s0, r0 in ((0.352, 0.292), (0.463, 0.292)):                                    # seams where the halves are riveted
        F.put(bm_lathe([(r0 - 0.003, s0 - 0.012), (r0 + 0.006, s0 - 0.012), (r0 + 0.006, s0 + 0.012), (r0 - 0.003, s0 + 0.012)], 56), "steeldark", A)
        if hi():
            for k in range(28):
                q = R(360 * k / 28, "Y") @ T(0, s0, r0 + 0.006)
                rivet(F, "bolt", q, r=0.007)
    F.put(bm_lathe([(0.030, 0.176), (0.120, 0.176), (0.120, 0.192), (0.030, 0.192)], 36), "iron", A)
    bolts_ring(F, T(0, 0.182, 0) @ AX("-Y") @ T(0, 0, 0.004), 0.095, 6, 0.018)
    for k in range(3):                                                                # paddles
        F.put(bm_box(0.012, 0.170, 0.080, M=R(120 * k, "Y") @ T(0, 0.400, 0.215) @ R(24, "Z")), "steeldark")
        F.put(bm_box(0.020, 0.060, 0.034, M=R(120 * k, "Y") @ T(0, 0.360, 0.272)), "iron")
    F.put(bm_lathe([(0, 0.330), (0.090, 0.345), (0.180, 0.400), (0.240, 0.480), (0.262, 0.500), (0.281, 0.464), (0.281, 0.350), (0.250, 0.300), (0.190, 0.222), (0, 0.200)], 40), "concrete", A)
    F.build(origin=tuple(O), rot=(180 - tilt, 0, 0), parent=ob)
    drive(ob, 0.0, 0.290)
    return ob


# =============================================================================================== garage
def build_garage():
    """Garagem: three-cylinder engine on a run-in stand, cut open on one side: the socket shaft turns its crankshaft,
    rods and pistons; belt-driven fan. Gantry with a chain hoist holding a gearbox, tool chest, tyres and jack."""
    materials()
    P = Part("feM_Garage_Base")
    ex, c = 0.500, AXZ
    paint = "paint_blue"
    # stand
    for y in (-0.240, 0.230):
        box(P, ex - 0.300, ex + 0.300, y - 0.025, y + 0.025, 0.070, 0.115, "paint_red")
        for s in (-1, 1):
            P.put(bm_cyl(0.034, 0.026, 24, M=T(ex + s * 0.270, y, 0.0345) @ AX("X")), "rubber")
            for q in (-1, 1):
                box(P, *sorted((ex + s * 0.270 + q * 0.016, ex + s * 0.270 + q * 0.021)), y - 0.018, y + 0.018, 0.030, 0.072, "steeldark")
            P.put(bm_cyl(0.007, 0.050, 10, M=T(ex + s * 0.270, y, 0.0345) @ AX("X")), "bolt")
            box(P, ex + s * 0.150 - 0.020, ex + s * 0.150 + 0.020, y - 0.018, y + 0.018, 0.114, 0.400, "paint_red")
            flat(P, (ex + s * 0.270, y, 0.110), (ex + s * 0.160, y, 0.280), 0.026, 0.008, (0, 1, 0), "paint_red")
    for s in (-1, 1):
        box(P, ex + s * 0.200 - 0.022, ex + s * 0.200 + 0.022, -0.220, 0.210, 0.074, 0.111, "paint_red")
    P.put(bm_lathe([(0, 0.111), (0.188, 0.111), (0.200, 0.138), (0.194, 0.138), (0.184, 0.117), (0, 0.117)], 36), "cladding", T(ex, 0, 0))      # drip pan
    # crankcase: sump, far wall, end walls, webs with the main bearings
    P.put(loft(rect(ex, 0, 0.095, 0.190, 0.290), rect(ex, 0, 0.140, 0.262, 0.384)), "paint_black")
    box(P, ex - 0.155, ex + 0.155, -0.275, 0.275, 0.382, 0.396, paint)
    box(P, ex + 0.120, ex + 0.140, -0.265, 0.265, 0.394, 0.812, paint)
    ends = [(ex - 0.140, 0.394), (ex + 0.140, 0.394), (ex + 0.140, 0.560), (ex + 0.105, 0.620), (ex + 0.105, 0.812), (ex - 0.085, 0.812), (ex - 0.085, 0.620), (ex - 0.140, 0.560)]
    for y0, y1 in ((-0.265, -0.243), (0.243, 0.265)):
        plate_xz(P, ends, y0, y1, paint)
        s = 1 if y0 > 0 else -1
        bearing_cap(P, y1 if s > 0 else y0, s, zc=c, x=ex, r=0.038, ro=0.075, t=0.020, mat=paint, nipple=False)
    ys = (-0.160, 0.0, 0.160)
    for y in ys:                                                                      # liners, cut open towards -X
        band(P, T(ex, y, 0.703), 0.0625, -92, 92, 0.218, 0.007, "steel", 24)
        band(P, T(ex, y, 0.703), 0.0690, -88, 88, 0.206, 0.010, paint, 24)
        box(P, ex + 0.070, ex + 0.124, y - 0.012, y + 0.012, 0.600, 0.800, paint)
        P.put(bm_lathe([(0.0625, 0.806), (0.0625, 0.813), (0.076, 0.813), (0.076, 0.806)], 32), "copper", T(ex, y, 0))
    for y in (-0.080, 0.080):
        box(P, ex + 0.020, ex + 0.122, y - 0.007, y + 0.007, 0.394, 0.812, paint)
        P.put(ring(0.062, 0.039, 0.026, 32), "iron", T(ex, y, c) @ AX("Y"))
        box(P, ex + 0.045, ex + 0.124, y - 0.012, y + 0.012, c - 0.022, c + 0.022, "iron")
    # red lips round the cut
    for y0, y1 in ((-0.267, -0.241), (0.241, 0.267)):
        box(P, ex - 0.143, ex - 0.138, y0, y1, 0.396, 0.560, "paint_red")
        box(P, ex - 0.088, ex - 0.083, y0, y1, 0.620, 0.812, "paint_red")
    # head, valve cover, manifolds, plugs, distributor
    box(P, ex - 0.090, ex + 0.142, -0.268, 0.268, 0.813, 0.880, "iron")
    for k in range(4):
        for s in (-1, 1):
            nut(P, (ex + 0.026 + s * 0.098, -0.240 + 0.160 * k, 0.880), af=0.018, h=0.011)
    P.put(loft(rect(ex + 0.020, 0, 0.070, 0.225, 0.879), rect(ex + 0.020, 0, 0.055, 0.210, 0.945)), "paint_red")
    P.put(bm_lathe([(0, 0), (0.026, 0), (0.026, 0.014), (0.018, 0.020), (0, 0.020)], 24), "steeldark", T(ex + 0.020, -0.130, 0.944))
    for y in ys:
        P.put(bm_lathe([(0, 0), (0.011, 0), (0.011, 0.012), (0.007, 0.016), (0.007, 0.040), (0, 0.040)], 12), "porcelain", T(ex - 0.092, y, 0.850) @ look((-1, 0, 0.7)))
        tube(P, [(ex - 0.118, y, 0.870), (ex - 0.150, y, 0.900), (ex - 0.110, y + 0.02, 0.975), (ex - 0.030, 0.232, 0.985)], 0.005, "rubber", bend=0.030, segs=8, weld=False)
        tube(P, [(ex + 0.140, y, 0.846), (ex + 0.205, y, 0.846), (ex + 0.205, y, 0.780)], 0.019, "stack", bend=0.045, segs=16)
        flange(P, (ex + 0.1425, y, 0.846), (-1, 0, 0), 0.019, 0.034, 0.008, 2, "steeldark", af=0.010)
    P.put(bm_lathe([(0, 0), (0.030, 0), (0.030, 0.045), (0.036, 0.050), (0.033, 0.085), (0, 0.092)], 28), "markblack", T(ex - 0.030, 0.240, 0.895))
    box(P, ex - 0.050, ex - 0.010, 0.215, 0.262, 0.878, 0.897, "iron")
    P.put(bm_cyl(0.028, 0.460, 24, M=T(ex + 0.205, 0.0, 0.765) @ AX("Y")), "stack")
    for s in (-1, 1):
        P.put(bm_cyl(0.030, 0.010, 24, M=T(ex + 0.205, s * 0.230, 0.765) @ AX("Y")), "steeldark")
    tube(P, [(ex + 0.205, 0.120, 0.750), (ex + 0.205, 0.120, 0.300), (ex + 0.205, 0.430, 0.200)], 0.024, "stack", bend=0.070, segs=18)
    P.put(bm_lathe([(0, 0), (0.024, 0), (0.030, 0.020), (0.030, 0.060), (0.060, 0.075), (0.066, 0.080), (0.066, 0.118), (0.060, 0.124), (0, 0.124)], 32), "steeldark", T(ex + 0.030, 0.055, 0.940))
    # fan bracket and belt
    yb, zf = -0.318, 0.770
    P.put(bm_lathe([(0, 0), (0.034, 0), (0.030, 0.028), (0, 0.028)], 24), "iron", T(ex, -0.264, zf) @ AX("-Y"))
    belt(P, (ex, c), 0.060, (ex, zf), 0.045, yb, w=0.018, t=0.006)
    # gantry with hoist
    for s in (-1, 1):
        x = s * 0.940
        box(P, x - 0.035, x + 0.035, -0.060, 0.460, 0, 0.040, "paint_yellow")
        box(P, x - 0.030, x + 0.030, 0.330, 0.390, 0.039, 1.850, "paint_yellow")
        flat(P, (x, 0.000, 0.040), (x, 0.340, 0.620), 0.036, 0.012, (1, 0, 0), "paint_yellow")
        flat(P, (x, 0.360, 1.480), (x - s * 0.280, 0.360, 1.812), 0.034, 0.012, (0, 1, 0), "paint_yellow")
        for z in (1.620, 1.780):
            nut(P, (x, 0.330, z), "-Y", af=0.020, h=0.011)
    for z in (1.800, 1.890):
        box(P, -0.985, 0.985, 0.310, 0.410, z, z + 0.012, "paint_yellow")
    box(P, -0.985, 0.985, 0.355, 0.365, 1.811, 1.891, "paint_yellow")
    hx, hy = -0.300, 0.360
    for s in (-1, 1):
        plate_xz(P, [(hx - 0.060, 1.700), (hx + 0.060, 1.700), (hx + 0.070, 1.850), (hx - 0.070, 1.850)], *sorted((hy + s * 0.056, hy + s * 0.064)), "steeldark")
        for q in (-0.040, 0.040):
            P.put(bm_cyl(0.020, 0.024, 20, M=T(hx + q, hy + s * 0.040, 1.8325) @ AX("Y")), "steel")
            P.put(bm_cyl(0.007, 0.040, 10, M=T(hx + q, hy + s * 0.052, 1.8325) @ AX("Y")), "bolt")
    P.put(bm_cyl(0.052, 0.080, 28, M=T(hx, hy, 1.690) @ AX("Y")), "paint_red")
    P.put(bm_cyl(0.012, 0.140, 14, M=T(hx, hy, 1.720) @ AX("Y")), "steel")

    def chain(a, b, n, x_side=False):
        a, b = Vector(a), Vector(b)
        for k in range(n):
            p = a + (b - a) * (k + 0.5) / n
            L = (b - a).length / n
            Mk = T(*p) @ look(b - a) @ R(90 * (k % 2), "Z")
            if hi():
                for s in (-1, 1):
                    P.put(bm_cyl(0.0030, L * 0.95, 8, M=Mk @ T(s * 0.0075, 0, 0)), "steel")
                    P.put(bm_cyl(0.0030, 0.018, 8, M=Mk @ T(0, 0, s * L * 0.52) @ AX("X")), "steel")
            else:
                P.put(bm_box(0.020, 0.006, L * 1.12, M=Mk), "steel")
    chain((hx, hy, 1.645), (hx, hy, 1.380), 11)
    P.put(bm_lathe([(0, -0.022), (0.022, -0.016), (0.024, 0.016), (0, 0.024)], 18), "paint_red", T(hx, hy, 1.372))
    band(P, T(hx, hy, 1.316) @ R(90, "X"), 0.022, -150, 100, 0.012, 0.012, "steel", 20)
    P.put(bm_cyl(0.008, 0.024, 12, M=T(hx, hy, 1.347)), "steel")
    gz = 1.110                                                                        # gearbox in its sling
    for s in (-1, 1):
        chain((hx + s * 0.010, hy, 1.286), (hx + s * 0.120, hy, gz + 0.105), 8)
        P.put(bm_cyl(0.010, 0.030, 12, M=T(hx + s * 0.122, hy, gz + 0.098)), "steel")
    P.put(bm_lathe([(0, -0.180), (0.120, -0.180), (0.120, -0.166), (0.085, -0.080), (0.080, 0.090), (0.055, 0.130), (0.034, 0.200), (0, 0.200)], 36), "iron", T(hx, hy, gz) @ AX("X"))
    for k in range(6):
        P.put(bm_box(0.180, 0.008, 0.014, M=T(hx + 0.010, hy, gz) @ R(60 * k, "X") @ T(0, 0, 0.086)), "iron")
    bolts_ring(P, T(hx - 0.166, hy, gz) @ AX("X"), 0.107, 8, 0.014)
    P.put(bm_cyl(0.017, 0.080, 18, M=T(hx - 0.215, hy, gz) @ AX("X")), "steel")
    P.put(bm_cyl(0.024, 0.040, 18, M=T(hx + 0.215, hy, gz) @ AX("X")), "steel")
    box(P, hx - 0.060, hx + 0.060, hy - 0.050, hy + 0.050, gz + 0.070, gz + 0.104, "iron")
    # tool chest on castors
    x0, x1, y0, y1 = -0.800, -0.360, 0.060, 0.440
    for x in (x0 + 0.05, x1 - 0.05):
        for y in (y0 + 0.05, y1 - 0.05):
            P.put(bm_cyl(0.030, 0.022, 22, M=T(x, y, 0.0305) @ AX("X")), "rubber")
            box(P, x - 0.020, x + 0.020, y - 0.020, y + 0.020, 0.040, 0.086, "steeldark")
    drawers(P, x0, x1, y0, y1, 0.085, 0.700, 6, "paint_red")
    box(P, x0 - 0.008, x1 + 0.008, y0 - 0.004, y1 + 0.004, 0.699, 0.716, "steeldark")
    box(P, x0, x1, y0, y1, 0.7155, 0.720, "rubber")
    hammer(P, T(-0.520, 0.200, 0.7147) @ R(80, "Z"), 0.220)
    spanner(P, T(-0.700, 0.300, 0.7178) @ R(20, "Z"))
    spanner(P, T(-0.655, 0.300, 0.7178) @ R(32, "Z"), 0.160, 0.8)
    can(P, -0.420, 0.380, 0.720, 0.036, 0.120, "paint_yellow")
    # tyres, wheel, jack, oil
    for k in range(3):
        tyre(P, T(-0.700 + 0.008 * (k % 2), -0.235, 0.0655 + 0.130 * k) @ R(20 * k, "Z"), 0.215, 0.132, rim=False)
    tyre(P, T(-0.260, -0.285, 0.2050) @ R(-14, "X") @ AX("-Y"), 0.200, 0.120)
    P.put(bm_frustum(0.080, 0.050, 0.030, 0.026, 0, 0.140, cx=-0.250, cy=-0.140), "paint_red")      # axle stand behind the wheel
    P.put(bm_cyl(0.015, 0.120, 16, M=T(-0.250, -0.140, 0.190)), "steel")
    P.put(bm_box(0.080, 0.034, 0.022, M=T(-0.250, -0.140, 0.256)), "steeldark")
    P.put(bm_box(0.030, 0.090, 0.012, M=T(-0.260, -0.185, 0.200)), "steeldark")
    P.put(bm_lathe([(0, 0), (0.060, 0), (0.060, 0.200), (0.050, 0.215), (0.018, 0.230), (0.018, 0.245), (0, 0.245)], 28), "paint_green2", T(0.020, 0.140, 0))
    ob = finish(P)
    # crankshaft: coupling, flywheel, three throws at 120 degrees, fan pulley
    F = Part("FeSpin_EngineCrank")
    th, angs = 0.055, (90, 210, 330)
    shaft(F, 0.268 + 0.030, 0.47)
    coupling(F, 1, hub_len=0.050)
    F.put(bm_lathe([(0, 0.205), (0.037, 0.205), (0.037, 0.300), (0, 0.300)], 28), "steel", AX("Y"))
    F.put(bm_lathe([(0, -0.345), (0.022, -0.345), (0.022, -0.290), (0.037, -0.288), (0.037, -0.205), (0, -0.205)], 28), "steel", AX("Y"))
    for y in (-0.080, 0.080):
        F.put(bm_cyl(0.037, 0.075, 28, M=T(0, y, 0) @ AX("Y")), "steel")
    pins = [crank_throw(F, y, a, th, web_t=0.018, gap=0.050, pin_r=0.019, web_w=0.062) for y, a in zip(ys, angs)]
    F.put(bm_lathe([(0.036, 0.312), (0.150, 0.312), (0.154, 0.316), (0.154, 0.344), (0.150, 0.348), (0.036, 0.348)], 56), "iron", AX("Y"))
    out, _, _ = gear_outline(48, 0.158, flank=2)
    F.put(bm_ring_outline(out, 0.150, 0.318, 0.336), "steeldark", AX("Y"))
    for k in range(6):
        F.put(bm_cyl(0.018, 0.0015, 18, M=R(60 * k, "Y") @ T(0, 0.3485, 0.112) @ AX("Y")), "soot")
    pulley(F, 0.060, 0.022, yb, bore=0.021)
    hex_nut(F, "bolt", T(0, -0.343, 0) @ AX("-Y"), af=0.036, h=0.014)
    F.build(origin=(ex, 0, c), parent=ob)
    L = 0.170
    for n, (y, a) in enumerate(zip(ys, angs), 1):
        pin = Vector((ex + th * cos(radians(a)), y, c + th * sin(radians(a))))
        cross = Vector((ex, y, pin.z + sqrt(L * L - (pin.x - ex) ** 2)))

        def piston(H):
            H.put(bm_lathe([(0.052, -0.030), (0.0615, -0.030), (0.0615, 0.022), (0.0590, 0.022), (0.0590, 0.026), (0.0615, 0.026), (0.0615, 0.031), (0.0590, 0.031), (0.0590, 0.035),
                            (0.0615, 0.035), (0.0615, 0.044), (0.058, 0.048), (0, 0.048), (0, 0.030), (0.052, 0.024)], 36), "steel")
            H.put(bm_cyl(0.0125, 0.100, 18, M=AX("Y")), "steeldark")
        link(ob, n, pin, cross, piston, rod_w=0.030, y_w=0.022, big_r=0.033, pin_r=0.0195, big_w=0.034, small_r=0.0130, mat="iron")
    F = Part("FeSpin_x1.3333_Fan")
    F.put(bm_lathe([(0, -0.368), (0.012, -0.368), (0.012, -0.293), (0, -0.293)], 18), "steel", AX("Y"))
    pulley(F, 0.045, 0.022, yb, bore=0.011)
    F.put(bm_lathe([(0, -0.366), (0.032, -0.362), (0.034, -0.340), (0, -0.340)], 24), "steeldark", AX("Y"))
    for k in range(5):
        F.put(bm_box(0.056, 0.004, 0.120, M=R(72 * k, "Y") @ T(0, -0.352, 0.086) @ R(26, "Z")), "paint_yellow")
        F.put(bm_box(0.018, 0.007, 0.050, M=R(72 * k, "Y") @ T(0, -0.352, 0.045) @ R(26, "Z")), "steeldark")
    F.build(origin=(ex, 0, zf), parent=ob)
    return ob


BUILDERS = {"feM_Press": build_press, "feM_Assembler": build_assembler, "feM_ModBench": build_modbench, "feM_MetalShop": build_metalshop,
            "feM_Sawmill": build_sawmill, "feM_Mixer": build_mixer, "feM_Garage": build_garage}


# ------------------------------------------------------------------------------------------- what check_energy.py may find
def about_y(x, z, r, y0=-1.0, y1=1.0):
    return lambda p: math.hypot(p.x - x, p.z - z) < r and y0 <= p.y <= y1


def about_x(y, z, r, x0=-2.0, x1=2.0):
    return lambda p: math.hypot(p.y - y, p.z - z) < r and x0 <= p.x <= x1


def about_z(x, y, r, z0=0.0, z1=3.0):
    return lambda p: math.hypot(p.x - x, p.y - y) < r and z0 <= p.z <= z1


def socket(x):
    return [("motor socket", (x, 0.5, AXZ), (0, 1, 0), 0.06)]


LINKS = lambda *n: [a + str(k) for k in n for a in ("FeCrankPin_", "FeCrosshead_", "FeConrod_")]  # noqa: E731
WIDE2 = (-1, 1, -.5, .5, 0, 2)
_pillar = lambda ys, zt: [("DriveShaft", "static", about_y(0.5, AXZ, 0.118)), ("TopShaft", "static", about_y(0.5, zt, 0.076, 0.15, 0.43)),  # noqa: E731
                          ("Spindle", "static", about_z(0.5, ys, 0.05, zt - 0.30, zt)), ("Spindle", "TopShaft", None)]

SPEC = {
    "feM_Press": dict(cells=WIDE2, names=["FeSpin_DriveShaft", "FeSpin_x0.3667_CrankFlywheel"] + LINKS(1), ports=socket(0.5), rates={},
                      ok=[("DriveShaft", "static", about_y(0.5, AXZ, 0.118)), ("CrankFlywheel", "static", lambda p: about_y(-0.10, 1.55, 0.062, -0.07, 0.25)(p) or about_y(-0.10, 1.55, 0.308, 0.27, 0.33)(p)),
                          ("Conrod", "CrankFlywheel", None), ("Conrod", "Crosshead", None), ("Crosshead", "static", lambda p: abs(abs(p.x + 0.10) - 0.145) < 0.016)]),
    "feM_Assembler": dict(cells=WIDE2, names=["FeSpin_DriveShaft"], ports=socket(0.5), ok=_pillar(0.050, 1.700)),
    "feM_ModBench": dict(cells=WIDE2, names=["FeSpin_DriveShaft"], ports=socket(0.5), ok=_pillar(0.030, 1.640)),
    "feM_MetalShop": dict(cells=WIDE2, names=["FeSpin_DriveShaft"] + LINKS(1, 2), ports=socket(0.5),
                          ok=[("DriveShaft", "static", about_y(0.5, AXZ, 0.075)), ("CrossShaft", "static", about_x(0.300, AXZ, 0.098)),
                              ("CrankShaft", "static", lambda p: about_x(0, 1.55, 0.050)(p) or about_x(0, 1.55, 0.228, 0.87, 0.94)(p)), ("Conrod", "CrankShaft", None), ("Conrod", "Crosshead", None),
                              ("Crosshead", "Crosshead", None)]),
    "feM_Sawmill": dict(names=["FeSpin_DriveShaft"], ports=socket(0.0), ok=[("DriveShaft", "static", about_y(0, AXZ, 0.075)), ("Blade", "static", about_y(0, AXZ, 0.036, 0.02, 0.3)), ("Blade", "DriveShaft", None)]),
    "feM_Mixer": dict(names=["FeSpin_DriveShaft"], ports=socket(0.0), ok=[("DriveShaft", "static", about_y(0, AXZ, 0.075)), ("Drum", "static", lambda p: (p - Vector((0, 0.235, 0.44))).length < 0.18),
                                                                          ("Drum", "DriveShaft", None)]),
    "feM_Garage": dict(cells=WIDE2, names=["FeSpin_EngineCrank"] + LINKS(1, 2, 3), ports=socket(0.5),
                       ok=[("EngineCrank", "static", lambda p: about_y(0.5, AXZ, 0.045)(p) or about_y(0.5, AXZ, 0.068, -0.34, -0.29)(p)), ("Fan", "static", about_y(0.5, 0.770, 0.053)),
                           ("Conrod", "EngineCrank", None), ("Conrod", "Crosshead", None), ("Crosshead", "static", lambda p: p.z > 0.56 and p.x > 0.49)]),
}


if __name__ == "__main__":
    run(BUILDERS, "Art/feHD2/build_shops.py")
