# Motor a Vapor: novo visual ("gerador de fábrica recuperado")

Visual aprovado pelo mantenedor em 2026-12-16. No mesmo dia ele mudou a execução para **só Blender**, com texturas
públicas de alta qualidade (nada de textura criada do zero) e foto para aprovar antes do envio.

## Objetivo

Trocar a aparência do `feSteamEngine` por uma máquina industrial de 1940–1980, gasta e remendada, no padrão de
`PLANO_ARTE_HQ.md`. O modelo atual parece steampunk (domo de latão, caldeira laranja), tem peças soltas e o carvão
não chega à fornalha.

Fora do escopo: receita, potência, consumo, IDs, código C# e posição das portas.

## Visual

- Caldeira de aço atravessada atrás, parcialmente coberta por chapas rebitadas, com fornalha e chaminé curta.
- Um silo de carvão fechado em cada lado, descendo direto para a fornalha.
- Na frente, motor vertical de dois cilindros em carcaça de ferro fundido, com janelas para ver as bielas.
- Volante protegido por grade. Verde-oliva e cinza desbotados, ferrugem, graxa e remendos soldados.
- Latão só em válvulas e no manômetro.

## Contratos (Blender: esquerda do jogo = +X, trás = +Y, frente = -Y)

| Conexão | Posição no modelo | Direção |
|---|---|---|
| Água | (0, 0, 0) | -Z |
| Água | (1.5, 0, 0.5), (-1.5, 0, 0.5) | +X, -X |
| Água | (0, 1.5, 0.5) | +Y |
| Carvão | (1.5, y da célula central, 1.5), (-1.5, idem, 1.5) | +X, -X |
| Vapor | (0, 0, 2) | +Z |
| Torque | (0, -1.5, 0.5) | -Y |

- Limites: 3 x 3 x 2 blocos; origem no chão, no centro; raiz com posição e rotação zero.
- Nomes mantidos: `feSteamEngine_Base`, `FeSpin_SteamFlywheel`, `FeCrankPin_1/2`, `FeCrosshead_1/2`,
  `FeConrod_1/2`, `FeWorkSpin_x2_Governor`, `FeNeedle_Steam`, `FeFx_Fire_1`, `FeFx_Smoke_1`, `FeFx_SteamVent_1`,
  `FeFx_Steam_1/2`.
- As bocas de carvão ficam centradas em y = 0 (hoje estão em y = -0,1).
- Meta: 8–25 mil triângulos (o atual tem 30.084).

## Abordagens

1. Meshy + Blender: escolhida primeiro, mas o plano gratuito do Meshy não cria tarefas (erro 402, nada cobrado).
2. Tudo no Meshy: descartada; a malha vem fundida, sem animação e com portas imprecisas.
3. **Só Blender (escolhida pelo mantenedor):** geometria com medidas exatas e materiais feitos de texturas
   fotografadas CC0 (ambientCG e Poly Haven), com desgaste nas quinas, ferrugem e poeira calculados pela forma.

## Movimento

- Pistões 1 e 2: raio da manivela 0,11, biela 0,42, curso 0,22, defasados de 90°.
- Válvulas de gaveta 3 e 4: excêntrico de 0,032, inclinadas 16°, curso 0,064 (o modelo antigo tinha excêntricos que
  não moviam nada).
- Regulador: polia `FeSpin_x1.08_GovPulley` com correia até o eixo; o conjunto de bolas gira em `FeWorkSpin_x2`.

## Limites e verificação

- `Art/feHD2/check_steam_engine.py` mede: peças soltas, posição e direção das portas, uma volta completa a cada 10°
  (comprimento das bielas e colisões), nomes do contrato e limites.
- Inspecionar fotos do modelo de jogo (frente, trás e detalhes).
- Envio ao S3 só depois da aprovação da foto. O bundle do Unity, o ícone e o teste no jogo ficam para a máquina
  Windows do projeto.
