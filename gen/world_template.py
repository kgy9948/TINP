"""New-world template (2026-12-16 user request: "세계 유형은 무조건 완전한 평지 - 공허, 난이도 보통, 모험 모드 + 치트 켜짐").

A datapack cannot turn cheats on (level.dat allowCommands), so every final edition also gets TINP_world.zip: a world
folder that has never been played - unzip it into .minecraft/saves and open it. Its level.dat (made here, same
fields as a world the 26.3 client creates) says Adventure, Normal, cheats on, the pack enabled; world_gen_settings.dat
is the void superflat world. initialized 0 = the game sets the spawn on first load, like a freshly created world.
"""
import io
import zipfile

import nbtio

DV = 5023                      # 26.3 data version (26.4 opens it as an older world and upgrades it)
VERSION_FIELD = 19133


def _s(v):
    return (8, v)


def _b(v):
    return (1, int(v))


def _i(v):
    return (3, v)


def _l(v):
    return (4, v)


def level_dat(name, dp_file):
    data = {
        "DataVersion": _i(DV),
        "version": _i(VERSION_FIELD),
        "version_history": (9, (3, [DV])),
        "Version": (10, {"Id": _i(DV), "Name": _s("26.3"), "Series": _s("main"), "Snapshot": _b(0)}),
        "LevelName": _s(name),
        "GameType": _i(2),                       # adventure
        "allowCommands": _b(1),                  # cheats on
        "difficulty_settings": (10, {"difficulty": _s("normal"), "hardcore": _b(0), "locked": _b(0)}),
        "initialized": _b(0),
        "Time": _l(0),
        "LastPlayed": _l(0),
        "spawn": (10, {"pos": (11, [0, 65, 0]), "dimension": _s("minecraft:overworld"), "yaw": (5, 0.0), "pitch": (5, 0.0)}),
        "DataPacks": (10, {"Enabled": (9, (8, ["vanilla", f"file/{dp_file}"])),
                           "Disabled": (9, (8, ["minecart_improvements", "redstone_experiments", "trade_rebalance"]))}),
    }
    return nbtio.dumps({"Data": (10, data)})


def world_gen_settings():
    ow = {"type": _s("minecraft:overworld"), "generator": (10, {
        "type": _s("minecraft:flat"),
        "settings": (10, {"biome": _s("minecraft:the_void"), "features": _b(0), "lakes": _b(0),
                          "layers": (9, (10, [{"block": _s("minecraft:air"), "height": _i(1)}])),
                          "structure_overrides": (9, (8, []))})})}
    nether = {"type": _s("minecraft:the_nether"), "generator": (10, {
        "type": _s("minecraft:noise"), "settings": _s("minecraft:nether"),
        "biome_source": (10, {"type": _s("minecraft:multi_noise"), "preset": _s("minecraft:nether")})})}
    end = {"type": _s("minecraft:the_end"), "generator": (10, {
        "type": _s("minecraft:noise"), "settings": _s("minecraft:end"),
        "biome_source": (10, {"type": _s("minecraft:the_end")})})}
    return nbtio.dumps({
        "DataVersion": _i(DV),
        "data": (10, {"seed": _l(20261216), "generate_structures": _b(0), "bonus_chest": _b(0),
                      "dimensions": (10, {"minecraft:overworld": (10, ow), "minecraft:the_nether": (10, nether),
                                          "minecraft:the_end": (10, end)})}),
    })


def write_zip(path, folder, dp_file, dp_bytes):
    """TINP_world.zip (folder TINP_World, ASCII so every unzip tool keeps the name): <folder>/level.dat, <folder>/data/minecraft/world_gen_settings.dat, <folder>/datapacks/<dp_file>."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{folder}/level.dat", level_dat(folder, dp_file))
        z.writestr(f"{folder}/data/minecraft/world_gen_settings.dat", world_gen_settings())
        z.writestr(f"{folder}/datapacks/{dp_file}", dp_bytes)
