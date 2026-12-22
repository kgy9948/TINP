"""Quick-play small maps (96 x 96, 7 maps) and battle royale maps (512 x 512, 3 maps).

Added 2026-12-13. Each map kind has its own origin so building one never has to clear another:
  medium  (1000, 64, 1000)  160   maps.py
  quick   ( 500, 64, 1000)   96   here
  br      (2000, 64, 2000)  512   here (forceloaded only while it is being built)
Every map gets the invisible light grid from maps.add_lights.
"""
import math
import random

import numpy as np

from maps import Grid, add_lights, AY, pick_caps, caps_snbt, walk_mask, reach, _gim_snbt, _gs_snbt

QX, QZ, QS = 500, 1000, 64          # 2026-12-15: small maps 96 -> 64
BX, BZ, BS = 2000, 2000, 512
H = 32

# key, ko, en, layout, ground, ground2, path, wall, wall2, roof, trim, crate, accent, env(biome, time, weather)
QUICK = [
    ("yard", "컨테이너 야적장", "Container Yard", "yard", "gray_concrete", "stone", "smooth_stone", "light_gray_concrete",
     "blue_terracotta", "gray_concrete", "yellow_concrete", "spruce_planks", "orange_concrete", ("beach", 6000, "clear")),
    ("garage", "지하 주차장", "Underground Garage", "garage", "polished_andesite", "gray_concrete", "yellow_concrete",
     "light_gray_concrete", "gray_concrete", "smooth_stone", "yellow_concrete", "iron_block", "white_concrete", ("plains", 6000, "clear")),
    ("colosseum", "투기장", "Colosseum", "ring", "sand", "smooth_sandstone", "cut_sandstone", "sandstone", "cut_sandstone",
     "smooth_sandstone", "chiseled_sandstone", "barrel", "red_terracotta", ("desert", 5000, "clear")),
    ("hamlet", "작은 마을", "Hamlet", "town", "grass_block", "moss_block", "dirt_path", "oak_planks", "stripped_oak_log",
     "spruce_planks", "oak_log", "barrel", "red_terracotta", ("meadow", 1000, "clear")),
    ("lab", "비밀 연구소", "Black Lab", "rooms", "white_concrete", "light_gray_concrete", "smooth_quartz", "quartz_bricks",
     "light_blue_terracotta", "smooth_quartz", "cyan_concrete", "iron_block", "lime_concrete", ("plains", 18000, "clear")),
    ("ruins", "사막 유적", "Sun Ruins", "ruins", "sand", "sandstone", "cut_sandstone", "sandstone", "chiseled_sandstone",
     "smooth_sandstone", "orange_terracotta", "barrel", "orange_terracotta", ("desert", 9000, "clear")),
    ("frost", "얼어붙은 호수", "Frozen Lake", "town", "snow_block", "packed_ice", "packed_ice", "spruce_planks", "stripped_spruce_log",
     "dark_oak_planks", "spruce_log", "spruce_planks", "red_concrete", ("snowy_plains", 3000, "rain")),
]

# v0.5: appended after the battle royale maps so the older map numbers (k) stay the same
QUICK2 = [
    ("maze", "생울타리 미로", "Hedge Maze", "maze", "grass_block", "moss_block", "dirt_path", "oak_leaves", "stone_bricks",
     "spruce_planks", "mossy_stone_bricks", "barrel", "red_terracotta", ("flower_forest", 6000, "clear")),
    ("pillars", "기둥 신전", "Pillar Temple", "pillars", "smooth_quartz", "quartz_bricks", "chiseled_quartz_block", "quartz_pillar",
     "polished_blackstone_bricks", "smooth_quartz", "gold_block", "polished_blackstone", "cyan_terracotta", ("plains", 8000, "clear")),
    ("trench", "참호 전선", "Trench Line", "trench", "coarse_dirt", "podzol", "mud_bricks", "packed_mud", "spruce_planks",
     "spruce_planks", "spruce_log", "barrel", "green_terracotta", ("plains", 11000, "rain")),
    ("downtown", "도심 블록", "Downtown", "town", "gray_concrete", "light_gray_concrete", "black_concrete", "bricks",
     "light_gray_concrete", "gray_concrete", "polished_andesite", "iron_block", "yellow_concrete", ("plains", 13000, "clear")),
    ("jtemple", "밀림 유적", "Jungle Ruins", "ruins", "grass_block", "moss_block", "mossy_cobblestone", "mossy_stone_bricks",
     "cracked_stone_bricks", "mossy_cobblestone", "chiseled_stone_bricks", "jungle_log", "lime_terracotta", ("jungle", 6000, "rain")),
]

BR = [
    ("isle", "잊힌 섬", "Forgotten Isle", "grass_block", "moss_block", "dirt_path", "stone", "oak_planks", "stone_bricks",
     "spruce_planks", "oak_log", "oak", "white_terracotta", ("plains", 5000, "clear")),
    ("dustbowl", "먼지 평원", "Dust Bowl", "red_sand", "terracotta", "smooth_red_sandstone", "red_sandstone", "orange_terracotta",
     "cut_red_sandstone", "spruce_planks", "spruce_log", "dead", "yellow_terracotta", ("badlands", 7000, "clear")),
    ("tundra", "동토 기지", "Tundra Base", "snow_block", "white_concrete_powder", "packed_ice", "stone", "white_concrete", "light_gray_concrete",
     "spruce_planks", "red_concrete", "spruce", "light_blue_terracotta", ("snowy_taiga", 4000, "clear")),
]
# v0.5: new battle royale maps reuse the terrain and landmarks of an existing one (BR_BASE) with their own palette
BR2 = [
    ("archipelago", "열대 군도", "Tropic Archipelago", "grass_block", "podzol", "dirt_path", "mossy_stone_bricks", "jungle_planks",
     "mossy_cobblestone", "jungle_planks", "jungle_log", "jungle", "lime_terracotta", ("jungle", 6000, "rain")),
    ("autumn", "가을 협곡", "Autumn Canyon", "coarse_dirt", "podzol", "dirt_path", "stone_bricks", "spruce_planks",
     "dark_oak_planks", "dark_oak_log", "spruce_log", "spruce", "orange_terracotta", ("savanna", 7000, "clear")),
]
# 2026-12-15 (user request: more maps): 4 small, 3 huge, appended so the older numbers stay
QUICK3 = [
    ("depot", "부둣가 창고", "Dockside Depot", "yard", "spruce_planks", "stone", "smooth_stone", "dark_oak_planks",
     "cyan_terracotta", "spruce_planks", "yellow_concrete", "barrel", "red_concrete", ("beach", 21000, "clear")),
    ("office", "사무실 층", "Office Floor", "rooms", "light_gray_concrete", "white_concrete", "polished_andesite", "white_concrete",
     "light_gray_concrete", "smooth_stone", "cyan_concrete", "oak_planks", "blue_concrete", ("plains", 6000, "clear")),
    ("bamboo", "대나무 정원", "Bamboo Garden", "maze", "grass_block", "moss_block", "dirt_path", "bamboo_block", "stripped_bamboo_block",
     "bamboo_planks", "green_terracotta", "barrel", "lime_concrete", ("bamboo_jungle", 4000, "clear")),
    ("market", "야시장", "Night Market", "town", "stone_bricks", "cobblestone", "smooth_stone", "spruce_planks",
     "red_terracotta", "dark_oak_planks", "red_concrete", "barrel", "yellow_concrete", ("plains", 18000, "clear")),
]
BR3 = [
    ("volcano", "화산 고원", "Volcanic Highland", "blackstone", "basalt", "polished_blackstone", "polished_blackstone_bricks",
     "dark_oak_planks", "deepslate_tiles", "crimson_planks", "dark_oak_log", "dead", "red_terracotta", ("badlands", 14000, "clear")),
    ("swamp", "안개 늪", "Misty Swamp", "grass_block", "mud", "dirt_path", "mossy_stone_bricks", "mangrove_planks",
     "mud_bricks", "mangrove_planks", "mangrove_log", "oak", "green_terracotta", ("swamp", 23000, "rain")),
    # 2026-12-16 map redesign: was "glacier" (a second ice map) -> giant mushroom forest on the tundra terrain
    ("mushroom", "버섯 숲", "Mushroom Wilds", "mycelium", "podzol", "dirt_path", "mossy_cobblestone", "dark_oak_planks",
     "mossy_stone_bricks", "spruce_planks", "dark_oak_log", "mushroom", "purple_terracotta", ("mushroom_fields", 13000, "clear")),
]
BR_BASE = {"archipelago": "isle", "autumn": "dustbowl", "volcano": "dustbowl", "swamp": "isle", "mushroom": "tundra"}
# map events (gimmicks.EVENTS): every huge map has its own, some large maps too
EV_OF = {}       # 2026-12-16: events come from gimmicks.PLAN_BR


class B:
    """Grid + palette + rng with the shared structure pieces."""

    def __init__(self, size, seed, pal):
        self.g = Grid(size, H, size)
        self.n = size
        self.r = random.Random(seed)
        self.occ = np.zeros((size, size), dtype=bool)
        self.P = {k: (self.g.b(v) if v else 0) for k, v in pal.items()}

    def reserve(self, x1, z1, x2, z2):
        self.occ[max(x1, 0):min(x2, self.n - 1) + 1, max(z1, 0):min(z2, self.n - 1) + 1] = True

    def free(self, x1, z1, x2, z2):
        if x1 < 2 or z1 < 2 or x2 > self.n - 3 or z2 > self.n - 3:
            return False
        return not self.occ[x1:x2 + 1, z1:z2 + 1].any()

    def ground(self, patches):
        g, P, r = self.g, self.P, self.r
        g.fill(0, 0, 0, self.n - 1, 0, self.n - 1, P["ground"])
        for _ in range(patches):
            x, z, rad = r.randrange(self.n), r.randrange(self.n), r.randrange(2, 6)
            g.fill(x - rad, 0, z - rad, x + rad, 0, z + rad, P["ground2"])

    def outer(self, h=8):
        n, g, P = self.n, self.g, self.P
        for x1, z1, x2, z2 in [(0, 0, n - 1, 0), (0, n - 1, n - 1, n - 1), (0, 0, 0, n - 1), (n - 1, 0, n - 1, n - 1)]:
            g.fill(x1, 1, z1, x2, h, z2, P["wall2"])
            g.fill(x1, h + 1, z1, x2, h + 1, z2, P["trim"])

    def building(self, x1, z1, x2, z2, floors=1, doors=("n", "s", "e", "w")):
        g, P, r = self.g, self.P, self.r
        h = 5 * floors
        g.fill(x1, 1, z1, x2, h, z2, P["wall"])
        g.fill(x1 + 1, 1, z1 + 1, x2 - 1, h, z2 - 1, 0)
        g.fill(x1, h + 1, z1, x2, h + 1, z2, P["roof"])
        g.fill(x1, 4, z1, x2, 4, z2, P["wall2"])
        g.fill(x1 + 1, 4, z1 + 1, x2 - 1, 4, z2 - 1, 0)
        st = g.b("oak_stairs" if "oak" in str(g.pal[P["wall"]][0]) else "stone_brick_stairs",
                 facing="east", half="bottom", shape="straight", waterlogged="false")
        for f in range(1, floors):
            fy = 5 * f
            g.fill(x1 + 1, fy, z1 + 1, x2 - 1, fy, z2 - 1, P["roof"])
            sx0, sz0 = x1 + 1, z1 + 1
            for i in range(5):
                if i:
                    g.fill(sx0 + i, fy - 4, sz0, sx0 + i, fy - 5 + i, sz0, P["wall"])
                g.set(sx0 + i, fy - 4 + i, sz0, st)
            g.fill(sx0, fy, sz0, sx0 + 4, fy, sz0 + 1, 0)
        for f in range(floors):
            wy = 5 * f + 2
            for x in range(x1 + 2, x2 - 1, 3):
                g.fill(x, wy, z1, x, wy + 1, z1, 0)
                g.fill(x, wy, z2, x, wy + 1, z2, 0)
            for z in range(z1 + 2, z2 - 1, 3):
                g.fill(x1, wy, z, x1, wy + 1, z, 0)
                g.fill(x2, wy, z, x2, wy + 1, z, 0)
        mx, mz = (x1 + x2) // 2, (z1 + z2) // 2
        for d in doors:
            if d == "n": g.fill(mx - 1, 1, z1, mx, 3, z1, 0)
            if d == "s": g.fill(mx - 1, 1, z2, mx, 3, z2, 0)
            if d == "w": g.fill(x1, 1, mz - 1, x1, 3, mz, 0)
            if d == "e": g.fill(x2, 1, mz - 1, x2, 3, mz, 0)
        for _ in range(max(1, (x2 - x1) * (z2 - z1) // 50)):
            cx, cz = r.randint(x1 + 2, x2 - 2), r.randint(z1 + 3, z2 - 2)
            g.set(cx, 1, cz, P["crate"])
        self.reserve(x1 - 1, z1 - 1, x2 + 1, z2 + 1)

    def tree(self, x, z, kind="oak"):
        g = self.g
        if kind == "dead":
            log = g.b("stripped_dark_oak_log", axis="y")
            g.fill(x, 1, z, x, 4, z, log)
            g.set(x + 1, 3, z, log)
            g.set(x - 1, 4, z, log)
            return
        logs = {"oak": "oak_log", "spruce": "spruce_log", "cherry": "cherry_log"}
        leaves = {"oak": "oak_leaves", "spruce": "spruce_leaves", "cherry": "cherry_leaves"}
        log = g.b(logs[kind], axis="y")
        leaf = g.b(leaves[kind], persistent="true", distance="1", waterlogged="false")
        if kind == "spruce":
            g.fill(x, 1, z, x, 7, z, log)
            for y, rad in ((3, 2), (4, 2), (5, 1), (6, 1), (7, 0)):
                g.fill(x - rad, y, z - rad, x + rad, y, z + rad, leaf)
                g.set(x, y, z, log)
            g.set(x, 8, z, leaf)
        else:
            g.fill(x, 1, z, x, 4, z, log)
            g.fill(x - 2, 4, z - 2, x + 2, 5, z + 2, leaf)
            g.fill(x - 1, 6, z - 1, x + 1, 6, z + 1, leaf)
            g.set(x, 4, z, log)
            g.set(x, 5, z, log)

    def rock(self, x, z, big=False):
        g, P, r = self.g, self.P, self.r
        rad = 2 if big else 1
        g.fill(x - rad, 1, z - rad, x + rad, 1 + rad, z + rad, P["ground2"])
        g.fill(x - rad + 1, 2 + rad, z - rad + 1, x + rad - 1, 2 + rad, z + rad - 1, P["ground2"])

    def cover(self, x, z):
        g, P, r = self.g, self.P, self.r
        k = r.random()
        if k < 0.45:
            g.fill(x, 1, z, x + 1, 2, z + 1, P["crate"])
        elif k < 0.7:
            g.set(x, 1, z, P["crate"])
        elif r.random() < 0.5:
            g.fill(x, 1, z, x + 3, 2, z, P["wall2"])
        else:
            g.fill(x, 1, z, x, 2, z + 3, P["wall2"])

    def container(self, x, z, along_x):
        g, r = self.g, self.r
        col = g.b(r.choice(["orange_concrete", "blue_concrete", "red_concrete", "green_concrete", "cyan_concrete", "white_concrete"]))
        if along_x:
            g.fill(x, 1, z, x + 6, 3, z + 2, col)
            if r.random() < 0.35:
                g.fill(x + 1, 4, z, x + 5, 6, z + 2, g.b(r.choice(["blue_concrete", "red_concrete", "gray_concrete"])))
        else:
            g.fill(x, 1, z, x + 2, 3, z + 6, col)
            if r.random() < 0.35:
                g.fill(x, 4, z + 1, x + 2, 6, z + 5, g.b(r.choice(["blue_concrete", "red_concrete", "gray_concrete"])))

    def clear_spot(self, x, z):
        g = self.g
        b = g.get(x, 0, z)
        return b != 0 and g.pal[b][0] != "minecraft:water" and not g.a[x, 1:3, z].any() and reach(g, x, z)

    def spawns(self, n, min_d, lo, hi, tries=20000):
        pts = []
        for _ in range(tries):
            if len(pts) >= n:
                break
            x, z = self.r.randint(lo, hi), self.r.randint(lo, hi)
            if not self.clear_spot(x, z) or self.g.a[x - 1:x + 2, 1:3, z - 1:z + 2].any():
                continue
            if all((x - a) ** 2 + (z - b) ** 2 >= min_d * min_d for a, b in pts):
                pts.append((x, z))
        return pts


def _pal(t, keys):
    return dict(zip(keys, t))


# ====================================================================== quick (96)
QKEYS = ("ground", "ground2", "path", "wall", "wall2", "roof", "trim", "crate", "accent")


def gen_quick(idx, th):
    key, ko, en, layout = th[:4]
    env = th[-1]
    b = B(QS, 5000 + idx, _pal(th[4:13], QKEYS))
    g, P, r, n = b.g, b.P, b.r, QS
    a2 = (n / 96) ** 2                  # the layouts were drawn for 96: counts follow the area
    b.ground(40)
    b.outer(7)
    c = n // 2
    if layout == "yard":
        g.fill(4, 0, c - 2, n - 5, 0, c + 1, P["path"])
        g.fill(c - 2, 0, 4, c + 1, 0, n - 5, P["path"])
        for gx in range(8, n - 12, 12):
            for gz in range(8, n - 12, 12):
                if abs(gx + 3 - c) < 6 and abs(gz + 3 - c) < 6:
                    continue
                if r.random() < 0.8:
                    b.container(gx + r.randint(0, 2), gz + r.randint(0, 2), r.random() < 0.5)
        # crane tower in the middle
        g.fill(c - 2, 1, c - 2, c + 1, 9, c + 1, P["trim"])
        g.fill(c - 1, 1, c - 1, c, 8, c, 0)
        g.fill(c - 1, 1, c - 2, c, 3, c - 2, 0)
        lad = g.b("ladder", facing="south", waterlogged="false")
        g.fill(c - 1, 1, c - 1, c - 1, 9, c - 1, lad)
        g.fill(c - 3, 10, c - 3, c + 2, 10, c + 2, P["trim"])
        g.fill(c - 2, 10, c - 2, c + 1, 10, c + 1, P["roof"])
        g.set(c - 1, 10, c - 1, 0)
    elif layout == "garage":
        # one big room with a concrete ceiling, pillars, parked cars and ramps to a mezzanine
        g.fill(1, 6, 1, n - 2, 6, n - 2, P["roof"])
        for x in range(8, n - 4, 10):
            for z in range(8, n - 4, 10):
                g.fill(x, 1, z, x + 1, 5, z + 1, P["wall"])
                g.fill(x, 1, z, x + 1, 1, z + 1, P["trim"])
        for z in range(12, n - 8, 10):
            g.fill(4, 0, z, n - 5, 0, z, P["path"])
        cols = ["red_concrete", "blue_concrete", "white_concrete", "black_concrete", "gray_concrete"]
        for _ in range(int(26 * a2)):
            x, z = r.randint(5, n - 10), r.randint(5, n - 8)
            if g.a[x - 1:x + 6, 1:3, z - 1:z + 4].any():
                continue
            col = g.b(r.choice(cols))
            g.fill(x, 1, z, x + 4, 1, z + 2, col)
            g.fill(x + 1, 2, z, x + 3, 2, z + 2, g.b("black_stained_glass") if r.random() < 0.5 else col)
        for x0 in (12, n - 30):
            g.fill(x0, 1, c - 3, x0 + 17, 1, c + 2, P["wall2"])
            g.fill(x0, 2, c - 3, x0 + 17, 2, c + 2, 0)
            st = g.b("stone_brick_stairs", facing="east", half="bottom", shape="straight", waterlogged="false")
            g.set(x0 - 1, 1, c - 3, st)
            g.set(x0 - 1, 1, c - 2, st)
    elif layout == "ring":
        for x in range(n):
            for z in range(n):
                d = ((x - c) ** 2 + (z - c) ** 2) ** 0.5
                if d > n * 0.48:
                    g.fill(x, 1, z, x, 7, z, P["wall"])
                elif n * 0.458 <= d <= n * 0.48:
                    g.fill(x, 1, z, x, 4, z, P["wall2"])
                if 6 <= d <= 7 and (x + z) % 5:
                    g.fill(x, 1, z, x, 3, z, P["wall"])
                if n * 0.24 <= d <= n * 0.25:
                    g.set(x, 0, z, P["accent"])
        for i in range(12):
            a = i * math.pi / 6
            px, pz = int(c + n * 0.29 * math.cos(a)), int(c + n * 0.29 * math.sin(a))
            g.fill(px - 1, 1, pz - 1, px + 1, 6, pz + 1, P["trim"])
            g.fill(px - 1, 7, pz - 1, px + 1, 7, pz + 1, P["roof"])
        for i in range(8):
            a = i * math.pi / 4 + 0.4
            px, pz = int(c + n * 0.167 * math.cos(a)), int(c + n * 0.167 * math.sin(a))
            b.cover(px, pz)
        g.fill(c - 2, 1, c - 2, c + 1, 1, c + 1, P["trim"])
    elif layout == "town":
        g.fill(4, 0, c - 2, n - 5, 0, c + 1, P["path"])
        g.fill(c - 2, 0, 4, c + 1, 0, n - 5, P["path"])
        b.reserve(0, c - 4, n - 1, c + 3)
        b.reserve(c - 4, 0, c + 3, n - 1)
        placed = 0
        for _ in range(800):
            if placed >= max(4, int(12 * a2)):
                break
            w, d = r.randint(7, 11), r.randint(7, 10)
            x1, z1 = r.randint(4, n - 6 - w), r.randint(4, n - 6 - d)
            if not b.free(x1 - 2, z1 - 2, x1 + w + 2, z1 + d + 2):
                continue
            b.building(x1, z1, x1 + w, z1 + d, 2 if r.random() < 0.3 else 1, r.sample(["n", "s", "e", "w"], r.randint(2, 3)))
            placed += 1
        tk = "spruce" if key == "frost" else "oak"
        for _ in range(int(30 * a2)):
            x, z = r.randint(6, n - 7), r.randint(6, n - 7)
            if b.free(x - 3, z - 3, x + 3, z + 3):
                b.tree(x, z, tk)
                b.reserve(x - 2, z - 2, x + 2, z + 2)
        g.fill(c - 3, 1, c - 3, c + 2, 1, c + 2, P["trim"])
        g.fill(c - 2, 1, c - 2, c + 1, 1, c + 1, P["accent"])
    elif layout == "rooms":
        g.fill(1, 6, 1, n - 2, 6, n - 2, P["roof"])
        step = 16
        for x in range(1, n - 1, step):
            g.fill(x, 1, 1, x, 5, n - 2, P["wall"])
        for z in range(1, n - 1, step):
            g.fill(1, 1, z, n - 2, 5, z, P["wall"])
        for x in range(1, n - 1, step):
            for z in range(1, n - 1, step):
                # doors in both walls of every cell
                g.fill(x, 1, z + 7, x, 3, z + 9, 0)
                g.fill(x + 7, 1, z, x + 9, 3, z, 0)
                if r.random() < 0.6:
                    g.fill(x + 4, 1, z + 4, x + 11, 2, z + 4, P["crate"])
                if r.random() < 0.5:
                    g.fill(x + 3, 1, z + 11, x + 4, 2, z + 12, P["trim"])
                g.fill(x + 6, 0, z + 6, x + 10, 0, z + 10, P["accent"] if r.random() < 0.3 else P["ground2"])
        b.outer(7)
        glass = g.b("light_blue_stained_glass")
        for x in range(1 + step, n - 1, step):
            for z in range(1, n - 1, 4):
                if g.get(x, 2, z):
                    g.set(x, 2, z, glass)
    elif layout == "ruins":
        for _ in range(int(50 * a2)):
            x, z = r.randint(6, n - 10), r.randint(6, n - 10)
            ln = r.randint(4, 10)
            hgt = r.randint(2, 5)
            if r.random() < 0.5:
                for i in range(ln):
                    g.fill(x + i, 1, z, x + i, max(1, hgt - r.randint(0, 2)), z, P["wall"])
            else:
                for i in range(ln):
                    g.fill(x, 1, z + i, x, max(1, hgt - r.randint(0, 2)), z + i, P["wall"])
        for _ in range(int(18 * a2)):
            x, z = r.randint(6, n - 7), r.randint(6, n - 7)
            g.fill(x, 1, z, x, r.randint(3, 7), z, P["wall2"])
        # sunken plaza with a temple in the middle
        g.fill(c - 9, 1, c - 9, c + 8, 6, c + 8, 0)
        b.building(c - 6, c - 6, c + 5, c + 5, 1)
        g.fill(c - 6, 7, c - 6, c + 5, 7, c + 5, P["trim"])
        g.fill(c - 9, 0, c - 9, c + 8, 0, c - 8, P["accent"])
    elif layout == "maze":
        # hedge maze on an 8-block cell grid (depth-first), then extra openings so it plays like an arena
        cs, lo = 8, 8
        m = (n - 2 * lo) // cs
        hedge = g.b("oak_leaves", persistent="true", distance="1", waterlogged="false")
        for i in range(m + 1):
            g.fill(lo + i * cs, 1, lo, lo + i * cs, 3, lo + m * cs, hedge)
            g.fill(lo, 1, lo + i * cs, lo + m * cs, 3, lo + i * cs, hedge)
        seen, stack = {(0, 0)}, [(0, 0)]
        while stack:
            cx_, cz_ = stack[-1]
            nb = [(cx_ + dx, cz_ + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
                  if 0 <= cx_ + dx < m and 0 <= cz_ + dz < m and (cx_ + dx, cz_ + dz) not in seen]
            if not nb:
                stack.pop()
                continue
            nx_, nz_ = r.choice(nb)
            wx_, wz_ = lo + max(cx_, nx_) * cs if nx_ != cx_ else None, lo + max(cz_, nz_) * cs if nz_ != cz_ else None
            if wx_ is not None:
                g.fill(wx_, 1, lo + cz_ * cs + 2, wx_, 3, lo + cz_ * cs + cs - 2, 0)
            else:
                g.fill(lo + cx_ * cs + 2, 1, wz_, lo + cx_ * cs + cs - 2, 3, wz_, 0)
            seen.add((nx_, nz_))
            stack.append((nx_, nz_))
        for _ in range(m * 2):
            i, j = r.randint(1, m - 1), r.randint(0, m - 1)
            if r.random() < 0.5:
                g.fill(lo + i * cs, 1, lo + j * cs + 3, lo + i * cs, 3, lo + j * cs + 5, 0)
            else:
                g.fill(lo + j * cs + 3, 1, lo + i * cs, lo + j * cs + 5, 3, lo + i * cs, 0)
        # 2026-12-15: gates in the outer hedge ring (it had none, so the strip between it and the map wall was
        # sealed off and spawns there could not get into the maze)
        for k in (1, m // 2, m - 2):
            a0 = lo + k * cs + 3
            for edge in (lo, lo + m * cs):
                g.fill(edge, 1, a0, edge, 3, a0 + 2, 0)
                g.fill(a0, 1, edge, a0 + 2, 3, edge, 0)
        # open plaza with a fountain-like plinth in the middle and a stone watch post in each corner
        g.fill(c - 8, 1, c - 8, c + 7, 3, c + 7, 0)
        g.fill(c - 8, 0, c - 8, c + 7, 0, c + 7, P["path"])
        g.fill(c - 2, 1, c - 2, c + 1, 1, c + 1, P["wall2"])
        g.fill(c - 1, 1, c - 1, c, 2, c, P["trim"])
        for px, pz in ((lo + 2, lo + 2), (n - lo - 4, lo + 2), (lo + 2, n - lo - 4), (n - lo - 4, n - lo - 4)):
            g.fill(px, 1, pz, px + 1, 4, pz + 1, P["wall2"])
        b.reserve(0, 0, n - 1, n - 1)
    elif layout == "pillars":
        # temple floor: a forest of pillars, low walls between some, a raised altar in the centre with steps
        for x in range(12, n - 10, 9):
            for z in range(12, n - 10, 9):
                if abs(x - c) < 9 and abs(z - c) < 9:
                    continue
                g.fill(x, 1, z, x + 1, 7, z + 1, P["wall"])
                g.fill(x - 1, 8, z - 1, x + 2, 8, z + 2, P["trim"])
                if r.random() < 0.35:
                    if r.random() < 0.5:
                        g.fill(x + 2, 1, z, x + 7, 2, z, P["wall2"])
                    else:
                        g.fill(x, 1, z + 2, x, 2, z + 7, P["wall2"])
        g.fill(c - 7, 1, c - 7, c + 6, 1, c + 6, P["wall2"])
        g.fill(c - 5, 2, c - 5, c + 4, 2, c + 4, P["wall2"])
        g.fill(c - 2, 3, c - 2, c + 1, 3, c + 1, P["trim"])
        for d, (fx, fz) in (("south", (0, 1)), ("north", (0, -1)), ("east", (1, 0)), ("west", (-1, 0))):
            st = g.b("quartz_stairs", facing={"south": "north", "north": "south", "east": "west", "west": "east"}[d],
                     half="bottom", shape="straight", waterlogged="false")
            for k in (-1, 0):
                if fx:
                    g.set(c + (7 if fx > 0 else -8), 1, c + k, st)
                    g.set(c + (5 if fx > 0 else -6), 2, c + k, st)
                else:
                    g.set(c + k, 1, c + (7 if fz > 0 else -8), st)
                    g.set(c + k, 2, c + (5 if fz > 0 else -6), st)
        g.fill(c - 8, 0, c - 8, c + 7, 0, c + 7, P["accent"])
    elif layout == "trench":
        # two trench lines (earth berms with firing gaps) facing each other over a muddy no-man's-land
        for zz in (18, n - 20):
            g.fill(6, 1, zz, n - 7, 2, zz + 1, P["wall"])
            for x in range(9, n - 9, 7):
                g.fill(x, 2, zz, x + 1, 2, zz + 1, 0)
            for x in range(14, n - 14, 21):
                g.fill(x, 1, zz, x + 2, 2, zz + 1, 0)
            g.fill(6, 0, zz + (2 if zz < c else -3), n - 7, 0, zz + (3 if zz < c else -2), P["path"])
        for x in (20, c - 4, n - 28):
            for zz in (6, n - 15):
                b.building(x, zz, x + 8, zz + 7, 1, ["s"] if zz < c else ["n"])
        for _ in range(26):
            x, z = r.randint(8, n - 10), r.randint(26, n - 30)
            if not g.a[x - 1:x + 4, 1:3, z - 1:z + 3].any():
                g.fill(x, 1, z, x + 2, 1, z, P["wall2"])
                if r.random() < 0.5:
                    g.set(x + 1, 2, z, P["wall2"])
        for _ in range(10):
            x, z = r.randint(10, n - 12), r.randint(28, n - 32)
            b.tree(x, z, "dead")
    # cover everywhere that is still open
    for _ in range(int(70 * a2)):
        x, z = r.randint(5, n - 7), r.randint(5, n - 7)
        if layout in ("garage", "rooms", "maze") and r.random() < 0.5:
            continue
        if not g.a[x - 1:x + 3, 1:4, z - 1:z + 3].any():
            b.cover(x, z)
    walk_mask(g)
    ffa = b.spawns(12, 12, 4, n - 5)
    drops = b.spawns(8, 14, 5, n - 6)
    meta = dict(key=key, ko=ko, en=en, kind="q", ox=QX, oz=QZ, size=QS, ffa=ffa, env=env, crates=[], drops=drops,
                caps=pick_caps(g, QS, "x", key))
    # map gimmicks (2026-12-15): destructible walls, explosive barrels, jump pads
    import gimmicks
    meta["gim"] = gimmicks.pick(g, QS, key, ffa + meta["caps"], 5, 2, 2)
    gm = meta["gim"]
    gimmicks.place_more(g, QS, key, ffa + meta["caps"] + drops + [(w[0], w[1]) for w in gm["bw"]] + gm["brl"] + gm["jp"], meta)
    add_lights(g)
    g.check_gravity(key)
    return g, meta


# ====================================================================== battle royale (512)
# 2026-12-13: rewritten so the 512 x 512 maps are dense: every theme has its own landmarks (POIs) joined by roads,
# themed terrain (sea + beaches, mesas + canyons, ice cliffs + frozen lakes) and small structures in every
# 17-block cell that is still open. Supply crates (180-250) sit mostly in buildings, some on upper floors,
# roofs and towers, so a crate is (x, y, z) with y counted from the bottom grid layer.
BKEYS = ("ground", "ground2", "path", "wall", "wall2", "roof", "trim", "crate", "treek", "accent")


def _st(wall, band, floor, roof, trim, stairs, pitch=None):
    """Building style: walls, band under each slab, floors, roof slab, corner posts / parapet, inside stairs,
    stairs block of a pitched roof (None = flat roof with a parapet)."""
    return dict(wall=wall, band=band, floor=floor, roof=roof, trim=trim, stairs=stairs, pitch=pitch)


STYLES = {
    # isle
    "cottage": _st("oak_planks", "stripped_oak_log", "spruce_planks", "spruce_planks", "oak_log", "oak_stairs", "spruce_stairs"),
    "stone": _st("stone_bricks", "mossy_stone_bricks", "oak_planks", "dark_oak_planks", "cobblestone", "stone_brick_stairs", "dark_oak_stairs"),
    "white": _st("white_terracotta", "light_blue_terracotta", "birch_planks", "smooth_stone", "stripped_birch_log", "birch_stairs"),
    "dock": _st("spruce_planks", "stripped_spruce_log", "spruce_planks", "dark_oak_planks", "spruce_log", "spruce_stairs"),
    "fort": _st("polished_andesite", "stone_bricks", "smooth_stone", "stone_bricks", "cobblestone", "stone_brick_stairs"),
    # dustbowl
    "adobe": _st("red_sandstone", "orange_terracotta", "smooth_red_sandstone", "cut_red_sandstone", "smooth_red_sandstone", "red_sandstone_stairs"),
    "shack": _st("spruce_planks", "stripped_spruce_log", "oak_planks", "dark_oak_planks", "spruce_log", "spruce_stairs", "dark_oak_stairs"),
    "brick": _st("bricks", "white_terracotta", "spruce_planks", "smooth_stone", "stone_bricks", "brick_stairs"),
    "sand": _st("sandstone", "brown_terracotta", "smooth_sandstone", "cut_sandstone", "chiseled_sandstone", "sandstone_stairs"),
    "barn": _st("red_terracotta", "white_terracotta", "spruce_planks", "dark_oak_planks", "stripped_dark_oak_log", "spruce_stairs", "dark_oak_stairs"),
    # tundra
    "lab": _st("white_concrete", "light_gray_concrete", "polished_andesite", "light_gray_concrete", "gray_concrete", "polished_andesite_stairs"),
    "module": _st("red_concrete", "white_concrete", "smooth_stone", "white_concrete", "light_gray_concrete", "stone_stairs"),
    "cabin": _st("spruce_planks", "stripped_spruce_log", "spruce_planks", "dark_oak_planks", "spruce_log", "spruce_stairs", "dark_oak_stairs"),
    "depot": _st("light_gray_concrete", "yellow_concrete", "gray_concrete", "gray_concrete", "cyan_terracotta", "andesite_stairs"),
}

# per theme: town / filler styles, storage + military style, sandbag + bunker blocks, boulder blocks
THX = {
    "isle": dict(town=("cottage", "stone", "white"), fill=("cottage", "stone", "white", "dock"), store="dock", mil="fort",
                 bag="mud_bricks", bunker="polished_andesite", rocks=("stone", "andesite", "mossy_cobblestone", "cobblestone"),
                 deck="spruce_planks", post="spruce_log"),
    "dustbowl": dict(town=("shack", "adobe", "brick", "sand"), fill=("shack", "adobe", "sand"), store="brick", mil="sand",
                     bag="mud_bricks", bunker="smooth_sandstone", rocks=("terracotta", "red_sandstone", "brown_terracotta", "orange_terracotta"),
                     deck="spruce_planks", post="spruce_log"),
    "tundra": dict(town=("cabin", "module", "lab"), fill=("cabin", "module", "lab", "depot"), store="depot", mil="depot",
                   bag="snow_block", bunker="light_gray_concrete", rocks=("stone", "andesite", "packed_ice", "cobblestone"),
                   deck="spruce_planks", post="spruce_log"),
}

# landmarks per theme: (kind, radius); the first one is the map centre
POIS = {
    "isle": [("town", 48), ("harbor", 40), ("lighthouse", 24), ("fishing", 32), ("fishing", 30), ("jungle", 36),
             ("jungle", 30), ("compound", 34), ("village", 30), ("village", 28), ("village", 28), ("ruins", 30), ("ruins", 26)],
    "dustbowl": [("town", 48), ("depot", 36), ("ranch", 38), ("ranch", 34), ("oil", 40), ("oil", 36), ("gas", 22), ("gas", 22),
                 ("hamlet", 32), ("adobe", 30), ("adobe", 28), ("compound", 34), ("ruins", 28)],
    "tundra": [("base", 58), ("radar", 30), ("radar", 28), ("cabins", 32), ("cabins", 30), ("cabins", 28), ("yard", 38),
               ("compound", 32), ("compound", 30), ("fuel", 26), ("icecamp", 34), ("icecamp", 30), ("ruins", 26)],
}
# 2026-12-16 map redesign: every huge map has its own landmark set (the maps on one terrain base used to share one)
POIS_MAP = {
    "archipelago": [("ruins", 44), ("fishing", 32), ("fishing", 30), ("fishing", 30), ("fishing", 28), ("lighthouse", 24),
                    ("lighthouse", 22), ("jungle", 36), ("jungle", 32), ("jungle", 30), ("village", 26)],
    "swamp": [("jungle", 46), ("ruins", 32), ("ruins", 30), ("ruins", 28), ("ruins", 26), ("village", 28), ("village", 26),
              ("compound", 32), ("fishing", 28)],
    "autumn": [("hamlet", 44), ("ranch", 38), ("ranch", 36), ("ranch", 34), ("hamlet", 30), ("hamlet", 28), ("ruins", 28),
               ("ruins", 26), ("compound", 32), ("gas", 22)],
    "volcano": [("compound", 48), ("oil", 36), ("oil", 34), ("ruins", 32), ("ruins", 30), ("ruins", 28), ("adobe", 28),
                ("adobe", 26), ("gas", 22), ("depot", 34), ("compound", 30)],
    "mushroom": [("town", 46), ("village", 30), ("village", 28), ("village", 28), ("ruins", 30), ("ruins", 28), ("ruins", 26),
                 ("hamlet", 28), ("compound", 30), ("compound", 28)],
}
THX["swamp"] = dict(THX["isle"], town=("stone", "dock"), fill=("stone", "dock", "cottage"), bunker="mossy_stone_bricks",
                    rocks=("mossy_cobblestone", "mud_bricks", "andesite", "stone"), deck="mangrove_planks", post="mangrove_log")
THX["archipelago"] = dict(THX["isle"], town=("white", "cottage"), fill=("white", "cottage", "dock"), deck="jungle_planks", post="jungle_log")
THX["volcano"] = dict(THX["dustbowl"], town=("brick", "sand"), fill=("brick", "shack", "sand"), bunker="polished_blackstone",
                      rocks=("blackstone", "basalt", "tuff", "deepslate"))
THX["autumn"] = dict(THX["dustbowl"], town=("barn", "shack", "brick"), fill=("barn", "shack", "brick"),
                     rocks=("stone", "andesite", "mossy_cobblestone", "coarse_dirt"))
THX["mushroom"] = dict(town=("cottage", "stone"), fill=("cottage", "stone", "dock"), store="dock", mil="fort",
                       bag="mud_bricks", bunker="mossy_stone_bricks", rocks=("mossy_cobblestone", "stone", "andesite", "cobblestone"),
                       deck="dark_oak_planks", post="dark_oak_log")
COASTAL = {"harbor", "lighthouse", "fishing"}
DIRS = {"e": (1, 0), "w": (-1, 0), "s": (0, 1), "n": (0, -1)}
SOFT = ("stairs", "ladder", "rail", "water", "light", "leaves", "fence", "slab", "cactus", "bush", "glass", "wool", "lantern")
# terrain categories (column materials)
T_HILL, T_ROCK, T_MESA, T_CLIFF, T_DRIFT, T_SHORE = 1, 2, 3, 4, 5, 6


def _dist(mask, maxd):
    """Distance (in steps, alternating 4- and 8-neighbour growth) from the True cells, capped at maxd + 1."""
    d = np.full(mask.shape, maxd + 1, np.int16)
    d[mask] = 0
    cur = mask.copy()
    for i in range(1, maxd + 1):
        nx = cur.copy()
        nx[1:, :] |= cur[:-1, :]; nx[:-1, :] |= cur[1:, :]; nx[:, 1:] |= cur[:, :-1]; nx[:, :-1] |= cur[:, 1:]
        if i % 2 == 0:
            nx[1:, 1:] |= cur[:-1, :-1]; nx[:-1, :-1] |= cur[1:, 1:]; nx[1:, :-1] |= cur[:-1, 1:]; nx[:-1, 1:] |= cur[1:, :-1]
        d[nx & ~cur] = i
        cur = nx
    return d


class Royale(B):
    """One battle royale map: terrain masks, landmarks, roads, filler structures, crates."""

    def __init__(self, idx, th):
        key = BR_BASE.get(th[0], th[0])
        pal = _pal(th[3:13], BKEYS)
        self.treek = pal.pop("treek")
        super().__init__(BS, 9000 + idx, pal)
        n = self.n
        self.mkey = th[0]
        self.key, self.X = key, THX.get(th[0], THX[key])
        self.hm = np.zeros((n, n), np.int16)      # surface height of each column (0 = plain ground)
        self.cat = np.zeros((n, n), np.uint8)     # terrain category for the column material
        self.wet = np.zeros((n, n), bool)         # water at y=1 (isle sea / ponds)
        self.shore = np.zeros((n, n), bool)       # raised beach (surface y=1) around the water
        self.lake = np.zeros((n, n), bool)        # frozen lake surface (tundra)
        self.road = np.zeros((n, n), bool)
        self.dsea = np.full((n, n), 999, np.int16)
        self.main = np.ones((n, n), bool)         # main island (isle)
        self.cands = []
        self.blobs = []                           # (kind, cx, cz, top) of mesas / cliffs for ramps and lookouts
        self.npr = np.random.default_rng(9000 + idx)

    # ------------------------------------------------------------ small helpers
    def blk(self, name, **pr):
        return self.g.b(name, **pr)

    def stair(self, name, facing, half="bottom"):
        return self.g.b(name, facing=facing, half=half, shape="straight", waterlogged="false")

    def ladder(self, facing):
        return self.g.b("ladder", facing=facing, waterlogged="false")

    def leaves(self, name):
        return self.g.b(name, persistent="true", distance="1", waterlogged="false")

    def log(self, name, axis="y"):
        return self.g.b(name, axis=axis)

    def barrel(self):
        return self.g.b("barrel", facing="up", open="false")

    def cr(self, x, y, z):
        self.cands.append((x, y, z))

    def ring(self, x1, z1, x2, z2, y1, y2, blk):
        g = self.g
        g.fill(x1, y1, z1, x2, y2, z1, blk)
        g.fill(x1, y1, z2, x2, y2, z2, blk)
        g.fill(x1, y1, z1, x1, y2, z2, blk)
        g.fill(x2, y1, z1, x2, y2, z2, blk)

    def empty(self, x1, y1, z1, x2, y2, z2):
        if x1 < 1 or z1 < 1 or x2 > self.n - 2 or z2 > self.n - 2:
            return False
        return not self.g.a[x1:x2 + 1, y1:y2 + 1, z1:z2 + 1].any()

    def in_disc(self, cx, cz, rad, x1, z1, x2, z2):
        return all((x - cx) ** 2 + (z - cz) ** 2 <= rad * rad for x in (x1, x2) for z in (z1, z2))

    def spot(self, cx, cz, rad, w, d, m=2, tries=80):
        """A free w x d rectangle (x1, z1) inside the disc, or None."""
        r = self.r
        for _ in range(tries):
            x1 = cx + r.randint(-rad, max(-rad, rad - w))
            z1 = cz + r.randint(-rad, max(-rad, rad - d))
            x2, z2 = x1 + w - 1, z1 + d - 1
            if self.in_disc(cx, cz, rad, x1, z1, x2, z2) and self.free(x1 - m, z1 - m, x2 + m, z2 + m):
                return x1, z1
        return None

    @staticmethod
    def facing_side(x1, z1, x2, z2, cx, cz):
        dx, dz = cx - (x1 + x2) / 2, cz - (z1 + z2) / 2
        if abs(dx) > abs(dz):
            return "e" if dx > 0 else "w"
        return "s" if dz > 0 else "n"

    def doors_to(self, x1, z1, x2, z2, cx, cz, extra=1):
        s = self.facing_side(x1, z1, x2, z2, cx, cz)
        others = [d for d in "nsew" if d != s]
        return s + "".join(self.r.sample(others, extra))

    # ------------------------------------------------------------ buildings
    def house(self, x1, z1, x2, z2, st, floors=1, doors="s", y0=0, ruin=0.0, dw=2, dh=3, roof_access=None, crates=1):
        """Walled building with 4-high storeys, stairs between floors (2 wide, alternating walls), windows,
        doors, a partition in big ground floors, furniture, crate spots on every floor and a flat roof with a
        parapet (+ ladder) or a pitched roof."""
        g, r = self.g, self.r
        S = STYLES[st]
        W, BD, FL, RF, TR = (self.blk(S[k]) for k in ("wall", "band", "floor", "roof", "trim"))
        floors = min(floors, (H - 8 - y0) // 5)
        if x2 - x1 < 8 or z2 - z1 < 6:
            floors = 1
        top = y0 + 5 * floors
        g.fill(x1, y0 + 1, z1, x2, top - 1, z2, W)
        g.fill(x1 + 1, y0 + 1, z1 + 1, x2 - 1, top - 1, z2 - 1, 0)
        g.fill(x1, y0, z1, x2, y0, z2, FL)
        for cx in (x1, x2):
            for cz in (z1, z2):
                g.fill(cx, y0 + 1, cz, cx, top - 1, cz, TR)
        for f in range(floors):
            s = y0 + 5 * (f + 1)
            g.fill(x1, s, z1, x2, s, z2, RF if f == floors - 1 else FL)
            if f < floors - 1:
                self.ring(x1, z1, x2, z2, s, s, BD)
            wy = y0 + 5 * f + 2
            for x in range(x1 + 2, x2 - 1, 3):
                g.fill(x, wy, z1, x, wy + 1, z1, 0)
                g.fill(x, wy, z2, x, wy + 1, z2, 0)
            for z in range(z1 + 2, z2 - 1, 3):
                g.fill(x1, wy, z, x1, wy + 1, z, 0)
                g.fill(x2, wy, z, x2, wy + 1, z, 0)
        # stairs: even flights along the north wall going east, odd ones along the south wall going west
        for f in range(floors - 1):
            base, s = y0 + 5 * f, y0 + 5 * (f + 1)
            if f % 2 == 0:
                xs, zs, fc = [x1 + 1 + i for i in range(5)], (z1 + 1, z1 + 2), "east"
            else:
                xs, zs, fc = [x2 - 1 - i for i in range(5)], (z2 - 1, z2 - 2), "west"
            st_b = self.stair(S["stairs"], fc)
            for i, x in enumerate(xs):
                for z in zs:
                    if i:
                        g.fill(x, base + 1, z, x, base + i, z, W)
                    g.set(x, base + 1 + i, z, st_b)
            for x in xs[:4]:
                g.fill(x, s, zs[0], x, s, zs[1], 0)
        mx, mz = (x1 + x2) // 2, (z1 + z2) // 2
        made = 0
        for d in doors:
            if d in "ns":
                zz = z1 if d == "n" else z2
                xa = mx - dw // 2
                if d == "n" and floors > 1:
                    xa = max(xa, x1 + 7)
                if xa < x1 + 1 or xa + dw - 1 > x2 - 1:
                    continue
                g.fill(xa, y0 + 1, zz, xa + dw - 1, y0 + dh, zz, 0)
            else:
                xx = x1 if d == "w" else x2
                za = mz - dw // 2
                if d == "w" and floors > 1:
                    za = max(za, z1 + 4)
                if za < z1 + 1 or za + dw - 1 > z2 - 1:
                    continue
                g.fill(xx, y0 + 1, za, xx, y0 + dh, za + dw - 1, 0)
            made += 1
        if not made:
            g.fill(mx - 1, y0 + 1, z2, mx, y0 + 3, z2, 0)
        if x2 - x1 >= 15:
            px = x1 + (x2 - x1) // 2 + 1
            g.fill(px, y0 + 1, z1 + 1, px, y0 + 4, z2 - 1, W)
            g.fill(px, y0 + 1, mz - 1, px, y0 + 3, mz, 0)
        # furniture along the east wall, crate spots on every floor
        # (z2 - 3 stays free: it is the way onto the odd stair flights)
        fz = [z for z in range(z1 + 3, z2 - 3) if not ("e" in doors and mz - 2 <= z <= mz + 1)]
        for f in range(floors):
            fy = y0 + 5 * f + 1
            for _ in range(r.randint(1, 2)):
                if fz:
                    z = r.choice(fz)
                    g.fill(x2 - 1, fy, z, x2 - 1, fy + r.randint(0, 1), z, self.barrel() if r.random() < 0.5 else self.P["crate"])
            if x2 - 3 >= x1 + 2 and z2 - 3 >= z1 + 3 and not (ruin and f):
                for _ in range(crates):
                    self.cr(r.randint(x1 + 2, x2 - 3), fy, r.randint(z1 + 3, z2 - 3))
        if ruin:
            sub = g.a[x1 - 1:x2 + 2, y0 + 2:min(top + 2, H), z1 - 1:z2 + 2]
            hh = sub.shape[1]
            prob = ruin * (0.2 + 0.8 * (np.arange(hh) / max(hh - 1, 1)))[None, :, None]
            sub[self.npr.random(sub.shape) < prob] = 0
            for _ in range((x2 - x1) * (z2 - z1) // 25):
                g.set(r.randint(x1, x2), y0 + 1, r.randint(z1, z2), self.blk(r.choice(self.X["rocks"])))
        elif S["pitch"] and r.random() < 0.85:
            self.pitched(x1, z1, x2, z2, top, S, W)
        else:
            self.ring(x1, z1, x2, z2, top + 1, top + 1, TR)
            if roof_access is None:
                roof_access = floors >= 2 or r.random() < 0.3
            lx, lz, ylo = x2 - 1, z1 + 1, y0 + 5 * (floors - 1) + 1
            if roof_access and not g.a[lx, ylo:top, lz].any() and top + 2 < H:
                g.fill(lx, ylo, lz, lx, top, lz, self.ladder("south"))
                self.cr(x1 + 2, top + 1, z2 - 2)
                if x2 - x1 >= 10:
                    self.cr(x1 + (x2 - x1) // 2, top + 1, z1 + 2)
        self.reserve(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
        return top

    def pitched(self, x1, z1, x2, z2, y, S, W):
        g = self.g
        RB = self.blk(S["roof"])
        along_x = x2 - x1 >= z2 - z1
        a, b, k = (z1 - 1, z2 + 1, 0) if along_x else (x1 - 1, x2 + 1, 0)
        lo, hi = (x1 - 1, x2 + 1) if along_x else (z1 - 1, z2 + 1)
        f1, f2 = ("south", "north") if along_x else ("east", "west")
        while a <= b and y + k < H:
            yy = y + k
            if along_x:
                if a == b:
                    g.fill(lo, yy, a, hi, yy, a, RB)
                else:
                    g.fill(lo, yy, a, hi, yy, a, self.stair(S["pitch"], f1))
                    g.fill(lo, yy, b, hi, yy, b, self.stair(S["pitch"], f2))
                    if k and b - a > 1:
                        g.fill(x1, yy, a + 1, x1, yy, b - 1, W)
                        g.fill(x2, yy, a + 1, x2, yy, b - 1, W)
            else:
                if a == b:
                    g.fill(a, yy, lo, a, yy, hi, RB)
                else:
                    g.fill(a, yy, lo, a, yy, hi, self.stair(S["pitch"], f1))
                    g.fill(b, yy, lo, b, yy, hi, self.stair(S["pitch"], f2))
                    if k and b - a > 1:
                        g.fill(a + 1, yy, z1, b - 1, yy, z1, W)
                        g.fill(a + 1, yy, z2, b - 1, yy, z2, W)
            a, b, k = a + 1, b - 1, k + 1

    def warehouse(self, x1, z1, x2, z2, st, y0=0):
        """Tall hall: 4-wide gates on the short sides, shelving rows, a mezzanine with a ladder, roof ladder."""
        g, r = self.g, self.r
        S = STYLES[st]
        W, BD, FL, RF, TR = (self.blk(S[k]) for k in ("wall", "band", "floor", "roof", "trim"))
        top = y0 + 9
        g.fill(x1, y0 + 1, z1, x2, top - 1, z2, W)
        g.fill(x1 + 1, y0 + 1, z1 + 1, x2 - 1, top - 1, z2 - 1, 0)
        g.fill(x1, y0, z1, x2, y0, z2, FL)
        g.fill(x1, top, z1, x2, top, z2, RF)
        self.ring(x1, z1, x2, z2, top + 1, top + 1, TR)
        self.ring(x1, z1, x2, z2, y0 + 5, y0 + 5, BD)
        for cx in (x1, x2):
            for cz in (z1, z2):
                g.fill(cx, y0 + 1, cz, cx, top - 1, cz, TR)
        for x in range(x1 + 3, x2 - 2, 4):
            g.fill(x, y0 + 6, z1, x + 1, y0 + 7, z1, 0)
            g.fill(x, y0 + 6, z2, x + 1, y0 + 7, z2, 0)
        mz = (z1 + z2) // 2
        g.fill(x1, y0 + 1, mz - 1, x1, y0 + 4, mz + 2, 0)
        g.fill(x2, y0 + 1, mz - 1, x2, y0 + 4, mz + 2, 0)
        mx = (x1 + x2) // 2
        g.fill(mx, y0 + 1, z2, mx + 1, y0 + 3, z2, 0)
        # mezzanine along the north wall
        g.fill(x1 + 1, y0 + 5, z1 + 1, x2 - 1, y0 + 5, z1 + 3, FL)
        g.fill(x1 + 3, y0 + 1, z1 + 4, x1 + 3, y0 + 5, z1 + 4, TR)
        g.fill(x1 + 3, y0 + 1, z1 + 5, x1 + 3, y0 + 5, z1 + 5, self.ladder("south"))
        g.fill(x2 - 1, y0 + 6, z1 + 1, x2 - 1, top, z1 + 1, self.ladder("south"))
        self.cr(x1 + 4, y0 + 6, z1 + 2)
        self.cr(x2 - 4, y0 + 6, z1 + 2)
        self.cr(mx, top + 1, mz)
        # shelving rows (barrels / crates), gaps to walk between
        for x in range(x1 + 3, x2 - 3, 4):
            if abs(x - mx) <= 1:
                continue
            zs, ze = z1 + 6, z2 - 3
            if ze - zs < 3:
                continue
            blk = self.barrel() if r.random() < 0.5 else self.P["crate"]
            g.fill(x, y0 + 1, zs, x, y0 + r.randint(1, 3), ze, blk)
            gap = r.randint(zs + 1, ze - 1)
            g.fill(x, y0 + 1, gap, x, y0 + 3, gap, 0)
            self.cr(x + 2, y0 + 1, r.randint(zs, ze))
        self.cr(mx, y0 + 1, z1 + 5)
        self.reserve(x1 - 1, z1 - 1, x2 + 1, z2 + 1)

    def tower(self, x, z, h=10, st="dock", y0=0):
        """4 x 4 watchtower on posts with a ladder, platform, parapet and roof."""
        g = self.g
        S = STYLES[st]
        h = min(h, H - 6 - y0)
        TR, FL, W, BD, RF = (self.blk(S[k]) for k in ("trim", "floor", "wall", "band", "roof"))
        for cx in (x, x + 3):
            for cz in (z, z + 3):
                g.fill(cx, y0 + 1, cz, cx, y0 + h + 3, cz, TR)
        g.fill(x + 1, y0 + 1, z + 1, x + 1, y0 + h - 1, z + 1, W)
        g.fill(x - 1, y0 + h, z - 1, x + 4, y0 + h, z + 4, FL)
        g.fill(x + 1, y0 + 1, z + 2, x + 1, y0 + h, z + 2, self.ladder("south"))
        self.ring(x - 1, z - 1, x + 4, z + 4, y0 + h + 1, y0 + h + 1, BD)
        g.fill(x - 1, y0 + h + 4, z - 1, x + 4, y0 + h + 4, z + 4, RF)
        self.cr(x + 2, y0 + h + 1, z + 1)
        self.reserve(x - 2, z - 2, x + 5, z + 5)

    def bunker(self, x1, z1, x2, z2, door="s", y0=0):
        g, r = self.g, self.r
        C = self.blk(self.X["bunker"])
        BG = self.blk(self.X["bag"])
        g.fill(x1, y0, z1, x2, y0 + 4, z2, C)
        g.fill(x1 + 1, y0 + 1, z1 + 1, x2 - 1, y0 + 3, z2 - 1, 0)
        for x in range(x1 + 2, x2 - 1, 3):
            g.set(x, y0 + 2, z1, 0)
            g.set(x, y0 + 2, z2, 0)
        for z in range(z1 + 2, z2 - 1, 3):
            g.set(x1, y0 + 2, z, 0)
            g.set(x2, y0 + 2, z, 0)
        mx, mz = (x1 + x2) // 2, (z1 + z2) // 2
        if door in "ns":
            g.fill(mx, y0 + 1, z1 if door == "n" else z2, mx + 1, y0 + 3, z1 if door == "n" else z2, 0)
        else:
            g.fill(x1 if door == "w" else x2, y0 + 1, mz, x1 if door == "w" else x2, y0 + 3, mz + 1, 0)
        # roof hatch + sandbag ring
        g.fill(x2 - 1, y0 + 1, z1 + 1, x2 - 1, y0 + 4, z1 + 1, self.ladder("south"))
        self.ring(x1, z1, x2, z2, y0 + 5, y0 + 5, BG)
        g.set(mx, y0 + 5, z1, 0)
        g.set(mx, y0 + 5, z2, 0)
        self.cr(mx, y0 + 1, mz)
        self.cr(x1 + 2, y0 + 5, z2 - 2)
        self.reserve(x1 - 1, z1 - 1, x2 + 1, z2 + 1)

    def container(self, x, z, along_x, y0=0, stack=None):
        """9 x 4 x 4 shipping container, open at one end (2 x 3 inside), a ladder up the closed end, sometimes
        another one stacked on top."""
        g, r = self.g, self.r
        cols = ["orange_concrete", "blue_concrete", "red_concrete", "green_concrete", "cyan_concrete", "white_concrete",
                "brown_concrete", "lime_concrete"]
        col = self.blk(r.choice(cols))
        stack = stack if stack is not None else r.random() < 0.3
        open_lo = r.random() < 0.5            # open end at the low coordinate
        if along_x:
            g.fill(x, y0 + 1, z, x + 8, y0 + 4, z + 3, col)
            if open_lo:
                g.fill(x, y0 + 1, z + 1, x + 7, y0 + 3, z + 2, 0)
                self.cr(x + 7, y0 + 1, z + 1)
                lx, lz, lf = x + 9, z + 1, "east"
            else:
                g.fill(x + 1, y0 + 1, z + 1, x + 8, y0 + 3, z + 2, 0)
                self.cr(x + 1, y0 + 1, z + 2)
                lx, lz, lf = x - 1, z + 1, "west"
            if stack:
                g.fill(x + 1, y0 + 5, z, x + 7, y0 + 8, z + 3, self.blk(r.choice(cols)))
            self.reserve(x - 1, z - 1, x + 9, z + 4)
        else:
            g.fill(x, y0 + 1, z, x + 3, y0 + 4, z + 8, col)
            if open_lo:
                g.fill(x + 1, y0 + 1, z, x + 2, y0 + 3, z + 7, 0)
                self.cr(x + 1, y0 + 1, z + 7)
                lx, lz, lf = x + 1, z + 9, "south"
            else:
                g.fill(x + 1, y0 + 1, z + 1, x + 2, y0 + 3, z + 8, 0)
                self.cr(x + 2, y0 + 1, z + 1)
                lx, lz, lf = x + 1, z - 1, "north"
            if stack:
                g.fill(x, y0 + 5, z + 1, x + 3, y0 + 8, z + 7, self.blk(r.choice(cols)))
            self.reserve(x - 1, z - 1, x + 4, z + 9)
        if self.empty(lx, y0 + 1, lz, lx, y0 + 5, lz) and r.random() < 0.6:
            g.fill(lx, y0 + 1, lz, lx, y0 + 4, lz, self.ladder(lf))
            if not stack:
                self.cr(x + (4 if along_x else 1), y0 + 5, z + (1 if along_x else 4))

    def nest(self, x, z, y0=0, h=None):
        """5 x 5 sandbag ring with one opening and a crate spot in the middle."""
        g, r = self.g, self.r
        BG = self.blk(self.X["bag"])
        h = h or r.choice((1, 2, 2))
        self.ring(x - 2, z - 2, x + 2, z + 2, y0 + 1, y0 + h, BG)
        dx, dz = DIRS[r.choice("nsew")]
        g.fill(x + 2 * dx - (dz != 0), y0 + 1, z + 2 * dz - (dx != 0), x + 2 * dx + (dz != 0), y0 + h, z + 2 * dz + (dx != 0), 0)
        g.set(x + dz, y0 + 1, z + dx, self.barrel())
        self.cr(x, y0 + 1, z)
        self.reserve(x - 3, z - 3, x + 3, z + 3)

    def wallgap(self, x, z, ln, horiz, h=3, blk=None):
        g, r = self.g, self.r
        blk = blk or self.P["wall2"]
        x2, z2 = (x + ln, z) if horiz else (x, z + ln)
        g.fill(x, 1, z, x2, h, z2, blk)
        gap = r.randint(2, ln - 3)
        if horiz:
            g.fill(x + gap, 1, z, x + gap + 1, min(h, 3), z, 0)
        else:
            g.fill(x, 1, z + gap, x, min(h, 3), z + gap + 1, 0)
        self.reserve(x - 1, z - 1, x2 + 1, z2 + 1)

    def boulder(self, x, z, rad, y0=0):
        g, r = self.g, self.r
        rocks = [self.blk(b) for b in self.X["rocks"]]
        for dx in range(-rad, rad + 1):
            for dz in range(-rad, rad + 1):
                for dy in range(0, rad + 1):
                    if dx * dx + dz * dz + (dy * 1.4) ** 2 <= rad * rad + 0.5:
                        g.set(x + dx, y0 + 1 + dy, z + dz, r.choice(rocks))
        self.reserve(x - rad - 1, z - rad - 1, x + rad + 1, z + rad + 1)

    def car(self, x, z, along_x, y0=0):
        g, r = self.g, self.r
        col = self.blk(r.choice(["red_concrete", "blue_concrete", "white_concrete", "black_concrete", "gray_concrete", "yellow_concrete"]))
        glass = self.blk("black_stained_glass")
        if along_x:
            if not self.empty(x - 1, y0 + 1, z - 1, x + 5, y0 + 2, z + 3):
                return
            g.fill(x, y0 + 1, z, x + 4, y0 + 1, z + 2, col)
            g.fill(x + 1, y0 + 2, z, x + 3, y0 + 2, z + 2, glass if r.random() < 0.5 else col)
        else:
            if not self.empty(x - 1, y0 + 1, z - 1, x + 3, y0 + 2, z + 5):
                return
            g.fill(x, y0 + 1, z, x + 2, y0 + 1, z + 4, col)
            g.fill(x, y0 + 2, z + 1, x + 2, y0 + 2, z + 3, glass if r.random() < 0.5 else col)

    def tank(self, x, z, rad=3, h=6, blk="light_gray_concrete", band="red_concrete", y0=0):
        g = self.g
        B1, B2 = self.blk(blk), self.blk(band)
        for dx in range(-rad, rad + 1):
            for dz in range(-rad, rad + 1):
                if dx * dx + dz * dz <= rad * rad + 0.5:
                    g.fill(x + dx, y0 + 1, z + dz, x + dx, y0 + h, z + dz, B1)
                    g.set(x + dx, y0 + h - 1, z + dz, B2)
        self.reserve(x - rad - 1, z - rad - 1, x + rad + 1, z + rad + 1)

    def dome(self, cx, y, cz, R, blk, door=None):
        """Hemisphere shell (radius R) standing on layer y, optional door facing a side."""
        g = self.g
        b = self.blk(blk)
        for dx in range(-R, R + 1):
            for dz in range(-R, R + 1):
                for dy in range(0, R + 1):
                    d = (dx * dx + dy * dy + dz * dz) ** 0.5
                    if R - 1 < d <= R + 0.3 and y + dy < H:
                        g.set(cx + dx, y + dy, cz + dz, b)
        if door:
            dx, dz = DIRS[door]
            for i in range(R - 2, R + 1):
                g.fill(cx + dx * i - (dz != 0), y, cz + dz * i - (dx != 0), cx + dx * i + (dz != 0), y + 2, cz + dz * i + (dx != 0), 0)

    # ------------------------------------------------------------ vegetation
    def tree_any(self, x, z, kind, y0=0):
        g, r = self.g, self.r
        if kind == "palm":
            log, leaf = self.log("jungle_log"), self.leaves("jungle_leaves")
            h = r.randint(5, 8)
            dx, dz = r.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (0, 0)])
            g.fill(x, y0 + 1, z, x, y0 + h // 2, z, log)
            tx, tz, ty = x + dx, z + dz, y0 + h
            g.fill(tx, y0 + h // 2 + 1, tz, tx, ty, tz, log)
            g.set(tx, ty + 1, tz, leaf)
            for ax, az in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for i in range(1, 4):
                    g.set(tx + ax * i, ty + (1 if i == 1 else 0) - (i == 3), tz + az * i, leaf)
            for ax, az in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                g.set(tx + ax, ty, tz + az, leaf)
                g.set(tx + 2 * ax, ty - 1, tz + 2 * az, leaf)
        elif kind == "jungle":
            log, leaf = self.log("jungle_log"), self.leaves("jungle_leaves")
            h = r.randint(8, 12)
            g.fill(x, y0 + 1, z, x + 1, y0 + h, z + 1, log)
            for yy, rad in ((h - 2, 3), (h - 1, 4), (h, 3), (h + 1, 2)):
                y = y0 + yy
                for ddx in range(-rad, rad + 2):
                    for ddz in range(-rad, rad + 2):
                        px, pz = x + ddx, z + ddz
                        if (ddx - 0.5) ** 2 + (ddz - 0.5) ** 2 <= rad * rad + 1 and 0 <= px < self.n and 0 <= pz < self.n \
                                and y < H and g.get(px, y, pz) == 0:
                            g.set(px, y, pz, leaf)
        elif kind == "bush":
            leaf = self.leaves(r.choice(["oak_leaves", "jungle_leaves"]) if self.key == "isle"
                               else "dark_oak_leaves" if self.mkey == "mushroom" else "spruce_leaves")
            g.fill(x, y0 + 1, z, x + r.randint(0, 1), y0 + 1, z + r.randint(0, 1), leaf)
        elif kind == "cactus":
            g.fill(x, y0 + 1, z, x, y0 + r.randint(1, 3), z, self.blk("cactus", age="0"))
        elif kind == "mushroom":     # 2026-12-16: giant mushroom (stem + red or brown cap)
            h = r.randint(5, 9)
            g.fill(x, y0 + 1, z, x, y0 + h, z, self.blk("mushroom_stem"))
            cap = self.blk(r.choice(("red_mushroom_block", "brown_mushroom_block")))
            rad = r.choice((2, 3, 3))
            for ddx in range(-rad, rad + 1):
                for ddz in range(-rad, rad + 1):
                    px, pz = x + ddx, z + ddz
                    d2 = ddx * ddx + ddz * ddz
                    if 0 <= px < self.n and 0 <= pz < self.n and d2 <= rad * rad + 1:
                        y = y0 + h + (1 if d2 <= (rad - 1) ** 2 else 0)
                        if y < H and g.get(px, y, pz) == 0:
                            g.set(px, y, pz, cap)
                        if d2 > (rad - 1) ** 2 and y0 + h < H and g.get(px, y0 + h, pz) == 0 and r.random() < 0.6:
                            g.set(px, y0 + h, pz, cap)
        else:
            self.tree(x, z, kind)

    # ------------------------------------------------------------ terrain
    def blob(self, cx, cz, rad, sx=1.0, sz=1.0, ang=0.0):
        """Normalised distance (< 1 inside) of a lumpy ellipse; returns (x1, z1, array)."""
        r, n = self.r, self.n
        ext = int(rad * max(sx, sz) * 1.45) + 2
        x1, x2 = max(cx - ext, 1), min(cx + ext, n - 2)
        z1, z2 = max(cz - ext, 1), min(cz + ext, n - 2)
        xs = np.arange(x1, x2 + 1)[:, None] - cx
        zs = np.arange(z1, z2 + 1)[None, :] - cz
        c, s = math.cos(ang), math.sin(ang)
        u, v = (xs * c + zs * s) / sx, (-xs * s + zs * c) / sz
        th = np.arctan2(v, u)
        rr = rad * (1 + 0.2 * np.sin(3 * th + r.uniform(0, 6.3)) + 0.12 * np.sin(5 * th + r.uniform(0, 6.3))
                    + 0.06 * np.sin(9 * th + r.uniform(0, 6.3)))
        return x1, z1, np.hypot(u, v) / rr

    def raise_blob(self, cx, cz, rad, top, cat, shape="hill", sx=1.0, sz=1.0, ang=0.0, avoid=None):
        x1, z1, d = self.blob(cx, cz, rad, sx, sz, ang)
        if shape == "hill":
            h = np.round(top * np.clip(1 - d * d, 0, 1)).astype(np.int16)
        elif shape == "mesa":     # flat top, sheer sides
            h = np.where(d < 1, top, 0).astype(np.int16)
        else:   # cliff: flat top, steep rough slopes
            h = np.where(d < 1, np.clip(np.round(top * (1 - d) * 4), 0, top), 0).astype(np.int16)
            h = np.where((h > 0) & (h < top), np.maximum(h - self.npr.integers(0, 2, h.shape), 1), h).astype(np.int16)
        if avoid is not None:
            h[avoid[x1:x1 + h.shape[0], z1:z1 + h.shape[1]]] = 0
        sub = self.hm[x1:x1 + h.shape[0], z1:z1 + h.shape[1]]
        csub = self.cat[x1:x1 + h.shape[0], z1:z1 + h.shape[1]]
        up = h > sub
        sub[up] = h[up]
        csub[up] = cat
        if up.any():
            self.blobs.append((cat, cx, cz, int(h.max())))

    def materialize(self):
        """Write the terrain columns (hm / cat) into the grid."""
        a, key = self.g.a, self.key
        hm, cat = self.hm, self.cat
        top = int(hm.max())
        if key == "isle":
            body = {T_HILL: "dirt", T_ROCK: "stone", T_SHORE: "sand"}
            cap = {T_HILL: "grass_block", T_ROCK: "stone", T_SHORE: "sand"}
            spots = {T_ROCK: "andesite", T_HILL: "coarse_dirt"}
        elif key == "dustbowl":
            body = {T_HILL: "red_sand", T_MESA: "terracotta"}
            cap = {T_HILL: "red_sand", T_MESA: "red_sand"}
            spots = {T_MESA: "orange_terracotta"}
        elif self.mkey == "mushroom":
            body = {T_CLIFF: "stone", T_DRIFT: "dirt", T_ROCK: "stone"}
            cap = {T_CLIFF: "moss_block", T_DRIFT: "mycelium", T_ROCK: "mossy_cobblestone"}
            spots = {T_CLIFF: "mossy_cobblestone"}
        else:
            body = {T_CLIFF: "packed_ice", T_DRIFT: "snow_block", T_ROCK: "stone"}
            cap = {T_CLIFF: "snow_block", T_DRIFT: "snow_block", T_ROCK: "snow_block"}
            spots = {T_CLIFF: "blue_ice"}
        bands = ["terracotta", "orange_terracotta", "yellow_terracotta", "brown_terracotta", "red_terracotta",
                 "white_terracotta", "light_gray_terracotta", "orange_terracotta"]
        noise = self.npr.random(hm.shape)
        off = self.r.randrange(8)
        for y in range(1, top + 1):
            lay = a[:, y, :]
            m = hm >= y
            for c in set(body) | set(cap):
                mc = m & (cat == c)
                if not mc.any():
                    continue
                bb = body[c]
                if c == T_MESA:
                    bb = bands[(y // 2 + off) % len(bands)]
                if c == T_CLIFF and y <= 2:
                    bb = "stone"
                lay[mc & (hm > y)] = self.blk(bb)
                if c in spots:
                    lay[mc & (hm > y) & (noise < 0.12) & ((noise * 97 + y) % 1 < 0.5)] = self.blk(spots[c])
                lay[mc & (hm == y)] = self.blk(cap[c])

    def ramp(self, cx, cz, dirn, blk, stairs):
        """3-wide staircase from the edge of the flat top around (cx, cz) down to the ground, cut into any slope.
        Runs before the landmarks, so occ only holds terrain, sea, beach and roads here."""
        g, hm, n = self.g, self.hm, self.n
        dx, dz = DIRS[dirn]
        x, z = cx, cz
        he = int(hm[x, z])
        if he < 3:
            return False
        while 2 < x < n - 3 and 2 < z < n - 3 and hm[x + dx, z + dz] >= he:
            x, z = x + dx, z + dz
        px, pz = (0, 1) if dx else (1, 0)
        cells = [(x + dx * (i + 1) + px * w, z + dz * (i + 1) + pz * w) for i in range(he + 1) for w in (-1, 0, 1)]
        if any(not (3 <= a_ < n - 3 and 3 <= b_ < n - 3) or self.road[a_, b_] or self.wet[a_, b_] or self.shore[a_, b_]
               or (self.occ[a_, b_] and hm[a_, b_] == 0) for a_, b_ in cells):
            return False
        if hm[x + dx * (he + 1), z + dz * (he + 1)] > 1:
            return False
        fc = {(1, 0): "west", (-1, 0): "east", (0, 1): "north", (0, -1): "south"}[(dx, dz)]
        st_b = self.stair(stairs, fc)
        B1 = self.blk(blk)
        for i in range(he):
            for w in (-1, 0, 1):
                a_, b_ = x + dx * (i + 1) + px * w, z + dz * (i + 1) + pz * w
                if he - 1 - i >= 1:
                    g.fill(a_, 1, b_, a_, he - 1 - i, b_, B1)
                g.set(a_, he - i, b_, st_b)
                g.fill(a_, he - i + 1, b_, a_, H - 1, b_, 0)
        self.reserve(min(x + dx, x + dx * he) - 2, min(z + dz, z + dz * he) - 2, max(x + dx, x + dx * he) + 2, max(z + dz, z + dz * he) + 2)
        return True

    def top_hut(self, cx, cz, st):
        """Lookout hut or tower on a flat top near (cx, cz)."""
        r, hm = self.r, self.hm
        T = int(hm[cx, cz])
        if T < 4 or T > 18:
            return
        for _ in range(30):
            w, d = r.randint(6, 8), r.randint(6, 8)
            x1, z1 = cx + r.randint(-8, 8 - w), cz + r.randint(-8, 8 - d)
            if (hm[x1 - 1:x1 + w + 1, z1 - 1:z1 + d + 1] == T).all() and not self.g.a[x1:x1 + w, T + 1:T + 4, z1:z1 + d].any():
                if r.random() < 0.65:
                    self.house(x1, z1, x1 + w - 1, z1 + d - 1, st, 1, r.sample("nsew", 2), y0=T, roof_access=True)
                else:
                    self.tower(x1 + 1, z1 + 1, min(6, H - 10 - T), st, y0=T)
                return

    # ------------------------------------------------------------ landmarks (generic)
    def town(self, cx, cz, rad, styles, nb, floors=(0.5, 0.35, 0.15), plaza=True, cars=True, wmin=7, wmax=13):
        g, r, P = self.g, self.r, self.P
        # streets through the centre
        for dx, dz in ((1, 0), (0, 1)):
            for i in range(-rad, rad + 1):
                x, z = cx + dx * i, cz + dz * i
                if 0 < x < self.n - 1 and 0 < z < self.n - 1 and not self.wet[x, z]:
                    g.fill(x - 2 * dz, 0, z - 2 * dx, x + 2 * dz, 0, z + 2 * dx, P["path"])
        self.reserve(cx - rad, cz - 3, cx + rad, cz + 3)
        self.reserve(cx - 3, cz - rad, cx + 3, cz + rad)
        if plaza:
            g.fill(cx - 6, 0, cz - 6, cx + 6, 0, cz + 6, P["accent"])
            g.fill(cx - 1, 1, cz - 1, cx + 1, 1, cz + 1, P["trim"])
            g.fill(cx, 2, cz, cx, 5, cz, P["trim"])
            g.set(cx, 6, cz, P["accent"])
            self.reserve(cx - 7, cz - 7, cx + 7, cz + 7)
        for _ in range(nb):
            w, d = r.randint(wmin, wmax), r.randint(wmin, max(wmin, wmax - 2))
            p = self.spot(cx, cz, rad, w, d)
            if not p:
                continue
            x1, z1 = p
            x2, z2 = x1 + w - 1, z1 + d - 1
            fl = 1 + (r.random() > floors[0]) + (r.random() < floors[2])
            self.house(x1, z1, x2, z2, r.choice(styles), fl, self.doors_to(x1, z1, x2, z2, cx, cz, r.randint(1, 2)))
        if cars:
            for _ in range(rad // 6):
                i = r.randint(-rad + 8, rad - 8)
                if abs(i) < 9:
                    continue
                if r.random() < 0.5:
                    self.car(cx + i, cz + r.choice((-2, 1)) - 1, True)
                else:
                    self.car(cx + r.choice((-2, 1)) - 1, cz + i, False)
        self.scatter_cover(cx, cz, rad, rad // 4)

    def scatter_cover(self, cx, cz, rad, k):
        r = self.r
        for _ in range(k):
            p = self.spot(cx, cz, rad, 5, 5, 1, 20)
            if p:
                if r.random() < 0.55:
                    self.nest(p[0] + 2, p[1] + 2)
                else:
                    x, z = p[0] + 1, p[1] + 1
                    self.cover(x, z)
                    self.reserve(x - 1, z - 1, x + 2, z + 2)

    def compound(self, cx, cz, rad, st):
        g, r = self.g, self.r
        hw = int(rad * 0.72)
        x1, z1, x2, z2 = cx - hw, cz - hw, cx + hw, cz + hw
        W2 = self.blk(STYLES[st]["wall"])
        TR = self.blk(STYLES[st]["trim"])
        for (a1, b1, a2, b2) in ((x1, z1, x2, z1), (x1, z2, x2, z2), (x1, z1, x1, z2), (x2, z1, x2, z2)):
            for x in range(a1, a2 + 1):
                for z in range(b1, b2 + 1):
                    if not self.occ[x, z]:
                        g.fill(x, 1, z, x, 3, z, W2)
                        if (x + z) % 4 == 0:
                            g.set(x, 4, z, TR)
        for x, z in ((cx, z1), (cx, z2), (x1, cz), (x2, cz)):
            if z in (z1, z2):
                g.fill(x - 2, 1, z, x + 2, 4, z, 0)
            else:
                g.fill(x, 1, z - 2, x, 4, z + 2, 0)
        self.reserve(x1, z1, x2, z1)
        self.reserve(x1, z2, x2, z2)
        self.reserve(x1, z1, x1, z2)
        self.reserve(x2, z1, x2, z2)
        for tx, tz in ((x1 + 2, z1 + 2), (x2 - 5, z1 + 2), (x1 + 2, z2 - 5), (x2 - 5, z2 - 5)):
            if self.free(tx - 1, tz - 1, tx + 4, tz + 4):
                self.tower(tx, tz, r.randint(7, 10), st)
        inner = hw - 3
        for _ in range(5):
            w, d = r.randint(9, 15), r.randint(8, 12)
            p = self.spot(cx, cz, inner, w, d)
            if p:
                self.house(p[0], p[1], p[0] + w - 1, p[1] + d - 1, st, r.choice((1, 2, 2)),
                           self.doors_to(p[0], p[1], p[0] + w - 1, p[1] + d - 1, cx, cz, 1))
        for _ in range(2):
            p = self.spot(cx, cz, inner, 8, 7)
            if p:
                self.bunker(p[0], p[1], p[0] + 7, p[1] + 6, self.facing_side(p[0], p[1], p[0] + 7, p[1] + 6, cx, cz))
        for _ in range(3):
            ax = r.random() < 0.5
            p = self.spot(cx, cz, inner, 9 if ax else 4, 4 if ax else 9, 2, 30)
            if p:
                self.container(p[0], p[1], ax)
        self.scatter_cover(cx, cz, inner, 5)

    def ruins(self, cx, cz, rad, styles):
        r = self.r
        for _ in range(10):
            w, d = r.randint(7, 13), r.randint(6, 11)
            p = self.spot(cx, cz, rad, w, d)
            if p:
                self.house(p[0], p[1], p[0] + w - 1, p[1] + d - 1, r.choice(styles), r.choice((1, 1, 2)), r.sample("nsew", 2),
                           ruin=r.uniform(0.35, 0.6))
        for _ in range(8):
            ln = r.randint(6, 12)
            ax = r.random() < 0.5
            p = self.spot(cx, cz, rad, ln + 1 if ax else 1, 1 if ax else ln + 1, 2, 20)
            if p:
                self.wallgap(p[0], p[1], ln, ax, r.randint(2, 4), self.blk(STYLES[r.choice(styles)]["wall"]))
        for _ in range(4):
            p = self.spot(cx, cz, rad, 5, 5, 1, 20)
            if p:
                self.boulder(p[0] + 2, p[1] + 2, r.randint(1, 2))
        self.scatter_cover(cx, cz, rad, 4)

    def yard(self, cx, cz, rad, st, cranes=1):
        g, r = self.g, self.r
        for _ in range(3):
            w, d = r.randint(16, 24), r.randint(12, 15)
            p = self.spot(cx, cz, rad, w, d)
            if p:
                self.warehouse(p[0], p[1], p[0] + w - 1, p[1] + d - 1, st)
        for gx in range(cx - rad, cx + rad, 12):
            for gz in range(cz - rad, cz + rad, 8):
                if r.random() < 0.75:
                    ax = r.random() < 0.6
                    x, z = gx + r.randint(0, 2), gz + r.randint(0, 2)
                    w, d = (9, 4) if ax else (4, 9)
                    if self.in_disc(cx, cz, rad, x, z, x + w, z + d) and self.free(x - 2, z - 2, x + w + 1, z + d + 1):
                        self.container(x, z, ax)
        for _ in range(cranes):
            p = self.spot(cx, cz, rad, 12, 6, 1)
            if p:
                self.crane(p[0], p[1])
        self.scatter_cover(cx, cz, rad, 3)

    def crane(self, x, z, ln=12, h=13):
        g = self.g
        Y = self.blk("yellow_concrete")
        for cx in (x, x + ln - 1):
            for cz in (z, z + 5):
                g.fill(cx, 1, cz, cx, h, cz, Y)
        g.fill(x, h, z, x + ln - 1, h + 1, z, Y)
        g.fill(x, h, z + 5, x + ln - 1, h + 1, z + 5, Y)
        g.fill(x + 3, h, z, x + 5, h + 1, z + 5, Y)
        g.fill(x + 3, h + 2, z + 1, x + 5, h + 4, z + 4, self.blk("white_concrete"))
        g.fill(x + 4, h + 2, z + 1, x + 4, h + 3, z + 3, 0)
        g.fill(x + 1, 1, z, x + 1, h + 1, z, self.ladder("east"))
        self.cr(x + 4, h + 2, z + 2)
        self.reserve(x - 1, z - 1, x + ln, z + 6)

    def sea_ok(self, x, z):
        """Open sea cell: water at y=1 with nothing built above it."""
        a = self.g.a
        return self.wet[x, z] and a[x, 1, z] == self.blk("water", level="0") and not a[x, 2:6, z].any()

    def pier(self, sx, sz, dirn, width=3, length=20, hut=None, to_land=False):
        """Deck at water level (y=1) from a shore cell out to sea, optional platform + hut at its end.
        to_land: a bridge that must end on land again (islet -> main island)."""
        g, r = self.g, self.r
        dx, dz = DIRS[dirn]
        px, pz = (0, 1) if dx else (1, 0)
        DK = self.blk(self.X["deck"])
        PS = self.log(self.X["post"])
        hw = width // 2
        x, z, i, wet_run = sx, sz, 0, 0
        cells = []
        while i < length + 20:
            x, z, i = x + dx, z + dz, i + 1
            if not (6 <= x < self.n - 6 and 6 <= z < self.n - 6):
                return False
            row = [(x + px * w, z + pz * w) for w in range(-hw, hw + 1)]
            if any(self.wet[a_, b_] and not self.sea_ok(a_, b_) or self.occ[a_, b_] and not (self.wet[a_, b_] or self.shore[a_, b_])
                   for a_, b_ in row):
                return False
            if not self.wet[x, z] and wet_run:
                if to_land:
                    break
                return False
            cells.append((x, z, row))
            if self.wet[x, z]:
                wet_run += 1
            if wet_run >= length:
                if to_land:
                    return False
                break
        if wet_run < (2 if to_land else 8):
            return False
        for k, (x, z, row) in enumerate(cells):
            for a_, b_ in row:
                g.fill(a_, 1, b_, a_, 1, b_, DK)
                g.fill(a_, 2, b_, a_, 4, b_, 0)
            if k % 4 == 0:
                g.set(row[0][0], 2, row[0][1], PS)
                g.set(row[-1][0], 2, row[-1][1], PS)
            self.reserve(row[0][0] - 1, row[0][1] - 1, row[-1][0] + 1, row[-1][1] + 1)
        if to_land:
            return True
        ex, ez = cells[-1][0], cells[-1][1]
        # end platform 9 x 9
        bx1, bz1 = ex + dx * 5 - 4, ez + dz * 5 - 4
        plat = [(a_, b_) for a_ in range(bx1, bx1 + 9) for b_ in range(bz1, bz1 + 9)]
        if all(6 <= a_ < self.n - 6 and 6 <= b_ < self.n - 6 and self.sea_ok(a_, b_) for a_, b_ in plat):
            g.fill(bx1, 1, bz1, bx1 + 8, 1, bz1 + 8, DK)
            for a_ in (bx1, bx1 + 8):
                for b_ in (bz1, bz1 + 8):
                    g.set(a_, 2, b_, PS)
            if hut:
                door = {"e": "w", "w": "e", "s": "n", "n": "s"}[dirn]
                self.house(bx1 + 1, bz1 + 1, bx1 + 7, bz1 + 7, hut, 1, door, y0=1)
            else:
                self.nest(bx1 + 4, bz1 + 4, y0=1, h=1)
            self.reserve(bx1 - 1, bz1 - 1, bx1 + 9, bz1 + 9)
        else:
            self.cr(ex, 2, ez)
        return True

    def piers_near(self, cx, cz, rad, k, width=3, length=18, hut="dock"):
        """Up to k piers starting at shore cells inside the disc."""
        r, n = self.r, self.n
        made = 0
        for _ in range(300):
            if made >= k:
                break
            x, z = cx + r.randint(-rad, rad), cz + r.randint(-rad, rad)
            if not (8 <= x < n - 8 and 8 <= z < n - 8) or not self.shore[x, z]:
                continue
            for dname, (dx, dz) in r.sample(list(DIRS.items()), 4):
                if self.wet[x + dx * 3, z + dz * 3] or self.wet[x + dx * 4, z + dz * 4]:
                    # back up to the landward edge of the beach
                    sx, sz = x, z
                    while self.shore[sx - dx, sz - dz] and not self.wet[sx - dx, sz - dz]:
                        sx, sz = sx - dx, sz - dz
                    if self.pier(sx - dx, sz - dz, dname, width, length, hut if r.random() < 0.7 else None):
                        made += 1
                    break
        return made

    # ------------------------------------------------------------ landmarks (isle)
    def lighthouse(self, cx, cz, y0=0):
        g = self.g
        Wt, Rd = self.blk("white_concrete"), self.blk("red_concrete")
        FL = self.blk("spruce_planks")
        lad = self.ladder("south")

        def disk(rmin, rmax, y, blk):
            for dx in range(-6, 7):
                for dz in range(-6, 7):
                    d = (dx * dx + dz * dz) ** 0.5
                    if rmin < d <= rmax:
                        g.set(cx + dx, y, cz + dz, blk)

        for y in range(y0 + 1, y0 + 21):
            disk(2.5, 3.5, y, Rd if (y - y0 - 1) // 4 % 2 else Wt)
        disk(-1, 3.5, y0, self.blk("stone_bricks"))
        g.fill(cx - 1, y0 + 1, cz + 3, cx, y0 + 3, cz + 3, 0)       # door (south)
        for fy in (y0 + 7, y0 + 14):
            disk(-1, 2.5, fy, FL)
            g.fill(cx + 3, fy + 2, cz, cx + 3, fy + 3, cz, 0)
            g.fill(cx - 3, fy + 2, cz, cx - 3, fy + 3, cz, 0)
            self.cr(cx + 1, fy + 1, cz + 1)
        disk(-1, 5.5, y0 + 21, self.blk("stone_bricks"))
        disk(4.5, 5.5, y0 + 22, self.blk("cobblestone"))
        disk(2.5, 3.5, y0 + 22, self.blk("glass"))
        disk(2.5, 3.5, y0 + 23, self.blk("glass"))
        for dx, dz in ((3, 0), (-3, 0), (0, 3)):
            g.fill(cx + dx, y0 + 22, cz + dz, cx + dx, y0 + 23, cz + dz, 0)
        g.set(cx, y0 + 22, cz, self.blk("sea_lantern"))
        disk(-1, 4.0, y0 + 24, Rd)
        disk(-1, 2.0, y0 + 25, Rd)
        g.fill(cx, y0 + 1, cz - 2, cx, y0 + 21, cz - 2, lad)
        self.cr(cx + 4, y0 + 22, cz + 1)
        self.cr(cx + 1, y0 + 1, cz + 1)
        self.reserve(cx - 6, cz - 6, cx + 6, cz + 6)

    def wreck(self, x, z, along_x=True):
        """Broken ship in the shallow sea: hold (y=2), deck (y=5), mast + torn sail, ladder up from the hold."""
        g, r = self.g, self.r
        L = r.randint(20, 26)
        hull, deck = self.blk("dark_oak_planks"), self.blk("spruce_planks")
        mast, sail = self.log("oak_log"), self.blk("white_wool")
        ws = [max(1, round(4 * math.sin(math.pi * (i + 0.5) / L) ** 0.5)) for i in range(L)]

        def P_(i, w):
            return (x + i, z + w) if along_x else (x + w, z + i)

        cells = [P_(i, w) for i in range(L) for w in range(-ws[i] - 2, ws[i] + 3)]
        if not all(4 <= a_ < self.n - 4 and 4 <= b_ < self.n - 4 and self.sea_ok(a_, b_) for a_, b_ in cells):
            return False
        for i in range(L):
            w = ws[i]
            for k in range(-w, w + 1):
                a_, b_ = P_(i, k)
                g.set(a_, 1, b_, hull)
                edge = abs(k) == w or i in (0, L - 1)
                if edge:
                    g.fill(a_, 2, b_, a_, 5, b_, hull)
                elif r.random() < 0.7:
                    g.set(a_, 4, b_, deck)
        for _ in range(4):
            i = r.randint(7, L - 4)         # keep clear of the ladder at i=4
            k = ws[i] * r.choice((-1, 1))
            a_, b_ = P_(i, k)
            g.fill(a_, 2, b_, a_, 3, b_, 0)
            a2, b2 = P_(i + 1, k if abs(k) <= ws[i + 1] else k)
            g.fill(a2, 2, b2, a2, 3, b2, 0)
        mi = L // 2
        a_, b_ = P_(mi, 0)
        g.fill(a_, 2, b_, a_, 15, b_, mast)
        for k in range(-4, 5):
            ya, yb = P_(mi, k)
            g.set(ya, 12, yb, self.log("oak_log", "z" if along_x else "x"))
            if k:
                for y in range(7, 12):
                    if r.random() < 0.75:
                        g.set(ya, y, yb, sail)
        li = 4
        la, lb = P_(li, -ws[li] + 1)
        g.fill(la, 2, lb, la, 4, lb, self.ladder("south" if along_x else "east"))
        self.cr(*((lambda p: (p[0], 2, p[1]))(P_(mi - 3, 0))))
        self.cr(*((lambda p: (p[0], 2, p[1]))(P_(mi + 4, 0))))
        self.cr(*((lambda p: (p[0], 5, p[1]))(P_(mi + 2, 1))))
        xs = [c[0] for c in cells]
        zs = [c[1] for c in cells]
        self.reserve(min(xs), min(zs), max(xs), max(zs))
        return True

    # ------------------------------------------------------------ landmarks (dustbowl)
    def windmill(self, x, z, y0=0):
        """5 x 5 tower with two floors (ladder), cap and sails on the north face."""
        g, r = self.g, self.r
        W, TR, FL = self.blk("spruce_planks"), self.log("spruce_log"), self.blk("oak_planks")
        h = 12
        g.fill(x, y0 + 1, z, x + 4, y0 + h, z + 4, W)
        g.fill(x + 1, y0 + 1, z + 1, x + 3, y0 + h - 1, z + 3, 0)
        for cx in (x, x + 4):
            for cz in (z, z + 4):
                g.fill(cx, y0 + 1, cz, cx, y0 + h, cz, TR)
        g.fill(x + 1, y0 + 6, z + 1, x + 3, y0 + 6, z + 3, FL)
        g.fill(x + 2, y0 + 1, z + 4, x + 2, y0 + 3, z + 4, 0)
        g.fill(x + 1, y0 + 1, z + 1, x + 1, y0 + h, z + 1, self.ladder("south"))
        for wy in (y0 + 3, y0 + 8):
            g.set(x + 4, wy, z + 2, 0)
            g.set(x, wy, z + 2, 0)
        DO = self.blk("dark_oak_planks")
        self.ring(x, z, x + 4, z + 4, y0 + h + 1, y0 + h + 1, self.blk("spruce_planks"))
        g.set(x + 1, y0 + h + 1, z + 4, 0)
        for cx in (x, x + 4):
            for cz in (z, z + 4):
                g.fill(cx, y0 + h + 2, cz, cx, y0 + h + 3, cz, TR)
        g.fill(x - 1, y0 + h + 4, z - 1, x + 5, y0 + h + 4, z + 5, DO)
        g.fill(x, y0 + h + 5, z, x + 4, y0 + h + 5, z + 4, DO)
        g.fill(x + 1, y0 + h + 6, z + 1, x + 3, y0 + h + 6, z + 3, DO)
        self.cr(x + 3, y0 + h + 1, z + 3)
        hx, hy, hz = x + 2, y0 + 9, z - 1
        g.set(hx, hy, hz, self.log("spruce_log", "z"))
        sail = self.blk("white_wool")
        for i in range(1, 7):
            for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                g.set(hx + ax * i, hy + ay * i, hz - 1, W)
                if i > 1:
                    g.set(hx + ax * i - ay, hy + ay * i + ax, hz - 1, sail)
        self.cr(x + 2, y0 + 7, z + 2)
        self.cr(x + 3, y0 + 1, z + 3)
        self.reserve(x - 7, z - 3, x + 11, z + 6)

    def derrick(self, x, z, y0=0):
        """Tapering oil derrick (5 x 5 base), platform with a ladder, crown block."""
        g = self.g
        L1, L2 = self.blk("black_concrete"), self.blk("yellow_concrete")
        h = 17
        for y in range(y0 + 1, y0 + h):
            ins = (y - y0 - 1) * 2 // h
            for cx in (x + ins, x + 4 - ins):
                for cz in (z + ins, z + 4 - ins):
                    g.set(cx, y, cz, L1)
            if (y - y0) % 5 == 0:
                self.ring(x + ins, z + ins, x + 4 - ins, z + 4 - ins, y, y, L2)
        g.fill(x - 1, y0 + 6, z - 1, x + 5, y0 + 6, z + 5, self.blk("spruce_planks"))
        g.fill(x + 2, y0 + 1, z, x + 2, y0 + 5, z, L1)
        g.fill(x + 2, y0 + 1, z + 1, x + 2, y0 + 6, z + 1, self.ladder("south"))
        g.fill(x + 1, y0 + h, z + 1, x + 3, y0 + h + 1, z + 3, L2)
        self.cr(x + 3, y0 + 7, z + 3)
        self.cr(x + 3, y0 + 1, z + 3)
        self.reserve(x - 2, z - 2, x + 6, z + 6)

    def pumpjack(self, x, z, along_x=True):
        g = self.g
        K, Y = self.blk("black_concrete"), self.blk("iron_block")
        if along_x:
            g.fill(x, 1, z, x + 7, 1, z + 1, K)
            g.fill(x + 3, 2, z, x + 3, 4, z + 1, Y)
            g.fill(x, 5, z, x + 7, 5, z, K)
            g.fill(x, 4, z, x, 5, z + 1, Y)
            self.reserve(x - 1, z - 1, x + 8, z + 2)
        else:
            g.fill(x, 1, z, x + 1, 1, z + 7, K)
            g.fill(x, 2, z + 3, x + 1, 4, z + 3, Y)
            g.fill(x, 5, z, x, 5, z + 7, K)
            g.fill(x, 4, z, x + 1, 5, z, Y)
            self.reserve(x - 1, z - 1, x + 2, z + 8)

    def silo(self, x, z, y0=0):
        g = self.g
        W, R = self.blk("white_terracotta"), self.blk("light_gray_terracotta")
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                d = (dx * dx + dz * dz) ** 0.5
                if 2.2 < d <= 3.3:
                    g.fill(x + dx, y0 + 1, z + dz, x + dx, y0 + 13, z + dz, W)
                if d <= 3.3:
                    g.set(x + dx, y0 + 14, z + dz, R)
                if 2.2 < d <= 3.3:
                    g.set(x + dx, y0 + 15, z + dz, R)
                if d <= 2.2:
                    g.set(x + dx, y0, z + dz, self.blk("smooth_stone"))
        g.fill(x, y0 + 1, z + 3, x, y0 + 3, z + 3, 0)
        g.fill(x - 1, y0 + 1, z + 3, x - 1, y0 + 3, z + 3, 0)
        g.fill(x, y0 + 1, z - 2, x, y0 + 13, z - 2, self.ladder("south"))
        g.set(x, y0 + 14, z - 2, 0)
        self.cr(x + 1, y0 + 1, z + 1)
        self.cr(x + 1, y0 + 15, z + 1)
        self.reserve(x - 4, z - 4, x + 4, z + 4)

    def corral(self, x1, z1, x2, z2):
        g, r = self.g, self.r
        rail_x, rail_z, post = self.log("stripped_spruce_log", "x"), self.log("stripped_spruce_log", "z"), self.log("spruce_log")
        g.fill(x1, 1, z1, x2, 1, z1, rail_x)
        g.fill(x1, 1, z2, x2, 1, z2, rail_x)
        g.fill(x1, 1, z1, x1, 1, z2, rail_z)
        g.fill(x2, 1, z1, x2, 1, z2, rail_z)
        for x in range(x1, x2 + 1, 4):
            g.fill(x, 1, z1, x, 2, z1, post)
            g.fill(x, 1, z2, x, 2, z2, post)
        mx = (x1 + x2) // 2
        g.fill(mx, 1, z2, mx + 2, 2, z2, 0)
        for _ in range(4):
            hx, hz = r.randint(x1 + 2, x2 - 3), r.randint(z1 + 2, z2 - 3)
            g.fill(hx, 1, hz, hx + 1, r.randint(1, 2), hz, self.log("hay_block", r.choice("xz")))
            self.cr(hx, 1, hz + 1)
        self.reserve(x1 - 1, z1 - 1, x2 + 1, z2 + 1)

    def gas_station(self, cx, cz, rad):
        g, r = self.g, self.r
        p = self.spot(cx, cz, rad, 15, 9)
        if p:
            x1, z1 = p
            Wt, Rd = self.blk("white_concrete"), self.blk("red_concrete")
            for cx_ in (x1, x1 + 14):
                for cz_ in (z1, z1 + 8):
                    g.fill(cx_, 1, cz_, cx_, 4, cz_, self.blk("smooth_stone"))
            g.fill(x1, 5, z1, x1 + 14, 5, z1 + 8, Wt)
            self.ring(x1, z1, x1 + 14, z1 + 8, 5, 5, Rd)
            g.fill(x1, 0, z1, x1 + 14, 0, z1 + 8, self.blk("gray_concrete"))
            for px in (x1 + 4, x1 + 10):
                g.fill(px, 1, z1 + 4, px, 2, z1 + 4, Rd)
                g.set(px, 1, z1 + 3, self.blk("iron_block"))
                self.cr(px + 2, 1, z1 + 4)
            g.fill(x1 + 1, 1, z1, x1 + 1, 5, z1, self.ladder("east"))
            self.cr(x1 + 7, 6, z1 + 4)
            self.reserve(x1 - 1, z1 - 1, x1 + 15, z1 + 9)
            self.car(x1 + 2, z1 + 1, True)
        p = self.spot(cx, cz, rad, 12, 9)
        if p:
            self.house(p[0], p[1], p[0] + 11, p[1] + 8, "brick", 1, self.doors_to(p[0], p[1], p[0] + 11, p[1] + 8, cx, cz, 1), roof_access=True)
        for _ in range(3):
            p = self.spot(cx, cz, rad, 6, 6)
            if p:
                self.house(p[0], p[1], p[0] + 5, p[1] + 5, "shack", 1, r.sample("nsew", 2))
        sp = self.spot(cx, cz, rad, 6, 6)
        if sp:
            self.tank(sp[0] + 3, sp[1] + 3, 2, 4, "white_concrete", "red_concrete")
        self.scatter_cover(cx, cz, rad, 2)

    def railway(self, zr):
        g, n = self.g, self.n
        GV = self.blk("gravel")
        rail = self.blk("rail", shape="east_west")
        g.fill(3, 0, zr - 2, n - 4, 0, zr + 2, GV)
        g.fill(3, 1, zr, n - 4, 1, zr, rail)
        g.fill(3, 1, zr - 2, n - 4, H - 1, zr - 1, 0)
        g.fill(3, 1, zr + 1, n - 4, H - 1, zr + 2, 0)
        sl = self.log("spruce_log", "z")
        for x in range(4, n - 4, 3):
            g.set(x, 0, zr - 1, sl)
            g.set(x, 0, zr + 1, sl)
        self.road[3:n - 3, zr - 3:zr + 4] = True
        self.reserve(3, zr - 3, n - 4, zr + 3)

    def boxcar(self, x, zr, kind="box"):
        """10-long car on the track (body y=1..5), side doors, crate inside."""
        g, r = self.g, self.r
        if self.g.a[x:x + 10, 2:6, zr - 2:zr + 3].any():
            return False
        if kind == "loco":
            K = self.blk("black_concrete")
            g.fill(x, 1, zr - 1, x + 9, 1, zr + 1, self.blk("iron_block"))
            g.fill(x, 2, zr - 1, x + 6, 3, zr + 1, K)
            g.fill(x + 7, 2, zr - 2, x + 9, 5, zr + 2, K)
            g.fill(x + 8, 2, zr - 1, x + 8, 4, zr + 1, 0)
            g.fill(x + 8, 2, zr - 2, x + 8, 3, zr - 2, 0)
            g.fill(x + 1, 4, zr, x + 1, 5, zr, K)
            self.cr(x + 8, 2, zr)
            return True
        col = self.blk(r.choice(["brown_terracotta", "red_terracotta", "orange_terracotta", "light_gray_terracotta"]))
        g.fill(x, 1, zr - 2, x + 9, 1, zr + 2, self.blk("dark_oak_planks"))
        g.fill(x, 2, zr - 2, x + 9, 5, zr + 2, col)
        g.fill(x + 1, 2, zr - 1, x + 8, 4, zr + 1, 0)
        g.fill(x + 4, 2, zr - 2, x + 5, 4, zr - 2, 0)
        g.fill(x + 4, 2, zr + 2, x + 5, 4, zr + 2, 0)
        self.cr(x + 2, 2, zr)
        if g.get(x - 1, 2, zr) == 0:
            g.fill(x - 1, 1, zr, x - 1, 5, zr, self.ladder("west"))
            self.cr(x + 7, 6, zr)
        return True

    def depot(self, cx, cz, rad, zr):
        g, r = self.g, self.r
        # platform along the track + station building + water tower
        side = 1 if cz > zr else -1
        pz1 = zr + side * 4
        pz2 = zr + side * 6
        g.fill(cx - 18, 0, min(pz1, pz2), cx + 18, 1, max(pz1, pz2), self.blk("smooth_stone"))
        for x in range(cx - 16, cx + 17, 8):
            g.fill(x, 2, pz2, x, 5, pz2, self.log("spruce_log"))
        g.fill(cx - 18, 6, min(pz1, pz2), cx + 18, 6, max(pz1, pz2), self.blk("dark_oak_planks"))
        self.cr(cx - 10, 2, pz1 + side)
        self.cr(cx + 10, 2, pz1 + side)
        self.reserve(cx - 19, min(pz1, pz2) - 1, cx + 19, max(pz1, pz2) + 1)
        bz1 = pz2 + side * 2 if side > 0 else pz2 - 2 - 11
        if self.free(cx - 10, bz1 - 1, cx + 11, bz1 + 12):
            self.house(cx - 9, bz1, cx + 10, bz1 + 11, "brick", 2, "ns")
        for _ in range(3):
            w, d = r.randint(8, 12), r.randint(7, 10)
            p = self.spot(cx, cz, rad, w, d)
            if p:
                self.house(p[0], p[1], p[0] + w - 1, p[1] + d - 1, r.choice(("shack", "brick")), r.choice((1, 2)),
                           self.doors_to(p[0], p[1], p[0] + w - 1, p[1] + d - 1, cx, zr, 1))
        p = self.spot(cx, cz, rad, 18, 12)
        if p:
            self.warehouse(p[0], p[1], p[0] + 17, p[1] + 11, "brick")
        p = self.spot(cx, cz, rad, 7, 7)
        if p:
            self.water_tower(p[0] + 3, p[1] + 3)
        self.scatter_cover(cx, cz, rad, 3)

    def water_tower(self, x, z):
        g = self.g
        L = self.log("spruce_log")
        for dx in (-2, 2):
            for dz in (-2, 2):
                g.fill(x + dx, 1, z + dz, x + dx, 9, z + dz, L)
        g.fill(x - 3, 10, z - 3, x + 3, 10, z + 3, self.blk("spruce_planks"))
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                if 2.0 < (dx * dx + dz * dz) ** 0.5 <= 3.2:
                    g.fill(x + dx, 11, z + dz, x + dx, 15, z + dz, self.blk("spruce_planks"))
                if (dx * dx + dz * dz) ** 0.5 <= 3.2:
                    g.set(x + dx, 16, z + dz, self.blk("dark_oak_planks"))
        g.fill(x, 1, z - 2, x, 10, z - 2, 0)
        g.fill(x, 1, z - 3, x, 9, z - 3, L)
        g.fill(x, 1, z - 2, x, 10, z - 2, self.ladder("south"))
        g.fill(x, 11, z - 3, x, 12, z - 3, 0)
        self.cr(x + 1, 11, z + 1)
        self.reserve(x - 4, z - 4, x + 4, z + 4)

    # ------------------------------------------------------------ landmarks (tundra)
    def radar(self, x1, z1, st="lab"):
        """2-floor building with a radar dome on the roof (ladder up, door in the dome)."""
        top = self.house(x1, z1, x1 + 11, z1 + 11, st, 2, self.r.sample("nsew", 2), roof_access=True)
        if top + 6 < H:
            self.dome(x1 + 6, top + 1, z1 + 6, 4, "white_concrete", "w")
            self.cr(x1 + 6, top + 1, z1 + 6)
        return top

    def dish(self, x, z):
        g = self.g
        P_ = self.blk("light_gray_concrete")
        g.fill(x, 1, z, x, 5, z, self.blk("gray_concrete"))
        g.fill(x - 1, 1, z - 1, x + 1, 1, z + 1, self.blk("gray_concrete"))
        for dx in range(-4, 5):
            for dy in range(-4, 5):
                if dx * dx + dy * dy <= 16.5:
                    dz = round((dx * dx + dy * dy) / 10)
                    g.set(x + dx, 9 + dy - (dy > 0) * 0, z + 1 - dz + round(dy * 0.5), P_)
        g.fill(x, 9, z - 1, x, 9, z - 3, self.blk("iron_block"))
        self.reserve(x - 5, z - 5, x + 5, z + 5)

    def comm_tower(self, x, z, h=24):
        g = self.g
        h = min(h, H - 4)
        R, Wt = self.blk("red_concrete"), self.blk("white_concrete")
        for y in range(1, h + 1):
            b = R if (y // 4) % 2 else Wt
            for cx in (x, x + 2):
                for cz in (z, z + 2):
                    g.set(cx, y, cz, b)
        g.fill(x + 1, 1, z + 1, x + 1, h, z + 1, self.blk("iron_block"))
        g.fill(x + 1, 1, z + 2, x + 1, 10, z + 2, self.ladder("south"))
        g.fill(x - 1, 10, z - 1, x + 3, 10, z + 3, self.blk("smooth_stone"))
        g.set(x + 1, 10, z + 2, self.ladder("south"))
        g.fill(x + 1, h + 1, z + 1, x + 1, h + 2, z + 1, R)
        self.cr(x + 3, 11, z + 3)
        self.reserve(x - 2, z - 2, x + 4, z + 4)

    def research_base(self, cx, cz, rad):
        g, r = self.g, self.r
        hw = int(rad * 0.8)
        x1, z1, x2, z2 = cx - hw, cz - int(hw * 0.8), cx + hw, cz + int(hw * 0.8)
        W2, TR = self.blk("light_gray_concrete"), self.blk("yellow_concrete")
        for (a1, b1, a2, b2) in ((x1, z1, x2, z1), (x1, z2, x2, z2), (x1, z1, x1, z2), (x2, z1, x2, z2)):
            for x in range(a1, a2 + 1):
                for z in range(b1, b2 + 1):
                    if not self.occ[x, z]:
                        g.fill(x, 1, z, x, 3, z, W2)
                        if (x + z) % 6 == 0:
                            g.set(x, 4, z, TR)
        for gx in (x1 + hw // 2, x2 - hw // 2):
            g.fill(gx - 2, 1, z1, gx + 2, 4, z1, 0)
            g.fill(gx - 2, 1, z2, gx + 2, 4, z2, 0)
        for gz in (cz - 10, cz + 10):
            g.fill(x1, 1, gz - 2, x1, 4, gz + 2, 0)
            g.fill(x2, 1, gz - 2, x2, 4, gz + 2, 0)
        self.reserve(x1, z1, x2, z1)
        self.reserve(x1, z2, x2, z2)
        self.reserve(x1, z1, x1, z2)
        self.reserve(x2, z1, x2, z2)
        inner = int(hw * 0.8) - 2
        # main lab (3 floors)
        p = self.spot(cx, cz, inner, 22, 15)
        if p:
            self.house(p[0], p[1], p[0] + 21, p[1] + 14, "lab", 3, "nsew", roof_access=True, crates=2)
        for _ in range(2):
            p = self.spot(cx, cz, inner, 12, 12)
            if p:
                self.radar(p[0], p[1], r.choice(("lab", "module")))
        for _ in range(6):
            w, d = r.randint(9, 14), r.randint(8, 11)
            p = self.spot(cx, cz, inner, w, d)
            if p:
                self.house(p[0], p[1], p[0] + w - 1, p[1] + d - 1, r.choice(("module", "lab", "depot")), r.choice((1, 2)),
                           self.doors_to(p[0], p[1], p[0] + w - 1, p[1] + d - 1, cx, cz, 1))
        p = self.spot(cx, cz, inner, 11, 11)
        if p:
            self.dish(p[0] + 5, p[1] + 5)
        p = self.spot(cx, cz, inner, 7, 7)
        if p:
            self.comm_tower(p[0] + 2, p[1] + 2)
        p = self.spot(cx, cz, inner, 13, 13)
        if p:
            hx, hz = p[0] + 6, p[1] + 6
            g.fill(hx - 6, 0, hz - 6, hx + 6, 0, hz + 6, self.blk("gray_concrete"))
            for dz in range(-3, 4):
                g.set(hx - 2, 0, hz + dz, self.blk("yellow_concrete"))
                g.set(hx + 2, 0, hz + dz, self.blk("yellow_concrete"))
            g.fill(hx - 2, 0, hz, hx + 2, 0, hz, self.blk("yellow_concrete"))
            self.cr(hx + 4, 1, hz + 4)
            self.reserve(hx - 6, hz - 6, hx + 6, hz + 6)
        for _ in range(3):
            p = self.spot(cx, cz, inner, 7, 7)
            if p:
                self.tank(p[0] + 3, p[1] + 3, 3, r.randint(5, 7), "white_concrete", "red_concrete")
        for _ in range(4):
            ax = r.random() < 0.5
            p = self.spot(cx, cz, inner, 9 if ax else 4, 4 if ax else 9, 2, 30)
            if p:
                self.container(p[0], p[1], ax)
        self.scatter_cover(cx, cz, inner, 6)

    # ------------------------------------------------------------ build steps
    def make_land(self, shape="isle"):
        """isle: main island (squircle with a lumpy coast), islets in the sea, ponds; beaches and shores.
        2026-12-16 (user report: the huge maps looked alike): shape "multi" = five islands (archipelago),
        "lumpy" = one island with a ragged coast (swamp). "isle" draws exactly as before."""
        n, r = self.n, self.r
        c = n // 2

        def sq(cx, cz, R0, amp=1.0):
            xs = np.arange(n)[:, None] - cx + 0.5
            zs = np.arange(n)[None, :] - cz + 0.5
            th = np.arctan2(zs, xs)
            R = R0 * (1 + amp * (0.05 * np.sin(3 * th + r.uniform(0, 6.3)) + 0.035 * np.sin(7 * th + r.uniform(0, 6.3))
                                 + 0.02 * np.sin(13 * th + r.uniform(0, 6.3))))
            return (np.abs(xs) ** 4 + np.abs(zs) ** 4) ** 0.25 <= R
        if shape == "multi":
            land = sq(c, c, 80)
            for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                land |= sq(c + dx * 150, c + dz * 150, 82, 1.6)
        elif shape == "lumpy":
            land = sq(c, c, 200, 3.2)
        else:
            land = sq(c, c, 196)
        self.main = land.copy()
        dmain = _dist(land, 60)
        self.islets = []
        for _ in range(4000):
            if len(self.islets) >= 7:
                break
            rad = r.randint(9, 15)
            x, z = r.randint(rad + 8, n - rad - 9), r.randint(rad + 8, n - rad - 9)
            if dmain[x, z] < rad + 10 or any((x - a) ** 2 + (z - b) ** 2 < (rad + rb + 12) ** 2 for a, b, rb in self.islets):
                continue
            x1, z1, d = self.blob(x, z, rad)
            land[x1:x1 + d.shape[0], z1:z1 + d.shape[1]] |= d < 1
            self.islets.append((x, z, rad))
        wet = ~land
        wet[:3, :] = wet[-3:, :] = wet[:, :3] = wet[:, -3:] = False
        self.wet = wet

    def add_ponds(self, k, avoid, rads=(7, 13)):
        r, n = self.r, self.n
        made = 0
        for _ in range(400):
            if made >= k:
                break
            rad = r.randint(*rads)
            x, z = r.randint(60, n - 60), r.randint(60, n - 60)
            if self.dsea[x, z] < rad + 20 or avoid[max(x - rad - 6, 0):x + rad + 7, max(z - rad - 6, 0):z + rad + 7].any():
                continue
            x1, z1, d = self.blob(x, z, rad)
            self.wet[x1:x1 + d.shape[0], z1:z1 + d.shape[1]] |= d < 1
            made += 1

    def pick_pois(self, specs, ok):
        r, n = self.r, self.n
        out = [(specs[0][0], n // 2, n // 2, specs[0][1])]
        for kind, rad in specs[1:]:
            for _ in range(4000):
                x, z = r.randint(rad + 14, n - rad - 15), r.randint(rad + 14, n - rad - 15)
                if not ok(kind, x, z, rad):
                    continue
                if all((x - a) ** 2 + (z - c) ** 2 >= (rad + rc + 12) ** 2 for _, a, c, rc in out):
                    out.append((kind, x, z, rad))
                    break
        return out

    def roads(self, pois):
        """Minimum spanning tree of the landmarks, L-shaped 5-wide roads; returns the road segments."""
        pts = [(x, z) for _, x, z, _ in pois]
        inside, segs = {0}, []
        while len(inside) < len(pts):
            best = min(((i, j) for i in inside for j in range(len(pts)) if j not in inside),
                       key=lambda ij: abs(pts[ij[0]][0] - pts[ij[1]][0]) + abs(pts[ij[0]][1] - pts[ij[1]][1]))
            inside.add(best[1])
            (ax, az), (bx, bz) = pts[best[0]], pts[best[1]]
            if self.r.random() < 0.5:
                segs += [(ax, az, bx, az), (bx, az, bx, bz)]
            else:
                segs += [(ax, az, ax, bz), (ax, bz, bx, bz)]
        for x1, z1, x2, z2 in segs:
            xa, xb, za, zb = min(x1, x2), max(x1, x2), min(z1, z2), max(z1, z2)
            self.road[max(xa - 2, 1):xb + 3, max(za - 2, 1):zb + 3] = True
        return segs

    def paint_roads(self):
        g, a = self.g, self.g.a
        m = self.road.copy()
        dk = self.blk(self.X["deck"])
        rail = self.blk("rail", shape="east_west")
        is_rail = a[:, 1, :] == rail
        land = m & ~self.wet & ~self.shore & ~is_rail & (a[:, 0, :] != self.blk("gravel"))
        a[:, 0, :][land] = self.P["path"]
        a[:, 1, :][m & self.wet] = dk
        a[:, 1, :][m & self.shore] = self.P["path"]
        # roads keep a 1-block margin clear of buildings
        grow = m.copy()
        grow[1:, :] |= m[:-1, :]; grow[:-1, :] |= m[1:, :]; grow[:, 1:] |= m[:, :-1]; grow[:, :-1] |= m[:, 1:]
        self.occ |= grow

    def filler(self, step=17):
        r, n = self.r, self.n
        cells = [(x, z) for x in range(5, n - 5 - step // 2, step) for z in range(5, n - 5 - step // 2, step)]
        r.shuffle(cells)
        kinds, weights = zip(*self.fill_weights())
        for x0, z0 in cells:
            if r.random() < 0.08:
                continue
            kind = r.choices(kinds, weights)[0]
            for _ in range(5):
                x, z = x0 + r.randint(0, step - 1), z0 + r.randint(0, step - 1)
                if not (4 <= x < n - 4 and 4 <= z < n - 4):
                    continue
                if self.lake[x, z] and (self.mkey == "mushroom" or kind not in ("hut", "nest", "rocks")):
                    break
                if self.try_fill(kind, x, z):
                    break

    def fill_weights(self):
        base = [("house", 9), ("house2", 6), ("shed", 6), ("ruin", 4), ("tower", 3), ("bunker", 3), ("cont", 4),
                ("nest", 7), ("wall", 3), ("rocks", 4)]
        extra = {"isle": [("palms", 5), ("hut", 3)],
                 "dustbowl": [("windmill", 2), ("derrick", 2), ("shack", 4), ("cacti", 3), ("tank", 1)],
                 "tundra": [("cabin", 5), ("tank", 2), ("hut", 3), ("fort", 3), ("dish", 1)],
                 "mushroom": [("hut", 4), ("shack", 3), ("fort", 2)]}
        return base + extra.get(self.mkey, extra[self.key])

    def try_fill(self, kind, x, z):
        r, X = self.r, self.X
        st = r.choice(X["fill"])
        if kind in ("house", "house2", "shed", "ruin", "shack", "cabin", "hut"):
            if kind in ("shed", "hut"):
                w, d = r.randint(5, 7), r.randint(5, 7)
            else:
                w, d = r.randint(8, 12), r.randint(7, 11)
            if not self.free(x - 2, z - 2, x + w + 1, z + d + 1):
                return False
            fl = 2 if kind == "house2" else (r.choice((1, 2)) if kind == "ruin" else 1)
            if kind == "shack":
                st = "shack"
            elif kind == "cabin":
                st = "cabin"
            elif kind == "hut":
                st = {"isle": "cottage", "tundra": "cabin"}.get(self.key, st)
            self.house(x, z, x + w - 1, z + d - 1, st, fl, r.sample("nsew", r.randint(1, 2)),
                       ruin=r.uniform(0.35, 0.6) if kind == "ruin" else 0.0)
            return True
        if kind == "tower":
            if not self.free(x - 2, z - 2, x + 5, z + 5):
                return False
            self.tower(x, z, r.randint(8, 12), X["mil"] if r.random() < 0.5 else st)
            return True
        if kind == "bunker":
            w, d = r.randint(7, 9), r.randint(6, 8)
            if not self.free(x - 2, z - 2, x + w + 1, z + d + 1):
                return False
            self.bunker(x, z, x + w - 1, z + d - 1, r.choice("nsew"))
            return True
        if kind == "cont":
            ax = r.random() < 0.5
            k = r.randint(1, 3)
            w, d = (9, 5 * k) if ax else (5 * k, 9)
            if not self.free(x - 2, z - 2, x + w + 1, z + d + 1):
                return False
            for i in range(k):
                if ax:
                    self.container(x, z + 5 * i, True)
                else:
                    self.container(x + 5 * i, z, False)
            return True
        if kind in ("nest", "fort"):
            if not self.free(x - 3, z - 3, x + 3, z + 3):
                return False
            self.nest(x, z, h=2 if kind == "fort" else None)
            return True
        if kind == "wall":
            ln, ax = r.randint(8, 14), r.random() < 0.5
            x2, z2 = (x + ln, z) if ax else (x, z + ln)
            if not self.free(x - 2, z - 2, x2 + 2, z2 + 2):
                return False
            self.wallgap(x, z, ln, ax, r.randint(2, 3))
            if ax:
                self.cr(x + ln // 2, 1, z + r.choice((-1, 1)))
            else:
                self.cr(x + r.choice((-1, 1)), 1, z + ln // 2)
            return True
        if kind == "rocks":
            if not self.free(x - 5, z - 5, x + 5, z + 5):
                return False
            for _ in range(r.randint(2, 4)):
                self.boulder(x + r.randint(-3, 3), z + r.randint(-3, 3), r.randint(1, 2))
            self.reserve(x - 5, z - 5, x + 5, z + 5)
            return True
        if kind == "palms":
            if not self.free(x - 5, z - 5, x + 5, z + 5):
                return False
            for _ in range(r.randint(3, 5)):
                self.tree_any(x + r.randint(-3, 3), z + r.randint(-3, 3), "palm")
            self.reserve(x - 5, z - 5, x + 5, z + 5)
            return True
        if kind == "windmill":
            if not self.free(x - 8, z - 4, x + 12, z + 7):
                return False
            self.windmill(x, z)
            return True
        if kind == "derrick":
            if not self.free(x - 3, z - 3, x + 7, z + 7):
                return False
            self.derrick(x, z)
            return True
        if kind == "cacti":
            if not self.free(x - 5, z - 5, x + 5, z + 5):
                return False
            for _ in range(r.randint(3, 6)):
                cx, cz = x + r.randint(-4, 4), z + r.randint(-4, 4)
                if self.empty(cx - 1, 1, cz - 1, cx + 1, 3, cz + 1) and self.g.get(cx, 0, cz) == self.blk("red_sand"):
                    self.tree_any(cx, cz, "cactus")
            self.boulder(x, z, 1)
            self.reserve(x - 5, z - 5, x + 5, z + 5)
            return True
        if kind == "tank":
            if not self.free(x - 4, z - 4, x + 4, z + 4):
                return False
            self.tank(x, z, r.randint(2, 3), r.randint(4, 7), "white_concrete" if self.key == "tundra" else "light_gray_concrete",
                      "red_concrete")
            self.cr(x + 4, 1, z)
            return True
        if kind == "dish":
            if not self.free(x - 6, z - 6, x + 6, z + 6):
                return False
            self.dish(x, z)
            self.cr(x + 2, 1, z + 3)
            return True
        return False

    def vegetation(self, count, kinds, near=None):
        r, n = self.r, self.n
        placed = 0
        for _ in range(count * 6):
            if placed >= count:
                break
            if near:
                fx, fz, fr = near
                x, z = fx + r.randint(-fr, fr), fz + r.randint(-fr, fr)
            else:
                x, z = r.randint(8, n - 9), r.randint(8, n - 9)
            if not self.free(x - 3, z - 3, x + 3, z + 3) or self.lake[x, z]:
                continue
            kind = r.choice(kinds)
            if kind == "palm" and self.dsea[x, z] > 16:
                kind = "oak"
            self.tree_any(x, z, kind)
            self.reserve(x - 2, z - 2, x + 2, z + 2)
            placed += 1

    def fix_water(self):
        """No air next to the sea surface (y=1), so placed water never spreads."""
        a = self.g.a
        wb = self.blk("water", level="0")
        w = a[:, 1, :] == wb
        nb = np.zeros_like(w)
        nb[1:, :] |= w[:-1, :]; nb[:-1, :] |= w[1:, :]; nb[:, 1:] |= w[:, :-1]; nb[:, :-1] |= w[:, 1:]
        bad = nb & (a[:, 1, :] == 0)
        a[:, 1, :][bad] = self.blk("sand")
        return int(bad.sum())

    def pick_crates(self, lo=360, hi=400, outdoor=160):
        # 2026-12-14: more crates (was 180-240) and some in the open, next to roads, so they can be seen from afar
        a = self.g.a
        soft = {i for i, (nm, _) in enumerate(self.g.pal) if any(s in nm for s in SOFT)}
        rx, rz = np.nonzero(self.road)
        out_c = []
        for _ in range(outdoor * 4):
            if len(out_c) >= outdoor:
                break
            if len(rx) and self.r.random() < 0.7:
                i = self.r.randrange(len(rx))
                x, z = int(rx[i]) + self.r.choice((-3, -2, 2, 3)), int(rz[i]) + self.r.choice((-3, -2, 2, 3))
            else:
                x, z = self.r.randrange(8, self.n - 8), self.r.randrange(8, self.n - 8)
            if not (2 <= x < self.n - 2 and 2 <= z < self.n - 2) or self.wet[x, z] or self.lake[x, z] or self.road[x, z]:
                continue
            out_c.append((x, int(self.hm[x, z]) + 1, z))
        seen, ok = set(), []
        for x, y, z in self.cands + out_c:
            if (x, y, z) in seen or not (2 <= x < self.n - 2 and 2 <= z < self.n - 2 and 1 <= y < H - 2):
                continue
            seen.add((x, y, z))
            if a[x, y, z] or a[x, y + 1, z]:
                continue
            below = int(a[x, y - 1, z])
            if not below or below in soft:
                continue
            ok.append((x, y, z))
        self.r.shuffle(ok)
        best = []
        for md in (9, 8, 7, 6, 5, 4):
            out = []
            for p in ok:
                if len(out) >= hi:
                    break
                if all((p[0] - q[0]) ** 2 + (p[2] - q[2]) ** 2 + ((p[1] - q[1]) * 2) ** 2 >= md * md for q in out):
                    out.append(p)
            best = out
            if len(out) >= lo:
                break
        return sorted(best)


def gen_br(idx, th):
    key, ko, en = th[:3]
    mkey, key = key, BR_BASE.get(key, key)
    env = th[-1]
    b = Royale(idx, th)
    g, P, r, n, X = b.g, b.P, b.r, b.n, b.X
    b.ground(700)
    b.outer(10)
    # ---- land / sea, landmarks, roads
    zr = None
    c = n // 2
    if key == "isle":
        b.make_land({"archipelago": "multi", "swamp": "lumpy"}.get(mkey, "isle"))
        b.dsea = _dist(b.wet, 90)
        b.dsea[b.wet] = 0

        def ok(kind, x, z, rad):
            if not b.main[x, z]:
                return False
            if kind in COASTAL:
                return rad * 0.3 <= b.dsea[x, z] <= rad * 0.75
            return b.dsea[x, z] >= rad + 10
    elif key == "dustbowl":
        zr = r.choice([r.randint(140, 200), r.randint(312, 372)])

        def ok(kind, x, z, rad):
            if kind == "depot":
                return 14 <= abs(z - zr) <= 24
            return abs(z - zr) >= rad + 6
    else:
        def ok(kind, x, z, rad):
            return True
    # 2026-12-16: volcano = a big cone with a stepped crater; glacier = two big frozen lakes (landmarks keep clear)
    VOLC = (c - 140, c + 4, 58)
    BIGLAKES = [(c - 120, c + 120, 62), (c + 125, c - 115, 52)]
    clear_of = {"volcano": [(VOLC[0], VOLC[1], 80)], "mushroom": [(x, z, rr + 10) for x, z, rr in BIGLAKES]}.get(mkey, [])
    if clear_of:
        def ok(kind, x, z, rad, _o=ok):
            return _o(kind, x, z, rad) and all(math.hypot(x - a, z - b_) >= rr + rad + 6 for a, b_, rr in clear_of)
    pois = b.pick_pois(POIS_MAP.get(mkey, POIS[key]), ok)
    b.roads(pois)
    poi_mask = np.zeros((n, n), bool)
    for _, x, z, rad in pois:
        poi_mask[max(x - rad - 4, 0):x + rad + 5, max(z - rad - 4, 0):z + rad + 5] = True
    if zr is not None:
        poi_mask[:, zr - 4:zr + 5] = True
    if key == "isle":
        b.add_ponds(16 if mkey == "swamp" else 3, poi_mask | b.road, (11, 22) if mkey == "swamp" else (7, 13))
        b.dsea = _dist(b.wet, 90)
        b.dsea[b.wet] = 0
    keep = poi_mask | b.road
    # ---- terrain
    if key == "isle":
        for _ in range(60):
            x, z, rad = r.randint(30, n - 30), r.randint(30, n - 30), r.randint(9, 20)
            if b.dsea[x, z] > rad + 6 and not keep[x, z]:
                b.raise_blob(x, z, rad, r.randint(3, 6), T_HILL, "hill", avoid=keep)
        for _ in range(26):
            x, z, rad = r.randint(30, n - 30), r.randint(30, n - 30), r.randint(4, 9)
            if b.dsea[x, z] > rad + 4 and not keep[x, z]:
                b.raise_blob(x, z, rad, r.randint(5, 10), T_ROCK, "cliff", avoid=keep | b.wet)
        shore = (b.dsea <= 3) & (b.dsea > 0) & ~b.wet
        shore[:3, :] = shore[-3:, :] = shore[:, :3] = shore[:, -3:] = False
        b.shore = shore
        b.hm[shore] = np.maximum(b.hm[shore], 1)
        b.cat[shore & (b.hm == 1)] = T_SHORE
        beach = (b.dsea <= 9) & ~b.wet
        g.a[:, 0, :][beach] = b.blk("sand")
        sea_floor = b.npr.random((n, n))
        g.a[:, 0, :][b.wet] = b.blk("sand")
        g.a[:, 0, :][b.wet & (sea_floor < 0.18)] = b.blk("gravel")
        g.a[:, 0, :][b.wet & (sea_floor > 0.93)] = b.blk("clay")
    elif key == "dustbowl":
        if mkey == "volcano":
            vx, vz, vr = VOLC
            x1, z1, d = b.blob(vx, vz, vr)
            h = np.round(18 * np.clip(1 - d * d, 0, 1)).astype(np.int16)
            xs = np.arange(x1, x1 + d.shape[0])[:, None] - vx
            zs = np.arange(z1, z1 + d.shape[1])[None, :] - vz
            rr = np.hypot(xs, zs)
            crater = rr < 18
            h[crater] = np.minimum(h[crater], 12 + (rr[crater] // 5).astype(np.int16))   # steps of one block down
            h[keep[x1:x1 + h.shape[0], z1:z1 + h.shape[1]]] = 0
            sub = b.hm[x1:x1 + h.shape[0], z1:z1 + h.shape[1]]
            csub = b.cat[x1:x1 + h.shape[0], z1:z1 + h.shape[1]]
            up = h > sub
            sub[up] = h[up]
            csub[up] = T_MESA
            b.volcano = (x1, z1, (rr < 5) & (h > 0))
        ridge = r.uniform(0, 3.1)
        for _ in range(500):
            if sum(1 for c in b.blobs if c[0] == T_MESA) >= (30 if mkey == "autumn" else 16 if mkey == "volcano" else 24):
                break
            x, z, rad = r.randint(30, n - 30), r.randint(30, n - 30), r.randint(14, 36)
            if keep[x, z]:
                continue
            if mkey == "volcano" and math.hypot(x - VOLC[0], z - VOLC[1]) < VOLC[2] + rad + 10:
                continue
            if mkey == "autumn":    # long parallel ridges -> canyons between them
                b.raise_blob(x, z, r.randint(16, 28), r.randint(8, 14), T_MESA, "mesa", r.uniform(2.6, 3.4),
                             r.uniform(0.35, 0.5), ridge + r.uniform(-0.15, 0.15), avoid=keep)
                continue
            b.raise_blob(x, z, rad, r.randint(7, 16), T_MESA, "mesa", r.uniform(0.7, 1.4), r.uniform(0.7, 1.4),
                         r.uniform(0, 3.1), avoid=keep)
        for _ in range(40):
            x, z = r.randint(20, n - 20), r.randint(20, n - 20)
            if not keep[x, z]:
                b.raise_blob(x, z, r.randint(2, 4), r.randint(8, 15), T_MESA, "mesa", avoid=keep)
        for _ in range(30):
            x, z = r.randint(20, n - 20), r.randint(20, n - 20)
            if not keep[x, z]:
                b.raise_blob(x, z, r.randint(8, 16), r.randint(2, 3), T_HILL, "hill", 1.6, 0.7, r.uniform(0, 3.1), avoid=keep)
        # canyons: carve winding passages through the mesas
        for _ in range(6):
            x, z = r.randint(60, n - 60), r.randint(60, n - 60)
            ang = r.uniform(0, 6.3)
            for i in range(160):
                ang += r.uniform(-0.25, 0.25)
                x += math.cos(ang) * 2
                z += math.sin(ang) * 2
                xi, zi = int(x), int(z)
                if not (10 < xi < n - 10 and 10 < zi < n - 10):
                    break
                w = 3 + (i % 7 == 0)
                b.hm[xi - w:xi + w + 1, zi - w:zi + w + 1] = 0
    else:
        # frozen lakes (one under each ice camp) and a few more
        lakes = [(x, z, rad) for kind, x, z, rad in pois if kind == "icecamp"]
        if mkey == "mushroom":
            lakes = BIGLAKES + lakes
        for _ in range(200):
            if len(lakes) >= (9 if mkey == "mushroom" else 7):
                break
            x, z, rad = r.randint(50, n - 50), r.randint(50, n - 50), r.randint(14, 26)
            if not keep[max(x - rad, 0):x + rad, max(z - rad, 0):z + rad].any():
                lakes.append((x, z, rad))
        for x, z, rad in lakes:
            x1, z1, d = b.blob(x, z, rad * 0.9)
            m = d < 1
            b.lake[x1:x1 + d.shape[0], z1:z1 + d.shape[1]] |= m
        lk = b.npr.random((n, n))
        if mkey == "mushroom":      # still ponds (water at y 0, closed in by the ground around them)
            g.a[:, 0, :][b.lake] = b.blk("water", level="0")
        else:
            g.a[:, 0, :][b.lake] = b.blk("packed_ice")
            g.a[:, 0, :][b.lake & (lk < 0.35)] = b.blk("blue_ice")
        for _ in range(400):
            if sum(1 for c in b.blobs if c[0] == T_CLIFF) >= 14:
                break
            x, z, rad = r.randint(30, n - 30), r.randint(30, n - 30), r.randint(10, 20)
            if keep[x, z] or b.lake[x, z]:
                continue
            b.raise_blob(x, z, rad, r.randint(7, 14), T_CLIFF, "cliff", r.uniform(1.6, 2.6), r.uniform(0.5, 0.8),
                         r.uniform(0, 3.1), avoid=keep | b.lake)
        for _ in range(60):
            x, z = r.randint(20, n - 20), r.randint(20, n - 20)
            if not keep[x, z] and not b.lake[x, z]:
                b.raise_blob(x, z, r.randint(6, 14), r.randint(1, 3), T_DRIFT, "hill", r.uniform(1, 2), r.uniform(0.5, 1),
                             r.uniform(0, 3.1), avoid=keep | b.lake)
    # roads cut through raised ground (not through the sea / beach)
    cut = b.road & ~b.shore & ~b.wet
    b.hm[cut] = 0
    b.materialize()
    if getattr(b, "volcano", None):     # magma at the bottom of the crater
        x1, z1, m = b.volcano
        for dx, dz in zip(*np.nonzero(m)):
            x, z = x1 + int(dx), z1 + int(dz)
            g.a[x, int(b.hm[x, z]), z] = b.blk("magma_block")
    if key == "isle":
        g.a[:, 1, :][b.wet] = b.blk("water", level="0")
    if zr is not None:
        b.railway(zr)
    b.occ |= (b.hm > 0) | b.wet | b.shore
    b.paint_roads()
    # ---- ramps up raised ground + lookouts on top
    ramp_blk = {"isle": ("stone", "stone_stairs"), "dustbowl": ("red_sandstone", "red_sandstone_stairs"),
                "tundra": ("stone_bricks", "stone_brick_stairs")}[key]
    for cat, x, z, top in b.blobs:
        if top >= 5 and cat in (T_MESA, T_CLIFF, T_ROCK):
            made = 0
            for d in r.sample("nsew", 4):
                if made < (2 if top >= 8 else 1) and b.ramp(x, z, d, *ramp_blk):
                    made += 1
            if not made:
                continue
            if cat != T_ROCK and r.random() < 0.8:
                b.top_hut(x, z, r.choice(X["fill"]))
            elif b.hm[x, z] == top:
                b.cr(x, top + 1, z)
    # ---- landmarks
    for kind, x, z, rad in pois:
        if kind in ("town", "village", "cabins", "adobe", "hamlet"):
            styles = {"cabins": ("cabin", "cabin", "module"), "adobe": ("adobe", "sand"),
                      "hamlet": ("shack", "brick")}.get(kind, X["town"])
            big = kind == "town"
            b.town(x, z, rad, styles, 26 if big else 14)
            if kind == "hamlet":
                for _ in range(3):
                    p = b.spot(x, z, rad, 12, 9, 1)
                    if p:
                        b.windmill(p[0] + 7, p[1] + 3)
            if kind == "cabins":
                for _ in range(2):
                    p = b.spot(x, z, rad, 5, 5)
                    if p:
                        b.tower(p[0], p[1], 9, "cabin")
        elif kind == "compound":
            b.compound(x, z, rad, X["mil"])
        elif kind == "ruins":
            b.ruins(x, z, rad, X["fill"])
        elif kind == "harbor":
            b.yard(x, z, rad, X["store"])
            b.piers_near(x, z, rad + 6, 3, 5, 24, "dock")
        elif kind == "lighthouse":
            best = None
            for _ in range(600):
                px, pz = x + r.randint(-rad, rad), z + r.randint(-rad, rad)
                if 7 <= b.dsea[px, pz] <= 11 and b.free(px - 6, pz - 6, px + 6, pz + 6):
                    best = (px, pz)
                    break
            if best:
                b.lighthouse(*best)
            for _ in range(3):
                w, d = r.randint(8, 11), r.randint(7, 9)
                p = b.spot(x, z, rad, w, d)
                if p:
                    b.house(p[0], p[1], p[0] + w - 1, p[1] + d - 1, r.choice(("white", "cottage")), r.choice((1, 2)), r.sample("nsew", 2))
            b.piers_near(x, z, rad + 6, 1, 3, 16, None)
            b.scatter_cover(x, z, rad, 3)
        elif kind == "fishing":
            for _ in range(10):
                w, d = r.randint(6, 9), r.randint(6, 8)
                p = b.spot(x, z, rad, w, d)
                if p:
                    b.house(p[0], p[1], p[0] + w - 1, p[1] + d - 1, r.choice(("cottage", "dock")), 1,
                            b.doors_to(p[0], p[1], p[0] + w - 1, p[1] + d - 1, x, z, 1))
            b.piers_near(x, z, rad + 8, 3, 3, 18, "cottage")
            b.scatter_cover(x, z, rad, 3)
            b.vegetation(8, ["palm"], (x, z, rad))
        elif kind == "jungle":
            p = b.spot(x, z, rad, 15, 13)
            if p:
                b.house(p[0], p[1], p[0] + 14, p[1] + 12, "stone", 2, "nsew", ruin=0.25, crates=2)
            for _ in range(4):
                w, d = r.randint(7, 10), r.randint(6, 9)
                p = b.spot(x, z, rad, w, d)
                if p:
                    b.house(p[0], p[1], p[0] + w - 1, p[1] + d - 1, "stone", 1, r.sample("nsew", 2), ruin=0.5)
            b.scatter_cover(x, z, rad, 3)
            b.vegetation(30, ["jungle", "jungle", "bush", "palm", "oak"], (x, z, rad))
        elif kind == "ranch":
            p = b.spot(x, z, rad, 16, 11)
            if p:
                b.house(p[0], p[1], p[0] + 15, p[1] + 10, "barn", 2, "ew", dw=4, dh=4, crates=2)
                hay = b.log("hay_block", "y")
                for _ in range(5):
                    hx, hz = r.randint(p[0] + 8, p[0] + 13), r.randint(p[1] + 3, p[1] + 8)
                    if g.get(hx, 1, hz) == 0:
                        g.set(hx, 1, hz, hay)
            p = b.spot(x, z, rad, 11, 9)
            if p:
                b.house(p[0], p[1], p[0] + 10, p[1] + 8, "shack", 2, b.doors_to(p[0], p[1], p[0] + 10, p[1] + 8, x, z, 1))
            p = b.spot(x, z, rad, 22, 16)
            if p:
                b.corral(p[0], p[1], p[0] + 21, p[1] + 15)
            p = b.spot(x, z, rad, 9, 9)
            if p:
                b.silo(p[0] + 4, p[1] + 4)
            p = b.spot(x, z, rad, 12, 9, 1)
            if p:
                b.windmill(p[0] + 7, p[1] + 3)
            for _ in range(3):
                p = b.spot(x, z, rad, 6, 6)
                if p:
                    b.house(p[0], p[1], p[0] + 5, p[1] + 5, "shack", 1, r.sample("nsew", 2))
            b.scatter_cover(x, z, rad, 3)
        elif kind == "oil":
            for _ in range(5):
                p = b.spot(x, z, rad, 7, 7)
                if p:
                    b.derrick(p[0] + 1, p[1] + 1)
            for _ in range(4):
                ax = r.random() < 0.5
                p = b.spot(x, z, rad, 9 if ax else 3, 3 if ax else 9)
                if p:
                    b.pumpjack(p[0] + 1, p[1] + 1, ax)
                    b.cr(p[0] + (4 if ax else 0), 1, p[1] + (0 if ax else 4))
            for _ in range(3):
                p = b.spot(x, z, rad, 9, 9)
                if p:
                    b.tank(p[0] + 4, p[1] + 4, 3, r.randint(5, 8), "light_gray_concrete", "black_concrete")
                    b.cr(p[0], 1, p[1] + 4)
            for _ in range(3):
                w, d = r.randint(8, 11), r.randint(7, 9)
                p = b.spot(x, z, rad, w, d)
                if p:
                    b.house(p[0], p[1], p[0] + w - 1, p[1] + d - 1, r.choice(("shack", "brick")), r.choice((1, 2)), r.sample("nsew", 2))
            b.scatter_cover(x, z, rad, 3)
        elif kind == "gas":
            b.gas_station(x, z, rad)
        elif kind == "depot":
            b.depot(x, z, rad, zr)
        elif kind == "base":
            b.research_base(x, z, rad)
        elif kind == "radar":
            for _ in range(2):
                p = b.spot(x, z, rad, 12, 12)
                if p:
                    b.radar(p[0], p[1], r.choice(("lab", "module")))
            p = b.spot(x, z, rad, 11, 11)
            if p:
                b.dish(p[0] + 5, p[1] + 5)
            p = b.spot(x, z, rad, 7, 7)
            if p:
                b.comm_tower(p[0] + 2, p[1] + 2)
            for _ in range(2):
                w, d = r.randint(8, 11), r.randint(7, 9)
                p = b.spot(x, z, rad, w, d)
                if p:
                    b.house(p[0], p[1], p[0] + w - 1, p[1] + d - 1, "module", 1, r.sample("nsew", 2))
            b.scatter_cover(x, z, rad, 3)
        elif kind == "yard":
            b.yard(x, z, rad, "depot", 2)
        elif kind == "fuel":
            for _ in range(6):
                p = b.spot(x, z, rad, 9, 9)
                if p:
                    b.tank(p[0] + 4, p[1] + 4, r.randint(3, 4), r.randint(5, 8), "white_concrete", "red_concrete")
                    b.cr(p[0], 1, p[1])
            p = b.spot(x, z, rad, 10, 8)
            if p:
                b.house(p[0], p[1], p[0] + 9, p[1] + 7, "depot", 1, "nsew", roof_access=True)
            b.scatter_cover(x, z, rad, 4)
        elif kind == "icecamp":
            for _ in range(8):
                w, d = r.randint(5, 7), r.randint(5, 7)
                p = b.spot(x, z, rad, w, d)
                if p:
                    b.house(p[0], p[1], p[0] + w - 1, p[1] + d - 1, r.choice(("cabin", "module")), 1, r.sample("nsew", 2))
            b.scatter_cover(x, z, rad, 4)
    # ---- isle extras: islets with huts and bridges, shipwrecks
    if key == "isle":
        for x, z, rad in b.islets:
            k = r.random()
            if k < 0.5:
                p = b.spot(x, z, max(rad - 3, 5), 7, 7, 1)
                if p:
                    b.house(p[0], p[1], p[0] + 6, p[1] + 6, "cottage", 1, r.sample("nsew", 2))
            elif k < 0.8:
                p = b.spot(x, z, max(rad - 3, 5), 8, 7, 1)
                if p:
                    b.bunker(p[0], p[1], p[0] + 7, p[1] + 6, r.choice("nsew"))
            else:
                p = b.spot(x, z, max(rad - 3, 5), 4, 4, 2)
                if p:
                    b.tower(p[0], p[1], 9, "dock")
            b.vegetation(4, ["palm"], (x, z, rad))
            b.cr(x, 1, z)
            # bridge to the main island in the direction with the shortest stretch of water
            best = None
            for dname, (ddx, ddz) in DIRS.items():
                sx, sz = x, z
                while 3 < sx < n - 4 and 3 < sz < n - 4 and not b.wet[sx, sz]:
                    sx, sz = sx + ddx, sz + ddz
                ex, ez, k = sx, sz, 0
                while 3 < ex < n - 4 and 3 < ez < n - 4 and b.wet[ex, ez]:
                    ex, ez, k = ex + ddx, ez + ddz, k + 1
                if 3 < ex < n - 4 and 3 < ez < n - 4 and b.main[ex, ez] and (best is None or k < best[0]):
                    best = (k, dname, sx - ddx, sz - ddz)
            if best and best[0] <= 70:
                b.pier(best[2], best[3], best[1], 3, 80, None, to_land=True)
        made = 0
        for _ in range(3000):
            if made >= 3:
                break
            x, z = r.randint(10, n - 40), r.randint(10, n - 40)
            if b.wet[x, z] and b.wreck(x, z, r.random() < 0.5):
                made += 1
    # ---- dustbowl: trains standing on the railway
    if zr is not None:
        x = r.randint(8, 30)
        while x < n - 20:
            k = r.randint(2, 5)
            for j in range(k):
                if x + 10 >= n - 6:
                    break
                b.boxcar(x, zr, "loco" if j == 0 and r.random() < 0.6 else "box")
                x += 11
            x += r.randint(18, 45)
    # ---- small structures everywhere that is still open
    b.filler(17)
    # ---- vegetation + extra cover
    if key == "isle":
        for _ in range(14):
            fx, fz = r.randint(40, n - 40), r.randint(40, n - 40)
            if b.dsea[fx, fz] > 20:
                b.vegetation(22, ["oak", "oak", "jungle", "bush"], (fx, fz, 24))
        b.vegetation(160, ["palm", "palm", "bush"])
    elif key == "dustbowl":
        b.vegetation(140, ["dead", "dead", "cactus"])
    elif mkey == "mushroom":
        for _ in range(18):
            fx, fz = r.randint(30, n - 30), r.randint(30, n - 30)
            b.vegetation(16, ["mushroom", "mushroom", "bush", "oak"], (fx, fz, 24))
        b.vegetation(60, ["mushroom"])
    else:
        for _ in range(16):
            fx, fz = r.randint(30, n - 30), r.randint(30, n - 30)
            b.vegetation(24, ["spruce", "spruce", "bush"], (fx, fz, 22))
    for _ in range(500):
        x, z = r.randint(8, n - 9), r.randint(8, n - 9)
        if b.free(x - 2, z - 2, x + 3, z + 3):
            if r.random() < 0.4:
                b.boulder(x, z, 1)
            else:
                b.cover(x, z)
                b.reserve(x - 1, z - 1, x + 2, z + 2)
    if key == "isle":
        b.fix_water()
    crates = b.pick_crates()
    ffa = []
    for md in (45, 40, 36, 32, 28):
        ffa = b.spawns(48, md, 12, n - 13, 30000)
        if len(ffa) >= 44:
            break
    add_lights(g)
    g.check_gravity(key)
    meta = dict(key=mkey, ko=ko, en=en, kind="b", ox=BX, oz=BZ, size=BS, ffa=ffa, env=env, crates=crates, ev=EV_OF.get(mkey, 0))
    import gimmicks
    meta["ev"], meta["ev2"] = gimmicks.PLAN_BR[mkey]
    return g, meta


def data_fn(k, meta):
    ox, oz = meta["ox"], meta["oz"]
    pt = lambda x, z: f"{{x:{ox + x + 0.5}d,y:{AY + 1}d,z:{oz + z + 0.5}d,r:0f}}"
    ffa = ",".join(pt(x, z) for x, z in meta["ffa"])
    drops = ",".join(pt(x, z) for x, z in meta.get("drops", []))
    half = meta["size"] // 2
    west = [(x, z) for x, z in meta["ffa"] if x < half] or meta["ffa"]
    east = [(x, z) for x, z in meta["ffa"] if x >= half] or meta["ffa"]
    t = ",".join(pt(x, z) for x, z in west)
    ct = ",".join(pt(x, z) for x, z in east)
    # crates are (x, y, z) with y counted from the bottom layer of the map (1 = standing on the ground)
    cr = ",".join(f"{{x:{ox + c[0] + 0.5}d,y:{AY + (c[1] if len(c) == 3 else 1)}d,z:{oz + c[-1] + 0.5}d}}" for c in meta["crates"])
    half = meta["size"] // 2
    biome, time, wx = meta["env"]
    return (f'data modify storage tinp:map cur set value {{k:{k},key:"{meta["key"]}",ko:"{meta["ko"]}",kind:"{meta["kind"]}",ffa:[{ffa}],'
            f'nffa:{len(meta["ffa"]) - 1},t:[{t}],ct:[{ct}],nt:{len(west) - 1},nct:{len(east) - 1},crates:[{cr}],cx:{ox + half},cz:{oz + half},size:{meta["size"]},'
            f'drops:[{drops}],ndrops:{len(meta.get("drops", [])) - 1},cdrops:{len(meta.get("drops", []))},sites:0,ev:{meta.get("ev", 0)},'
            f'time:{time},wx:"{wx}",caps:[{caps_snbt(meta.get("caps", []), ox, oz, AY + 1)}]{_gim_snbt(meta, ox, oz)}{_gs_snbt(meta)}}}')
