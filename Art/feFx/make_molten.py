"""Molten metal textures of the FeMolten material, made from the public scan Lava004 (ambientCG, CC0 1.0).

    python Art/feHD2/fetch_textures.py
    blender -b --factory-startup --python Art/feFx/make_molten.py

Writes Art/feFx/molten_heat.png (glow mask, linear), molten_crust.png (surface colour) and molten_Normal.png
(OpenGL tangent space), 2048 px, tileable. The scan's streaks run along its u axis; the maps are transposed so they run
along v, the direction the metal flows in every FeFlow_* part (FxVisual scrolls v). The glow is the scan's emission,
lifted so that running metal is bright with dark threads of slag; the crust is the scan's colour, nearly grey.
"""
import glob
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "_textures", "Lava004")
RES = 2048


def load(kind):
    f = glob.glob(os.path.join(SRC, "*_%s.jpg" % kind))
    if not f:
        raise FileNotFoundError("Lava004 %s: run Art/feHD2/fetch_textures.py" % kind)
    img = bpy.data.images.load(f[0])
    img.colorspace_settings.name = "Non-Color"
    img.scale(RES, RES)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(RES, RES, 4)
    return np.transpose(px, (1, 0, 2)).copy()          # streaks along v


def save(px, name):
    img = bpy.data.images.new(name, RES, RES, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.clip(px, 0, 1).astype(np.float32).ravel())
    img.filepath_raw = os.path.join(HERE, name + ".png")
    img.file_format = "PNG"
    img.save()
    print("[molten]", name, flush=True)


lum = lambda p: p[..., 0] * 0.2126 + p[..., 1] * 0.7152 + p[..., 2] * 0.0722  # noqa: E731

em = lum(load("Emission"))
heat = np.clip((em - 0.08) / 0.55, 0, 1) ** 0.75
out = np.ones((RES, RES, 4), np.float32)
out[..., 0] = out[..., 1] = out[..., 2] = heat
save(out, "molten_heat")

col = load("Color")
g = lum(col)[..., None]
crust = (0.35 + 0.65 * g) * 0.85 + col[..., :3] * 0.15 * 0.6          # nearly grey, a trace of the scan's warmth
out[..., :3] = crust / max(1e-6, crust.max()) * 0.92
save(out, "molten_crust")

n = load("NormalGL")
out[..., 0], out[..., 1], out[..., 2] = n[..., 1], n[..., 0], n[..., 2]      # transposed: x and y swap
save(out, "molten_Normal")
