"""Approval photos of the Steam Engine: workshop HDRI (Poly Haven, CC0) plus key / rim / fill lights on scanned concrete.

    blender -b --factory-startup --python Art/feHD2/photo_steam_engine.py -- <out_dir> [--high] [--samples N] [--views a,b]
By default it shows the GAME model (Art/feSteamEngine/hd/feSteamEngine_HD.blend, baked atlas); --high shows the source.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_feHD2 as B  # noqa: E402
import build_steam_engine as E  # noqa: E402

A = B.ARGV
OUT = os.path.abspath(A[0])
HIGH = "--high" in A
N = int(A[A.index("--samples") + 1]) if "--samples" in A else 192
VIEWS = {            # direction from the target, target, lens, distance
    "frente": ((-1.15, -1.9, 0.80), (0, -0.10, 0.80), 50, 7.0),
    "frente_dir": ((1.45, -1.75, 0.75), (0, -0.10, 0.80), 50, 7.0),
    "tras": ((-1.3, 1.8, 0.75), (0, 0.05, 0.80), 50, 7.0),
    "motor": ((-0.85, -1.5, 0.42), (-0.02, -0.75, 0.86), 50, 2.75),
    "fornalha": ((-0.55, -1.6, 0.62), (-0.56, 0.15, 0.98), 50, 2.45),
    "tubos": ((0.75, -1.1, 0.95), (0.18, 0.1, 1.62), 50, 2.5),
    "porta": ((1.7, 0.75, 0.45), (1.2, 0.1, 0.62), 50, 2.7),
    "bielas": ((-1.5, -0.35, 0.22), (0.0, -0.68, 0.80), 45, 1.55),
}
want = A[A.index("--views") + 1].split(",") if "--views" in A else list(VIEWS)

if HIGH:
    B.SEG, B.BEVEL = 1.0, True
    sc = B.reset_scene()
    root = E.build_steam_engine()
else:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B.REPO, "Art", "feSteamEngine", "hd", "feSteamEngine_HD.blend"))
    sc = bpy.context.scene
    root = bpy.data.objects["feSteamEngine_Base"]
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(o)
B.COL = sc.collection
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
fire = bpy.data.lights.new("fire", "POINT")
fire.energy, fire.color, fire.shadow_soft_size = 5, (1.0, 0.36, 0.09), 0.05
fo = bpy.data.objects.new("fire", fire)
sc.collection.objects.link(fo)
fo.location = (-0.63, E.FY0 + 0.10, 0.58)

if "paint_green2" not in B.MATS or not HIGH:
    B.MATS.clear()
B.MATS["photo_floor"] = E.mat_scan("photo_floor", "cracked_concrete_02", 2.2, val=0.55, wear=0.0, rust=0.0, dust=0.0, metal=0.0,
                                   bump=0.6)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.002))
bpy.context.object.data.materials.append(B.MATS["photo_floor"])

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
    cd.dof.focus_distance = dist - (0.9 if dist > 4 else 0.1)
    cd.dof.aperture_fstop = 5.6 if dist > 4 else 9.0
    sc.camera = cam
    sc.render.filepath = os.path.join(OUT, "motor_vapor_%s.png" % v)
    bpy.ops.render.render(write_still=True)
    print("[photo]", v, flush=True)
