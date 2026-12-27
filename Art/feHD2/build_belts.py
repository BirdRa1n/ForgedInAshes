"""Batch "Esteiras e itens", part 1: the conveyors. Belt, ramps, closed duct, stand and the four special belts
(splitter, gate, counter, tunnel), rebuilt from code to the standard of the Steam Engine (README.md).

    blender -b --factory-startup --python Art/feHD2/build_belts.py -- [block ...] [--out dir]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from belt_common import *  # noqa: E402,F401,F403
from belt_common import B, W, E, C  # noqa: E402

ALONG_X, UPRIGHT = (0, 0, -90), (90, 0, 0)


def group(name):
    """Root of a model made of parts the code shows and hides."""
    materials()
    ob = empty(name, (0, 0, 0))
    return ob


# =============================================================================================== the low belt
def bed(root):
    """FeBeltBed: endless band on a slider bed between two channels; the return run comes back over an idler and the
    drive drum in the middle. The end drums turn in flange bearings, the back ones with take-up screws."""
    P = Part("FeBeltBed")
    band_flat(P)
    for s in (-1, 1):
        prof_y(P, c_profile(s), -0.5, 0.5, FRAME)
        for y in (-0.45, 0.45):
            flange_bearing(P, T(s * 0.181, y, ROLL_Z) @ AX("X" if s > 0 else "-X") @ R(90, "Z"), wide=0.030)
        rod(P, (s * 0.196, 0.424, ROLL_Z), (s * 0.196, 0.330, ROLL_Z), 0.004, "bolt", 8)         # take-up screw and its lug
        P.put(bm_box(0.022, 0.012, 0.024, M=T(s * 0.192, 0.355, ROLL_Z)), "iron")
        hex_nut(P, "bolt", T(s * 0.196, 0.349, ROLL_Z) @ AX("-Y"), af=0.013, h=0.006, washer=False)
        for y in (-0.30, 0.30):
            foot(P, s * 0.190, y, 0.078)
        rivet_row(P, (s * 0.181, -0.36, 0.150), (s * 0.181, 0.28, 0.150), 9, (s, 0, 0), r=0.005)
        # hanger plate and bearing of the drive drum
        P.put(bm_box(0.006, 0.070, 0.100, M=T(s * 0.178, 0, 0.066)), "iron")
        flange_bearing(P, T(s * 0.181, 0, 0.055) @ AX("X" if s > 0 else "-X") @ R(90, "Z"), wide=0.026)
    box(P, -0.176, 0.176, -0.405, 0.405, 0.1625, 0.1680, "steel")                                  # slider bed
    for y in (-0.30, 0.30):
        box(P, -0.180, 0.180, y - 0.012, y + 0.012, 0.050, 0.078, "frame")
    P.put(bm_cyl(0.031, 0.33, 24, M=T(0, 0, 0.055) @ AX("X")), "steeldark")                         # drive drum
    P.put(bm_cyl(0.010, 0.40, 12, M=T(0, 0, 0.055) @ AX("X")), "steel")
    for y in (-0.17, 0.17):                                                                         # return idlers
        P.put(bm_cyl(0.012, 0.352, 12, M=T(0, y, 0.0755) @ AX("X")), "steel")
    return finish(P, parent=root)


def rail(root, name, s):
    """FeRail_L / _R: side guard on the channel, with the travel marked on it."""
    P = Part(name)
    prof_y(P, [(s * a, b) for a, b in guard_profile()], -0.5, 0.5, GUARD)
    for y in (-0.42, -0.14, 0.14, 0.42):
        P.put(bm_box(0.014, 0.022, 0.005, M=T(s * 0.196, y, 0.1715)), "steeldark")
        P.put(bm_prism([(0, 0), (0.013, 0), (0, 0.040)], -0.003, 0.003, M=T(s * 0.188, y, 0.170) @ R(90, "X") @ S(s, 1, 1)), "steeldark")
        flat_nut(P, "bolt", T(s * 0.198, y - 0.010, 0.170), af=0.010)
    for y in (-0.28, 0.0, 0.28):
        arrow(P, T(s * 0.188, y, 0.201) @ AX("X" if s > 0 else "-X") @ R(-90 * s, "Z") @ R(0 if s > 0 else 0, "Z"), w=0.040, h=0.034, mat="digit")
    return finish(P, parent=root)


def end_stop(root):
    """FeBeltEnd: spring bumper across the end of a belt that feeds nothing."""
    P = Part("FeBeltEnd")
    box(P, -0.172, 0.172, -0.490, -0.483, 0.188, 0.262, "hazard")
    box(P, -0.166, 0.166, -0.483, -0.468, 0.194, 0.250, "rubber")
    for s in (-1, 1):
        box(P, *sorted((s * 0.165, s * 0.210)), -0.494, -0.488, 0.150, 0.262, "steeldark")
        for z in (0.205, 0.245):
            hex_nut(P, "bolt", T(s * 0.120, -0.490, z) @ AX("-Y"), af=0.014, h=0.006, washer=False)
        hex_nut(P, "bolt", T(s * 0.196, -0.494, 0.156) @ AX("-Y"), af=0.012, h=0.004, washer=False)
    return finish(P, parent=root)


def curve(root, name, sx, M=None, back=False):
    """FeCurveSet_*: the belt turning to side sx: band on tapered noses, arc channels, inner guard, feet."""
    P = Part(name)
    band_curve(P, sx, M, back)
    arc_sweep(P, sx, [(0.5 + CH0 * -1 - 0.030 + a, b) for a, b in ((0, CHB), (0.030, CHB), (0.030, CHT), (0, CHT), (0, CHT - .006), (0.024, CHT - .006), (0.024, CHB + .006), (0, CHB + .006))], FRAME, M=M)
    arc_sweep(P, sx, [(0.5 + a, b) for a, b in c_profile(1)], FRAME, M=M, n=24)
    arc_sweep(P, sx, [(0.324, 0.1625), (0.676, 0.1625), (0.676, 0.1680), (0.324, 0.1680)], "steel", 7, 83, M=M)
    arc_sweep(P, sx, [(0.5 - a, b) for a, b in guard_profile()], GUARD, M=M, n=14)
    Q = Sub(P, M) if M is not None else P
    for th in (24, 66):
        for r in (0.310, 0.690):
            x, y, _ = wp(sx, r, th, 0)
            foot(Q, x, y, 0.078, a=th * sx)
        a, b = wp(sx, 0.32, th, 0.064), wp(sx, 0.68, th, 0.064)
        flat(Q, a, b, 0.024, 0.028, (0, 0, 1), "frame")
    for th in (3.5, 86.5):                                        # bearings of the tapered end rollers
        for r, q in ((0.319, -1), (0.681, 1)):
            x, y, _ = wp(sx, r, th, 0)
            n = Vector((-sx * cos(radians(th)), -sin(radians(th)), 0)) * q
            Q.put(bm_cyl(0.018, 0.012, 16, M=T(x, y, ROLL_Z) @ look(n)), "iron")
            Q.put(bm_cyl(0.008, 0.020, 10, M=T(x, y, ROLL_Z) @ look(n)), "steel")
    return finish(P, parent=root)


def curve_rail(root, name, sx, M=None):
    """FeCurveRail_*: outer guard of the curve, with the arrows."""
    P = Part(name)
    arc_sweep(P, sx, [(0.5 + a, b) for a, b in guard_profile()], GUARD, M=M, n=24)
    Q = Sub(P, M) if M is not None else P
    for th in (10, 36, 54, 80):
        x, y, _ = wp(sx, 0.695, th, 0)
        Q.put(bm_box(0.014, 0.022, 0.005, M=T(x, y, 0.1715) @ R(th * sx, "Z")), "steeldark")
        flat_nut(Q, "bolt", T(x, y, 0.174), af=0.010)
    back = M is not None
    for th in (23, 45, 67):
        x, y, _ = wp(sx, 0.688, th, 0)
        n = Vector((-sx * cos(radians(th)), -sin(radians(th)), 0))
        t = Vector((sx * sin(radians(th)), -cos(radians(th)), 0)) * (-1 if back else 1)
        u = n.cross(-t)
        Mr = Matrix(((-t.x, u.x, n.x, x), (-t.y, u.y, n.y, y), (-t.z, u.z, n.z, 0.201), (0, 0, 0, 1)))
        arrow(Q, Mr, w=0.040, h=0.034, mat="digit")
    return finish(P, parent=root)


def junction(root):
    """FeJunction / FeJunctionPosts: ball transfer table (only for a join that no curve draws)."""
    P = Part("FeJunction")
    box(P, -0.45, 0.45, -0.45, 0.45, 0.160, 0.168, "steel")
    for k in range(5):
        for j in range(5):
            ball(P, (-0.36 + 0.18 * k, -0.36 + 0.18 * j, 0.170), 0.012, "steel", 10)
    for s in (-1, 1):
        box(P, *sorted((s * 0.40, s * 0.44)), -0.45, 0.45, 0.110, 0.160, FRAME)
        box(P, -0.40, 0.40, *sorted((s * 0.40, s * 0.44)), 0.110, 0.160, FRAME)
    finish(P, parent=root)
    P = Part("FeJunctionPosts")
    for sx in (-1, 1):
        for sy in (-1, 1):
            foot(P, sx * 0.455, sy * 0.455, 0.235)
            P.put(bm_box(0.030, 0.030, 0.012, M=T(sx * 0.455, sy * 0.455, 0.241)), "hazard")
    finish(P, parent=root)


def torque_side(root, sx, tag="", case=True):
    """FeBeltDrive_* + FeSpin_BeltDrive_*: what joins the belt to a shaft on its side: coupling half at the block's
    face, plain bearing on a pedestal, and a closed chain down to the drive drum (on a ramp the shaft itself goes to
    the drum)."""
    n = "L" if sx > 0 else "R"
    P = Part("FeBeltDrive_%s%s" % (n, tag))
    Q = alongX(P, sx)
    box(P, *sorted((sx * 0.285, sx * 0.425)), -0.090, 0.090, 0, 0.016, "frame")
    for y in (-0.072, 0.072):
        for x in (0.303, 0.407):
            hex_nut(P, "bolt", T(sx * x, y, 0.016), af=0.017, h=0.010, washer=False)
    bearing_stand(Q, 0, 0.355, AXZ, 0.016, 0.062, 0.044, 0.056, "paint_green2", foot=False)
    if case:
        chain_case(P, sx, 0.224, 0.262, (0, AXZ), (0, 0.055), 0.078, 0.045)
        for z in (0.24, 0.31):                                                      # stays to the pedestal
            box(P, *sorted((sx * 0.258, sx * 0.342)), -0.008, 0.008, z, z + 0.012, "steeldark")
        P.put(bm_cyl(0.010, 0.040, 12, M=T(sx * 0.214, 0, 0.055) @ AX("X")), "steel")
        bush(Q, 0.258, 0.268, M=T(0, 0, AXZ))
    finish(P, parent=root)
    F = Part("FeSpin_BeltDrive_%s%s" % (n, tag))
    y0, y1 = (0.250 if case else 0.175), 0.47
    if sx > 0:
        shaft(F, -y1, -y0)
    else:
        shaft(F, y0, y1)
    coupling(F, -sx, hub_len=0.050)
    if not case:
        F.put(ring(0.070, 0.05, 0.020, 28), "steeldark", T(0, -sx * 0.300, 0) @ AX("Y"))
    F.build(origin=(0, 0, AXZ), rot=ACROSS, parent=root)


def belt_parts(root):
    """Everything Belt.cs shows or hides on an open belt."""
    bed(root)
    drum("FeSpin_BeltRollerFront", -RUN, ROLL_Z, root)
    drum("FeSpin_BeltRollerBack", RUN, ROLL_Z, root)
    rail(root, "FeRail_L", 1)
    rail(root, "FeRail_R", -1)
    end_stop(root)
    half = R(180, "Z")
    for n, sx in (("L", 1), ("R", -1)):
        curve(root, "FeCurveSet_" + n, sx)
        curve_rail(root, "FeCurveRail_" + n, sx)
        curve(root, "FeMerge_" + n, -sx, half, True)               # a belt coming in from side n: the other curve, turned
        curve_rail(root, "FeMergeRail_" + n, -sx, half)
        torque_side(root, sx)
    junction(root)
    return root


def build_conveyor():
    """Esteira: the low belt (straight, curves, side inputs, torque from a side)."""
    return belt_parts(group("feConveyor_Base"))


# =============================================================================================== ramps
def ramp(name, up):
    """Belt climbing (or going down) one block at 45 degrees. The drive drum lies on the torque axis, under the return
    run, so the side shaft turns it directly."""
    materials()
    s = 1 if up else -1                                             # world y of a leg at slope position u: -s * u
    P = Part(name + "_Base")
    M = T(0, 0, TOP + 0.5) @ R(-45 * s, "X") @ T(0, 0, -TOP)
    run = 0.63
    band_flat(P, run, M)
    Q = Sub(P, M)

    def ly(yw, z):
        """Slope coordinate of the point at world y and local height z."""
        return yw / cos(radians(45)) - (z - TOP) * s
    for sx in (-1, 1):
        # channel and guard, cut plumb at the block's faces
        for prof, mat in ((c_profile(sx), FRAME), ([(sx * a, b) for a, b in guard_profile()], GUARD)):
            bm = bmesh.new()
            rows = [[bm.verts.new((x, ly(yw, z), z)) for x, z in prof] for yw in (-0.496, 0.496)]
            m = len(prof)
            bm.faces.new(rows[0])
            bm.faces.new(rows[1])
            for j in range(m):
                bm.faces.new((rows[0][j], rows[0][(j + 1) % m], rows[1][(j + 1) % m], rows[1][j]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            Q.put(bm, mat)
        for y in (-run, run):
            flange_bearing(Q, T(sx * 0.181, y, ROLL_Z) @ AX("X" if sx > 0 else "-X") @ R(90, "Z"), wide=0.022)
        for y in (-0.42, 0.0, 0.42):
            Q.put(bm_box(0.014, 0.022, 0.005, M=T(sx * 0.196, y, 0.1715)), "steeldark")
            Q.put(bm_prism([(0, 0), (0.013, 0), (0, 0.040)], -0.003, 0.003, M=T(sx * 0.188, y, 0.170) @ R(90, "X") @ S(sx, 1, 1)), "steeldark")
        for y in (-0.21, 0.21):
            arrow(Q, T(sx * 0.188, y, 0.201) @ AX("X" if sx > 0 else "-X") @ R(-90 * sx, "Z"), w=0.040, h=0.034, mat="digit")
        rivet_row(Q, (sx * 0.181, -0.50, 0.150), (sx * 0.181, 0.50, 0.150), 11, (sx, 0, 0), r=0.005)
        # trestle: sole, three legs, braces
        box(P, *sorted((sx * 0.172, sx * 0.208)), -0.470, 0.470, 0.008, 0.032, "frame")
        for yw in (-0.40, 0.0, 0.40):
            P.put(bm_box(0.058, 0.060, 0.008, M=T(sx * 0.190, yw, 0.004)), "frame")
        tops = {}
        for u in (-0.36, 0.13, 0.40):                                # world y (up ramp) of the legs
            zt = 0.675 - u - 0.100 * sqrt(2) + 0.012
            tops[u] = zt
            box(P, *sorted((sx * 0.176, sx * 0.204)), *sorted((s * (u - 0.015), s * (u + 0.015))), 0.030, zt, FRAME)
            g = [(s * (u - 0.045), zt + 0.022), (s * (u + 0.045), zt - 0.068), (s * (u + 0.015), zt - 0.090), (s * (u - 0.045), zt - 0.055)]
            plate_yz(P, g, *sorted((sx * 0.205, sx * 0.210)), "steeldark")
            for q in (-0.025, 0.005):
                hex_nut(P, "bolt", T(sx * 0.210, s * (u + q), zt - 0.018 - (q + 0.025)) @ AX("X" if sx > 0 else "-X"), af=0.012, h=0.006, washer=False)
        flat(P, (sx * 0.172, s * -0.345, 0.060), (sx * 0.172, s * 0.115, tops[0.13] - 0.070), 0.026, 0.006, (1, 0, 0), "steeldark")
        flat(P, (sx * 0.2065, s * 0.115, 0.060), (sx * 0.2065, s * -0.345, tops[0.13] - 0.030), 0.026, 0.006, (1, 0, 0), "steeldark")
        # hanger of the drive drum (axis at y 0, z 0.5)
        plate_yz(P, [(s * q, z) for q, z in ((-0.045, 0.595), (0.080, 0.470), (0.020, 0.455), (-0.045, 0.470))], *sorted((sx * 0.1765, sx * 0.1825)), "iron")
        flange_bearing(P, T(sx * 0.182, 0, AXZ) @ AX("X" if sx > 0 else "-X") @ R(90, "Z"), wide=0.028)
    Q.put(bm_box(0.352, 1.14, 0.0055, M=T(0, 0, 0.16525)), "steel")
    for y in (-0.44, 0.02, 0.44):
        Q.put(bm_box(0.356, 0.024, 0.020, M=T(0, y, 0.120)), "frame")                # ties between the two runs
    for u, z in ((-0.36, 0.42), (-0.36, 0.05), (0.13, 0.20), (0.40, 0.05)):
        box(P, -0.180, 0.180, *sorted((s * (u - 0.010), s * (u + 0.010))), z - 0.014, z + 0.014, "frame")
    flat(P, (-0.176, s * -0.36, 0.44), (0.176, s * -0.36, 0.80), 0.024, 0.006, (0, 1, 0), "steeldark")
    ob = finish(P)
    drum("FeSpin_BeltDrum", 0, AXZ, ob, r=0.0345, ends=0.196)
    for n, y in (("Front", -run), ("Back", run)):
        p = M @ Vector((0, y, ROLL_Z))
        drum("FeSpin_BeltRoller" + n, p.y, p.z, ob)
    for sx in (-1, 1):
        torque_side(ob, sx, case=False)
    return ob


def build_ramp():
    """Rampa: up one block (front end on top)."""
    return ramp("feConveyorRamp", True)


def build_down():
    """Descida: down one block."""
    return ramp("feConveyorDown", False)


# =============================================================================================== duct
DX, DZ0, DZ1, DW = 0.180, 0.140, 0.360, 0.010                        # inside of the duct (= port opening) and its wall
CASE = "paint_grey2"


def duct_ring(P, y, t=0.012, x=DX + DW, z0=DZ0 - DW, z1=DZ1 + DW, f=0.030, mat="frame", bolts=True):
    """Angle-iron flange round the duct at y."""
    for s in (-1, 1):
        box(P, *sorted((s * x, s * (x + f))), y - t / 2, y + t / 2, z0 - f, z1 + f, mat)
        box(P, -x, x, y - t / 2, y + t / 2, *sorted((z1, z1 + f) if s > 0 else (z0, z0 - f)), mat)
        if bolts:
            for z in (0.17, 0.25, 0.33):
                hex_nut(P, "bolt", T(s * (x + f * 0.55), y - t / 2, z) @ AX("-Y"), af=0.014, h=0.007, washer=False)
            for xx in (-0.12, 0, 0.12):
                hex_nut(P, "bolt", T(xx, y - t / 2, (z1 + f * 0.55) if s > 0 else (z0 - f * 0.55)) @ AX("-Y"), af=0.014, h=0.007, washer=False)


def duct_leg(P, y, hx=0.190):
    for s in (-1, 1):
        P.put(bm_box(0.070, 0.070, 0.010, M=T(s * hx, y, 0.005)), "frame")
        P.put(bm_box(0.034, 0.034, 0.110, M=T(s * hx, y, 0.063)), "frame")
        hex_nut(P, "bolt", T(s * (hx + 0.024), y - 0.024, 0.010), af=0.014, h=0.008, washer=False)
    box(P, -hx, hx, y - 0.014, y + 0.014, 0.080, 0.104, "frame")


def build_duct():
    """Duto de Esteira: closed conveyor. Trough of bolted sheet-steel sections the size of a machine port, the belt
    inside; torque shaft right across on top with a reducer and a guarded chain. Belt.cs swaps the end caps, the side
    walls / branches, the boot into a machine, the ramp onto an open belt and the hatch under a funnel."""
    materials()
    P = Part("feConveyorDuct_Base")
    o = DX + DW
    box(P, -o, o, -0.200, 0.500, DZ1, DZ1 + DW, CASE)
    box(P, -o, o, -0.200, 0.500, DZ0 - DW, DZ0, CASE)
    box(P, -0.160, 0.160, -0.200, 0.490, DZ0, DZ0 + 0.010, "rubber")
    duct_ring(P, 0.488)
    duct_ring(P, -0.194, bolts=False)
    duct_leg(P, 0.330)
    duct_leg(P, -0.150, 0.150)
    for y in (0.225, 0.260):                                                          # pressed stiffeners on the roof
        box(P, -0.17, 0.17, y - 0.006, y + 0.006, 0.368, 0.378, CASE)
    # shaft bearings on a cross plate over the roof
    for s in (-1, 1):
        box(P, *sorted((s * 0.160, s * 0.405)), -0.055, 0.055, 0.400, 0.440, "frame")
        box(P, *sorted((s * 0.160, s * 0.190)), -0.055, 0.055, 0.368, 0.402, "frame")
        plate_xz(P, [(s * 0.190, 0.402), (s * 0.330, 0.402), (s * 0.190, 0.372)][::s], -0.004, 0.004, "frame")
        bearing_stand(alongX(P, s), 0, 0.345, AXZ, 0.44, 0.06, 0.05, 0.056, "paint_green2")
    # worm reducer on the roof, chain from the shaft
    box(P, 0.020, 0.200, 0.290, 0.430, 0.368, 0.384, "frame")
    box(P, 0.040, 0.185, 0.305, 0.415, 0.384, 0.500, "paint_green2")
    P.put(bm_cyl(0.050, 0.150, 32, M=T(0.112, 0.360, 0.500) @ AX("X")), "paint_green2")
    for k in range(5):
        box(P, 0.052 + 0.027 * k, 0.058 + 0.027 * k, 0.298, 0.422, 0.392, 0.492, "paint_green2")
    P.put(bm_cyl(0.012, 0.018, 6, M=T(0.112, 0.360, 0.556)), "bolt")
    for x in (0.030, 0.193):
        for y in (0.300, 0.420):
            hex_nut(P, "bolt", T(x, y, 0.384), af=0.014, h=0.008, washer=False)
    P.put(bm_cyl(0.014, 0.05, 14, M=T(0.205, 0.360, 0.470) @ AX("X")), "steel")
    chain_case(P, 1, 0.222, 0.258, (0, AXZ), (0.360, 0.470), 0.080, 0.045)
    nameplate(P, T(0.112, 0.305, 0.440) @ R(180, "Z"), 0.07, 0.036)
    ob = finish(P)
    # end caps
    for n, y in (("B", 0.489), ("F", -0.489)):
        K = Part("FeDuctCap" + n)
        s = 1 if y > 0 else -1
        box(K, -0.186, 0.186, y - 0.006, y + 0.006, 0.134, 0.366, CASE)
        for a, b in (((-0.15, 0.165), (0.15, 0.335)), ((-0.15, 0.335), (0.15, 0.165))):
            flat(K, (a[0], y + s * 0.0045, a[1]), (b[0], y + s * 0.0045, b[1]), 0.014, 0.007, (0, 1, 0), CASE)
        K.put(bm_cyl(0.030, 0.012, 20, M=T(0, y + s * 0.004, 0.25) @ AX("Y")), "steeldark")
        finish(K, parent=ob)
    # sides
    for n, s in (("L", 1), ("R", -1)):
        x0, x1 = sorted((s * DX, s * o))
        K = Part("FeDuctWall_" + n)
        box(K, x0, x1, -0.200, 0.500, DZ0, DZ1, CASE)
        box(K, *sorted((s * (o - 0.001), s * (o + 0.007))), -0.125, 0.165, 0.165, 0.335, "steeldark")       # inspection door
        for y in (-0.125, 0.165):
            box(K, *sorted((s * o, s * (o + 0.012))), y - 0.006, y + 0.006, 0.160, 0.340, CASE)
        for z in (0.205, 0.295):
            K.put(bm_cyl(0.006, 0.040, 10, M=T(s * (o + 0.010), -0.118, z)), "steel")
        K.put(bm_box(0.012, 0.050, 0.016, M=T(s * (o + 0.012), 0.140, 0.25)), "steel")
        K.put(bm_cyl(0.011, 0.012, 12, M=T(s * (o + 0.010), 0.155, 0.25) @ AX("X")), "bolt")
        for y in (0.235, 0.330, 0.425):
            box(K, *sorted((s * o, s * (o + 0.010))), y - 0.007, y + 0.007, 0.150, 0.350, CASE)
        finish(K, parent=ob)
        K = Part("FeDuctSide_" + n)
        box(K, x0, x1, 0.180, 0.500, DZ0, DZ1, CASE)
        box(K, x0, x1, -0.200, -0.180, DZ0, DZ1, CASE)
        for y in (0.330, 0.425):
            box(K, *sorted((s * o, s * (o + 0.010))), y - 0.007, y + 0.007, 0.150, 0.350, CASE)
        G = Sub(K, R(90 * s, "Z"))                                                    # branch: a short duct out to the face
        for q in (-1, 1):
            box(G, *sorted((q * DX, q * o)), -0.500, -o + 0.001, DZ0 - DW, DZ1 + DW, CASE)
        box(G, -DX, DX, -0.500, -o + 0.001, DZ1, DZ1 + DW, CASE)
        box(G, -DX, DX, -0.500, -o + 0.001, DZ0 - DW, DZ0, CASE)
        box(G, -0.160, 0.160, -0.495, -0.150, DZ0, DZ0 + 0.0095, "rubber")
        duct_ring(G, -0.488, f=0.021, bolts=False)
        P2 = Sub(K, T(s * 0.400, 0, 0))
        for q in (-1, 1):
            P2.put(bm_box(0.060, 0.060, 0.010, M=T(0, q * 0.150, 0.005)), "frame")
            P2.put(bm_box(0.030, 0.030, 0.122, M=T(0, q * 0.150, 0.070)), "frame")
        finish(K, parent=ob)
    # front section, plain or climbing onto an open belt
    for n in ("FeDuctFront", "FeDuctRamp"):
        K = Part(n)
        for s in (-1, 1):
            box(K, *sorted((s * DX, s * o)), -0.500, -0.200, DZ0, DZ1, CASE)
        box(K, -o, o, -0.500, -0.200, DZ1, DZ1 + DW, CASE)
        box(K, -o, o, -0.500, -0.200, DZ0 - DW, DZ0, CASE)
        duct_ring(K, -0.488)
        duct_ring(K, -0.207)
        duct_leg(K, -0.350)
        for s in (-1, 1):
            for y in (-0.29, -0.40):
                box(K, *sorted((s * o, s * (o + 0.010))), y - 0.007, y + 0.007, 0.150, 0.350, CASE)
        if n == "FeDuctFront":
            box(K, -0.160, 0.160, -0.495, -0.200, DZ0, DZ0 + 0.0095, "rubber")
        else:
            K.put(loft([(-0.172, -0.205, 0.142), (0.172, -0.205, 0.142), (0.172, -0.205, 0.150), (-0.172, -0.205, 0.150)],
                       [(-0.172, -0.500, 0.186), (0.172, -0.500, 0.186), (0.172, -0.500, 0.194), (-0.172, -0.500, 0.194)]), "steel")
            K.put(loft([(-0.150, -0.500, 0.186), (0.150, -0.500, 0.186), (0.150, -0.500, 0.194), (-0.150, -0.500, 0.194)],
                       [(-0.150, -0.585, 0.183), (0.150, -0.585, 0.183), (0.150, -0.585, 0.186), (-0.150, -0.585, 0.186)]), "steel")
            K.put(bm_cyl(0.006, 0.36, 10, M=T(0, -0.478, 0.352) @ AX("X")), "steel")
            for k in range(7):                                                        # strip curtain
                K.put(bm_box(0.044, 0.004, 0.088, M=T(-0.150 + 0.050 * k, -0.478 + 0.002 * (k % 2), 0.308)), "rubber")
        finish(K, parent=ob)
    K = Part("FeDuctBoot")                                                            # rubber bellows into the machine's port
    ys = [-0.496, -0.515, -0.534, -0.553, -0.572, -0.591, -0.612]
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        ia, ib = (0, 0.008) if i % 2 == 0 else (0.008, 0)
        for s in (-1, 1):
            q = lambda y, d, w, h: [(s * (w - d - 0.006), y, -(h - d)), (s * (w - d), y, -(h - d)), (s * (w - d), y, h - d), (s * (w - d - 0.006), y, h - d)]  # noqa: E731,B023
            K.put(loft(q(a, ia, 0.177, 0.107), q(b, ib, 0.177, 0.107)), "rubber", T(0, 0, 0.25))
            q = lambda y, d, w, h: [(-(w - d), y, s * (h - d - 0.006)), (w - d, y, s * (h - d - 0.006)), (w - d, y, s * (h - d)), (-(w - d), y, s * (h - d))]  # noqa: E731,B023
            K.put(loft(q(a, ia, 0.177, 0.107), q(b, ib, 0.177, 0.107)), "rubber", T(0, 0, 0.25))
    finish(K, parent=ob)
    K = Part("FeDuctHatch")                                                           # drop tube up to the funnel
    w = 0.150
    for s in (-1, 1):
        box(K, *sorted((s * (w - 0.010), s * w)), -w, w, 0.368, 1.0, CASE)
        box(K, -w + 0.010, w - 0.010, *sorted((s * (w - 0.010), s * w)), 0.368, 1.0, CASE)
        for z, f in ((0.988, 0.030), (0.376, 0.026)):
            box(K, *sorted((s * w, s * (w + f))), -w - f, w + f, z - 0.007, z + 0.007 + (0.005 if z > 0.9 else 0), "frame")
            box(K, -w, w, *sorted((s * w, s * (w + f))), z - 0.007, z + 0.007 + (0.005 if z > 0.9 else 0), "frame")
            for q in (-0.12, 0.0, 0.12):
                hex_nut(K, "bolt", T(q, s * (w + f * 0.55), z + (-0.007 if z > 0.9 else 0.007)) @ AX("-Z" if z > 0.9 else "Z"), af=0.013, h=0.007, washer=False)
        K.put(bm_lathe([(SH_R + 0.002, 0), (0.084, 0), (0.084, 0.008), (0.070, 0.016), (SH_R + 0.002, 0.016)], 32), "iron", T(s * w, 0, AXZ) @ AX("X" if s > 0 else "-X"))
        for z in (0.66, 0.84):
            box(K, *sorted((s * w, s * (w + 0.008))), -w, w, z - 0.006, z + 0.006, CASE)
            box(K, -w, w, *sorted((s * w, s * (w + 0.008))), z - 0.006, z + 0.006, CASE)
    box(K, -0.075, 0.075, -w - 0.006, -w, 0.690, 0.810, "steeldark")                   # sight door
    box(K, -0.045, 0.045, -w - 0.009, -w - 0.004, 0.715, 0.785, "glass")
    finish(K, parent=ob)
    F = Part("FeSpin_BeltDrive")
    shaft(F, -0.47, 0.47)
    for s in (-1, 1):
        coupling(F, s, hub_len=0.050)
    F.build(origin=(0, 0, AXZ), rot=ACROSS, parent=ob)
    return ob


# =============================================================================================== stand
def leg_angle(P, a, b, s=(1, 1), w=0.040, t=0.006, mat=FRAME):
    """Leg of angle iron from a to b; the two flanges point to s (x, y)."""
    a, b = Vector(a), Vector(b)
    for q, wx, wy in (((0, w / 2), t, w), ((w / 2, 0), w, t)):
        d = Vector((s[0] * q[0], s[1] * q[1], 0))
        h = lambda p: [(p.x + i * wx / 2, p.y + j * wy / 2, p.z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # noqa: E731,B023
        P.put(loft(h(a + d), h(b + d)), mat)


def stand_foot(P, x, y):
    P.put(bm_box(0.095, 0.095, 0.012, M=T(x, y, 0.006)), "frame")
    for q in (-1, 1):
        hex_nut(P, "bolt", T(x + q * 0.033, y - q * 0.033, 0.012), af=0.018, h=0.010, stud=0.006)


def trestle(P, pts, tie_z=(0.30, 0.66), brace=True):
    """Legs from the floor to under the deck at the (x, y, foot x, foot y) points, joined by ties in that order."""
    n = len(pts)
    cx, cy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n

    def at(p, z):
        k = z / 0.965
        return Vector((p[2] + (p[0] - p[2]) * k, p[3] + (p[1] - p[3]) * k, z))
    for p in pts:
        stand_foot(P, p[2], p[3])
        s = (1 if p[0] < cx else -1, 1 if p[1] < cy else -1)
        leg_angle(P, at(p, 0.010), at(p, 0.965), s)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        for z in tie_z:
            flat(P, at(a, z), at(b, z), 0.034, 0.007, (0, 0, 1), "frame")
        if brace:
            d = (at(b, 0.5) - at(a, 0.5)).normalized().cross(Vector((0, 0, 1)))
            for q, (p0, p1) in enumerate(((a, b), (b, a))):
                o = d * (0.006 if q else -0.006)
                flat(P, at(p0, tie_z[0]) + o, at(p1, tie_z[1]) + o, 0.026, 0.006, d, "steeldark")
            c = (at(a, sum(tie_z) / 2) + at(b, sum(tie_z) / 2)) / 2
            P.put(bm_cyl(0.011, 0.026, 6, M=T(*c) @ look(d)), "bolt")


def build_stand():
    """Suporte de Esteira: steel trestle one block high that follows the belt standing on it."""
    root = group("feConveyorStand_Base")
    P = Part("FeStand_Straight")
    for s in (-1, 1):
        prof_y(P, c_profile(s, 0.168, 0.212, 0.935, 1.0, 0.007), -0.5, 0.5, FRAME)
        for y in (-0.40, 0.40):
            rivet_row(P, (s * 0.175, y, 0.968), (s * 0.175, y + 0.05, 0.968), 2, (s, 0, 0))
    for y in (-0.44, 0.0, 0.44):
        box(P, -0.170, 0.170, y - 0.016, y + 0.016, 0.940, 0.975, "frame")
    trestle(P, [(0.19, 0.30, 0.225, 0.36), (-0.19, 0.30, -0.225, 0.36), (-0.19, -0.30, -0.225, -0.36), (0.19, -0.30, 0.225, -0.36)])
    finish(P, parent=root)
    for n, sx in (("L", 1), ("R", -1)):
        P = Part("FeStand_Curve_" + n)
        arc_sweep(P, sx, [(0.5 - a, b) for a, b in c_profile(1, 0.168, 0.212, 0.935, 1.0, 0.007)], FRAME, n=12)
        arc_sweep(P, sx, [(0.5 + a, b) for a, b in c_profile(1, 0.168, 0.212, 0.935, 1.0, 0.007)], FRAME, n=20)
        for th in (4, 45, 86):
            flat(P, wp(sx, 0.330, th, 0.957), wp(sx, 0.670, th, 0.957), 0.032, 0.035, (0, 0, 1), "frame")
        pts = []
        for r, th in ((0.31, 24), (0.31, 66), (0.69, 66), (0.69, 24)):
            x, y, _ = wp(sx, r, th, 0)
            fx, fy, _ = wp(sx, 0.295 if r < 0.5 else 0.72, th, 0)
            pts.append((x, y, fx, fy))
        trestle(P, pts)
        finish(P, parent=root)
    P = Part("FeStand_Junction")
    for s in (-1, 1):
        prof_y(P, c_profile(s, 0.440, 0.484, 0.935, 1.0, 0.007), -0.484, 0.484, FRAME)
        prof_y(Sub(P, R(90, "Z")), c_profile(s, 0.440, 0.484, 0.935, 1.0, 0.007), -0.440, 0.440, FRAME)
        box(P, -0.44, 0.44, s * 0.19 - 0.016, s * 0.19 + 0.016, 0.955, 0.998, "frame")
        box(P, s * 0.19 - 0.016, s * 0.19 + 0.016, -0.44, 0.44, 0.957, 0.996, "frame")
    trestle(P, [(0.445, 0.445, 0.445, 0.445), (-0.445, 0.445, -0.445, 0.445), (-0.445, -0.445, -0.445, -0.445), (0.445, -0.445, 0.445, -0.445)])
    finish(P, parent=root)
    P = Part("FeStand_Duct")                                         # saddle plate for the duct's legs, with lips
    for y in (-0.350, -0.150, 0.330):
        box(P, -0.258, 0.258, y - 0.049, y + 0.049, 0.990, 1.0015, "tread")
        for s in (-1, 1):
            box(P, *sorted((s * 0.254, s * 0.262)), y - 0.050, y + 0.050, 0.955, 1.030, "hazard")
            plate_xz(P, [(s * 0.212, 0.945), (s * 0.254, 0.990), (s * 0.212, 0.990)][::s], y - 0.004, y + 0.004, "frame")
    finish(P, parent=root)
    return root


# =============================================================================================== special belts
def build_splitter():
    """Divisor: the belt passes a gantry with two diverter arms folded back beside it; the selector on top (a cam drum
    with a pointer, geared to the belt) shows how the items are dealt: left, ahead, right."""
    root = belt_parts(group("feBeltSplitter_Base"))
    P = Part("FeBeltExtra_Splitter")
    y0, hx = 0.300, 0.360
    portal(P, y0, hx, 0.700)
    for s in (-1, 1):                                               # swing arm folded along the guard, on its post
        xh = s * 0.300
        P.put(bm_cyl(0.011, 0.200, 14, M=T(xh, y0 - 0.052, 0.330)), "steel")
        for z in (0.250, 0.400):
            box(P, *sorted((xh - s * 0.014, s * (hx + 0.014))), y0 - 0.066, y0 - 0.016, z - 0.008, z + 0.008, "iron")
        P.put(ring(0.019, 0.0105, 0.110, 20), "steeldark", T(xh, y0 - 0.052, 0.325))
        box(P, *sorted((s * 0.262, s * 0.296)), y0 - 0.060, y0 - 0.044, 0.285, 0.365, "steeldark")
        box(P, *sorted((s * 0.252, s * 0.264)), y0 - 0.060, 0.480, 0.265, 0.385, "hazard")
        box(P, *sorted((s * 0.244, s * 0.253)), y0 - 0.056, 0.474, 0.275, 0.375, "rubber")
        P.put(bm_cyl(0.013, 0.120, 16, M=T(s * 0.262, 0.480, 0.325)), "steel")                         # nose roller
        # push rod from the selector: bell crank on the hinge pin, rod up to the box
        flat(P, (xh, y0 - 0.052, 0.436), (s * 0.236, y0 - 0.052, 0.436), 0.022, 0.008, (0, 0, 1), "steel")
        rod(P, (s * 0.240, y0 - 0.052, 0.436), (s * 0.115, y0 - 0.038, 0.735), 0.006, "steel")
        for c in ((s * 0.240, y0 - 0.052, 0.440), (s * 0.115, y0 - 0.038, 0.735)):
            ball(P, c, 0.012, "bronze", 12)
    box(P, -0.150, 0.150, y0 - 0.055, y0 + 0.055, 0.700, 0.800, "paint_green2")                         # selector box
    box(P, -0.160, 0.160, y0 - 0.065, y0 + 0.065, 0.696, 0.706, "frame")
    P.put(bm_cyl(0.100, 0.014, 40, M=T(0, y0, 0.807)), "steeldark")
    P.put(bm_cyl(0.092, 0.004, 40, M=T(0, y0, 0.815)), "dialface")
    for a in (0, 90, -90):                                          # left, ahead, right
        arrow(P, T(0, y0, 0.817) @ R(90 + a, "Z") @ T(-0.066, 0, 0), w=0.030, h=0.036, t=0.0025, mat="markblack")
    nameplate(P, T(0, y0 - 0.055, 0.752) @ R(180, "Z"), 0.10, 0.050)
    bolts_ring(P, T(0, y0, 0.814), 0.096, 6, 0.012, small=True)
    finish(P, parent=root)
    K = Part("FeSpin_x0.25_Selector")
    to = Sub(K, T(0, 0, 0) @ AX("Y"))
    to.put(bm_lathe([(0, 0), (0.030, 0), (0.030, 0.012), (0.022, 0.018), (0.022, 0.030), (0.016, 0.036), (0, 0.036)], 24), "brass")
    to.put(bm_prism([(0.020, -0.010), (0.074, -0.003), (0.080, 0), (0.074, 0.003), (0.020, 0.010)], 0.004, 0.009), "paint_red")
    to.put(bm_box(0.030, 0.012, 0.007, M=T(-0.034, 0, 0.0065)), "paint_red")
    K.build(origin=(0, y0, 0.8175), rot=UPRIGHT, parent=root, bevel=0.001)
    return root


def build_gate():
    """Portao: a barrier that drops across the belt when the signal comes: rotary magnet on the post, counterweights,
    signal lamp on top."""
    root = belt_parts(group("feBeltGate_Base"))
    P = Part("FeBeltExtra_Gantry")
    y0, hx, zp = 0.400, 0.360, 0.660          # behind the bend of the curves
    portal(P, y0, hx, 0.860)
    for s in (-1, 1):
        flange_bearing(P, T(s * (hx - 0.018), y0, zp) @ AX("-X" if s > 0 else "X") @ R(90, "Z"), r=0.013, ro=0.026, wide=0.036)
    x0 = hx + 0.018                                                 # rotary magnet, coaxial with the barrier
    P.put(bm_lathe([(0, 0), (0.054, 0), (0.058, 0.004), (0.058, 0.074), (0.054, 0.078), (0, 0.078)], 32), "paint_green2", T(x0, y0, zp) @ AX("X"))
    for k in range(4):
        P.put(ring(0.061, 0.050, 0.004, 32), "paint_green2", T(x0 + 0.016 + 0.014 * k, y0, zp) @ AX("X"))
    P.put(bm_cyl(0.030, 0.012, 24, M=T(x0 + 0.082, y0, zp) @ AX("X")), "steeldark")
    box(P, x0 - 0.002, x0 + 0.060, y0 + 0.030, y0 + 0.075, zp + 0.030, zp + 0.085, "steeldark")               # terminal box
    tube(P, [(x0 + 0.030, y0 + 0.052, zp + 0.080), (x0 + 0.030, y0 + 0.052, 0.884), (0.075, y0 + 0.020, 0.884)], 0.008, "rubber", bend=0.03, segs=10, weld=False)
    box(P, -0.080, 0.080, y0 - 0.040, y0 + 0.040, 0.860, 0.925, "steeldark")                                   # signal head
    P.put(bm_cyl(0.028, 0.012, 24, M=T(0, y0, 0.930)), "iron")
    P.put(bm_lathe([(0, 0), (0.022, 0), (0.023, 0.028), (0.016, 0.040), (0, 0.045)], 24), "lamp", T(0, y0, 0.935))
    for k in range(4):
        a = radians(45 + 90 * k)
        rod(P, (0.027 * cos(a), y0 + 0.027 * sin(a), 0.932), (0.006 * cos(a), y0 + 0.006 * sin(a), 0.985), 0.002, "steel", 6)
    nameplate(P, T(0, y0 - 0.040, 0.892) @ R(180, "Z"), 0.10, 0.044)
    for s in (-1, 1):                                               # rubber stops for the lowered barrier
        box(P, *sorted((s * 0.300, s * 0.345)), y0 + 0.014, y0 + 0.026, 0.420, 0.450, "steeldark")
        P.put(bm_cyl(0.010, 0.010, 12, M=T(s * 0.310, y0 + 0.011, 0.435) @ AX("Y")), "rubber")
    finish(P, parent=root)
    K = Part("FeLever_BeltGate")                                    # built hanging, then turned: the code adds +-35 degrees
    G = Sub(K, R(-35, "X"))
    G.put(bm_cyl(0.012, 0.700, 16, M=AX("X")), "steel")
    for s in (-1, 1):
        G.put(ring(0.024, 0.011, 0.030, 20), "steeldark", T(s * 0.200, 0, 0) @ AX("X"))
        G.put(bm_box(0.026, 0.012, 0.215, M=T(s * 0.200, 0, -0.120)), "steeldark")
        flat(G, (s * 0.200, 0, -0.215), (s * 0.150, 0, -0.262), 0.026, 0.012, (0, 1, 0), "steeldark")
        G.put(bm_box(0.012, 0.010, 0.055, M=T(s * 0.265, 0, 0.040)), "steel")
        G.put(ring(0.024, 0.011, 0.024, 20), "steeldark", T(s * 0.265, 0, 0) @ AX("X"))
        G.put(bm_cyl(0.030, 0.050, 24, M=T(s * 0.265, 0, 0.064) @ AX("X")), "iron")
    for z in (-0.262, -0.380):
        G.put(bm_box(0.336, 0.016, 0.022, M=T(0, 0, z)), "steeldark")
    n = 7
    for k in range(n):
        G.put(bm_box(0.324 / n, 0.008, 0.108, M=T(-0.162 + 0.324 * (k + 0.5) / n, 0, -0.321)), "paint_red" if k % 2 == 0 else "digit")
    G.put(bm_box(0.330, 0.012, 0.026, M=T(0, 0, -0.402)), "rubber")
    K.build(origin=(0, y0, zp), parent=root, bevel=0.0015)
    return root


SEG7 = {0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abcdfg"}


def digit(P, M, n, w=0.018, h=0.032, mat="markblack"):
    """Printed figure on the XY plane of M (up = +Y)."""
    t = 0.0042
    pos = {"a": (0, h / 2, w, t), "g": (0, 0, w, t), "d": (0, -h / 2, w, t), "f": (-w / 2, h / 4, t, h / 2), "b": (w / 2, h / 4, t, h / 2),
           "e": (-w / 2, -h / 4, t, h / 2), "c": (w / 2, -h / 4, t, h / 2)}
    for c in SEG7[n]:
        x, y, a, b = pos[c]
        P.put(bm_box(a + t * 0.6, b + t * 0.6, 0.0014, M=T(x, y, 0)), mat, M)


def build_counter():
    """Contador: a light barrier across the belt and a drum counter with its reset key."""
    root = belt_parts(group("feBeltCounter_Base"))
    P = Part("FeBeltExtra_Counter")
    y0, hx = 0.300, 0.360
    portal(P, y0, hx, 0.600)
    for s in (-1, 1):                                               # lamp on one side, eye on the other, hoods against stray light
        box(P, *sorted((s * 0.300, s * 0.345)), y0 - 0.032, y0 + 0.032, 0.262, 0.326, "steeldark")
        P.put(bm_lathe([(0.019, 0), (0.024, 0), (0.024, 0.056), (0.019, 0.056)], 24), "iron", T(s * 0.302, y0, 0.294) @ AX("-X" if s > 0 else "X"))
        P.put(bm_cyl(0.0195, 0.006, 20, M=T(s * 0.276, y0, 0.294) @ AX("X")), "lamp" if s > 0 else "glass")
        tube(P, [(s * 0.322, y0, 0.322), (s * 0.322, y0, 0.360), (s * 0.322, y0 - 0.026, 0.380), (s * 0.322, y0 - 0.026, 0.640), (s * 0.128, y0 - 0.010, 0.655)], 0.007, "rubber", bend=0.02, segs=10, weld=False)
    z0, zc = 0.600, 0.690                                           # counter: cast case, four drums behind a window
    yf = y0 - 0.065
    box(P, -0.140, 0.140, y0 - 0.055, y0 + 0.055, z0, 0.770, "paint_green2")
    box(P, -0.150, 0.150, y0 - 0.062, y0 + 0.062, z0 - 0.002, z0 + 0.012, "frame")
    P.put(bm_prism(hull([(-0.120, 0, 0.026), (0.120, 0, 0.026)]), -0.055, 0.055, M=T(0, y0, 0.766) @ R(90, "X") @ S(1, 0.6, 1)), "paint_green2")
    for q in (-1, 1):
        box(P, -0.108, 0.108, yf, yf + 0.014, zc + q * 0.031 - 0.006, zc + q * 0.031 + 0.006, "brass")
        box(P, q * 0.104 - 0.006, q * 0.104 + 0.006, yf, yf + 0.014, zc - 0.034, zc + 0.034, "brass")
    box(P, -0.100, 0.100, yf + 0.008, yf + 0.012, zc - 0.028, zc + 0.028, "soot")
    for k, n in enumerate((0, 1, 2, 8)):
        x = 0.072 - 0.048 * k                                       # seen from the front, +X is on the right hand of -Y ... mirrored
        x = -0.072 + 0.048 * k
        P.put(bm_cyl(0.034, 0.042, 28, M=T(x, yf + 0.034, zc) @ AX("X")), "digit")
        digit(P, T(x, yf - 0.0002, zc) @ R(90, "X"), n)
    P.put(bm_cyl(0.009, 0.030, 14, M=T(0.152, y0, 0.700) @ AX("X")), "steel")                                   # reset key
    P.put(bm_prism(hull([(0, -0.016, 0.011), (0, 0.016, 0.011)]), -0.003, 0.003, M=T(0.170, y0, 0.700) @ AX("X")), "brass")
    nameplate(P, T(0, y0 - 0.055, 0.632) @ R(180, "Z"), 0.10, 0.030)
    P.put(bm_cyl(0.014, 0.014, 16, M=T(0.112, y0, 0.788)), "iron")
    P.put(bm_lathe([(0, 0), (0.012, 0), (0.012, 0.016), (0.008, 0.022), (0, 0.024)], 18), "lamp", T(0.112, y0, 0.794))
    finish(P, parent=root)
    return root


def build_tunnel():
    """Tunel seletor: a riveted hood over the belt; two sieve boxes on the roof hold the samples of what goes left and
    right, the sides stay open where the items leave."""
    root = belt_parts(group("feBeltTunnel_Base"))
    P = Part("FeBeltExtra_Tunnel")
    hx, z1 = 0.300, 0.590
    for sy in (-1, 1):
        for s in (-1, 1):
            P.put(bm_box(0.066, 0.066, 0.010, M=T(s * hx, sy * 0.445, 0.005)), "frame")
            hex_nut(P, "bolt", T(s * (hx + 0.022), sy * 0.425, 0.010), af=0.013, h=0.008, washer=False)
            x0, x1 = sorted((s * (hx - 0.018), s * (hx + 0.018)))
            box(P, x0, x1, sy * 0.445 - 0.018, sy * 0.445 + 0.018, 0.010, z1, FRAME)
            # fixed side sheets beside the way out
            a, b = sorted((sy * 0.430, sy * 0.255))
            box(P, *sorted((s * (hx - 0.003), s * (hx + 0.003))), a, b, 0.262, z1, GUARD)
            rivet_row(P, (s * (hx + 0.003), sy * 0.268, 0.29), (s * (hx + 0.003), sy * 0.268, 0.56), 6, (s, 0, 0), r=0.006)
        y = sy * 0.445                                              # end plate with its opening, strip curtain
        box(P, -hx + 0.018, hx - 0.018, y - 0.012, y + 0.012, 0.485, z1, FRAME)
        for s in (-1, 1):
            plate_xz(P, [(s * 0.284, 0.486), (s * 0.215, 0.486), (s * 0.284, 0.400)][::-s], y - 0.004, y + 0.004, FRAME)
        P.put(bm_cyl(0.006, 0.500, 10, M=T(0, y + sy * 0.0165, 0.492) @ AX("X")), "steel")
        for k in range(7):
            P.put(bm_box(0.058, 0.004, 0.110, M=T(-0.198 + 0.066 * k, y + sy * (0.0175 + 0.003 * (k % 2)), 0.438) @ R(sy * -4, "X")), "rubber")
        hazard_edge(P, -0.262, 0.262, y + sy * 0.0135, 0.545, h=0.040, t=0.003)
    # roof: folded sheet with a raised rib over each opening
    roof = [(-0.330, z1), (0.330, z1), (0.330, z1 + 0.012), (0.270, z1 + 0.030), (-0.270, z1 + 0.030), (-0.330, z1 + 0.012)]
    prof_y(P, roof, -0.480, 0.480, GUARD)
    for y in (-0.455, -0.235, 0.235, 0.455):
        P.put(bm_box(0.545, 0.022, 0.008, M=T(0, y, z1 + 0.033)), FRAME)
        rivet_row(P, (-0.25, y, z1 + 0.037), (0.25, y, z1 + 0.037), 9, (0, 0, 1), r=0.005)
    for s in (-1, 1):                                               # lintel over the way out, with the direction
        box(P, *sorted((s * (hx - 0.004), s * (hx + 0.016))), -0.430, 0.430, 0.566, z1, FRAME)
        xs = s * 0.140                                              # sieve box
        box(P, xs - 0.085, xs + 0.085, -0.095, 0.095, z1 + 0.030, z1 + 0.150, "paint_green2")
        box(P, xs - 0.092, xs + 0.092, -0.102, 0.102, z1 + 0.144, z1 + 0.158, "paint_green2")
        f = Sub(P, T(xs, -0.095, z1 + 0.092))
        for q in (-1, 1):
            box(f, -0.064, 0.064, -0.010, 0.002, q * 0.040 - 0.006, q * 0.040 + 0.006, "brass")
            box(f, q * 0.060 - 0.006, q * 0.060 + 0.006, -0.010, 0.002, -0.046, 0.046, "brass")
        box(f, -0.056, 0.056, -0.004, 0.002, -0.036, 0.036, "soot")
        for q in range(5):                                          # sieve bars
            f.put(bm_cyl(0.0028, 0.074, 8, M=T(-0.040 + 0.020 * q, -0.006, 0)), "steel")
        for q in range(3):
            f.put(bm_cyl(0.0024, 0.114, 8, M=T(0, -0.0055, -0.020 + 0.020 * q) @ AX("X")), "steel")
        out = Sub(P, T(s * 0.225, 0, z1 + 0.092) @ (AX("X") if s > 0 else AX("-X")))
        out.put(bm_cyl(0.034, 0.006, 24), "steeldark")              # setting knob
        out.put(bm_lathe([(0, 0), (0.022, 0), (0.020, 0.022), (0, 0.024)], 20), "bronze")
        arrow(P, T(xs, 0.0, z1 + 0.158) @ R(180 if s > 0 else 0, "Z"), w=0.080, h=0.080, t=0.003, mat="digit")
        for q in (-0.08, 0.08):
            hex_nut(P, "bolt", T(xs + s * 0.076, q, z1 + 0.158), af=0.012, h=0.006, washer=False)
    tube(P, [(-0.055, 0.04, z1 + 0.09), (0.0, 0.04, z1 + 0.09), (0.055, 0.04, z1 + 0.09)], 0.012, "pipe", segs=12, weld=False)
    finish(P, parent=root)
    return root


BUILDERS = {"feConveyor": build_conveyor, "feConveyorRamp": build_ramp, "feConveyorDown": build_down, "feConveyorDuct": build_duct,
            "feConveyorStand": build_stand, "feBeltSplitter": build_splitter, "feBeltGate": build_gate, "feBeltCounter": build_counter,
            "feBeltTunnel": build_tunnel}

# what each preview hides (regular expression on the part names): a model holds every look of the belt at once
_ALL = "Curve|Merge|Junction|BeltDrive|BeltEnd"
_V, _H = (-1.25, -1.9, 1.05), (1.35, 1.7, 0.9)
_BELT = {"front": (_V, "Curve|Merge|Junction|Drive_R"), "back": (_H, _ALL)}
LOOKS = {k: _BELT for k in ("feBeltSplitter", "feBeltGate", "feBeltCounter", "feBeltTunnel")}
LOOKS["feConveyor"] = dict(_BELT, curve=(_V, "BeltBed|Roller|FeRail|SetR|Rail_R|Set_R|Merge|Junction|Drive|End"),
                           split=(_V, "FeRail_R|CurveRail|MergeRail|Set_L|Merge_L|Junction|Drive|End"))
LOOKS["feConveyorDuct"] = {"front": (_V, "Side|Boot|Ramp|Hatch|CapF"), "back": (_H, "Side_R|Wall_L|CapB|Boot|Front"), "ramp": (_V, "Side_L|Wall_R|Boot|Front|CapF")}
LOOKS["feConveyorStand"] = {"front": (_V, "Curve|Junction"), "curve": (_V, "Straight|Duct|Junction|_R"), "junction": (_V, "Straight|Duct|Curve")}

BELT_NAMES = ["FeBeltBed", "FeSpin_BeltRollerFront", "FeSpin_BeltRollerBack", "FeRail_L", "FeRail_R", "FeBeltEnd", "FeCurveSet_L", "FeCurveSet_R",
              "FeCurveRail_L", "FeCurveRail_R", "FeMerge_L", "FeMerge_R", "FeMergeRail_L", "FeMergeRail_R", "FeJunction", "FeJunctionPosts",
              "FeBeltDrive_L", "FeBeltDrive_R", "FeSpin_BeltDrive_L", "FeSpin_BeltDrive_R"]
SIDES = [("shaft +X", (0.5, 0, AXZ), (1, 0, 0), 0.06), ("shaft -X", (-0.5, 0, AXZ), (-1, 0, 0), 0.06)]
_OKB = [("Roller", "static", None), ("BeltDrive", "static", lambda p: abs(p.x) < 0.40 and math.hypot(p.y, p.z - AXZ) < 0.09)]


def _belt(extra=(), ok=()):
    return dict(names=BELT_NAMES + list(extra), ports=SIDES, ok=_OKB + list(ok))


SPEC = {
    "feConveyor": _belt(),
    "feBeltSplitter": _belt(["FeBeltExtra_Splitter", "FeSpin_x0.25_Selector"], [("Selector", "static", lambda p: abs(p.x) < 0.032 and p.z < 0.819)]),
    "feBeltGate": _belt(["FeBeltExtra_Gantry", "FeLever_BeltGate"], [("Lever", "static", lambda p: abs(p.x) > 0.30 and math.hypot(p.y - 0.4, p.z - 0.66) < 0.03)]),
    "feBeltCounter": _belt(["FeBeltExtra_Counter"]),
    "feBeltTunnel": _belt(["FeBeltExtra_Tunnel"]),
    "feConveyorDuct": dict(names=["FeDuctCapF", "FeDuctCapB", "FeDuctWall_L", "FeDuctWall_R", "FeDuctSide_L", "FeDuctSide_R", "FeDuctBoot", "FeDuctRamp",
                                  "FeDuctHatch", "FeDuctFront", "FeSpin_BeltDrive"], ports=SIDES, free="Boot|Ramp",
                           ok=[("BeltDrive", "static", lambda p: math.hypot(p.y, p.z - AXZ) < 0.09)]),
    "feConveyorStand": dict(names=["FeStand_Straight", "FeStand_Curve_L", "FeStand_Curve_R", "FeStand_Junction", "FeStand_Duct"], cells=(-.5, .5, -.5, .5, 0, 1.03)),
}
for _n in ("feConveyorRamp", "feConveyorDown"):
    SPEC[_n] = dict(names=["FeSpin_BeltRollerFront", "FeSpin_BeltRollerBack", "FeBeltDrive_L", "FeBeltDrive_R", "FeSpin_BeltDrive_L", "FeSpin_BeltDrive_R"],
                    ports=SIDES, cells=(-.5, .5, -.53, .53, 0, 1.265), ok=_OKB + [("BeltDrum", "static|BeltDrive", None)])


if __name__ == "__main__":
    run(BUILDERS, "Art/feHD2/build_belts.py", LOOKS)
