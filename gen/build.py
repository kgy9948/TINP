"""Build There Is No Player datapack + resource pack.  python3 build.py"""
import os, sys, time, zipfile
sys.path.insert(0, os.path.dirname(__file__))
from pack import Pack, NS, TITLE, SUBTITLE, VERSION, DP_FORMAT
import dp_core, dp_modes, dp_skills, dp_items, maps, maps_more, rp, extra
import noadv  # vanilla advancements off (2026-12-14)
import dp_augs  # augments (2026-12-14)
import gimmicks  # map gimmicks: destructible walls, barrels, jump pads (2026-12-15)

OUT = os.path.join(os.path.dirname(__file__), "..", "out")


def map_sources():
    """(generator, index, theme) for every map in k order (k = position + 1). Also used by lists_xlsx.py.
    New maps are appended so the older numbers (k) stay. 2026-12-16: small / medium / large maps come from arena2
    (every map its own design, in the old slots)."""
    import arena2
    for i, th in enumerate(arena2.MED_A):
        yield arena2.gen_medium, i, th
    for gen, themes, i0 in ((arena2.gen_small, arena2.SMALL_A, 0), (maps_more.gen_br, maps_more.BR, 0),
                            (arena2.gen_small, arena2.SMALL_B, 0),
                            (maps_more.gen_br, maps_more.BR2, len(maps_more.BR)),
                            # 2026-12-15: more maps
                            (arena2.gen_small, arena2.SMALL_C, 0),
                            (arena2.gen_medium, arena2.MED_B, 0),
                            (arena2.gen_large, arena2.LARGE, 0),
                            (maps_more.gen_br, maps_more.BR3, len(maps_more.BR) + len(maps_more.BR2)),
                            # 2026-12-24: tactical medium maps (돌파전 · 스킬 돌파전 · 섬멸전 only)
                            (arena2.gen_tactical, arena2.TAC, 0)):
        for i, th in enumerate(themes, i0):
            yield gen, i, th


def main():
    t0 = time.time()
    dp = Pack(os.path.join(OUT, "datapack"))
    dp.json("pack.mcmeta", {"pack": {"description": [{"text": TITLE + " ", "color": "aqua", "bold": True},
                                                    {"text": f"{SUBTITLE} · v{VERSION} · Java 26.3", "color": "gray"}],
                                    "min_format": DP_FORMAT, "max_format": DP_FORMAT}})
    # 2026-12-16 (user request): the user's logo (dark version) is the data pack icon
    dp.raw("pack.png", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "pack_datapack.png"), "rb").read())
    # void overworld (new worlds only) + flat
    void_ow = {"type": "minecraft:overworld",
               "generator": {"type": "minecraft:flat", "settings": {"biome": "minecraft:the_void", "features": False,
                             "lakes": False, "layers": [{"block": "minecraft:air", "height": 1}], "structure_overrides": []}}}
    dp.json("data/minecraft/dimension/overworld.json", void_ow)
    # 2026-12-16 (user request: "세계 유형을 무조건 완전한 평지 - 공허로 고정"): with the pack picked in the Create World
    # screen (Data Packs), every world type is the void flat world and the World Type button only offers Superflat;
    # the Superflat "Customize" list only shows The Void (the dimension file above still wins over a custom layer list).
    nether = {"type": "minecraft:the_nether", "generator": {"type": "minecraft:noise", "biome_source": {
        "type": "minecraft:multi_noise", "preset": "minecraft:nether"}, "settings": "minecraft:nether"}}
    end = {"type": "minecraft:the_end", "generator": {"type": "minecraft:noise", "biome_source": {"type": "minecraft:the_end"},
                                                      "settings": "minecraft:end"}}
    for wp in ("normal", "flat", "large_biomes", "amplified", "single_biome_surface"):
        dp.json(f"data/minecraft/worldgen/world_preset/{wp}.json",
                {"dimensions": {"minecraft:overworld": void_ow, "minecraft:the_end": end, "minecraft:the_nether": nether}})
    for tg in ("normal", "extended"):
        dp.json(f"data/minecraft/tags/worldgen/world_preset/{tg}.json", {"replace": True, "values": ["minecraft:flat"]})
    dp.json("data/minecraft/tags/worldgen/flat_level_generator_preset/visible.json",
            {"replace": True, "values": ["minecraft:the_void"]})
    # maps
    metas = []
    for gen, i, th in map_sources():
        g, meta = gen(i, th)
        metas.append(meta)
        k = len(metas)
        for (a, b), data in g.tiles().items():
            dp.raw(f"data/{NS}/structure/m{k}/t{a}_{b}.nbt", data)
    dp_core.build(dp)
    dp_modes.build(dp, metas)
    dp_skills.build(dp)
    dp_items.build(dp)
    dp_augs.build(dp)
    gimmicks.build(dp)
    noadv.build(dp)
    rpk = Pack(os.path.join(OUT, "resourcepack"))
    rp.build(rpk, dp.lang)
    dp.write()
    rpk.write()
    for name, pk in (("There Is No Player_datapack.zip", dp), ("There Is No Player_resourcepack.zip", rpk)):
        zp = os.path.join(OUT, name)
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
            for rel in sorted(pk.files):
                z.write(os.path.join(pk.root, rel), rel)
        print(name, round(os.path.getsize(zp) / 1e6, 2), "MB", len(pk.files), "files")
    for name, n in extra.build(OUT, metas):
        print(name, n, "files")
    # editions from the same run: merged (out/one), English (out/en), locator bar (out/wp) — gen/variants.py
    import variants as _ed
    _ed.make_all(OUT)
    print("functions:", sum(1 for k in dp.files if k.endswith(".mcfunction")), "lang keys:", len(dp.lang),
          "time:", round(time.time() - t0, 1), "s")
    # 2026-12-25: first-person arm check (overlaps, crossing, floating forearm ends) - prints the counts
    import armcheck
    armcheck.report()


# 2026-12-14: Java 26.4 copies of every zip in out/26.4/ (same content, 26.4 pack formats in pack.mcmeta).
# The generator is the same for both versions; the 26.3 zips stay in out/.
VARIANTS = {"26.4": {"dp": 129, "rp": 104}}


def variants():
    import json, re
    for ver, fm in VARIANTS.items():
      for sub in ("", "one", "en", "wp"):
        sd = os.path.join(OUT, sub) if sub else OUT
        vd = os.path.join(OUT, ver, sub) if sub else os.path.join(OUT, ver)
        os.makedirs(vd, exist_ok=True)
        for name in sorted(os.listdir(sd)):
            if not name.endswith(".zip"):
                continue
            kind = "rp" if "resourcepack" in name else "dp"
            src = os.path.join(sd, name)
            with zipfile.ZipFile(src) as zi, zipfile.ZipFile(os.path.join(vd, name), "w", zipfile.ZIP_DEFLATED) as zo:
                for it in zi.infolist():
                    data = zi.read(it.filename)
                    if it.filename == "pack.mcmeta":
                        m = json.loads(data.decode("utf-8"))
                        m["pack"]["min_format"] = m["pack"]["max_format"] = fm[kind]
                        txt = json.dumps(m, ensure_ascii=False, indent=1).replace("Java 26.3", "Java " + ver)
                        data = txt.encode("utf-8")
                    zo.writestr(it, data)
        print("variant", ver, "->", vd)


if __name__ == "__main__":
    main()
