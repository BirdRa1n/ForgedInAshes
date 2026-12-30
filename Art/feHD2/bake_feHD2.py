"""Bakes the feHD2 proposal into the game models: Art/<block>/hd/<block>_HD.blend + _HD.fbx + PBR atlas.

For every block, build_feHD2.py is run twice in the same scene:
- high: full segments, bevel modifiers, procedural materials (what the previews show);
- game: half the segments on round parts, fewer points on the gear flanks, no bevels (5-30k triangles).
The game meshes get one shared UV atlas and every map is baked from the high mesh onto them (selected to active):
Albedo (diffuse colour), Roughness, Metal (metallic routed through an emission shader) and a tangent-space Normal
(the bevels and the material bumps). Ambient occlusion inside the materials is switched to "only local", so a part
never bakes the shadow of another part that moves relative to it (shafts turn inside bearings).

Outputs, as tools/fe.ps1 and Art/UnityProject/Assets/Editor/FeBuild.cs expect them:
    <block>_HD.blend, <block>_HD.fbx (one material "<block>_HD"),
    <block>_Albedo.png, <block>_Normal.png, <block>_MetallicSmoothness.png (R = metallic, A = smoothness),
    <block>_Metal.png, <block>_Roughness.png, preview_depois.png, relatorio.json

    blender -b --factory-startup --python Art/feHD2/bake_feHD2.py -- [block ...] [--samples N] [--res N] [--export-only]
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_feHD2 as B  # noqa: E402
import energy_common as C  # noqa: E402
import build_power  # noqa: E402,F401  (second batch: registers its builders and materials into B)
import build_steam_engine  # noqa: E402,F401  (feSteamEngine, third look: scanned CC0 materials)
import build_energy  # noqa: E402  ("Energia e torque" batch, on the same scans)
import build_plant  # noqa: E402
import build_belts  # noqa: E402  ("Esteiras e itens" batch)
import build_logistics  # noqa: E402
import build_shops  # noqa: E402
import build_shops2  # noqa: E402
import build_metalworks  # noqa: E402  (Foundry, Metal Chute, Casting Table, Condenser; keep it last: its Condenser
#                                        is the one in the game, build_plant.py has another that was never baked)

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(ARGV[ARGV.index("--samples") + 1]) if "--samples" in ARGV else 48
RES_ARG = int(ARGV[ARGV.index("--res") + 1]) if "--res" in ARGV else 0
RES = {"feShaft": 2048, "fePipe": 2048, "fePipeHP": 2048, "feMetalChute": 2048, "feCaster": 2048}   # else 4096
GAME_SEG = 0.5
METALWORKS = ("feM_Foundry", "feMetalChute", "feCaster", "feCondenser")
ENERGY = {b: "build_energy.py" for b in build_energy.BUILDERS}
ENERGY.update({b: "build_plant.py" for b in build_plant.BUILDERS})
ENERGY.update({b: "build_belts.py" for b in build_belts.BUILDERS})
ENERGY.update({b: "build_logistics.py" for b in build_logistics.BUILDERS})
ENERGY.update({b: "build_shops.py" for b in build_shops.BUILDERS})
ENERGY.update({b: "build_shops2.py" for b in build_shops2.BUILDERS})
ENERGY.update({b: "build_metalworks.py" for b in METALWORKS})
B.BUILDERS.update(build_belts.BUILDERS)
B.BUILDERS.update(build_logistics.BUILDERS)
B.BUILDERS.update(build_shops.BUILDERS)
B.BUILDERS.update(build_shops2.BUILDERS)
NAMES = [a for i, a in enumerate(ARGV) if not a.startswith("--") and (i == 0 or ARGV[i - 1] not in ("--samples", "--res"))]
UNKNOWN = [a for a in NAMES if a not in B.BUILDERS]
if UNKNOWN:                                          # never fall back to "all": that overwrites finished art
    sys.exit("[bake] unknown block(s): " + " ".join(UNKNOWN))
BLOCKS = NAMES or B.ALL
LOOKS = dict(build_belts.LOOKS, **build_logistics.LOOKS)
SOURCE = dict(ENERGY, feSteamEngine="build_steam_engine.py")
TIGHT = {"feSteamEngine"} | set(ENERGY)             # dense UV packing (see unwrap); the others keep the atlas they shipped with
CAGE = dict({"feSteamEngine": 0.012}, **{b: 0.012 for b in ENERGY})        # rivets stand 9 mm proud; everything else 8 mm


def hierarchy(root):
    return [root] + list(root.children_recursive)


def select_only(objs, active):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active


def unwrap(meshes, tight=False):
    """One UV atlas shared by all game meshes (same texel density everywhere). tight: fixed 4 px gap between islands
    (the default margin grows with the number of islands: the steam engine used 7 % of its atlas, now about 50 %)."""
    select_only(meshes, meshes[0])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    band = [o for o in meshes if o.data.uv_layers.get("BandUV")]
    if band:                                             # the band's faces stay out of the atlas (hidden meanwhile)
        bpy.ops.object.mode_set(mode="OBJECT")
        for o in band:
            for p in band_faces(o):
                p.hide = True
                for li in p.loop_indices:
                    o.data.uv_layers["AtlasUV"].data[li].uv = (0.0, 0.0)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.0, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    if tight:
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=0.001, shape_method="CONCAVE")
        bpy.ops.object.mode_set(mode="OBJECT")
        return
    try:
        bpy.ops.uv.pack_islands(rotate=True, margin=0.004, shape_method="CONVEX")
    except TypeError:
        bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")


def band_faces(o):
    return [p for p in o.data.polygons if o.data.materials[p.material_index].name.startswith("feBelt_Band")]


def band_uv(meshes, final):
    """The moving band has its own tileable texture (FeBuild) and UV ("BandUV"), but Unity reads the first UV map only.
    Before the unwrap (final=False) every mesh gets the atlas map first; the band's faces shrink to a point of it, so
    they take no room and no pixels. After the bake their own UV is written into the atlas map and "BandUV" goes."""
    for o in meshes:
        me = o.data
        if final:
            src = me.uv_layers.get("BandUV")
            if src:
                co = [tuple(d.uv) for d in src.data]
                dst = me.uv_layers["AtlasUV"].data
                for p in band_faces(o):
                    for li in p.loop_indices:
                        dst[li].uv = co[li]
                me.uv_layers.remove(me.uv_layers["BandUV"])
            continue
        band = me.uv_layers.get("BandUV")
        keep = [tuple(d.uv) for d in band.data] if band else None
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        atlas = me.uv_layers.new(name="AtlasUV")
        if keep:
            band = me.uv_layers.new(name="BandUV")
            for d, c in zip(band.data, keep):
                d.uv = c
        me.uv_layers["AtlasUV"].active = True
        me.uv_layers["AtlasUV"].active_render = True


def new_image(name, res, fill, non_color, float_buffer=False):
    img = bpy.data.images.new(name, res, res, alpha=False, float_buffer=float_buffer)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    px = np.empty(res * res * 4, dtype=np.float32)
    px.reshape(-1, 4)[:] = fill
    img.pixels.foreach_set(px)
    return img


def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def output(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL")


def set_target(mats, img):
    for m in mats:
        nt = m.node_tree
        n = nt.nodes.get("feBakeTarget") or nt.nodes.new("ShaderNodeTexImage")
        n.name = "feBakeTarget"
        n.image = img
        nt.nodes.active = n


def route(mats, socket, on):
    """<socket of the Principled BSDF> -> Emission -> output (for an EMIT bake), and back. Used for the base colour
    (the DIFFUSE colour pass is multiplied by 1 - metallic) and for metallic (no bake type of its own)."""
    for m in mats:
        nt = m.node_tree
        bsdf, out = principled(m), output(m)
        if on:
            em = nt.nodes.new("ShaderNodeEmission")
            em.name = "feBakeEmit"
            src = bsdf.inputs[socket]
            if src.is_linked:
                nt.links.new(src.links[0].from_socket, em.inputs["Color"])
            else:
                v = src.default_value
                em.inputs["Color"].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1.0)
            nt.links.new(em.outputs[0], out.inputs["Surface"])
        else:
            em = nt.nodes.get("feBakeEmit")
            if em:
                nt.nodes.remove(em)
            nt.links.new(bsdf.outputs[0], out.inputs["Surface"])


def bake_pass(pairs, kind, cage=0.008, margin=12, **kw):
    sc = bpy.context.scene
    t0 = time.time()
    for lo, hi in pairs:
        select_only([lo, hi], lo)
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=cage, max_ray_distance=0.04,
                            margin=margin, margin_type="EXTEND", use_clear=False, target="IMAGE_TEXTURES", **kw)
    print("[bake] %s %.0fs" % (kind, time.time() - t0), flush=True)


def pixels(img):
    a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(-1, 4)


def save_png(img, path):
    """Raw buffer to PNG (no view transform): sRGB bytes for the albedo, data for the other maps."""
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()


def gray_image(name, values, res):
    img = bpy.data.images.new(name, res, res, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    px = np.ones((res * res, 4), dtype=np.float32)
    px[:, 0] = px[:, 1] = px[:, 2] = values
    img.pixels.foreach_set(px.ravel())
    return img


EFFECT = ("feHD_Molten", "feHD_Liquid", "feHD_Gas", "feHD_Glow")
SPECIAL = EFFECT + ("feBelt_Band",)


def effect_only(o):
    """A part made only of effect materials (FeFlow_* molten metal, FeCastMetal, FeLevelLiquid): it keeps the UVs it
    was built with (the molten texture runs along them), gets no atlas space and nothing is baked for it."""
    return bool(o.data.materials) and all(m is not None and m.name.startswith(EFFECT) for m in o.data.materials)


def game_material(blk, hd, mesh_objs):
    """The atlas material FeBuild swaps: '<block>_HD' (also used by the icon and GLB exporters). Faces with an effect
    material (feHD_Molten / Liquid / Gas / Glow: FeBuild swaps them for the effect shaders that FxVisual drives) keep
    it in an extra slot."""
    mat = bpy.data.materials.new(blk + "_HD")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf, out = principled(mat), output(mat)

    def tex(name, non_color):
        n = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(os.path.join(hd, "%s_%s.png" % (blk, name)), check_existing=False)
        img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
        n.image = img
        return n

    alb, ms, nrm = tex("Albedo", False), tex("MetallicSmoothness", True), tex("Normal", True)
    nt.links.new(alb.outputs["Color"], bsdf.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(ms.outputs["Color"], sep.inputs[0])
    nt.links.new(sep.outputs[0], bsdf.inputs["Metallic"])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(ms.outputs["Alpha"], inv.inputs[1])
    nt.links.new(inv.outputs[0], bsdf.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    for o in mesh_objs:
        if effect_only(o):
            continue
        names = [m.name if m else "" for m in o.data.materials]
        keep = {}
        for i, n in enumerate(names):
            if n.startswith(SPECIAL):
                keep[i] = bpy.data.materials[n]
        idx = [p.material_index for p in o.data.polygons]
        o.data.materials.clear()
        o.data.materials.append(mat)
        slot = {}
        for i, m in keep.items():
            if m.name not in [x.name for x in o.data.materials]:
                o.data.materials.append(m)
            slot[i] = [x.name for x in o.data.materials].index(m.name)
        for p, i in zip(o.data.polygons, idx):
            p.material_index = slot.get(i, 0)
    return mat


def export_fbx(path, objs):
    """With bake_space_transform the FBX exporter (Blender 5.3) turns every object two or more levels below the root
    by 90 degrees about X (measured 2026-12-16: a child of a child comes out at Rx(90) @ its world pose; children of
    the root are right). So for the export, deeper objects are hung on the root, keeping their world pose, and named
    "<name>__in_<parent>"; FeBuild.cs puts them back under that parent in Unity. The scene is restored afterwards."""
    moved = []
    for o in objs:
        par = o.parent
        if par is None or par.parent is None:
            continue
        top = par
        while top.parent is not None:
            top = top.parent
        moved.append((o, o.name, par, o.matrix_world.copy(), o.matrix_parent_inverse.copy(), o.matrix_basis.copy()))
    if any(m[2] in [x[0] for x in moved] for m in moved):
        raise RuntimeError("FBX export: parts three levels deep are not handled (FeBuild looks up the parent by name)")
    for o, name, par, mw, _, _ in moved:
        top = par
        while top.parent is not None:
            top = top.parent
        o.parent = top
        o.matrix_parent_inverse = top.matrix_world.inverted()
        o.matrix_world = mw
        o.name = "%s__in_%s" % (name, par.name)
    bpy.context.view_layer.update()
    select_only(objs, objs[0])
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=True,
        add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
    for o, name, par, mw, mpi, mb in reversed(moved):
        o.name = name
        o.parent = par
        o.matrix_parent_inverse = mpi
        o.matrix_basis = mb
    if moved:
        print("[bake] FBX: %d nested parts hung on the root for the export" % len(moved), flush=True)


def bake_block(blk):
    t_start = time.time()
    res = RES_ARG or RES.get(blk, 4096)
    hd = os.path.join(B.REPO, "Art", blk, "hd")
    os.makedirs(hd, exist_ok=True)
    # 1. high mesh (renamed out of the way), 2. game mesh with the contract names
    B.SEG, B.BEVEL = 1.0, True
    sc = B.reset_scene()
    hi_root = B.BUILDERS[blk]()
    for o in hierarchy(hi_root):
        o.name = o.name + "__hi"
    B.SEG, B.BEVEL = GAME_SEG, False
    lo_root = B.BUILDERS[blk]()
    lo_all = hierarchy(lo_root)
    lo_meshes = [o for o in lo_all if o.type == "MESH"]
    baked = [o for o in lo_meshes if not effect_only(o)]
    pairs = [(o, bpy.data.objects[o.name + "__hi"]) for o in baked]
    bpy.context.view_layer.update()
    mats = list(dict.fromkeys(B.MATS.values()))     # (some keys share a material)
    for m in mats:   # AO only from the part itself: moving parts must not carry another part's shadow
        for n in m.node_tree.nodes:
            if n.type == "AMBIENT_OCCLUSION":
                n.only_local = True

    has_band = any(o.data.uv_layers.get("BandUV") for o in lo_meshes)
    if has_band:
        band_uv(baked, False)
    unwrap(baked, blk in TIGHT)
    for o in lo_meshes:
        for p in o.data.polygons:
            p.hide = False
    plain = [o for o in lo_meshes if effect_only(o) and not o.data.uv_layers]
    if plain:                       # effect parts built without UVs (cast metal, gauge liquid): a plain box map
        select_only(plain, plain[0])
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.cube_project(cube_size=0.25, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    B.setup_render(sc)           # GPU device; the studio lights do not matter for these bake types
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = False

    alb = new_image(blk + "_bakeAlbedo", res, (0.2, 0.2, 0.2, 1), False)
    set_target(mats, alb)
    route(mats, "Base Color", True)
    bake_pass(pairs, "EMIT", CAGE.get(blk, 0.008), 2 if blk in TIGHT else 12)
    route(mats, "Base Color", False)
    rough = new_image(blk + "_bakeRough", res, (0.6, 0.6, 0.6, 1), True)
    set_target(mats, rough)
    bake_pass(pairs, "ROUGHNESS", CAGE.get(blk, 0.008), 2 if blk in TIGHT else 12)
    metal = new_image(blk + "_bakeMetal", res, (0, 0, 0, 1), True)
    set_target(mats, metal)
    route(mats, "Metallic", True)
    bake_pass(pairs, "EMIT", CAGE.get(blk, 0.008), 2 if blk in TIGHT else 12)
    route(mats, "Metallic", False)
    nrm = new_image(blk + "_bakeNormal", res, (0.5, 0.5, 1.0, 1), True)
    set_target(mats, nrm)
    bake_pass(pairs, "NORMAL", CAGE.get(blk, 0.008), 2 if blk in TIGHT else 12, normal_space="TANGENT")

    # maps in the layout FeBuild expects
    p = lambda n: os.path.join(hd, "%s_%s.png" % (blk, n))  # noqa: E731
    save_png(alb, p("Albedo"))
    save_png(nrm, p("Normal"))
    m_px, r_px = pixels(metal)[:, 0].clip(0, 1), pixels(rough)[:, 0].clip(0, 1)
    ms = bpy.data.images.new(blk + "_MS", res, res, alpha=True)
    ms.colorspace_settings.name = "Non-Color"
    px = np.empty((res * res, 4), dtype=np.float32)
    px[:, 0] = px[:, 1] = px[:, 2] = m_px
    px[:, 3] = 1.0 - r_px
    ms.pixels.foreach_set(px.ravel())
    save_png(ms, p("MetallicSmoothness"))
    save_png(gray_image(blk + "_M", m_px, res), p("Metal"))
    save_png(gray_image(blk + "_R", r_px, res), p("Roughness"))

    # game model: drop the high mesh, one atlas material, save, export
    for o in hierarchy(hi_root):
        bpy.data.objects.remove(o, do_unlink=True)
    game_material(blk, hd, lo_meshes)
    if has_band:
        band_uv(baked, True)
        for n in B.MATS["band"].node_tree.nodes:
            if n.type in {"UVMAP", "NORMAL_MAP"}:
                n.uv_map = "AtlasUV"
    total, parts = B.report(lo_root)
    B.setup_render(sc)
    sc.cycles.samples = 96
    sc.cycles.use_denoising = True
    C.show_only(lo_root, LOOKS[blk]["front"][1] if blk in LOOKS else None)
    B.shoot(sc, os.path.join(hd, "preview_depois.png"), (-1.25, -1.9, 1.05), [o for o in lo_meshes if not o.hide_render])
    C.show_only(lo_root)
    for o in list(bpy.data.objects):
        if o.name.startswith("feHD2_"):
            bpy.data.objects.remove(o)
    for img in list(bpy.data.images):
        if img.name.startswith(blk + "_bake") or img.name in (blk + "_MS", blk + "_M", blk + "_R"):
            bpy.data.images.remove(img)
    for img in bpy.data.images:          # the maps sit next to the .blend
        if img.filepath and not os.path.basename(img.filepath).startswith("belt_band_"):
            img.filepath = "//" + os.path.basename(bpy.path.abspath(img.filepath))
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0       # no .blend1 beside the asset
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(hd, blk + "_HD.blend"), compress=True)
    export_fbx(os.path.join(hd, blk + "_HD.fbx"), lo_all)
    with open(os.path.join(hd, "relatorio.json"), "w", encoding="utf-8") as f:
        json.dump({"block": blk, "source": "Art/feHD2/%s + bake_feHD2.py" % SOURCE.get(blk, "build_feHD2.py"), "triangles": total,
                   "atlas": res, "bake_samples": SAMPLES, "parts": parts}, f, indent=1)
    print("[bake] %s: %d triangles, atlas %d, %.0fs" % (blk, total, res, time.time() - t_start), flush=True)


def export_only(blk):
    """--export-only: write <block>_HD.fbx again from the saved <block>_HD.blend, without baking."""
    hd = os.path.join(B.REPO, "Art", blk, "hd")
    bpy.ops.wm.open_mainfile(filepath=os.path.join(hd, blk + "_HD.blend"))
    objs = [o for o in bpy.data.objects if o.type in ("MESH", "EMPTY")]
    export_fbx(os.path.join(hd, blk + "_HD.fbx"), objs)
    print("[bake] %s: FBX exported again" % blk, flush=True)


for b in BLOCKS:
    if "--export-only" in ARGV:
        export_only(b)
    else:
        bake_block(b)
