"""Download the public CC0 scans used by build_steam_engine.py and photo_steam_engine.py.

    python Art/feHD2/fetch_textures.py [out_dir]          (default: Art/_textures, not in git and not in S3)

Sources: ambientCG (https://ambientcg.com, CC0 1.0) and Poly Haven (https://polyhaven.com, CC0 1.0), 4K. Poly Haven
files are checked against the MD5 of its API; ambientCG publishes no checksum. Sets already on disk are skipped.
"""
import glob
import hashlib
import io
import json
import os
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "_textures")
AMBIENTCG = ("PaintedMetal009 Metal008 Metal025 Metal038 Metal039 Metal046B Metal053C Metal055C DiamondPlate008C "
             # metal works (2026-12-16): firebrick, red brick, castable refractory, moulding sand, crucible clay,
             # molten metal (crust + glow), wood, heavy rust
             "Bricks038 Bricks054 Concrete034 Concrete036 Ground033 Clay005 Lava004 Lava005 Planks023A Rust009").split()
POLYHAVEN = "green_metal_rust rusty_metal_04 rusty_metal_sheet cracked_concrete_02".split()
HDRIS = ["machine_shop_02"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def checked(entry):
    data = get(entry["url"])
    if hashlib.md5(data).hexdigest() != entry["md5"]:
        raise ValueError("MD5 mismatch: " + entry["url"])
    return data


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def ambientcg(name):
    z = zipfile.ZipFile(io.BytesIO(get("https://ambientcg.com/get?file=%s_4K-JPG.zip" % name)))
    for m in z.namelist():
        base = os.path.basename(m)
        if base.startswith(name) and base.lower().endswith(".jpg") and "NormalDX" not in base:
            save(os.path.join(OUT, name, base), z.read(m))


def polyhaven(name):
    files = json.loads(get("https://api.polyhaven.com/files/" + name))
    for k in ("Diffuse", "Rough", "Displacement", "Metal", "nor_gl", "AO"):
        if "jpg" in files.get(k, {}).get("4k", {}):
            save(os.path.join(OUT, name, "%s_%s.jpg" % (name, k)), checked(files[k]["4k"]["jpg"]))


def hdri(name):
    files = json.loads(get("https://api.polyhaven.com/files/" + name))
    save(os.path.join(OUT, name + "_4k.exr"), checked(files["hdri"]["4k"]["exr"]))


def run(job):
    fn, name = job
    if glob.glob(os.path.join(OUT, name, "*.jpg")) or os.path.isfile(os.path.join(OUT, name + "_4k.exr")):
        return name, "already there"
    try:
        fn(name)
        return name, "ok"
    except Exception as e:  # noqa: BLE001
        return name, "FAIL %r" % e


if __name__ == "__main__":
    jobs = [(ambientcg, n) for n in AMBIENTCG] + [(polyhaven, n) for n in POLYHAVEN] + [(hdri, n) for n in HDRIS]
    with ThreadPoolExecutor(5) as pool:
        results = list(pool.map(run, jobs))
    for r in results:
        print(*r)
    sys.exit(any(r[1].startswith("FAIL") for r in results))
