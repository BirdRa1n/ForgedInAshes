# Plano de arte HQ — modelos e texturas no padrão 7 Days to Die

Começado em 2026-12-16. Objetivo: refazer os modelos 3D e as texturas do mod com alta qualidade, realistas, no
padrão visual do 7 Days to Die, e com mecânica que funcionaria de verdade (peças que giram, deslizam e engatam como
numa oficina). Os binários ficam no S3 ([docs/pt-BR/assets.md](docs/pt-BR/assets.md)); aqui ficam as decisões.

## 1. Padrão visual (o que "parece 7 Days to Die")

| Regra | Na prática |
|---|---|
| Pós-apocalíptico funcional, não steampunk | Peças industriais reais dos anos 1940–1980: ferro fundido, aço laminado, parafusos sextavados, chapas rebitadas. Nada de latão decorativo em excesso nem engrenagens enfeitadas. |
| Desgaste conta a história | Tinta industrial desbotada (verde-oliva, cinza, zarcão, amarelo de segurança) lascada nas **quinas** (aço exposto), **ferrugem nas frestas** e embaixo, graxa escura perto de mancais, sujeira acumulada nas cavidades (AO). |
| Escala e leitura | 1 unidade = 1 bloco = 1 m. Silhueta clara a 5–10 m; detalhe fino (parafusos, molas, soldas) para quem chega perto. |
| Materiais PBR metálico/rugosidade | O jogo usa Standard/HDRP-like: albedo sem luz embutida, metálico só onde é metal exposto, rugosidade variando (graxa lisa, ferrugem áspera). |
| Faixa de perigo e marcações com parcimônia | Amarelo/preto só em alavancas, guardas e bordas onde a mão vai. |
| Orçamento | Fonte em alta (high-poly com chanfros) → malha de jogo de **8–25 mil triângulos** por bloco com normal/AO baked; peças que giram separadas. LOD opcional para máquinas grandes. |

## 2. Fontes de texturas e modelos públicos / gratuitos

Regra para o repositório: **o bucket é público**, então arquivo de terceiros só vai para lá se a licença permitir
redistribuir o arquivo cru. Na dúvida, guarde o original fora do repositório (`Art/_textures/` está no `exclude` do
`tools/assets.json`) e suba só a textura final já assada no modelo.

| Fonte | O que tem | Licença | Usar para |
|---|---|---|---|
| [ambientCG](https://ambientcg.com) | ~2.000 materiais PBR escaneados/procedurais (metal, tinta lascada, ferrugem, concreto, madeira), até 16K, API pública | **CC0** (pode redistribuir, sem crédito obrigatório) | Fonte principal de texturas base |
| [Poly Haven](https://polyhaven.com) | Texturas PBR, HDRIs e modelos escaneados (props industriais) | **CC0** | Texturas base, HDRI para iluminação dos previews/ícones |
| [cgbookcase](https://www.cgbookcase.com) | Texturas PBR (metais, pinturas gastas) | **CC0** | Complemento |
| [ShareTextures](https://www.sharetextures.com) | Texturas e alguns modelos | **CC0** | Complemento |
| [3DTextures.me](https://3dtextures.me) | Texturas estilizadas/realistas com Substance | **CC0** | Complemento |
| [TextureCan](https://www.texturecan.com) | Texturas PBR | **CC0** | Complemento |
| [Texture Ninja](https://texture.ninja) | Fotos de superfície (decalques, placas, sujeira) | **CC0** | Decalques e máscaras de sujeira |
| [Fab — Quixel Megascans](https://www.fab.com) | Maior biblioteca de scans (superfícies, decalques, props) | Fab Standard License; voltou a ser grátis em nov/2026 e vale para qualquer motor | Alta qualidade, mas **não redistribuir o arquivo cru** no bucket público: usar só assado no modelo (confirmar no EULA do Fab) |
| [Sketchfab](https://sketchfab.com) (filtro CC0 / CC-BY) | Modelos de referência (motores, caixas de engrenagem) | Por modelo: CC0 livre; CC-BY exige crédito | Referência e, se CC0/CC-BY, base de modelagem (crédito no `CREDITS`) |
| [Freesound](https://freesound.org) | Sons | Por som: CC0 / CC-BY | Sons das máquinas |
| FreePBR, Textures.com | Texturas | Grátis com restrições (não redistribuir o arquivo) | Evitar no repositório |

Ferramentas grátis para a pipeline: Blender (modelagem, bake), [Material Maker](https://www.materialmaker.org)
(materiais procedurais, MIT), ArmorPaint (pintura PBR, barato/código aberto), xNormal (bake).

Fontes: [licença do ambientCG](https://docs.ambientcg.com/license);
[Megascans grátis de novo (nov/2026)](https://digitalproduction.com/2026/11/13/quixel-megascans-free-again);
[atualização de licenças Megascans/Fab (mar/2025)](https://forums.unrealengine.com/t/megascans-update-march-2025/2419561).

## 3. Os 5 itens iniciais (rede de torque básica)

Começamos pela base de tudo: o que todo jogador monta primeiro. Gerador: [`Art/feHD2/build_feHD2.py`](Art/feHD2/build_feHD2.py)
(Blender por script, recria do zero). Saída em `Art/<bloco>/hd2/` (`.blend`, `preview_*.png`, `relatorio_hd2.json`)
e `Art/feHD2/lineup.png` — no S3. Os modelos atuais do jogo (`hd/`) **não foram tocados**.

Contratos mantidos: eixo de torque no Y do Blender a 0,5 m; flange de acoplamento r = 0,105 m rente à face do bloco
(vizinhos se alinham); nomes `FeSpin_*`, `FeSpinIn_*`, `FeSpinOut_*`, `FeLever_Clutch`, `feCrank_Rotor`.

| Bloco | Antes | Proposta (como funciona de verdade) | Peças animadas |
|---|---|---|---|
| **Eixo** `feShaft` | eixo liso, acoplamentos simples, mancal pequeno (~900 tris) | Eixo torneado com chaveta; **acoplamento rígido de flange** em cada face (cubo chavetado, 6 parafusos com porca do lado do cubo, cabeças rebaixadas na face que encosta no vizinho, parafuso de fixação); **mancal bipartido** (tampa aparafusada na linha de centro, bucha de bronze visível, graxeira) sobre **pedestal de ferro fundido** com nervuras, sapata e chumbadores; colares de trava e anéis defletores de óleo | `FeSpin_Shaft` (eixo + acoplamentos + colares) |
| **Engrenagem** `feCogwheel` | engrenagem de 0,98 m que não engrenava com a vizinha | **Engrenagem de dentes retos com perfil evolvente** (25 dentes, ângulo de pressão 20°, raio primitivo 0,485 m): número **ímpar** para que a vizinha a 1 m encaixe dente no vão; aro com lábio de reforço, **6 raios de seção elíptica** afinando, cubo chavetado com 2 parafusos de fixação; dois mancais com pedestal | `FeSpin_Cog` |
| **Caixa de Transmissão** `feGearbox` | cubo fechado com flanges | **Gaiola aberta de ferro fundido** (12 barras, 6 faces em "aranha" com mancal, bucha de bronze, 6 parafusos de tampa e graxeira) mostrando o **cubo de 6 engrenagens cônicas a 45° (mitra)**: cada uma engrena com as 4 vizinhas, então o torque entra/sai por qualquer face e as faces opostas giram ao contrário — exatamente a regra do bloco; olhal de içamento, plaqueta, bujão de dreno | `FeSpin_Gearbox1..6` (engrenagem + eixo + acoplamento de cada face, metade com meio dente de defasagem) |
| **Embreagem** `feClutch` | sino com placa e alavanca simples | **Embreagem seca monodisco** numa gaiola aberta: lado de entrada com prato de acionamento, **platô com 9 molas helicoidais** (pinos-guia e porcas) e 3 dedos de alívio; lado de saída com **disco de fricção** (lonas rebitadas, 6 molas amortecedoras de torção, cubo estriado); **colar de desacoplamento + garfo** no eixo transversal, **alavanca manual** com quadrante verde/vermelho e trava | `FeSpinIn_Clutch`, `FeSpinOut_Clutch`, `FeLever_Clutch` (±35°) |
| **Manivela de Torque** `feTorqueCrank` | modelo antigo, sem versão HD | **Manivela com volante**: braço de manivela forjado, **punho de madeira girando no pino** com virolas de latão, **volante de 6 raios em S** (suaviza o giro), **catraca de 24 dentes + lingueta com mola** (a linha não gira a manivela para trás), dois mancais com pedestal sobre **base nervurada** com faixa de perigo e chumbadores; acoplamento de saída na face traseira | `feCrank_Rotor` |

### Pontos para decidir / conferir

1. **Engrenagem passando do chão**: para engrenar de verdade com a vizinha a 1 m, a ponta dos dentes fica a
   0,524 m do centro, ou seja, o aro desce **2,4 cm abaixo do bloco** (entra no chão). Alternativa: raio menor e
   dentes que não se tocam (como era antes).
2. **Fase dos dentes na vertical**: com eixos paralelos lado a lado (X) o número ímpar resolve; empilhadas na
   vertical a fase coincide e os dentes se sobrepõem. Resolver no código (`KineticSpinner`: meio dente de
   defasagem pela paridade da posição do bloco), não no modelo.
3. **Sentido da alavanca da embreagem**: no preview, engatada = alavanca para a marca verde (−35° no X do Blender).
   Conferir no jogo qual sinal o `FxVisual` usa e espelhar as marcas se precisar.
4. **Triângulos**: a fonte com chanfros tem 26 mil (Eixo) a 160 mil (Caixa de Transmissão) — é o *high-poly*. A
   malha de jogo sai disso com decimação + bake de normal/AO (meta 8–25 mil). Ver o passo 4.

## 4. Próximos passos (depois da aprovação visual)

Feito em 2026-12-16 (itens 1, 2 e 4, sem o teste no jogo): `Art/feHD2/bake_feHD2.py` — ver o `MODLOG.md`.

1. Malha de jogo: remover chanfros pequenos (viram normal map), decimar parafusos/molas, UV (Smart UV / atlas
   1 material por bloco como hoje).
2. Bake 2K: albedo, normal, metálico+suavidade (`_MetallicSmoothness`, como o `FeBuild.cs` espera), AO.
3. Trocar os materiais procedurais por texturas CC0 do ambientCG onde ganhar realismo (ferro fundido, tinta lascada),
   com máscara de desgaste do próprio modelo.
4. Exportar `Art/<bloco>/hd/<bloco>_HD.fbx` + texturas, `fe.bat tudo`, testar no jogo (seção nova no `TESTE_GERAL.md`),
   ícones novos, GLB do site, `python tools/assets.py push`.
5. Próximo lote de 5: Caixa de Velocidade, Inversor de Giro, Regulador de Torque, Medidor de Torque, Motor a Vapor
   (este mantém receita e papel de motor simples — só a arte).

Segundo lote feito em 2026-12-16 (`Art/feHD2/build_power.py`): Motor a Vapor, Cano, Cano de Alta Pressão, os três
Motores Elétricos, os dois Dínamos, Inversor de Giro e Fundição, com os efeitos de fogo, vapor e metal revistos
(ver `Art/feHD/README.md`). O Motor a Vapor ganhou depois um terceiro visual (`Art/feHD2/build_steam_engine.py`; método em
`Art/feHD2/README.md`). Faltam deste plano: Caixa de Velocidade, Regulador de Torque, Medidor de Torque.
