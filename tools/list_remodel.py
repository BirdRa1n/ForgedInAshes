"""Writes PENDENCIAS_MODELOS_HQ.md: every model that still has to be rebuilt to the HQ standard of PLANO_ARTE_HQ.md.

A model is done when assets.lock.json has both Art/<model>/hd2/<model>_hd2.blend (detailed source) and
Art/<model>/hd/<model>_HD.fbx (game mesh): the list shrinks by itself after the bake and `python tools/assets.py push`.
Standard library only and no vanilla XML, so it also runs on a computer without the game (list_assets.py does not).

Usage: python tools/list_remodel.py
"""
import csv
import json
import pathlib
import xml.etree.ElementTree as ET

REPO = pathlib.Path(__file__).resolve().parent.parent
CONFIG = REPO / "Mods" / "ForgedInAshes" / "Config"
OUT = REPO / "PENDENCIAS_MODELOS_HQ.md"

GROUPS = [
    ("Energia e torque", "feSpeedBox feTorqueRegulator feTorqueGauge feCrank feCoalEngine feGasEngine feGasMotor feCoalGenerator "
     "feWaterWheel feWindmill feBus feBoilerDrum feBoilerFirebox feSteamTurbine feCondenser feGasBurner"),
    ("Esteiras e itens", "feConveyor feConveyorRamp feConveyorDown feConveyorDuct feConveyorStand feBeltSplitter feBeltGate "
     "feBeltCounter feBeltTunnel feBeltCrate feFunnel feItemChute feDepot feItemVault feMechArm feDeployer"),
    ("Bancadas e oficinas", "feM_Press feM_Kiln feM_Assembler feM_ModBench feM_Loom feM_Refinery feM_Lab feM_Kitchen "
     "feM_Electronics feM_MetalShop feM_Sawmill feM_Mixer feM_Garage feM_Robotics"),
    ("Fluidos", "feWaterTank feFluidFiller feFluidBottler feElecPump feTankLiquid feTankGas feStorageTank feGauge feValveShutoff "
     "feValveCheck feValveRegulator feValveRelief feValveSeparator feHosePulley feMechPump feCompressor feMetalChute feItemDrain feDoser"),
    ("Metal e peças", "feInductionFurnace feCasterElectric feCrusher feWasher feCaster feSteelConverter feTemperFurnace feGrinder "
     "feWireDrawer feBender feCrimper feSpringCoiler feWelder feM_Lathe feInlinePress feInserter feM_Ammo feReflowOven"),
    ("Química e borracha", "feRetortKiln feDistillTower feTowerSection feCracker feShaleRetort feGasScrubber feChemMixer "
     "fePolymerReactor feInjector feAutoclave feVulcanizer feCalender feCoagTank feCentrifuge feSapTapper feBiodigester feBiodigesterBig"),
    ("Comida, têxtil e cultivo", "feMill feJuicePress feFermenter feCookerIndustrial feCanner feSteamDryer feSpinner feTannery feHydroTower"),
    ("Máquinas de mundo", "feMiningRig feOilExtractor feMechDrill feMechSaw feMechHarvester feMechPiston fePistonHead feFan"),
    ("Sinais", "feSignalLever feSignalAnalog feSignalReceiver feWirelessTx feWirelessRx feDisplayPanel"),
    ("Trem", "feRailStraight feRailCurve feRailRamp feRailSwitchL feRailSwitchR feTrainStation feTrainLoco feWagonCargo feWagonTank "
     "feWagonPassenger"),
]
# prefabs / items that are not blocks: listed apart, lower priority
EXTRAS = [("feWagonCargoCar", "Vagão de Carga montado"), ("feWagonTankCar", "Vagão-Tanque montado"),
          ("feWagonPassengerCar", "Vagão de Passageiros montado"), ("feTurbineRotor", "Rotor de Turbina (item)"),
          ("feFertilizer", "Adubo (item)")]


def triangles(model):
    p = REPO / "Art" / model / "hd" / "relatorio.json"
    if not p.exists():
        return "?"
    d = json.loads(p.read_text(encoding="utf-8"))
    return d.get("triangles") or d.get("triangulos_depois") or "?"


def main():
    files = json.loads((REPO / "assets.lock.json").read_text(encoding="utf-8"))["files"]

    def has_hd(m):
        return f"Art/{m}/hd/{m}_HD.fbx" in files

    def done(m):
        return has_hd(m) and f"Art/{m}/hd2/{m}_hd2.blend" in files

    with (CONFIG / "Localization.csv").open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    col = rows[0].index("brazilian")
    names = {r[0]: r[col] for r in reversed(rows[1:]) if len(r) > col}      # a repeated key keeps the first row (the block)
    models = {}      # model -> block that shows it
    for b in ET.parse(CONFIG / "blocks.xml").getroot().iter("block"):
        for p in b.findall("property"):
            v = p.get("value") or ""
            if p.get("name") == "Model" and "?" in v:
                models[v.split("?")[1].replace("Prefab", "")] = b.get("name")

    listed = [m for _, g in GROUPS for m in g.split()]
    pending_all = [m for m in models if not done(m)]
    unknown = [m for m in pending_all if m not in listed]
    out = ["# Modelos pendentes de refazer (padrão HQ)", "",
           "Gerado por `python tools/list_remodel.py`: não editar à mão. Um modelo sai da lista quando o `assets.lock.json` tem",
           "`Art/<modelo>/hd2/<modelo>_hd2.blend` e `Art/<modelo>/hd/<modelo>_HD.fbx`. Padrão visual e orçamento (8 a 25 mil",
           "triângulos; peças pequenas podem ficar abaixo): [PLANO_ARTE_HQ.md](PLANO_ARTE_HQ.md). Método:",
           "[Art/feHD2/README.md](Art/feHD2/README.md). Modelos que faltam por completo: [PENDENCIAS_ASSETS.md](PENDENCIAS_ASSETS.md).", "",
           f"**{len(pending_all)} pendentes de {len(models)} modelos de bloco** ({len(models) - len(pending_all)} refeitos).", "",
           "Versão atual: **sem HD** = primeiro modelo simples; **HD 1** = primeira geração (novembro de 2026).", ""]
    for title, g in GROUPS + ([("Sem grupo", " ".join(unknown))] if unknown else []):
        pend = [m for m in g.split() if m in models and not done(m)]
        out += [f"## {title} ({len(pend)})", ""]
        if not pend:
            out += ["Tudo refeito.", ""]
            continue
        out += ["| Modelo | Nome no jogo | Versão atual | Triângulos |", "|---|---|---|---|"]
        for m in pend:
            out.append(f"| `{m}` | {names.get(models[m], models[m])} | {'HD 1' if has_hd(m) else 'sem HD'} | {triangles(m)} |")
        out.append("")
    out += ["## Fora dos blocos (prioridade baixa)", "", "| Modelo | O que é | Triângulos |", "|---|---|---|"]
    out += [f"| `{m}` | {what} | {triangles(m)} |" for m, what in EXTRAS if not done(m)]
    out += ["", "A locomotiva (`feTrainLocoCar`) não entra: foi refeita em 2026-11-28 (acima do orçamento, talvez precise ser aliviada).", ""]
    with OUT.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out))
    print(f"{OUT.name}: {len(pending_all)} of {len(models)} block models pending, {len(unknown)} without a group")


if __name__ == "__main__":
    main()
