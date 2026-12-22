"""Procedural map generator -> structure tiles (.nbt) + map data functions.

Medium maps: 160 x 32 x 160. One map serves Breach (bomb sites A/B), Domination (3 points)
and Hostage (hostage house + rescue zone) as well as FFA spawns.
"""
import random
import numpy as np
import nbt

AX, AY, AZ = 1000, 64, 1000          # arena origin (floor layer)
MS, MH = 128, 32                      # medium size / height (2026-12-15: 160 -> 128)
TILE = 32


GRAVITY = {"sand", "red_sand", "gravel", "suspicious_sand", "suspicious_gravel", "anvil", "chipped_anvil",
           "damaged_anvil", "scaffolding", "pointed_dripstone", "dragon_egg"}


class Grid:
    def __init__(self, sx, sy, sz):
        self.a = np.zeros((sx, sy, sz), dtype=np.uint16)
        self.pal = [("minecraft:air", {})]
        self.idx = {("minecraft:air", ()): 0}
        self.sx, self.sy, self.sz = sx, sy, sz

    def b(self, name, **props):
        if ":" not in name:
            name = "minecraft:" + name
        key = (name, tuple(sorted(props.items())))
        if key not in self.idx:
            self.idx[key] = len(self.pal)
            self.pal.append((name, dict(props)))
        return self.idx[key]

    def fill(self, x1, y1, z1, x2, y2, z2, blk):
        xa, xb = sorted((x1, x2)); ya, yb = sorted((y1, y2)); za, zb = sorted((z1, z2))
        xa, ya, za = max(xa, 0), max(ya, 0), max(za, 0)
        xb, yb, zb = min(xb, self.sx - 1), min(yb, self.sy - 1), min(zb, self.sz - 1)
        if xa > xb or ya > yb or za > zb:
            return
        self.a[xa:xb + 1, ya:yb + 1, za:zb + 1] = blk

    def set(self, x, y, z, blk):
        if 0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz:
            self.a[x, y, z] = blk

    def get(self, x, y, z):
        return int(self.a[x, y, z])

    def check_gravity(self, name):
        """Sand/gravel fall when nothing is under them. y=0 rests on the barrier layer the loader puts at y=-1
        (map/m*/p*), so only blocks higher up need a solid block below."""
        grav = [k for k, (n, _) in enumerate(self.pal) if n.split(":")[1] in GRAVITY or n.endswith("_concrete_powder")]
        if not grav:
            return
        xs, ys, zs = np.nonzero(np.isin(self.a, grav))
        bad = [(int(x), int(y), int(z)) for x, y, z in zip(xs, ys, zs) if y > 0 and self.a[x, y - 1, z] == 0]
        if bad:
            raise ValueError(f"{name}: {len(bad)} unsupported falling blocks, e.g. {bad[:3]}")

    def tiles(self, tile=TILE):
        out = {}
        for i in range(0, self.sx, tile):
            for j in range(0, self.sz, tile):
                sub = self.a[i:i + tile, :, j:j + tile]
                xs, ys, zs = np.nonzero(sub)
                blocks = [(int(x), int(y), int(z), int(sub[x, y, z])) for x, y, z in zip(xs, ys, zs)]
                used = sorted({s for *_, s in blocks})
                remap = {s: k for k, s in enumerate(used)}
                pal = [self.pal[s] for s in used]
                blocks = [(x, y, z, remap[s]) for x, y, z, s in blocks]
                size = (sub.shape[0], sub.shape[1], sub.shape[2])
                out[(i // tile, j // tile)] = nbt.structure(size, pal, blocks)
        return out


_PASS_EXACT = {"air", "cave_air", "void_air", "light", "water", "snow", "short_grass", "tall_grass", "fern", "large_fern",
               "dead_bush", "vine", "ladder", "rail", "tripwire", "cobweb", "lantern", "soul_lantern", "torch",
               "wall_torch", "dandelion", "poppy", "blue_orchid", "allium", "azure_bluet", "oxeye_daisy", "cornflower",
               "lily_of_the_valley", "sunflower", "lilac", "rose_bush", "peony", "seagrass", "brown_mushroom",
               "red_mushroom", "sweet_berry_bush", "lily_pad", "scaffolding"}
_PASS_END = ("_carpet", "_button", "_pressure_plate", "_sign", "_banner", "_sapling", "_tulip", "_torch")


def _passable(name):
    n = name.split(":", 1)[1]
    return n in _PASS_EXACT or n.endswith(_PASS_END)


def walk_mask(g):
    """2026-12-15 (user report: spawning outside the play area, sealed off, mostly on the hedge maze): the largest
    4-connected area a player can walk at ground level (floor at y 0 with 2 free blocks above, or a 1-block step
    with 2 free blocks above it). Spawns and conquest points are only picked inside it. Call before add_lights."""
    from collections import deque
    pas = np.array([_passable(nm) for nm, _ in g.pal], dtype=bool)
    sol = ~pas[g.a[:, 0:4, :]]
    walk = (sol[:, 0, :] & ~sol[:, 1, :] & ~sol[:, 2, :]) | (sol[:, 1, :] & ~sol[:, 2, :] & ~sol[:, 3, :])
    sx, sz = walk.shape
    comp = np.zeros((sx, sz), dtype=np.int32)
    best, best_n, cid = 0, 0, 0
    for x0 in range(sx):
        col = walk[x0]
        for z0 in range(sz):
            if not col[z0] or comp[x0, z0]:
                continue
            cid += 1
            comp[x0, z0] = cid
            q, cnt = deque([(x0, z0)]), 0
            while q:
                x, z = q.popleft()
                cnt += 1
                for nx, nz in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                    if 0 <= nx < sx and 0 <= nz < sz and walk[nx, nz] and not comp[nx, nz]:
                        comp[nx, nz] = cid
                        q.append((nx, nz))
            if cnt > best_n:
                best, best_n = cid, cnt
    g.walk = comp == best
    return g.walk


def reach(g, x, z):
    w = getattr(g, "walk", None)
    return w is None or bool(w[x, z])


def pick_caps(g, size, axis, key):
    """Conquest points (2026-12-15): 3 open spots (A, B, C) spread along the axis the two teams face each other on
    (medium maps: z, small maps: x), chosen per map so every map has its own points. Prefers a 5x5 (then 3x3) patch
    of open floor; returns [(x, z), ...] in map coordinates."""
    r = random.Random("caps-" + key)
    out = []
    for lo, hi in ((0.18, 0.34), (0.42, 0.58), (0.66, 0.82)):
        got = None
        for half in (2, 1, 0):
            for _ in range(4000):
                a = r.randint(int(size * lo), int(size * hi))
                b = r.randint(int(size * 0.15), int(size * 0.85))
                x, z = (b, a) if axis == "z" else (a, b)
                if x - half < 1 or z - half < 1 or x + half >= size - 1 or z + half >= size - 1:
                    continue
                if not g.a[x - half:x + half + 1, 0, z - half:z + half + 1].all():
                    continue
                if g.a[x - half:x + half + 1, 1:4, z - half:z + half + 1].any():
                    continue
                if any((x - px) ** 2 + (z - pz) ** 2 < (size * 0.18) ** 2 for px, pz in out):
                    continue
                if not reach(g, x, z):
                    continue
                got = (x, z)
                break
            if got:
                break
        out.append(got or (size // 2, int(size * (lo + hi) / 2)) if axis == "z" else got or (int(size * (lo + hi) / 2), size // 2))
    return out


def caps_snbt(caps, ox, oz, y):
    return ",".join(f'{{x:{ox + x + 0.5}d,y:{y}d,z:{oz + z + 0.5}d,n:"{n}"}}' for n, (x, z) in zip("ABC", caps))


def add_lights(g, spacing=6, off=3):
    """Invisible light blocks (level 15) on a grid, 3 blocks above every floor/roof/ground surface.
    Many maps are set at dusk/night or in rain, and rooms had no light source at all (2026-12-13: maps too dark)."""
    lt = g.b("light", level="15", waterlogged="false")
    a = g.a
    for x in range(off, g.sx, spacing):
        for z in range(off, g.sz, spacing):
            solid = a[x, :, z] != 0
            y = 1
            while y < g.sy - 1:
                if solid[y - 1] and not solid[y]:
                    top = y
                    while top < g.sy and not solid[top]:
                        top += 1
                    clear = top - y
                    if clear >= 2:
                        a[x, y + min(2, clear - 1), z] = lt
                    y = top
                else:
                    y += 1


# ---------------------------------------------------------------- themes
THEMES = [
    # key, ko, en, ground, ground2, path, wall, wall2, roof, trim, cover, crate, accent, stairs, prop, two_story
    ("dune", "사막 성채", "Dune Citadel", "sand", "smooth_sandstone", "cut_sandstone", "sandstone", "cut_sandstone",
     "smooth_sandstone", "chiseled_sandstone", "sandstone_wall", "barrel", "orange_terracotta", "sandstone_stairs", "palm", 0.35),
    ("reactor", "원자로 9호", "Reactor Nine", "gray_concrete", "light_gray_concrete", "polished_andesite", "light_gray_concrete",
     "cyan_terracotta", "gray_concrete", "yellow_concrete", "andesite_wall", "iron_block", "lime_concrete", "andesite_stairs", "tank", 0.5),
    ("oldquarter", "구시가지", "Old Quarter", "cobblestone", "mossy_cobblestone", "stone_bricks", "bricks", "white_terracotta",
     "dark_oak_planks", "spruce_planks", "cobblestone_wall", "spruce_planks", "red_terracotta", "brick_stairs", "tree", 0.6),
    ("port", "화물항", "Cargo Port", "gray_concrete", "stone", "smooth_stone", "light_gray_concrete", "blue_terracotta",
     "gray_concrete", "yellow_concrete", "stone_brick_wall", "spruce_planks", "orange_concrete", "stone_brick_stairs", "container", 0.3),
    ("vault", "금고 지구", "Vaultline", "polished_andesite", "smooth_stone", "quartz_block", "quartz_bricks", "polished_diorite",
     "smooth_quartz", "gold_block", "polished_blackstone_wall", "dark_oak_planks", "light_blue_concrete", "quartz_stairs", "pillar", 0.6),
    ("glasshouse", "온실 단지", "Glasshouse", "grass_block", "moss_block", "coarse_dirt", "white_concrete", "light_gray_concrete",
     "white_concrete", "lime_terracotta", "oak_fence", "oak_planks", "green_concrete", "oak_stairs", "hedge", 0.3),
    ("forge", "제철소", "Forge Works", "black_concrete", "basalt", "polished_blackstone", "polished_blackstone_bricks", "iron_block",
     "blackstone", "orange_concrete", "blackstone_wall", "iron_block", "red_concrete", "blackstone_stairs", "tank", 0.5),
    ("polar", "극지 기지", "Polar Station", "snow_block", "packed_ice", "white_concrete", "white_concrete", "light_blue_terracotta",
     "light_gray_concrete", "red_concrete", "diorite_wall", "spruce_planks", "red_concrete", "diorite_stairs", "container", 0.35),
    ("serverfarm", "서버 팜", "Server Farm", "gray_concrete", "black_concrete", "smooth_stone", "light_gray_concrete", "gray_concrete",
     "white_concrete", "cyan_concrete", "andesite_wall", "black_concrete", "cyan_concrete", "andesite_stairs", "rack", 0.55),
    ("jungle", "정글 사원", "Jungle Temple", "grass_block", "moss_block", "mossy_stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks",
     "mossy_cobblestone", "chiseled_stone_bricks", "mossy_stone_brick_wall", "jungle_planks", "lime_terracotta", "mossy_stone_brick_stairs", "tree", 0.45),
    ("neon", "네온 골목", "Neon Alley", "black_concrete", "gray_concrete", "polished_deepslate", "deepslate_tiles", "black_concrete",
     "polished_deepslate", "magenta_concrete", "deepslate_tile_wall", "purple_concrete", "light_blue_concrete", "deepslate_tile_stairs", "sign", 0.65),
    ("canyon", "협곡 철도", "Canyon Rail", "red_sand", "terracotta", "smooth_red_sandstone", "red_sandstone", "orange_terracotta",
     "cut_red_sandstone", "spruce_log", "red_sandstone_wall", "spruce_planks", "yellow_terracotta", "red_sandstone_stairs", "rock", 0.3),
    ("sakura", "벚꽃 정원", "Sakura Court", "grass_block", "moss_block", "stone_bricks", "white_terracotta", "cherry_planks",
     "dark_oak_planks", "cherry_log", "stone_brick_wall", "cherry_planks", "pink_concrete", "cherry_stairs", "sakura", 0.4),
    ("skyline", "스카이라인", "Skyline", "smooth_stone", "light_gray_concrete", "polished_andesite", "gray_concrete", "light_blue_terracotta",
     "light_gray_concrete", "white_concrete", "andesite_wall", "iron_block", "yellow_concrete", "andesite_stairs", "pillar", 0.7),
    ("metro", "지하철 환승역", "Metro Junction", "polished_andesite", "smooth_stone", "white_concrete", "white_terracotta", "light_gray_concrete",
     "gray_concrete", "yellow_concrete", "andesite_wall", "gray_concrete", "orange_concrete", "andesite_stairs", "pillar", 0.4),
    ("orbital", "궤도 연구소", "Orbital Lab", "white_concrete", "light_gray_concrete", "smooth_quartz", "quartz_block", "white_concrete",
     "smooth_quartz", "light_blue_concrete", "diorite_wall", "iron_block", "blue_concrete", "quartz_stairs", "tank", 0.5),
    ("mesa", "메사 전초기지", "Mesa Outpost", "red_sand", "coarse_dirt", "brown_terracotta", "brown_terracotta", "light_gray_terracotta",
     "dark_oak_planks", "spruce_log", "cobblestone_wall", "spruce_planks", "orange_terracotta", "spruce_stairs", "rock", 0.35),
    ("bay", "난파선 만", "Shipwreck Bay", "sand", "gravel", "spruce_planks", "spruce_planks", "dark_oak_planks",
     "dark_oak_planks", "stripped_spruce_log", "spruce_fence", "barrel", "cyan_terracotta", "spruce_stairs", "container", 0.4),
]


# 2026-12-15 (user request: more maps): 4 medium (128) and 8 large (256) themes, appended (older numbers stay)
MED2 = [
    ("refinery", "정유 공장", "Refinery", "gray_concrete", "black_concrete", "polished_andesite", "light_gray_concrete", "orange_terracotta",
     "gray_concrete", "yellow_concrete", "andesite_wall", "iron_block", "orange_concrete", "andesite_stairs", "tank", 0.4),
    ("monastery", "산중 수도원", "Mountain Monastery", "stone", "andesite", "stone_bricks", "stone_bricks", "spruce_planks",
     "dark_oak_planks", "spruce_log", "stone_brick_wall", "spruce_planks", "red_concrete", "stone_brick_stairs", "tree", 0.5),
    ("safari", "사파리 캠프", "Safari Camp", "coarse_dirt", "grass_block", "dirt_path", "acacia_planks", "stripped_acacia_log",
     "acacia_planks", "orange_terracotta", "acacia_fence", "barrel", "yellow_terracotta", "acacia_stairs", "rock", 0.3),
    ("embassy", "대사관 거리", "Embassy Row", "polished_andesite", "smooth_stone", "quartz_block", "white_terracotta", "light_gray_terracotta",
     "smooth_quartz", "gold_block", "polished_blackstone_wall", "dark_oak_planks", "blue_concrete", "quartz_stairs", "pillar", 0.6),
]
LARGE = [
    ("megacity", "메가시티", "Megacity", "gray_concrete", "light_gray_concrete", "black_concrete", "light_gray_concrete", "cyan_terracotta",
     "gray_concrete", "white_concrete", "andesite_wall", "iron_block", "yellow_concrete", "andesite_stairs", "sign", 0.75),
    ("railyard", "대륙 조차장", "Continental Railyard", "gravel", "stone", "polished_andesite", "bricks", "gray_concrete",
     "dark_oak_planks", "spruce_log", "stone_brick_wall", "spruce_planks", "red_concrete", "brick_stairs", "container", 0.35),
    ("fortress", "사막 요새", "Desert Fortress", "sand", "smooth_sandstone", "cut_sandstone", "sandstone", "cut_red_sandstone",
     "smooth_sandstone", "chiseled_sandstone", "sandstone_wall", "barrel", "orange_terracotta", "sandstone_stairs", "palm", 0.5),
    ("harbor", "대형 항만", "Grand Harbor", "gray_concrete", "stone", "smooth_stone", "light_gray_concrete", "blue_terracotta",
     "gray_concrete", "orange_concrete", "stone_brick_wall", "spruce_planks", "cyan_concrete", "stone_brick_stairs", "container", 0.4),
    ("campus", "대학 캠퍼스", "University Campus", "grass_block", "moss_block", "bricks", "bricks", "white_terracotta",
     "dark_oak_planks", "stone_bricks", "oak_fence", "oak_planks", "green_concrete", "brick_stairs", "tree", 0.6),
    ("hillside", "언덕 마을", "Hillside Village", "grass_block", "coarse_dirt", "dirt_path", "white_terracotta", "orange_terracotta",
     "spruce_planks", "stripped_oak_log", "cobblestone_wall", "barrel", "light_blue_terracotta", "spruce_stairs", "tree", 0.55),
    ("airbase", "공군 기지", "Air Base", "gray_concrete", "light_gray_concrete", "black_concrete", "light_gray_concrete", "green_terracotta",
     "gray_concrete", "yellow_concrete", "andesite_wall", "iron_block", "lime_concrete", "andesite_stairs", "tank", 0.35),
    ("ancient", "고대 도시", "Ancient City", "deepslate_tiles", "cobbled_deepslate", "polished_deepslate", "deepslate_bricks", "sculk",
     "polished_deepslate", "cracked_deepslate_tiles", "deepslate_brick_wall", "dark_oak_planks", "cyan_concrete", "deepslate_brick_stairs", "pillar", 0.45),
]
# map events of large maps (gimmicks.EVENTS ids); the others have none
LARGE_EV = {"airbase": 1, "megacity": 8, "campus": 4, "fortress": 5}

# key -> (biome, time, weather)
ENV = {
    "refinery": ("plains", 13000, "clear"), "monastery": ("taiga", 5000, "clear"), "safari": ("savanna", 8000, "clear"),
    "embassy": ("plains", 20000, "clear"),
    "megacity": ("plains", 14500, "clear"), "railyard": ("plains", 7000, "rain"), "fortress": ("desert", 6000, "clear"),
    "harbor": ("beach", 1000, "clear"), "campus": ("forest", 9000, "clear"), "hillside": ("meadow", 3000, "clear"),
    "airbase": ("plains", 12000, "clear"), "ancient": ("deep_dark", 18000, "clear"),
    "dune": ("desert", 6000, "clear"), "reactor": ("plains", 1000, "rain"), "oldquarter": ("plains", 12300, "clear"),
    "port": ("beach", 23200, "rain"), "vault": ("plains", 6000, "clear"), "glasshouse": ("flower_forest", 4000, "clear"),
    "forge": ("plains", 14000, "thunder"), "polar": ("snowy_plains", 9000, "rain"), "serverfarm": ("plains", 18000, "clear"),
    "jungle": ("jungle", 2000, "rain"), "neon": ("plains", 18000, "rain"), "canyon": ("badlands", 11500, "clear"),
    "sakura": ("cherry_grove", 23800, "clear"), "skyline": ("plains", 12800, "clear"), "metro": ("plains", 16000, "clear"),
    "orbital": ("snowy_plains", 6000, "clear"), "mesa": ("wooded_badlands", 7000, "clear"), "bay": ("beach", 22500, "thunder"),
}

# 2026-12-15 (user decision): map sizes small 64 · medium 128 · large 256 · huge 512. The arena layout below was
# drawn for 160; gen_arena scales every position by size / 160 (medium 0.8, large 1.6).
LX, LY, LZ = 1024, 64, 1600          # large maps (256) origin, chunk-aligned: clear of the medium (z 1000..1127) and huge (2000..) maps
LS = 256
BASE = 160


# 2026-12-16 (user report: the medium / large maps all looked the same - every one had the 3 lanes + 2 cross roads):
# six street layouts. Roads are rectangles (x1, z1, x2, z2) or diagonal bands ("d", x1, z1, x2, z2, half width) in the
# 160 grid; the defenders' side (blue, ct) is the top (small z), the attackers' (red, t) the bottom, bomb sites A/B
# stay on the defenders' side. dens = building count factor.
STYLES = ["lanes", "plaza", "zigzag", "grid", "ring", "cross"]
STYLE_KO = {"lanes": "세 갈래 길", "plaza": "중앙 광장", "zigzag": "굽은 길", "grid": "바둑판 시가지", "ring": "순환로",
            "cross": "X자 교차로"}


def _style(name):
    lane = lambda x: (x - 4, 18, x + 4, 141)
    cross = lambda z: (6, z - 3, 153, z + 3)
    if name == "lanes":
        return dict(roads=[lane(30), lane(80), lane(130), cross(55), cross(103)],
                    site={"a": (22, 36), "b": (138, 36)}, dom={"a": (30, 80), "c": (80, 80), "b": (130, 80)},
                    house=(58, 26, 74, 44), dens=1.0)
    if name == "plaza":
        return dict(roads=[lane(20), lane(140), cross(40), cross(120), (55, 60, 105, 100), (76, 18, 84, 60), (76, 100, 84, 141)],
                    site={"a": (46, 34), "b": (114, 34)}, dom={"a": (20, 80), "c": (80, 80), "b": (140, 80)},
                    house=(96, 104, 112, 118), dens=0.9)
    if name == "zigzag":
        return dict(roads=[(26, 18, 34, 70), (26, 66, 60, 74), (52, 66, 60, 141), (100, 18, 108, 94), (100, 86, 138, 94),
                           (130, 86, 138, 141), (6, 112, 153, 118), (36, 37, 124, 43)],
                    site={"a": (20, 36), "b": (140, 36)}, dom={"a": (56, 104), "c": (80, 115), "b": (104, 60)},
                    house=(70, 48, 86, 62), dens=1.0)
    if name == "grid":
        return dict(roads=[(x - 3, 18, x + 3, 141) for x in (16, 56, 104, 144)] + [(6, z - 3, 153, z + 3) for z in (40, 80, 120)],
                    site={"a": (36, 30), "b": (124, 30)}, dom={"a": (36, 100), "c": (80, 80), "b": (124, 100)},
                    house=(66, 48, 94, 64), dens=1.3)
    if name == "ring":
        return dict(roads=[(36, 38, 124, 46), (36, 114, 124, 122), (36, 38, 44, 122), (116, 38, 124, 122),
                           (76, 18, 84, 38), (76, 122, 84, 141), (6, 77, 36, 83), (124, 77, 153, 83)],
                    site={"a": (18, 30), "b": (142, 30)}, dom={"a": (40, 80), "c": (80, 118), "b": (120, 80)},
                    house=(68, 66, 92, 92), dens=1.0)
    if name == "cross":
        return dict(roads=[("d", 14, 20, 146, 140, 5), ("d", 146, 20, 14, 140, 5), (6, 27, 153, 33), (6, 127, 153, 133)],
                    site={"a": (34, 48), "b": (126, 48)}, dom={"a": (50, 108), "c": (80, 80), "b": (110, 108)},
                    house=(70, 36, 90, 52), dens=1.0)
    raise ValueError(name)


def _mirror(st):
    """Left-right mirror of a style (x -> 160 - x)."""
    mx = lambda x: BASE - x
    roads = []
    for r in st["roads"]:
        if r[0] == "d":
            roads.append(("d", mx(r[1]), r[2], mx(r[3]), r[4], r[5]))
        else:
            roads.append((mx(r[2]), r[1], mx(r[0]), r[3]))
    h = st["house"]
    return dict(st, roads=roads, site={k: (mx(x), z) for k, (x, z) in st["site"].items()},
                dom={k: (mx(x), z) for k, (x, z) in st["dom"].items()}, house=(mx(h[2]), h[1], mx(h[0]), h[3]))


def layout(S, style="lanes", mirror=False):
    f = S / BASE
    sc = lambda v: int(round(v * f))
    st = _style(style)
    if mirror:
        st = _mirror(st)
    roadm = np.zeros((S, S), dtype=bool)
    for r in st["roads"]:
        if r[0] == "d":
            _, x1, z1, x2, z2, hw = r
            n = int(max(abs(x2 - x1), abs(z2 - z1)) * f) + 1
            for t in np.linspace(0, 1, n * 2):
                x, z = sc(x1 + (x2 - x1) * t), sc(z1 + (z2 - z1) * t)
                roadm[max(x - hw, 0):x + hw + 1, max(z - hw, 0):z + hw + 1] = True
        else:
            x1, z1, x2, z2 = r
            roadm[sc(x1):sc(x2) + 1, sc(z1):sc(z2) + 1] = True
    roadm[:2, :] = roadm[-2:, :] = roadm[:, :2] = roadm[:, -2:] = False
    return dict(f=f, sc=sc, style=style, roadm=roadm,
                site={k: (sc(x), sc(z)) for k, (x, z) in st["site"].items()},
                dom={k: (sc(x), sc(z)) for k, (x, z) in st["dom"].items()},
                house=tuple(sc(v) for v in st["house"]), dens=st["dens"], rescue=(sc(56), sc(142), sc(104), sc(156)))


def _grow(m, r):
    """m dilated by r cells (square)."""
    out = m.copy()
    for _ in range(r):
        o = out.copy()
        o[1:, :] |= out[:-1, :]; o[:-1, :] |= out[1:, :]; o[:, 1:] |= out[:, :-1]; o[:, :-1] |= out[:, 1:]
        out = o
    return out


def gen_medium(idx, theme):
    return gen_arena(idx, theme, MS, "m", AX, AZ, style=STYLES[idx % len(STYLES)], mirror=(idx // len(STYLES)) % 2 == 1)


def gen_large(idx, theme):
    g, meta = gen_arena(idx, theme, LS, "l", LX, LZ, seed=7000, style=STYLES[(idx + 3) % len(STYLES)])
    return g, meta


def gen_arena(idx, theme, S, kind, ox, oz, seed=1000, style="lanes", mirror=False):
    (key, ko, en, ground, ground2, path, wall, wall2, roof, trim, cover, crate, accent, stairs, prop, two) = theme
    L = layout(S, style, mirror)
    f, sc = L["f"], L["sc"]
    a2 = f * f                                  # area factor for counts
    SITE, DOM, HOUSE, ROAD = L["site"], L["dom"], L["house"], L["roadm"]
    near_road = _grow(ROAD, 3)
    big = S >= 200
    rnd = random.Random(seed + idx)
    g = Grid(S, MH, S)
    B = {n: g.b(v) for n, v in dict(ground=ground, ground2=ground2, path=path, wall=wall, wall2=wall2, roof=roof,
                                       trim=trim, cover=cover, crate=crate, accent=accent).items()}
    if cover.endswith("_wall") or cover.endswith("fence"):
        B["cover"] = g.b(cover)
    g.fill(0, 0, 0, S - 1, 0, S - 1, B["ground"])
    for _ in range(int(90 * a2)):
        x, z = rnd.randrange(S), rnd.randrange(S)
        r = rnd.randrange(2, 6)
        g.fill(x - r, 0, z - r, x + r, 0, z + r, B["ground2"])
    g.a[:, 0, :][ROAD] = B["path"]
    wh = 8 if S >= 128 else 6
    for (x1, z1, x2, z2) in [(0, 0, S - 1, 0), (0, S - 1, S - 1, S - 1), (0, 0, 0, S - 1), (S - 1, 0, S - 1, S - 1)]:
        g.fill(x1, 1, z1, x2, wh, z2, B["wall2"])
        g.fill(x1, wh + 1, z1, x2, wh + 1, z2, B["trim"])
    occupied = np.zeros((S, S), dtype=bool)

    def reserve(x1, z1, x2, z2):
        occupied[max(x1, 0):min(x2, S - 1) + 1, max(z1, 0):min(z2, S - 1) + 1] = True

    occupied |= _grow(ROAD, 1)
    reserve(0, 0, S - 1, sc(21))
    reserve(0, sc(138), S - 1, S - 1)
    for sx, sz in SITE.values():
        reserve(sx - sc(16), sz - sc(12), sx + sc(16), sz + sc(12))
    for dx, dz in DOM.values():
        reserve(dx - 7, dz - 7, dx + 7, dz + 7)
    reserve(*HOUSE)

    st_x = g.b(stairs, facing="east", half="bottom", shape="straight", waterlogged="false")

    def building(x1, z1, x2, z2, floors, doors=("n", "s", "e", "w")):
        h = 5 * floors
        g.fill(x1, 1, z1, x2, h, z2, B["wall"])
        g.fill(x1 + 1, 1, z1 + 1, x2 - 1, h, z2 - 1, 0)
        g.fill(x1, h + 1, z1, x2, h + 1, z2, B["roof"])
        g.fill(x1, h, z1, x2, h, z2, B["trim"]) if floors == 1 else None
        g.fill(x1, 4, z1, x2, 4, z2, B["wall2"])
        g.fill(x1 + 1, 4, z1 + 1, x2 - 1, 4, z2 - 1, 0)
        for fl in range(1, floors):
            fy = 5 * fl
            g.fill(x1 + 1, fy, z1 + 1, x2 - 1, fy, z2 - 1, B["roof"])
            sx0, sz0 = x1 + 1, z1 + 1
            if x2 - x1 >= 8:
                for i in range(4):
                    g.fill(sx0 + i, fy - 4, sz0, sx0 + i, fy - 4 + i - 1, sz0, B["wall"]) if i > 0 else None
                    g.set(sx0 + i, fy - 4 + i, sz0, st_x)
                g.fill(sx0, fy, sz0, sx0 + 3, fy, sz0 + 1, 0)
        for fl in range(floors):
            wy = 5 * fl + 2
            for x in range(x1 + 2, x2 - 1, 3):
                g.fill(x, wy, z1, x, wy + 1, z1, 0); g.fill(x, wy, z2, x, wy + 1, z2, 0)
            for z in range(z1 + 2, z2 - 1, 3):
                g.fill(x1, wy, z, x1, wy + 1, z, 0); g.fill(x2, wy, z, x2, wy + 1, z, 0)
        mx, mz = (x1 + x2) // 2, (z1 + z2) // 2
        for d in doors:
            if d == "n": g.fill(mx - 1, 1, z1, mx, 3, z1, 0)
            if d == "s": g.fill(mx - 1, 1, z2, mx, 3, z2, 0)
            if d == "w": g.fill(x1, 1, mz - 1, x1, 3, mz, 0)
            if d == "e": g.fill(x2, 1, mz - 1, x2, 3, mz, 0)
        for _ in range((x2 - x1) * (z2 - z1) // 60):
            cx, cz = rnd.randint(x1 + 2, x2 - 2), rnd.randint(z1 + 3, z2 - 2)
            g.set(cx, 1, cz, B["crate"])

    # large maps: a few tall landmarks (3 floors) first, then the usual parcels
    wmin, wmax = (8, 20) if big else (6, 13)
    attempts, placed, target = 0, 0, int(48 * a2 * L["dens"])
    if big:
        for _ in range(400):
            if placed >= 6:
                break
            w, d = rnd.randint(14, 22), rnd.randint(12, 18)
            x1, z1 = rnd.randint(4, S - 5 - w), rnd.randint(sc(23), sc(136) - d)
            if occupied[x1 - 2:x1 + w + 3, z1 - 2:z1 + d + 3].any():
                continue
            building(x1, z1, x1 + w, z1 + d, 3 if MH >= 18 else 2, rnd.sample(["n", "s", "e", "w"], 3))
            reserve(x1 - 1, z1 - 1, x1 + w + 1, z1 + d + 1)
            placed += 1
    while attempts < 6000 and placed < target:
        attempts += 1
        w, d = rnd.randint(wmin, wmax), rnd.randint(wmin, max(wmin, wmax - 1))
        x1, z1 = rnd.randint(3, S - 4 - w), rnd.randint(sc(23), sc(136) - d)
        x2, z2 = x1 + w, z1 + d
        if x1 < 3 or z1 < 3 or occupied[x1 - 2:x2 + 3, z1 - 2:z2 + 3].any():
            continue
        floors = 2 if rnd.random() < two else 1
        doors = rnd.sample(["n", "s", "e", "w"], rnd.randint(2, 4))
        building(x1, z1, x2, z2, floors, doors)
        reserve(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
        placed += 1

    hx1, hz1, hx2, hz2 = HOUSE
    building(hx1, hz1, hx2, hz2, 1, ("s", "e", "w"))
    g.fill(hx1 + 2, 0, hz1 + 2, hx2 - 2, 0, hz2 - 2, B["accent"])

    for _ in range(int(60 * a2)):
        x, z = rnd.randint(4, S - 20), rnd.randint(sc(24), sc(130))
        ln = rnd.randint(8, 18) if S >= 128 else rnd.randint(6, 12)
        horiz = rnd.random() < 0.5
        x2, z2 = (x + ln, z) if horiz else (x, z + ln)
        if occupied[x - 1:x2 + 2, z - 1:z2 + 2].any():
            continue
        g.fill(x, 1, z, x2, 3, z2, B["wall2"])
        gap = rnd.randint(2, ln - 3)
        if horiz:
            g.fill(x + gap, 1, z, x + gap + 1, 3, z, 0)
        else:
            g.fill(x, 1, z + gap, x, 3, z + gap + 1, 0)
        reserve(x - 1, z - 1, x2 + 1, z2 + 1)

    def place_prop(x, z):
        if prop == "tree" or prop == "sakura" or prop == "palm":
            log = g.b({"sakura": "cherry_log", "palm": "jungle_log"}.get(prop, "oak_log"))
            leaf = g.b({"sakura": "cherry_leaves", "palm": "jungle_leaves"}.get(prop, "oak_leaves"), persistent="true",
                       distance="1", waterlogged="false")
            g.fill(x, 1, z, x, 4, z, log)
            g.fill(x - 2, 4, z - 2, x + 2, 5, z + 2, leaf)
            g.fill(x - 1, 6, z - 1, x + 1, 6, z + 1, leaf)
        elif prop == "container":
            col = g.b(rnd.choice(["orange_concrete", "blue_concrete", "red_concrete", "green_concrete", "cyan_concrete"]))
            if rnd.random() < 0.5:
                g.fill(x, 1, z, x + 5, 3, z + 2, col)
            else:
                g.fill(x, 1, z, x + 2, 3, z + 5, col)
        elif prop == "tank":
            g.fill(x - 1, 1, z - 1, x + 1, 4, z + 1, B["crate"])
            g.fill(x - 1, 5, z - 1, x + 1, 5, z + 1, B["trim"])
        elif prop == "rack":
            g.fill(x, 1, z, x, 3, z + 4, B["crate"])
        elif prop == "pillar":
            g.fill(x, 1, z, x + 1, 6, z + 1, B["trim"])
        elif prop == "hedge":
            hg = g.b("oak_leaves", persistent="true", distance="1", waterlogged="false")
            g.fill(x, 1, z, x + 4, 2, z, hg)
        elif prop == "rock":
            g.fill(x - 1, 1, z - 1, x + 1, 2, z + 1, B["ground2"])
            g.set(x, 3, z, B["ground2"])
        elif prop == "sign":
            g.fill(x, 1, z, x, 4, z, B["trim"])
            g.fill(x, 4, z - 1, x, 5, z + 1, B["accent"])

    def free_cell(x, z, r=1):
        if x - r < 2 or z - r < 2 or x + r > S - 3 or z + r > S - 3:
            return False
        return not g.a[x - r:x + r + 1, 1:3, z - r:z + r + 1].any()

    for _ in range(int(40 * a2)):
        x, z = rnd.randint(6, S - 8), rnd.randint(sc(24), sc(134))
        if occupied[x, z] or near_road[x, z]:
            continue
        if free_cell(x, z, 3):
            place_prop(x, z)

    def cover_at(x, z):
        r = rnd.random()
        if r < 0.45:
            g.fill(x, 1, z, x + 1, 2, z + 1, B["crate"])
        elif r < 0.7:
            g.set(x, 1, z, B["crate"])
        else:
            if rnd.random() < 0.5:
                g.fill(x, 1, z, x + 3, 1, z, B["cover"])
            else:
                g.fill(x, 1, z, x, 1, z + 3, B["cover"])

    # cover on the roads (about one per 60 road cells, at least 6 apart, not in the spawn strips)
    rx, rz = np.nonzero(ROAD)
    keep = (rz >= sc(26)) & (rz <= sc(136))
    rx, rz = rx[keep], rz[keep]
    covers = []
    for _ in range(len(rx) // 15):
        if len(covers) >= len(rx) // 60:
            break
        i = rnd.randrange(len(rx))
        x, z = int(rx[i]), int(rz[i])
        if all((x - a) ** 2 + (z - b) ** 2 >= 36 for a, b in covers) and free_cell(x, z, 1):
            cover_at(x, z)
            covers.append((x, z))

    letters = {"a": ["01110", "10001", "11111", "10001", "10001"], "b": ["11110", "10001", "11110", "10001", "11110"]}
    for sname, (sx, sz) in SITE.items():
        g.fill(sx - 7, 0, sz - 7, sx + 7, 0, sz + 7, B["accent"])
        g.fill(sx - 6, 0, sz - 6, sx + 6, 0, sz + 6, B["path"])
        for r_, row in enumerate(letters[sname]):
            for c_, ch in enumerate(row):
                if ch == "1":
                    g.set(sx - 2 + c_, 0, sz - 2 + r_, B["accent"])
        for _ in range(6):
            x, z = sx + rnd.randint(-12, 12), sz + rnd.randint(-10, 10)
            if abs(x - sx) > 3 or abs(z - sz) > 3:
                if free_cell(x, z, 1):
                    cover_at(x, z)
    for dname, (dx, dz) in DOM.items():
        for x in range(dx - 4, dx + 5):
            for z in range(dz - 4, dz + 5):
                if 12 <= (x - dx) ** 2 + (z - dz) ** 2 <= 20:
                    g.set(x, 0, z, B["accent"])
        g.set(dx, 0, dz, B["trim"])
    for zc in (sc(21), sc(138)):
        for x in range(8, S - 8, 14):
            g.fill(x, 1, zc, x + 4, 2, zc, B["cover"])

    walk_mask(g)

    def clear_spot(x, z):
        return g.get(x, 0, z) != 0 and not g.a[x, 1:3, z].any() and reach(g, x, z)

    def pick(n, xr, zr, tries=4000):
        pts = []
        for _ in range(tries):
            if len(pts) >= n:
                break
            x, z = rnd.randint(*xr), rnd.randint(*zr)
            if clear_spot(x, z) and all((x - a) ** 2 + (z - b) ** 2 >= 16 for a, b in pts):
                pts.append((x, z))
        return pts

    def_sp = pick(12 if big else 10, (sc(20), sc(140)), (5, max(6, sc(16))))
    atk_sp = pick(12 if big else 10, (sc(20), sc(140)), (S - max(6, sc(17)), S - 6))
    ffa, nffa, dmin = [], (40 if big else 24), (600 if big else 220)
    for _ in range(12000):
        if len(ffa) >= nffa:
            break
        x, z = rnd.randint(6, S - 7), rnd.randint(6, S - 7)
        if clear_spot(x, z) and free_cell(x, z, 1) and all((x - a) ** 2 + (z - b) ** 2 >= dmin for a, b in ffa):
            ffa.append((x, z))
    # skill card / item drop spots (2026-12-15: own list per map, shown in the map info)
    drops = []
    for _ in range(8000):
        if len(drops) >= (24 if big else 12):
            break
        x, z = rnd.randint(8, S - 9), rnd.randint(8, S - 9)
        if clear_spot(x, z) and free_cell(x, z, 1) and all((x - a) ** 2 + (z - b) ** 2 >= dmin * 2 for a, b in drops):
            drops.append((x, z))
    hostage = [(hx1 + 4, hz1 + 5), (hx2 - 4, hz1 + 5)]
    meta = dict(key=key, ko=ko, en=en, t=atk_sp, ct=def_sp, ffa=ffa, hostage=hostage, drops=drops,
                kind=kind, ox=ox, oz=oz, size=S, env=ENV[key], caps=pick_caps(g, S, "z", key),
                site=SITE, dom=DOM, rescue=L["rescue"], style=style)
    import gimmicks
    meta["gim"] = gimmicks.pick(g, S, key, atk_sp + def_sp + ffa + hostage + meta["caps"],
                                int(14 * a2), max(2, int(4 * a2)), max(2, int(4 * a2)))
    # 2026-12-16: the map's own terrain gimmicks + event (gimmicks.PLAN)
    gm = meta["gim"]
    gimmicks.place_more(g, S, key, atk_sp + def_sp + ffa + hostage + meta["caps"] + drops + [(x, z, 13) for x, z in SITE.values()]
                        + [(x, z, 7) for x, z in DOM.values()] + [(w[0], w[1]) for w in gm["bw"]] + gm["brl"] + gm["jp"], meta)
    add_lights(g)
    g.check_gravity(key)
    return g, meta


def map_data_fn(k, meta):
    ox, oz, S = meta["ox"], meta["oz"], meta["size"]

    # points are (x, z) on the ground (feet at AY + 1) or, on the tactical maps (2026-12-24), (x, z, feet layer)
    def fy(p):
        return AY + (p[2] if len(p) > 2 else 1)

    def ap(p, yaw):
        return f"{{x:{ox + p[0] + 0.5}d,y:{fy(p)}d,z:{oz + p[1] + 0.5}d,r:{yaw}f}}"
    t = ",".join(ap(p, 180) for p in meta["t"])
    ct = ",".join(ap(p, 0) for p in meta["ct"])
    ffa = ",".join(ap(p, 0) for p in meta["ffa"])
    hos = ",".join(ap(p, 0) for p in meta["hostage"])
    # 2026-12-22: 돌파전 bases (bomb_layout.py): attackers bt, defenders bct, site radius sr
    bt = ",".join(ap(p, 180) for p in meta["bt"])
    bct = ",".join(ap(p, 0) for p in meta["bct"])
    drops = ",".join(ap(p, 0) for p in meta.get("drops", []))

    def zone(p, r):
        return f"{{x:{ox + p[0] - r},y:{fy(p) - 1},z:{oz + p[1] - r},dx:{2 * r},dy:8,dz:{2 * r}}}"
    sa, sb = meta["site"]["a"], meta["site"]["b"]
    doms = ",".join(f"{{x:{ox + x + 0.5}d,y:{AY + 1}d,z:{oz + z + 0.5}d,n:\"{n.upper()}\"}}" for n, (x, z) in meta["dom"].items())
    rx1, rz1, rx2, rz2 = meta["rescue"]
    resc = f"{{x:{ox + rx1},y:{AY},z:{oz + rz1},dx:{rx2 - rx1},dy:8,dz:{rz2 - rz1}}}"
    center = f"{{x:{ox + S // 2 + 0.5}d,y:{AY + 24}d,z:{oz + S // 2 + 0.5}d}}"
    env = meta["env"]
    tac = ",tac:1b" if meta.get("tac") else ""
    return (f'data modify storage tinp:map cur set value {{k:{k},key:"{meta["key"]}",ko:"{meta["ko"]}",t:[{t}],ct:[{ct}],ffa:[{ffa}],'
            f'nt:{len(meta["t"]) - 1},nct:{len(meta["ct"]) - 1},nffa:{len(meta["ffa"]) - 1},drops:[{drops}],ndrops:{len(meta.get("drops", [])) - 1},cdrops:{len(meta.get("drops", []))},'
            f'a:{zone(sa, meta["sr"])},b:{zone(sb, meta["sr"])},sites:1,sr:{meta["sr"]},bt:[{bt}],bct:[{bct}],'
            f'sax:{ox + sa[0] + 0.5}d,say:{fy(sa)}d,saz:{oz + sa[1] + 0.5}d,sbx:{ox + sb[0] + 0.5}d,sby:{fy(sb)}d,sbz:{oz + sb[1] + 0.5}d,doms:[{doms}],hos:[{hos}],resc:{resc},center:{center},'
            f'time:{env[1]},wx:"{env[2]}",kind:"{meta["kind"]}"{tac},crates:[],cx:{ox + S // 2},cz:{oz + S // 2},size:{S},ev:{meta.get("ev", 0)},'
            f'caps:[{caps_snbt(meta["caps"], ox, oz, AY + 1)}]{_gim_snbt(meta, ox, oz)}{_gs_snbt(meta)}}}')


def _gs_snbt(meta):
    import gimmicks
    return gimmicks.gs_snbt(meta)


def _gim_snbt(meta, ox, oz):
    import gimmicks
    return gimmicks.snbt(meta.get("gim"), ox, oz)
