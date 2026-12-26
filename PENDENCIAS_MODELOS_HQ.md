# Modelos pendentes de refazer (padrão HQ)

Gerado por `python tools/list_remodel.py`: não editar à mão. Um modelo sai da lista quando o `assets.lock.json` tem
`Art/<modelo>/hd2/<modelo>_hd2.blend` e `Art/<modelo>/hd/<modelo>_HD.fbx`. Padrão visual e orçamento (8 a 25 mil
triângulos; peças pequenas podem ficar abaixo): [PLANO_ARTE_HQ.md](PLANO_ARTE_HQ.md). Método:
[Art/feHD2/README.md](Art/feHD2/README.md). Modelos que faltam por completo: [PENDENCIAS_ASSETS.md](PENDENCIAS_ASSETS.md).

**133 pendentes de 148 modelos de bloco** (15 refeitos).

Versão atual: **sem HD** = primeiro modelo simples; **HD 1** = primeira geração (novembro de 2026).

## Energia e torque (16)

| Modelo | Nome no jogo | Versão atual | Triângulos |
|---|---|---|---|
| `feSpeedBox` | Caixa de Velocidade | HD 1 | 2796 |
| `feTorqueRegulator` | Regulador de Torque | sem HD | ? |
| `feTorqueGauge` | Medidor de Torque | sem HD | ? |
| `feCrank` | Manivela | HD 1 | 3516 |
| `feCoalEngine` | Motor a Carvão | HD 1 | 2392 |
| `feGasEngine` | Motor a Gasolina | HD 1 | 2656 |
| `feGasMotor` | Motor a Gás | HD 1 | 3072 |
| `feCoalGenerator` | Gerador a Carvão | HD 1 | 5128 |
| `feWaterWheel` | Roda d'Água | HD 1 | 3452 |
| `feWindmill` | Moinho de Vento | HD 1 | 820 |
| `feBus` | Barramento | HD 1 | 2620 |
| `feBoilerDrum` | Tambor de Caldeira | HD 1 | 7480 |
| `feBoilerFirebox` | Fornalha de Caldeira | HD 1 | 3220 |
| `feSteamTurbine` | Turbina a Vapor | HD 1 | 8872 |
| `feCondenser` | Condensadora | HD 1 | 5956 |
| `feGasBurner` | Queimador a Gás | HD 1 | 1328 |

## Esteiras e itens (16)

| Modelo | Nome no jogo | Versão atual | Triângulos |
|---|---|---|---|
| `feConveyor` | Esteira | HD 1 | 8284 |
| `feConveyorRamp` | Esteira de Subida | HD 1 | 2100 |
| `feConveyorDown` | Esteira de Descida | HD 1 | 2100 |
| `feConveyorDuct` | Duto de Esteira | HD 1 | 2472 |
| `feConveyorStand` | Suporte de Esteira | HD 1 | 1732 |
| `feBeltSplitter` | Divisor de Esteira | HD 1 | 8572 |
| `feBeltGate` | Comporta de Esteira | HD 1 | 8624 |
| `feBeltCounter` | Esteira Contadora | HD 1 | 8620 |
| `feBeltTunnel` | Túnel de Esteira | HD 1 | 8536 |
| `feBeltCrate` | Armazém de Esteira | HD 1 | 1272 |
| `feFunnel` | Funil | HD 1 | 728 |
| `feItemChute` | Calha Vertical | HD 1 | 168 |
| `feDepot` | Depósito | HD 1 | 252 |
| `feItemVault` | Cofre Modular | HD 1 | 1172 |
| `feMechArm` | Braço Mecânico | HD 1 | 452 |
| `feDeployer` | Aplicador | HD 1 | 1160 |

## Bancadas e oficinas (14)

| Modelo | Nome no jogo | Versão atual | Triângulos |
|---|---|---|---|
| `feM_Press` | Prensa de Peças | sem HD | ? |
| `feM_Kiln` | Carvoeira | sem HD | ? |
| `feM_Assembler` | Montadora de Armas e Ferramentas | sem HD | ? |
| `feM_ModBench` | Bancada de Mods | sem HD | ? |
| `feM_Loom` | Tear e Curtume | sem HD | ? |
| `feM_Refinery` | Refinaria | sem HD | ? |
| `feM_Lab` | Laboratório | sem HD | ? |
| `feM_Kitchen` | Cozinha e Destilaria | sem HD | ? |
| `feM_Electronics` | Bancada Eletrônica | sem HD | ? |
| `feM_MetalShop` | Serralheria | sem HD | ? |
| `feM_Sawmill` | Serraria | sem HD | ? |
| `feM_Mixer` | Misturadora de Concreto | sem HD | ? |
| `feM_Garage` | Garagem | sem HD | ? |
| `feM_Robotics` | Oficina de Robótica | sem HD | ? |

## Fluidos (19)

| Modelo | Nome no jogo | Versão atual | Triângulos |
|---|---|---|---|
| `feWaterTank` | Caixa d'Água | sem HD | ? |
| `feFluidFiller` | Despejador | sem HD | ? |
| `feFluidBottler` | Envasadora | sem HD | ? |
| `feElecPump` | Bomba Elétrica | sem HD | ? |
| `feTankLiquid` | Tanque de Líquido | HD 1 | 1000 |
| `feTankGas` | Tanque de Gás | HD 1 | 1244 |
| `feStorageTank` | Tanque de Armazenamento | HD 1 | 8092 |
| `feGauge` | Manômetro | HD 1 | 996 |
| `feValveShutoff` | Registro | HD 1 | 1240 |
| `feValveCheck` | Válvula de Retenção | HD 1 | 1004 |
| `feValveRegulator` | Válvula Reguladora | HD 1 | 1316 |
| `feValveRelief` | Válvula de Alívio | HD 1 | 1276 |
| `feValveSeparator` | Separador de Fluido | HD 1 | 1176 |
| `feHosePulley` | Polia de Mangueira | HD 1 | 2528 |
| `feMechPump` | Bomba Mecânica | HD 1 | 2896 |
| `feCompressor` | Compressor | HD 1 | 3012 |
| `feMetalChute` | Calha de Metal | HD 1 | 1300 |
| `feItemDrain` | Dreno de Itens | HD 1 | 1264 |
| `feDoser` | Bico Dosador | HD 1 | 1012 |

## Metal e peças (18)

| Modelo | Nome no jogo | Versão atual | Triângulos |
|---|---|---|---|
| `feInductionFurnace` | Forno de Indução | sem HD | ? |
| `feCasterElectric` | Moldadora Industrial | sem HD | ? |
| `feCrusher` | Triturador | HD 1 | 3036 |
| `feWasher` | Lavadora | HD 1 | 2596 |
| `feCaster` | Mesa de Moldagem | HD 1 | 1324 |
| `feSteelConverter` | Conversor de Aço | HD 1 | 1340 |
| `feTemperFurnace` | Forno de Têmpera | HD 1 | 1372 |
| `feGrinder` | Esmeril | HD 1 | 1372 |
| `feWireDrawer` | Trefila | HD 1 | 1244 |
| `feBender` | Dobradeira | HD 1 | 1360 |
| `feCrimper` | Crimpadora | HD 1 | 1320 |
| `feSpringCoiler` | Enroladora de Molas | HD 1 | 2780 |
| `feWelder` | Soldadora | HD 1 | 448 |
| `feM_Lathe` | Torno | HD 1 | 1172 |
| `feInlinePress` | Prensa em Linha | HD 1 | 1436 |
| `feInserter` | Encaixador | HD 1 | 1180 |
| `feM_Ammo` | Prensa de Munição | HD 1 | 4552 |
| `feReflowOven` | Forno de Refusão | HD 1 | 556 |

## Química e borracha (17)

| Modelo | Nome no jogo | Versão atual | Triângulos |
|---|---|---|---|
| `feRetortKiln` | Forno de Retorta | sem HD | ? |
| `feDistillTower` | Torre de Destilação (base) | HD 1 | 2484 |
| `feTowerSection` | Seção de Torre de Destilação | HD 1 | 2528 |
| `feCracker` | Craqueador Catalítico | HD 1 | 1396 |
| `feShaleRetort` | Retorta de Xisto | HD 1 | 1724 |
| `feGasScrubber` | Torre de Lavagem de Gás | HD 1 | 1200 |
| `feChemMixer` | Misturador Químico | HD 1 | 3164 |
| `fePolymerReactor` | Reator de Polimerização | HD 1 | 2060 |
| `feInjector` | Injetora de Plástico | HD 1 | 1180 |
| `feAutoclave` | Autoclave | HD 1 | 1932 |
| `feVulcanizer` | Prensa de Vulcanização | HD 1 | 1668 |
| `feCalender` | Calandra | HD 1 | 2196 |
| `feCoagTank` | Tanque de Coagulação | HD 1 | 792 |
| `feCentrifuge` | Centrífuga | HD 1 | 1656 |
| `feSapTapper` | Sangrador de Seiva | HD 1 | 912 |
| `feBiodigester` | Biodigestor | HD 1 | 3048 |
| `feBiodigesterBig` | Biodigestor Industrial | HD 1 | 3428 |

## Comida, têxtil e cultivo (9)

| Modelo | Nome no jogo | Versão atual | Triângulos |
|---|---|---|---|
| `feMill` | Moinho | HD 1 | 2304 |
| `feJuicePress` | Prensa de Suco | HD 1 | 2832 |
| `feFermenter` | Tanque de Fermentação | HD 1 | 1496 |
| `feCookerIndustrial` | Cozinha Industrial | HD 1 | 1840 |
| `feCanner` | Enlatadora | HD 1 | 984 |
| `feSteamDryer` | Secador a Vapor | HD 1 | 4336 |
| `feSpinner` | Fiadeira | HD 1 | 1828 |
| `feTannery` | Curtume | HD 1 | 2548 |
| `feHydroTower` | Torre Hidropônica | HD 1 | 5500 |

## Máquinas de mundo (8)

| Modelo | Nome no jogo | Versão atual | Triângulos |
|---|---|---|---|
| `feMiningRig` | Mineradora | HD 1 | 13500 |
| `feOilExtractor` | Extratora de Petróleo | HD 1 | 8448 |
| `feMechDrill` | Furadeira Mecânica | HD 1 | 1496 |
| `feMechSaw` | Serra Mecânica | HD 1 | 1612 |
| `feMechHarvester` | Colheitadeira Mecânica | HD 1 | 1724 |
| `feMechPiston` | Pistão Mecânico | HD 1 | 1484 |
| `fePistonHead` | Cabeça de Pistão | HD 1 | 336 |
| `feFan` | Ventilador Industrial | HD 1 | 2588 |

## Sinais (6)

| Modelo | Nome no jogo | Versão atual | Triângulos |
|---|---|---|---|
| `feSignalLever` | Alavanca de Sinal | HD 1 | 144 |
| `feSignalAnalog` | Alavanca Analógica | HD 1 | 324 |
| `feSignalReceiver` | Receptor de Sinal | HD 1 | 404 |
| `feWirelessTx` | Transmissor de Sinal | HD 1 | 872 |
| `feWirelessRx` | Receptor sem Fio | HD 1 | 396 |
| `feDisplayPanel` | Painel Numérico | HD 1 | 396 |

## Trem (10)

| Modelo | Nome no jogo | Versão atual | Triângulos |
|---|---|---|---|
| `feRailStraight` | Trilho | HD 1 | 420 |
| `feRailCurve` | Curva de Trilho | HD 1 | 4900 |
| `feRailRamp` | Rampa de Trilho | HD 1 | 1228 |
| `feRailSwitchL` | Desvio de Trilho (esquerda) | HD 1 | 5612 |
| `feRailSwitchR` | Desvio de Trilho (direita) | HD 1 | 5612 |
| `feTrainStation` | Estação de Trem | HD 1 | 6508 |
| `feTrainLoco` | Locomotiva | HD 1 | 1068 |
| `feWagonCargo` | Vagão de Carga | HD 1 | 1176 |
| `feWagonTank` | Vagão-Tanque | HD 1 | 1368 |
| `feWagonPassenger` | Vagão de Passageiros | HD 1 | 1320 |

## Fora dos blocos (prioridade baixa)

| Modelo | O que é | Triângulos |
|---|---|---|
| `feWagonCargoCar` | Vagão de Carga montado | 6548 |
| `feWagonTankCar` | Vagão-Tanque montado | 8724 |
| `feWagonPassengerCar` | Vagão de Passageiros montado | 8028 |
| `feTurbineRotor` | Rotor de Turbina (item) | 2600 |
| `feFertilizer` | Adubo (item) | 612 |

A locomotiva (`feTrainLocoCar`) não entra: foi refeita em 2026-11-28 (acima do orçamento, talvez precise ser aliviada).
