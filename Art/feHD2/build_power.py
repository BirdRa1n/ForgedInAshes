"""feHD2, second batch (2026-12-16): power and process blocks rebuilt as real machines.

    Motor a Vapor      feSteamEngine     locomotive-type fire-tube boiler + vertical twin-cylinder engine (slider-crank)
    Cano / Cano AP     fePipe, fePipeHP  flanged pipe with a sight-flow cross / lagged steam line with a forged cross
    Motores Elétricos  feElectricMotor, feElectricMotor2, feElectricMotor3 (TEFC induction motors, reducer, starter)
    Dínamos            feDynamo, feDynamo2 (open DC dynamo / generator set with exciter and switchboard)
    Inversor de Giro   feSpinInverter    reversing bevel box: input and output mitre gears on one axis, idler between
    Fundição           feM_Foundry       coal-fired crucible furnace with a stopper-rod nozzle over a covered launder

Uses the helpers and materials of build_feHD2.py. Same contracts as the old HD models (Art/feHD/README.md); the
names that drive code are listed in each builder.

    blender -b --factory-startup --python Art/feHD2/build_power.py -- [block ...] [--no-render] [--samples N]
"""
import json
import math
import os
import sys
from math import cos, sin, pi, radians

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_feHD2 as B  # noqa: E402
from build_feHD2 import (T, R, S, AX, Part, empty, bm_cyl, bm_box, bm_frustum, bm_prism, bm_lathe,  # noqa: E402
                         bm_ring_outline, polar, hex_nut, rivet, grease_nipple, anchor_bolt, nameplate, shaft,
                         coupling, set_collar, pillow_block, mitre_gear, SH_R, AXZ, RUST_A, RUST_B,
                         _nt, _link, _math, _range, _mix, _noise, _coords, _edge, _ao, _bump)

POWER = ["fePipe", "fePipeHP", "feElectricMotor", "feElectricMotor2", "feElectricMotor3", "feDynamo", "feDynamo2",
         "feSpinInverter", "feSteamEngine", "feM_Foundry"]


# =============================================================================================== materials
def mat_brick(name, c1, c2, mortar, soot=0.4):
    """Brickwork (stretcher bond) projected on vertical walls: u = x + y, v = z. Soot and heat stain by noise."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    co = _coords(nt)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(co, sep.inputs[0])
    u = _math(nt, "ADD", sep.outputs["X"], sep.outputs["Y"])
    cmb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u, cmb.inputs["X"])
    nt.links.new(sep.outputs["Z"], cmb.inputs["Y"])
    br = nt.nodes.new("ShaderNodeTexBrick")
    nt.links.new(cmb.outputs[0], br.inputs["Vector"])
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 0.23
    br.inputs["Row Height"].default_value = 0.075
    br.inputs["Mortar Size"].default_value = 0.009
    br.inputs["Mortar Smooth"].default_value = 0.3
    br.inputs["Bias"].default_value = 0.0
    _link(nt, c1, br.inputs["Color1"])
    _link(nt, c2, br.inputs["Color2"])
    _link(nt, mortar, br.inputs["Mortar"])
    n = _noise(nt, co, 9.0, 6.0, 0.6)
    fine = _noise(nt, co, 120.0, 3.0, 0.5)
    col = _mix(nt, _range(nt, fine, 0.3, 0.7, 0.0, 0.35), br.outputs["Color"], tuple(c * 0.6 for c in c1))
    sootm = _range(nt, _math(nt, "ADD", _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, 0.08)), 1.2),
                             _math(nt, "MULTIPLY", n, soot)), 0.35, 0.75, 0.0, 0.9)
    col = _mix(nt, sootm, col, (0.018, 0.016, 0.015))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(_range(nt, br.outputs["Fac"], 0.0, 1.0, 0.86, 0.95), bsdf.inputs["Roughness"])
    _bump(nt, bsdf, _math(nt, "ADD", _math(nt, "MULTIPLY", br.outputs["Fac"], -1.0),
                          _math(nt, "MULTIPLY", fine, 0.3)), 0.6, dist=0.004)
    return mat


def mat_lagging(name):
    """Boiler cleading: narrow wooden planks along X held by bands, oiled and dirty."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    co = _coords(nt)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(co, sep.inputs[0])
    # plank index from the angle around the X axis
    ang = nt.nodes.new("ShaderNodeMath")
    ang.operation = "ARCTAN2"
    nt.links.new(sep.outputs["Z"], ang.inputs[0])
    nt.links.new(sep.outputs["Y"], ang.inputs[1])
    pl = _math(nt, "FRACT", _math(nt, "MULTIPLY", ang.outputs[0], 40.0 / (2 * pi)))
    seam = _range(nt, _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", pl, 0.5)), 0.44, 0.5, 0.0, 1.0)
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type = "BANDS"
    w.bands_direction = "X"
    w.inputs["Scale"].default_value = 1.6
    w.inputs["Distortion"].default_value = 2.5
    w.inputs["Detail"].default_value = 4.0
    nt.links.new(co, w.inputs["Vector"])
    n = _noise(nt, co, 8.0, 6.0, 0.6)
    grain = _math(nt, "MULTIPLY", w.outputs["Fac"], _range(nt, n, 0.2, 0.8, 0.6, 1.0))
    col = _mix(nt, grain, (0.10, 0.05, 0.022), (0.19, 0.095, 0.04))
    col = _mix(nt, seam, col, (0.02, 0.012, 0.006))
    col = _mix(nt, _range(nt, n, 0.55, 0.75, 0.0, 0.6), col, (0.05, 0.045, 0.04))   # grey weathering
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(_range(nt, grain, 0.0, 1.0, 0.78, 0.6), bsdf.inputs["Roughness"])
    _bump(nt, bsdf, _math(nt, "ADD", _math(nt, "MULTIPLY", seam, -1.0), _math(nt, "MULTIPLY", grain, 0.3)), 0.4)
    return mat


def mat_coal(name):
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    n = _noise(nt, _coords(nt), 60.0, 6.0, 0.7)
    nt.links.new(_mix(nt, n, (0.008, 0.008, 0.009), (0.035, 0.034, 0.036)), bsdf.inputs["Base Color"])
    nt.links.new(_range(nt, n, 0.3, 0.7, 0.25, 0.6), bsdf.inputs["Roughness"])
    _bump(nt, bsdf, n, 0.6)
    return mat


def mat_glazed(name, color, rough=0.12):
    """Glazed porcelain (insulators): glossy, a little dirt in the grooves."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    ao = _ao(nt, 0.02)
    nt.links.new(_mix(nt, _range(nt, ao, 0.3, 1.0, 0.8, 0.0), color, (0.03, 0.025, 0.02)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    try:
        bsdf.inputs["Coat Weight"].default_value = 0.6
    except KeyError:
        pass
    return mat


def mat_dial(name):
    """Gauge / meter face: cream enamel with a darker ring of marks."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    co = _coords(nt)
    n = _noise(nt, co, 40.0, 4.0, 0.5)
    nt.links.new(_mix(nt, _range(nt, n, 0.6, 0.8, 0.0, 0.4), (0.62, 0.57, 0.45), (0.25, 0.2, 0.12)),
                 bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.3
    return mat


def mat_emit(name, color, strength, base=(0.05, 0.03, 0.02)):
    """Preview look of the effect materials (feHD_Molten / feHD_Glow): the game replaces them (FeBuild)."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    _link(nt, base, bsdf.inputs["Base Color"])
    _link(nt, color, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = 0.4
    return mat


def mat_glass(name, color=(0.012, 0.016, 0.018)):
    mat = bpy.data.materials.new(name)
    nt, bsdf = _nt(mat)
    _link(nt, color, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.05
    try:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    except KeyError:
        pass
    return mat


_make_base_materials = B.make_materials


def make_materials():
    _make_base_materials()
    M = B.MATS
    M["paint_blue"] = B.mat_painted("feHD3_PaintBlue", (0.022, 0.045, 0.078), wear=0.45, rust=0.32, seed=4.2)
    M["paint_black"] = B.mat_painted("feHD3_PaintBlack", (0.016, 0.016, 0.018), wear=0.4, rust=0.38, seed=5.5)
    M["paint_cream"] = B.mat_painted("feHD3_PaintCream", (0.34, 0.31, 0.24), wear=0.45, rust=0.3, seed=8.8)
    M["paint_green2"] = B.mat_painted("feHD3_PaintGreen", (0.040, 0.052, 0.026), wear=0.5, rust=0.35, seed=2.4)
    M["paint_grey2"] = B.mat_painted("feHD3_PaintGrey", (0.055, 0.058, 0.056), wear=0.45, rust=0.35, seed=6.1)
    M["brick"] = mat_brick("feHD3_BrickRed", (0.22, 0.075, 0.04), (0.16, 0.06, 0.035), (0.25, 0.23, 0.2))
    M["firebrick"] = mat_brick("feHD3_Firebrick", (0.42, 0.33, 0.21), (0.35, 0.27, 0.17), (0.3, 0.28, 0.25),
                               soot=0.8)
    M["refractory"] = B.mat_simple("feHD3_Castable", (0.30, 0.26, 0.20), 0.95, scale=30.0, bump=0.5)
    M["soot"] = B.mat_simple("feHD3_Soot", (0.014, 0.013, 0.012), 0.95, scale=50.0, bump=0.3)
    M["coal"] = mat_coal("feHD3_Coal")
    M["copper"] = B.mat_metal("feHD3_Copper", (0.62, 0.30, 0.17), (0.25, 0.5), rust=0.12)
    M["winding"] = B.mat_metal("feHD3_Winding", (0.30, 0.11, 0.045), (0.18, 0.3), rust=0.0, scale=200.0)
    M["porcelain"] = mat_glazed("feHD3_PorcelainBrown", (0.20, 0.075, 0.03))
    M["lagging"] = mat_lagging("feHD3_Lagging")
    M["cladding"] = B.mat_metal("feHD3_Cladding", (0.42, 0.42, 0.40), (0.45, 0.7), rust=0.35, scale=4.0)
    M["canvas"] = B.mat_simple("feHD3_LaggingCloth", (0.34, 0.31, 0.25), 0.95, scale=80.0, bump=0.5)
    M["dial"] = mat_dial("feHD3_Dial")
    M["glass"] = mat_glass("feHD3_Glass")
    M["rubber"] = B.mat_simple("feHD3_Rubber", (0.018, 0.018, 0.019), 0.7, scale=60.0, bump=0.1)
    M["slate"] = B.mat_simple("feHD3_Slate", (0.025, 0.027, 0.03), 0.45, scale=20.0, bump=0.05)
    M["crucible"] = B.mat_simple("feHD3_ClayGraphite", (0.06, 0.06, 0.06), 0.7, scale=25.0, bump=0.4)
    # effect materials: names the game swaps (FeBuild.ApplyMaterials)
    M["fx_liquid"] = mat_glass("feHD_Liquid", (0.03, 0.08, 0.1))
    M["fx_molten"] = mat_emit("feHD_Molten", (1.0, 0.55, 0.18), 12.0)
    M["fx_glow"] = mat_emit("feHD_Glow", (1.0, 0.35, 0.08), 6.0)


B.make_materials = make_materials


# =============================================================================================== helpers
def look(d):
    """Rotation matrix turning +Z into direction d."""
    return Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()


def seg(P, a, b, r, mat, segs=16, r2=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    P.put(bm_cyl(r, d.length, segs, r2=r2, M=T(*((a + b) / 2)) @ look(d)), mat)


def bar(P, a, b, w=0.03, t=0.006, mat="copper"):
    """Flat bar (bus bar) from a to b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    if d.length < 1e-4:
        return
    P.put(bm_box(w, t, d.length + t, M=T(*((a + b) / 2)) @ look(d)), mat)


def pipe_run(P, pts, r, mat, segs=16, elbow=1.25):
    """Pipe through the points, with a cast elbow (a ball) at each bend."""
    for a, b in zip(pts, pts[1:]):
        seg(P, a, b, r, mat, segs)
    for p in pts[1:-1]:
        P.put(bm_lathe([(0, -r * elbow), (r * elbow * 0.7, -r * elbow * 0.7), (r * elbow, 0),
                        (r * elbow * 0.7, r * elbow * 0.7), (0, r * elbow)], segs), mat, T(*p))


def flange(P, at, d, r_pipe, r_fl, t, bolts, mat="steel", nut="bolt", af=0.016, light=False):
    """Pipe flange at point `at` (its outer face), pipe along -d behind it. light: bare nuts (no washer, no stud
    end) for blocks placed by the hundred (pipes)."""
    M = T(*at) @ look(d)
    P.put(bm_lathe([(r_pipe, -t * 2.2), (r_pipe + 0.008, -t * 2.2), (r_fl * 0.72, -t), (r_fl, -t), (r_fl, -0.002),
                    (r_fl - 0.002, 0), (r_pipe, 0)], 32), mat, M)
    rb = (r_fl + r_pipe) / 2 + 0.004
    for k in range(bolts):
        a = 2 * pi * (k + 0.5) / bolts
        hex_nut(P, nut, M @ T(rb * cos(a), rb * sin(a), -t) @ R(180, "X"), af=af, h=af * 0.55,
                stud=0.0 if light else af * 0.4, washer=not light)


def dial_gauge(P, M, r=0.045, mat_case="brass"):
    """Pressure gauge / meter: case, face, glass bezel; face normal = local +Z of M."""
    P.put(bm_lathe([(0, -0.02), (r, -0.02), (r, 0.004), (r * 0.9, 0.008), (0, 0.008)], 24), mat_case, M)
    P.put(bm_cyl(r * 0.86, 0.002, 24, M=T(0, 0, 0.006)), "dial", M)
    P.put(bm_lathe([(r * 0.88, 0.006), (r * 0.98, 0.006), (r * 0.98, 0.011), (r * 0.88, 0.011)], 24), mat_case, M)
    for k in range(9):           # scale marks over 270 degrees
        a = radians(225 - 270 * k / 8)
        P.put(bm_box(0.0018, r * 0.16, 0.001, M=T(r * 0.72 * cos(a), r * 0.72 * sin(a), 0.0072) @ R(math.degrees(a) - 90, "Z")),
              "bolt", M)


def needle(name, M_face, parent, r=0.045, red=False):
    """Gauge needle as its own object (FeNeedle_*): pivot at the dial centre, turns about its local -Y (Unity +Z)."""
    n = Part(name)
    n.put(bm_box(0.003, 0.0016, r * 0.78, M=T(0, 0, r * 0.32)), "mark_red" if red else "bolt")
    n.put(bm_cyl(0.005, 0.003, 10, M=R(90, "X")), "bolt")
    loc = M_face.to_translation()
    # needle local Z = the face's up (+Y of M_face), local Y = the face normal (+Z of M_face)
    rot = (M_face.to_3x3() @ Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))).to_euler()
    # geometry: needle pointing up the face (+Z of M_face is the face normal, its +Y the face's up)
    ob = n.build(origin=loc, rot=(0, 0, 0), parent=parent, bevel=0.0)
    ob.rotation_euler = rot
    return ob


def ladder_tray(P, a, b, w, mat="steeldark"):
    """Cable tray: two side rails and rungs from a to b (straight run along one axis)."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    side = Vector((0, 0, 1)).cross(d)
    if side.length < 0.1:
        side = Vector((1, 0, 0))
    side.normalize()
    for s in (-1, 1):
        seg(P, a + side * s * w / 2, b + side * s * w / 2, 0.006, mat, 8)
    n = max(2, int((b - a).length / 0.12))
    for k in range(n + 1):
        p = a + (b - a) * k / n
        seg(P, p - side * w / 2, p + side * w / 2, 0.004, mat, 6)


def insulator(P, x, y, z, h=0.10, r=0.03):
    """Brown glazed post insulator with three sheds and a brass terminal on top."""
    prof = [(0, z), (r * 0.55, z)]
    for k in range(3):
        z0 = z + h * (0.12 + 0.28 * k)
        prof += [(r * 0.55, z0), (r, z0 + 0.012), (r * 0.98, z0 + 0.02), (r * 0.55, z0 + 0.03)]
    prof += [(r * 0.5, z + h), (0, z + h)]
    P.put(bm_lathe(prof, 20), "porcelain", T(x, y, 0))
    P.put(bm_lathe([(0, z + h), (0.008, z + h), (0.008, z + h + 0.03), (0, z + h + 0.03)], 10), "brass", T(x, y, 0))
    hex_nut(P, "brass", T(x, y, z + h + 0.012), af=0.02, h=0.008, washer=True)


def skid(P, x0, x1, y0, y1, h=0.12, cross=(), mat="paint_black", bolts=True):
    """Fabricated base of channels on the floor: perimeter + cross members at the given y."""
    w = 0.08
    for x in (x0 + w / 2, x1 - w / 2):
        P.put(bm_box(w, y1 - y0, h, M=T(x, (y0 + y1) / 2, h / 2)), mat)
    for y in (y0 + w / 2, y1 - w / 2) + tuple(cross):
        P.put(bm_box(x1 - x0 - 2 * w, w * 0.9, h * 0.92, M=T((x0 + x1) / 2, y, h * 0.46)), mat)
    if bolts:
        for x in (x0 + w / 2, x1 - w / 2):
            for y in (y0 + 0.08, y1 - 0.08):
                anchor_bolt(P, x, y, h)


def fins(P, yc, L, zc, r_in, h, n, mat, skip=((0, 22), (180, 50)), t=0.008, x0=0.0):
    """Axial cooling fins on a motor frame (axis Y): radial plates, none where the angles are skipped
    (a = 0 top, 180 bottom)."""
    for k in range(n):
        a = 360.0 * k / n
        if any(abs(((a - c + 180) % 360) - 180) < w for c, w in skip):
            continue
        P.put(bm_box(t, L, h, M=T(x0, yc, zc) @ R(a, "Y") @ T(0, 0, r_in + h / 2)), mat)


def cowl_grille(P, y, zc, r, mat, x0=0.0):
    """Fan cowl end: rim, three rings and six spokes (open between them, the fan shows)."""
    M = T(x0, y, zc) @ AX("Y")
    for rr in (r * 0.35, r * 0.62, r * 0.86):
        P.put(bm_lathe([(rr - 0.006, -0.004), (rr + 0.006, -0.004), (rr + 0.006, 0.004), (rr - 0.006, 0.004)], 32), mat, M)
    P.put(bm_lathe([(r * 0.95, -0.02), (r, -0.02), (r, 0.006), (r * 0.95, 0.006)], 40), mat, M)
    P.put(bm_lathe([(0.03, -0.006), (r * 0.2, -0.006), (r * 0.2, 0.006), (0.03, 0.006)], 20), mat, M)
    for k in range(6):
        a = 360.0 * k / 6
        P.put(bm_box(0.008, r * 0.78, 0.008, M=R(a, "Z") @ T(0, r * 0.59, 0)), mat, M)


def fan_impeller(P, y, r, blades=8, w=0.03, M0=None):
    """Motor cooling fan on the shaft (axis Y, local to the spinning part)."""
    M0 = M0 if M0 is not None else Matrix.Identity(4)
    P.put(bm_lathe([(0.02, y - w / 2), (0.05, y - w / 2), (0.05, y + w / 2), (0.02, y + w / 2)], 20), "paint_black",
          M0 @ AX("Y"))
    for k in range(blades):
        a = 360.0 * k / blades
        P.put(bm_box(0.006, w, r - 0.05, M=R(a, "Y") @ T(0, y, 0.05 + (r - 0.05) / 2) @ R(18, "Z")), "paint_black", M0)


def terminal_box(P, x, y, z, sx, sy, sz, mat, lid_axis="Z"):
    P.put(bm_box(sx, sy, sz, M=T(x, y, z + sz / 2)), mat)
    P.put(bm_box(sx + 0.012, sy + 0.012, 0.012, M=T(x, y, z + sz + 0.006)), mat)          # lid
    for sx_ in (-1, 1):
        for sy_ in (-1, 1):
            hex_nut(P, "bolt", T(x + sx_ * (sx / 2 - 0.006), y + sy_ * (sy / 2 - 0.006), z + sz + 0.012), af=0.012,
                    h=0.006, washer=False)


def gland(P, M, r=0.016):
    """Cable gland (brass) pointing along +Z of M."""
    P.put(bm_lathe([(0, 0), (r * 1.25, 0), (r * 1.25, 0.012), (r, 0.014), (r, 0.03), (r * 0.8, 0.036), (0, 0.036)],
                   6, a0=pi / 6), "brass", M)


def cable(P, pts, r=0.011, mat="rubber"):
    """Flexible cable through points (sagging handled by the points)."""
    for a, b in zip(pts, pts[1:]):
        seg(P, a, b, r, mat, 10)
    for p in pts[1:-1]:
        P.put(bm_lathe([(0, -r), (r, 0), (0, r)], 10), mat, T(*p))


def louvres(P, x, y, z, w, h, n, d, mat, axis="Y"):
    """Ventilation louvres on a vertical wall facing -Y (axis 'Y') or -X (axis 'X')."""
    for k in range(n):
        zz = z + h * (k + 0.5) / n
        if axis == "Y":
            P.put(bm_box(w, 0.004, h / n * 0.7, M=T(x, y - d, zz) @ R(-35, "X")), mat)
        else:
            P.put(bm_box(0.004, w, h / n * 0.7, M=T(x - d, y, zz) @ R(35, "Y")), mat)


def to_local(P, origin, rot):
    """Geometry put in world-aligned coordinates around `origin` -> the frame of an object rotated by `rot`."""
    Rm = Matrix.Translation(Vector(origin)) @ (Matrix.Rotation(radians(rot[2]), 4, "Z") @
                                               Matrix.Rotation(radians(rot[1]), 4, "Y") @
                                               Matrix.Rotation(radians(rot[0]), 4, "X"))
    P.bm.transform(Rm.inverted())


# =============================================================================================== pipes
ARMS = {"NX": (1, 0, 0), "PX": (-1, 0, 0), "NZ": (0, 1, 0), "PZ": (0, -1, 0), "PY": (0, 0, 1), "NY": (0, 0, -1)}


def build_pipe():
    """Cano: DN100 steel line. Core: cast-steel cross (a sphere with six bosses) with four sight-flow windows
    (feHD_Liquid: FxVisual colours it with the network's fluid). Arms (shown by PipeShape per connection): pipe with
    a butt weld at the core and a weld-neck flange bolted face to face at the block face."""
    base = empty("fePipe_Base")
    c = Part("fePipe_Core")
    c.put(bm_lathe([(0, -0.118)] + [(0.118 * sin(radians(a)), -0.118 * cos(radians(a))) for a in range(15, 180, 15)] +
                   [(0, 0.118)], 24), "iron")
    for d in ARMS.values():
        c.put(bm_lathe([(0, 0.06), (0.072, 0.06), (0.072, 0.128), (0.066, 0.135), (0, 0.135)], 24), "iron", look(d))
    for k in range(4):
        a = 45 + 90 * k
        M = R(a, "Z") @ T(0.108, 0, 0) @ AX("X")
        c.put(bm_lathe([(0.026, -0.01), (0.045, -0.01), (0.045, 0.012), (0.041, 0.016), (0.03, 0.016), (0.03, 0.006),
                        (0.026, 0.006)], 24), "steeldark", M)
        c.put(bm_cyl(0.029, 0.004, 20, M=T(0, 0, 0.006)), "fx_liquid", M)
        for j in range(4):
            b = pi / 4 + j * pi / 2
            hex_nut(c, "bolt", M @ T(0.037 * cos(b), 0.037 * sin(b), 0.016), af=0.009, h=0.005, washer=False)
    c.put(bm_lathe([(0, 0), (0.012, 0), (0.012, 0.012), (0, 0.012)], 6), "bolt", look((0.5, -0.5, -0.7)) @ T(0, 0, 0.112))
    c.build(origin=(0, 0, 0.5), parent=base)
    for name, d in ARMS.items():
        a = Part("FeArm_" + name)
        Mz = look(d)
        a.put(bm_lathe([(0, 0.125), (0.057, 0.125), (0.057, 0.44), (0, 0.44)], 24), "paint_grey2", Mz)
        a.put(bm_lathe([(0.055, 0.128), (0.061, 0.133), (0.055, 0.139)], 24), "steeldark", Mz)       # weld bead
        flange(a, tuple(Mz @ Vector((0, 0, 0.5))), d, 0.057, 0.112, 0.018, 8, mat="paint_grey2", af=0.017, light=True)
        a.put(bm_lathe([(0.062, 0.4985), (0.103, 0.4985), (0.103, 0.5), (0.062, 0.5)], 24), "rubber", Mz)   # gasket
        a.build(origin=(0, 0, 0.5), parent=base)
    return base


def build_pipe_hp():
    """Cano de Alta Pressão: steam line, lagged (mineral wool under aluminium cladding with bands and a red
    colour band), heavy weld-neck flanges with 8 studs; core: forged steel cross, bare, with a stamped plate."""
    base = empty("fePipeHP_Base")
    c = Part("fePipe_Core")
    h = 0.105
    c.put(bm_box(2 * h, 2 * h, 2 * h), "steeldark")
    for d in ARMS.values():
        c.put(bm_lathe([(0, 0.08), (0.078, 0.08), (0.078, 0.13), (0.072, 0.136), (0, 0.136)], 24), "steeldark",
              look(d))
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
        Md = look(d) @ T(0, 0, h)
        c.put(bm_box(0.09, 0.05, 0.002, M=Md @ T(0.0, 0.06, 0.001)), "brassdark")
    c.build(origin=(0, 0, 0.5), parent=base)
    for name, d in ARMS.items():
        a = Part("FeArm_" + name)
        Mz = look(d)
        a.put(bm_lathe([(0, 0.13), (0.06, 0.13), (0.06, 0.43), (0, 0.43)], 20), "steeldark", Mz)
        a.put(bm_lathe([(0.06, 0.15), (0.086, 0.165), (0.088, 0.17), (0.088, 0.40), (0.086, 0.405), (0.06, 0.42)],
                       32), "cladding", Mz)
        for z in (0.2, 0.36):
            a.put(bm_lathe([(0.0885, z - 0.008), (0.091, z - 0.008), (0.091, z + 0.008), (0.0885, z + 0.008)], 32),
                  "steeldark", Mz)
            a.put(bm_box(0.014, 0.012, 0.016, M=Mz @ T(0, 0.092, z)), "bolt")
        a.put(bm_lathe([(0.0884, 0.265), (0.0893, 0.265), (0.0893, 0.295), (0.0884, 0.295)], 32), "mark_red", Mz)
        flange(a, tuple(Mz @ Vector((0, 0, 0.5))), d, 0.064, 0.12, 0.024, 8, mat="steel", af=0.02, light=True)
        a.put(bm_lathe([(0.068, 0.4985), (0.105, 0.4985), (0.105, 0.5), (0.068, 0.5)], 24), "steeldark", Mz)
        a.build(origin=(0, 0, 0.5), parent=base)
    return base


# =============================================================================================== electric motors
def tefc_motor(P, F, zc, y0, y1, r, paint, cowl, fan_r, n_fins=24, x0=0.0, F_origin=(0, 0, AXZ),
               skip=((0, 22), (180, 50))):
    """Totally-enclosed fan-cooled induction motor along Y: finned frame y0..y1 (radius r), cast end shields with
    bearing caps, fan cowl from y1 for `cowl` m with the grille at the end. F (the spinning part) gets the fan."""
    M = T(x0, 0, zc) @ AX("Y")
    P.put(bm_lathe([(r * 0.92, y0), (r, y0 + 0.01), (r, y1 - 0.01), (r * 0.92, y1)], 40), paint, M)
    fins(P, (y0 + y1) / 2, y1 - y0 - 0.02, zc, r - 0.005, r * 0.16, n_fins, paint, skip=skip, x0=x0)
    for s, y in ((-1, y0), (1, y1)):    # end shields (domed) with bearing caps and bolts
        P.put(bm_lathe([(0, y + s * 0.045), (0.045, y + s * 0.045), (r * 0.45, y + s * 0.04), (r * 0.85, y + s * 0.022),
                        (r * 0.98, y + s * 0.006), (r * 0.98, y), (0, y)], 40), paint, M)
        P.put(bm_lathe([(0.03, y + s * 0.045), (0.05, y + s * 0.045), (0.05, y + s * 0.06), (0.03, y + s * 0.06)], 24),
              paint, M)
        for k in range(4):
            a = 2 * pi * (k + 0.5) / 4
            hex_nut(P, "bolt", T(x0 + r * 0.9 * cos(a), y, zc + r * 0.9 * sin(a)) @ AX("Y" if s > 0 else "-Y"),
                    af=0.014, h=0.008, washer=False)
    # cowl: sheet steel can with the grille end
    yc0, yc1 = y1 + 0.01, y1 + cowl
    P.put(bm_lathe([(r * 0.98, yc0), (r * 1.02, yc0), (r * 1.02, yc1 - 0.015), (r * 0.97, yc1), (r * 0.95, yc1),
                    (r * 0.99, yc1 - 0.015), (r * 0.98, yc0 + 0.01)], 40), paint, M)
    cowl_grille(P, yc1, zc, r * 0.97, paint, x0=x0)
    fan_impeller(F, yc0 + cowl * 0.45 - F_origin[1], fan_r, M0=T(x0 - F_origin[0], 0, zc - F_origin[2]))


def motor_stand(P, y0, y1, zc, r, floor, paint, frame="paint_black"):
    """Short cast feet under the frame on a fabricated stand (plates welded, lightening holes) down to the rails."""
    zf = zc - r - 0.025                        # underside of the feet = top of the stand
    hx = r * 0.78
    for y in (y0 + 0.06, y1 - 0.06):
        for s in (-1, 1):
            P.put(bm_frustum(0.035, 0.04, 0.02, 0.03, zf, zc - r * 0.7, cx=s * hx * 0.88, cy=y), paint)
            P.put(bm_box(0.08, 0.1, 0.02, M=T(s * hx, y, zf + 0.01)), paint)
            hex_nut(P, "bolt", T(s * hx, y, zf + 0.02), af=0.018, h=0.01, stud=0.008)
    L = y1 - y0
    P.put(bm_box(2 * hx + 0.1, L, 0.025, M=T(0, (y0 + y1) / 2, zf - 0.0125)), frame)
    for s in (-1, 1):
        P.put(bm_box(0.02, L - 0.02, zf - 0.025 - floor, M=T(s * hx, (y0 + y1) / 2, (zf - 0.025 + floor) / 2)), frame)
        P.put(bm_box(0.004, L * 0.55, (zf - floor) * 0.45, M=T(s * (hx + 0.009), (y0 + y1) / 2, (zf + floor) / 2)), "soot")
    for y in (y0 + 0.01, y1 - 0.01):
        P.put(bm_box(2 * hx, 0.02, zf - 0.025 - floor, M=T(0, y, (zf - 0.025 + floor) / 2)), frame)
    P.put(bm_box(2 * hx + 0.1, L + 0.04, 0.02, M=T(0, (y0 + y1) / 2, floor + 0.01)), frame)


def motor_feet(P, ys, zc, r, floor, half_x, paint, w=0.06):
    for y in ys:
        for s in (-1, 1):
            x = s * half_x
            P.put(bm_frustum(w * 0.7, 0.05, w * 0.45, 0.04, floor, zc - r * 0.55, cx=x * 0.85, cy=y), paint)
            P.put(bm_box(w * 1.4, 0.11, 0.022, M=T(x, y, floor + 0.011)), paint)
            hex_nut(P, "bolt", T(x, y, floor + 0.022), af=0.02, h=0.012, stud=0.01)


def build_motor_small(blk, spin_name, r, y0, y1, cowl, paint, wire, big=False):
    base = Part(blk + "_Base")
    F = Part(spin_name)
    zc = AXZ
    # base frame: two slide rails with tension bolts (to move the motor for belts), on the floor
    for s in (-1, 1):
        base.put(bm_box(0.06, 0.62 if big else 0.52, 0.05, M=T(s * (r + 0.02), 0, 0.025)), "paint_black")
        base.put(bm_box(0.04, 0.62 if big else 0.52, 0.012, M=T(s * (r + 0.02), 0, 0.056)), "steeldark")
        for sy in (-1, 1):
            anchor_bolt(base, s * (r + 0.02), sy * (0.28 if big else 0.23), 0.05)
            base.put(bm_box(0.05, 0.02, 0.05, M=T(s * (r + 0.02), sy * (0.3 if big else 0.25), 0.075)), "paint_black")
            seg(base, (s * (r + 0.02), sy * (0.3 if big else 0.25), 0.08),
                (s * (r + 0.02), sy * (0.18 if big else 0.14), 0.08), 0.007, "bolt", 8)
    tefc_motor(base, F, zc, y0, y1, r, paint, cowl, r * 0.88, n_fins=28 if big else 24,
               skip=((0, 18), (90, 25), (180, 50)) if big else ((0, 25), (180, 50)))
    motor_stand(base, y0, y1, zc, r, 0.062, paint)
    # terminal box with cable gland; the cable goes to the wire post (WireOffset)
    tx, ty, tz = wire
    if big:
        terminal_box(base, r + 0.04, 0.0, zc - 0.05, 0.08, 0.16, 0.13, paint)
        gland(base, T(r + 0.04, 0.0, zc + 0.092))
        cable(base, [(r + 0.04, 0.0, zc + 0.12), (r + 0.04, 0.02, zc + 0.2), (tx, ty, tz - 0.17)])
        base.put(bm_box(0.03, 0.03, 0.35, M=T(tx, ty + 0.06, zc + 0.08)), "paint_black")      # post for the insulator
        base.put(bm_box(0.06, 0.08, 0.012, M=T(tx, ty + 0.02, tz - 0.115)), "paint_black")
        insulator(base, tx, ty, tz - 0.11, h=0.08, r=0.025)
    else:
        terminal_box(base, 0.0, 0.03, zc + r - 0.01, 0.13, 0.14, 0.075, paint)
        gland(base, T(0.0, -0.04, zc + r + 0.03) @ AX("-Y"))
        zt = zc + r - 0.01 + 0.075 + 0.012
        insulator(base, tx, ty, zt, h=tz - zt - 0.03, r=0.024)
    # lifting eye, nameplate, drain plugs
    ex = -0.05 if not big else 0.0
    base.put(bm_ring_outline([polar(0.03, 2 * pi * k / 20) for k in range(20)], 0.017, -0.005, 0.005), "steeldark",
             T(ex, y0 + 0.08, zc + r + 0.045) @ R(90, "Y"))
    base.put(bm_cyl(0.012, 0.03, 12, M=T(ex, y0 + 0.08, zc + r + 0.01)), "steeldark")
    nameplate(base, T(-r - 0.012, (y0 + y1) / 2, zc + 0.02) @ R(90, "Z"), w=0.12, h=0.06)
    base.put(bm_box(0.012, 0.012, 0.006, M=T(0, y0 + 0.05, zc - r - 0.003)), "brass")
    if big:   # regreasable bearings
        for y, s in ((y0, -1), (y1, 1)):
            grease_nipple(base, T(0, y + s * 0.03, zc + r * 0.62) @ R(-s * 30, "X"))
    ob = base.build()
    shaft(F, -0.40, 0.40, r=0.03, keyways=(-0.43, 0.43))
    for s in (-1, 1):
        coupling(F, s, hub_len=0.09)
    F.build(origin=(0, 0, AXZ), parent=ob)
    empty("WireOffset", wire, parent=ob)
    return ob


def build_motor1():
    """Motor Elétrico: 4 kW-class TEFC induction motor (double-ended shaft), feet on slide rails, terminal box
    on top with a cable to the post insulator. Contracts: FeSpin_Motor1 (axis Y, z 0.5), WireOffset."""
    return build_motor_small("feElectricMotor", "FeSpin_Motor1", 0.15, -0.21, 0.14, 0.12, "paint_blue",
                             (0.0, 0.05, 0.86))


def build_motor2():
    """Motor Elétrico 2: bigger frame, side terminal box, regreasable bearings, two lifting eyes."""
    return build_motor_small("feElectricMotor2", "FeSpin_Motor2", 0.195, -0.25, 0.15, 0.13, "paint_grey2",
                             (0.2, 0.08, 0.9), big=True)


def reducer(P, x, yA, yB, zin, zout, paint, w=0.36):
    """Helical gear reducer housing between two shafts at zin and zout (axis Y), face yA (towards -Y) to yB."""
    zt, zb = max(zin, zout) + 0.2, min(zin, zout) - 0.2
    ym = (yA + yB) / 2
    L = yB - yA
    P.put(bm_box(w, L, zt - zb, M=T(x, ym, (zt + zb) / 2)), paint)
    for zz in (zin, zout):         # bearing bosses on both faces
        for y, s in ((yA, -1), (yB, 1)):
            P.put(bm_lathe([(0.04, y), (0.11, y), (0.11, y + s * 0.03), (0.04, y + s * 0.03)], 32), paint,
                  T(x, 0, zz) @ AX("Y"))
            for k in range(6):
                a = 2 * pi * k / 6
                hex_nut(P, "bolt", T(x + 0.085 * cos(a), y + s * 0.03, zz + 0.085 * sin(a)) @ AX("Y" if s > 0 else "-Y"),
                        af=0.014, h=0.008, washer=False)
    # split flange (horizontal) and its bolts, ribs, breather, oil level glass, drain, lifting lugs
    zs = (zin + zout) / 2
    P.put(bm_box(w + 0.05, L + 0.04, 0.03, M=T(x, ym, zs)), paint)
    for k in range(4):
        for s in (-1, 1):
            hex_nut(P, "bolt", T(x + s * (w / 2 + 0.012), yA + 0.03 + (L - 0.06) * k / 3, zs + 0.015), af=0.016,
                    h=0.009, stud=0.008)
    for s in (-1, 1):
        for zz in (zb + 0.12, zt - 0.12):
            P.put(bm_box(0.025, L * 0.8, 0.05, M=T(x + s * (w / 2 + 0.012), ym, zz)), paint)
    P.put(bm_lathe([(0, zt), (0.022, zt), (0.022, zt + 0.03), (0.03, zt + 0.035), (0.03, zt + 0.05), (0, zt + 0.055)],
                   12), "brass", T(x + 0.08, ym, 0))
    P.put(bm_lathe([(0, -0.004), (0.022, -0.004), (0.022, 0.006), (0, 0.006)], 16), "brass",
          T(x + w / 2 + 0.004, ym, zb + 0.18) @ AX("X"))
    P.put(bm_cyl(0.015, 0.004, 16, M=T(x + w / 2 + 0.01, ym, zb + 0.18) @ AX("X")), "glass")
    hex_nut(P, "bolt", T(x + w / 2, ym + 0.05, zb + 0.04) @ AX("X"), af=0.02, h=0.01, washer=False)
    for s in (-1, 1):
        P.put(bm_ring_outline([polar(0.035, 2 * pi * k / 16) for k in range(16)], 0.018, -0.008, 0.008), paint,
              T(x + s * (w / 2 - 0.05), ym, zt + 0.03) @ R(90, "Y"))
    nameplate(P, T(x - w / 2 - 0.002, ym, zs + 0.12) @ R(90, "Z"), w=0.12, h=0.06)


def coupling_guard(P, x, y0, y1, zc, r, mat="hazard"):
    """Bolted guard over a shaft coupling: half-round sheet with perforations and feet."""
    M = T(x, 0, zc) @ AX("Y")
    P.put(bm_lathe([(r, y0), (r + 0.006, y0), (r + 0.006, y1), (r, y1)], 24), mat, M)
    for y in (y0 + 0.02, y1 - 0.02):
        P.put(bm_lathe([(r + 0.006, y - 0.01), (r + 0.018, y - 0.01), (r + 0.018, y + 0.01), (r + 0.006, y + 0.01)], 24),
              mat, M)


def build_motor3():
    """Motor Elétrico Industrial (3x2x3): 75 kW-class TEFC motor on a pedestal, flexible jaw coupling under a
    guard, two-stage helical reducer down to the output shaft (z 0.5, front face), star-delta starter cabinet
    with meters and push buttons, cable tray and the line insulator (WireOffset). Contracts: FeSpin_Motor3Out
    (output, axis Y, front), FeSpin_Motor3Fan (fan in the cowl), WireOffset."""
    P = Part("feElectricMotor3_Base")
    fan = Part("FeSpin_Motor3Fan")
    zc = 1.05
    skid(P, -1.45, 1.45, -1.45, 1.45, h=0.14, cross=(-0.75, 0.0, 0.75))
    # pedestal under the motor
    P.put(bm_box(0.9, 1.25, 0.08, M=T(0, 0.25, 0.18)), "paint_black")
    for x in (-0.38, 0.38):
        for y in (-0.3, 0.8):
            P.put(bm_frustum(0.08, 0.08, 0.06, 0.06, 0.22, 0.55, cx=x, cy=y), "paint_black")
    P.put(bm_box(0.95, 1.25, 0.05, M=T(0, 0.25, 0.57)), "paint_black")
    tefc_motor(P, fan, zc, -0.42, 0.92, 0.44, "paint_blue", 0.36, 0.40, n_fins=36, F_origin=(0, 1.12, zc),
               skip=((0, 18), (90, 22), (180, 55)))
    motor_feet(P, (-0.28, 0.78), zc, 0.44, 0.595, 0.36, "paint_blue", w=0.08)
    terminal_box(P, 0.46, 0.25, zc - 0.05, 0.12, 0.3, 0.24, "paint_blue")
    gland(P, T(0.46, 0.25, zc + 0.20))
    nameplate(P, T(-0.452, 0.25, zc + 0.08) @ R(90, "Z"), w=0.2, h=0.1)
    for y in (-0.25, 0.75):
        P.put(bm_ring_outline([polar(0.05, 2 * pi * k / 20) for k in range(20)], 0.028, -0.008, 0.008), "steeldark",
              T(0, y, zc + 0.5) @ R(90, "Y"))
        P.put(bm_cyl(0.018, 0.06, 12, M=T(0, y, zc + 0.46)), "steeldark")
    for y, s in ((-0.42, -1), (0.92, 1)):
        grease_nipple(P, T(0.0, y + s * 0.04, zc + 0.3))
    # reducer between motor (zc) and output (0.5)
    reducer(P, 0.0, -1.08, -0.62, zc, AXZ, "paint_blue", w=0.42)
    P.put(bm_box(0.5, 0.5, 0.16, M=T(0, -0.85, 0.22)), "paint_black")
    coupling_guard(P, 0.0, -0.62, -0.46, zc, 0.13)
    # starter cabinet on the right front corner
    cx, cy = 1.08, -0.85
    P.put(bm_box(0.5, 0.4, 1.55, M=T(cx, cy, 0.14 + 0.775)), "paint_grey2")
    P.put(bm_box(0.46, 0.012, 1.45, M=T(cx, cy - 0.206, 0.14 + 0.775)), "paint_grey2")       # door
    for z in (0.4, 1.4):
        P.put(bm_cyl(0.01, 0.06, 10, M=T(cx - 0.235, cy - 0.21, z)), "steeldark")             # hinges
    P.put(bm_box(0.02, 0.03, 0.12, M=T(cx + 0.19, cy - 0.225, 0.95)), "bolt")                 # handle
    for k, x in enumerate((cx - 0.11, cx + 0.11)):                                             # ammeter, voltmeter
        dial_gauge(P, T(x, cy - 0.212, 1.42) @ R(90, "X"), r=0.055, mat_case="bolt")
    for k, (col, x) in enumerate((("mark_green", cx - 0.08), ("mark_red", cx + 0.08))):       # start / stop
        P.put(bm_lathe([(0, 0), (0.028, 0), (0.028, 0.012), (0, 0.012)], 16), "bolt", T(x, cy - 0.212, 1.15) @ R(90, "X"))
        P.put(bm_lathe([(0, 0.012), (0.02, 0.012), (0.019, 0.026), (0, 0.028)], 16), col, T(x, cy - 0.212, 1.15) @ R(90, "X"))
    P.put(bm_cyl(0.05, 0.02, 20, M=T(cx, cy - 0.215, 0.7) @ R(90, "X")), "paint_yellow")     # main switch
    P.put(bm_box(0.022, 0.03, 0.14, M=T(cx, cy - 0.235, 0.7) @ R(30, "Y")), "mark_red")
    louvres(P, cx, cy - 0.2, 0.25, 0.3, 0.2, 5, 0.012, "paint_grey2")
    P.put(bm_prism([(-0.06, 0), (0.06, 0), (0, 0.1)], 0, 0.002, M=T(cx, cy - 0.214, 1.62) @ R(90, "X")), "paint_yellow")
    # cable tray from the cabinet to the motor terminal box, and up to the line insulators
    ladder_tray(P, (cx, cy + 0.1, 1.78), (cx, 0.25, 1.78), 0.16)
    ladder_tray(P, (cx, 0.25, 1.78), (0.46, 0.25, 1.78), 0.16)
    for p in ((cx, cy + 0.1), (cx, 0.25)):
        seg(P, (p[0], p[1], 1.69), (p[0], p[1], 1.78), 0.012, "steeldark", 8)
    cable(P, [(0.46, 0.25, zc + 0.23), (0.46, 0.25, 1.5), (0.5, 0.25, 1.76)], r=0.02)
    seg(P, (0.0, 0.35, 1.5), (0.0, 0.35, 1.86), 0.025, "paint_black", 12)
    seg(P, (-0.2, 0.35, 1.86), (0.2, 0.35, 1.86), 0.02, "paint_black", 10)
    P.put(bm_box(0.06, 0.06, 0.05, M=T(0, 0.35, 1.5)), "paint_black")
    for x in (-0.15, 0.0, 0.15):
        insulator(P, x, 0.35, 1.88, h=0.06, r=0.022)
    cable(P, [(0.46, 0.25, 1.79), (0.2, 0.3, 1.82), (0.0, 0.35, 1.86)], r=0.015)
    ob = P.build()
    out = Part("FeSpin_Motor3Out")
    shaft(out, -1.42, -1.04, r=0.045)
    coupling(out, -1, face=1.5, hub_len=0.09)
    out.build(origin=(0, 0, AXZ), parent=ob)
    fan.build(origin=(0, 1.12, zc), parent=ob)
    empty("WireOffset", (0.0, 0.35, 2.1), parent=ob)
    return ob


# =============================================================================================== dynamos
def commutator(F, y0, y1, r, bars=24, y_off=0.0):
    """Copper bars with mica between them, risers to the winding (local to the spinning part, axis Y)."""
    F.put(bm_lathe([(0.03, y0), (r * 0.88, y0), (r * 0.88, y1), (0.03, y1)], 32), "slate", AX("Y"))
    for k in range(bars):
        a = 360.0 * k / bars
        F.put(bm_box(2 * pi * r / bars * 0.8, y1 - y0, 0.012, M=R(a, "Y") @ T(0, (y0 + y1) / 2, r - 0.006)), "copper")
        F.put(bm_box(2 * pi * r / bars * 0.5, 0.02, 0.025, M=R(a, "Y") @ T(0, y1 + 0.006, r + 0.006)), "copper")


def armature(F, y0, y1, r, slots=18):
    """Laminated armature core with slots and the winding overhangs at both ends (axis Y)."""
    F.put(bm_lathe([(0.03, y0), (r, y0), (r, y1), (0.03, y1)], 40), "steeldark", AX("Y"))
    for k in range(slots):
        a = 360.0 * k / slots
        F.put(bm_box(0.012, y1 - y0 + 0.002, 0.012, M=R(a, "Y") @ T(0, (y0 + y1) / 2, r - 0.004)), "winding")
    for y, s in ((y0, -1), (y1, 1)):
        F.put(bm_lathe([(r * 0.55, y), (r * 0.98, y), (r * 1.0, y + s * 0.02), (r * 0.85, y + s * 0.035),
                        (r * 0.55, y + s * 0.03)], 36), "winding", AX("Y"))


def brush_gear(P, yc, zc, r, n=4, x0=0.0):
    """Brush rocker ring with n brush holders on studs, springs and braided leads (static)."""
    M = T(x0, yc, zc) @ AX("Y")
    P.put(bm_lathe([(r + 0.05, -0.01), (r + 0.065, -0.01), (r + 0.065, 0.01), (r + 0.05, 0.01)], 32), "slate", M)
    for k in range(n):
        a = 360.0 * k / n + 45
        Mk = M @ R(a, "Z")
        P.put(bm_box(0.012, 0.012, 0.06, M=T(0, r + 0.03, 0) @ R(90, "X")), "brass", Mk)     # stud
        P.put(bm_box(0.026, 0.022, 0.03, M=T(0, r + 0.014, 0)), "brass", Mk)                     # holder
        P.put(bm_box(0.02, 0.016, 0.024, M=T(0, r + 0.0, 0)), "soot", Mk)                        # carbon
        P.put(bm_box(0.004, 0.03, 0.004, M=T(0.012, r + 0.035, 0) @ R(-20, "Z")), "spring", Mk)
        seg(P, Mk @ Vector((0.008, r + 0.03, 0.01)), Mk @ Vector((0.0, r + 0.06, 0.012)), 0.004, "copper", 6)


def build_dynamo():
    """Dínamo: open-type 4-pole DC dynamo. Cast yoke with the pole bolts, drive-end shield, commutator end open
    (spider bracket) so the commutator and the brushes show; terminal board on top with two post insulators
    (WireOffset). Contracts: FeSpin_DynamoArmature (axis Y, z 0.5), WireOffset."""
    P = Part("feDynamo_Base")
    F = Part("FeSpin_DynamoArmature")
    zc, r = AXZ, 0.19
    for s in (-1, 1):
        P.put(bm_box(0.07, 0.5, 0.05, M=T(s * 0.2, 0, 0.025)), "paint_black")
        for sy in (-1, 1):
            anchor_bolt(P, s * 0.2, sy * 0.21, 0.05)
    Mz = T(0, 0, zc) @ AX("Y")
    P.put(bm_lathe([(r * 0.86, -0.15), (r, -0.15), (r + 0.008, -0.14), (r + 0.008, 0.12), (r, 0.13), (r * 0.86, 0.13)],
                   40), "paint_green2", Mz)
    for k in range(4):                     # pole shoes inside and their bolts outside
        a = 45 + 90 * k
        P.put(bm_box(0.11, 0.24, 0.05, M=T(0, 0, zc) @ R(a, "Y") @ T(0, -0.01, r - 0.045)), "winding")
        P.put(bm_box(0.07, 0.2, 0.03, M=T(0, 0, zc) @ R(a, "Y") @ T(0, -0.01, r - 0.07)), "steeldark")
        hex_nut(P, "bolt", T(0, 0, zc) @ R(a, "Y") @ T(0, -0.01, r + 0.008), af=0.024, h=0.012, washer=False)
    motor_stand(P, -0.15, 0.13, zc, r, 0.05, "paint_green2")
    # drive end (-Y): closed shield with ventilation slots and the bearing
    P.put(bm_lathe([(0, -0.2), (0.06, -0.2), (0.07, -0.19), (r * 0.6, -0.18), (r, -0.155), (r, -0.15), (0, -0.15)], 40),
          "paint_green2", Mz)
    for k in range(6):
        a = 360 * k / 6 + 30
        P.put(bm_box(0.05, 0.004, 0.02, M=T(0, -0.181, zc) @ R(a, "Y") @ T(0, 0, r * 0.6)), "soot")
    grease_nipple(P, T(0, -0.19, zc + 0.07))
    # commutator end (+Y): spider bracket with three arms to the bearing housing
    for k in range(3):
        a = 90 + 120 * k
        Mk = T(0, 0, zc) @ R(a, "Y")
        P.put(bm_box(0.03, 0.12, 0.025, M=Mk @ T(0, 0.19, r * 0.55) @ R(-25, "X")), "paint_green2")
    P.put(bm_lathe([(0.03, 0.22), (0.065, 0.22), (0.065, 0.27), (0.03, 0.27)], 24), "paint_green2", Mz)
    grease_nipple(P, T(0, 0.245, zc + 0.065))
    brush_gear(P, 0.185, zc, 0.07)
    # terminal board on top with the two line terminals (insulators)
    P.put(bm_box(0.2, 0.12, 0.014, M=T(0, 0.04, zc + r + 0.02)), "slate")
    for s in (-1, 1):
        P.put(bm_box(0.03, 0.03, 0.02, M=T(s * 0.08, 0.06, zc + r + 0.0)), "paint_green2")
        insulator(P, s * 0.06, 0.04, zc + r + 0.027, h=0.22, r=0.026)
        seg(P, (s * 0.06, 0.1, zc + r + 0.03), (s * 0.05, 0.185, zc + 0.12), 0.005, "copper", 6)
    nameplate(P, T(-r - 0.01, -0.01, zc) @ R(90, "Z"), w=0.11, h=0.06)
    P.put(bm_box(0.004, 0.24, 0.012, M=T(-r - 0.009, -0.01, zc + 0.05)), "brass")           # pinstripe band
    ob = P.build()
    shaft(F, -0.40, 0.40, r=0.03, keyways=(-0.43, 0.43))
    for s in (-1, 1):
        coupling(F, s, hub_len=0.09)
    armature(F, -0.11, 0.08, 0.125)
    commutator(F, 0.13, 0.20, 0.07)
    F.build(origin=(0, 0, AXZ), parent=ob)
    empty("WireOffset", (0.0, 0.04, 1.02), parent=ob)
    return ob


def build_dynamo2():
    """Dínamo Industrial (3x2x3): generator set. Speed-increasing gearbox at the input (z 0.5, front), main
    generator (z 1.05) with louvred frame, exciter at the back with its armature, commutator and brushes in the
    open (FeSpin_Dynamo2Rotor), slate switchboard with meters, knife switches and the field rheostat, copper bars
    up to the line insulators (WireOffset). Contracts: FeSpin_Dynamo2In, FeSpin_Dynamo2Rotor, WireOffset."""
    P = Part("feDynamo2_Base")
    zc = 1.05
    skid(P, -1.45, 1.45, -1.45, 1.45, h=0.14, cross=(-0.75, 0.0, 0.75))
    P.put(bm_box(1.0, 1.65, 0.08, M=T(0, 0.35, 0.18)), "paint_black")
    for x in (-0.42, 0.42):
        for y in (-0.35, 0.45, 1.1):
            P.put(bm_frustum(0.08, 0.08, 0.06, 0.06, 0.22, 0.52, cx=x, cy=y), "paint_black")
    P.put(bm_box(1.05, 1.65, 0.05, M=T(0, 0.35, 0.545)), "paint_black")
    # main generator
    r = 0.47
    Mz = T(0, 0, zc) @ AX("Y")
    P.put(bm_lathe([(r * 0.9, -0.48), (r, -0.47), (r, 0.88), (r * 0.9, 0.89)], 48), "paint_green2", Mz)
    for y in (-0.42, 0.83):
        P.put(bm_lathe([(r, y - 0.03), (r + 0.025, y - 0.03), (r + 0.025, y + 0.03), (r, y + 0.03)], 48), "paint_green2", Mz)
    for a in (65, 90, 115, 245, 270, 295):  # ventilation windows with bars, on the sides
        for j in range(3):
            Mv = T(0, 0, zc) @ R(a, "Y") @ T(0, -0.15 + 0.3 * j, r)
            P.put(bm_box(0.16, 0.2, 0.004, M=Mv), "soot")
            for k in range(4):
                P.put(bm_box(0.012, 0.2, 0.008, M=Mv @ T(-0.06 + 0.04 * k, 0, 0.004)), "paint_green2")
    for y, s in ((-0.48, -1), (0.89, 1)):
        P.put(bm_lathe([(0, y + s * 0.07), (0.1, y + s * 0.07), (0.12, y + s * 0.06), (r * 0.7, y + s * 0.03),
                        (r * 0.95, y)], 48), "paint_green2", Mz)
    motor_feet(P, (-0.3, 0.72), zc, r, 0.57, 0.4, "paint_green2", w=0.08)
    terminal_box(P, -0.5, 0.2, zc - 0.1, 0.12, 0.32, 0.26, "paint_green2")
    nameplate(P, T(0.482, 0.2, zc + 0.1) @ R(-90, "Z"), w=0.22, h=0.11)
    for y in (-0.2, 0.6):
        P.put(bm_ring_outline([polar(0.05, 2 * pi * k / 20) for k in range(20)], 0.028, -0.008, 0.008), "steeldark",
              T(0, y, zc + r + 0.05) @ R(90, "Y"))
        P.put(bm_cyl(0.018, 0.06, 12, M=T(0, y, zc + r + 0.01)), "steeldark")
    # exciter at the back: small yoke, open commutator end
    re_ = 0.22
    Me = T(0, 0, zc) @ AX("Y")
    P.put(bm_lathe([(re_ * 0.85, 0.97), (re_, 0.98), (re_, 1.22), (re_ * 0.85, 1.23)], 36), "paint_green2", Me)
    P.put(bm_lathe([(0.1, 0.96), (r * 0.6, 0.94), (r * 0.6, 0.97), (0.1, 0.99)], 36), "paint_green2", Me)
    for k in range(3):
        a = 90 + 120 * k
        P.put(bm_box(0.03, 0.12, 0.025, M=T(0, 0, zc) @ R(a, "Y") @ T(0, 1.28, re_ * 0.6) @ R(-25, "X")), "paint_green2")
    P.put(bm_lathe([(0.03, 1.33), (0.06, 1.33), (0.06, 1.37), (0.03, 1.37)], 24), "paint_green2", Me)
    brush_gear(P, 1.27, zc, 0.08)
    # switchboard on the left
    sx, sy = -1.12, 0.1
    P.put(bm_box(0.06, 0.9, 1.6, M=T(sx, sy, 0.14 + 0.8)), "slate")
    for y in (sy - 0.43, sy + 0.43):
        P.put(bm_box(0.08, 0.06, 1.65, M=T(sx + 0.03, y, 0.14 + 0.825)), "paint_black")
    for k, y in enumerate((sy - 0.25, sy, sy + 0.25)):
        dial_gauge(P, T(sx + 0.032, y, 1.48) @ R(90, "Y") @ R(90, "Z"), r=0.07, mat_case="bolt")
    for y in (sy - 0.18, sy + 0.18):          # knife switches: base, hinge, copper blades, black handle
        Mk = T(sx + 0.03, y, 1.08)
        P.put(bm_box(0.012, 0.16, 0.24, M=Mk), "slate")
        for j in (-0.04, 0.04):
            P.put(bm_box(0.03, 0.012, 0.03, M=Mk @ T(0.02, j, -0.09)), "copper")
            P.put(bm_box(0.03, 0.012, 0.03, M=Mk @ T(0.02, j, 0.09)), "copper")
            P.put(bm_box(0.008, 0.008, 0.2, M=Mk @ T(0.045, j, 0.0) @ R(-12, "Y")), "copper")
        P.put(bm_box(0.012, 0.1, 0.012, M=Mk @ T(0.066, 0, 0.095)), "slate")
        P.put(bm_cyl(0.012, 0.07, 10, M=Mk @ T(0.11, 0, 0.1) @ R(90, "Y")), "bolt")
    Mr = T(sx + 0.03, sy, 0.62) @ R(90, "Y")               # field rheostat: dial of studs and a handwheel
    P.put(bm_cyl(0.12, 0.012, 32, M=T(0, 0, 0.006)), "slate", Mr)
    for k in range(14):
        a = radians(200 - 220 * k / 13)
        P.put(bm_cyl(0.008, 0.008, 8, M=T(0.1 * cos(a), 0.1 * sin(a), 0.016)), "brass", Mr)
    P.put(bm_ring_outline([polar(0.08, 2 * pi * k / 24) for k in range(24)], 0.07, 0.04, 0.05), "bolt", Mr)
    for k in range(3):
        P.put(bm_box(0.006, 0.07, 0.006, M=R(120 * k, "Z") @ T(0, 0.037, 0.045)), "bolt", Mr)
    for y in (sy - 0.33, sy + 0.33):          # fuses
        P.put(bm_box(0.03, 0.03, 0.14, M=T(sx + 0.045, y, 1.08)), "porcelain")
    # copper bars from the board up and over to the line insulators
    for j, x in enumerate((-0.15, 0.0, 0.15)):
        pts = [(sx + 0.04, sy - 0.1 + 0.1 * j, 1.72), (sx + 0.04, sy - 0.1 + 0.1 * j, 1.84),
               (x, sy - 0.1 + 0.1 * j, 1.84), (x, 0.35, 1.84)]
        for a, b in zip(pts, pts[1:]):
            bar(P, a, b)
        insulator(P, x, 0.35, 1.848, h=0.07, r=0.022)
    seg(P, (sx + 0.03, sy, 1.74), (sx + 0.03, sy, 1.84), 0.02, "paint_black", 8)
    P.put(bm_box(0.02, 0.02, 0.4, M=T(0, 0.45, 1.64)), "paint_black")
    P.put(bm_box(0.36, 0.06, 0.02, M=T(0, 0.35, 1.835)), "paint_black")
    seg(P, (0, 0.45, 1.44), (0, 0.4, zc + r - 0.02), 0.02, "paint_black", 8)
    # input gearbox (speed increaser)
    reducer(P, 0.0, -1.1, -0.64, AXZ, zc, "paint_green2", w=0.42)
    P.put(bm_box(0.5, 0.5, 0.16, M=T(0, -0.87, 0.22)), "paint_black")
    coupling_guard(P, 0.0, -0.64, -0.5, zc, 0.13)
    ob = P.build()
    inp = Part("FeSpin_Dynamo2In")
    shaft(inp, -1.42, -1.06, r=0.045)
    coupling(inp, -1, face=1.5, hub_len=0.09)
    inp.build(origin=(0, 0, AXZ), parent=ob)
    rot = Part("FeSpin_Dynamo2Rotor")
    armature(rot, -0.2, 0.0, 0.15, slots=14)
    commutator(rot, 0.03, 0.11, 0.075, bars=20)
    rot.put(bm_lathe([(0.0, 0.11), (0.03, 0.11), (0.03, 0.2), (0.0, 0.2)], 16), "steel", AX("Y"))
    rot.build(origin=(0, 1.2, zc), parent=ob)
    empty("WireOffset", (0.0, 0.35, 2.12), parent=ob)
    return ob


# =============================================================================================== spin inverter
def build_spin_inverter():
    """Inversor de Giro: reversing bevel box. Input mitre gear (+Y) and output mitre gear (-Y) face each other on
    one axis; the idler on the side axis (+X) meshes with both, so the output turns the other way at the same
    speed. Split cast housing with a guarded inspection window on top, bearing caps, oil filler and level glass.
    Contracts: FeSpinIn_Inverter (y > 0), FeSpinOut_Inverter (y < 0), FeSpin_InverterIdler (rot z -90)."""
    P = Part("feSpinInverter_Base")
    zc = AXZ
    rh = 0.16
    Mz = T(0, 0, zc) @ AX("Y")
    P.put(bm_lathe([(0.07, -0.19), (0.1, -0.19), (rh, -0.15), (rh, 0.15), (0.1, 0.19), (0.07, 0.19)], 40), "paint_grey2", Mz)
    Mx = T(0, 0, zc) @ AX("X")
    P.put(bm_lathe([(0.0, 0.0), (0.12, 0.0), (0.12, 0.17), (0.09, 0.21), (0.06, 0.21), (0.0, 0.21)], 32), "paint_grey2", Mx)
    P.put(bm_lathe([(0.0, -0.17), (0.09, -0.17), (0.09, 0.0), (0.0, 0.0)], 24), "paint_grey2", Mx)     # blind boss
    # split flange (horizontal, through the axes) with bolts
    P.put(bm_box(0.5, 0.36, 0.024, M=T(0.03, 0, zc)), "paint_grey2")
    for x in (-0.18, -0.06, 0.06, 0.18):
        for s in (-1, 1):
            if abs(x) < 0.1 and s > 0:
                pass
            hex_nut(P, "bolt", T(x + 0.03, s * 0.165, zc + 0.012), af=0.016, h=0.009, stud=0.008)
    # bearing caps
    for s in (-1, 1):
        P.put(bm_lathe([(SH_R + 0.002, 0.0), (0.085, 0.0), (0.085, 0.025), (SH_R + 0.002, 0.025)], 32), "paint_grey2",
              T(0, s * 0.19, zc) @ AX("Y" if s > 0 else "-Y"))
        for k in range(4):
            a = 2 * pi * (k + 0.5) / 4
            hex_nut(P, "bolt", T(0.07 * cos(a), s * 0.215, zc + 0.07 * sin(a)) @ AX("Y" if s > 0 else "-Y"), af=0.013,
                    h=0.007, washer=False)
        grease_nipple(P, T(0, s * 0.17, zc + rh - 0.01))
    # top window with a wire-mesh guard (gears visible)
    P.put(bm_box(0.2, 0.2, 0.02, M=T(0.03, 0, zc + rh + 0.005)), "paint_grey2")
    for k in range(7):
        P.put(bm_box(0.004, 0.18, 0.004, M=T(0.03 - 0.075 + 0.025 * k, 0, zc + rh + 0.018)), "steeldark")
        P.put(bm_box(0.18, 0.004, 0.004, M=T(0.03, -0.075 + 0.025 * k, zc + rh + 0.021)), "steeldark")
    # feet, base plate, oil plug, level glass, direction plate
    P.put(bm_frustum(0.2, 0.16, 0.16, 0.12, 0.03, zc - 0.12, cx=0.03), "paint_grey2")
    P.put(bm_box(0.5, 0.4, 0.03, M=T(0.03, 0, 0.015)), "paint_grey2")
    for x in (-0.18, 0.24):
        for y in (-0.15, 0.15):
            anchor_bolt(P, x, y, 0.03)
    P.put(bm_lathe([(0, 0), (0.02, 0), (0.02, 0.025), (0, 0.025)], 6), "brass", T(-0.08, 0.06, zc + rh - 0.01))
    P.put(bm_cyl(0.018, 0.006, 16, M=T(0, -0.15, zc - 0.07) @ AX("-Y") @ T(0, 0, 0.003)), "glass")
    nameplate(P, T(-rh - 0.005, 0, zc + 0.03) @ R(90, "Z"), w=0.14, h=0.06)
    for s in (-1, 1):            # two opposed arrows (in / out turn opposite ways)
        P.put(bm_prism([(-0.02, 0), (0.02, 0), (0, 0.035)], 0, 0.003, M=T(-rh - 0.009, s * 0.05, zc - 0.07) @ R(90, "Z") @
                       R(90, "X") @ R(0 if s > 0 else 180, "Z")), "mark_red")
    ob = P.build()
    gin = Part("FeSpinIn_Inverter")
    mitre_gear(gin, N=17, rp=0.115, width=0.045)
    shaft(gin, 0.115, 0.47)
    coupling(gin, +1, hub_len=0.09)
    gin.build(origin=(0, 0, AXZ), parent=ob)
    gout = Part("FeSpinOut_Inverter")
    mitre_gear(gout, N=17, rp=0.115, width=0.045)
    gout.bm.transform(R(180, "Z"))
    shaft(gout, -0.47, -0.115)
    coupling(gout, -1, hub_len=0.09)
    gout.build(origin=(0, 0, AXZ), parent=ob)
    idl = Part("FeSpin_InverterIdler")
    mitre_gear(idl, N=17, rp=0.115, width=0.045)
    idl.bm.transform(R(360.0 / 17 / 2, "Y"))
    shaft(idl, 0.115, 0.2, r=0.04)
    idl.build(origin=(0, 0, AXZ), rot=(0, 0, -90), parent=ob)
    return ob


# =============================================================================================== steam engine
CRANK_R = 0.11
ROD_L = 0.42
CYL_Y = (-0.48, -0.92)


def build_steam_engine():
    """Motor a Vapor (3x2x3): semi-portable engine. Locomotive-type fire-tube boiler on saddles (firebox at -X
    with the fire door, gauge glasses and pressure gauge on the backhead; smokebox and chimney at +X, the exhaust
    blasts up the chimney to draw the fire); vertical twin-cylinder engine at the front over the crankshaft
    (cranks at 90 degrees, flywheel, output coupling at the front face); feed-water tank and coal bunker.
    Contracts: FeSpin_SteamFlywheel (crank, axis Y, z 0.5), FeCrankPin_n / FeCrosshead_n / FeConrod_n (slider-crank
    solved by KineticSpinner), FeFx_Fire / Smoke / SteamVent / Steam, FeNeedle_Steam, FeWorkSpin_x2_Governor."""
    P = Part("feSteamEngine_Base")
    # ---------------------------------------------------------------- frame
    skid(P, -1.45, 1.45, -1.45, 1.45, h=0.13, cross=(-0.25, 0.3, 0.85))
    for x in (-0.25, 0.25):
        P.put(bm_box(0.08, 2.8, 0.12, M=T(x, 0, 0.065)), "paint_black")
    # ---------------------------------------------------------------- boiler
    by, bz, br = 0.56, 1.0, 0.40
    Mb = T(0, by, bz) @ AX("X")
    P.put(bm_lathe([(br - 0.02, -0.98), (br, -0.97), (br, 0.94), (br - 0.02, 0.95)], 48), "lagging", Mb)
    for x in (-0.9, -0.45, 0.0, 0.45, 0.88):
        P.put(bm_lathe([(br, x - 0.018), (br + 0.008, x - 0.018), (br + 0.008, x + 0.018), (br, x + 0.018)], 48), "brass"
              if x in (-0.45, 0.45) else "steeldark", Mb)
    # saddles
    for x in (-0.55, 0.55):
        P.put(bm_frustum(0.07, 0.36, 0.05, 0.3, 0.13, bz - 0.3, cx=x, cy=by), "paint_black")
        P.put(bm_box(0.12, 0.6, 0.05, M=T(x, by, bz - br * 0.78)), "paint_black")
    # firebox (-X): wrapper with stays, backhead with the fire door
    fx0, fx1 = -1.44, -0.95
    P.put(bm_box(fx1 - fx0, 0.86, 1.22, M=T((fx0 + fx1) / 2, by, 0.16 + 0.61)), "paint_black")
    P.put(bm_lathe([(0, -0.245), (0.43, -0.245), (0.43, 0.245), (0, 0.245)], 32), "paint_black",
          T((fx0 + fx1) / 2, by, 1.38) @ S(1, 1, 0.35) @ AX("X"))
    for x in (-1.36, -1.24, -1.12, -1.0):          # stay heads on both sides
        for z in (0.35, 0.55, 0.75, 0.95, 1.15):
            for s in (-1, 1):
                rivet(P, "steeldark", T(x, by + s * 0.43, z) @ AX("Y" if s > 0 else "-Y"), r=0.009)
    door_c = (fx0, by - 0.05, 0.62)
    P.put(bm_box(0.02, 0.3, 0.22, M=T(fx0 - 0.005, by - 0.05, 0.62)), "iron")              # door frame
    P.put(bm_box(0.012, 0.24, 0.16, M=T(fx0 - 0.04, by - 0.2, 0.62) @ R(-60, "Z") @ T(0, 0.12, 0)), "iron")  # open door
    P.put(bm_box(0.004, 0.2, 0.12, M=T(fx0 - 0.002, by - 0.05, 0.62)), "fx_glow")          # fire in the hole
    for z in (0.56, 0.68):
        P.put(bm_cyl(0.012, 0.03, 10, M=T(fx0 - 0.015, by + 0.11, z)), "steeldark")         # hinges
    P.put(bm_box(0.04, 0.5, 0.12, M=T(fx0 - 0.0, by, 0.22)), "iron")                       # ash pan + damper
    P.put(bm_box(0.012, 0.03, 0.18, M=T(fx0 - 0.03, by + 0.2, 0.3) @ R(20, "X")), "steeldark")
    # backhead fittings: two water gauge glasses, pressure gauge, regulator handle, whistle, safety valves
    for y in (by - 0.2, by + 0.2):
        P.put(bm_box(0.03, 0.03, 0.04, M=T(fx0 - 0.02, y, 0.95)), "brass")
        P.put(bm_box(0.03, 0.03, 0.04, M=T(fx0 - 0.02, y, 1.24)), "brass")
        P.put(bm_cyl(0.011, 0.25, 12, M=T(fx0 - 0.02, y, 1.095)), "fx_liquid")
        for k in range(3):
            P.put(bm_cyl(0.003, 0.25, 6, M=T(fx0 - 0.02 + 0.012 * cos(2 * pi * k / 3), y + 0.012 * sin(2 * pi * k / 3), 1.095)),
                  "brass")
    gM = T(fx0 - 0.02, by, 1.18) @ R(-90, "Y") @ R(-90, "Z")
    dial_gauge(P, gM, r=0.07)
    seg(P, (fx0 - 0.02, by, 1.25), (fx0 - 0.02, by, 1.34), 0.008, "brass", 8)
    P.put(bm_box(0.03, 0.05, 0.25, M=T(fx0 - 0.03, by - 0.32, 1.12) @ R(25, "X")), "steeldark")   # regulator lever
    for y in (by - 0.08, by + 0.08):                  # Ramsbottom-style safety valves on the firebox top
        P.put(bm_lathe([(0, 1.5), (0.05, 1.5), (0.05, 1.54), (0.03, 1.56), (0.03, 1.68), (0.045, 1.7), (0, 1.71)], 16),
              "brass", T(-1.2, y, 0))
    P.put(bm_box(0.012, 0.2, 0.012, M=T(-1.2, by, 1.73)), "steeldark")
    P.put(bm_lathe([(0, 1.5), (0.025, 1.5), (0.025, 1.6), (0.04, 1.63), (0.04, 1.78), (0.035, 1.8), (0, 1.8)], 16),
          "brass", T(-1.05, by + 0.18, 0))                                                 # whistle
    P.put(bm_box(0.12, 0.012, 0.012, M=T(-1.0, by + 0.18, 1.59) @ R(-15, "Y")), "steeldark")
    # steam dome
    P.put(bm_lathe([(0, 1.36), (0.17, 1.36), (0.17, 1.58), (0.14, 1.64), (0.06, 1.68), (0, 1.69)], 32), "brass", T(-0.25, by, 0))
    P.put(bm_lathe([(0.17, 1.37), (0.2, 1.37), (0.18, 1.42), (0.17, 1.42)], 32), "paint_black", T(-0.25, by, 0))
    # smokebox (+X) with its round door and the chimney
    sx0, sx1 = 0.94, 1.32
    Ms = T(0, by, bz) @ AX("X")
    P.put(bm_lathe([(br + 0.02, sx0), (br + 0.04, sx0 + 0.02), (br + 0.04, sx1 - 0.03), (br, sx1), (0, sx1)], 48), "paint_black", Ms)
    P.put(bm_lathe([(0, sx1), (br * 0.82, sx1), (br * 0.86, sx1 + 0.02), (br * 0.5, sx1 + 0.06), (0, sx1 + 0.07)], 40),
          "paint_black", Ms)
    for z in (bz + 0.15, bz - 0.15):                  # hinge straps and the dart handles
        P.put(bm_box(0.012, 0.5, 0.04, M=T(sx1 + 0.045, by + 0.12, z)), "steeldark")
    P.put(bm_box(0.02, 0.012, 0.16, M=T(sx1 + 0.08, by, bz) @ R(30, "X")), "steel")
    P.put(bm_lathe([(0, 1.36), (0.15, 1.36), (0.12, 1.44), (0.11, 1.44), (0.105, 1.88), (0.13, 1.92), (0.14, 1.97),
                    (0.11, 1.97), (0.095, 1.93), (0.0, 1.93)], 32), "paint_black", T(1.12, by, 0))
    for k in range(8):                                # spark arrestor wires on top
        P.put(bm_box(0.004, 0.22, 0.004, M=T(1.12, by, 1.96) @ R(22.5 * k, "Z")), "steeldark")
    # ---------------------------------------------------------------- engine
    # bedplate (cast box with the crank pit) and main bearings at y -0.25, -0.70, -1.10
    P.put(bm_box(0.5, 1.0, 0.24, M=T(0, -0.68, 0.13 + 0.12)), "iron")
    P.put(bm_box(0.36, 0.86, 0.06, M=T(0, -0.68, 0.36)), "soot")
    for y in (-0.22, -0.70, -1.12):
        pillow_block(P, y, floor=0.37, paint="iron", foot_w=0.14, depth=0.08, plate=False)
    # standards (four columns) and the cylinder block
    for y in CYL_Y:
        for x in (-0.2, 0.2):
            P.put(bm_frustum(0.04, 0.05, 0.03, 0.035, 0.37, 1.2, cx=x, cy=y), "iron")
        for x in (-0.075, 0.075):                     # crosshead guides
            P.put(bm_box(0.022, 0.06, 0.46, M=T(x, y, 0.95)), "steel")
            P.put(bm_box(0.04, 0.07, 0.02, M=T(x, y, 0.72)), "iron")
            P.put(bm_box(0.04, 0.07, 0.02, M=T(x, y, 1.18)), "iron")
        P.put(bm_box(0.5, 0.12, 0.05, M=T(0, y, 1.2)), "iron")
    P.put(bm_box(0.5, 0.56, 0.04, M=T(0, -0.7, 1.21)), "iron")
    for y in CYL_Y:                                   # cylinders with lagging, covers, studs, glands, drain cocks
        Mc = T(0, y, 0)
        P.put(bm_lathe([(0, 1.23), (0.15, 1.23), (0.15, 1.26), (0.135, 1.26), (0.135, 1.56), (0.15, 1.56),
                        (0.15, 1.6), (0.12, 1.62), (0, 1.63)], 32), "paint_green2", Mc)
        for k in range(8):
            a = 2 * pi * k / 8
            hex_nut(P, "bolt", Mc @ T(0.135 * cos(a), 0.135 * sin(a), 1.6), af=0.016, h=0.009, stud=0.006)
        P.put(bm_lathe([(0, 1.17), (0.04, 1.17), (0.04, 1.23), (0, 1.23)], 16), "brass", Mc)          # gland
        for s in (-1, 1):
            hex_nut(P, "bolt", Mc @ T(s * 0.03, 0, 1.17) @ R(180, "X"), af=0.012, h=0.007, stud=0.01)
        seg(P, (-0.12, y, 1.27), (-0.2, y, 1.23), 0.008, "brass", 8)
        P.put(bm_box(0.03, 0.02, 0.02, M=T(-0.2, y, 1.22)), "brass")
    # valve chest across both cylinders (+X side), steam pipe with the governor, exhaust to the smokebox
    P.put(bm_box(0.12, 0.56, 0.3, M=T(0.2, -0.7, 1.42)), "paint_green2")
    for y in (-0.94, -0.46):
        for z in (1.3, 1.54):
            hex_nut(P, "bolt", T(0.26, y, z) @ AX("X"), af=0.014, h=0.008, washer=False)
    pipe_run(P, [(-0.25, by - 0.1, 1.66), (-0.25, -0.05, 1.66), (0.2, -0.05, 1.66), (0.2, -0.45, 1.66),
                 (0.2, -0.45, 1.58)], 0.035, "steel")
    flange(P, (0.2, -0.45, 1.57), (0, 0, -1), 0.035, 0.07, 0.012, 4, af=0.013)       # into the valve chest
    P.put(bm_lathe([(0, 1.66), (0.06, 1.66), (0.06, 1.72), (0.03, 1.74), (0, 1.74)], 16), "brass", T(0.2, -0.2, 0))   # throttle
    P.put(bm_box(0.012, 0.012, 0.2, M=T(0.2, -0.2, 1.84) @ R(10, "Y")), "steeldark")
    # exhaust: valve chest -> blast pipe in the smokebox (it draws the fire up the chimney)
    pipe_run(P, [(0.27, -0.7, 1.3), (0.6, -0.7, 1.3), (0.6, 0.0, 1.3), (1.12, 0.0, 1.3), (1.12, 0.25, 1.3)], 0.045,
             "steel")
    flange(P, (0.26, -0.7, 1.3), (-1, 0, 0), 0.045, 0.075, 0.012, 4, af=0.013)       # on the valve chest
    flange(P, (1.12, 0.215, 1.3), (0, -1, 0), 0.045, 0.08, 0.012, 4, af=0.013)       # on the smokebox
    # exhaust take-off: the steam port over the top centre cell (FluidNetwork "steamengine"). With a pipe on it the
    # changeover valve sends the exhaust down the line; without one it blasts up the chimney (SteamVent plume)
    pipe_run(P, [(0.6, 0.0, 1.3), (0.6, 0.0, 1.86), (0.0, 0.0, 1.86), (0.0, 0.0, 1.985)], 0.04, "steel")
    P.put(bm_lathe([(0, 1.44), (0.065, 1.44), (0.075, 1.5), (0.065, 1.56), (0, 1.56)], 20), "iron", T(0.6, 0.0, 0))
    P.put(bm_cyl(0.012, 0.12, 8, M=T(0.6, 0.0, 1.62)), "steel")
    P.put(bm_ring_outline([polar(0.09, 2 * pi * k / 24) for k in range(24)], 0.075, -0.008, 0.008), "paint_red",
          T(0.6, 0.0, 1.68))
    for k in range(4):
        P.put(bm_box(0.006, 0.08, 0.008, M=T(0.6, 0.0, 1.68) @ R(45 * k, "Z")), "paint_red")
    flange(P, (0.0, 0.0, 2.0), (0, 0, 1), 0.04, 0.105, 0.018, 8, af=0.016)
    # feed water in: under the parent cell (bottom centre) and on the left (+X here), right (-X) and back (+Y) of
    # the bottom layer (FluidNetwork "steamengine"). A weld-neck flange flush with each face, a check valve, and a
    # header at 0.2 m to the feed-water tank
    flange(P, (0.0, 0.0, 0.0), (0, 0, -1), 0.035, 0.1, 0.016, 6, af=0.015)
    pipe_run(P, [(0.0, 0.0, 0.03), (0.0, 0.0, 0.2), (0.62, 0.0, 0.2), (0.62, -0.565, 0.2)], 0.035, "steel")
    for face, pts in (((1, 0, 0), [(1.47, 0.0, 0.5), (1.0, 0.0, 0.5), (1.0, 0.0, 0.2), (0.62, 0.0, 0.2)]),
                      ((-1, 0, 0), [(-1.47, 0.0, 0.5), (-0.85, 0.0, 0.5), (-0.85, 0.0, 0.2), (0.0, 0.0, 0.2)]),
                      ((0, 1, 0), [(0.0, 1.47, 0.5), (0.0, 1.0, 0.5), (0.0, 1.0, 0.2), (0.0, 0.0, 0.2)])):
        fv = Vector(face)
        flange(P, tuple(fv * 1.5 + Vector((0, 0, 0.5))), face, 0.035, 0.1, 0.016, 6, af=0.015)
        pipe_run(P, pts, 0.035, "steel")
        Mv = T(*(fv * 1.25 + Vector((0, 0, 0.5)))) @ look(face)          # swing check valve
        P.put(bm_lathe([(0.0, -0.07), (0.05, -0.07), (0.05, -0.06), (0.06, -0.04), (0.06, 0.04), (0.05, 0.06),
                        (0.05, 0.07), (0.0, 0.07)], 20), "brass", Mv)
        P.put(bm_lathe([(0.0, 0.0), (0.035, 0.0), (0.035, 0.05), (0.0, 0.05)], 6, a0=pi / 6), "brass",
              T(*(fv * 1.25 + Vector((0, 0, 0.55)))))
        P.put(bm_box(0.02, 0.02, 0.012, M=T(*(fv * 1.25 + Vector((0, 0, 0.42))))), "bolt")        # drain plug
    P.put(bm_lathe([(0, 0.14), (0.05, 0.14), (0.06, 0.2), (0.05, 0.26), (0, 0.26)], 16), "brass", T(0.3, 0.0, 0))
    # coal in from the belts: a receiving chute flush with the left and right faces of the upper layer
    # (Fluids.ConveyorPorts) drops into a hopper. Right: straight down a chute into the bunker. Left: into an
    # enclosed screw conveyor that runs behind the engine to the bunker, chain-driven from the crankshaft
    for sx in (1, -1):
        mouth = Vector((sx * 1.47, -0.1, 1.52))
        hop = Vector((sx * 1.3, -0.1, 1.4))
        d = hop - mouth
        P.put(bm_box(0.26, 0.22, d.length + 0.04, M=T(*((mouth + hop) / 2)) @ look(d)), "paint_black")
        P.put(bm_box(0.012, 0.3, 0.26, M=T(sx * 1.488, -0.1, 1.52)), "steeldark")                # frame on the face
        P.put(bm_box(0.004, 0.22, 0.18, M=T(sx * 1.495, -0.1, 1.52)), "soot")                     # the opening
        P.put(bm_frustum(0.05, 0.05, 0.13, 0.13, 1.2, 1.42, cx=sx * 1.3, cy=-0.1), "paint_black")
        P.put(bm_box(0.28, 0.28, 0.02, M=T(sx * 1.3, -0.1, 1.43)), "steeldark")
    # right: chute into the bunker
    seg(P, (-1.3, -0.1, 1.2), (-1.1, -0.6, 0.72), 0.05, "paint_black", 4)
    # left: screw conveyor (tube with end bearings) and its downspout over the bunker
    seg(P, (1.3, -0.1, 1.2), (1.27, -0.15, 1.12), 0.05, "paint_black", 4)
    P.put(bm_lathe([(0.0, -1.0), (0.065, -1.0), (0.065, 0.98), (0.0, 0.98)], 20), "paint_black",
          T(0.27, -0.15, 1.08) @ AX("X") @ S(1, 1, 1.0))
    for x in (-0.74, 1.27):
        P.put(bm_lathe([(0.0, -0.02), (0.08, -0.02), (0.08, 0.02), (0.0, 0.02)], 20), "steeldark",
              T(x, -0.15, 1.08) @ AX("X"))
        P.put(bm_lathe([(0.0, 0.0), (0.035, 0.0), (0.035, 0.04), (0.0, 0.04)], 12), "iron",
              T(x + (0.02 if x > 0 else -0.02), -0.15, 1.08) @ AX("X" if x > 0 else "-X"))
    for x in (-0.4, 0.05, 0.5, 0.95):
        P.put(bm_lathe([(0.065, -0.012), (0.075, -0.012), (0.075, 0.012), (0.065, 0.012)], 20), "steeldark",
              T(x, -0.15, 1.08) @ AX("X"))
    seg(P, (-0.7, -0.15, 1.04), (-0.75, -0.55, 0.72), 0.045, "paint_black", 4)
    for x in (-0.55, 0.85):          # hangers from the boiler saddles
        seg(P, (x, -0.15, 1.145), (x, 0.2, 1.145), 0.012, "steeldark", 6)
    # chain case from the crankshaft sprocket up to the bevel box on the screw
    P.put(bm_box(0.18, 0.05, 0.6, M=T(0.0, -0.155, 0.72)), "paint_black")
    P.put(bm_lathe([(0.0, -0.025), (0.1, -0.025), (0.1, 0.025), (0.0, 0.025)], 20), "paint_black",
          T(0.0, -0.155, 0.5) @ AX("Y"))
    P.put(bm_box(0.16, 0.14, 0.16, M=T(0.0, -0.15, 1.08)), "paint_black")
    # ---------------------------------------------------------------- feed-water tank and coal bunker
    P.put(bm_box(0.88, 0.82, 0.62, M=T(0.96, -0.98, 0.13 + 0.31)), "paint_green2")
    for x in (0.53, 1.39):
        for y in (-1.38, -0.58):
            P.put(bm_box(0.03, 0.03, 0.64, M=T(x, y, 0.45)), "steeldark")
    P.put(bm_lathe([(0, 0.75), (0.09, 0.75), (0.09, 0.79), (0, 0.8)], 16), "steeldark", T(1.1, -0.95, 0))
    P.put(bm_cyl(0.014, 0.4, 12, M=T(0.7, -1.4, 0.45)), "fx_liquid")
    for z in (0.24, 0.66):
        P.put(bm_box(0.04, 0.03, 0.03, M=T(0.7, -1.4, z)), "brass")
    # feed: tank -> injector -> clack valve on the boiler barrel
    pipe_run(P, [(0.75, -0.565, 0.32), (0.75, 0.05, 0.32), (0.75, 0.05, 0.85), (0.75, 0.16, 0.85)], 0.022, "copper")
    P.put(bm_lathe([(0.0, 0.5), (0.04, 0.5), (0.05, 0.56), (0.035, 0.66), (0.0, 0.66)], 16), "brass", T(0.75, 0.05, 0))
    P.put(bm_lathe([(0.0, -0.035), (0.045, -0.035), (0.05, 0.0), (0.045, 0.045), (0.0, 0.045)], 16), "brass",
          T(0.75, 0.175, 0.85) @ AX("Y"))
    P.put(bm_lathe([(0.0, 0.0), (0.03, 0.0), (0.03, 0.05), (0.0, 0.05)], 6, a0=pi / 6), "brass", T(0.75, 0.17, 0.89))
    bx0, bx1, by0, by1 = -1.42, -0.42, -1.42, -0.32
    P.put(bm_box(bx1 - bx0, 0.02, 0.5, M=T((bx0 + bx1) / 2, by0, 0.38)), "paint_black")
    P.put(bm_box(bx1 - bx0, 0.02, 0.5, M=T((bx0 + bx1) / 2, by1, 0.38)), "paint_black")
    P.put(bm_box(0.02, by1 - by0, 0.5, M=T(bx0, (by0 + by1) / 2, 0.38)), "paint_black")
    P.put(bm_box(0.02, by1 - by0, 0.35, M=T(bx1, (by0 + by1) / 2, 0.31)), "paint_black")
    P.put(bm_box(bx1 - bx0, by1 - by0, 0.02, M=T((bx0 + bx1) / 2, (by0 + by1) / 2, 0.14)), "paint_black")
    import random
    rnd = random.Random(7)
    for k in range(70):          # coal heap
        x = rnd.uniform(bx0 + 0.06, bx1 - 0.06)
        y = rnd.uniform(by0 + 0.06, by1 - 0.06)
        d = math.hypot((x - (bx0 + bx1) / 2) / 0.5, (y - (by0 + by1) / 2) / 0.55)
        z = 0.15 + max(0.0, 0.42 * (1 - d)) + rnd.uniform(0, 0.04)
        sz = rnd.uniform(0.04, 0.08)
        P.put(bm_box(sz, sz * 0.8, sz * 0.7, M=T(x, y, z) @ R(rnd.uniform(0, 90), "Z") @ R(rnd.uniform(-30, 30), "X")),
              "coal")
    P.put(bm_box(0.03, 0.03, 0.85, M=T(-0.6, -0.42, 0.55) @ R(25, "X") @ R(-10, "Y")), "wood")          # shovel
    P.put(bm_box(0.18, 0.012, 0.2, M=T(-0.6, -0.6, 0.18) @ R(25, "X") @ R(-10, "Y")), "steeldark")
    nameplate(P, T(0.0, by - br - 0.01, bz + 0.05) @ R(180, "Z"), w=0.22, h=0.09)
    ob = P.build()

    # ---------------------------------------------------------------- moving parts
    F = Part("FeSpin_SteamFlywheel")       # local frame: origin on the axis at z 0.5
    shaft(F, -1.40, -0.12, r=0.045)
    coupling(F, -1, face=1.5, hub_len=0.09)
    angles = (0.0, 90.0)                   # crank 1 at +X, crank 2 up (built pose of the old model)
    for y, a in zip(CYL_Y, angles):
        Mk = R(-a, "Y")                    # +X rotated about Y by -a -> crank direction in the XZ plane
        for dy in (-0.07, 0.07):           # two webs with counterweights
            F.put(bm_prism([(-0.05, -0.12), (0.05, -0.12), (0.06, 0.0), (0.04, CRANK_R + 0.03), (-0.04, CRANK_R + 0.03),
                            (-0.06, 0.0)], -0.02, 0.02, M=T(0, y + dy, 0) @ Mk @ R(90, "Y") @ R(90, "X")), "steeldark")
        F.put(bm_cyl(0.035, 0.12, 20, M=T(0, y, 0) @ Mk @ T(CRANK_R, 0, 0) @ AX("Y")), "steel")
        F.put(bm_lathe([(0, -0.03), (0.09, -0.03), (0.09, 0.03), (0, 0.03)], 32), "steeldark",
              T(0, y + 0.13, 0) @ Mk @ T(0.04, 0, 0) @ AX("Y"))        # valve eccentric
    # flywheel near the front
    fy = -1.25
    Mf = T(0, fy, 0) @ AX("Y")
    F.put(bm_lathe([(0.31, -0.05), (0.36, -0.055), (0.37, -0.045), (0.37, 0.045), (0.36, 0.055), (0.31, 0.05),
                    (0.30, 0.0)], 56), "iron", Mf)
    F.put(bm_lathe([(0.045, -0.06), (0.1, -0.06), (0.11, -0.04), (0.11, 0.04), (0.1, 0.06), (0.045, 0.06)], 32), "iron", Mf)
    for k in range(6):
        F.put(bm_cyl(0.028, 0.21, 12, M=T(0, fy, 0) @ R(60 * k, "Y") @ T(0, 0, 0.205) @ S(1, 0.55, 1)), "iron")
    F.put(bm_box(0.02, 0.02, 0.06, M=T(0, fy, 0.08)), "steeldark")       # key
    pts, _, _ = B.gear_outline(16, 0.07, 20.0, 3, 0.0)                     # sprocket for the coal screw chain
    F.put(bm_prism(pts, -0.008, 0.008, M=T(0, -0.155, 0) @ AX("Y")), "steeldark")
    F.build(origin=(0, 0, AXZ), parent=ob)
    for n, (y, a) in enumerate(zip(CYL_Y, angles), 1):
        pin = Vector((CRANK_R * cos(radians(a)), y, AXZ + CRANK_R * sin(radians(a))))
        cz = pin.z + math.sqrt(ROD_L ** 2 - pin.x ** 2)
        cross = Vector((0, y, cz))
        empty("FeCrankPin_%d" % n, tuple(pin), parent=ob)
        ch = Part("FeCrosshead_%d" % n)
        ch.put(bm_box(0.13, 0.06, 0.1, M=T(0, 0, 0.0)), "steel")
        ch.put(bm_cyl(0.022, 0.1, 12, M=AX("Y")), "steeldark")
        ch.put(bm_lathe([(0, 0.05), (0.022, 0.05), (0.022, 0.5), (0, 0.5)], 16), "steel")             # piston rod
        ch.put(bm_box(0.03, 0.03, 0.03, M=T(0, 0, 0.06)), "steeldark")
        ch.build(origin=tuple(cross), parent=ob)
        rod = Part("FeConrod_%d" % n)
        d = pin - cross
        Mr = look(d)
        rod.put(bm_cyl(0.026, d.length - 0.08, 12, r2=0.032, M=Mr @ T(0, 0, d.length / 2) @ S(1, 0.6, 1)), "steel")
        rod.put(bm_lathe([(0.0, -0.035), (0.04, -0.035), (0.04, 0.035), (0.0, 0.035)], 16), "steel", AX("Y"))
        rod.put(bm_box(0.11, 0.07, 0.07, M=T(*d) @ Mr), "steel")
        for s in (-1, 1):
            hex_nut(rod, "bolt", T(*d) @ Mr @ T(s * 0.042, 0, -0.035) @ R(180, "X"), af=0.014, h=0.008, stud=0.006)
        rod.build(origin=tuple(cross), parent=ob)
    # governor (Pickering type) on the steam pipe: spins while the engine runs
    gv = Part("FeWorkSpin_x2_Governor")
    g0 = (0.2, -0.33, 1.72)
    gv.put(bm_cyl(0.01, 0.22, 10, M=T(0, 0, 0.11)), "steel")
    for k in range(3):
        a = 120 * k
        Mg = R(a, "Z")
        gv.put(bm_box(0.004, 0.012, 0.12, M=Mg @ T(0.04, 0, 0.1)), "spring")
        gv.put(bm_lathe([(0, -0.025), (0.018, -0.018), (0.025, 0), (0.018, 0.018), (0, 0.025)], 12), "brass",
               Mg @ T(0.05, 0, 0.1))
    gv.put(bm_cyl(0.025, 0.012, 16, M=T(0, 0, 0.2)), "brass")
    gv.put(bm_cyl(0.025, 0.012, 16, M=T(0, 0, 0.02)), "brass")
    to_local(gv, (0, 0, 0), (90, 0, 0))
    gv.build(origin=g0, rot=(90, 0, 0), parent=ob)
    # gauge needle on the backhead
    needle("FeNeedle_Steam", gM @ T(0, 0, 0.0085), ob, r=0.07, red=True)
    # effects
    empty("FeFx_Fire_1", (fx0 + 0.12, by - 0.05, 0.55), parent=ob)
    empty("FeFx_Smoke_1", (1.12, by, 1.99), parent=ob)
    empty("FeFx_SteamVent_1", (1.12, by + 0.03, 2.01), parent=ob)
    for n, y in enumerate(CYL_Y, 1):
        empty("FeFx_Steam_%d" % n, (-0.21, y, 1.2), parent=ob)
    return ob


# =============================================================================================== foundry
def build_foundry():
    """Fundição (2x2x1): coal-fired crucible furnace. Right: brick firebox in a steel frame (buckstays and tie
    rods), fire door with glowing slits, ash pit fed by the blower, brick chimney with a damper. Left: the furnace
    chamber (steel shell lined with firebrick) on legs, holding a clay-graphite crucible; its lid is swung half
    open (molten pool shows); the crucible empties through a stopper-rod nozzle in the floor of the chamber
    (lever on top). The stream (FePour_Foundry) falls into a covered refractory launder at chute height (0.45 m)
    that leads to a spout on each outer face; metal shows there only while it runs (FeFlow_Launder).
    Contracts: FePour_Foundry, FeFlow_Launder, FeFx_Fire_1 / Smoke_1 / Sparks_1 / Splash_1, FeSpin_x3_Blower (MachineVisual),
    feHD_Molten (pool), feHD_Glow (door slits, peep hole)."""
    P = Part("feM_Foundry_Base")
    MZ = 0.45                                   # metal level of the chutes
    # ---------------------------------------------------------------- base and launder
    skid(P, -0.99, 0.99, -0.49, 0.49, h=0.1, cross=(0.0,), mat="paint_black")
    ly = -0.3                                   # launder along the front
    P.put(bm_box(1.98, 0.2, MZ - 0.1, M=T(0, ly, 0.1 + (MZ - 0.1) / 2 - 0.02)), "paint_black")
    for k in range(17):                         # riveted casing seam
        rivet(P, "steeldark", T(-0.96 + 0.12 * k, ly - 0.1, 0.3) @ AX("-Y"), r=0.007)
    for s in (-1, 1):                           # side walls of the trough
        P.put(bm_box(1.98, 0.035, 0.11, M=T(0, ly + s * 0.0825, MZ + 0.015)), "refractory")
        P.put(bm_box(1.98, 0.006, 0.13, M=T(0, ly + s * 0.103, MZ + 0.0)), "steeldark")
    # cover plates with handles over the trough, open under the stream (x -0.65..-0.25) and at the spouts
    for x0, x1 in ((-0.9, -0.66), (-0.24, 0.38), (0.62, 0.9)):
        P.put(bm_box(x1 - x0, 0.2, 0.012, M=T((x0 + x1) / 2, ly, MZ + 0.076)), "steeldark")
        P.put(bm_box(0.012, 0.04, 0.03, M=T((x0 + x1) / 2, ly, MZ + 0.098)), "steeldark")
    # back branch channels (covered) to the two back spouts
    for x in (-0.5, 0.5):
        P.put(bm_box(0.16, 0.6, MZ - 0.05, M=T(x, 0.08, 0.1 + (MZ - 0.05) / 2 - 0.02)), "refractory")
        P.put(bm_box(0.16, 0.6, 0.02, M=T(x, 0.08, MZ + 0.065)), "steeldark")
    # spouts: a lip at every outer face (ends and the four faces of the two cells)
    spouts = [((-0.99, ly), (-1, 0)), ((0.99, ly), (1, 0)), ((-0.5, -0.49), (0, -1)), ((0.5, -0.49), (0, -1)),
              ((-0.5, 0.49), (0, 1)), ((0.5, 0.49), (0, 1))]
    flow = Part("FeFlow_Launder")
    for (x, y), (dx, dy) in spouts:
        Ms = T(x, y, MZ) @ R(math.degrees(math.atan2(dy, dx)), "Z")
        P.put(bm_box(0.1, 0.18, 0.03, M=Ms @ T(-0.05, 0, -0.03)), "refractory")
        for s in (-1, 1):
            P.put(bm_box(0.1, 0.02, 0.07, M=Ms @ T(-0.05, s * 0.08, 0.005)), "steeldark")
        P.put(bm_box(0.02, 0.18, 0.12, M=Ms @ T(-0.11, 0, 0.06)), "steeldark")                 # slide gate frame
        flow.put(bm_box(0.09, 0.13, 0.004, M=Ms @ T(-0.045, 0, -0.012)), "fx_molten")
    flow.put(bm_box(0.42, 0.13, 0.004, M=T(-0.45, ly, MZ - 0.012)), "fx_molten")             # under the stream
    flow.put(bm_box(0.24, 0.13, 0.004, M=T(0.5, ly, MZ - 0.012)), "fx_molten")
    # ---------------------------------------------------------------- firebox (right cell)
    x0, x1, y0, y1 = 0.06, 0.96, -0.18, 0.36
    P.put(bm_box(x1 - x0, y1 - y0, 0.95, M=T((x0 + x1) / 2, (y0 + y1) / 2, 0.1 + 0.475)), "firebrick")
    P.put(bm_box(x1 - x0 + 0.02, y1 - y0 + 0.02, 0.04, M=T((x0 + x1) / 2, (y0 + y1) / 2, 1.07)), "refractory")
    for x in (x0 - 0.01, x1 + 0.01):           # buckstays (angle posts) and tie rods
        for y in (y0 - 0.01, y1 + 0.01):
            P.put(bm_box(0.05, 0.05, 1.0, M=T(x, y, 0.1 + 0.5)), "paint_black")
    for z in (0.25, 0.95):
        for x in (x0 - 0.01, x1 + 0.01):
            seg(P, (x, y0 - 0.04, z), (x, y1 + 0.04, z), 0.009, "steeldark", 8)
            for y in (y0 - 0.04, y1 + 0.04):
                hex_nut(P, "bolt", T(x, y, z) @ AX("Y" if y > 0 else "-Y"), af=0.024, h=0.014, stud=0.012)
        for y in (y0 - 0.01, y1 + 0.01):
            seg(P, (x0 - 0.04, y, z + 0.04), (x1 + 0.04, y, z + 0.04), 0.009, "steeldark", 8)
    # fire door (front, with glowing slits) and the ash pit door with the blast pipe
    dx, dz = 0.42, 0.62
    P.put(bm_box(0.34, 0.03, 0.28, M=T(dx, y0 - 0.02, dz)), "iron")
    P.put(bm_box(0.28, 0.03, 0.22, M=T(dx, y0 - 0.045, dz)), "iron")
    for k in range(4):
        P.put(bm_box(0.2, 0.006, 0.012, M=T(dx, y0 - 0.06, dz - 0.06 + 0.04 * k)), "fx_glow")
    P.put(bm_cyl(0.012, 0.05, 10, M=T(dx + 0.12, y0 - 0.075, dz) @ R(90, "X")), "steeldark")
    for z in (dz - 0.07, dz + 0.07):
        P.put(bm_cyl(0.014, 0.04, 10, M=T(dx - 0.16, y0 - 0.04, z)), "steeldark")
    P.put(bm_box(0.3, 0.03, 0.16, M=T(dx, y0 - 0.02, 0.22)), "iron")
    # chimney (back of the firebox) with a damper lever and cap
    cx, cy = 0.62, 0.17
    P.put(bm_box(0.36, 0.36, 0.86, M=T(cx, cy, 1.09 + 0.43)), "brick")
    for z in (1.3, 1.7):
        P.put(bm_box(0.38, 0.38, 0.03, M=T(cx, cy, z)), "paint_black")
    P.put(bm_box(0.44, 0.44, 0.04, M=T(cx, cy, 1.97)), "paint_black")
    P.put(bm_box(0.26, 0.26, 0.02, M=T(cx, cy, 1.99)), "soot")
    P.put(bm_box(0.012, 0.25, 0.012, M=T(cx + 0.2, cy, 1.5) @ R(20, "X")), "steeldark")
    # flue from the firebox into the furnace chamber
    P.put(bm_box(0.26, 0.3, 0.22, M=T(-0.02, 0.1, 1.0)), "firebrick")
    P.put(bm_box(0.28, 0.32, 0.03, M=T(-0.02, 0.1, 1.12)), "paint_black")
    # ---------------------------------------------------------------- furnace chamber (left cell)
    fcx, fcy, fr = -0.48, 0.08, 0.36
    zb, zt = 0.78, 1.5
    Mc = T(fcx, fcy, 0)
    P.put(bm_lathe([(fr - 0.06, zb), (fr, zb), (fr, zt), (fr - 0.06, zt)], 40), "paint_black", Mc)
    P.put(bm_lathe([(0.0, zb - 0.06), (fr + 0.01, zb - 0.06), (fr + 0.01, zb), (0.0, zb)], 40), "paint_black", Mc)
    P.put(bm_lathe([(0.16, zt), (fr - 0.06, zt), (fr - 0.06, zt - 0.02), (0.16, zt - 0.02)], 40), "firebrick", Mc)
    for z in (zb + 0.08, (zb + zt) / 2, zt - 0.06):
        P.put(bm_lathe([(fr, z - 0.02), (fr + 0.01, z - 0.02), (fr + 0.01, z + 0.02), (fr, z + 0.02)], 40), "steeldark", Mc)
    for k in range(4):                          # legs to the skid
        a = pi / 4 + k * pi / 2
        x, y = fcx + (fr - 0.04) * cos(a), fcy + (fr - 0.04) * sin(a)
        P.put(bm_box(0.05, 0.05, zb - 0.1, M=T(x, y, 0.1 + (zb - 0.1) / 2)), "paint_black")
        P.put(bm_box(0.1, 0.1, 0.012, M=T(x, y, 0.106)), "paint_black")
        anchor_bolt(P, x, y, 0.112)
    # crucible: clay-graphite pot inside, rim showing, molten pool (feHD_Molten, heat follows the metal)
    P.put(bm_lathe([(0.0, zb + 0.06), (0.12, zb + 0.06), (0.17, zb + 0.3), (0.165, zt + 0.04), (0.145, zt + 0.04),
                    (0.15, zb + 0.3), (0.1, zb + 0.1), (0.0, zb + 0.1)], 32), "crucible", Mc)
    P.put(bm_cyl(0.146, 0.006, 32, M=T(fcx, fcy, zt - 0.02)), "fx_molten")
    # lid swung half open on its arm (covers the back half: the pool shows in front); peep hole glow
    lx, ly_ = fcx - 0.08, fcy + 0.2
    P.put(bm_lathe([(0.0, 0.0), (0.2, 0.0), (0.2, 0.05), (0.17, 0.07), (0.0, 0.07)], 32), "refractory",
          T(lx, ly_, zt + 0.045) @ R(-6, "X"))
    P.put(bm_lathe([(0.0, 0.07), (0.03, 0.07), (0.03, 0.1), (0.0, 0.1)], 12), "steeldark", T(lx, ly_, zt + 0.045))
    P.put(bm_cyl(0.025, 0.4, 12, M=T(fcx - 0.3, fcy + 0.3, zt + 0.0)), "steeldark")
    seg(P, (fcx - 0.3, fcy + 0.3, zt + 0.17), (lx, ly_, zt + 0.15), 0.015, "steeldark", 8)
    P.put(bm_cyl(0.035, 0.03, 16, M=T(fcx, fcy - fr, 1.02) @ R(90, "X")), "steeldark")
    P.put(bm_cyl(0.022, 0.006, 16, M=T(fcx, fcy - fr - 0.016, 1.02) @ R(90, "X")), "fx_glow")
    # stopper rod: post, lever, rod down into the crucible; nozzle under the chamber
    ry = fcy - 0.04
    P.put(bm_box(0.04, 0.04, 0.42, M=T(fcx + 0.23, ry, zt + 0.21)), "steeldark")
    P.put(bm_box(0.5, 0.03, 0.03, M=T(fcx + 0.0, ry, zt + 0.4) @ R(-6, "Y")), "steeldark")
    P.put(bm_cyl(0.02, 0.1, 12, M=T(fcx - 0.27, ry, zt + 0.425) @ R(-6, "Y") @ R(90, "Y")), "wood")
    seg(P, (fcx, ry, zt + 0.39), (fcx, ry, zt - 0.05), 0.014, "refractory", 10)
    nz_x, nz_y = fcx, ly
    P.put(bm_lathe([(0.0, zb - 0.06), (0.06, zb - 0.06), (0.04, zb - 0.14), (0.018, zb - 0.16), (0.0, zb - 0.16)], 16),
          "refractory", T(nz_x, nz_y, 0))
    P.put(bm_box(0.12, 0.28, 0.05, M=T(nz_x, (nz_y + fcy) / 2 - 0.02, zb - 0.09)), "refractory")
    # ---------------------------------------------------------------- blower (back, on top of the firebox)
    bxc, byc, bzc = 0.24, 0.27, 1.32
    Mv = T(bxc, byc, bzc) @ AX("Y")
    vol = [polar(0.12 + 0.06 * (k / 24), 2 * pi * k / 24) for k in range(24)]
    P.put(bm_prism(vol, -0.06, 0.06), "paint_green2", Mv)
    P.put(bm_box(0.16, 0.1, 0.1, M=T(bxc - 0.14, byc, bzc - 0.1)), "paint_green2")               # outlet
    pipe_run(P, [(0.02, byc, bzc - 0.1), (0.02, byc, 0.25), (0.09, byc, 0.25)], 0.04, "paint_green2")
    P.put(bm_lathe([(0.0, -0.08), (0.06, -0.08), (0.06, -0.06), (0.0, -0.06)], 24), "paint_green2", Mv)
    P.put(bm_box(0.16, 0.14, 0.04, M=T(bxc, byc, 1.11)), "paint_black")
    P.put(bm_box(0.24, 0.08, 0.02, M=T(bxc, byc - 0.08, bzc + 0.1)), "hazard")                   # belt guard edge
    ob = P.build()
    flow.build(parent=ob, bevel=0.0)
    pour = Part("FePour_Foundry")
    pour.put(bm_cyl(0.016, zb - 0.16 - MZ, 12, r2=0.013, M=T(0, 0, -(zb - 0.16 - MZ) / 2)), "fx_molten")
    pour.build(origin=(nz_x, nz_y, zb - 0.16), parent=ob, bevel=0.0)
    bl = Part("FeSpin_x3_Blower")
    for k in range(10):
        bl.put(bm_box(0.004, 0.09, 0.1, M=R(36 * k, "Y") @ T(0, 0, 0.06) @ R(25, "Y")), "steeldark")
    bl.put(bm_lathe([(0, -0.05), (0.04, -0.05), (0.04, 0.05), (0, 0.05)], 16), "steeldark", AX("Y"))
    bl.put(bm_lathe([(0.0, -0.14), (0.07, -0.14), (0.07, -0.1), (0.0, -0.1)], 24), "iron", AX("Y"))   # pulley
    bl.build(origin=(bxc, byc, bzc), rot=(0, 0, 180), parent=ob)
    empty("FeFx_Fire_1", (dx, y0 + 0.1, dz - 0.04), parent=ob)
    empty("FeFx_Smoke_1", (cx, cy, 2.0), parent=ob)
    empty("FeFx_Sparks_1", (nz_x, ly, MZ + 0.02), parent=ob)
    empty("FeFx_Splash_1", (nz_x, ly, MZ), parent=ob)
    return ob


# =============================================================================================== registration
BUILDERS = {"fePipe": build_pipe, "fePipeHP": build_pipe_hp, "feElectricMotor": build_motor1,
            "feElectricMotor2": build_motor2, "feElectricMotor3": build_motor3, "feDynamo": build_dynamo,
            "feDynamo2": build_dynamo2, "feSpinInverter": build_spin_inverter, "feSteamEngine": build_steam_engine,
            "feM_Foundry": build_foundry}
B.BUILDERS.update(BUILDERS)

VIEWS = {"front": (-1.25, -1.9, 1.05), "back": (1.35, 1.7, 0.9)}


def main():
    argv = B.ARGV
    blocks = [a for a in argv if a in POWER] or POWER
    for blk in blocks:
        sc = B.reset_scene()
        root = BUILDERS[blk]()
        out = os.path.join(B.REPO, "Art", blk, "hd2")
        os.makedirs(out, exist_ok=True)
        total, parts = B.report(root)
        print("[feHD2] %s: %d triangles (with bevels)" % (blk, total), flush=True)
        with open(os.path.join(out, "relatorio_hd2.json"), "w", encoding="utf-8") as f:
            json.dump({"block": blk, "triangles": total, "parts": parts, "builder": "Art/feHD2/build_power.py"}, f,
                      indent=1)
        if B.RENDER:
            B.setup_render(sc)
            for k, d in VIEWS.items():
                B.shoot(sc, os.path.join(out, "preview_%s.png" % k), d, [root])
        for ob in list(bpy.data.objects):
            if ob.name.startswith("feHD2_"):
                bpy.data.objects.remove(ob)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, blk + "_hd2.blend"), compress=True)


if __name__ == "__main__":
    main()
