"""Shared parts of the "Esteiras e itens" batch (build_belts.py / build_logistics.py): the moving band, the conveyor
frame and small helpers, on top of energy_common.py.

Measures every belt shares (Belt.cs, Art/CONVEYOR_PORTS.md): band centre line at z 0.175 (surface 0.181), band 0.32 wide, channels at
x +-0.19, drum centres at y +-0.45, items travel towards -Y; a curve turns about the back corner of its side, centre
line radius 0.5. The band faces carry their own material (feBelt_Band) and UV ("BandUV": u across, v along the travel
in tiles of 0.25 m, growing towards where the items go): FeBuild gives them the tileable texture that BeltShape scrolls.
"""
from energy_common import *  # noqa: F401,F403
from energy_common import B, W, E  # noqa: F401
import energy_common as C

TOP, BELT_W, BELT_T, ROLL_R, RUN = 0.175, 0.32, 0.012, 0.035, 0.45
ROLL_Z = TOP - ROLL_R - BELT_T / 2
RB = ROLL_R + BELT_T / 2
TILE = 0.25
CH0, CH1, CHB, CHT = 0.175, 0.205, 0.075, 0.165          # channel: web, flange edge, bottom, top
ACROSS = (0, 0, 90)                                      # spinning parts of a belt: local +Y -> world -X
FRAME, GUARD = "paint_grey2", "paint_yellow"


def materials():
    C.materials()
    M = B.MATS
    if "band" not in M:
        M["band"] = mat_band()
        M["digit"] = B.mat_paint_flat("feBL_Digit", (0.62, 0.58, 0.48))
        M["lamp"] = M["fx_glow"]


def mat_band():
    """The band as the game shows it (FeBuild: belt_band_*.png), for the previews."""
    mat = bpy.data.materials.new("feBelt_Band")
    nt, bsdf = B._nt(mat)
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "BandUV"
    fx = os.path.join(B.REPO, "Art", "feFx")
    for f, non in (("belt_band_Albedo.png", False), ("belt_band_Normal.png", True)):
        p = os.path.join(fx, f)
        if not os.path.exists(p):
            bsdf.inputs["Base Color"].default_value = (0.03, 0.03, 0.03, 1)
            continue
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(p, check_existing=True)
        n.image.colorspace_settings.name = "Non-Color" if non else "sRGB"
        nt.links.new(uv.outputs[0], n.inputs[0])
        if non:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.uv_map = "BandUV"
            nt.links.new(n.outputs[0], nm.inputs["Color"])
            nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
        else:
            nt.links.new(n.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.8
    return mat


class Sub:
    """A Part seen from another frame: everything put into it goes through M first."""

    def __init__(self, P, M):
        self.P, self.M = (P.P, P.M @ M) if isinstance(P, Sub) else (P, M)

    @property
    def bm(self):
        return self.P.bm

    def put(self, bm, mat, M=None):
        self.P.put(bm, mat, self.M if M is None else self.M @ M)


def alongX(P, s=1, x=0.0, y=0.0, z=0.0):
    """Frame whose +Y is the world s*X (shafts, bearings and couplings are written along Y)."""
    return Sub(P, T(x, y, z) @ R(-90 * s, "Z"))


def unstack(bm, keep=(), step=0.0001):
    """Plates that lie in one plane flicker in the game (and render black in Cycles): every separate piece is drawn in
    by its own fraction of a millimetre, so no two faces share a plane."""
    seen, k = set(), 0
    for v in bm.verts:
        if v in seen:
            continue
        seen.add(v)
        st, vs = [v], []
        while st:
            q = st.pop()
            vs.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w not in seen:
                    seen.add(w)
                    st.append(w)
        k += 1
        if not vs[0].link_faces or vs[0].link_faces[0].material_index in keep:
            continue
        for i in range(3):
            c = [q.co[i] for q in vs]
            lo, up = min(c), max(c)
            if up - lo > 0.004:
                m, f = (lo + up) / 2, 1 - 2 * step * (k % 6) / (up - lo)
                for q in vs:
                    q.co[i] = m + (q.co[i] - m) * f


def finish(P, cull=True, parent=None, **kw):
    unstack(P.bm, [i for i, m in enumerate(P.mats) if m == "band"])
    ob = P.build(parent=parent, **kw)
    if cull and not hi():
        cull_hidden(ob)
    return ob


# --------------------------------------------------------------------------------------------- the band
def strip(P, rows, M=None, close=None):
    """Closed band from rows of (outer edge 0, outer edge 1, inner edge 1, inner edge 0, v);
    close = v where the loop comes back to its first row."""
    if P.bm.loops.layers.uv.get("BandUV") is None:
        P.bm.loops.layers.uv.new("BandUV")
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("BandUV")
    vs = [[bm.verts.new(q) for q in r[:4]] for r in rows]
    us = (0.0, 1.0, 1.0, 0.0)
    n = len(rows)
    for i in range(n):
        j = (i + 1) % n
        va, vb = rows[i][4], rows[j][4]
        if j == 0:
            vb = rows[0][4] if close is None else close
        for k in range(4):
            m = (k + 1) % 4
            f = bm.faces.new((vs[i][k], vs[i][m], vs[j][m], vs[j][k]))
            for lp, w in zip(f.loops, ((us[k], va), (us[m], va), (us[m], vb), (us[k], vb))):
                lp[uv].uv = w
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P.put(bm, "band", M)


def band_flat(P, run=RUN, M=None):
    """Endless band round two drums (travel towards -Y)."""
    n = 10 if hi() else 6
    L = 4 * run + 2 * pi * RB
    k = round(L / TILE) / L                                      # whole number of tiles in the loop
    rows = []

    def row(y, z, ny, nz, s):
        h, t = BELT_W / 2, BELT_T / 2
        rows.append(((-h, y + ny * t, z + nz * t), (h, y + ny * t, z + nz * t), (h, y - ny * t, z - nz * t), (-h, y - ny * t, z - nz * t), s * k))
    s = 0.0
    row(run, ROLL_Z + RB, 0, 1, 0.0)
    for yc, a0 in ((-run, 90), (run, 270)):
        s += 2 * run
        for i in range(n + (a0 == 90)):                           # (the last step of the back drum closes on the first row)
            a = radians(a0 + 180 * i / n)
            row(yc + RB * cos(a), ROLL_Z + RB * sin(a), cos(a), sin(a), s + RB * pi * i / n)
        s += pi * RB
    strip(P, rows, M, L * k)


def wp(sx, r, th, z):
    """Point of a curve: radius r about the back corner of side sx, th from the back face (0) to the side face (90)."""
    a = radians(th)
    return (sx * (0.5 - r * cos(a)), 0.5 - r * sin(a), z)


def band_curve(P, sx, M=None, back=False):
    """Endless band of a 90 degree curve; its ends wrap tapered noses. back: the items run from the side face to the
    back face of this frame (a side input is this curve turned half round)."""
    n, m, tn = 16 if hi() else 8, 8 if hi() else 4, 5.2
    r0, r1, sg_ = 0.5 - BELT_W / 2, 0.5 + BELT_W / 2, -1 if back else 1
    path = [(tn + (90 - 2 * tn) * i / n, 1.0, 0.0) for i in range(n + 1)]                 # (angle, cos, along the nose)
    rows = []

    def row(th_o, zo, th_i, zi, s):
        rows.append((wp(sx, r0, th_o, zo), wp(sx, r1, th_o, zo), wp(sx, r1, th_i, zi), wp(sx, r0, th_i, zi), sg_ * s / TILE))
    q = 0.5 * radians(1.0)
    for th, _, _ in path:
        row(th, TOP + BELT_T / 2, th, TOP - BELT_T / 2, q * th)
    for i in range(1, m + 1):
        a = pi * i / m
        row(90 - tn + tn * sin(a), ROLL_Z + RB * cos(a) + BELT_T / 2 * cos(a), 90 - tn + tn * 0.85 * sin(a), ROLL_Z + ROLL_R * cos(a), q * (90 - tn) + RB * a)
    for i in range(m):
        a = pi + pi * i / m
        row(tn + tn * sin(a), ROLL_Z + (RB + BELT_T / 2) * cos(a), tn + tn * 0.85 * sin(a), ROLL_Z + ROLL_R * cos(a), q * tn - RB * (2 * pi - a))
    strip(P, rows, M)


def arc_sweep(P, sx, prof, mat, th0=0.0, th1=90.0, n=18, M=None):
    """Closed profile (r, z) swept round the curve's corner."""
    n = n if hi() else max(3, n * 4 // 9)
    bm = bmesh.new()
    rows = [[bm.verts.new(wp(sx, r, th0 + (th1 - th0) * i / n, z)) for r, z in prof] for i in range(n + 1)]
    m = len(prof)
    for a, b in zip(rows, rows[1:]):
        for j in range(m):
            bm.faces.new((a[j], a[(j + 1) % m], b[(j + 1) % m], b[j]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P.put(bm, mat, M)


# --------------------------------------------------------------------------------------------- frame of a belt
def c_profile(s=1, w0=CH0, w1=CH1, z0=CHB, z1=CHT, t=0.006):
    """Channel section (x, z), open to the outside."""
    p = [(w0, z0), (w1, z0), (w1, z0 + t), (w0 + t, z0 + t), (w0 + t, z1 - t), (w1, z1 - t), (w1, z1), (w0, z1)]
    return [(s * a, b) for a, b in p]


def guard_profile(d0=0.182, d1=0.188):
    """Side guard: cover strip over the band's edge, upright, rolled top edge. d = distance from the centre line."""
    return [(0.166, 0.1650), (0.205, 0.1650), (0.205, 0.1690), (d1, 0.1690), (d1, 0.226), (d1 + 0.006, 0.230), (d1 + 0.006, 0.238),
            (d0 - 0.002, 0.238), (d0 - 0.002, 0.232), (d0, 0.228), (d0, 0.1690), (0.166, 0.1690)]


def prof_y(P, prof, y0, y1, mat, M=None):
    """Section (x, z) extruded along Y."""
    P.put(bm_prism(prof, 0, y1 - y0, M=XZ(y0)), mat, M)


def arrow(P, M, w=0.030, h=0.026, t=0.0025, mat="hazard"):
    """Chevron pointing to -X of M, on its XY plane."""
    for s in (-1, 1):
        P.put(bm_prism([(-w / 2, 0), (-w / 2 + 0.010, 0), (w / 2, s * h / 2), (w / 2 - 0.010, s * h / 2)], 0, t), mat, M)


def foot(P, x, y, z1, a=0.0, w=0.026):
    """Leg with a levelling screw and a foot plate."""
    M = T(x, y, 0) @ R(a, "Z")
    P.put(bm_box(0.056, 0.060, 0.008, M=T(0, 0, 0.004)), "frame", M)
    P.put(bm_cyl(0.008, 0.024, 10, M=T(0, 0, 0.018)), "bolt", M)
    hex_nut(P, "bolt", M @ T(0, 0, 0.018), af=0.020, h=0.007, washer=False)
    P.put(bm_box(w, w, z1 - 0.026, M=T(0, 0, (z1 + 0.026) / 2)), FRAME, M)


def flange_bearing(P, M, r=0.012, ro=0.024, wide=0.032):
    """Two-bolt flange bearing on the plane of M (axis +Z)."""
    P.put(bm_box(2 * wide, 0.030, 0.007, M=T(0, 0, 0.0035)), "iron", M)
    P.put(bm_lathe([(r + 0.001, 0), (ro, 0), (ro, 0.011), (ro - 0.003, 0.014), (r + 0.001, 0.014)], 24), "iron", M)
    for s in (-1, 1):
        flat_nut(P, "bolt", M @ T(s * (wide - 0.008), 0, 0.007), af=0.012)


def drum(name, y, z, parent, r=ROLL_R, half=0.165, ends=0.203, crown=0.0008):
    """Drum on its shaft, turning about X."""
    P = Part(name)
    P.put(bm_lathe([(0.013, -half), (r - 0.004, -half), (r - 0.001, -half + 0.002), (r + crown - 0.001, 0), (r - 0.001, half - 0.002), (r - 0.004, half),
                    (0.013, half)], 32), "steeldark", AX("Y"))
    P.put(bm_lathe([(0, -ends), (0.010, -ends), (0.012, -ends + 0.002), (0.012, ends - 0.002), (0.010, ends), (0, ends)], 16), "steel", AX("Y"))
    for s in (-1, 1):
        for k in range(4):                                       # spokes of the end disc, so that the turning shows
            P.put(bm_box(0.006, 0.004, r - 0.016, M=T(0, s * (half + 0.001), 0) @ R(90 * k, "Y") @ T(0, 0, (r + 0.010) / 2)), "steel")
        P.put(bm_cyl(0.007, 0.004, 6, M=T(0, s * (ends + 0.001), 0) @ AX("Y")), "bolt")
    return P.build(origin=(0, y, z), rot=ACROSS, parent=parent, bevel=0.001)


def hull(circles, n=14):
    """Outline round circles (x, y, r): convex hull of their points."""
    n = n if hi() else n // 2
    pts = sorted({(round(x + r * cos(2 * pi * k / (2 * n)), 6), round(y + r * sin(2 * pi * k / (2 * n)), 6)) for x, y, r in circles for k in range(2 * n)})

    def half(ps):
        o = []
        for p in ps:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (p[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (p[0] - o[-2][0]) <= 1e-9:
                o.pop()
            o.append(p)
        return o[:-1]
    return half(pts) + half(pts[::-1])


def chain_case(P, sx, x0, x1, a, b, ra, rb, mat=GUARD):
    """Closed chain guard in the YZ plane between |x| x0 and x1: a, b = (y, z) of the two shafts."""
    x0, x1 = sorted((sx * x0, sx * x1))
    out = hull([(*a, ra), (*b, rb)])
    plate_yz(P, out, x0 + 0.003, x1 - 0.003, mat)
    rim = hull([(*a, ra + 0.006), (*b, rb + 0.006)])
    mid = (x0 + x1) / 2
    plate_yz(P, rim, mid - 0.003, mid + 0.003, mat)              # the flange where the two halves are bolted
    d = Vector((b[0] - a[0], b[1] - a[1]))
    face = x1 - 0.003 if sx > 0 else x0 + 0.003
    for k in range(3):                                           # pressed louvre and an oil plug on the outside
        p = Vector(a) + d * (0.42 + 0.08 * k)
        P.put(bm_box(0.004, ra * 0.9, 0.008, M=T(face, p.x, p.y)), "steeldark")
    return out


def portal(P, y, hx, z1, mat=FRAME, w=0.036, beam_h=0.045, d=0.040):
    """Gantry over the belt: two posts on foot plates and a cross beam (top at z1)."""
    for s in (-1, 1):
        P.put(bm_box(0.075, 0.080, 0.010, M=T(s * hx, y, 0.005)), "frame")
        for q in (-1, 1):
            hex_nut(P, "bolt", T(s * (hx + 0.0), y + q * 0.030, 0.010), af=0.014, h=0.008, washer=False)
        P.put(bm_box(w, d, z1 - 0.010, M=T(s * hx, y, (z1 + 0.010) / 2)), mat)
        g = [(0, 0), (-0.055, 0), (0, -0.055)]
        P.put(bm_prism([(s * a, b) for a, b in g], -0.003, 0.003, M=T(s * (hx - w / 2), y, z1 - beam_h) @ R(90, "X")), mat)
    P.put(bm_box(2 * hx + w, d + 0.004, beam_h, M=T(0, y, z1 - beam_h / 2)), mat)
