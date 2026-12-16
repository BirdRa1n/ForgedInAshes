[← Início da documentação](README.md) · [English](../en/assets.md) · **Português (Brasil)** · [Español](../es/assets.md)

# 🗄️ Arquivos de arte (S3)

Texturas, arquivos do Blender, modelos FBX/GLB e sons **não ficam no git**. Eles ficam num bucket S3, e o git guarda
só o [`assets.lock.json`](../../assets.lock.json): a lista de todos os arquivos de arte com SHA-256, tamanho e data de
modificação. Assim o clone fica pequeno e as texturas podem ter o tamanho que a arte pedir.

| | Onde |
|---|---|
| URL pública | `https://s3.birdra1n.com/forgedinashes/` (anônimo só lê; enviar e listar exigem as credenciais) |
| Arquivos do repositório | `blobs/sha256/<2 primeiros hex>/<sha256>` (endereçados pelo conteúdo) |
| Modelos do site | `site/models/<modelo>.glb` (URL fixa, usada por `site/src/Model3D.jsx`) |
| Ferramenta | [`tools/assets.py`](../../tools/assets.py), configurada em [`tools/assets.json`](../../tools/assets.json) |

## O que é um asset

Tudo que casa com `include` em `tools/assets.json` e não casa com `exclude`:

- `Art/**` — `*.png *.jpg *.tga *.exr *.tif` (texturas, prévias), `*.blend *.fbx *.obj *.glb` (modelos),
  `*.wav *.ogg` (sons), inclusive `Art/UnityProject/Assets/Fx/*.png`;
- `site/public/models/*.glb` — os modelos do visualizador 3D do site.

Esses padrões também estão no `.gitignore`. **Continua no git**: código, XML, arquivos `.meta`/`.mat` do projeto
Unity, os ícones do inventário (`Mods/ForgedInAshes/UIAtlases/` — o mod precisa deles em jogo), os ícones do site
(`site/public/icons/`, usados no build da Vercel) e `docs/assets/`.

## Baixar tudo (sem credenciais)

```powershell
git clone https://github.com/BirdRa1n/ForgedInAshes.git
cd ForgedInAshes
python tools\assets.py pull                       # cerca de 1,6 GB
```

ou `fe.bat assets`. Só uma parte:

```powershell
python tools\assets.py pull --only "Art/feSteamEngine/**"
python tools\assets.py pull --only "site/public/models/*.glb"
```

O `pull` confere o SHA-256 de cada arquivo e recusa o que não bate com o lock. Ele também restaura a data de
modificação de cada arquivo, porque o `fe.bat modelos` decide o que refazer comparando datas (um `_src.blend` mais
novo que o `_HD.blend` dispararia uma retexturização). Arquivos que você alterou localmente são **mantidos**;
`--force` sobrescreve.

`python tools\assets.py status` mostra o que falta, o que mudou e o que é novo, sem alterar nada.

## Enviar alterações (mantenedores)

1. Coloque as credenciais em `credentials-s3-ForgedInAshes.json` na raiz do repositório (ignorado pelo git,
   **nunca commite**) ou nas variáveis de ambiente `FIA_S3_ACCESS_KEY` / `FIA_S3_SECRET_KEY`:

   ```json
   { "url": "https://s3.birdra1n.com", "accessKey": "...", "secretKey": "..." }
   ```

   Se o `url` não responder (um endereço da rede local, por exemplo), a URL pública é usada.
2. `pip install boto3` (só o envio precisa).
3. Envie e commite o lock:

   ```powershell
   python tools\assets.py push --dry-run           # o que seria enviado
   python tools\assets.py push                     # ou: fe.bat assets -Enviar
   git add assets.lock.json
   ```

O `push` só envia os blobs que o bucket ainda não tem e depois republica em `site/models/` os modelos do site que
mudaram. O `fe.bat site` faz isso sozinho depois de exportar os GLB. Um asset apagado continua no lock até um
`push --prune`. `python tools\assets.py verify` confere se todos os blobs do lock existem no bucket.

## Site

O `site/src/Model3D.jsx` carrega `https://s3.birdra1n.com/forgedinashes/site/models/<modelo>.glb`. Para testar GLB
exportados localmente antes de enviar, crie `site/.env.local` com:

```text
VITE_MODELS_URL=/models
```

O `tools/gen_site.py` marca que um item tem modelo quando o GLB está no disco **ou** listado no lock, então os dados do
site não dependem de ter baixado os modelos.

## Problemas

| Sintoma | Causa / solução |
|---|---|
| `sha256 mismatch` | O objeto no bucket não é o que o lock aponta. Rode `verify`; reenvie de uma cópia boa com `push`. |
| `HTTP 404` no pull | O blob nunca foi enviado: quem mudou o lock precisa rodar `push`. |
| Modelos faltando no Unity / Blender | Rode `pull` antes do `fe.bat modelos`. |
| Visualizador 3D vazio no site | O GLB não está em `site/models/`: `python tools\assets.py site`. |

---

[← Desenvolvimento](development.md) · [Como contribuir →](../../CONTRIBUTING.md)
