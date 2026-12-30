#!/usr/bin/env python3
"""Bakes the rebuilt models that are still waiting and uploads each one to S3 as soon as it is ready.

    python tools/bake_queue.py --status              # what is baked and what is missing (read only)
    python tools/bake_queue.py                       # everything that is missing, one model at a time
    python tools/bake_queue.py feM_Press feM_Kiln    # only these (also bakes again a model that is ready)
    python tools/bake_queue.py --no-push             # do not upload

For every model: build_*.py (hd2: detailed .blend and previews), bake_feHD2.py (hd: game mesh, 4K atlas, FBX), check that
every file is new, `assets.py push` + `verify`. It can be stopped at any time: run it again and it goes on from the first
model that is missing. A model is ready when assets.lock.json has its hd2 .blend and its report names bake_feHD2.py, so
commit assets.lock.json and Art/<block>/*/relatorio*.json often: another machine continues from what is in git.

Never run two of these (or another render) at once on a GPU with little memory. Blender is found through the BLENDER
environment variable, the PATH, or the usual folders. Logs: Art/_bake_logs (git-ignored).
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(REPO, "Art", "_bake_logs")
MODELS = [(b, src) for src, names in (
    ("build_energy.py", "feCoalEngine"),
    ("build_plant.py", "feBoilerFirebox feSteamTurbine"),
    ("build_shops.py", "feM_Press feM_Assembler feM_ModBench feM_MetalShop feM_Sawmill feM_Mixer feM_Garage"),
    ("build_shops2.py", "feM_Kiln feM_Loom feM_Refinery feM_Lab feM_Kitchen feM_Electronics feM_Robotics"),
    ("build_belts.py", "feConveyorRamp feConveyorDown feConveyorDuct feConveyorStand feBeltSplitter feBeltGate "
                       "feBeltCounter feBeltTunnel"),
    ("build_logistics.py", "feBeltCrate feFunnel feItemChute feDepot feItemVault feMechArm feDeployer"),
) for b in names.split()]
SOURCE = dict(MODELS)
HD = ["%s_Albedo.png", "%s_Normal.png", "%s_MetallicSmoothness.png", "%s_Metal.png", "%s_Roughness.png", "%s_HD.blend",
      "%s_HD.fbx", "preview_depois.png", "relatorio.json"]
HD2 = ["%s_hd2.blend", "relatorio_hd2.json"]


def log(*a):
    line = time.strftime("%d/%m %H:%M:%S ") + " ".join(str(x) for x in a)
    print(line, flush=True)
    with open(os.path.join(LOGS, "queue.log"), "a") as f:
        f.write(line + "\n")


def find_blender():
    found = [os.environ.get("BLENDER"), shutil.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender"]
    found += sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe"), reverse=True)
    for p in found:
        if p and os.path.isfile(p):
            return p
    sys.exit("[queue] Blender not found: set the BLENDER environment variable")


def ready(b):
    with open(os.path.join(REPO, "assets.lock.json"), encoding="utf-8") as f:
        lock = json.load(f)["files"]
    try:
        with open(os.path.join(REPO, "Art", b, "hd", "relatorio.json"), encoding="utf-8") as f:
            baked = "bake_feHD2.py" in json.load(f).get("source", "")
    except (IOError, ValueError):
        baked = False
    return baked and "Art/%s/hd2/%s_hd2.blend" % (b, b) in lock and "Art/%s/hd/%s_HD.fbx" % (b, b) in lock


def blender(exe, b, script, folder, names, samples):
    t0 = time.time()
    out = os.path.join(LOGS, "%s.%s.log" % (b, folder))
    with open(out, "w") as f:
        rc = subprocess.call([exe, "-b", "--factory-startup", "--python-exit-code", "3", "--python",
                              os.path.join(REPO, "Art", "feHD2", script), "--", b, "--samples", str(samples)],
                             stdout=f, stderr=subprocess.STDOUT, cwd=REPO)
    paths = [os.path.join(REPO, "Art", b, folder, n % b if "%s" in n else n) for n in names]
    bad = [os.path.basename(p) for p in paths if not os.path.isfile(p) or os.path.getmtime(p) < t0 - 2
           or os.path.getsize(p) < 200]
    with open(out, errors="replace") as f:
        memory = "Insufficient Memory" in f.read()
    if rc or bad or memory:
        log("FAILED", b, folder, "exit code", rc, "| not written:", bad, "| out of GPU memory:", memory, "| see", out)
        return False
    log(b, folder, "done in %.0fs" % (time.time() - t0))
    return True


def push(b):
    only = ["--only", "Art/%s/hd/**" % b, "--only", "Art/%s/hd2/**" % b]
    with open(os.path.join(LOGS, b + ".push.log"), "w") as f:
        for cmd in (["push", "--no-site"], ["verify"]):
            if subprocess.call([sys.executable, os.path.join(REPO, "tools", "assets.py")] + cmd + only, cwd=REPO, stdout=f,
                               stderr=subprocess.STDOUT):
                log("UPLOAD FAILED", b, "see", f.name)
                return False
    log(b, "uploaded and verified")
    return True


def main():
    args = sys.argv[1:]
    names = [a for a in args if not a.startswith("--")]
    unknown = [a for a in names if a not in SOURCE] + [a for a in args if a.startswith("--")
                                                       and a not in ("--status", "--no-push")]
    if unknown:
        sys.exit("[queue] unknown: " + " ".join(unknown))
    if "--status" in args:
        missing = [b for b, _ in MODELS if not ready(b)]
        print("[queue] %d of %d ready. Missing: %s" % (len(MODELS) - len(missing), len(MODELS), " ".join(missing) or "none"))
        return 0
    os.makedirs(LOGS, exist_ok=True)
    exe = find_blender()
    if not glob.glob(os.path.join(REPO, "Art", "_textures", "*", "*.jpg")):
        sys.exit("[queue] no scans: run python Art/feHD2/fetch_textures.py")
    if not os.path.isfile(os.path.join(REPO, "Art", "feFx", "belt_band_Albedo.png")):
        sys.exit("[queue] no belt texture: run python tools/assets.py pull --only \"Art/feFx/**\"")
    failed = []
    for b in names or [m for m, _ in MODELS if not ready(m)]:
        ok = (blender(exe, b, SOURCE[b], "hd2", HD2, 20) and blender(exe, b, "bake_feHD2.py", "hd", HD, 16)
              and ("--no-push" in args or push(b)))
        if not ok:
            failed.append(b)
    log("END. Failed:", " ".join(failed) or "none")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
