"""Shared parts of the "Bancadas e oficinas" batch (build_shops.py / build_shops2.py): benches, tools, the drive from
the motor socket and the kinematic links, on top of belt_common.py.

Where the torque comes in (PowerGate.SocketPos): the cell behind the machine, lowest layer, middle column, the left of
the two for an even width. In Blender that is y = +0.5, z = 0.5 and x = +0.5 for a machine 2 wide, x = 0 for 1 or 3.
What moves (KineticSpinner.cs reads the same names on machines as on engines): FeSpin_* turn about their local +Y;
FeCrankPin/FeCrosshead/FeConrod_n and FeRock_n ride on the FeSpin part named *Crank*. FePiston_* is not used: two
scripts write it at once on a machine (KineticSpinner +-0.12, MachineVisual 0..-0.30).
A part that turns the other way is built on the opposite axis AND named Rev: KineticSpinner needs the name,
MachineVisual the axis.
"""
from belt_common import *  # noqa: F401,F403
from belt_common import B, W, E, C, Sub, alongX, finish, hull  # noqa: F401
import belt_common as BC

ALONG_X, UPRIGHT, FLIP = (0, 0, -90), (90, 0, 0), (0, 0, 180)


def materials():
    BC.materials()
    M = B.MATS
    if "sh_ready" in M:
        return
    M["leather"] = C.mat_grimy("feSH_Leather", (0.150, 0.068, 0.030), (0.050, 0.022, 0.010), 90.0)
    M["cloth"] = C.mat_grimy("feSH_Cloth", (0.400, 0.360, 0.270), (0.230, 0.190, 0.130), 260.0)
    M["clothblue"] = C.mat_grimy("feSH_ClothBlue", (0.055, 0.085, 0.130), (0.022, 0.034, 0.052), 260.0)
    M["concrete"] = C.mat_grimy("feSH_Concrete", (0.330, 0.320, 0.295), (0.170, 0.160, 0.145), 55.0)
    M["paper"] = C.mat_grimy("feSH_Paper", (0.420, 0.350, 0.240), (0.210, 0.165, 0.105), 70.0)
    M["bark"] = C.mat_grimy("feSH_Bark", (0.095, 0.060, 0.036), (0.024, 0.016, 0.011), 55.0)
    M["sawdust"] = C.mat_grimy("feSH_Sawdust", (0.420, 0.270, 0.130), (0.270, 0.160, 0.075), 190.0)
    M["ware"] = W.mat_glazed("feSH_LabGlass", (0.300, 0.400, 0.390), 0.08)
    M["amber"] = W.mat_glazed("feSH_AmberGlass", (0.170, 0.055, 0.010), 0.08)
    M["fluid_g"] = W.mat_glazed("feSH_FluidGreen", (0.080, 0.230, 0.050), 0.10)
    M["fluid_r"] = W.mat_glazed("feSH_FluidRed", (0.260, 0.030, 0.018), 0.10)
    M["enamel"] = W.mat_glazed("feSH_Enamel", (0.520, 0.500, 0.440), 0.22)
    M["pcb"] = W.mat_glazed("feSH_Circuit", (0.012, 0.085, 0.035), 0.35)
    M["screen"] = W.mat_glazed("feSH_Screen", (0.012, 0.050, 0.030), 0.10)
    M["trace"] = B.mat_paint_flat("feSH_Trace", (0.150, 0.800, 0.280), 0.4)
    M["sh_ready"] = M["steel"]


def wall(x, y, z):
    """Frame of a vertical face looking to the front: X right, Y up, Z towards the viewer (-Y)."""
    return T(x, y, z) @ R(90, "X")


def spin(name, P, at, rot=(0, 0, 0), parent=None, bevel=0.0015):
    """Turning part whose geometry was written in world axes round its pivot."""
    if any(rot):
        to_local(P, (0, 0, 0), rot)
    return P.build(origin=at, rot=rot, parent=parent, bevel=bevel)


# ------------------------------------------------------------------------------------------- drive
def drive(ob, x, y0, extra=None, name="FeSpin_DriveShaft", collar=None):
    """Shaft from the motor socket: coupling half on the block's back face, shaft to y0. extra(P) adds pulleys, gears."""
    F = Part(name)
    shaft(F, y0, 0.47)
    coupling(F, 1, hub_len=0.050)
    if collar is not None:
        F.put(ring(0.072, 0.05, 0.018, 28), "steeldark", T(0, collar, 0) @ AX("Y"))
    if extra:
        extra(F)
    return F.build(origin=(x, 0, AXZ), parent=ob)


def belt_guard(P, c0, r0, c1, r1, y0, y1, mat="paint_yellow_guard", bars="front"):
    """Sheet guard over a belt in the XZ plane, open on both faces: rim band, and bars across the
    front or the back, none where a shaft passes."""
    out = hull([(*c0, r0 + 0.028), (*c1, r1 + 0.028)], 20)
    inn = hull([(*c0, r0 + 0.022), (*c1, r1 + 0.022)], 20)
    n = min(len(out), len(inn))
    if len(out) == len(inn):
        bm = bmesh.new()
        rows = [[bm.verts.new((p[0], y, p[1])) for p, y in ((o, y0), (o, y1), (i, y1), (i, y0))] for o, i in zip(out, inn)]
        for k in range(n):
            a, b = rows[k], rows[(k + 1) % n]
            for j in range(4):
                bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        P.put(bm, mat)
    a, b = Vector((c0[0], 0, c0[1])), Vector((c1[0], 0, c1[1]))
    d = (b - a).normalized()
    q = Vector((-d.z, 0, d.x))
    L = (b - a).length
    k = max(2, int(L / 0.075))
    for i in range(k + 1):                                                          # bars over the front
        t = i / k
        if min(t, 1 - t) * L < 0.085:
            continue
        r = r0 + (r1 - r0) * t + 0.025
        p = a + (b - a) * t + Vector((0, y0 + 0.004 if bars == "front" else y1 - 0.004, 0))
        rod(P, p - q * r, p + q * r, 0.0045, mat, 8)
    return out


def bevel_box(P, x, y, z, s=0.100, mat="paint_green2", side=1):
    """Closed right-angle gear box: shaft in along Y from the back, out along X on `side`."""
    P.put(bm_box(2 * s, 2 * s, 2 * s, M=T(x, y, z)), mat)
    bearing_cap(P, y + s, 1, zc=z, x=x, ro=0.088, mat=mat)
    G = alongX(P, side, x, y, 0)
    bearing_cap(G, s, 1, zc=z, ro=0.088, mat=mat, nipple=False)
    for d, M in (("X" if side < 0 else "-X", T(x - side * s, y, z)), ("-Y", T(x, y - s, z)), ("Z", T(x, y, z + s))):
        P.put(bm_lathe([(0, 0), (s * 0.78, 0), (s * 0.78, 0.010), (s * 0.45, 0.018), (0, 0.018)], 28), mat, M @ AX(d))
        bolts_ring(P, M @ AX(d) @ T(0, 0, 0.012), s * 0.64, 6, 0.013, small=True)
    hex_nut(P, "brass", T(x + s * 0.5, y - s, z - s * 0.72) @ AX("-Y"), af=0.018, h=0.010)


def rock(ob, n, pivot, pin, end, beam, rod_geo, rot=ALONG_X):
    """Contract of KineticSpinner's rocker: FeRock_n (pivot, swings about its local Y), FeRockPin_n on the crank,
    FeRockEnd_n on the beam, FeRockRod_n (pivot at the crank pin). beam/rod_geo write world axes round their pivot."""
    G = Part("FeRock_%d" % n)
    beam(G)
    spin(None, G, pivot, rot, ob)
    empty("FeRockPin_%d" % n, tuple(pin), parent=ob)
    empty("FeRockEnd_%d" % n, tuple(end), parent=ob)
    K = Part("FeRockRod_%d" % n)
    rod_geo(K, Vector(end) - Vector(pin))
    spin(None, K, pin, rot, ob)


# ------------------------------------------------------------------------------------------- benches
def bench(P, x0, x1, y0, y1, z, top="wood", shelf=0.20, frame="frame", n=5, legs=None, t=0.045, apron=True):
    """Work bench: angle-iron legs on foot plates, rails, plank (or plate) top, board shelf. legs: x of the leg pairs."""
    legs = legs or (x0 + 0.035, x1 - 0.035)
    for x in legs:
        sx = 1 if x < (x0 + x1) / 2 else -1
        for y, sy in ((y0 + 0.030, 1), (y1 - 0.030, -1)):
            P.put(bm_box(0.085, 0.085, 0.010, M=T(x + sx * 0.012, y + sy * 0.012, 0.005)), frame)
            nut(P, (x + sx * 0.034, y + sy * 0.034, 0.010), af=0.016, h=0.009)
            P.put(bm_box(0.050, 0.007, z - t - 0.008, M=T(x + sx * 0.012, y - sy * 0.010, (z - t + 0.008) / 2)), frame)
            P.put(bm_box(0.007, 0.050, z - t - 0.008, M=T(x - sx * 0.010, y + sy * 0.012, (z - t + 0.008) / 2)), frame)
    if apron:
        for y, s in ((y0 + 0.012, -1), (y1 - 0.012, 1)):
            box(P, x0 + 0.010, x1 - 0.010, y - 0.004, y + 0.004, z - t - 0.075, z - t + 0.002, frame)
            rivet_row(P, (x0 + 0.04, y + s * 0.004, z - t - 0.040), (x1 - 0.04, y + s * 0.004, z - t - 0.040), int((x1 - x0) / 0.11), (0, s, 0), r=0.006)
        for x in (x0 + 0.012, x1 - 0.012):
            box(P, x - 0.004, x + 0.004, y0 + 0.012, y1 - 0.012, z - t - 0.075, z - t + 0.002, frame)
    if top == "wood":
        w = (y1 - y0) / n
        for k in range(n):
            wood(P, bm_box(x1 - x0, w - 0.004, t), T((x0 + x1) / 2, y0 + w * (k + 0.5), z - t / 2), axis="X")
            for x in legs:
                P.put(bm_cyl(0.007, 0.003, 12, M=T(x, y0 + w * (k + 0.5), z + 0.0005)), "bolt")
    else:
        box(P, x0, x1, y0, y1, z - 0.014, z, top)
        box(P, x0, x1, y0, y0 + 0.012, z - t, z - 0.013, top)
        box(P, x0, x1, y1 - 0.012, y1, z - t, z - 0.013, top)
        for x in legs:
            box(P, x - 0.020, x + 0.020, y0 + 0.010, y1 - 0.010, z - t - 0.002, z - 0.013, frame)
    if shelf:
        for y in (y0 + 0.034, y1 - 0.034):
            box(P, legs[0] - 0.012, legs[-1] + 0.012, y - 0.013, y + 0.013, shelf - 0.040, shelf - 0.018, frame)
        w = (y1 - y0 - 0.06) / 4
        for k in range(4):
            wood(P, bm_box(legs[-1] - legs[0] - 0.050, w - 0.006, 0.020), T((legs[0] + legs[-1]) / 2, y0 + 0.030 + w * (k + 0.5), shelf - 0.009), axis="X")


def nut(P, p, d="Z", af=0.016, h=0.009):
    hex_nut(P, "bolt", T(*p) @ AX(d), af=af, h=h, washer=False)


def drawers(P, x0, x1, y0, y1, z0, z1, n, mat="paint_grey2"):
    """Steel drawer cabinet: carcass, n fronts with cup handles and label frames."""
    box(P, x0, x1, y0 + 0.012, y1, z0, z1, mat)
    h = (z1 - z0) / n
    for k in range(n):
        a, b = z0 + h * k + 0.006, z0 + h * (k + 1) - 0.006
        box(P, x0 + 0.008, x1 - 0.008, y0, y0 + 0.014, a, b, mat)
        x, z = (x0 + x1) / 2, (a + b) / 2
        w = min(0.050, (x1 - x0) * 0.24)
        P.put(bm_prism([(-0.014, 0), (0.010, 0), (0.010, 0.006), (0, 0.018), (-0.014, 0.018)], -w, w, M=T(x, y0, z) @ Matrix(((0, 0, 1, 0), (0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))), "steeldark")
        if h > 0.07:
            box(P, x - w * 0.8, x + w * 0.8, y0 - 0.003, y0 + 0.001, z + 0.018, z + 0.036, "paper")


def bins(P, x0, y, z, n, w=0.110, d=0.150, h=0.085, mats=("paint_red", "paint_blue", "paint_yellow"), fill=True):
    """Row of open-front parts bins on a shelf; y = front."""
    for i in range(n):
        x, m = x0 + w * (i + 0.5), mats[i % len(mats)]
        a, b = x - w / 2 + 0.004, x + w / 2 - 0.004
        box(P, a, b, y, y + d, z, z + 0.005, m)
        for s in (a + 0.002, b - 0.002):
            plate_yz(P, [(y, z), (y + d, z), (y + d, z + h), (y + d * 0.35, z + h), (y, z + h * 0.5)], s - 0.002, s + 0.002, m)
        box(P, a, b, y + d - 0.004, y + d, z, z + h, m)
        box(P, a, b, y, y + 0.004, z, z + h * 0.5, m)
        if fill:
            for k in range(5):
                q = T(x + 0.024 * ((k % 3) - 1), y + 0.035 + 0.040 * (k // 3) + 0.012 * (k % 2), z + 0.012 + 0.005 * (k % 2)) @ R(37 * k + 20 * i, "Z") @ R(24 * k, "X")
                g = [ring(0.015, 0.007, 0.014, 6), bm_cyl(0.0065, 0.050, 10, M=AX("X")), ring(0.017, 0.009, 0.008, 18)][(i + k // 4) % 3]
                P.put(g, ("steeldark", "bronze", "steel")[(i + k) % 3], q)


def pegboard(P, x0, x1, y, z0, z1, mat="paint_green2", posts=True, foot=None):
    """Tool wall: sheet in an angle frame, front at y; posts go down to z = foot."""
    box(P, x0, x1, y, y + 0.008, z0, z1, mat)
    for z in (z0, z1 - 0.024):
        box(P, x0 - 0.010, x1 + 0.010, y - 0.006, y + 0.020, z, z + 0.024, "frame")
    for x in (x0 - 0.010, x1 - 0.014):
        box(P, x, x + 0.024, y - 0.005, y + 0.024, z0 if foot is None else foot, z1, "frame")
    if hi():
        nx, nz = int((x1 - x0 - 0.08) / 0.050), int((z1 - z0 - 0.09) / 0.050)
        for i in range(nx + 1):
            for j in range(nz + 1):
                P.put(bm_cyl(0.0045, 0.0020, 8, M=T(x0 + 0.04 + 0.05 * i, y - 0.0002, z0 + 0.05 + 0.05 * j) @ AX("Y")), "soot")


# ------------------------------------------------------------------------------------------- hand tools on a wall frame
def hook(P, M):
    P.put(bm_cyl(0.0035, 0.030, 8, M=T(0, 0, 0.013)), "steel", M)
    P.put(bm_cyl(0.0035, 0.016, 8, M=T(0, 0.006, 0.027) @ AX("Y")), "steel", M)


def hammer(P, M, L=0.240):
    wood(P, bm_lathe([(0, -L), (0.010, -L), (0.0125, -L * 0.8), (0.008, -L * 0.35), (0.009, 0.012), (0, 0.012)], 14), M @ T(0, 0, 0.018) @ AX("Y"))
    P.put(bm_box(0.060, 0.026, 0.026, M=T(0.008, 0, 0.018)), "steeldark", M)
    P.put(bm_cyl(0.016, 0.022, 16, M=T(0.045, 0, 0.018) @ AX("X")), "steel", M)
    P.put(bm_prism([(-0.022, -0.012), (-0.022, 0.012), (-0.058, 0.003), (-0.058, -0.003)], 0.006, 0.030), "steeldark", M)


def spanner(P, M, L=0.200, s=1.0, mat="steel"):
    P.put(bm_box(0.014 * s, L, 0.006, M=T(0, -L / 2, 0.006)), mat, M)
    P.put(ring(0.017 * s, 0.009 * s, 0.009, 20), mat, M @ T(0, 0, 0.007))
    P.put(bm_prism([(-0.018 * s, 0), (-0.008 * s, -0.018 * s), (0.008 * s, -0.018 * s), (0.018 * s, 0), (0.016 * s, 0.018 * s), (0.008 * s, 0.018 * s), (0.008 * s, 0.002),
                    (-0.008 * s, 0.002), (-0.008 * s, 0.018 * s), (-0.016 * s, 0.018 * s)], 0.002, 0.011), mat, M @ T(0, -L - 0.004, 0) @ R(195, "Z"))


def driver(P, M, L=0.180, mat="paint_red"):
    G = M @ T(0, 0, 0.014) @ AX("-Y")
    P.put(bm_lathe([(0, 0), (0.010, 0.002), (0.013, 0.020), (0.012, 0.070), (0.007, 0.080), (0, 0.080)], 10), mat, G)
    P.put(bm_cyl(0.0035, L - 0.080, 10, M=T(0, 0, (L + 0.076) / 2)), "steel", G)
    P.put(bm_box(0.009, 0.0025, 0.016, M=T(0, 0, L)), "steel", G)


def pliers(P, M, mat="paint_red"):
    for s in (-1, 1):
        flat(P, M @ Vector((s * 0.020, -0.130, 0.008)), M @ Vector((-s * 0.004, 0.010, 0.008)), 0.011, 0.008, M.to_3x3() @ Vector((0, 0, 1)), mat)
        flat(P, M @ Vector((-s * 0.005, 0.0, 0.008)), M @ Vector((-s * 0.004, 0.045, 0.008)), 0.010, 0.010, M.to_3x3() @ Vector((0, 0, 1)), "steeldark")
    P.put(bm_cyl(0.011, 0.016, 14, M=T(0, 0.004, 0.008)), "steeldark", M)


def handsaw(P, M):
    P.put(bm_prism([(0, -0.045), (0, 0.045), (-0.330, 0.012), (-0.330, -0.030)], 0.005, 0.008), "steel", M)
    P.put(bm_prism([(-0.010, -0.050), (0.060, -0.055), (0.085, 0.030), (0.050, 0.052), (-0.010, 0.050)], 0.001, 0.021), "leather", M)
    P.put(bm_cyl(0.016, 0.001, 16, M=T(0.040, 0, 0.0212)), "soot", M)


def hang(P, x, y, z, what, gap=0.075):
    """Row of tools on the wall y (front face), left to right from x; what = string of h s w d p."""
    for k, c in enumerate(what):
        M = wall(x + gap * k, y, z)
        hook(P, M @ T(0, -0.010 if c in "hs" else 0.0, 0))
        {"h": hammer, "w": spanner, "d": driver, "p": pliers, "S": lambda P, M: spanner(P, M, 0.150, 0.8),
         "D": lambda P, M: driver(P, M, 0.150, "paint_yellow")}[c](P, M)


def vise(P, x, y, z, a=0.0, s=1.0):
    """Bench vise, jaws across X, screw towards -Y (turned by a)."""
    M = T(x, y, z) @ R(a, "Z") @ S(s, s, s)
    P.put(bm_lathe([(0, 0), (0.075, 0), (0.075, 0.014), (0.052, 0.022), (0.048, 0.040), (0, 0.040)], 28), "paint_blue", M)
    for k in range(3):
        hex_nut(P, "bolt", M @ R(120 * k + 90, "Z") @ T(0.064, 0, 0.014), af=0.016, h=0.009, washer=False)
    P.put(bm_box(0.075, 0.150, 0.050, M=T(0, 0.010, 0.062)), "paint_blue", M)
    P.put(bm_prism([(0.000, 0.080), (0.075, 0.080), (0.075, 0.105), (0.040, 0.140), (0.000, 0.140)], -0.060, 0.060, M=YZ(0)), "paint_blue", M)       # fixed jaw with anvil
    P.put(bm_prism([(-0.030, 0.140), (-0.030, 0.060), (-0.085, 0.060), (-0.085, 0.085), (-0.058, 0.140)], -0.060, 0.060, M=YZ(0)), "paint_blue", M)
    for y0, y1 in ((-0.030, -0.022), (-0.004, 0.002)):
        P.put(bm_box(0.122, y1 - y0, 0.034, M=T(0, (y0 + y1) / 2, 0.124)), "steel", M)
    P.put(bm_cyl(0.012, 0.130, 18, M=T(0, -0.110, 0.074) @ AX("Y")), "steel", M)
    P.put(bm_cyl(0.017, 0.022, 18, M=T(0, -0.170, 0.074) @ AX("Y")), "steeldark", M)
    P.put(bm_cyl(0.0055, 0.150, 12, M=T(0.010, -0.170, 0.074) @ R(35, "Y") @ AX("X")), "steel", M)
    for q in (-1, 1):
        P.put(bm_cyl(0.009, 0.010, 12, M=T(0.010, -0.170, 0.074) @ R(35, "Y") @ T(q * 0.075, 0, 0) @ AX("X")), "steel", M)


def lamp(P, base, elbow, head, aim=(0, 0, -1), mat="paint_green2"):
    """Jointed work lamp: clamp foot, two arms with a spring, conical shade."""
    base, elbow, head = Vector(base), Vector(elbow), Vector(head)
    P.put(bm_lathe([(0, 0), (0.040, 0), (0.040, 0.010), (0.016, 0.018), (0.014, 0.040), (0, 0.040)], 24), "steeldark", T(*base))
    a = base + Vector((0, 0, 0.036))
    for p, q in ((a, elbow), (elbow, head)):
        rod(P, p, q, 0.0065, "steel", 12)
    for p in (a, elbow, head):
        P.put(bm_cyl(0.013, 0.026, 16, M=T(*p) @ AX("X")), "steeldark")
    M = T(*head) @ look(aim)
    P.put(bm_lathe([(0.0, -0.022), (0.022, -0.020), (0.026, 0.020), (0.062, 0.075), (0.066, 0.078), (0.060, 0.078), (0.022, 0.024), (0, 0.022)], 32), mat, M)
    P.put(bm_lathe([(0, 0.020), (0.012, 0.024), (0.022, 0.044), (0.018, 0.060), (0, 0.066)], 20), "enamel", M)


def can(P, x, y, z, r=0.035, h=0.090, mat="paint_red", label="paper"):
    P.put(bm_lathe([(0, 0), (r, 0), (r + 0.002, 0.003), (r, 0.006), (r, h - 0.006), (r + 0.002, h - 0.003), (r - 0.002, h), (r - 0.004, h - 0.004), (0, h - 0.004)], 28), mat, T(x, y, z))
    if label:
        P.put(bm_lathe([(r - 0.002, h * 0.25), (r + 0.001, h * 0.25), (r + 0.001, h * 0.72), (r - 0.002, h * 0.72)], 28), label, T(x, y, z))


def bottle(P, x, y, z, r=0.030, h=0.140, mat="amber", cap="markblack", label=True):
    P.put(bm_lathe([(0, 0), (r * 0.94, 0), (r, 0.005), (r, h * 0.60), (r * 0.72, h * 0.74), (r * 0.36, h * 0.80), (r * 0.36, h * 0.90), (0, h * 0.90)], 24), mat, T(x, y, z))
    P.put(bm_lathe([(0, h * 0.88), (r * 0.46, h * 0.88), (r * 0.46, h), (0, h)], 16), cap, T(x, y, z))
    if label:
        P.put(bm_lathe([(r - 0.002, h * 0.15), (r + 0.0008, h * 0.15), (r + 0.0008, h * 0.50), (r - 0.002, h * 0.50)], 24), "paper", T(x, y, z))


def crate(P, x0, x1, y0, y1, z, h, slats=3):
    """Open wooden crate."""
    t = 0.014
    g = h / slats
    wood(P, bm_box(x1 - x0 - 0.002, y1 - y0 - 0.002, t), T((x0 + x1) / 2, (y0 + y1) / 2, z + t / 2), axis="X")
    for k in range(slats):
        zc = z + g * (k + 0.5)
        for y in (y0 + t / 2, y1 - t / 2):
            wood(P, bm_box(x1 - x0, t, g - 0.008), T((x0 + x1) / 2, y, zc), axis="X")
        for x in (x0 + t / 2, x1 - t / 2):
            wood(P, bm_box(t, y1 - y0 - 2 * t + 0.002, g - 0.008), T(x, (y0 + y1) / 2, zc), axis="Y")
    for x in (x0 + t + 0.010, x1 - t - 0.010):
        for y in (y0 + t + 0.010, y1 - t - 0.010):
            wood(P, bm_box(0.022, 0.022, h - 0.004), T(x, y, z + h / 2 + 0.001))


def rifle(P, M, scope=False):
    """Bolt-action rifle, 0.78 long, muzzle towards +X, sights up +Z, bore line on X."""
    P.put(bm_cyl(0.0085, 0.420, 16, r2=0.0070, M=T(0.290, 0, 0) @ AX("X")), "steeldark", M)
    P.put(bm_box(0.170, 0.024, 0.026, M=T(0.0, 0, 0.001)), "steeldark", M)
    P.put(bm_cyl(0.0125, 0.110, 16, M=T(-0.060, 0, 0.004) @ AX("X")), "steel", M)
    rod(P, M @ Vector((-0.095, 0, 0.004)), M @ Vector((-0.100, -0.045, -0.014)), 0.004, "steel")
    ball(P, M @ Vector((-0.100, -0.048, -0.016)), 0.009, "steel", 14)
    st = [(-0.360, 0.002), (-0.360, -0.110), (-0.345, -0.118), (-0.190, -0.070), (-0.150, -0.075), (-0.135, -0.055), (-0.105, -0.042), (0.260, -0.028), (0.275, -0.010),
          (0.270, -0.002), (-0.110, -0.002), (-0.150, 0.004)]
    wood(P, bm_prism(st, -0.016, 0.016, M=Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))), M, axis="X")
    P.put(bm_box(0.008, 0.036, 0.122, M=T(-0.362, 0, -0.055)), "rubber", M)
    P.put(bm_box(0.060, 0.020, 0.070, M=T(0.030, 0, -0.062) @ R(-8, "Y")), "steeldark", M)
    band(P, M @ T(-0.050, 0, -0.037) @ R(90, "X"), 0.022, 180, 360, 0.010, 0.003, "steeldark", 14)
    P.put(bm_box(0.004, 0.005, 0.026, M=T(-0.052, 0, -0.050)), "steel", M)
    P.put(bm_box(0.004, 0.003, 0.018, M=T(0.488, 0, 0.014)), "steeldark", M)
    P.put(bm_box(0.012, 0.012, 0.012, M=T(0.486, 0, 0.004)), "steeldark", M)
    if scope:
        P.put(bm_lathe([(0, -0.130), (0.017, -0.130), (0.017, -0.095), (0.011, -0.085), (0.011, 0.070), (0.019, 0.090), (0.019, 0.140), (0, 0.140)], 24), "markblack", M @ T(0, 0, 0.042) @ AX("X"))
        for q in (-0.045, 0.045):
            P.put(bm_box(0.018, 0.020, 0.030, M=T(q, 0, 0.024)), "steeldark", M)
        P.put(bm_cyl(0.009, 0.018, 14, M=T(0, 0, 0.060)), "steeldark", M)


def top_drive(P, x, y, zt, paint):
    """Head of an old pillar drill / mill: column, cast head, housing of the bevel gears that turn the vertical
    spindle, bearing of the top shaft at the back. Returns nothing; the shaft and the spindle are moving parts."""
    P.put(bm_prism(hull([(y - 0.02, zt, 0.090), (y + 0.16, zt, 0.075), (y - 0.02, zt - 0.17, 0.060), (y + 0.16, zt - 0.17, 0.050)]), -0.062, 0.062, M=YZ(x)), paint)
    P.put(bm_lathe([(0, zt - 0.265), (0.043, zt - 0.265), (0.046, zt - 0.255), (0.046, zt - 0.20), (0.062, zt - 0.18), (0.062, zt), (0, zt)], 28), paint, T(x, y - 0.02, 0))
    P.put(bm_lathe([(0, 0), (0.066, 0), (0.066, 0.010), (0.030, 0.022), (0, 0.022)], 28), paint, T(x, y - 0.106, zt) @ AX("-Y"))
    bolts_ring(P, T(x, y - 0.110, zt) @ AX("-Y") @ T(0, 0, 0.010), 0.050, 6, 0.012)
    for s in (-1, 1):
        for a, b in ((y + 0.02, zt - 0.04), (y + 0.13, zt - 0.04), (y + 0.02, zt - 0.14), (y + 0.13, zt - 0.14)):
            nut(P, (x + s * 0.062, a, b), "X" if s > 0 else "-X", af=0.014, h=0.007)


def tyre(P, M, r=0.200, w=0.130, rim=True):
    """Car tyre about Z of M, centred; optional steel wheel inside."""
    h = w / 2
    P.put(bm_lathe([(r * 0.60, -h * 0.72), (r * 0.72, -h * 0.98), (r * 0.90, -h * 0.98), (r * 0.985, -h * 0.72), (r, -h * 0.40), (r, h * 0.40), (r * 0.985, h * 0.72), (r * 0.90, h * 0.98),
                    (r * 0.72, h * 0.98), (r * 0.60, h * 0.72)], 48), "rubber", M)
    if hi():
        for k in range(36):
            for s in (-1, 1):
                P.put(bm_box(0.006, r * 0.095, h * 0.62, M=R(10 * k + 5 * (s > 0), "Z") @ T(r * 0.992, 0, s * h * 0.46) @ R(18 * s, "X")), "rubber", M)
    if rim:
        P.put(bm_lathe([(0, -h * 0.10), (r * 0.28, -h * 0.10), (r * 0.40, h * 0.18), (r * 0.52, h * 0.10), (r * 0.62, h * 0.62), (r * 0.64, h * 0.62), (r * 0.62, -h * 0.70),
                        (r * 0.60, -h * 0.70), (r * 0.50, -h * 0.20), (0, -h * 0.20)], 40), "steeldark", M)
        P.put(bm_lathe([(0, -h * 0.15), (r * 0.17, -h * 0.15), (r * 0.15, h * 0.20), (0, h * 0.26)], 24), "steel", M)
        for k in range(5):
            hex_nut(P, "bolt", M @ R(72 * k, "Z") @ T(r * 0.24, 0, -h * 0.10), af=0.016, h=0.012, washer=False)


def eccentric(ob, n, axis_at, x, r_disc, pin, cross, crosshead, wide=0.030, mat="iron", small_r=0.014):
    """Slider-crank about the X axis with an eccentric sheave of radius r_disc instead of a crank pin: empties and the
    two moving parts (the sheave itself belongs to the turning shaft). crosshead(P) writes world axes round the pin."""
    pin, cross = Vector(pin), Vector(cross)
    empty("FeCrankPin_%d" % n, tuple(pin), parent=ob)
    H = Part("FeCrosshead_%d" % n)
    crosshead(H)
    spin(None, H, tuple(cross), (0, 0, 0), ob)
    d = pin - cross
    K = Part("FeConrod_%d" % n)
    r0, r1 = r_disc + 0.0012, r_disc + 0.024
    K.put(ring(r1, r0, wide, 44), mat, T(*d) @ AX("X"))
    K.put(ring(r0 + 0.004, r0 - 0.0004, wide + 0.004, 44), "bronze", T(*d) @ AX("X"))
    M = look(d)
    for s in (-1, 1):                                                                # split strap: ears and bolts
        K.put(bm_box(wide * 0.8, 0.026, 0.044, M=T(0, s * (r1 + 0.010), 0)), mat, T(*d) @ M)
        hex_nut(K, "bolt", T(*d) @ M @ T(0, s * (r1 + 0.012), 0.022), af=0.014, h=0.009, washer=False)
    L = d.length - r1 + 0.004
    K.put(loft(rect(0, 0, wide * 0.30, 0.017, small_r), rect(0, 0, wide * 0.36, 0.030, L)), mat, M)
    K.put(ring(small_r + 0.013, small_r + 0.0008, wide, 24), mat, AX("X"))
    spin(None, K, tuple(cross), (0, 0, 0), ob)
