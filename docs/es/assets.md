[← Inicio de la documentación](README.md) · [English](../en/assets.md) · [Português (Brasil)](../pt-BR/assets.md) · **Español**

# 🗄️ Archivos de arte (S3)

Las texturas, los archivos de Blender, los modelos FBX/GLB y los sonidos **no están en git**. Viven en un bucket S3, y
git guarda solo [`assets.lock.json`](../../assets.lock.json): la lista de cada archivo de arte con su SHA-256, tamaño y
fecha de modificación. Así el clon es pequeño y las texturas pueden ser tan grandes como la arte necesite.

| | Dónde |
|---|---|
| URL pública | `https://s3.birdra1n.com/forgedinashes/` (anónimo solo lee; subir y listar requieren las credenciales) |
| Archivos del repositorio | `blobs/sha256/<2 primeros hex>/<sha256>` (direccionados por contenido) |
| Modelos del sitio | `site/models/<modelo>.glb` (URL fija, usada por `site/src/Model3D.jsx`) |
| Herramienta | [`tools/assets.py`](../../tools/assets.py), configurada en [`tools/assets.json`](../../tools/assets.json) |

## Qué es un asset

Todo lo que coincide con `include` en `tools/assets.json` y no coincide con `exclude`:

- `Art/**` — `*.png *.jpg *.tga *.exr *.tif` (texturas, vistas previas), `*.blend *.fbx *.obj *.glb` (modelos),
  `*.wav *.ogg` (sonidos), incluido `Art/UnityProject/Assets/Fx/*.png`;
- `site/public/models/*.glb` — los modelos del visor 3D del sitio.

Estos patrones también están en `.gitignore`. **Sigue en git**: código, XML, los archivos `.meta`/`.mat` del proyecto
Unity, los iconos del inventario (`Mods/ForgedInAshes/UIAtlases/` — el mod los necesita en el juego), los iconos del
sitio (`site/public/icons/`, usados en el build de Vercel) y `docs/assets/`.

## Descargar todo (sin credenciales)

```powershell
git clone https://github.com/BirdRa1n/ForgedInAshes.git
cd ForgedInAshes
python tools\assets.py pull                       # unos 1,6 GB
```

o `fe.bat assets`. Solo una parte:

```powershell
python tools\assets.py pull --only "Art/feSteamEngine/**"
python tools\assets.py pull --only "site/public/models/*.glb"
```

`pull` comprueba el SHA-256 de cada archivo y rechaza lo que no coincide con el lock. También restaura la fecha de
modificación de cada archivo, porque `fe.bat modelos` decide qué rehacer comparando fechas (un `_src.blend` más nuevo
que su `_HD.blend` provocaría un retexturizado). Los archivos que cambiaste localmente se **conservan**; `--force` los
sobrescribe.

`python tools\assets.py status` lista lo que falta, lo que cambió y lo nuevo, sin modificar nada.

## Subir cambios (mantenedores)

1. Pon las credenciales en `credentials-s3-ForgedInAshes.json` en la raíz del repositorio (ignorado por git,
   **nunca lo subas**) o en las variables de entorno `FIA_S3_ACCESS_KEY` / `FIA_S3_SECRET_KEY`:

   ```json
   { "url": "https://s3.birdra1n.com", "accessKey": "...", "secretKey": "..." }
   ```

   Si `url` no responde (por ejemplo, una dirección de la red local), se usa la URL pública.
2. `pip install boto3` (solo la subida lo necesita).
3. Sube y haz commit del lock:

   ```powershell
   python tools\assets.py push --dry-run           # qué se subiría
   python tools\assets.py push                     # o: fe.bat assets -Enviar
   git add assets.lock.json
   ```

`push` sube solo los blobs que el bucket todavía no tiene y luego vuelve a publicar en `site/models/` los modelos del
sitio que cambiaron. `fe.bat site` lo hace solo después de exportar los GLB. Un asset borrado sigue en el lock hasta
un `push --prune`. `python tools\assets.py verify` comprueba que cada blob del lock exista en el bucket.

## Sitio web

`site/src/Model3D.jsx` carga `https://s3.birdra1n.com/forgedinashes/site/models/<modelo>.glb`. Para probar GLB
exportados localmente antes de subirlos, crea `site/.env.local` con:

```text
VITE_MODELS_URL=/models
```

`tools/gen_site.py` marca que un objeto tiene modelo cuando su GLB está en el disco **o** en el lock, así que los datos
del sitio no dependen de haber descargado los modelos.

## Problemas

| Síntoma | Causa / solución |
|---|---|
| `sha256 mismatch` | El objeto del bucket no es el que indica el lock. Ejecuta `verify`; vuelve a subir una copia buena con `push`. |
| `HTTP 404` en pull | El blob nunca se subió: quien cambió el lock debe ejecutar `push`. |
| Faltan modelos en Unity / Blender | Ejecuta `pull` antes de `fe.bat modelos`. |
| Visor 3D vacío en el sitio | El GLB no está en `site/models/`: `python tools\assets.py site`. |

---

[← Desarrollo](development.md) · [Contribuir →](../../CONTRIBUTING.md)
