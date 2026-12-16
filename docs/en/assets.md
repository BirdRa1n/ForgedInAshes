[← Documentation home](README.md) · **English** · [Português (Brasil)](../pt-BR/assets.md) · [Español](../es/assets.md)

# 🗄️ Art assets (S3)

Textures, Blender files, FBX/GLB models and sounds are **not stored in git**. They live in an S3 bucket, and git
keeps only [`assets.lock.json`](../../assets.lock.json): the list of every asset path with its SHA-256, size and
modification time. This keeps clones small and lets textures be as large as the art needs.

| | Where |
|---|---|
| Public URL | `https://s3.birdra1n.com/forgedinashes/` (anonymous read only; uploads and listing need the credentials) |
| Repository files | `blobs/sha256/<first 2 hex>/<sha256>` (content-addressed) |
| Website models | `site/models/<model>.glb` (stable URL, used by `site/src/Model3D.jsx`) |
| Tool | [`tools/assets.py`](../../tools/assets.py), configured by [`tools/assets.json`](../../tools/assets.json) |

## What is an asset

Everything matching `include` in `tools/assets.json` and not matching `exclude`:

- `Art/**` — `*.png *.jpg *.tga *.exr *.tif` (textures, previews), `*.blend *.fbx *.obj *.glb` (models),
  `*.wav *.ogg` (sounds), including `Art/UnityProject/Assets/Fx/*.png`;
- `site/public/models/*.glb` — the website's 3D viewer models.

These patterns are also in `.gitignore`. What **stays in git**: code, XML, `.meta`/`.mat` files of the Unity project,
the inventory icons (`Mods/ForgedInAshes/UIAtlases/` — the mod needs them at runtime), the website icons
(`site/public/icons/`, needed by the Vercel build) and `docs/assets/`.

## Download everything (no credentials needed)

```powershell
git clone https://github.com/BirdRa1n/ForgedInAshes.git
cd ForgedInAshes
python tools\assets.py pull                       # about 1.6 GB
```

or `fe.bat assets`. Only part of it:

```powershell
python tools\assets.py pull --only "Art/feSteamEngine/**"
python tools\assets.py pull --only "site/public/models/*.glb"
```

`pull` checks the SHA-256 of every file and refuses anything that does not match the lock. It also restores each
file's modification time, because `fe.bat modelos` decides what to rebuild by comparing times (a `_src.blend` newer
than its `_HD.blend` would trigger a retexture). Files you changed locally are **kept**; `--force` overwrites them.

`python tools\assets.py status` lists what is missing, changed or new, without changing anything.

## Upload changes (maintainers)

1. Put the credentials in `credentials-s3-ForgedInAshes.json` at the repository root (git-ignored, **never
   commit it**) or in the environment variables `FIA_S3_ACCESS_KEY` / `FIA_S3_SECRET_KEY`:

   ```json
   { "url": "https://s3.birdra1n.com", "accessKey": "...", "secretKey": "..." }
   ```

   If `url` is not reachable (for example a LAN address), the public URL is used.
2. `pip install boto3` (only uploads need it).
3. Upload and commit the lock:

   ```powershell
   python tools\assets.py push --dry-run           # what would be uploaded
   python tools\assets.py push                     # or: fe.bat assets -Enviar
   git add assets.lock.json
   ```

`push` uploads only blobs the bucket does not have yet, then republishes changed website models under
`site/models/`. `fe.bat site` does that automatically after exporting GLBs. A deleted asset stays in the lock until
`push --prune`. `python tools\assets.py verify` checks that every blob of the lock exists in the bucket.

## Website

`site/src/Model3D.jsx` loads `https://s3.birdra1n.com/forgedinashes/site/models/<model>.glb`. To test GLBs exported
locally before uploading them, create `site/.env.local` with:

```text
VITE_MODELS_URL=/models
```

`tools/gen_site.py` marks an item as having a model when its GLB is on disk **or** listed in the lock, so the site
data does not depend on having pulled the models.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `sha256 mismatch` | The object in the bucket is not the one the lock names. Run `verify`; re-upload from a good copy with `push`. |
| `HTTP 404` on pull | The blob was never uploaded: whoever changed the lock must run `push`. |
| Models missing in Unity / Blender | Run `pull` before `fe.bat modelos`. |
| 3D viewer empty on the website | The GLB is not under `site/models/`: `python tools\assets.py site`. |

---

[← Development](development.md) · [Contributing →](../../CONTRIBUTING.md)
