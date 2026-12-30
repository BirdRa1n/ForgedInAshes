"""Approval photos of the metal works (Foundry, Metal Chute, Casting Table, Condenser): workshop HDRI (Poly Haven, CC0)
plus key / rim / fill lights on scanned concrete, like photo_steam_engine.py.

    blender -b --factory-startup --python Art/feHD2/photo_metalworks.py -- <block> <out_dir> [--high] [--samples N]
        [--views a,b] [--idle]
By default it shows the GAME model (Art/<block>/hd/<block>_HD.blend, baked atlas) in its working pose: the furnace
tilted and pouring, gates and arms set, the molten metal running. --idle shows it at rest; --high builds the source.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_feHD2 as B  # noqa: E402
import build_steam_engine as E  # noqa: E402
import build_metalworks as MW  # noqa: E402

A = B.ARGV
BLK = A[0]
OUT = os.path.abspath(A[1])
HIGH = "--high" in A
IDLE = "--idle" in A
N = int(A[A.index("--samples") + 1]) if "--samples" in A else 160
VIEWS = {            # direction from the target, target, lens, distance
    "feM_Foundry": {"frente": ((-1.1, -1.9, 0.75), (0.0, 0.0, 1.0), 45, 5.4),
                    "lado": ((1.9, -1.2, 0.6), (0.0, 0.0, 1.0), 45, 5.4),
                    "tras": ((-1.2, 1.9, 0.7), (0.0, 0.0, 1.0), 45, 5.4),
                    "bica": ((-0.9, -1.6, 0.55), (-0.08, 0.0, 0.85), 50, 2.3),
                    "calhas": ((-1.0, -1.1, 1.3), (-0.3, 0.0, 0.45), 45, 2.4),
                    "jogo": ((0.25, -1.0, 1.25), (0.0, 0.0, 0.7), 40, 4.2)},
    "feMetalChute": {"frente": ((-1.2, -1.8, 0.95), (0.0, 0.0, 0.45), 50, 2.6),
                     "cima": ((-0.6, -1.0, 1.6), (0.0, 0.0, 0.45), 50, 1.9)},
    "feCaster": {"frente": ((-1.2, -1.8, 0.95), (0.0, 0.0, 0.35), 50, 2.6),
                 "molde": ((-0.7, -1.1, 0.9), (-0.16, 0.05, 0.33), 50, 1.25),
                 "tras": ((1.1, 1.6, 0.9), (0.0, 0.0, 0.35), 50, 2.6)},
    "feCondenser": {"frente": ((-1.1, -1.9, 0.75), (0.0, 0.0, 1.0), 45, 5.4),
                    "lado": ((1.9, -1.2, 0.6), (0.0, 0.0, 1.0), 45, 5.4),
                    "tras": ((-1.2, 1.9, 0.7), (0.0, 0.0, 1.0), 45, 5.4),
                    "bomba": ((-0.6, -1.6, 0.45), (-0.3, -0.2, 0.40), 50, 2.0)},
}[BLK]
want = A[A.index("--views") + 1].split(",") if "--views" in A else list(VIEWS)

if HIGH:
    B.SEG, B.BEVEL = 1.0, True
    sc = B.reset_scene()
    root = MW.BUILDERS[BLK]()
else:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B.REPO, "Art", BLK, "hd", BLK + "_HD.blend"))
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(o)
B.COL = sc.collection
obs = bpy.data.objects


def show(o, on):
    for x in [o] + list(o.children_recursive):
        x.hide_render = not on
        x.hide_viewport = not on


def turn(o, deg):
    """FxVisual turns FeTilt / FeTiltSpin about the local Unity +Z = Blender local -Y."""
    o.matrix_basis = o.matrix_basis @ Matrix.Rotation(-math.radians(deg), 4, "Y")


flows = [o for o in obs if o.name.startswith("FeFlow")]
for o in flows:
    show(o, not IDLE)
for o in obs:
    if IDLE:
        continue
    for tok in o.name.split("_"):
        if o.name.startswith("FeTiltSpin") and tok[:1] == "t":
            turn(o, 360.0 * float(tok[1:]))
        elif o.name.startswith("FeTilt_") and tok[:1] == "a" and tok[1:].lstrip("-").replace(".", "").isdigit():
            turn(o, float(tok[1:]))
if BLK == "feM_Foundry":                        # chutes on the left and right sides: those gates up
    for n in range(6):
        show(obs["FeOut_%d" % n], n in (0, 3) and not IDLE)
        show(obs["FeShut_%d" % n], not (n in (0, 3) and not IDLE))
if BLK == "feMetalChute":                        # a run from the right (PX) bending to the front (PZ), one from above
    for n in ("PX", "NX", "PY", "NY", "PZ", "NZ"):
        on = n in ("PX", "PZ", "PY")
        show(obs["FeArm_" + n], on)
        if "FeDam_" + n in obs:
            show(obs["FeDam_" + n], not on)
if BLK == "feCaster" and "FeCastMetal" in obs:
    obs["FeCastMetal"].scale.z = 0.6 if not IDLE else 0.0

sc.render.engine = "CYCLES"
sc.cycles.samples = N
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 1100
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.35
pr = bpy.context.preferences.addons["cycles"].preferences
for dev in ("METAL", "OPTIX", "CUDA"):
    try:
        pr.compute_device_type = dev
        pr.get_devices()
        for d in pr.devices:
            d.use = d.type == dev
        sc.cycles.device = "GPU"
        break
    except Exception:  # noqa: BLE001
        continue

w = bpy.data.worlds.new("photo")
sc.world = w
w.use_nodes = True
nt = w.node_tree
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(E.TEX, "machine_shop_02_4k.exr"))
mp = nt.nodes.new("ShaderNodeMapping")
mp.inputs["Rotation"].default_value[2] = math.radians(60)
tc = nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(tc.outputs["Generated"], mp.inputs[0])
nt.links.new(mp.outputs[0], env.inputs[0])
bg = nt.nodes["Background"]
nt.links.new(env.outputs[0], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.75
for name, loc, aim, energy, size, col in (
        ("key", (-2.6, -3.6, 3.8), (0, -0.3, 0.8), 330, 1.6, (1.0, 0.90, 0.76)),
        ("rim", (2.6, 3.2, 3.4), (0, 0, 1.0), 300, 1.4, (0.80, 0.90, 1.0)),
        ("fill", (3.6, -2.6, 1.8), (0.2, -0.4, 0.7), 110, 2.4, (0.92, 0.95, 1.0)),
        ("back", (-3.4, 2.8, 2.6), (0, 0.4, 0.8), 190, 2.0, (1.0, 0.92, 0.80))):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = energy, size, col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
if not IDLE:                                     # the glow of the molten metal on its surroundings
    bpy.context.view_layer.update()
    for o in flows:
        if not o.hide_render:
            ld = bpy.data.lights.new("glow_" + o.name, "POINT")
            ld.energy, ld.color, ld.shadow_soft_size = 6.0, (1.0, 0.42, 0.12), 0.06
            lo = bpy.data.objects.new("glow_" + o.name, ld)
            sc.collection.objects.link(lo)
            lo.location = o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8) + Vector((0, 0, 0.05))

# molten metal as the game shows it (FeMolten: Art/feFx maps from the Lava004 scan, colour by heat): hot iron
mol = bpy.data.materials.get("feHD_Molten")
if mol is not None:
    nt = mol.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    fx = os.path.join(B.REPO, "Art", "feFx")

    def tex(name, cs):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(fx, name), check_existing=True)
        n.image.colorspace_settings.name = cs
        return n
    heat, crust, nrm = tex("molten_heat.png", "Non-Color"), tex("molten_crust.png", "sRGB"), tex("molten_Normal.png", "Non-Color")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.6, 0.07, 0.0, 1)
    ramp.color_ramp.elements[1].color = (1.0, 0.42, 0.07, 1)
    nt.links.new(heat.outputs["Color"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bsdf.inputs["Emission Color"])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "MULTIPLY_ADD"
    nt.links.new(heat.outputs["Color"], pw.inputs[0])
    pw.inputs[1].default_value, pw.inputs[2].default_value = 4.0, 0.5
    nt.links.new(pw.outputs[0], bsdf.inputs["Emission Strength"])
    dk = nt.nodes.new("ShaderNodeMix")
    dk.data_type = "RGBA"
    dk.blend_type = "MULTIPLY"
    dk.inputs[0].default_value = 1.0
    nt.links.new(crust.outputs["Color"], dk.inputs[6])
    dk.inputs[7].default_value = (0.25, 0.22, 0.2, 1)
    nt.links.new(dk.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.6
    nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])

if not HIGH:
    B.MATS.clear()
floor = E.mat_scan("photo_floor", "cracked_concrete_02", 2.2, val=0.55, wear=0.0, rust=0.0, dust=0.0, metal=0.0, bump=0.6)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.002))
bpy.context.object.data.materials.append(floor)

os.makedirs(OUT, exist_ok=True)
for v in want:
    d, tgt, lens, dist = VIEWS[v]
    cd = bpy.data.cameras.new(v)
    cd.lens = lens
    cam = bpy.data.objects.new(v, cd)
    sc.collection.objects.link(cam)
    cam.location = Vector(tgt) + Vector(d).normalized() * dist
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.dof.use_dof = True
    cd.dof.focus_distance = dist
    cd.dof.aperture_fstop = 8.0 if dist > 3 else 11.0
    sc.camera = cam
    sc.render.filepath = os.path.join(OUT, "%s_%s%s.png" % (BLK, v, "_parado" if IDLE else ""))
    bpy.ops.render.render(write_still=True)
    print("[photo]", v, flush=True)
