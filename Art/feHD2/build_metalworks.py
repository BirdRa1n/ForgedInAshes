"""Metal works, rebuilt from code (2026-12-16): Foundry (feM_Foundry), Metal Chute, Casting Table (feCaster) and the
air-cooled Condenser. Same method as the steam engine (Art/feHD2/README.md): the contract comes from the code, each
machine is laid out as something that would work, surfaces are public CC0 scans (ambientCG, Poly Haven) placed and
aged by the shader nodes, and a check script measures the result (check_metalworks.py).

Blender +X = the game's left, +Y = back, -Y = front; origin on the floor, block centred. 2 x 2 x 1 blocks are centred
on the origin with the parent column at x -0.5 (MOD LOG 2026-11-23).

Molten metal (feHD_Molten -> FeMolten in the game) only shows where it runs (FxVisual.cs):
    FeFlow_*        a level strip in a launder (pivot on the launder floor, UV v downstream, 1 tile = 0.25 m), or
    FeFlow_*_Fall   a falling stream (pivot on its axis); "_Still" = a pool that does not scroll
Metal level at every face that takes a chute: 0.45 m (floor of the lining 0.415, rim 0.52).

Code contracts used here:
    Metal Chute  FeArm_PX/NX/PY/NY/PZ/NZ (FluidNetwork.PipeArms, shown per connection), FeDam_* (FxVisual: the core
                 wall on a side that has no arm), FeFlow_<arm> under each arm (FxVisual: runs in or out of that arm)
    Foundry      FeTilt_a<deg>_Furnace (tilts about the spout lip while it pours), FeTiltSpin_t<turns>_Wheel,
                 FeSpin_x3_Blower (MachineVisual, while it burns), FeOut_<n> / FeShut_<n> (launder gates, n = order
                 of the Smelter's metal ports), FeFx_Fire/Smoke/Splash/Sparks, glow (feHD_Glow)
    Casting T.   FeCastMetal (pivot on the cavity floor, Y scale = fill), FeCastReady, FeTilt_a-70_Gate,
                 FeFx_Splash/Steam, quench water (feHD_Liquid)
    Condenser    FeFan_* (CondenserVisual: every FeFan turns about its local Unity Z, "_x<m>" scales it),
                 FeLevelLiquid (pivot at the bottom), FeNeedle_Steam, WireOffset, FeFx_Steam/Drip

    blender -b --factory-startup --python Art/feHD2/build_metalworks.py -- [block ...] [--no-render]
    blender -b --factory-startup --python Art/feHD2/bake_feHD2.py -- feM_Foundry
"""
import math
import os
import random
import sys
from math import cos, sin, pi, radians

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_feHD2 as B  # noqa: E402
import build_power as W  # noqa: E402
import build_steam_engine as E  # noqa: E402
from build_feHD2 import T, R, AX, Part, empty, bm_cyl, bm_box, bm_prism, bm_frustum, rivet, nameplate  # noqa: E402
from build_power import look, seg, needle, skid, to_local  # noqa: E402
from build_steam_engine import (hi, bm_lathe, hex_nut, flat_nut, flange, loft, cull_hidden, tube, tee,  # noqa: E402
                                handwheel, globe_valve, check_valve, rivet_row, angle_post, flat, patch, Scan, adjust,
                                mul_color, mat_scan)

UV = 0.25                                   # metres per tile of the molten texture along a flow
LV = dict(zb=0.355, zf=0.415, zr=0.52, ho=0.13, hl=0.122, hb=0.05, ht=0.08)   # launder section (chute, foundry, caster)
METAL = 0.45                                # metal surface at a chute face (FluidNetwork: chute metal level)
STRIP_W = 0.124                             # metal strip width at METAL in that section


# =============================================================================================== materials
def _alive(m):
    try:
        m.name
        return True
    except (ReferenceError, AttributeError):
        return False


def mat_mineral(name, folder, tile, hue=0.5, sat=1.0, val=1.0, tint=None, rough=(0.0, 1.0), bump=0.6, soot=0.0,
                dust=0.3, seed=0.0, metal=0.0):
    """Scanned mineral surface (brick, castable, sand, clay, wood): the scan, its cavities darkened, patchy soot from a
    second scan, dust on the top faces."""
    mat = bpy.data.materials.new(name)
    nt, bsdf = B._nt(mat)
    b = Scan(nt, folder, tile, seed)
    col = adjust(nt, b.get("color"), hue, sat, val)
    if tint:
        col = mul_color(nt, col, tint)
    ro = B._range(nt, b.get("rough"), 0.0, 1.0, rough[0], rough[1])
    he = b.get("height")
    ao = B._ao(nt, 0.05)
    if soot > 0:
        s = Scan(nt, "cracked_concrete_02", 0.9, seed + 0.6).get("height")
        cav = B._math(nt, "SUBTRACT", 1.0, ao)
        sm = B._math(nt, "MAXIMUM", B._range(nt, s, 0.35, 0.75, 0.0, soot), B._range(nt, cav, 0.0, 0.5, 0.0, soot))
        col = B._mix(nt, sm, col, (0.016, 0.014, 0.012))
        ro = B._range(nt, sm, 0.0, 1.0, ro, 0.95)
    if dust > 0:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        nz = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], nz.inputs[0])
        d = Scan(nt, "cracked_concrete_02", 1.3, seed + 0.2)
        dm = B._math(nt, "MULTIPLY", B._range(nt, nz.outputs["Z"], 0.5, 0.98, 0.0, dust),
                     B._range(nt, d.get("height"), 0.25, 0.7, 1.0, 0.35))
        col = B._mix(nt, dm, col, adjust(nt, d.get("color"), 0.5, 0.9, 0.55))
        ro = B._range(nt, dm, 0.0, 1.0, ro, 0.95)
    g = B._range(nt, ao, 0.1, 1.0, 0.35, 1.0)
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(g, comb.inputs[i])
    nt.links.new(mul_color(nt, col, comb.outputs[0]), bsdf.inputs["Base Color"])
    nt.links.new(ro, bsdf.inputs["Roughness"])
    B._link(nt, metal, bsdf.inputs["Metallic"])
    B._bump(nt, bsdf, he, bump, 0.003)
    return mat


def materials():
    M = B.MATS
    if "mw_ready" in M and _alive(M["mw_ready"]):
        return
    if "se_ready" in M and not _alive(M["se_ready"]):
        del M["se_ready"]                   # a new scene: the steam engine's scans are gone too
    E.materials()
    M["firebrick"] = mat_mineral("feMW_Firebrick", "Bricks038", 1.1, sat=0.85, val=0.95, soot=0.55, dust=0.25, seed=0.3)
    M["redbrick"] = mat_mineral("feMW_RedBrick", "Bricks054", 1.2, soot=0.25, dust=0.35, seed=1.1)
    M["castable"] = mat_mineral("feMW_Castable", "Concrete034", 0.9, sat=0.6, val=0.30, tint=(1.0, 0.80, 0.60),
                                soot=0.6, dust=0.2, seed=0.8, rough=(0.5, 1.0))
    M["castable_hot"] = mat_mineral("feMW_CastableBurnt", "Concrete036", 0.7, sat=0.45, val=0.20, tint=(1.0, 0.74, 0.55),
                                    soot=0.9, dust=0.0, seed=2.4, rough=(0.55, 1.0))
    M["sand"] = mat_mineral("feMW_GreenSand", "Ground033", 0.6, sat=0.35, val=0.32, dust=0.0, seed=0.2, bump=0.9)
    M["graphite"] = mat_mineral("feMW_ClayGraphite", "Clay005", 0.5, sat=0.15, val=0.30, soot=0.4, dust=0.0, seed=1.7,
                                rough=(0.35, 0.8))
    M["wood"] = mat_mineral("feMW_OldWood", "Planks023A", 0.9, sat=0.8, val=0.8, dust=0.2, seed=0.5)
    M["rust"] = mat_scan("feMW_HeavyRust", "Rust009", 0.6, sat=0.9, val=0.85, wear=0.0, rust=0.3, dust=0.3, metal=0.0,
                         rough=(0.4, 1.0), bump=1.0, seed=1.2)
    M["fin"] = mat_scan("feMW_FinSteel", "Metal039", 0.35, val=1.25, wear=0.0, rust=0.15, dust=0.35, seed=3.3,
                        rough=(0.25, 0.9), bump=0.15)
    M["galv"] = mat_scan("feMW_Galvanised", "Metal046B", 0.6, sat=0.25, val=1.45, wear=0.0, rust=0.2, dust=0.3,
                         seed=4.4, rough=(0.3, 0.9))
    M["coke"] = M["coal"]
    M["mw_ready"] = M["castable"]


# =============================================================================================== geometry helpers
def frame(o, x, y, z):
    """Matrix whose local X, Y, Z are the given world vectors, at o."""
    x, y, z = Vector(x), Vector(y), Vector(z)
    return Matrix(((x.x, y.x, z.x, o[0]), (x.y, y.y, z.y, o[1]), (x.z, y.z, z.z, o[2]), (0, 0, 0, 1)))


def along(a, b):
    """Frame of a straight horizontal run from a to b (2D): local X across (to the left), Y up, Z along."""
    a3, b3 = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = (b3 - a3).normalized()
    return frame(a3, (-d.y, d.x, 0), (0, 0, 1), d), (b3 - a3).length


def beam(P, a, b, w, h=None, mat="frame"):
    """Square (w x h) bar from a to b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    P.put(bm_box(w, h or w, d.length), mat, T(*((a + b) / 2)) @ look(d))


def plate4(P, q, t, mat):
    """Flat plate on the quad q (4 corners), t thick behind its normal."""
    q = [Vector(p) for p in q]
    n = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
    P.put(loft(q, [p - n * t for p in q]), mat)


def launder(P, a, b, M0=B.I4, lv=LV, shell="paint_black", lining="castable", ends=(None, None), ribs=True):
    """Steel trough lined with refractory castable from a to b (2D, a level run). ends: None (open), 'flange' (bolted
    U frame at that end, the face of the block) or 'wall' (closed end)."""
    F, L = along(a, b)
    M = M0 @ F
    zb, zf, zr, ho, hl, hb, ht = (lv[k] for k in ("zb", "zf", "zr", "ho", "hl", "hb", "ht"))
    t = 0.008
    P.put(bm_box(2 * ho, t, L, M=T(0, zb + t / 2, L / 2)), shell, M)
    for s in (-1, 1):
        P.put(bm_box(t, zr - zb, L, M=T(s * (ho - t / 2), (zb + zr) / 2, L / 2)), shell, M)
        P.put(bm_box(0.032, 0.006, L, M=T(s * (ho + 0.016), zr - 0.003, L / 2)), shell, M)       # rolled rim angle
        P.put(bm_box(0.006, 0.032, L, M=T(s * (ho + 0.029), zr - 0.019, L / 2)), shell, M)
        P.put(bm_prism([(s * hb, zf), (s * hl, zf), (s * hl, zr), (s * ht, zr)], 0, L), lining, M)
        if hi():
            n = max(2, int(L / 0.07))
            rivet_row(P, M @ Vector((s * ho, zb + 0.03, 0.03)), M @ Vector((s * ho, zb + 0.03, L - 0.03)), n,
                      M.to_3x3() @ Vector((s, 0, 0)), r=0.006)
    P.put(bm_box(2 * hl, zf - zb - t, L, M=T(0, (zb + t + zf) / 2, L / 2)), lining, M)
    if ribs and L > 0.24:
        for z in [L * (k + 0.5) / max(1, int(L / 0.3)) for k in range(max(1, int(L / 0.3)))]:
            P.put(bm_box(2 * ho + 0.02, 0.012, 0.04, M=T(0, zb - 0.006, z)), shell, M)
            for s in (-1, 1):
                P.put(bm_box(0.012, zr - zb + 0.012, 0.04, M=T(s * (ho + 0.006), (zb + zr) / 2 - 0.006, z)), shell, M)
    for end, z in zip(ends, (0.0, L)):
        if end is None:
            continue
        inward = 1 if z == 0.0 else -1
        if end == "flange":                  # U frame around the channel, faces the next block's flange
            tz = z + inward * 0.006
            P.put(bm_box(0.05, zr - zb + 0.05, 0.012, M=T(ho + 0.025, (zb + zr) / 2 - 0.0, tz)), "steeldark", M)
            P.put(bm_box(0.05, zr - zb + 0.05, 0.012, M=T(-ho - 0.025, (zb + zr) / 2 - 0.0, tz)), "steeldark", M)
            P.put(bm_box(2 * ho + 0.1, 0.05, 0.012, M=T(0, zb - 0.025, tz)), "steeldark", M)
            P.put(bm_box(2 * hl, zf - zb, 0.012, M=T(0, (zb + zf) / 2, tz)), lining, M)
            if hi():
                for s in (-1, 1):
                    for zz in (zb + 0.02, (zb + zr) / 2, zr - 0.01):
                        flat_nut(P, "bolt", M @ T(s * (ho + 0.025), zz, z + inward * 0.012) @ R(-90 * inward, "X"), af=0.014)
                flat_nut(P, "bolt", M @ T(0, zb - 0.025, z + inward * 0.012) @ R(-90 * inward, "X"), af=0.014)
        else:                                # closed end
            tz = z + inward * 0.02
            P.put(bm_box(2 * hl, zr - zf, 0.04, M=T(0, (zf + zr) / 2, tz)), lining, M)
            P.put(bm_box(2 * ho, zr - zb, t, M=T(0, (zb + zr) / 2, z + inward * t / 2)), shell, M)
    return M, L


def junction(P, cx, cy, size, M0=B.I4, lv=LV, floor=None, open_sides="XY", shell="paint_black", lining="castable"):
    """Square box where launders meet (open on the sides it joins): floor, refractory corner blocks, steel corners."""
    zb, zf, zr, ho, hl, ht = (lv[k] for k in ("zb", "zf", "zr", "ho", "hl", "ht"))
    zf = floor if floor is not None else zf
    h = size / 2
    t = 0.008
    M = M0 @ T(cx, cy, 0)
    P.put(bm_box(size, size, t, M=T(0, 0, zb + t / 2)), shell, M)
    P.put(bm_box(size - 0.016, size - 0.016, zf - zb - t, M=T(0, 0, (zb + t + zf) / 2)), lining, M)
    c = (ht + h) / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.put(bm_box(h - ht, h - ht, zr - zf, M=T(sx * c, sy * c, (zf + zr) / 2)), lining, M)
            angle_post(P, *(M @ Vector((sx * h, sy * h, 0)))[:2], -sx, -sy, zb, zr, w=0.045, t=0.006, mat=shell)
    for ax in "XY":
        if ax in open_sides:
            continue
        for s in (-1, 1):                     # a closed side
            Mw = M @ (T(s * (h - 0.02), 0, 0) if ax == "X" else T(0, s * (h - 0.02), 0) @ R(90, "Z"))
            P.put(bm_box(0.04, 2 * ht + 0.002, zr - zf, M=T(0, 0, (zf + zr) / 2)), lining, Mw)
            P.put(bm_box(t, size, zr - zb, M=T(s * 0.016 if ax == "X" else 0.016 * s, 0, (zb + zr) / 2)), shell, Mw)


def bm_flow_strip(L, w, depth, crown=0.004, step=0.1):
    """Molten metal lying in a launder: along +Y from 0 to L, across X, floor at z 0, surface at `depth` (a convex
    meniscus: metal does not wet the refractory). UV: u across, v = distance downstream; both in tiles of UV m."""
    prof = [(-w / 2, 0.0), (-w / 2, depth - crown), (-w / 4, depth - crown * 0.3), (0.0, depth),
            (w / 4, depth - crown * 0.3), (w / 2, depth - crown), (w / 2, 0.0)]
    n = max(1, int(round(L / step)))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rings = [[bm.verts.new((x, L * i / n, z)) for x, z in prof] for i in range(n + 1)]
    cum = [0.0]
    for p, q in zip(prof, prof[1:] + prof[:1]):
        cum.append(cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    m = len(prof)
    for i in range(n):
        for j in range(m):
            k = (j + 1) % m
            f = bm.faces.new((rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]))
            for l, (u, v) in zip(f.loops, ((cum[j], L * i / n), (cum[j + 1], L * i / n), (cum[j + 1], L * (i + 1) / n),
                                           (cum[j], L * (i + 1) / n))):
                l[uv].uv = (u / UV, v / UV)
    for ring in (rings[0], rings[-1]):
        f = bm.faces.new(ring)
        for l in f.loops:
            l[uv].uv = (l.vert.co.x / UV, l.vert.co.z / UV)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_flow_fall(path, r0, r1, segs=10):
    """A falling stream along the path (its first point = the origin end): radius r0 -> r1, gently rippled; UV v =
    distance along the path, u around."""
    path = [Vector(p) for p in path]
    total = sum((b - a).length for a, b in zip(path, path[1:]))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    t = (path[1] - path[0]).normalized()
    u = t.orthogonal().normalized()
    rings, s = [], 0.0
    for i, p in enumerate(path):
        if i:
            s += (p - path[i - 1]).length
        t1 = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        u = (t.rotation_difference(t1) @ u)
        u = (u - t1 * u.dot(t1)).normalized()
        t = t1
        v = t.cross(u)
        r = r0 + (r1 - r0) * (s / total) ** 0.6
        r *= 1.0 + 0.07 * sin(s * 41.0) * (s / total)
        rings.append(([bm.verts.new(p + (u * cos(2 * pi * k / segs) + v * sin(2 * pi * k / segs)) * r)
                       for k in range(segs)], s))
    for (a, sa), (b, sb) in zip(rings, rings[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            f = bm.faces.new((a[k], a[j], b[j], b[k]))
            for l, (uu, vv) in zip(f.loops, ((k / segs, sa), ((k + 1) / segs, sa), ((k + 1) / segs, sb), (k / segs, sb))):
                l[uv].uv = (uu * 2 * pi * r0 / UV, vv / UV)
    for ring, _s in (rings[0], rings[-1]):
        f = bm.faces.new(ring)
        for l in f.loops:
            l[uv].uv = (0.0, _s / UV)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def ballistic(p0, h, v0, z_end, n=14, g=9.81):
    """Points of a stream that leaves p0 horizontally along h at v0 m/s and falls to z_end."""
    p0, h = Vector(p0), Vector((h[0], h[1], 0)).normalized()
    t_end = math.sqrt(max(1e-6, 2 * (p0.z - z_end) / g))
    return [p0 + h * v0 * (t_end * k / n) - Vector((0, 0, 0.5 * g * (t_end * k / n) ** 2)) for k in range(n + 1)]


def flow_obj(name, bm, origin, parent, parent_at=(0, 0, 0)):
    """FeFlow part: bm given around its own origin; origin and parent_at in block coordinates (unrotated parents)."""
    P = Part(name)
    P.put(bm, "fx_molten")
    return P.build(origin=tuple(Vector(origin) - Vector(parent_at)), parent=parent, bevel=0.0)


def strip_obj(name, a, b, parent, parent_at=(0, 0, 0), floor=LV["zf"] - 0.002, top=METAL, w=STRIP_W):
    """Level metal strip from a to b (2D) in a launder, v downstream (a -> b)."""
    a3, b3 = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b3 - a3
    bm = bm_flow_strip(d.length, w, top - floor)
    bm.transform(R(math.degrees(math.atan2(d.y, d.x)) - 90, "Z"))
    return flow_obj(name, bm, (a[0], a[1], floor), parent, parent_at)


def pool_obj(name, cx, cy, sx, sy, parent, parent_at=(0, 0, 0), floor=LV["zf"] - 0.002, top=METAL - 0.0015):
    bm = bm_flow_strip(sy, sx, top - floor, crown=0.003)
    return flow_obj(name, bm, (cx, cy - sy / 2, floor), parent, parent_at)


def fall_obj(name, pts, r0, r1, parent, parent_at=(0, 0, 0)):
    o = Vector(pts[0])
    bm = bm_flow_fall([Vector(p) - o for p in pts], r0, r1)
    return flow_obj(name, bm, o, parent, parent_at)


def motor_v(P, x, y, z0, z1, r, paint="paint_green2"):
    """Small vertical TEFC motor (axis Z): finned frame, end shields, fan cowl on top, terminal box."""
    M = T(x, y, 0)
    P.put(bm_lathe([(0, z0), (r * 0.85, z0), (r, z0 + 0.012), (r, z1 - 0.012), (r * 0.9, z1), (0, z1)], 32), paint, M)
    n = 20
    for k in range(n):
        a = 360.0 * k / n
        if abs(((a - 270 + 180) % 360) - 180) < 20:
            continue
        P.put(bm_box(0.006, r * 0.18, z1 - z0 - 0.03, M=R(a, "Z") @ T(0, r + r * 0.07, (z0 + z1) / 2)), paint, M)
    P.put(bm_lathe([(r * 0.98, z1), (r * 1.02, z1), (r * 1.02, z1 + 0.05), (r * 0.6, z1 + 0.062), (0, z1 + 0.062)], 32),
          paint, M)
    P.put(bm_box(r * 0.8, r * 0.6, r * 0.6, M=T(0, -r - r * 0.25, (z0 + z1) / 2 + 0.01)), paint, M)


def blade_fan(F, r, hub, blades=6, chord=0.10, pitch=24.0, mat="galv"):
    """Axial fan in the XY plane (axis Z, around the origin): hub and twisted blades."""
    F.put(bm_lathe([(0, -0.03), (hub, -0.03), (hub, 0.03), (hub * 0.7, 0.05), (0, 0.055)], 24), "paint_black")
    for k in range(blades):
        a = 360.0 * k / blades
        L = r - hub - 0.01
        n = 3 if hi() else 2
        for j in range(n):                    # root -> tip: less pitch, narrower (a twisted blade in steps)
            f0 = j / n
            rr = hub + L * (f0 + 0.5 / n)
            F.put(bm_box(L / n + 0.002, chord * (1.0 - 0.25 * f0), 0.005,
                         M=R(a, "Z") @ T(rr, 0, 0) @ R(pitch * (1.0 - 0.45 * f0), "X")), mat)


# =============================================================================================== Metal Chute
def build_metal_chute():
    """Metal Chute (1 block): a lined steel launder junction on four angle-iron legs. Arms: a trough to each side
    (bolted U flange at the face), a nozzle down (the metal falls into the chute below), a hopper up. A side with no
    arm is closed by its dam (FeDam_*, switched by FxVisual)."""
    materials()
    base = empty("feMetalChute_Base")
    P = Part("feMetalChute_Core")
    zb, zf, zr = LV["zb"], LV["zf"], LV["zr"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            angle_post(P, sx * 0.145, sy * 0.145, -sx, -sy, 0.012, zb, w=0.045, t=0.006, mat="frame")
            P.put(bm_box(0.09, 0.09, 0.012, M=T(sx * 0.125, sy * 0.125, 0.006)), "frame")
            if hi():
                hex_nut(P, "bolt", T(sx * 0.125, sy * 0.125, 0.012), af=0.016, h=0.009, stud=0.008)
    for s in (-1, 1):                          # base frame around the nozzle path, braces on two sides
        P.put(bm_box(0.29, 0.04, 0.012, M=T(0, s * 0.125, 0.006)), "frame")
        P.put(bm_box(0.04, 0.21, 0.012, M=T(s * 0.125, 0, 0.006)), "frame")
        flat(P, (-0.13, s * 0.148, 0.04), (0.13, s * 0.148, zb - 0.03), 0.03, 0.005, (0, 1, 0))
        flat(P, (s * 0.148, -0.13, zb - 0.03), (s * 0.148, 0.13, 0.04), 0.03, 0.005, (1, 0, 0))
    # core: floor with the drop hole (plugged by FeDam_NY when there is no chute below), corner blocks, corners
    t = 0.008
    for s in (-1, 1):
        P.put(bm_box(0.30, 0.07, t, M=T(0, s * 0.115, zb + t / 2)), "paint_black")
        P.put(bm_box(0.07, 0.16, t, M=T(s * 0.115, 0, zb + t / 2)), "paint_black")
        P.put(bm_box(0.244, 0.072, zf - zb - t, M=T(0, s * 0.086, (zb + t + zf) / 2)), "castable")
        P.put(bm_box(0.072, 0.10, zf - zb - t, M=T(s * 0.086, 0, (zb + t + zf) / 2)), "castable")
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.put(bm_box(0.07, 0.07, zr - zf, M=T(sx * 0.115, sy * 0.115, (zf + zr) / 2)), "castable")
            angle_post(P, sx * 0.15, sy * 0.15, -sx, -sy, zb, zr + 0.004, w=0.045, t=0.006, mat="paint_black")
    if hi():
        nameplate(P, T(0.0, -0.152, 0.30) @ R(180, "Z"), w=0.08, h=0.04)
    core = P.build(parent=base)
    if not hi():
        cull_hidden(core)
    pool_obj("FeFlow_C_Still", 0, 0, 0.25, 0.25, base)

    C = Vector((0, 0, 0.5))
    for name, d in W.ARMS.items():
        d = Vector(d)
        a = Part("FeArm_" + name)
        if d.z == 0:
            launder(a, d.xy * 0.10, d.xy * 0.5, M0=T(0, 0, -0.5), ends=(None, "flange"))
            arm = a.build(origin=tuple(C), parent=base)
            strip_obj("FeFlow_" + name, d.xy * 0.115, d.xy * 0.5, arm, C)
            dm = Part("FeDam_" + name)               # the core wall on this side, while it has no arm
            Md = T(0, 0, -0.5) @ along((0, 0), d.xy)[0]
            dm.put(bm_box(0.16, zr - zf, 0.04, M=T(0, (zf + zr) / 2, 0.10)), "castable", Md)
            dm.put(bm_box(0.30, zr - zb, t, M=T(0, (zb + zr) / 2, 0.146)), "paint_black", Md)
            dm.build(origin=tuple(C), parent=base)
        elif d.z < 0:                                # nozzle: the metal drops into the chute below
            a.put(bm_box(0.16, 0.16, zb - 0.21, M=T(0, 0, (zb + 0.21) / 2 - 0.5)), "paint_black")
            a.put(bm_box(0.12, 0.12, zb - 0.20 + 0.002, M=T(0, 0, (zb + 0.20) / 2 - 0.5)), "castable")
            a.put(bm_lathe([(0.04, 0.20), (0.075, 0.20), (0.075, 0.23), (0.04, 0.23)], 20), "castable_hot", T(0, 0, -0.5))
            for s in (-1, 1):
                a.put(bm_box(0.19, 0.012, 0.03, M=T(0, s * 0.086, 0.30 - 0.5)), "steeldark")
            arm = a.build(origin=tuple(C), parent=base)
            fall_obj("FeFlow_NY_Fall", [(0, 0, zf - 0.002), (0, 0, 0.0)], 0.032, 0.022, arm, C)
            dm = Part("FeDam_NY")
            dm.put(bm_box(0.10, 0.10, zf - zb - t, M=T(0, 0, (zb + t + zf) / 2 - 0.5)), "castable")
            dm.put(bm_box(0.16, 0.16, t, M=T(0, 0, zb + t / 2 - 0.5)), "paint_black")
            dm.build(origin=tuple(C), parent=base)
        else:                                        # hopper: takes the stream from the chute above
            z0, z1 = 0.72 - 0.5, 0.988 - 0.5
            for k in range(4):
                Mk = R(90 * k, "Z")
                q = [Mk @ Vector(p) for p in ((-0.07, -0.07, z0), (0.07, -0.07, z0), (0.15, -0.15, z1), (-0.15, -0.15, z1))]
                plate4(a, q, 0.008, "paint_black")
                q = [Mk @ Vector(p) for p in ((-0.06, -0.06, z0 + 0.004), (0.06, -0.06, z0 + 0.004),
                                              (0.135, -0.135, z1 - 0.03), (-0.135, -0.135, z1 - 0.03))]
                plate4(a, q, -0.025, "castable")
            for k in range(4):
                a.put(bm_box(0.13, 0.008, 0.10, M=R(90 * k, "Z") @ T(0, -0.065, 0.67 - 0.5)), "paint_black")
            a.put(bm_lathe([(0.035, 0.60), (0.06, 0.60), (0.06, 0.63), (0.035, 0.63)], 20), "castable_hot", T(0, 0, -0.5))
            for s in (-1, 1):
                a.put(bm_box(0.34, 0.05, 0.012, M=T(0, s * 0.135, 0.994 - 0.5)), "steeldark")
                a.put(bm_box(0.05, 0.24, 0.012, M=T(s * 0.145, 0, 0.994 - 0.5)), "steeldark")
                flat(a, (s * 0.15, -0.12, zr - 0.5), (s * 0.08, -0.07, 0.75 - 0.5), 0.03, 0.006, (1, 0, 0), "frame")
                flat(a, (s * 0.15, 0.12, zr - 0.5), (s * 0.08, 0.07, 0.75 - 0.5), 0.03, 0.006, (1, 0, 0), "frame")
            arm = a.build(origin=tuple(C), parent=base)
            fall_obj("FeFlow_PY_Fall", [(0, 0, METAL - 0.004), (0, 0, 1.0)], 0.022, 0.03, arm, C)
    return base


# =============================================================================================== Casting Table
MX = -0.16                                   # the mold / inlet line (x)


def build_caster():
    """Casting Table (1 block): metal comes in at the back along a short lined launder at chute height, a flap gate
    lifts and it falls into an open cast-iron permanent mold on a ribbed cast table; finished casts wait on the front
    ledge for the belt; quench tank with water on the right."""
    materials()
    P = Part("feCaster_Base")
    zb, zf, zr = LV["zb"], LV["zf"], LV["zr"]
    TOP = 0.26                                # table top
    X0, X1, Y0, Y1 = -0.45, 0.12, -0.41, 0.31
    # cast-iron table: top plate with T-slots, ribbed apron, four tapered legs on feet
    P.put(bm_box(X1 - X0, Y1 - Y0, 0.05, M=T((X0 + X1) / 2, (Y0 + Y1) / 2, TOP - 0.025)), "iron")
    if hi():
        for x in (-0.36, -0.16, 0.04):
            P.put(bm_box(0.018, Y1 - Y0 + 0.002, 0.012, M=T(x, (Y0 + Y1) / 2, TOP - 0.005)), "soot")
    for x in (X0 + 0.012, X1 - 0.012):
        P.put(bm_box(0.024, Y1 - Y0, 0.07, M=T(x, (Y0 + Y1) / 2, TOP - 0.085)), "iron")
    for y in (Y0 + 0.012, Y1 - 0.012, (Y0 + Y1) / 2):
        P.put(bm_box(X1 - X0, 0.024, 0.07, M=T((X0 + X1) / 2, y, TOP - 0.085)), "iron")
    for x in (X0 + 0.05, X1 - 0.05):
        for y in (Y0 + 0.05, Y1 - 0.05):
            P.put(bm_frustum(0.04, 0.04, 0.03, 0.03, 0.02, TOP - 0.05, cx=x, cy=y), "iron")
            P.put(bm_box(0.11, 0.11, 0.02, M=T(x, y, 0.01)), "iron")
            if hi():
                hex_nut(P, "bolt", T(x + 0.035, y, 0.02), af=0.016, h=0.009, stud=0.006)
    P.put(bm_box(X1 - X0 - 0.1, 0.03, 0.025, M=T((X0 + X1) / 2, Y0 + 0.05, 0.10)), "iron")        # stretchers
    P.put(bm_box(X1 - X0 - 0.1, 0.03, 0.025, M=T((X0 + X1) / 2, Y1 - 0.05, 0.10)), "iron")
    # the mold: cast-iron box, cavity 0.30 x 0.26 x 0.065 (floor 0.292), ribs and lifting lugs
    CB = TOP + 0.032
    MW, MD = 0.42, 0.36
    for s in (-1, 1):
        P.put(bm_box(0.06, MD, 0.10, M=T(MX + s * (MW / 2 - 0.03), 0, TOP + 0.05)), "iron")
        P.put(bm_box(MW - 0.12, 0.05, 0.10, M=T(MX, s * (MD / 2 - 0.025), TOP + 0.05)), "iron")
        P.put(bm_cyl(0.022, 0.05, 16, M=T(MX + s * (MW / 2 + 0.025), 0, TOP + 0.06) @ AX("X")), "iron")   # lugs
        for y in (-0.10, 0.10):
            P.put(bm_box(0.012, 0.012, 0.08, M=T(MX + s * (MW / 2 + 0.006), y, TOP + 0.045)), "iron")  # ribs
    P.put(bm_box(MW - 0.12, MD - 0.10, CB - TOP, M=T(MX, 0, (CB + TOP) / 2)), "iron")
    P.put(bm_box(0.296, 0.256, 0.002, M=T(MX, 0, CB - 0.001)), "soot")                             # mold dressing
    # inlet launder from the back face (metal level 0.45) to a pouring lip over the mold
    launder(P, (MX, 0.5), (MX, 0.20), ends=("flange", None))
    for s in (-1, 1):                     # end wall with the nozzle opening (0.06 wide)
        P.put(bm_box(0.092, 0.04, zr - zf, M=T(MX + s * 0.076, 0.22, (zf + zr) / 2)), "castable")
        P.put(bm_box(0.10, 0.008, zr - zb, M=T(MX + s * 0.08, 0.196, (zb + zr) / 2)), "paint_black")
        P.put(bm_box(0.02, 0.075, 0.07, M=T(MX + s * 0.038, 0.165, zf + 0.03)), "castable_hot")   # nozzle sides
        P.put(bm_box(0.01, 0.075, 0.12, M=T(MX + s * 0.053, 0.165, zf + 0.0)), "steeldark")
        P.put(bm_box(0.012, 0.02, 0.06, M=T(MX + s * 0.045, 0.135, 0.535)), "steeldark")          # gate hinge cheeks
    P.put(bm_box(0.06, 0.008, zf - zb, M=T(MX, 0.196, (zb + zf) / 2)), "paint_black")
    P.put(bm_box(0.06, 0.075, 0.03, M=T(MX, 0.165, zf - 0.017)), "castable_hot")                  # nozzle floor
    P.put(bm_box(0.116, 0.075, 0.01, M=T(MX, 0.165, zf - 0.037)), "steeldark")
    for x in (MX - 0.12, MX + 0.12):                                                              # launder stand
        P.put(bm_box(0.04, 0.04, zb, M=T(x, 0.40, zb / 2)), "frame")
        P.put(bm_box(0.09, 0.09, 0.012, M=T(x, 0.40, 0.006)), "frame")
    P.put(bm_box(0.30, 0.05, 0.03, M=T(MX, 0.40, zb - 0.015)), "frame")
    # front ledge and roller run-out for the finished casts (towards the belt)
    P.put(bm_box(0.30, 0.09, 0.02, M=T(-0.25, -0.455, 0.19)), "steeldark")
    for k in range(3):
        P.put(bm_cyl(0.011, 0.28, 12, M=T(-0.25, -0.425 - k * 0.03, 0.212 - k * 0.006) @ AX("X")), "steel")
    for s in (-1, 1):
        P.put(bm_box(0.012, 0.09, 0.05, M=T(-0.25 + s * 0.15, -0.455, 0.205)), "steeldark")
    # quench tank on the floor (right): rolled rim, drain cock, water
    QX0, QX1, QY0, QY1, QH = 0.17, 0.47, -0.42, 0.30, 0.42
    for s in (-1, 1):
        P.put(bm_box(0.008, QY1 - QY0, QH, M=T((QX0 if s < 0 else QX1) - s * 0.004, (QY0 + QY1) / 2, QH / 2)), "rust")
        P.put(bm_box(QX1 - QX0, 0.008, QH, M=T((QX0 + QX1) / 2, (QY0 if s < 0 else QY1) - s * 0.004, QH / 2)), "rust")
    P.put(bm_box(QX1 - QX0, QY1 - QY0, 0.01, M=T((QX0 + QX1) / 2, (QY0 + QY1) / 2, 0.02)), "rust")
    for x, y, sx, sy in ((QX0, QY0, 1, 1), (QX1, QY0, -1, 1), (QX0, QY1, 1, -1), (QX1, QY1, -1, -1)):
        angle_post(P, x, y, sx, sy, 0.0, QH + 0.01, w=0.035, t=0.005, mat="paint_black")
    for y in (QY0 + 0.004, QY1 - 0.004):
        P.put(bm_box(QX1 - QX0 + 0.02, 0.025, 0.012, M=T((QX0 + QX1) / 2, y, QH + 0.006)), "paint_black")
    for x in (QX0 + 0.004, QX1 - 0.004):
        P.put(bm_box(0.025, QY1 - QY0 + 0.02, 0.012, M=T(x, (QY0 + QY1) / 2, QH + 0.006)), "paint_black")
    P.put(bm_box(QX1 - QX0 - 0.016, QY1 - QY0 - 0.016, 0.004, M=T((QX0 + QX1) / 2, (QY0 + QY1) / 2, QH - 0.06)),
          "fx_liquid")
    tube(P, [(QX1 - 0.04, QY0, 0.06), (QX1 - 0.04, QY0 - 0.04, 0.06)], 0.012, mat="bronze")
    P.put(bm_box(0.012, 0.03, 0.05, M=T(QX1 - 0.04, QY0 - 0.045, 0.085)), "bronze")
    # tools: tongs and a skimmer on the tank rim, a wooden-handled ladle hung on the table
    for dx in (-0.012, 0.012):
        flat(P, (QX0 + 0.05 + dx, QY0 + 0.05, QH + 0.02), (QX0 + 0.08 + dx * 2, QY1 - 0.08, QH + 0.03), 0.012, 0.008,
             (0, 0, 1), "steeldark")
    seg(P, (QX1 - 0.06, QY0 + 0.05, QH + 0.02), (QX1 - 0.09, QY1 - 0.20, QH + 0.05), 0.007, "steeldark", 8)
    P.put(bm_cyl(0.05, 0.006, 20, M=T(QX1 - 0.09, QY1 - 0.15, QH + 0.05) @ R(8, "X")), "steeldark")
    seg(P, (QX1 - 0.06, QY0 + 0.05, QH + 0.02), (QX1 - 0.055, QY0 - 0.02, QH + 0.015), 0.014, "wood", 10)
    nameplate(P, T(-0.16, Y0 - 0.001, TOP - 0.09) @ R(180, "Z"), w=0.10, h=0.05)
    base = P.build()
    if not hi():
        cull_hidden(base)

    gate = Part("FeTilt_a-70_Gate")                       # flap gate, hinged across the lip (opens while it pours)
    gate.put(bm_box(0.075, 0.012, 0.11, M=T(MX, 0.124, 0.47)), "steeldark")
    gate.put(bm_box(0.06, 0.006, 0.08, M=T(MX, 0.131, 0.47)), "castable_hot")
    gate.put(bm_cyl(0.008, 0.09, 12, M=T(MX, 0.124, 0.53) @ AX("X")), "steel")
    gate.put(bm_box(0.01, 0.012, 0.09, M=T(MX + 0.05, 0.124, 0.575)), "steeldark")              # lever
    gate.put(bm_cyl(0.012, 0.04, 12, M=T(MX + 0.05, 0.124, 0.63)), "wood")
    to_local(gate, (MX, 0.124, 0.53), (0, 0, 90))
    gate.build(origin=(MX, 0.124, 0.53), rot=(0, 0, 90), parent=base)

    strip_obj("FeFlow_In", (MX, 0.5), (MX, 0.20), base)
    strip_obj("FeFlow_Lip", (MX, 0.215), (MX, 0.128), base, w=0.058)
    fall_obj("FeFlow_Pour_Fall", ballistic((MX, 0.13, METAL - 0.012), (0, -1), 0.4, CB + 0.01), 0.016, 0.010, base)
    m = Part("FeCastMetal")                                # pivot on the cavity floor; CasterVisual scales its height
    m.put(bm_frustum(0.146, 0.126, 0.148, 0.128, 0.0, 0.062), "fx_molten")
    m.build(origin=(MX, 0, CB + 0.002), parent=base, bevel=0.0)
    r = Part("FeCastReady")
    for k, (x, y, z) in enumerate(((-0.075, 0.0, 0.0), (0.075, 0.0, 0.0), (0.0, 0.0, 0.05))):
        r.put(bm_frustum(0.07, 0.05, 0.064, 0.044, z, z + 0.048, cx=x, cy=y), "iron")
    r.build(origin=(-0.25, -0.33, TOP), parent=base)
    empty("FeFx_Splash_1", (MX, 0.08, CB + 0.03), parent=base)
    empty("FeFx_Steam_1", (MX, 0.0, CB + 0.09), parent=base)
    return base


# =============================================================================================== Foundry
PIV = Vector((-0.02, 0.0, 1.385))           # tilt axis = the spout lip (the stream does not move while it tilts)
FX0, FR = 0.40, 0.31                         # furnace axis x, shell radius
FZ0, FZ1 = 0.70, 1.40                        # shell bottom, top
TILT = 28.0
OUTS = [((-0.63, 0.0), (-1.0, 0.0)), ((-0.5, -0.13), (-0.5, -0.5)), ((-0.5, 0.13), (-0.5, 0.5)),
        ((0.63, 0.0), (1.0, 0.0)), ((0.5, -0.13), (0.5, -0.5)), ((0.5, 0.13), (0.5, 0.5))]


def furnace(F):
    """Tilting crucible furnace (coke, forced draught), geometry in block coordinates (moved to the pivot after)."""
    M = T(FX0, 0, 0)
    F.put(bm_lathe([(0, FZ0), (FR - 0.01, FZ0), (FR, FZ0 + 0.012), (FR, FZ1 - 0.006), (FR - 0.004, FZ1), (0.25, FZ1),
                    (0.25, FZ1 - 0.012), (0, FZ1 - 0.012)], 48), "paint_black", M)
    for z in (FZ0 + 0.06, (FZ0 + FZ1) / 2, FZ1 - 0.05):                                  # bands
        F.put(bm_lathe([(FR, z - 0.02), (FR + 0.014, z - 0.016), (FR + 0.014, z + 0.016), (FR, z + 0.02)], 48),
              "steeldark", M)
    F.put(bm_lathe([(0.20, FZ1 - 0.004), (0.25, FZ1 - 0.004), (0.25, FZ1 + 0.008), (0.20, FZ1 + 0.008)], 40),
          "castable_hot", M)
    if hi():
        rivet_row(F, (FX0 + FR, -0.0, FZ0 + 0.10), (FX0 + FR, 0.0, FZ1 - 0.09), 9, (1, 0, 0), r=0.007)
    # lid: steel ring filled with castable, flue collar, lifting lugs and a glowing bore
    F.put(bm_lathe([(0.09, FZ1 + 0.008), (FR + 0.012, FZ1 + 0.008), (FR + 0.012, FZ1 + 0.06), (FR - 0.01, FZ1 + 0.075),
                    (0.12, FZ1 + 0.075), (0.12, FZ1 + 0.13), (0.10, FZ1 + 0.135), (0.085, FZ1 + 0.13), (0.085, FZ1 + 0.06),
                    (0.09, FZ1 + 0.008)], 48), "paint_black", M)
    F.put(bm_lathe([(0.0, FZ1 + 0.055), (0.086, FZ1 + 0.055), (0.086, FZ1 + 0.06), (0.0, FZ1 + 0.06)], 24), "fx_glow", M)
    F.put(bm_lathe([(0.086, FZ1 + 0.06), (0.09, FZ1 + 0.06), (0.09, FZ1 + 0.125), (0.086, FZ1 + 0.125)], 24),
          "castable_hot", M)
    for s in (-1, 1):
        F.put(bm_box(0.03, 0.02, 0.07, M=T(FX0 + 0.12, s * 0.2, FZ1 + 0.10)), "steeldark")
        F.put(bm_cyl(0.022, 0.024, 14, M=T(FX0 + 0.12, s * 0.2, FZ1 + 0.13) @ AX("Y")), "steeldark")
    # spout: cast steel nose lined with burnt castable, notch in the lid above it
    S0, S1 = FX0 - FR + 0.03, PIV.x
    F.put(bm_box(S0 - S1 + 0.01, 0.13, 0.045, M=T((S0 + S1) / 2, 0, PIV.z - 0.0625)), "steeldark")
    for s in (-1, 1):
        F.put(bm_box(S0 - S1, 0.02, 0.06, M=T((S0 + S1) / 2 + 0.005, s * 0.055, PIV.z + 0.012)), "steeldark")
        F.put(bm_box(S0 - S1, 0.02, 0.05, M=T((S0 + S1) / 2 + 0.005, s * 0.038, PIV.z + 0.008)), "castable_hot")
    F.put(bm_box(S0 - S1, 0.06, 0.02, M=T((S0 + S1) / 2 + 0.005, 0, PIV.z - 0.03)), "castable_hot")
    F.put(bm_box(0.02, 0.13, 0.05, M=T(S1 + 0.002, 0, PIV.z - 0.04)), "steeldark")                 # lip nose
    # cradle: a band round the shell and a flanged arm on each side out to its trunnion; the back arm is boxed (it
    # carries the blast from the hollow trunnion down to the windbox)
    F.put(bm_lathe([(FR - 0.005, 0.90), (FR + 0.025, 0.90), (FR + 0.025, 1.18), (FR - 0.005, 1.18)], 48), "frame", M)
    q = [(PIV.x - 0.05, PIV.z - 0.05), (PIV.x + 0.05, PIV.z + 0.05), (FX0 + 0.06, 1.16), (FX0 + 0.06, 0.92),
         (FX0 - 0.04, 0.88)]
    for s in (-1, 1):
        y0, y1 = (-0.36, -0.335) if s < 0 else (0.335, 0.39)
        F.put(bm_prism(q, -y1, -y0, M=R(90, "X")), "frame")                 # (x, z) polygon, extruded along y
        for a, b in ((q[1], q[2]), (q[4], q[0]), (q[2], q[3])):              # edge flanges: a channel section
            yc = (y0 + y1) / 2
            d = Vector((b[0] - a[0], 0, b[1] - a[1]))
            nrm = Vector((d.z, 0, -d.x)).normalized()
            flat(F, (a[0], yc, a[1]), (b[0], yc, b[1]), abs(y1 - y0) + 0.04, 0.012, nrm, "frame")
        F.put(bm_cyl(0.045, 0.10, 24, M=T(PIV.x, s * 0.40, PIV.z) @ AX("Y")), "steel")               # trunnion
        F.put(bm_cyl(0.07, 0.03, 24, M=T(PIV.x, s * 0.34, PIV.z) @ AX("Y")), "frame")                 # boss
    for k in range(13):                                           # gear sector on the front arm, centred on the axis
        a = radians(-62 - 4.6 * k)
        p = PIV + Vector((cos(a), 0, sin(a))) * 0.225
        F.put(bm_box(0.018, 0.03, 0.028, M=T(p.x, -0.365, p.z) @ R(-math.degrees(a) - 90, "Y")), "steel")
        q = PIV + Vector((cos(a), 0, sin(a))) * 0.20
        F.put(bm_box(0.022, 0.03, 0.026, M=T(q.x, -0.365, q.z) @ R(-math.degrees(a) - 90, "Y")), "frame")
    for a in (-62, -117):                                         # sector arms back to the boss
        q = PIV + Vector((cos(radians(a)), 0, sin(radians(a)))) * 0.19
        flat(F, (PIV.x, -0.365, PIV.z), tuple(q + Vector((0, -0.365, 0))), 0.03, 0.012, (0, 1, 0), "frame")
    # windbox and tuyere at the back, bottom; peep sight glowing at the front
    F.put(bm_box(0.24, 0.10, 0.12, M=T(FX0, 0.31, FZ0 + 0.10)), "frame")
    tube(F, [(FX0 - 0.08, 0.345, 1.24), (FX0 - 0.08, 0.345, FZ0 + 0.17)], 0.04, mat="frame")
    F.put(bm_box(0.08, 0.05, 0.08, M=T(FX0 - 0.12, -0.31, FZ0 + 0.08)), "steeldark")
    F.put(bm_cyl(0.022, 0.006, 16, M=T(FX0 - 0.12, -0.338, FZ0 + 0.08) @ AX("Y")), "fx_glow")
    nameplate(F, T(0.30, -0.357, 1.10) @ R(180, "Z"), w=0.12, h=0.06)


def pedestal(P, y):
    """A-frame pedestal under a trunnion: two box legs, brace, base plates and a split bearing on top."""
    for x0, x1 in ((-0.30, PIV.x - 0.05), (0.22, PIV.x + 0.05)):
        beam(P, (x0, y, 0.09), (x1, y, PIV.z - 0.06), 0.05, mat="paint_red")
        P.put(bm_box(0.12, 0.10, 0.012, M=T(x0, y, 0.086)), "paint_red")
        if hi():
            for dx in (-0.035, 0.035):
                hex_nut(P, "bolt", T(x0 + dx, y, 0.092), af=0.016, h=0.009, stud=0.008)
    P.put(bm_box(0.40, 0.04, 0.04, M=T(-0.04, y, 0.60)), "paint_red")
    P.put(bm_box(0.16, 0.06, 0.06, M=T(PIV.x, y, PIV.z - 0.06)), "paint_red")
    P.put(bm_lathe([(0.046, -0.03), (0.085, -0.03), (0.085, 0.03), (0.046, 0.03)], 32, M=T(PIV.x, y, PIV.z) @ AX("Y")),
          "iron")
    for s in (-1, 1):
        P.put(bm_box(0.04, 0.06, 0.03, M=T(PIV.x + s * 0.095, y, PIV.z)), "iron")
        hex_nut(P, "bolt", T(PIV.x + s * 0.095, y, PIV.z + 0.015), af=0.016, h=0.009, stud=0.006)


def build_foundry():
    """Foundry (2 x 2 x 1): coke-fired tilting crucible furnace on lip-axis trunnions (geared hand wheel), forced
    draught from an electric blower through the hollow back trunnion, fume hood; it pours into a lined tundish that
    feeds a launder system with a slide gate at each of the six outlets of the Smelter."""
    materials()
    P = Part("feM_Foundry_Base")
    skid(P, -0.98, 0.98, -0.48, 0.48, h=0.08, cross=(), mat="frame", bolts=hi())
    for x in (-0.5, 0.0, 0.5):
        P.put(bm_box(0.07, 0.88, 0.07, M=T(x, 0, 0.035)), "frame")
    # launders: tundish (deeper, under the lip), main runs, junction boxes, six outlets
    TZ = 0.38
    lvT = dict(LV, zb=0.32)
    junction(P, -0.02, 0, 0.30, lv=lvT, floor=TZ, open_sides="X")
    for s in (-1, 1):
        launder(P, (s * 0.13 - 0.02, 0), (s * 0.37, 0))
        junction(P, s * 0.5, 0, 0.26)
    for (a, b) in OUTS:
        launder(P, a, b, ends=(None, "flange"))
        F_, L_ = along(a, b)
        for s in (-1, 1):                                 # gate guides and the yoke with its screw nut
            P.put(bm_box(0.03, 0.03, 0.23, M=T(s * 0.145, LV["zr"] + 0.08, 0.05) @ R(-90, "X")), "steeldark", F_)
        P.put(bm_box(0.33, 0.04, 0.03, M=T(0, 0.75, 0.05)), "steeldark", F_)
        P.put(bm_cyl(0.02, 0.04, 6, M=T(0, 0.75, 0.05) @ R(-90, "X")), "bolt", F_)
        Mt = F_ @ T(0, 0, L_ * 0.72)                                                 # trestle near the face
        for s in (-1, 1):
            P.put(bm_box(0.04, LV["zb"] - 0.08, 0.04, M=T(s * 0.10, (LV["zb"] + 0.08) / 2, 0)), "frame", Mt)
        P.put(bm_box(0.28, 0.03, 0.05, M=T(0, LV["zb"] - 0.015, 0)), "frame", Mt)
    for cx, sz in ((-0.02, 0.30), (-0.5, 0.26), (0.5, 0.26)):                        # stands under the boxes
        for sx in (-1, 1):
            for sy in (-1, 1):
                P.put(bm_box(0.04, 0.04, (0.32 if cx == -0.02 else LV["zb"]) - 0.08,
                             M=T(cx + sx * (sz / 2 - 0.03), sy * (sz / 2 - 0.03), ((0.32 if cx == -0.02 else LV["zb"]) + 0.08) / 2)),
                      "frame")
    # pedestals, rest beam, hood and its posts
    for y in (-0.41, 0.41):
        pedestal(P, y)
    for y in (-0.30, 0.30):
        P.put(bm_box(0.06, 0.06, 0.56, M=T(0.70, y, 0.36)), "paint_red")
    P.put(bm_box(0.08, 0.66, 0.05, M=T(0.70, 0, 0.665)), "paint_red")
    P.put(bm_box(0.10, 0.20, 0.012, M=T(0.70, 0, 0.693)), "steeldark")
    for x, y in ((PIV.x, -0.41), (PIV.x, 0.41)):
        P.put(bm_box(0.05, 0.05, 1.86 - (PIV.z + 0.09), M=T(x, y, (1.86 + PIV.z + 0.09) / 2)), "frame")
    for y in (-0.44, 0.44):
        P.put(bm_box(0.05, 0.05, 1.78, M=T(0.945, y, 0.08 + 0.89)), "frame")
        flat(P, (0.945, y, 0.20), (0.945, y * 0.2, 0.08 + 0.01), 0.04, 0.006, (1, 0, 0))
    hx0, hx1, hy, hz0, hz1 = -0.06, 0.97, 0.47, 1.86, 1.975
    tx0, tx1, ty = 0.30, 0.60, 0.16
    for q in (((hx0, -hy, hz0), (hx1, -hy, hz0), (tx1, -ty, hz1), (tx0, -ty, hz1)),
              ((hx1, hy, hz0), (hx0, hy, hz0), (tx0, ty, hz1), (tx1, ty, hz1)),
              ((hx0, hy, hz0), (hx0, -hy, hz0), (tx0, -ty, hz1), (tx0, ty, hz1)),
              ((hx1, -hy, hz0), (hx1, hy, hz0), (tx1, ty, hz1), (tx1, -ty, hz1))):
        plate4(P, q, 0.006, "stack")
    for y in (-hy, hy):
        P.put(bm_box(hx1 - hx0, 0.04, 0.03, M=T((hx0 + hx1) / 2, y, hz0 - 0.015)), "frame")
    for x in (hx0, hx1):
        P.put(bm_box(0.04, 2 * hy, 0.03, M=T(x, 0, hz0 - 0.015)), "frame")
    P.put(bm_lathe([(0.10, hz1 - 0.01), (0.13, hz1 - 0.01), (0.13, 1.995), (0.10, 1.995)], 24), "stack",
          T((tx0 + tx1) / 2, 0, 0))
    # forced draught: blower (impeller seen through the eye guard), motor, duct to the back trunnion
    BX, BY, BZ = -0.80, 0.13, 0.72
    P.put(bm_lathe([(0.06, -0.045), (0.15, -0.045), (0.155, -0.03), (0.155, 0.03), (0.15, 0.045), (0.02, 0.045),
                    (0.02, 0.05), (0.0, 0.05)], 40, M=T(BX, BY, BZ) @ AX("Y")), "paint_green2")
    P.put(bm_box(0.08, 0.09, 0.20, M=T(BX + 0.115, BY, BZ + 0.10)), "paint_green2")                  # scroll outlet
    P.put(bm_lathe([(0.06, -0.03), (0.075, -0.03), (0.075, 0.005), (0.06, 0.005)], 32, M=T(BX, BY - 0.05, BZ) @ AX("Y")),
          "paint_green2")
    W.cowl_grille(P, BY - 0.082, BZ, 0.075, "steeldark", x0=BX)
    for x in (BX - 0.10, BX + 0.10):          # stand: two rails on four legs, clear of the launders
        P.put(bm_box(0.04, 0.36, 0.04, M=T(x, 0.27, BZ - 0.175)), "frame")
        for y in (0.17, 0.43):
            P.put(bm_box(0.04, 0.04, BZ - 0.175 - 0.08, M=T(x, y, (BZ - 0.175 + 0.08) / 2)), "frame")
    P.put(bm_box(0.24, 0.20, 0.012, M=T(BX, 0.28, BZ - 0.15)), "frame")
    Fb = Part("FeSpin_x3_Blower")
    W.tefc_motor(P, Fb, BZ, 0.20, 0.36, 0.07, "paint_green2", 0.055, 0.055, n_fins=20, x0=BX, F_origin=(BX, 0, BZ))
    for k in range(8):                                      # backward-curved impeller blades behind the eye
        a = 360.0 * k / 8
        Fb.put(bm_box(0.008, 0.06, 0.10, M=T(0, BY + 0.01, 0) @ R(a, "Y") @ T(0, 0, 0.075) @ R(25, "Y")), "steeldark")
    Fb.put(bm_lathe([(0.0, BY + 0.035), (0.13, BY + 0.035), (0.13, BY + 0.043), (0.0, BY + 0.043)], 32, M=AX("Y")),
           "steeldark")
    Fb.put(bm_cyl(0.014, 0.23, 12, M=T(0, BY + 0.115, 0) @ AX("Y")), "steel")
    DUY = 0.465
    duct = [(BX + 0.115, BY, BZ + 0.20), (BX + 0.115, BY, 1.05), (BX + 0.115, DUY, 1.05), (PIV.x, DUY, 1.05),
            (PIV.x, DUY, PIV.z - 0.06)]
    tube(P, duct, 0.028, mat="paint_green2")
    P.put(bm_box(0.08, 0.05, 0.10, M=T(PIV.x, DUY, PIV.z - 0.01)), "iron")                         # swivel joint
    P.put(bm_cyl(0.05, 0.02, 20, M=T(PIV.x, 0.445, PIV.z) @ AX("Y")), "iron")
    P.put(bm_cyl(0.034, 0.03, 20, M=T(-0.40, DUY, 1.05) @ AX("X")), "paint_green2")                 # damper
    P.put(bm_box(0.012, 0.012, 0.09, M=T(-0.40, DUY, 1.05 + 0.07) @ R(30, "Y")), "paint_red")
    # coke bin with a shovel, temperature dial on the right post
    for s in (-1, 1):
        P.put(bm_box(0.006, 0.30, 0.34, M=T(-0.825 + s * 0.145, -0.32, 0.25)), "rust")
        P.put(bm_box(0.29, 0.006, 0.34 if s < 0 else 0.40, M=T(-0.825, -0.32 + s * 0.15, 0.25 + (0.03 if s > 0 else 0))), "rust")
    P.put(bm_box(0.29, 0.30, 0.01, M=T(-0.825, -0.32, 0.085)), "rust")
    P.put(bm_box(0.278, 0.288, 0.02, M=T(-0.825, -0.32, 0.37)), "coke")
    rnd = random.Random(3)
    for k in range(30 if hi() else 16):                   # lumps of coke heaped in the bin
        x, y = -0.825 + rnd.uniform(-0.11, 0.11), -0.32 + rnd.uniform(-0.11, 0.11)
        r_ = rnd.uniform(0.022, 0.042)
        z = 0.385 + 0.05 * (1 - ((x + 0.825) ** 2 + (y + 0.32) ** 2) / 0.025)
        lump = bmesh.new()
        bmesh.ops.create_icosphere(lump, subdivisions=1, radius=1.0)
        lump.transform(T(x, y, z) @ R(rnd.uniform(0, 360), "Z") @ R(rnd.uniform(0, 90), "X") @
                       B.S(r_ * rnd.uniform(1.0, 1.4), r_ * rnd.uniform(0.8, 1.1), r_ * rnd.uniform(0.6, 0.9)))
        P.put(lump, "coke")
    seg(P, (-0.70, -0.40, 0.42), (-0.62, -0.46, 1.02), 0.013, "wood", 10)
    P.put(bm_box(0.13, 0.004, 0.16, M=T(-0.71, -0.395, 0.37) @ R(-6, "Z") @ R(-12, "X")), "steeldark")
    W.dial_gauge(P, T(0.945, -0.468, 1.25) @ look((0, -1, 0)), r=0.055)
    nameplate(P, T(-0.30, -0.481, 0.20) @ R(180, "Z"), w=0.14, h=0.07)
    base = P.build()
    if not hi():
        cull_hidden(base)
    Fb.build(origin=(BX, 0, BZ), parent=base)

    F = Part("FeTilt_a%g_Furnace" % TILT)
    furnace(F)
    F.bm.transform(T(*(-PIV)))
    furn = F.build(origin=tuple(PIV), parent=base)
    strip_obj("FeFlow_Spout", (FX0 - FR + 0.04, 0), (PIV.x - 0.006, 0), furn, PIV, floor=PIV.z - 0.03,
              top=PIV.z - 0.004, w=0.07)
    empty("FeFx_Fire_1", tuple(Vector((FX0, 0, FZ1 + 0.14)) - PIV), parent=furn)
    w = Part("FeTiltSpin_t3_Wheel")
    handwheel(w, R(90, "X"), r=0.10, mat="paint_red")
    w.put(bm_cyl(0.012, 0.03, 12, M=T(0.10, -0.02, 0) @ AX("Y")), "wood")
    w.build(origin=(PIV.x, -0.463, 1.12), parent=base)                   # inside the cell: handle tip at y -0.498
    gb = Part("feM_Foundry_Gearbox")
    gb.put(bm_box(0.16, 0.06, 0.14, M=T(PIV.x, -0.415, 1.14)), "iron")
    gb.put(bm_cyl(0.03, 0.04, 16, M=T(PIV.x, -0.45, 1.12) @ AX("Y")), "iron")
    for sx in (-1, 1):
        for sz in (-1, 1):
            hex_nut(gb, "bolt", T(PIV.x + sx * 0.065, -0.445, 1.14 + sz * 0.055) @ AX("-Y"), af=0.012, h=0.007, washer=False)
    gb.build(parent=base)

    pool_obj("FeFlow_T_Still", -0.02, 0, 0.27, 0.17, base, floor=TZ - 0.002)
    for s in (-1, 1):
        strip_obj("FeFlow_M%s" % ("L" if s < 0 else "R"), (s * 0.13 - 0.02, 0), (s * 0.37, 0), base)
        pool_obj("FeFlow_J%s_Still" % ("L" if s < 0 else "R"), s * 0.5, 0, 0.27, 0.27, base)
    for n, (a, b) in enumerate(OUTS):
        F_, L_ = along(a, b)
        op = Part("FeOut_%d" % n)                     # gate up, metal running out
        op.put(bm_box(0.24, 0.17, 0.016, M=T(0, LV["zr"] + 0.08, 0.05)), "steeldark", F_)
        op.put(bm_box(0.20, 0.12, 0.012, M=T(0, LV["zr"] + 0.07, 0.04)), "castable_hot", F_)
        op.put(bm_cyl(0.008, 0.18, 8, M=T(0, LV["zr"] + 0.25, 0.05) @ R(-90, "X")), "steel", F_)
        o_ = op.build(parent=base)
        strip_obj("FeFlow_O%d" % n, a, b, o_)
        sh = Part("FeShut_%d" % n)                    # gate down in the channel
        sh.put(bm_box(0.24, 0.17, 0.016, M=T(0, LV["zr"] - 0.04, 0.05)), "steeldark", F_)
        sh.put(bm_box(0.20, 0.10, 0.012, M=T(0, LV["zr"] - 0.07, 0.04)), "castable_hot", F_)
        sh.put(bm_cyl(0.008, 0.20, 8, M=T(0, LV["zr"] + 0.14, 0.05) @ R(-90, "X")), "steel", F_)
        sh.build(parent=base)
    land = ballistic(PIV + Vector((-0.004, 0, -0.008)), (-1, 0), 0.12, METAL)
    fall_obj("FeFlow_Pour_Fall", land, 0.026, 0.016, base)
    hit = land[-1]
    empty("FeFx_Splash_1", (hit.x, 0, METAL + 0.02), parent=base)
    empty("FeFx_Sparks_1", (hit.x, 0, METAL + 0.04), parent=base)
    empty("FeFx_Smoke_1", ((tx0 + tx1) / 2, 0, 1.99), parent=base)
    return base


# =============================================================================================== Condenser
AZ0, AZ1, AY = 0.65, 1.86, 0.43              # A-frame: foot height, apex (steam header axis), foot half spread
DY, DZ, DR = 0.18, 0.32, 0.15                # receiver drum axis (along X) and radius


def bundle(P, s):
    """One inclined finned-tube bundle (s = -1 front, +1 back): side rails, tubes and plate fins."""
    foot, top = Vector((0, s * AY, AZ0)), Vector((0, s * 0.06, AZ1 - 0.06))
    u = (top - foot).normalized()
    n = Vector((0, 0, 1)).cross(Vector((1, 0, 0))) if False else u.cross(Vector((1, 0, 0))).normalized()
    if n.dot(Vector((0, s, 0))) < 0:
        n.negate()                            # n points out of the A
    L = (top - foot).length
    for x in (-0.935, 0.935):                 # side rails (channels)
        P.put(bm_box(0.03, 0.11, L + 0.04, M=frame(foot + Vector((x, 0, 0)) + u * (L / 2), (1, 0, 0), n, u)), "paint_green2")
    for k in range(11):                       # tubes
        x = -0.85 + 0.17 * k
        seg(P, foot + Vector((x, 0, 0)), top + Vector((x, 0, 0)), 0.013, "copper", 10)
    nf = 40 if hi() else 34
    for k in range(nf):                       # fins, square to the tubes
        c = foot + u * (0.07 + (L - 0.14) * k / (nf - 1))
        P.put(bm_box(1.84, 0.003, 0.085, M=frame(c, (1, 0, 0), u, n)), "fin")
    for e in (foot + u * 0.035, top - u * 0.035):           # tube sheets at both ends
        P.put(bm_box(1.86, 0.012, 0.10, M=frame(e, (1, 0, 0), u, n)), "paint_green2")


def build_condenser():
    """Air-cooled condenser (2 x 2 x 1): A-frame of two finned-tube bundles under a ridge steam header, two axial
    fans blowing up into the A, condensate headers draining (one through a sight-flow glass) into a receiver drum with
    a gauge glass; a vertical condensate pump lifts the water to the outlet."""
    materials()
    P = Part("feCondenser_Base")
    skid(P, -0.97, 0.97, -0.47, 0.47, h=0.10, cross=(-0.25, DY - 0.12, DY + 0.12), mat="frame", bolts=hi())
    for x, y in ((-0.93, -0.43), (0.93, -0.43), (-0.93, 0.43), (0.93, 0.43)):
        angle_post(P, x, y, 1 if x < 0 else -1, 1 if y < 0 else -1, 0.10, 0.56, w=0.05, t=0.007, mat="paint_green2")
        P.put(bm_box(0.10, 0.10, 0.012, M=T(x + (0.02 if x < 0 else -0.02), y + (0.02 if y < 0 else -0.02), 0.106)), "paint_green2")
    for y in (-0.445, 0.445):
        P.put(bm_box(1.94, 0.05, 0.04, M=T(0, y, 0.58)), "paint_green2")
    for x in (-0.95, 0.0, 0.95):
        P.put(bm_box(0.05, 0.84, 0.04, M=T(x, 0, 0.58)), "paint_green2")
    # fan deck: tread plate with two fan openings, shrouds with stiffening rings
    for fx in (-0.47, 0.47):
        ring = []
        n = 32
        for k in range(n):
            a = 2 * pi * k / n
            d = Vector((cos(a), sin(a)))
            sq = d / max(abs(d.x) / 0.465, abs(d.y) / 0.42)
            ring.append((Vector((fx + 0.37 * d.x, 0.37 * d.y)), Vector((fx + sq.x, sq.y))))
        for k in range(n):
            (c0, s0), (c1, s1) = ring[k], ring[(k + 1) % n]
            P.put(loft([(c0.x, c0.y, 0.60), (s0.x, s0.y, 0.60), (s1.x, s1.y, 0.60), (c1.x, c1.y, 0.60)],
                       [(c0.x, c0.y, 0.592), (s0.x, s0.y, 0.592), (s1.x, s1.y, 0.592), (c1.x, c1.y, 0.592)]), "tread")
        P.put(bm_lathe([(0.37, 0.60), (0.378, 0.60), (0.378, 0.73), (0.40, 0.74), (0.40, 0.75), (0.37, 0.75)], 48,
                       M=T(fx, 0, 0)), "paint_green2")
        for k in range(2):                    # motor bridge across the shroud
            P.put(bm_box(0.76, 0.04, 0.025, M=T(fx, (k - 0.5) * 0.12, 0.765)), "paint_green2")
        P.put(bm_box(0.18, 0.18, 0.012, M=T(fx, 0, 0.784)), "paint_green2")
        motor_v(P, fx, 0, 0.79, 0.98, 0.075)
    # A-frame: bundles, headers, end walls
    for s in (-1, 1):
        bundle(P, s)
        P.put(bm_cyl(0.05, 1.90, 20, M=T(0, s * AY, AZ0) @ AX("X")), "paint_green2")             # condensate header
        for x in (-0.95, 0.95):
            P.put(bm_lathe([(0, -0.012), (0.05, -0.012), (0.05, 0.0), (0.03, 0.014), (0, 0.016)], 20,
                           M=T(x, s * AY, AZ0) @ AX("X" if x > 0 else "-X")), "paint_green2")
    P.put(bm_cyl(0.075, 1.90, 24, M=T(0, 0, AZ1) @ AX("X")), "paint_green2")                    # steam header
    for x in (-0.95, 0.95):
        flange(P, (x + (0.03 if x > 0 else -0.03), 0, AZ1), (1 if x > 0 else -1, 0, 0), 0.075, 0.10, 0.016, 8)
        P.put(bm_cyl(0.10, 0.016, 32, M=T(x + (0.038 if x > 0 else -0.038), 0, AZ1) @ AX("X")), "paint_green2")
    for x in (-0.955, 0.955):
        sx = 1 if x > 0 else -1
        tri = [(-0.47, 0.62), (0.47, 0.62), (0.0, AZ1 - 0.02)]
        P.put(bm_prism([(y, z) for y, z in tri], 0, 0.008, M=T(x - sx * 0.004, 0, 0) @ R(90, "Z") @ R(90, "X") @ T(0, 0, -0.004)),
              "paint_green2")
        flat(P, (x + sx * 0.006, -0.30, 0.66), (x + sx * 0.006, -0.03, 1.60), 0.05, 0.008, (1, 0, 0), "paint_green2")
        flat(P, (x + sx * 0.006, 0.30, 0.66), (x + sx * 0.006, 0.03, 1.60), 0.05, 0.008, (1, 0, 0), "paint_green2")
    # steam inlet: flange at the back of the upper parent cell, riser, into the header
    flange(P, (-0.5, 0.5, 1.5), (0, 1, 0), 0.06, 0.10, 0.016, 8)
    tube(P, [(-0.5, 0.47, 1.5), (-0.5, 0.30, 1.5), (-0.5, 0.30, AZ1), (-0.5, 0.06, AZ1)], 0.06, mat="paint_green2")
    P.put(bm_lathe([(0.08, -0.03), (0.088, -0.02), (0.088, 0.02), (0.08, 0.03)], 24, M=T(-0.5, 0.07, AZ1) @ AX("Y")),
          "paint_green2")
    P.put(bm_box(0.05, 0.05, 0.86, M=T(-0.5, 0.40, 0.60 + 0.43)), "paint_green2")                 # riser support
    P.put(bm_box(0.04, 0.08, 0.06, M=T(-0.5, 0.35, 1.30)), "paint_green2")
    P.put(bm_lathe([(0.06, -0.03), (0.068, -0.03), (0.068, 0.03), (0.06, 0.03)], 24, M=T(-0.5, 0.30, 1.30)), "steeldark")
    globe_valve(P, (0.80, 0.0, AZ1 + 0.075), (0, 0, 1), (0, -1, 0), 0.016, wheel=0.035)               # vent valve
    # receiver drum on saddles, gauge glass, nameplate
    P.put(bm_lathe([(0.0, -0.70), (DR * 0.55, -0.695), (DR * 0.9, -0.66), (DR, -0.62), (DR, 0.62), (DR * 0.9, 0.66),
                    (DR * 0.55, 0.695), (0.0, 0.70)], 32, M=T(0, DY, DZ) @ AX("X")), "paint_green2")
    for x in (-0.40, 0.40):
        P.put(bm_box(0.10, 0.30, DZ - 0.10, M=T(x, DY, (DZ + 0.10) / 2 - 0.03)), "iron")
        P.put(bm_lathe([(DR, -0.03), (DR + 0.01, -0.03), (DR + 0.01, 0.03), (DR, 0.03)], 32, M=T(x, DY, DZ) @ AX("X")), "iron")
    GX, GY, G0, G1 = 0.30, -0.035, 0.205, 0.435
    for z in (G0, G1):
        P.put(bm_box(0.05, 0.05, 0.05, M=T(GX, GY, z)), "bronze")
        seg(P, (GX, GY + 0.02, z), (GX, DY - math.sqrt(DR * DR - (z - DZ) ** 2) + 0.01, z), 0.011, "bronze", 12)
        handwheel(P, T(GX + 0.04, GY, z) @ AX("X"), r=0.018, mat="paint_red")
    P.put(bm_cyl(0.013, G1 - G0 - 0.05, 16, M=T(GX, GY, (G0 + G1) / 2)), "glass")
    for k in range(3):
        a = 2 * pi * k / 3 + pi / 2
        P.put(bm_cyl(0.003, G1 - G0 - 0.05, 6, M=T(GX + 0.022 * cos(a), GY + 0.022 * sin(a), (G0 + G1) / 2)), "steel")
    nameplate(P, T(-0.10, DY - DR - 0.002, DZ + 0.02) @ R(180, "Z") @ R(-18, "X"), w=0.14, h=0.07)
    # condensate drains: back header straight into the drum, front one through a sight-flow glass
    tube(P, [(0.55, AY, AZ0 - 0.05), (0.55, AY, 0.52), (0.55, DY, 0.52), (0.55, DY, DZ + DR - 0.01)], 0.022)
    tube(P, [(0.55, -AY, AZ0 - 0.05), (0.55, -AY, 0.30), (0.55, DY - DR + 0.02, 0.30)], 0.022)
    SFZ = 0.43
    for z in (SFZ - 0.06, SFZ + 0.06):
        P.put(bm_lathe([(0.0, -0.01), (0.045, -0.01), (0.045, 0.01), (0.0, 0.01)], 20, M=T(0.55, -AY, z)), "bronze")
    P.put(bm_cyl(0.035, 0.11, 20, M=T(0.55, -AY, SFZ)), "glass")
    for k in range(4):
        a = pi / 4 + k * pi / 2
        P.put(bm_cyl(0.005, 0.13, 6, M=T(0.55 + 0.04 * cos(a), -AY + 0.04 * sin(a), SFZ)), "bronze")
    # condensate pump (vertical inline) and the outlet: flange at the front of the lower parent cell
    PX, PY, PZ = -0.5, -0.25, 0.23
    P.put(bm_lathe([(0, 0.14), (0.06, 0.14), (0.075, 0.16), (0.075, 0.27), (0.05, 0.30), (0.05, 0.32), (0, 0.32)], 32,
                   M=T(PX, PY, 0)), "paint_red")
    for s in (-1, 1):
        P.put(bm_cyl(0.03, 0.085, 20, M=T(PX, PY + s * 0.0475, PZ) @ AX("Y")), "paint_red")
        P.put(bm_lathe([(0.03, -0.008), (0.055, -0.008), (0.055, 0.008), (0.03, 0.008)], 20,
                       M=T(PX, PY + s * 0.085, PZ) @ AX("Y")), "paint_red")
    for s in (-1, 1):                         # lantern (open: the coupling turns inside)
        P.put(bm_box(0.02, 0.03, 0.08, M=T(PX + s * 0.045, PY, 0.36)), "paint_red")
    P.put(bm_cyl(0.06, 0.014, 24, M=T(PX, PY, 0.407)), "paint_red")
    motor_v(P, PX, PY, 0.414, 0.53, 0.06, paint="paint_red")
    P.put(bm_box(0.24, 0.20, 0.012, M=T(PX, PY, 0.14)), "frame")
    P.put(bm_box(0.18, 0.16, 0.034, M=T(PX, PY, 0.117)), "frame")
    tube(P, [(PX, DY - DR + 0.02, PZ + 0.0), (PX, PY + 0.085, PZ)], 0.026)
    tube(P, [(PX, PY - 0.085, PZ), (PX, -0.40, PZ), (PX, -0.40, 0.50), (PX, -0.47, 0.50)], 0.026)
    check_valve(P, (PX, -0.40, 0.33), (0, 0, 1), 0.026)
    flange(P, (-0.5, -0.5, 0.5), (0, -1, 0), 0.026, 0.07, 0.014, 4)
    # power: terminal box with cable glands on the front right post, conduits
    W.terminal_box(P, 0.86, -0.47, 0.30, 0.12, 0.05, 0.14, "paint_grey2")
    W.cable(P, [(0.86, -0.445, 0.44), (0.86, -0.445, 0.56), (0.62, -0.10, 0.80), (0.47 + 0.0, -0.08, 0.86)])
    W.cable(P, [(0.80, -0.445, 0.44), (0.80, -0.40, 0.50), (-0.40, -0.40, 0.50), (-0.47, -0.08, 0.86)], r=0.009)
    W.cable(P, [(0.82, -0.445, 0.30), (0.40, -0.44, 0.22), (PX + 0.06, PY - 0.06, 0.48)], r=0.008)
    W.dial_gauge(P, T(-0.975, -0.14, 1.25) @ look((-1, 0, 0)) @ R(-90, "Z"), r=0.055)
    tube(P, [(-0.975 + 0.02, -0.14, 1.31), (-0.955, -0.14, 1.70), (-0.955, -0.06, AZ1 - 0.04)], 0.006, mat="bronze",
         weld=False)
    base = P.build()
    if not hi():
        cull_hidden(base)
    gm = T(-0.975, -0.14, 1.25) @ look((-1, 0, 0)) @ R(-90, "Z")
    needle("FeNeedle_Steam", gm @ T(0, 0, 0.0085), base, r=0.055, red=True)
    for k, fx in enumerate((-0.47, 0.47), 1):
        fan = Part("FeFan_%d" % k)
        blade_fan(fan, 0.36, 0.07, blades=6, chord=0.11)
        fan.put(bm_cyl(0.018, 0.14, 12, M=T(0, 0, 0.10)), "steel")
        to_local(fan, (0, 0, 0), (90, 0, 0))
        fan.build(origin=(fx, 0, 0.66), rot=(90, 0, 0), parent=base)
    cp = Part("FeFan_x4_PumpCoupling")
    cp.put(bm_cyl(0.028, 0.03, 16, M=T(0, 0, -0.018)), "steel")
    cp.put(bm_cyl(0.028, 0.03, 16, M=T(0, 0, 0.018)), "steel")
    cp.put(bm_lathe([(0.028, -0.004), (0.032, -0.004), (0.032, 0.004), (0.028, 0.004)], 16), "rubber")
    for k in range(3):
        a = 2 * pi * k / 3
        cp.put(bm_box(0.012, 0.012, 0.012, M=T(0.022 * cos(a), 0.022 * sin(a), 0.0)), "rubber")
    cp.put(bm_cyl(0.012, 0.10, 10), "steel")
    to_local(cp, (0, 0, 0), (90, 0, 0))
    cp.build(origin=(PX, PY, 0.36), rot=(90, 0, 0), parent=base)
    liq = Part("FeLevelLiquid")
    liq.put(bm_box(0.017, 0.017, G1 - G0 - 0.07, M=T(0, 0, (G1 - G0 - 0.07) / 2)), "fx_liquid")
    liq.build(origin=(GX, GY, G0 + 0.035), parent=base, bevel=0.0)
    empty("WireOffset", (0.86, -0.47, 0.37), parent=base)
    empty("FeFx_Steam_1", (0.0, -0.30, 1.35), parent=base)
    empty("FeFx_Steam_2", (0.0, 0.30, 1.35), parent=base)
    empty("FeFx_Drip_1", (0.55, -AY, SFZ + 0.04), parent=base)
    return base


BUILDERS = {"feMetalChute": build_metal_chute, "feCaster": build_caster, "feM_Foundry": build_foundry,
            "feCondenser": build_condenser}
for _k, _f in BUILDERS.items():
    W.BUILDERS[_k] = _f
    B.BUILDERS[_k] = _f


def main():
    import json
    blocks = [a for a in B.ARGV if a in BUILDERS] or list(BUILDERS)
    for blk in blocks:
        sc = B.reset_scene()
        root = BUILDERS[blk]()
        out = os.path.join(B.REPO, "Art", blk, "hd2")
        os.makedirs(out, exist_ok=True)
        total, parts = B.report(root)
        print("[feMW] %s: %d triangles (high mesh)" % (blk, total), flush=True)
        with open(os.path.join(out, "relatorio_hd2.json"), "w", encoding="utf-8") as f:
            json.dump({"block": blk, "triangles": total, "parts": parts, "builder": "Art/feHD2/build_metalworks.py"},
                      f, indent=1)
        if B.RENDER:
            B.setup_render(sc)
            B.shoot(sc, os.path.join(out, "preview_front.png"), (-1.25, -1.9, 1.05), [root])
            B.shoot(sc, os.path.join(out, "preview_back.png"), (1.35, 1.7, 0.9), [root])
        for ob in list(bpy.data.objects):
            if ob.name.startswith("feHD2_"):
                bpy.data.objects.remove(ob)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, blk + "_hd2.blend"), compress=True)


if __name__ == "__main__":
    main()
