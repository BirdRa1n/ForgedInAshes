"""feHD2 — second-generation models of the five basic torque-network blocks (proposal, 2026-12-16).

Every part is a real mechanical part that works the way it would in a workshop: keyed couplings bolted face to
face, split pillow-block bearings on cast pedestals, involute spur gears that mesh with the next block, a cube of
six mitre gears, a single-plate friction clutch with pressure springs and a release lever, a hand crank with a
flywheel and an anti-backdrive ratchet. Materials are procedural (no downloaded textures): worn industrial paint
over steel, rust in the cavities, machined steel, black-oxide bolts, brass, wood.

    blender -b --factory-startup --python Art/feHD2/build_feHD2.py -- [block ...] [--no-render] [--samples N]
    blender -b --factory-startup --python Art/feHD2/build_feHD2.py -- --lineup      # only the lineup image

Writes Art/<block>/hd2/<block>_hd2.blend, preview_*.png and relatorio_hd2.json, and Art/feHD2/lineup.png.
The object names keep the contracts of the code (Art/feHD/README.md, ART_BRIEF.md):
FeSpin_* / FeSpinIn_* / FeSpinOut_* (KineticSpinner), FeLever_Clutch (FxVisual), feCrank_Rotor (CrankSpinner).
Torque axis = Blender Y at z = 0.5; coupling flanges r = 0.105 flush with the block faces (y = +-0.5).
"""
import bpy
import bmesh
import json
import math
import os
import sys
from math import cos, sin, tan, acos, pi, radians
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ALL = ["feShaft", "feCogwheel", "feGearbox", "feClutch", "feTorqueCrank"]
RENDER = "--no-render" not in ARGV
SAMPLES = int(ARGV[ARGV.index("--samples") + 1]) if "--samples" in ARGV else 160
BLOCKS = [a for a in ARGV if a in ALL] or ALL

AXZ = 0.5          # torque axis height
SH_R = 0.055       # shaft radius
FL_R = 0.105       # coupling flange radius (neighbours line up)
I4 = Matrix.Identity(4)
# game mesh (bake_feHD2.py): fewer segments on round parts (hexagons stay hexagons) and no bevel modifier
SEG = 1.0
BEVEL = True


def sg(n, low=8):
    return n if n <= 6 else max(low, int(round(n * SEG)))


# =============================================================================================== matrices
def T(x, y, z):
    return Matrix.Translation((x, y, z))


def R(deg, axis):
    return Matrix.Rotation(radians(deg), 4, axis)


def S(x, y, z):
    return Matrix.Diagonal((x, y, z, 1.0))


def AX(axis):
    """Geometry built along +Z -> along the given axis ('X', 'Y', 'Z', '-X', '-Y', '-Z')."""
    return {"Z": I4, "-Z": R(180, "X"), "Y": R(-90, "X"), "-Y": R(90, "X"),
            "X": R(90, "Y"), "-X": R(-90, "Y")}[axis]


# =============================================================================================== bmesh primitives
def bm_cyl(r, depth, segs=32, r2=None, M=I4):
    """Cylinder / cone along Z, centred on the origin."""
    bm = bmesh.new()
    segs = sg(segs)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r,
                          radius2=r if r2 is None else r2, depth=depth, matrix=M)
    return bm


def bm_box(sx, sy, sz, M=I4):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=M @ S(sx, sy, sz))
    return bm


def bm_frustum(bx, by, tx, ty, z0, z1, cx=0.0, cy=0.0, M=I4):
    """Box whose bottom is 2bx x 2by and top 2tx x 2ty (tapered pedestals, ribs)."""
    bm = bmesh.new()
    v = [bm.verts.new((cx + sx * hx, cy + sy * hy, z)) for z, hx, hy in ((z0, bx, by), (z1, tx, ty))
         for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.transform(M)
    return bm


def bm_prism(pts, z0, z1, M=I4):
    """2D polygon (XY, counter-clockwise) extruded from z0 to z1."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.transform(M)
    if M.determinant() < 0:   # a mirror turns the faces inside out (cull_hidden would then delete them)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return bm


def bm_lathe(profile, segs=48, M=I4, a0=0.0):
    """Revolve a (radius, z) profile around Z. Points with radius 0 become poles. A profile that starts and ends
    off the axis is a closed loop (ring, boss, rim): its last point joins the first, no caps."""
    bm = bmesh.new()
    segs = sg(segs)
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            rings.append([bm.verts.new((r * cos(a0 + 2 * pi * i / segs), r * sin(a0 + 2 * pi * i / segs), z))
                          for i in range(segs)])
    loop = len(rings[0]) > 1 and len(rings[-1]) > 1
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if loop else [])
    for a, b in pairs:
        for i in range(segs):
            j = (i + 1) % segs
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.transform(M)
    return bm


def bm_ring_outline(outer, ri, z0, z1, M=I4):
    """Solid between an outer outline (list of XY points around the origin) and a concentric inner circle that
    passes under every outer point (gears, ratchets, rims)."""
    bm = bmesh.new()
    n = len(outer)
    lay = []
    for z in (z0, z1):
        o = [bm.verts.new((x, y, z)) for x, y in outer]
        i = [bm.verts.new((x / math.hypot(x, y) * ri, y / math.hypot(x, y) * ri, z)) for x, y in outer]
        lay.append((o, i))
    (o0, i0), (o1, i1) = lay
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((o0[k], o0[m], o1[m], o1[k]))
        bm.faces.new((i0[m], i0[k], i1[k], i1[m]))
        bm.faces.new((o1[k], o1[m], i1[m], i1[k]))
        bm.faces.new((o0[m], o0[k], i0[k], i0[m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.transform(M)
    return bm


def bm_helix(r_coil, r_wire, turns, length, segs_turn=20, segs_wire=8, M=I4, ground_ends=True):
    """Coil spring along Z from 0 to length (closed and ground ends like a real compression spring)."""
    bm = bmesh.new()
    segs_turn, segs_wire = sg(segs_turn), sg(segs_wire, 5)
    n = int(turns * segs_turn)
    rings = []
    for k in range(n + 1):
        t = k / n
        a = 2 * pi * turns * t
        st = t * turns
        if ground_ends and turns > 2:
            # one dead coil at each end (wire touching itself), the active coils share the rest of the length
            lo, hi = 3 * r_wire, length - 3 * r_wire
            if st < 1:
                z = r_wire + st * 2 * r_wire
            elif st > turns - 1:
                z = length - r_wire - (turns - st) * 2 * r_wire
            else:
                z = lo + (st - 1) / (turns - 2) * (hi - lo)
        else:
            z = r_wire + t * (length - 2 * r_wire)
        c = Vector((r_coil * cos(a), r_coil * sin(a), z))
        tang = Vector((-sin(a), cos(a), 0.0)).normalized()
        rad = Vector((cos(a), sin(a), 0.0))
        up = tang.cross(rad).normalized()
        rings.append([bm.verts.new(c + r_wire * (cos(2 * pi * j / segs_wire) * rad + sin(2 * pi * j / segs_wire) * up))
                      for j in range(segs_wire)])
    for a, b in zip(rings, rings[1:]):
        for j in range(segs_wire):
            m = (j + 1) % segs_wire
            bm.faces.new((a[j], a[m], b[m], b[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.transform(M)
    return bm


# =============================================================================================== gears
def polar(r, a):
    return (r * cos(a), r * sin(a))


def gear_outline(N, rp, pa=20.0, flank=5, phase=0.0):
    """Involute spur gear outline: N teeth, pitch radius rp, pressure angle pa. Tooth k points at phase + 2pi k/N."""
    flank = max(2, int(round(flank * SEG)))
    m = 2 * rp / N
    ra, rf, rb = rp + m, rp - 1.25 * m, rp * cos(radians(pa))
    inv = lambda a: tan(a) - a  # noqa: E731
    half = pi / (2 * N)

    def phi(r):
        r = max(r, rb)
        return half + inv(radians(pa)) - inv(acos(min(1.0, rb / r)))

    r0 = max(rf, rb)
    radii = [r0 + (ra - r0) * i / flank for i in range(flank + 1)]
    pts = []
    for k in range(N):
        c = phase + 2 * pi * k / N
        if rb > rf + 1e-5:
            pts.append(polar(rf, c - phi(r0)))
        pts += [polar(r, c - phi(r)) for r in radii]
        pts.append(polar(ra, c))
        pts += [polar(r, c + phi(r)) for r in reversed(radii)]
        if rb > rf + 1e-5:
            pts.append(polar(rf, c + phi(r0)))
        pts.append(polar(rf * 0.995, c + pi / N))  # root fillet middle
    return pts, ra, rf


def ratchet_outline(N, ra, depth, phase=0.0):
    pts = []
    for k in range(N):
        c = phase + 2 * pi * k / N
        pts.append(polar(ra - depth, c))
        pts.append(polar(ra - depth * 0.15, c + 0.80 * 2 * pi / N))
        pts.append(polar(ra, c + 0.86 * 2 * pi / N))
    return pts


# =============================================================================================== parts and objects
COL = None
MATS = {}


class Part:
    """Accumulates geometry (with materials) for one object."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    def put(self, bm2, mat, M=None):
        if M is not None:
            bm2.transform(M)
            if M.determinant() < 0:   # a mirror turns the faces inside out
                bmesh.ops.reverse_faces(bm2, faces=bm2.faces)
        if mat not in self.mats:
            self.mats.append(mat)
        idx = self.mats.index(mat)
        for f in bm2.faces:
            f.material_index = idx
        me = bpy.data.meshes.new("_tmp")
        bm2.to_mesh(me)
        bm2.free()
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def build(self, origin=(0, 0, 0), rot=(0, 0, 0), parent=None, bevel=0.0025):
        """Object whose origin is `origin` (pivot) and whose geometry was given in its LOCAL frame."""
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(MATS[m])
        for p in me.polygons:
            p.use_smooth = True
        try:
            me.set_sharp_from_angle(angle=radians(38))
        except Exception:  # noqa: BLE001 - older API
            pass
        ob = bpy.data.objects.new(self.name, me)
        COL.objects.link(ob)
        ob.location = origin
        ob.rotation_euler = [radians(a) for a in rot]
        if parent is not None:
            ob.parent = parent
        if bevel > 0 and BEVEL:
            b = ob.modifiers.new("Bevel", "BEVEL")
            b.width = bevel
            b.segments = 2
            b.limit_method = "ANGLE"
            b.angle_limit = radians(40)
            b.harden_normals = True
            ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL").keep_sharp = True
        return ob


def empty(name, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    COL.objects.link(ob)
    ob.location = loc
    ob.empty_display_size = 0.1
    if parent is not None:
        ob.parent = parent
    return ob


# ------------------------------------------------------------------------------------------- hardware
def hex_nut(P, mat, M, af=0.024, h=0.014, washer=True, stud=0.0):
    """Hex nut (across flats af) on a washer, standing on the XY plane of M, pointing +Z. stud = bolt end above it."""
    rc = af / 2 / cos(pi / 6)
    z = 0.0
    if washer:
        P.put(bm_cyl(rc * 1.35, 0.003, 24, M=T(0, 0, 0.0015)), mat, M)
        z = 0.003
    P.put(bm_lathe([(0, z), (rc * 0.93, z), (rc, z + 0.002), (rc, z + h - 0.002), (rc * 0.93, z + h), (0, z + h)],
                   segs=6, a0=pi / 6), mat, M)
    if stud > 0:
        r = af * 0.33
        P.put(bm_lathe([(0, z + h), (r, z + h), (r, z + h + stud - 0.002), (r * 0.8, z + h + stud),
                        (0, z + h + stud)], segs=12), mat, M)


def hex_head(P, mat, M, af=0.022, h=0.012):
    hex_nut(P, mat, M, af, h, washer=True)


def rivet(P, mat, M, r=0.008):
    P.put(bm_lathe([(0, 0), (r, 0), (r * 0.95, r * 0.35), (r * 0.7, r * 0.7), (r * 0.35, r * 0.92), (0, r)],
                   segs=12), mat, M)


def grease_nipple(P, M):
    """Zerk fitting: brass hex, neck, ball head."""
    P.put(bm_lathe([(0, 0), (0.011, 0), (0.011, 0.009), (0.006, 0.010), (0.005, 0.017), (0.0065, 0.019),
                    (0.0068, 0.0215), (0.005, 0.024), (0, 0.0245)], segs=6, a0=pi / 6), "brass", M)
    P.put(bm_lathe([(0, 0.0105), (0.0045, 0.0105), (0.0045, 0.020), (0, 0.020)], segs=12), "brass", M)


def anchor_bolt(P, x, y, z):
    hex_nut(P, "bolt", T(x, y, z), af=0.026, h=0.016, stud=0.014)


def nameplate(P, M, w=0.11, h=0.06):
    P.put(bm_box(w, 0.003, h, M=T(0, 0.0015, 0)), "brass", M)
    P.put(bm_box(w * 0.82, 0.0012, h * 0.18, M=T(0, 0.0035, h * 0.16)), "brassdark", M)
    P.put(bm_box(w * 0.6, 0.0012, h * 0.12, M=T(0, 0.0035, -h * 0.14)), "brassdark", M)
    for sx in (-1, 1):
        for sz in (-1, 1):
            rivet(P, "bolt", M @ T(sx * (w / 2 - 0.009), 0.003, sz * (h / 2 - 0.009)) @ R(-90, "X"), r=0.004)


# ------------------------------------------------------------------------------------------- shared assemblies
def shaft(P, y0, y1, r=SH_R, keyways=()):
    """Turned shaft along local Y (axis through the origin). keyways: y of each key (keys stand proud)."""
    P.put(bm_lathe([(0, y0), (r - 0.004, y0), (r, y0 + 0.004), (r, y1 - 0.004), (r - 0.004, y1), (0, y1)],
                   segs=40), "steel", AX("Y"))
    for yk in keyways:
        P.put(bm_box(0.016, 0.07, 0.010, M=T(0, yk, r + 0.002)), "steeldark")


def coupling(P, s, face=0.5, hub_len=0.10, bolts=6):
    """Rigid flange coupling half at y = s*face (s = +1 / -1), on the shaft; bolts with their nuts behind."""
    a1, a0 = face, face - 0.03
    prof = [(0, s * (a0 - hub_len)), (0.064, s * (a0 - hub_len)), (0.072, s * (a0 - hub_len + 0.008)),
            (0.074, s * (a0 - 0.006)), (0.080, s * a0), (FL_R - 0.003, s * a0), (FL_R, s * (a0 + 0.003)),
            (FL_R, s * (a1 - 0.003)), (FL_R - 0.003, s * a1), (0.04, s * a1), (0.036, s * (a1 - 0.004)), (0, s * (a1 - 0.004))]
    if s < 0:
        prof = list(reversed(prof))
    P.put(bm_lathe(prof, segs=48), "steel", AX("Y"))
    for k in range(bolts):
        a = 2 * pi * (k + 0.5) / bolts
        x, z = 0.084 * cos(a), 0.084 * sin(a)
        # nut on the hub side of the flange, bolt end through it; the head is in the neighbour's flange
        M = T(x, s * a0, z) @ AX("-Y" if s > 0 else "Y")
        hex_nut(P, "bolt", M, af=0.020, h=0.011, washer=True, stud=0.008)
        P.put(bm_cyl(0.0085, 0.0012, 12, M=T(x, s * (a1 + 0.0004), z) @ AX("Y")), "bolt")
    # set screw on the hub (square-head, old-school) over the key
    P.put(bm_box(0.014, 0.014, 0.016, M=T(0, s * (a0 - hub_len * 0.5), 0.080)), "bolt")


def set_collar(P, yc, w=0.022):
    P.put(bm_lathe([(0, yc - w / 2), (0.070, yc - w / 2), (0.074, yc - w / 2 + 0.003), (0.074, yc + w / 2 - 0.003),
                    (0.070, yc + w / 2), (0, yc + w / 2)], segs=40), "steeldark", AX("Y"))
    P.put(bm_cyl(0.006, 0.012, 6, M=T(0, yc, 0.078)), "bolt")


def pillow_block(P, yc, zc=AXZ, floor=0.0, paint="paint_green", foot_w=0.16, depth=0.10, plate=True):
    """Split plain bearing on a cast pedestal standing on the floor, shaft along Y at height zc, centre y = yc.
    World coordinates (static part)."""
    d = depth / 2
    # bore boss and the cap (split at the shaft centre line)
    P.put(bm_lathe([(0.060, yc - d), (0.082, yc - d), (0.088, yc - d + 0.006), (0.088, yc + d - 0.006),
                    (0.082, yc + d), (0.060, yc + d)], segs=40), paint, T(0, 0, zc) @ AX("Y"))
    P.put(bm_box(0.24, depth * 0.92, 0.010, M=T(0, yc, zc + 0.003)), paint)               # cap / base split ears
    P.put(bm_box(0.20, depth * 0.9, 0.055, M=T(0, yc, zc - 0.030)), paint)                # lower housing
    P.put(bm_frustum(0.10, d * 0.9, 0.085, d * 0.85, zc + 0.008, zc + 0.052, cy=yc), paint)  # cap
    # bronze bush showing at both ends (with an oil groove)
    P.put(bm_lathe([(SH_R + 0.0015, yc - d - 0.005), (0.066, yc - d - 0.005), (0.066, yc + d + 0.005),
                    (SH_R + 0.0015, yc + d + 0.005)], segs=40), "bronze", T(0, 0, zc) @ AX("Y"))
    # cap bolts (studs with nuts) and the grease nipple
    for sx in (-1, 1):
        hex_nut(P, "bolt", T(sx * 0.098, yc, zc + 0.008), af=0.022, h=0.014, stud=0.012)
    grease_nipple(P, T(0, yc, zc + 0.086))
    # pedestal: tapered cast column with side gussets, down to a foot
    top = zc - 0.058
    if top - floor > 0.06:
        P.put(bm_frustum(0.12, d * 0.78, 0.075, d * 0.7, floor + 0.03, top, cy=yc), paint)
        yz = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # outline (y, z), thickness on x
        for sy in (-1, 1):
            g = [(sy * d * 0.7, top - 0.01), (sy * (foot_w / 2 - 0.008), floor + 0.03), (sy * d * 0.7, floor + 0.03)]
            for gx in (-0.05, 0.05):
                P.put(bm_prism(g, gx - 0.01, gx + 0.01, M=T(0, yc, 0) @ yz), paint)
    if plate:
        P.put(bm_frustum(0.175, foot_w / 2, 0.168, foot_w / 2 - 0.006, floor, floor + 0.03, cy=yc), paint)
        for sx in (-1, 1):
            anchor_bolt(P, sx * 0.135, yc, floor + 0.03)


# =============================================================================================== materials
def _nt(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    return nt, bsdf


def _link(nt, src, dst):
    if isinstance(src, (int, float)):
        dst.default_value = src
    elif isinstance(src, tuple):
        dst.default_value = src if len(src) == 4 else (*src, 1.0)
    else:
        nt.links.new(src, dst)


def _math(nt, op, a, b=0.0, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    _link(nt, a, n.inputs[0])
    _link(nt, b, n.inputs[1])
    return n.outputs[0]


def _range(nt, v, a0, a1, b0, b1, clamp=True):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = clamp
    _link(nt, v, n.inputs["Value"])
    _link(nt, a0, n.inputs["From Min"])
    _link(nt, a1, n.inputs["From Max"])
    _link(nt, b0, n.inputs["To Min"])
    _link(nt, b1, n.inputs["To Max"])
    return n.outputs["Result"]


def _mix(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    n.clamp_factor = True
    _link(nt, fac, next(s for s in n.inputs if s.name == "Factor" and s.type == "VALUE"))
    _link(nt, a, next(s for s in n.inputs if s.name == "A" and s.type == "RGBA"))
    _link(nt, b, next(s for s in n.inputs if s.name == "B" and s.type == "RGBA"))
    return next(s for s in n.outputs if s.type == "RGBA")


def _noise(nt, vec, scale, detail=6.0, rough=0.6, out="Fac"):
    n = nt.nodes.new("ShaderNodeTexNoise")
    _link(nt, vec, n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    return n.outputs[out]


def _coords(nt):
    return nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]


def _edge(nt, radius=0.006):
    """1 on sharp convex edges (bevel normal vs true normal): where paint chips first."""
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 8
    bev.inputs["Radius"].default_value = radius
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(bev.outputs["Normal"], dot.inputs[0])
    nt.links.new(geo.outputs["Normal"], dot.inputs[1])
    return _range(nt, dot.outputs["Value"], 0.985, 0.90, 0.0, 1.0)


def _ao(nt, dist=0.04):
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = dist
    return ao.outputs["AO"]


def _bump(nt, bsdf, height, strength, dist=0.002):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = dist
    _link(nt, height, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])


RUST_A, RUST_B = (0.075, 0.03, 0.014), (0.24, 0.085, 0.026)


def mat_painted(name, paint, wear=0.55, rust=0.55, metal=(0.50, 0.50, 0.52), seed=0.0):
    """Worn industrial paint: chipped on the edges (bare steel), rust in the crevices, faded, grimy."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    co = _coords(nt)
    off = nt.nodes.new("ShaderNodeVectorMath")
    off.operation = "ADD"
    nt.links.new(co, off.inputs[0])
    off.inputs[1].default_value = (seed, seed * 1.7, seed * 0.3)
    co = off.outputs[0]
    big = _noise(nt, co, 4.0, 8.0, 0.62)
    mid = _noise(nt, co, 14.0, 6.0, 0.55)
    fine = _noise(nt, co, 90.0, 4.0, 0.5)
    edge = _edge(nt)
    ao = _ao(nt)
    # paint chips: edges + noise
    chip = _range(nt, _math(nt, "ADD", _math(nt, "MULTIPLY", edge, 1.35), _math(nt, "MULTIPLY", mid, wear * 1.25)),
                  0.70, 0.84, 0.0, 1.0)
    peel = _range(nt, _noise(nt, co, 2.2, 10.0, 0.7), 0.66, 0.72, 0.0, 1.0)     # large patches of lost paint
    chip = _math(nt, "MAXIMUM", chip, _math(nt, "MULTIPLY", peel, wear))
    # rust: crevices (low AO) and inside the chips, broken by noise
    cav = _math(nt, "SUBTRACT", 1.0, ao)
    st = nt.nodes.new("ShaderNodeVectorMath")      # vertical rust runs: noise stretched along Z
    st.operation = "MULTIPLY"
    nt.links.new(co, st.inputs[0])
    st.inputs[1].default_value = (14.0, 14.0, 1.3)
    runs = _range(nt, _noise(nt, st.outputs[0], 1.0, 4.0, 0.5), 0.56, 0.68, 0.0, 0.8)
    rmask = _range(nt, _math(nt, "ADD", _math(nt, "ADD", _math(nt, "MULTIPLY", cav, 1.6 * rust),
                                              _math(nt, "MULTIPLY", big, 0.6 * rust)),
                             _math(nt, "MULTIPLY", runs, rust)), 0.40, 0.58, 0.0, 1.0)
    rmask = _math(nt, "MAXIMUM", rmask, _math(nt, "MULTIPLY", chip, _range(nt, big, 0.45, 0.6, 0.0, 0.85)))
    fade = _range(nt, big, 0.3, 0.7, 0.78, 1.12)
    pcol = nt.nodes.new("ShaderNodeMix")
    pcol.data_type = "RGBA"
    pcol.blend_type = "MULTIPLY"
    _link(nt, 1.0, next(s for s in pcol.inputs if s.name == "Factor" and s.type == "VALUE"))
    _link(nt, paint, next(s for s in pcol.inputs if s.name == "A" and s.type == "RGBA"))
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(fade, comb.inputs[i])
    nt.links.new(comb.outputs[0], next(s for s in pcol.inputs if s.name == "B" and s.type == "RGBA"))
    paint_c = next(s for s in pcol.outputs if s.type == "RGBA")
    rust_c = _mix(nt, fine, RUST_A, RUST_B)
    col = _mix(nt, chip, paint_c, metal)
    col = _mix(nt, rmask, col, rust_c)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nz = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], nz.inputs[0])
    dust = _math(nt, "MULTIPLY", _range(nt, nz.outputs["Z"], 0.55, 0.95, 0.0, 0.55),
                 _range(nt, mid, 0.35, 0.65, 0.3, 1.0))
    col = _mix(nt, dust, col, (0.16, 0.135, 0.10))
    grime = _range(nt, ao, 0.15, 1.0, 0.28, 1.0)
    gm = nt.nodes.new("ShaderNodeMix")
    gm.data_type = "RGBA"
    gm.blend_type = "MULTIPLY"
    _link(nt, 1.0, next(s for s in gm.inputs if s.name == "Factor" and s.type == "VALUE"))
    nt.links.new(col, next(s for s in gm.inputs if s.name == "A" and s.type == "RGBA"))
    comb2 = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(grime, comb2.inputs[i])
    nt.links.new(comb2.outputs[0], next(s for s in gm.inputs if s.name == "B" and s.type == "RGBA"))
    nt.links.new(next(s for s in gm.outputs if s.type == "RGBA"), bsdf.inputs["Base Color"])
    rough = _range(nt, chip, 0.0, 1.0, _range(nt, mid, 0.3, 0.7, 0.55, 0.78), 0.4)
    rough = _range(nt, dust, 0.0, 1.0, rough, 0.95)
    rough = _range(nt, rmask, 0.0, 1.0, rough, 0.92)
    nt.links.new(rough, bsdf.inputs["Roughness"])
    nt.links.new(_math(nt, "MULTIPLY", chip, _math(nt, "SUBTRACT", 1.0, rmask)), bsdf.inputs["Metallic"])
    _bump(nt, bsdf, _math(nt, "ADD", _math(nt, "MULTIPLY", fine, 0.25),
                          _math(nt, "MULTIPLY", rmask, _math(nt, "MULTIPLY", fine, 1.2))), 0.25)
    return mat


def mat_metal(name, color, rough=(0.25, 0.45), rust=0.25, scale=30.0, oily=0.0, metallic=1.0):
    """Bare metal: machined steel, cast iron, black oxide, brass. Rust / tarnish only in the crevices."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    co = _coords(nt)
    n1 = _noise(nt, co, scale, 8.0, 0.6)
    n2 = _noise(nt, co, scale * 6, 3.0, 0.5)
    ao = _ao(nt, 0.03)
    rm = _range(nt, _math(nt, "ADD", _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, ao), 1.5 * rust),
                          _math(nt, "MULTIPLY", n1, 0.6 * rust)), 0.45, 0.6, 0.0, 1.0)
    base = _mix(nt, _range(nt, n1, 0.3, 0.7, 0.0, 1.0), tuple(c * 0.82 for c in color), color)
    base = _mix(nt, rm, base, _mix(nt, n2, RUST_A, RUST_B))
    nt.links.new(base, bsdf.inputs["Base Color"])
    r = _range(nt, n1, 0.3, 0.7, rough[0], rough[1])
    if oily:
        r = _range(nt, _range(nt, ao, 0.4, 1.0, 1.0, 0.0), 0.0, 1.0, r, max(0.08, rough[0] - oily))
    nt.links.new(_range(nt, rm, 0.0, 1.0, r, 0.9), bsdf.inputs["Roughness"])
    nt.links.new(_range(nt, rm, 0.0, 1.0, metallic, 0.0), bsdf.inputs["Metallic"])
    _bump(nt, bsdf, _math(nt, "ADD", _math(nt, "MULTIPLY", n2, 0.2), _math(nt, "MULTIPLY", rm, n2)), 0.18)
    return mat


def mat_simple(name, color, rough, metallic=0.0, scale=40.0, bump=0.2):
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    n = _noise(nt, _coords(nt), scale, 6.0, 0.6)
    nt.links.new(_mix(nt, n, tuple(c * 0.75 for c in color), color), bsdf.inputs["Base Color"])
    nt.links.new(_range(nt, n, 0.2, 0.8, rough - 0.08, rough + 0.08), bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metallic
    _bump(nt, bsdf, n, bump)
    return mat


def mat_wood(name):
    """Hand-worn hardwood grip: polished where the hand goes, dark with grime in the grain."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    co = _coords(nt)
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type = "RINGS"
    w.rings_direction = "Y"
    w.inputs["Scale"].default_value = 18.0
    w.inputs["Distortion"].default_value = 6.0
    w.inputs["Detail"].default_value = 3.0
    nt.links.new(co, w.inputs["Vector"])
    n = _noise(nt, co, 60.0, 6.0, 0.6)
    g = _math(nt, "MULTIPLY", w.outputs["Fac"], _range(nt, n, 0.3, 0.7, 0.7, 1.0))
    nt.links.new(_mix(nt, g, (0.10, 0.045, 0.018), (0.34, 0.17, 0.07)), bsdf.inputs["Base Color"])
    nt.links.new(_range(nt, g, 0.0, 1.0, 0.62, 0.38), bsdf.inputs["Roughness"])
    _bump(nt, bsdf, g, 0.25)
    return mat


def mat_hazard(name):
    """Yellow / black diagonal stripes, chipped and dirty (levers, guards)."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    co = _coords(nt)
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type = "BANDS"
    w.bands_direction = "DIAGONAL"
    w.wave_profile = "SAW"
    w.inputs["Scale"].default_value = 9.0
    nt.links.new(co, w.inputs["Vector"])
    stripe = _math(nt, "GREATER_THAN", w.outputs["Fac"], 0.5)
    mid = _noise(nt, co, 16.0, 6.0, 0.6)
    chip = _range(nt, _math(nt, "ADD", _math(nt, "MULTIPLY", _edge(nt), 1.2), _math(nt, "MULTIPLY", mid, 0.5)),
                  0.8, 0.95, 0.0, 1.0)
    col = _mix(nt, stripe, (0.62, 0.42, 0.04), (0.025, 0.022, 0.02))
    col = _mix(nt, chip, col, (0.45, 0.45, 0.46))
    col = _mix(nt, _range(nt, _ao(nt), 0.3, 1.0, 0.6, 0.0), col, RUST_A)
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(_range(nt, chip, 0.0, 1.0, 0.55, 0.3), bsdf.inputs["Roughness"])
    nt.links.new(chip, bsdf.inputs["Metallic"])
    return mat


def mat_paint_flat(name, color, rough=0.5):
    """Small painted marks (quadrant colours): flat, a little worn."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    n = _noise(nt, _coords(nt), 30.0, 6.0, 0.6)
    nt.links.new(_mix(nt, _range(nt, n, 0.55, 0.7, 0.0, 1.0), color, (0.30, 0.29, 0.27)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def make_materials():
    MATS.clear()
    MATS["paint_green"] = mat_painted("feHD2_PaintGreen", (0.040, 0.052, 0.026), wear=0.6, rust=0.65, seed=0.0)
    MATS["paint_red"] = mat_painted("feHD2_PaintOxide", (0.115, 0.026, 0.013), wear=0.65, rust=0.6, seed=3.1)
    MATS["paint_grey"] = mat_painted("feHD2_PaintGrey", (0.055, 0.058, 0.056), wear=0.55, rust=0.65, seed=7.3)
    MATS["paint_yellow"] = mat_painted("feHD2_PaintYellow", (0.40, 0.25, 0.02), wear=0.7, rust=0.55, seed=1.9)
    MATS["steel"] = mat_metal("feHD2_SteelMachined", (0.34, 0.33, 0.32), (0.34, 0.6), rust=0.55, scale=12.0,
                              oily=0.15)
    MATS["steeldark"] = mat_metal("feHD2_SteelBlued", (0.13, 0.13, 0.135), (0.38, 0.6), rust=0.5)
    MATS["iron"] = mat_metal("feHD2_CastIron", (0.11, 0.105, 0.10), (0.6, 0.85), rust=0.7, scale=8.0, metallic=0.8)
    MATS["bolt"] = mat_metal("feHD2_BlackOxide", (0.075, 0.075, 0.08), (0.35, 0.6), rust=0.5)
    MATS["brass"] = mat_metal("feHD2_Brass", (0.75, 0.54, 0.24), (0.25, 0.45), rust=0.15)
    MATS["brassdark"] = mat_metal("feHD2_BrassEtched", (0.16, 0.11, 0.05), (0.5, 0.6), rust=0.0)
    MATS["bronze"] = mat_metal("feHD2_Bronze", (0.55, 0.36, 0.17), (0.3, 0.5), rust=0.1, oily=0.15)
    MATS["friction"] = mat_simple("feHD2_FrictionLining", (0.10, 0.075, 0.055), 0.88, scale=120.0, bump=0.4)
    MATS["spring"] = mat_metal("feHD2_SpringSteel", (0.12, 0.12, 0.13), (0.25, 0.4), rust=0.35)
    MATS["wood"] = mat_wood("feHD2_WoodGrip")
    MATS["hazard"] = mat_hazard("feHD2_Hazard")
    MATS["mark_green"] = mat_paint_flat("feHD2_MarkGreen", (0.05, 0.30, 0.06))
    MATS["mark_red"] = mat_paint_flat("feHD2_MarkRed", (0.42, 0.03, 0.02))
    MATS["floor"] = mat_simple("feHD2_PreviewConcrete", (0.075, 0.072, 0.068), 0.9, scale=6.0, bump=0.1)


# =============================================================================================== the five blocks
def build_shaft():
    """Eixo: line shaft with keyed flange couplings at both faces, set collars and a split pillow-block bearing on a
    cast pedestal with anchor bolts."""
    base = empty("feShaft_Base")
    b = Part("feShaft_Bearing")
    pillow_block(b, 0.0)
    b.build(parent=base)
    s = Part("FeSpin_Shaft")
    shaft(s, -0.47, 0.47, keyways=(-0.405, 0.405))
    coupling(s, +1)
    coupling(s, -1)
    for y in (-0.085, 0.085):
        set_collar(s, y)
    # oil flinger rings next to the bearing (throw the oil back instead of along the shaft)
    for y in (-0.062, 0.062):
        s.put(bm_lathe([(0, y - 0.003), (0.068, y - 0.003), (0.068, y + 0.003), (0, y + 0.003)], 40), "steeldark",
              AX("Y"))
    s.build(origin=(0, 0, AXZ), parent=base)
    return base


def build_cogwheel():
    """Engrenagem: cast spur gear (25 involute teeth, odd so the next cog meshes half a tooth over), spoked web,
    keyed hub, shaft with couplings, carried by two pillow blocks on their own feet (the rim dips below the block
    floor the way a real meshing gear needs: pitch circle 0.485 m, tips 0.524 m)."""
    base_p = Part("feCogwheel_Base")
    for y in (-0.30, 0.30):
        pillow_block(base_p, y, depth=0.09)
    base = base_p.build()
    g = Part("FeSpin_Cog")
    N, rp = 25, 0.485
    outline, ra, rf = gear_outline(N, rp, flank=6)
    fw = 0.10
    rim_in = rf - 0.045
    g.put(bm_ring_outline(outline, rim_in, -fw / 2, fw / 2), "iron", AX("Y"))
    # rim lip (inner flange stiffening the rim) and the web ring
    g.put(bm_lathe([(rim_in - 0.03, -0.018), (rim_in + 0.002, -0.022), (rim_in + 0.002, 0.022),
                    (rim_in - 0.03, 0.018)], 96), "paint_red", AX("Y"))
    # six spokes of elliptical section, tapering to the rim
    for k in range(6):
        a = 2 * pi * k / 6 + pi / 6
        L = rim_in - 0.11
        M = R(math.degrees(a), "Z") @ T(0.11 + L / 2, 0, 0) @ R(90, "Y") @ S(0.026, 0.034, L)
        g.put(bm_cyl(1.0, 1.0, 16, r2=0.72, M=M), "paint_red", AX("Y"))
        # fillet blocks at both ends of the spoke
        for rr, sc in ((0.125, 1.25), (rim_in - 0.025, 1.1)):
            g.put(bm_cyl(1.0, 1.0, 12, M=R(math.degrees(a), "Z") @ T(rr, 0, 0) @ R(90, "Y") @ S(0.03 * sc, 0.045 * sc, 0.03)),
                  "paint_red", AX("Y"))
    # hub with keyway and key, two set screws
    g.put(bm_lathe([(SH_R, -0.085), (0.098, -0.085), (0.11, -0.072), (0.115, -0.03), (0.13, -0.02), (0.13, 0.02),
                    (0.115, 0.03), (0.11, 0.072), (0.098, 0.085), (SH_R, 0.085)], 48), "paint_red", AX("Y"))
    g.put(bm_box(0.018, 0.19, 0.016, M=T(0, 0, SH_R + 0.004)), "steeldark")
    for y in (-0.055, 0.055):
        g.put(bm_cyl(0.007, 0.016, 6, M=T(0, y, 0.12)), "bolt")
    shaft(g, -0.47, 0.47, keyways=(-0.405, 0.405))
    coupling(g, +1)
    coupling(g, -1)
    for y in (-0.36, -0.24, 0.24, 0.36):
        set_collar(g, y, 0.018)
    g.build(origin=(0, 0, AXZ), parent=base)
    return base


def mitre_gear(P, N=21, rp=0.20, width=0.06):
    """45-degree bevel (mitre) gear in its local frame: axis +Y, pitch apex at the origin (all six mesh)."""
    outline, ra, rf = gear_outline(N, rp, flank=4)
    bm = bm_ring_outline(outline, rf * 0.55, rp - width, rp)
    for v in bm.verts:            # z = distance from the apex; every radius scales with it (cone)
        k = v.co.z / rp
        v.co.x *= k
        v.co.y *= k
    P.put(bm, "steel", AX("Y"))
    # back cone, hub and the shaft stub
    P.put(bm_lathe([(SH_R, 0.12), (0.06, 0.12), (rf * 0.55 * (rp - width) / rp, rp - width),
                    (rf * 0.55, rp), (0.07, rp + 0.012), (0.07, rp + 0.03), (SH_R, rp + 0.03)], 40), "steel", AX("Y"))


def build_gearbox():
    """Caixa de Transmissão: open cast cage (12 edge bars, six spider faces with bearing bosses) around a cube of
    six mitre gears: every gear meshes with its four neighbours, so torque can go in or out of any face and
    opposite faces turn the other way."""
    h = 0.30          # half size of the cage
    bar = 0.05
    P = Part("feGearbox_Base")
    c = AXZ
    # edge bars and corner nodes
    for ax in "XYZ":
        for s1 in (-1, 1):
            for s2 in (-1, 1):
                p = [0.0, 0.0, 0.0]
                o = [i for i in range(3) if "XYZ"[i] != ax]
                p[o[0]] = s1 * (h - bar / 2)
                p[o[1]] = s2 * (h - bar / 2)
                size = [bar * 0.86] * 3
                size["XYZ".index(ax)] = 2 * h - bar
                P.put(bm_box(*size, M=T(p[0], p[1], c + p[2])), "paint_green")
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                P.put(bm_box(bar, bar, bar, M=T(sx * (h - bar / 2), sy * (h - bar / 2), c + sz * (h - bar / 2))),
                      "paint_green")
    # six spider faces: bearing boss + four diagonal ribs + grease nipple
    faces = {"Y": R(0, "Z"), "-Y": R(180, "Z"), "X": R(-90, "Z"), "-X": R(90, "Z"), "Z": R(90, "X"), "-Z": R(-90, "X")}
    for key, Mf in faces.items():
        M = T(0, 0, c) @ Mf   # local +Y = outward
        P.put(bm_lathe([(0.062, h - 0.065), (0.085, h - 0.065), (0.092, h - 0.058), (0.092, h - 0.012),
                        (0.085, h - 0.005), (0.062, h - 0.005)], 40), "paint_green", M @ AX("Y"))
        P.put(bm_lathe([(SH_R + 0.0015, h - 0.07), (0.064, h - 0.07), (0.064, h), (SH_R + 0.0015, h)], 40),
              "bronze", M @ AX("Y"))
        for k in range(4):
            a = 45 + 90 * k
            L = (h - bar) * math.sqrt(2) - 0.09
            P.put(bm_box(L, 0.022, 0.030, M=R(a, "Y") @ T(0.09 + L / 2, h - 0.025, 0)), "paint_green", M)
        # ring of bolts holding the bearing cap
        for k in range(6):
            a = 2 * pi * k / 6
            hex_nut(P, "bolt", M @ T(0.077 * cos(a), h - 0.005, 0.077 * sin(a)) @ AX("Y"), af=0.016, h=0.009,
                    washer=False)
        grease_nipple(P, M @ R(45, "Y") @ T(0, h - 0.04, 0.092))
    # lifting eye on top, nameplate on a bar, oil drain plug
    P.put(bm_lathe([(0.0, 0.0), (0.025, 0.0), (0.025, 0.012), (0.0, 0.012)], 6), "bolt", T(h - 0.06, h - 0.06, c + h))
    P.put(bm_ring_outline([polar(0.032, 2 * pi * k / 24) for k in range(24)], 0.018, -0.006, 0.006),
          "steeldark", T(h - 0.06, h - 0.06, c + h + 0.045) @ R(90, "X") @ R(45, "Y"))
    nameplate(P, T(0, -h - 0.001, c - h + 0.025) @ R(180, "Z"), w=0.2, h=0.036)
    hex_nut(P, "brass", T(h - 0.025, -h + 0.025, c - h - 0.012) @ AX("-Z"), af=0.022, h=0.010, washer=True)
    base = P.build()
    # the six spinning gears: same mesh, turned to each face (old contract: rotations of FeSpin_Gearbox1..6)
    rots = [(0, 0, 0), (0, 0, 180), (0, 0, -90), (0, 0, 90), (90, 0, 0), (-90, 0, 0)]
    for i, rot in enumerate(rots, 1):
        g = Part("FeSpin_Gearbox%d" % i)
        mitre_gear(g)
        # half a tooth more on every other gear so neighbours mesh tooth-in-gap
        g.bm.transform(R((360.0 / 21 / 2) * (i % 2), "Y"))
        shaft(g, 0.20, 0.47)
        coupling(g, +1, hub_len=0.07)
        g.build(origin=(0, 0, AXZ), rot=rot, parent=base)
    return base


def build_clutch():
    """Embreagem: dry single-plate friction clutch in an open cast cage. Input (+Y): drive plate and pressure plate
    with nine coil springs. Output (-Y): friction disc with torsion-damper springs on a splined hub. Release:
    throw-out collar and fork (static) worked by the hand lever on the side (FeLever_Clutch, +-35 deg)."""
    P = Part("feClutch_Base")
    c = AXZ
    cz = c + 0.20    # release cross-shaft height
    # cage: two end frames with bearing bosses, eight longitudinal bars, feet
    for s in (-1, 1):
        y0 = s * 0.30
        P.put(bm_lathe([(0.235, y0 - 0.02), (0.27, y0 - 0.02), (0.275, y0 - 0.015), (0.275, y0 + 0.015),
                        (0.27, y0 + 0.02), (0.235, y0 + 0.02)], 64), "paint_red", T(0, 0, c) @ AX("Y"))
        P.put(bm_lathe([(0.062, s * 0.28), (0.09, s * 0.28), (0.095, s * 0.29), (0.095, s * 0.37),
                        (0.088, s * 0.38), (0.062, s * 0.38)], 40), "paint_red", T(0, 0, c) @ AX("Y"))
        P.put(bm_lathe([(SH_R + 0.0015, s * 0.27), (0.064, s * 0.27), (0.064, s * 0.385), (SH_R + 0.0015, s * 0.385)],
                       40), "bronze", T(0, 0, c) @ AX("Y"))
        for k in range(4):   # spokes of the end frame
            a = 45 + 90 * k
            P.put(bm_box(0.15, 0.03, 0.035, M=T(0, y0, c) @ R(a, "Y") @ T(0.165, 0, 0)), "paint_red")
        grease_nipple(P, T(0, s * 0.33, c + 0.092))
        # foot under each end frame
        P.put(bm_frustum(0.22, 0.05, 0.12, 0.035, 0.03, c - 0.24, cy=y0), "paint_red")
        P.put(bm_frustum(0.26, 0.06, 0.255, 0.055, 0.0, 0.03, cy=y0), "paint_red")
        for sx in (-1, 1):
            anchor_bolt(P, sx * 0.21, y0, 0.03)
    for k in range(8):
        a = 2 * pi * k / 8 + pi / 8
        P.put(bm_box(0.03, 0.62, 0.03, M=T(0.255 * cos(a), 0, c + 0.255 * sin(a)) @ R(math.degrees(-a), "Y")),
              "paint_red")
    # throw-out collar on the output side, release fork with its cross shaft
    P.put(bm_lathe([(0.064, -0.135), (0.085, -0.135), (0.088, -0.13), (0.088, -0.095), (0.085, -0.09),
                    (0.064, -0.09)], 40), "steeldark", T(0, 0, c) @ AX("Y"))
    P.put(bm_lathe([(0.064, -0.095), (0.075, -0.095), (0.075, -0.085), (0.064, -0.085)], 40), "bronze",
          T(0, 0, c) @ AX("Y"))
    for sx in (-1, 1):
        P.put(bm_cyl(0.008, 0.02, 10, M=T(sx * 0.09, -0.112, c) @ AX("X")), "steeldark")
        P.put(bm_box(0.018, 0.024, 0.20, M=T(sx * 0.108, -0.112, c + 0.10)), "paint_grey")
        P.put(bm_lathe([(0.016, -0.02), (0.03, -0.02), (0.03, 0.02), (0.016, 0.02)], 20), "paint_red",
              T(sx * 0.262, -0.112, cz) @ AX("X"))
    P.put(bm_cyl(0.016, 0.62, 24, M=T(0, -0.112, cz) @ AX("X")), "steel")   # cross shaft
    # lever quadrant on the +X side: arc plate, engaged (green) / released (red) marks, detent notches
    qx = 0.315
    arc = [polar(0.16, radians(a)) for a in range(30, 151, 6)] + [polar(0.10, radians(a)) for a in range(150, 29, -6)]
    P.put(bm_prism([(-z, y) for y, z in arc], -0.004, 0.004, M=T(qx, -0.112, cz) @ R(90, "Y")),
          "paint_grey")
    for a0, mat in ((32, "mark_green"), (124, "mark_red")):
        seg = [polar(0.157, radians(a)) for a in range(a0, a0 + 25, 5)] + \
              [polar(0.125, radians(a)) for a in range(a0 + 24, a0 - 1, -5)]
        P.put(bm_prism([(-z, y) for y, z in seg], 0.004, 0.0055, M=T(qx, -0.112, cz) @ R(90, "Y")), mat)
    P.put(bm_box(0.012, 0.03, 0.07, M=T(qx, -0.112, cz + 0.04)), "paint_grey")
    nameplate(P, T(0, -0.322, c - 0.2) @ R(180, "Z"), w=0.12, h=0.05)
    base = P.build()

    # input half: shaft, drive plate (flywheel side), cover, pressure plate, nine springs
    i = Part("FeSpinIn_Clutch")
    shaft(i, 0.04, 0.47, keyways=(0.405,))
    coupling(i, +1)
    i.put(bm_lathe([(SH_R, 0.20), (0.09, 0.20), (0.10, 0.19), (0.10, 0.13), (0.215, 0.128), (0.222, 0.12),
                    (0.222, 0.10), (0.215, 0.095), (0.09, 0.10), (SH_R, 0.10)], 64), "iron", AX("Y"))
    i.put(bm_lathe([(0.07, 0.035), (0.20, 0.035), (0.205, 0.04), (0.205, 0.058), (0.20, 0.062), (0.07, 0.062)], 64),
          "steel", AX("Y"))
    for k in range(9):
        a = 2 * pi * k / 9
        x, z = 0.15 * cos(a), 0.15 * sin(a)
        i.put(bm_helix(0.017, 0.0035, 6.5, 0.034, segs_turn=16, segs_wire=7), "spring",
              T(x, 0.062, z) @ AX("Y"))
        i.put(bm_cyl(0.006, 0.07, 10, M=T(x, 0.08, z) @ AX("Y")), "steeldark")          # spring guide stud
        hex_nut(i, "bolt", T(x, 0.128, z) @ AX("Y"), af=0.016, h=0.008, washer=True)
    for k in range(3):   # release levers (fingers) pulled by the throw-out collar
        a = 2 * pi * k / 3 + pi / 9
        i.put(bm_box(0.11, 0.012, 0.022, M=R(-math.degrees(a), "Y") @ T(0.13, 0.072, 0)), "steeldark")
    i.build(origin=(0, 0, AXZ), parent=base)

    # output half: shaft with splines, friction disc with linings and damper springs
    o = Part("FeSpinOut_Clutch")
    shaft(o, -0.47, -0.012, keyways=(-0.405,))
    coupling(o, -1)
    for k in range(16):   # spline teeth
        a = 2 * pi * k / 16
        o.put(bm_box(0.008, 0.08, 0.008, M=T(0, -0.05, 0) @ R(math.degrees(a), "Y") @ T(SH_R + 0.002, 0, 0)), "steel")
    o.put(bm_lathe([(SH_R, -0.075), (0.075, -0.075), (0.078, -0.07), (0.078, -0.012), (0.075, -0.008),
                    (SH_R, -0.008)], 48), "steeldark", AX("Y"))
    o.put(bm_lathe([(0.072, -0.016), (0.192, -0.016), (0.192, -0.022), (0.072, -0.022)], 72), "steeldark", AX("Y"))
    for y0, y1 in ((-0.016, 0.0), (-0.038, -0.022)):
        o.put(bm_lathe([(0.11, y0), (0.188, y0), (0.19, y0 + 0.002), (0.19, y1 - 0.002), (0.188, y1), (0.11, y1)], 72),
              "friction", AX("Y"))
    for k in range(24):   # rivets of the linings
        a = 2 * pi * k / 24
        rivet(o, "brass", T(0.15 * cos(a), 0.0, 0.15 * sin(a)) @ AX("Y"), r=0.0045)
    for k in range(6):    # torsion damper springs in the hub windows
        a = 2 * pi * k / 6
        o.put(bm_helix(0.009, 0.0022, 5, 0.04, segs_turn=12, segs_wire=6, ground_ends=False), "spring",
              R(-math.degrees(a), "Y") @ T(0.093, -0.019, -0.02) @ AX("Z"))
    o.build(origin=(0, 0, AXZ), parent=base)

    # hand lever: pivots on the cross-shaft end, outside the cage (FxVisual turns it about its local X)
    lv = Part("FeLever_Clutch")
    lv.put(bm_lathe([(0, -0.03), (0.032, -0.03), (0.032, 0.03), (0, 0.03)], 24), "steeldark", AX("X"))   # boss
    lv.put(bm_frustum(0.012, 0.024, 0.009, 0.014, 0.0, 0.20), "hazard")
    lv.put(bm_lathe([(0, 0.0), (0.015, 0.0), (0.02, 0.02), (0.021, 0.075), (0.016, 0.092), (0, 0.096)], 20), "wood",
           T(0, 0, 0.20))
    lv.put(bm_box(0.008, 0.012, 0.06, M=T(-0.02, 0, 0.06)), "steeldark")     # detent latch rod
    lv.put(bm_cyl(0.007, 0.03, 8, M=T(0, 0, 0.0) @ AX("X")), "bolt")
    lv.build(origin=(qx + 0.03, -0.112, cz), parent=base)
    return base


def build_torque_crank():
    """Manivela de Torque: hand crank with a wooden grip on a crank arm, a spoked flywheel to smooth the stroke,
    a ratchet and pawl so the line cannot drive the crank backwards, two pillow blocks on a ribbed bed plate,
    and the output coupling at the back face (+Y). feCrank_Rotor is turned by CrankSpinner."""
    P = Part("feTorqueCrank_Base")
    # bed plate with ribs underneath and a hazard edge at the front
    P.put(bm_frustum(0.32, 0.36, 0.31, 0.35, 0.0, 0.035, cy=0.04), "paint_grey")
    for x in (-0.22, 0.22):
        P.put(bm_box(0.03, 0.66, 0.025, M=T(x, 0.04, 0.0475)), "paint_grey")
    P.put(bm_box(0.62, 0.025, 0.006, M=T(0, -0.31, 0.036)), "hazard")
    for sx in (-1, 1):
        for y in (-0.27, 0.35):
            anchor_bolt(P, sx * 0.28, y, 0.035)
    pillow_block(P, -0.20, floor=0.035, paint="paint_grey", plate=True, depth=0.09)
    pillow_block(P, 0.30, floor=0.035, paint="paint_grey", plate=True, depth=0.09)
    # pawl on a bracket at the rear bearing, held by a spring
    px, pz = 0.155, AXZ + 0.10
    P.put(bm_frustum(0.03, 0.02, 0.022, 0.016, 0.035, pz - 0.01, cx=px, cy=0.195), "paint_grey")
    P.put(bm_cyl(0.008, 0.05, 12, M=T(px, 0.195, pz) @ AX("Y")), "steel")
    pawl = [(0.0, 0.012), (-0.085, -0.004), (-0.09, -0.018), (0.0, -0.012), (0.012, 0.0)]
    P.put(bm_prism(pawl, -0.012, 0.012, M=T(px, 0.195, pz) @ R(90, "X") @ R(-12, "Z")), "steeldark")
    P.put(bm_helix(0.006, 0.0015, 7, 0.07, segs_turn=12, segs_wire=6), "spring",
          T(px - 0.04, 0.195, pz + 0.004) @ R(-70, "Y"))
    nameplate(P, T(0.0, -0.3215, 0.018) @ R(180, "Z"), w=0.14, h=0.026)
    base = P.build()

    rt = Part("feCrank_Rotor")
    shaft(rt, -0.33, 0.47, keyways=(0.405, 0.05))
    coupling(rt, +1)
    for y in (-0.262, -0.138, 0.236):
        set_collar(rt, y, 0.018)
    # flywheel: heavy rim, six curved spokes, hub
    fy, rr = 0.05, 0.41
    rt.put(bm_lathe([(rr - 0.055, fy - 0.035), (rr - 0.003, fy - 0.035), (rr, fy - 0.032), (rr, fy + 0.032),
                     (rr - 0.003, fy + 0.035), (rr - 0.055, fy + 0.035), (rr - 0.06, fy + 0.02), (rr - 0.06, fy - 0.02)],
                    96), "iron", AX("Y"))
    for k in range(6):   # cast spokes of elliptical section, tapering to the rim, with fillets at both ends
        a = 2 * pi * k / 6
        r0, r1 = 0.085, rr - 0.05
        L = r1 - r0
        M = R(math.degrees(a), "Z") @ T(r0 + L / 2, 0, 0) @ R(90, "Y") @ S(0.017, 0.032, L)
        rt.put(bm_cyl(1.0, 1.0, 16, r2=0.68, M=M), "iron", T(0, fy, 0) @ AX("Y"))
        for rr0, sc in ((0.10, 1.3), (r1 - 0.012, 1.15)):
            rt.put(bm_cyl(1.0, 1.0, 12, M=R(math.degrees(a), "Z") @ T(rr0, 0, 0) @ R(90, "Y") @
                          S(0.02 * sc, 0.04 * sc, 0.03)), "iron", T(0, fy, 0) @ AX("Y"))
    rt.put(bm_lathe([(SH_R, fy - 0.05), (0.085, fy - 0.05), (0.095, fy - 0.04), (0.095, fy + 0.04), (0.085, fy + 0.05),
                     (SH_R, fy + 0.05)], 48), "iron", AX("Y"))
    # ratchet wheel (24 teeth) keyed behind the flywheel, the pawl drops into it
    rt.put(bm_ring_outline(ratchet_outline(24, 0.105, 0.022), 0.06, 0.183, 0.207), "steel", AX("Y"))
    rt.put(bm_lathe([(SH_R, 0.178), (0.07, 0.178), (0.07, 0.212), (SH_R, 0.212)], 40), "steeldark", AX("Y"))
    # crank arm (tapered, bossed both ends), crank pin and the wooden grip with brass ferrules
    cr = 0.27
    rt.put(bm_lathe([(0, -0.345), (0.07, -0.345), (0.075, -0.34), (0.075, -0.30), (0.07, -0.295), (0, -0.295)], 40),
           "steeldark", AX("Y"))
    arm = [(0.0, -0.058), (cr, -0.036), (cr + 0.04, -0.02), (cr + 0.045, 0.0), (cr + 0.04, 0.02), (cr, 0.036),
           (0.0, 0.058), (-0.06, 0.04), (-0.07, 0.0), (-0.06, -0.04)]
    swap_yz = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # outline in XZ, thickness on Y
    rt.put(bm_prism(arm, -0.338, -0.305), "steeldark", swap_yz)
    rt.put(bm_lathe([(0, -0.30), (0.03, -0.30), (0.03, -0.345), (0.012, -0.345), (0.012, -0.505), (0.016, -0.505),
                     (0.016, -0.515), (0, -0.515)], 20), "steel", T(cr, 0, 0) @ AX("Y"))
    rt.put(bm_lathe([(0.013, -0.355), (0.019, -0.355), (0.025, -0.375), (0.027, -0.43), (0.024, -0.48), (0.019, -0.495),
                     (0.013, -0.495)], 24), "wood", T(cr, 0, 0) @ AX("Y"))
    for y0 in (-0.36, -0.49):
        rt.put(bm_lathe([(0.013, y0 - 0.006), (0.0205, y0 - 0.006), (0.0205, y0 + 0.006), (0.013, y0 + 0.006)], 24),
               "brass", T(cr, 0, 0) @ AX("Y"))
    rt.build(origin=(0, 0, AXZ), parent=base)
    return base


BUILDERS = {"feShaft": build_shaft, "feCogwheel": build_cogwheel, "feGearbox": build_gearbox,
            "feClutch": build_clutch, "feTorqueCrank": build_torque_crank}


# =============================================================================================== scene, render, report
def reset_scene():
    global COL
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    COL = sc.collection
    make_materials()
    return sc


def setup_render(sc, res=(1400, 1050)):
    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:  # noqa: BLE001
        pass
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            prefs.compute_device_type = dev
            prefs.get_devices()
            if any(d.type == dev for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == dev
                sc.cycles.device = "GPU"
                print("[feHD2] render device", dev, flush=True)
                break
        except Exception:  # noqa: BLE001
            continue
    w = bpy.data.worlds.new("feHD2_World")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.03, 0.033, 0.04, 1)
    bg.inputs["Strength"].default_value = 1.0
    # studio: warm key, cold fill, rim
    for name, loc, energy, size, color in (("Key", (2.6, -3.0, 3.4), 520, 2.0, (1.0, 0.84, 0.66)),
                                           ("Fill", (-3.2, -1.6, 1.6), 140, 3.0, (0.7, 0.82, 1.0)),
                                           ("Rim", (-0.6, 3.4, 2.8), 520, 1.4, (1.0, 0.9, 0.78))):
        ld = bpy.data.lights.new("feHD2_" + name, "AREA")
        ld.energy, ld.size, ld.color = energy, size, color
        lo = bpy.data.objects.new("feHD2_" + name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    fl = bpy.data.meshes.new("feHD2_Floor")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=12)
    bm.to_mesh(fl)
    bm.free()
    fl.materials.append(MATS["floor"])
    fo = bpy.data.objects.new("feHD2_Floor", fl)
    sc.collection.objects.link(fo)
    fo.location.z = -0.03


def bounds(roots):
    pts = []
    for r in roots:
        for ob in [r] + list(r.children_recursive):
            if ob.type == "MESH":
                pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def shoot(sc, path, direction, roots, lens=55, fill=1.08, target=None):
    lo, hi = bounds(roots)
    ctr = target if target is not None else (lo + hi) / 2
    ext = hi - lo
    cam_d = bpy.data.cameras.new("feHD2_Cam")
    cam_d.lens = lens
    cam_d.sensor_fit = "HORIZONTAL"
    cam = bpy.data.objects.new("feHD2_Cam", cam_d)
    sc.collection.objects.link(cam)
    aspect = sc.render.resolution_x / sc.render.resolution_y
    hfov = 2 * math.atan(cam_d.sensor_width / 2 / lens)
    vfov = 2 * math.atan(math.tan(hfov / 2) / aspect)
    half_w = math.hypot(ext.x, ext.y) / 2
    half_h = ext.z / 2 + 0.35 * max(ext.x, ext.y) / 2
    dist = fill * max(half_w / math.tan(hfov / 2), half_h / math.tan(vfov / 2)) + max(ext.x, ext.y) / 2
    d = Vector(direction).normalized()
    cam.location = ctr + d * dist
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print("[feHD2] rendered", os.path.relpath(path, REPO), flush=True)


def report(root):
    dg = bpy.context.evaluated_depsgraph_get()
    parts, total = {}, 0
    for ob in [root] + list(root.children_recursive):
        if ob.type != "MESH":
            parts[ob.name] = {"type": "EMPTY"}
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        ev.to_mesh_clear()
        total += n
        parts[ob.name] = {"tris": n, "materials": [m.name for m in ob.data.materials],
                          "pivot": [round(v, 4) for v in ob.location], "rot": [round(math.degrees(v), 1) for v in ob.rotation_euler]}
    return total, parts


def main():
    made = []
    for blk in ([] if "--lineup" in ARGV else BLOCKS):
        sc = reset_scene()
        root = BUILDERS[blk]()
        out = os.path.join(REPO, "Art", blk, "hd2")
        os.makedirs(out, exist_ok=True)
        total, parts = report(root)
        print("[feHD2] %s: %d triangles (with bevels)" % (blk, total), flush=True)
        with open(os.path.join(out, "relatorio_hd2.json"), "w", encoding="utf-8") as f:
            json.dump({"block": blk, "triangles": total, "parts": parts,
                       "builder": "Art/feHD2/build_feHD2.py"}, f, indent=1)
        if RENDER:
            setup_render(sc)
            shoot(sc, os.path.join(out, "preview_front.png"), (-1.25, -1.9, 1.05), [root])
            shoot(sc, os.path.join(out, "preview_back.png"), (1.35, 1.7, 0.9), [root])
            shoot(sc, os.path.join(out, "preview_detail.png"), (-0.35, -1.0, 0.55), [root], lens=85, fill=0.45,
                  target=Vector((0.12, 0.0, AXZ + 0.05)))
            if blk == "feClutch":
                lever = bpy.data.objects["FeLever_Clutch"]
                for state, ang in (("engatada", -35), ("solta", 35)):
                    lever.rotation_euler.x = radians(ang)
                    shoot(sc, os.path.join(out, "preview_lever_%s.png" % state), (1.9, -0.9, 0.7), [root], fill=0.95)
                lever.rotation_euler.x = 0.0
        # save without the preview studio, so the .blend holds only the model
        for ob in list(bpy.data.objects):
            if ob.name.startswith("feHD2_"):
                bpy.data.objects.remove(ob)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, blk + "_hd2.blend"), compress=True)
        made.append(blk)
    if RENDER and (len(made) == len(ALL) or "--lineup" in ARGV):
        lineup()


def lineup():
    """All five side by side (Art/feHD2/lineup.png), loaded from the saved .blend files."""
    sc = reset_scene()
    roots = []
    for k, blk in enumerate(ALL):
        path = os.path.join(REPO, "Art", blk, "hd2", blk + "_hd2.blend")
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = list(src.objects)
        for ob in dst.objects:
            sc.collection.objects.link(ob)
            if ob.parent is None:
                ob.location.x = (k - 2) * 1.45
                roots.append(ob)
    bpy.context.view_layer.update()   # matrix_world of the moved roots (and children) for the framing
    setup_render(sc, (2400, 900))
    shoot(sc, os.path.join(HERE, "lineup.png"), (-0.35, -2.0, 0.85), roots, lens=50, fill=0.92)


if __name__ == "__main__":
    main()
