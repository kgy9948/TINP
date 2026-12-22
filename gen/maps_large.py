"""Large team maps (256 x 256), 2026-12-16 map redesign: one compose function per map (see mapkit.py for the rules).

Coordinates: x 0..255 east, z 0..255 south, y 0 = floor. Defenders (blue) spawn in the top strip (z 3..25), attackers
(red) in the bottom strip (z 230..252); bomb sites A (west) and B (east) lie on the defenders' half. Large areas are drawn
with numpy masks (_mfill / _hfill) so every compose stays fast.
"""
import math

import numpy as np

from mapreg import design


# ---------------------------------------------------------------------- helpers
def _grid(k):
    n = k.n
    return np.meshgrid(np.arange(n), np.arange(n), indexing="ij")


def _mfill(k, mask, y1, y2, blk):
    """Fill the columns of a 2D (x, z) mask from y1 to y2."""
    bid = k._id(blk) if blk != 0 else 0
    for y in range(max(y1, 0), min(y2, k.h - 2) + 1):
        sl = k.a[:, y, :]
        sl[mask] = bid


def _hfill(k, hm, top, body, only_empty=False):
    """Height map (x, z) -> columns: body from y 1 to h - 1, `top` at h (h <= 0: nothing)."""
    T, B = k._id(top), k._id(body)
    hmax = int(hm.max())
    for y in range(1, hmax + 1):
        sl = k.a[:, y, :]
        mb = hm > y
        mt = hm == y
        if only_empty:
            mb &= sl == 0
            mt &= sl == 0
        sl[mb] = B
        sl[mt] = T


def _speckle(k, mask, blocks, chance, y=0):
    """Random blocks on the floor (or layer y) inside a mask."""
    rnd = np.array([[k.r.random() for _ in range(k.n)] for _ in range(k.n)])
    sel = mask & (rnd < chance)
    xs, zs = np.nonzero(sel)
    for x, z in zip(xs.tolist(), zs.tolist()):
        k.set(x, y, z, k.r.choice(blocks))


def _rnd(k):
    return np.array([[k.r.random() for _ in range(k.n)] for _ in range(k.n)])


def _facade(k, x1, z1, x2, z2, y1, y2, wall, glass, period=4, band=(1, 2), mull=4):
    """Window bands on the 4 walls of a box from y1 to y2 (walls must already be there)."""
    W, G = k._id(wall), k._id(glass)
    a = k.a
    for y in range(y1, min(y2, k.h - 2) + 1):
        if (y - y1) % period not in band:
            continue
        a[x1 + 1:x2, y, z1] = G
        a[x1 + 1:x2, y, z2] = G
        a[x1, y, z1 + 1:z2] = G
        a[x2, y, z1 + 1:z2] = G
        if mull:
            a[x1 + mull:x2:mull, y, z1] = W
            a[x1 + mull:x2:mull, y, z2] = W
            a[x1, y, z1 + mull:z2:mull] = W
            a[x2, y, z1 + mull:z2:mull] = W


def _lobby_tower(k, x1, z1, x2, z2, h, wall, glass, trim, lobby=5, doors="ns", roof_ladder=False, crown=None,
                 period=4, band=(1, 2), mull=4):
    """High-rise: an enterable lobby (y 1..lobby, glass shop front, doors), solid above with window bands up to h,
    a trim crown. roof_ladder: a ladder shaft from the lobby to the roof."""
    k.fill(x1, 1, z1, x2, h, z2, wall)
    _facade(k, x1, z1, x2, z2, lobby + 2, h - 1, wall, glass, period, band, mull)
    # lobby
    k.fill(x1, 1, z1, x2, lobby, z2, trim)
    k.air(x1 + 1, 1, z1 + 1, x2 - 1, lobby, z2 - 1)
    k.fill(x1, lobby + 1, z1, x2, lobby + 1, z2, trim)
    for x in range(x1 + 2, x2 - 1, 4):
        k.fill(x, 2, z1, x + 1, lobby - 1, z1, glass); k.fill(x, 2, z2, x + 1, lobby - 1, z2, glass)
    for z in range(z1 + 2, z2 - 1, 4):
        k.fill(x1, 2, z, x1, lobby - 1, z + 1, glass); k.fill(x2, 2, z, x2, lobby - 1, z + 1, glass)
    for d in doors:
        k.door(x1, z1, x2, z2, d, w=3, h=3)
    # lobby pillars
    if x2 - x1 >= 12 and z2 - z1 >= 12:
        for px in (x1 + 4, x2 - 4):
            for pz in (z1 + 4, z2 - 4):
                k.fill(px, 1, pz, px, lobby, pz, trim)
    k.fill(x1, h, z1, x2, h, z2, crown or trim)
    if roof_ladder:
        lx, lz = x1 + 1, z1 + 1
        k.air(lx, lobby + 1, lz, lx, h, lz)
        k.ladder(lx, lz, 1, h, "s")
        # roof parapet
        k.fill(x1, h + 1, z1, x2, h + 1, z2, crown or trim)
        k.air(x1 + 1, h + 1, z1 + 1, x2 - 1, h + 1, z2 - 1)
    k.reserve(x1, z1, x2, z2, 1)


def _ramp(k, x, z, d, steps, w, blk, fill, y=1):
    """Stair ramp `w` wide going up toward d (n s e w), from y to y + steps - 1. The width spreads to +x (d n / s) or
    +z (d e / w)."""
    for i in range(w):
        if d in ("n", "s"):
            k.stairs_run(x + i, y, z, d, steps, blk, fill)
        else:
            k.stairs_run(x, y, z + i, d, steps, blk, fill)


def _billboard(k, x, z, along_x, w=7, y=6, h=4, colors=("red_concrete", "white_concrete", "yellow_concrete")):
    """A billboard on two posts (bullets pass under it between the posts)."""
    c1, c2, c3 = colors
    if along_x:
        k.fill(x, 1, z, x, y - 1, z, "iron_bars"); k.fill(x + w - 1, 1, z, x + w - 1, y - 1, z, "iron_bars")
        k.fill(x, y, z, x + w - 1, y + h - 1, z, c1)
        k.fill(x + 1, y + 1, z, x + w - 2, y + h - 2, z, c2)
        k.fill(x + 2, y + 1, z, x + 3, y + h - 2, z, c3)
    else:
        k.fill(x, 1, z, x, y - 1, z, "iron_bars"); k.fill(x, 1, z + w - 1, x, y - 1, z + w - 1, "iron_bars")
        k.fill(x, y, z, x, y + h - 1, z + w - 1, c1)
        k.fill(x, y + 1, z + 1, x, y + h - 2, z + w - 2, c2)
        k.fill(x, y + 1, z + 2, x, y + h - 2, z + 3, c3)


def _bus(k, x, z, along_x=True, body="yellow_concrete", y=1):
    """A 10 x 3 bus, 3 high with a window band."""
    if along_x:
        k.fill(x, y, z, x + 9, y + 2, z + 2, body)
        k.fill(x, y + 1, z, x + 9, y + 1, z + 2, "black_stained_glass")
        k.fill(x + 1, y + 1, z + 1, x + 8, y + 1, z + 1, body)
    else:
        k.fill(x, y, z, x + 2, y + 2, z + 9, body)
        k.fill(x, y + 1, z, x + 2, y + 1, z + 9, "black_stained_glass")
        k.fill(x + 1, y + 1, z + 1, x + 1, y + 1, z + 8, body)


def _car(k, x, z, along_x=True, color="red_concrete", y=1, glass="black_stained_glass"):
    """4 x 2 car at height y."""
    if along_x:
        k.fill(x, y, z, x + 3, y, z + 1, color)
        k.fill(x + 1, y + 1, z, x + 2, y + 1, z + 1, glass)
    else:
        k.fill(x, y, z, x + 1, y, z + 3, color)
        k.fill(x, y + 1, z + 1, x + 1, y + 1, z + 2, glass)


def _jet(k, x, z, facing="n", body="light_gray_concrete", glass="light_blue_stained_glass", y=1):
    """Block-model fighter jet (13 long, 11 wing span), nose toward `facing` (n / s / e / w)."""
    # draw along -z (nose north) in local coords (u across, v along), then map
    cells = []
    for v in range(13):
        cells.append((0, v, 0, body))                       # fuselage
        if 2 <= v <= 10:
            cells.append((0, v, 1, body))
    cells.append((0, 0, 0, "gray_concrete"))                # nose
    cells.append((0, 2, 2, glass)); cells.append((0, 3, 2, glass))  # canopy
    for u in range(1, 6):                                   # wings
        for v in range(6 + u // 2, 10):
            cells.append((u, v, 0, body)); cells.append((-u, v, 0, body))
    for u in (1, 2):                                        # tail planes
        cells.append((u, 12, 0, body)); cells.append((-u, 12, 0, body))
    cells.append((0, 11, 2, body)); cells.append((0, 12, 2, body)); cells.append((0, 12, 3, body))   # fin
    cells.append((0, 12, 1, "gray_concrete"))
    for u, v, h, b in cells:
        if facing == "n":
            px, pz = x + u, z + v
        elif facing == "s":
            px, pz = x - u, z - v
        elif facing == "e":
            px, pz = x - v, z + u
        else:
            px, pz = x + v, z - u
        k.set(px, y + h, pz, b)


def _dome(k, cx, cz, r, blk, glass=None, door="s", y=1):
    """Hollow half-sphere dome with a door."""
    a = k.a
    X, Z = _grid(k)
    d2 = (X - cx) ** 2 + (Z - cz) ** 2
    B = k._id(blk)
    G = k._id(glass) if glass else B
    for dy in range(0, r + 1):
        yy = y + dy
        if yy > k.h - 2:
            break
        ro = math.sqrt(max(r * r - dy * dy, 0)) + 0.5
        ri = math.sqrt(max((r - 1) * (r - 1) - dy * dy, 0)) - 0.5
        shell = (d2 <= ro * ro) & (d2 >= max(ri, 0) ** 2) if ri > 0 else d2 <= ro * ro
        sl = a[:, yy, :]
        sl[shell] = G if (glass and dy >= 2 and dy % 2 == 0) else B
        if ri > 0:
            sl[d2 < ri * ri] = 0
    dx, dz = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}[door]
    for i in range(r - 2, r + 1):
        px, pz = cx + dx * i, cz + dz * i
        if dx == 0:
            k.air(px - 1, y, pz, px + 1, y + 2, pz)
        else:
            k.air(px, y, pz - 1, px, y + 2, pz + 1)
    k.reserve(cx - r, cz - r, cx + r, cz + r)


def _bridge_x(k, x1, x2, z, w, y, deck, rail):
    k.fill(x1, y, z, x2, y, z + w - 1, deck)
    k.fill(x1, y + 1, z - 1, x2, y + 1, z - 1, rail)
    k.fill(x1, y + 1, z + w, x2, y + 1, z + w, rail)


# ======================================================================= 1. MEGACITY
_TOWER_STYLES = [
    ("light_gray_concrete", "light_blue_stained_glass", "white_concrete"),
    ("white_concrete", "black_stained_glass", "light_gray_concrete"),
    ("cyan_terracotta", "cyan_stained_glass", "polished_andesite"),
    ("gray_concrete", "blue_stained_glass", "smooth_stone"),
    ("bricks", "glass", "stone_bricks"),
    ("polished_deepslate", "gray_stained_glass", "polished_blackstone"),
    ("quartz_block", "light_blue_stained_glass", "smooth_quartz"),
    ("smooth_sandstone", "brown_stained_glass", "cut_sandstone"),
]
_CAR_COLS = ["red_concrete", "blue_concrete", "white_concrete", "black_concrete", "light_gray_concrete", "green_terracotta",
             "yellow_concrete", "cyan_concrete", "orange_concrete"]


def _city_lot(k, x1, z1, x2, z2, kind, style, roof=False):
    wall, glass, trim = style
    w, d = x2 - x1, z2 - z1
    r = k.r
    if kind == "tower":
        h = r.randint(20, 28)
        doors = "nsew" if min(w, d) >= 10 else ("ns" if w >= d else "ew")
        _lobby_tower(k, x1, z1, x2, z2, h, wall, glass, trim, doors=doors, crown=trim, roof_ladder=False)
        if r.random() < 0.6 and h <= 26:              # antenna
            cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
            k.fill(cx, h + 1, cz, cx, min(h + 4, 29), cz, "iron_bars")
            k.set(cx, min(h + 4, 29) + 1, cz, "redstone_block") if h + 5 <= 29 else None
    elif kind == "mid":
        h = r.randint(11, 15)
        _lobby_tower(k, x1, z1, x2, z2, h, wall, glass, trim, doors="nsew" if roof else "ns", crown=trim,
                     roof_ladder=roof, period=3, band=(1,), mull=3)
        if roof:   # roof props: AC units, water tank
            k.fill(x1 + 3, h + 1, z2 - 4, x1 + 4, h + 2, z2 - 3, "light_gray_concrete")
            k.fill(x2 - 4, h + 1, z1 + 3, x2 - 3, h + 1, z1 + 5, "iron_block")
    else:   # low shops: 1 floor, walk-through
        k.box(x1, 1, z1, x2, 4, z2, trim, roof=wall)
        for x in range(x1 + 1, x2, 3):
            k.fill(x, 2, z1, x + 1, 3, z1, glass); k.fill(x, 2, z2, x + 1, 3, z2, glass)
        k.door(x1, z1, x2, z2, "n", w=2); k.door(x1, z1, x2, z2, "s", w=2)
        k.door(x1, z1, x2, z2, "e", w=2); k.door(x1, z1, x2, z2, "w", w=2)
        k.fill(x1, 5, z1, x2, 5, z1, r.choice(["red_wool", "blue_wool", "green_wool", "orange_wool"]))   # awning sign
        k.reserve(x1, z1, x2, z2, 1)


def _city_block(k, x1, z1, x2, z2, mix):
    """Split a block into 2 x 2 lots (alleys 4 wide) and build on them."""
    r = k.r
    mx = (x1 + x2) // 2 + r.randint(-3, 3)
    mz = (z1 + z2) // 2 + r.randint(-3, 3)
    lots = [(x1 + 1, z1 + 1, mx - 2, mz - 2), (mx + 2, z1 + 1, x2 - 1, mz - 2),
            (x1 + 1, mz + 2, mx - 2, z2 - 1), (mx + 2, mz + 2, x2 - 1, z2 - 1)]
    kinds = list(mix)
    r.shuffle(kinds)
    for (a, b, c, d), kind in zip(lots, kinds):
        if kind == "plaza" or c - a < 6 or d - b < 6:
            k.paint(a, b, c, d, "polished_granite")
            k.paint(a + 1, b + 1, c - 1, d - 1, "smooth_stone")
            cx, cz = (a + c) // 2, (b + d) // 2
            k.fill(cx - 1, 1, cz - 1, cx + 1, 1, cz + 1, "stone_bricks")      # planter
            k.fill(cx - 1, 2, cz - 1, cx + 1, 2, cz + 1, "oak_leaves")
            continue
        style = r.choice(_TOWER_STYLES)
        _city_lot(k, a, b, c, d, kind, style, roof=(kind == "mid" and r.random() < 0.5))


@design("megacity")
def megacity(k):
    """Megacity: a downtown of high-rises (lobbies enterable, a few mid-rises with roof ladders) around a central park
    with a lake; an elevated highway (deck y 8, ramps at both ends, stairs down in the middle) crosses the whole city
    from west to east over the park. City hall tower in the defenders' half, a station mall in the attackers' half.
    Bomb site A = west plaza, B = east plaza."""
    n, r = k.n, k.r
    X, Z = _grid(k)
    k.ground("gray_concrete")
    # avenues (north-south) and streets (east-west)
    AV = [(26, 35), (72, 81), (174, 183), (220, 229)]
    ST = [(26, 33), (76, 83), (120, 135), (172, 179), (222, 229)]
    BX = [(3, 25), (36, 71), (82, 173), (184, 219), (230, 252)]
    BZ = [(34, 75), (84, 119), (136, 171), (180, 221)]
    # sidewalks on every block, top / bottom boulevards (spawns)
    for xa, xb in BX:
        for za, zb in BZ:
            k.paint(xa, za, xb, zb, "polished_andesite")
            k.paint(xa + 2, za + 2, xb - 2, zb - 2, "smooth_stone")
    k.paint(1, 1, n - 2, 25, "polished_andesite"); k.paint(4, 4, n - 5, 22, "stone_bricks")
    k.paint(1, 230, n - 2, n - 2, "polished_andesite"); k.paint(4, 233, n - 5, n - 5, "stone_bricks")
    for x in range(8, n - 8, 12):     # paving pattern
        k.paint(x, 5, x + 1, 21, "polished_andesite"); k.paint(x, 234, x + 1, n - 6, "polished_andesite")
    # road markings: dashed yellow centre lines, crosswalks
    for xa, xb in AV:
        c = (xa + xb) // 2
        for z in range(2, n - 2, 6):
            k.paint(c, z, c, z + 2, "yellow_concrete")
    for za, zb in ST:
        c = (za + zb) // 2
        for x in range(2, n - 2, 6):
            if k.name(x, 0, c) == "gray_concrete":
                k.paint(x, c, x + 2, c, "white_concrete")
    for xa, xb in AV:
        for za, zb in ST:
            for x in range(xa, xb + 1, 2):
                k.paint(x, za - 1, x, za - 1, "white_concrete"); k.paint(x, zb + 1, x, zb + 1, "white_concrete")
    # city border: a low concrete barrier with glass
    k.border(2, "light_gray_concrete")
    k.fill(0, 3, 0, n - 1, 3, 0, "glass"); k.fill(0, 3, n - 1, n - 1, 3, n - 1, "glass")
    k.fill(0, 3, 0, 0, 3, n - 1, "glass"); k.fill(n - 1, 3, 0, n - 1, 3, n - 1, "glass")
    k.reserve(0, 0, n - 1, 25); k.reserve(0, 230, n - 1, n - 1)

    # ---- central park with a lake (x 82..173, z 84..171)
    px1, pz1, px2, pz2 = 82, 84, 173, 171
    park = (X >= px1) & (X <= px2) & (Z >= pz1) & (Z <= pz2)
    _mfill(k, park, 0, 0, "grass_block")
    lake = ((X - 128) / 27.0) ** 2 + ((Z - 128) / 15.0) ** 2 <= 1.0
    shore = (((X - 128) / 29.0) ** 2 + ((Z - 128) / 17.0) ** 2 <= 1.0) & ~lake
    _mfill(k, shore, 0, 0, "sand")
    _mfill(k, lake, 0, 0, "water")
    # paths: ring around the lake + diagonals to the corners
    ring = ((X - 128) / 36.0) ** 2 + ((Z - 128) / 24.0) ** 2
    _mfill(k, park & (ring >= 0.9) & (ring <= 1.12), 0, 0, "dirt_path")
    for (ax, az) in ((px1 + 2, pz1 + 2), (px2 - 2, pz1 + 2), (px1 + 2, pz2 - 2), (px2 - 2, pz2 - 2)):
        bx, bz = 128 + (ax - 128) * 0.62, 128 + (az - 128) * 0.62
        k.line(ax, az, bx, bz, 3, 0, "dirt_path")
    k.line(128, pz1, 128, 104, 3, 0, "dirt_path"); k.line(128, 152, 128, pz2, 3, 0, "dirt_path")
    k.line(px1, 128, 92, 128, 3, 0, "dirt_path"); k.line(164, 128, px2, 128, 3, 0, "dirt_path")
    # park low hedge fence with gaps
    for x1_, z1_, x2_, z2_ in ((px1, pz1, px2, pz1), (px1, pz2, px2, pz2), (px1, pz1, px1, pz2), (px2, pz1, px2, pz2)):
        k.line(x1_, z1_, x2_, z2_, 1, 1, "spruce_leaves")
    for gx in (px1 + 1, 126, px2 - 3):
        k.air(gx, 1, pz1, gx + 3, 1, pz1); k.air(gx, 1, pz2, gx + 3, 1, pz2)
    for gz in (pz1 + 1, 126, pz2 - 3):
        k.air(px1, 1, gz, px1, 1, gz + 3); k.air(px2, 1, gz, px2, 1, gz + 3)
    k.reserve(98, 110, 158, 146)
    # bandstand (north of the lake) and a boat house (south)
    bx, bz = 128, 98
    k.disc(bx, bz, 5, 0, "polished_andesite")
    for ang in range(0, 360, 60):
        px_, pz_ = int(round(bx + 4 * math.cos(math.radians(ang)))), int(round(bz + 4 * math.sin(math.radians(ang))))
        k.fill(px_, 1, pz_, px_, 4, pz_, "white_concrete")
    k.disc(bx, bz, 5, 5, "white_concrete"); k.disc(bx, bz, 3, 6, "white_concrete"); k.set(bx, 7, bz, "white_concrete")
    k.reserve(bx - 6, bz - 6, bx + 6, bz + 6)
    k.box(120, 1, 150, 136, 4, 157, "spruce_planks", roof="dark_oak_planks")
    k.door(120, 150, 136, 157, "n", w=3); k.door(120, 150, 136, 157, "w", w=2); k.door(120, 150, 136, 157, "e", w=2)
    k.windows(120, 150, 136, 157, 2, 1, 3, "glass_pane")
    k.reserve(119, 149, 137, 158)
    # trees, benches and lamps in the park
    def ptree(x, z):
        k.tree(x, z, r.choice(["oak", "oak", "birch", "dark_oak"]))
    k.scatter(46, ptree, px1 + 4, pz1 + 4, px2 - 4, pz2 - 4, 1, 1, 3)
    k.scatter(10, lambda x, z: k.bench(x, z, r.random() < 0.5), px1 + 3, pz1 + 3, px2 - 3, pz2 - 3, 3, 3, 1)
    k.flowers(px1 + 1, pz1 + 1, px2 - 1, pz2 - 1, 0.04)

    # ---- city hall (defenders' mid) and station mall (attackers' mid)
    k.paint(84, 36, 171, 73, "polished_granite"); k.paint(87, 39, 168, 70, "smooth_stone")
    _lobby_tower(k, 112, 44, 143, 63, 28, "quartz_block", "light_blue_stained_glass", "smooth_quartz",
                 doors="nsew", crown="gold_block")
    k.fill(124, 29, 52, 131, 29, 55, "gold_block")
    for x in (92, 160):                     # flag poles / planters on the plaza
        k.fill(x - 1, 1, 50, x + 1, 1, 58, "stone_bricks"); k.fill(x - 1, 2, 50, x + 1, 2, 58, "oak_leaves")
    k.reserve(90, 49, 94, 59); k.reserve(158, 49, 162, 59)
    # station mall: 2 floors, walk-through, roof ladder
    k.paint(84, 182, 171, 219, "polished_granite")
    k.house(100, 188, 155, 211, 2, "white_concrete", "light_gray_concrete", floor_blk="smooth_stone",
            band="cyan_terracotta", glass="glass", doors=("n", "s", "e", "w"), fh=5)
    k.door(100, 188, 155, 211, "n", w=3, at=112); k.door(100, 188, 155, 211, "n", w=3, at=140)
    k.door(100, 188, 155, 211, "s", w=3, at=112); k.door(100, 188, 155, 211, "s", w=3, at=140)
    k.fill(124, 11, 197, 131, 13, 202, "cyan_terracotta")          # station sign block on the roof
    k.fill(125, 12, 197, 130, 12, 197, "white_concrete")
    k.ladder(154, 205, 1, 11, "w")                                  # roof ladder (inside, east wall)
    # subway entrances (green railings + roof) beside both mid buildings
    def subway(x, z):
        k.fill(x, 1, z, x + 4, 1, z, "green_terracotta"); k.fill(x, 1, z + 5, x + 4, 1, z + 5, "green_terracotta")
        k.fill(x, 2, z, x + 4, 2, z, "iron_bars"); k.fill(x, 2, z + 5, x + 4, 2, z + 5, "iron_bars")
        k.fill(x + 4, 1, z, x + 4, 2, z + 5, "green_terracotta")
        k.paint(x, z + 1, x + 3, z + 4, "polished_blackstone")
        k.fill(x, 4, z, x + 4, 4, z + 5, "green_stained_glass")
        k.fill(x, 3, z, x, 3, z, "iron_bars"); k.fill(x, 3, z + 5, x, 3, z + 5, "iron_bars")
        k.fill(x + 4, 3, z, x + 4, 3, z + 5, "iron_bars")
        k.fill(x + 4, 5, z + 2, x + 4, 5, z + 3, "white_concrete")
        k.reserve(x, z, x + 4, z + 5)
    subway(97, 66); subway(154, 66); subway(97, 183); subway(154, 183)

    # ---- bomb site plazas (A west, B east)
    def site_plaza(x1, z1, x2, z2, ground1, ground2):
        k.paint(x1, z1, x2, z2, ground1)
        for x in range(x1 + 1, x2, 4):
            for z in range(z1 + 1, z2, 4):
                k.paint(x, z, x + 1, z + 1, ground2)
    site_plaza(36, 34, 71, 75, "polished_diorite", "light_gray_concrete")
    site_plaza(184, 34, 219, 75, "polished_andesite", "cyan_terracotta")
    A, B = (54, 58), (201, 58)
    k.reserve(A[0] - 7, A[1] - 7, A[0] + 7, A[1] + 7); k.reserve(B[0] - 7, B[1] - 7, B[0] + 7, B[1] + 7)
    # A: an L of shops on the north / west edge + a news kiosk and billboard
    _city_lot(k, 37, 35, 70, 42, "shop", _TOWER_STYLES[0])
    _lobby_tower(k, 37, 45, 44, 74, 13, "bricks", "glass", "stone_bricks", doors="ew", crown="stone_bricks",
                 roof_ladder=True, period=3, band=(1,), mull=3)
    _billboard(k, 62, 70, True, 8, colors=("black_concrete", "orange_concrete", "white_concrete"))
    k.reserve(62, 70, 69, 70)
    k.fill(64, 1, 48, 66, 2, 49, "green_terracotta"); k.fill(64, 3, 48, 66, 3, 49, "green_wool")   # kiosk
    k.reserve(64, 48, 66, 49)
    # B: glass pavilion on the east edge + shops north + billboard
    _city_lot(k, 185, 35, 218, 42, "shop", _TOWER_STYLES[2])
    k.box(210, 1, 45, 218, 5, 74, "white_concrete", roof="light_blue_stained_glass")
    k.fill(210, 2, 46, 210, 4, 73, "glass"); k.fill(218, 2, 46, 218, 4, 73, "glass")
    k.door(210, 45, 218, 74, "w", w=3, at=50); k.door(210, 45, 218, 74, "w", w=3, at=66); k.door(210, 45, 218, 74, "n", w=3)
    k.door(210, 45, 218, 74, "s", w=3)
    k.reserve(210, 45, 218, 74, 1)
    _billboard(k, 186, 70, True, 8, colors=("blue_concrete", "white_concrete", "red_concrete"))
    k.reserve(186, 70, 193, 70)
    k.fill(188, 1, 48, 189, 2, 50, "red_terracotta"); k.fill(188, 3, 48, 189, 3, 50, "red_wool")
    k.reserve(188, 48, 189, 50)
    # planters / benches on the site plazas (low cover)
    for (sx, sz) in (A, B):
        for dx, dz in ((-9, -9), (8, -9), (-9, 9), (8, 9)):
            x, z = sx + dx, sz + dz
            if k.empty(x - 1, z - 1, x + 1, z + 1):
                k.fill(x - 1, 1, z, x + 1, 1, z, "stone_brick_wall")

    # ---- other blocks: high-rises, mid-rises, shops
    mixes = {
        (0, 0): ("tower", "mid", "shop", "plaza"), (0, 1): ("tower", "tower", "mid", "shop"),
        (0, 2): ("mid", "tower", "shop", "tower"), (0, 3): ("tower", "mid", "shop", "plaza"),
        (1, 1): ("tower", "shop", "mid", "plaza"), (1, 2): ("tower", "plaza", "mid", "shop"),
        (1, 3): ("tower", "mid", "shop", "tower"),
        (3, 1): ("tower", "mid", "plaza", "shop"), (3, 2): ("tower", "shop", "mid", "plaza"),
        (3, 3): ("mid", "tower", "shop", "tower"),
        (4, 0): ("tower", "mid", "plaza", "shop"), (4, 1): ("mid", "tower", "tower", "shop"),
        (4, 2): ("tower", "mid", "shop", "tower"), (4, 3): ("tower", "shop", "mid", "plaza"),
    }
    for (i, j), mix in mixes.items():
        xa, xb = BX[i]
        za, zb = BZ[j]
        _city_block(k, xa, za, xb, zb, mix)

    # ---- elevated highway: deck y 8 over the street z 120..135, ramps at both ends, stairs in the middle
    DY, z1h, z2h = 8, 122, 133
    xw, xe = 44, 211
    k.fill(xw, DY, z1h, xe, DY, z2h, "smooth_stone")
    k.fill(xw, DY - 1, z1h, xe, DY - 1, z2h, "light_gray_concrete")
    k.fill(xw, DY, 127, xe, DY, 128, "yellow_concrete")
    k.fill(xw, DY + 1, z1h, xe, DY + 1, z1h, "andesite_wall"); k.fill(xw, DY + 1, z2h, xe, DY + 1, z2h, "andesite_wall")
    for x in range(xw + 6, xe, 12):               # pillars (pairs) + lamp posts
        k.fill(x, 1, 124, x + 1, DY - 2, 125, "light_gray_concrete")
        k.fill(x, 1, 130, x + 1, DY - 2, 131, "light_gray_concrete")
    for x in range(xw + 12, xe, 24):
        k.fill(x, DY + 2, z1h, x, DY + 4, z1h, "iron_bars"); k.set(x, DY + 5, z1h, "sea_lantern")
        k.fill(x, DY + 2, z2h, x, DY + 4, z2h, "iron_bars"); k.set(x, DY + 5, z2h, "sea_lantern")
    # ramps: west end rises east, east end rises west
    _ramp(k, xw - 8, z1h, "e", 8, 12, "polished_andesite_stairs", "light_gray_concrete")
    _ramp(k, xe + 8, z1h, "w", 8, 12, "polished_andesite_stairs", "light_gray_concrete")
    # stairs down from the deck (north and south side, west and east third): along the street lanes beside the deck
    for sx in (86, 162):
        for zz, side in ((120, z1h), (134, z2h)):
            _ramp(k, sx, zz, "e" if sx < 128 else "w", 8, 2, "stone_brick_stairs", "stone_bricks")
            gx = sx + 7 if sx < 128 else sx - 8
            k.air(gx, DY + 1, side, gx + 1, DY + 1, side)
    k.reserve(xw - 8, z1h - 2, xe + 8, z2h + 2)

    # cars stuck on the deck
    for x in (52, 80, 104, 150, 176, 200):
        zc = r.choice((123, 129))
        if r.random() < 0.3:
            _bus(k, x, zc, True, r.choice(["white_concrete", "red_concrete"]), y=DY + 1)
        else:
            _car(k, x, zc, True, r.choice(_CAR_COLS), y=DY + 1)

    # ---- street traffic: parked cars along the kerbs, buses, a jersey barrier at each avenue middle
    for xa, xb in AV:
        for z in range(40, n - 40, 17):
            if 116 <= z <= 140:
                continue
            if r.random() < 0.55 and k.empty(xa, z, xa + 1, z + 3):
                k.car(xa, z, False, r.choice(_CAR_COLS))
            if r.random() < 0.35 and k.empty(xb - 1, z + 6, xb, z + 9):
                k.car(xb - 1, z + 6, False, r.choice(_CAR_COLS))
        c = (xa + xb) // 2
        for zb_ in (96, 158):          # buses in the middle of the avenues break the long sight lines
            if k.empty(c - 1, zb_, c + 1, zb_ + 9):
                _bus(k, c - 1, zb_, False, r.choice(["yellow_concrete", "red_concrete", "white_concrete"]))
        for zj in (52, 202):
            k.fill(c - 2, 1, zj, c + 2, 1, zj, "smooth_stone_slab")
            k.fill(c - 2, 1, zj, c - 2, 2, zj, "light_gray_concrete"); k.fill(c + 2, 1, zj, c + 2, 2, zj, "light_gray_concrete")
    for za, zb in (ST[1], ST[3]):
        c = (za + zb) // 2
        for x in (6, 52, 98, 150, 200, 240):
            if r.random() < 0.6 and k.empty(x, c - 1, x + 3, c):
                k.car(x, c - 1, True, r.choice(_CAR_COLS))
    # billboards on the boulevards' edge and on the avenues
    _billboard(k, 90, 28, True, 9, colors=("purple_concrete", "white_concrete", "magenta_concrete"))
    _billboard(k, 158, 226, True, 9, colors=("orange_concrete", "black_concrete", "yellow_concrete"))
    # street lamps along the avenues
    for xa, xb in AV:
        for z in range(30, n - 30, 14):
            for x in (xa - 1, xb + 1):
                if k.empty(x, z, x, z) and k.a[x, 0, z] != 0:
                    k.fill(x, 1, z, x, 4, z, "polished_blackstone_wall")
                    k.set(x, 5, z, "sea_lantern")
    # low cover in the spawn boulevards
    for zz in (14, 241):
        for x in range(30, 230, 26):
            k.fill(x, 1, zz, x + 2, 1, zz, "stone_brick_wall")
            k.fill(x + 1, 1, zz - 1, x + 1, 1, zz + 1, "oak_leaves")
    return {"site": {"a": A, "b": B}, "accent": "yellow_concrete"}


def _slope(k, hm2, top, slab, body):
    """Half-block height map (in half blocks): full blocks up to hm2 // 2 (top block `top`), a bottom slab on odd
    values - smooth walkable slopes where hm2 changes by 1 per block."""
    full = hm2 // 2
    _hfill(k, full, top, body)
    S = k.b(slab, type="bottom")
    half = (hm2 % 2) == 1
    for y in range(1, int(full.max()) + 2):
        m = half & (full + 1 == y)
        if m.any():
            sl = k.a[:, y, :]
            sl[m] = S


# ======================================================================= 2. RAILYARD
def _bogie(k, x, tz, y=1, blk="polished_blackstone"):
    k.fill(x, y, tz - 1, x + 1, y, tz + 1, blk)


def _wagon(k, x, tz, kind, col=None):
    """One railway wagon along x on the track at z tz (3 wide). Returns its length."""
    r = k.r
    if kind == "box":
        L = 11
        col = col or r.choice(["brown_terracotta", "red_terracotta", "orange_terracotta", "brown_concrete"])
        _bogie(k, x, tz); _bogie(k, x + L - 2, tz)
        k.fill(x, 2, tz - 1, x + L - 1, 4, tz + 1, col)
        k.fill(x + 4, 2, tz - 1, x + 6, 4, tz - 1, "spruce_planks"); k.fill(x + 4, 2, tz + 1, x + 6, 4, tz + 1, "spruce_planks")
        k.fill(x, 5, tz - 1, x + L - 1, 5, tz + 1, k.b("smooth_stone_slab"))
    elif kind == "tank":
        L = 11
        col = col or r.choice(["black_concrete", "white_concrete", "light_gray_concrete", "gray_concrete"])
        _bogie(k, x, tz); _bogie(k, x + L - 2, tz)
        k.fill(x, 2, tz - 1, x + L - 1, 2, tz + 1, "polished_blackstone")
        k.fill(x + 1, 3, tz - 1, x + L - 2, 4, tz + 1, col)
        k.fill(x + 1, 5, tz, x + L - 2, 5, tz, col)
        k.fill(x + 5, 6, tz, x + 5, 6, tz, "iron_block")
    elif kind == "flat":
        L = 11
        _bogie(k, x, tz); _bogie(k, x + L - 2, tz)
        k.fill(x, 2, tz - 1, x + L - 1, 2, tz + 1, "dark_oak_planks")
        c = col or r.choice(["blue_concrete", "red_concrete", "green_concrete", "cyan_concrete", "white_concrete", "orange_concrete"])
        k.fill(x + 2, 3, tz - 1, x + 8, 5, tz + 1, c)
    elif kind == "hopper":
        L = 9
        _bogie(k, x, tz); _bogie(k, x + L - 2, tz)
        k.fill(x, 2, tz - 1, x + L - 1, 4, tz + 1, col or "gray_concrete")
        k.fill(x + 1, 4, tz, x + L - 2, 4, tz, "coal_block")
    elif kind == "coach":
        L = 14
        col = col or r.choice(["green_concrete", "blue_concrete", "red_concrete"])
        _bogie(k, x + 1, tz); _bogie(k, x + L - 3, tz)
        k.fill(x, 2, tz - 1, x + L - 1, 4, tz + 1, col)
        k.fill(x + 1, 3, tz - 1, x + L - 2, 3, tz + 1, "black_stained_glass")
        k.fill(x + 1, 3, tz, x + L - 2, 3, tz, col)
        k.fill(x, 5, tz - 1, x + L - 1, 5, tz + 1, k.b("light_gray_concrete"))
    else:   # loco
        L = 15
        col = col or r.choice(["orange_concrete", "yellow_concrete", "red_concrete", "blue_concrete"])
        _bogie(k, x + 1, tz); _bogie(k, x + L - 3, tz)
        k.fill(x, 2, tz - 1, x + L - 1, 2, tz + 1, "black_concrete")
        k.fill(x + 1, 3, tz - 1, x + L - 5, 4, tz + 1, col)
        k.fill(x + L - 4, 3, tz - 1, x + L - 1, 5, tz + 1, col)               # cab
        k.fill(x + L - 4, 4, tz - 1, x + L - 1, 4, tz + 1, "black_stained_glass")
        k.fill(x + L - 3, 4, tz, x + L - 2, 4, tz, col)
        k.fill(x + 3, 5, tz, x + 3, 5, tz, "polished_blackstone")              # exhaust
        k.fill(x + 1, 3, tz, x + L - 5, 3, tz, "yellow_concrete") if col != "yellow_concrete" else None
    return L


def _train(k, x, tz, kinds, chain=True):
    """A train of wagons; couplings are a chain at y 2 (blocks walking, not bullets). Returns the end x."""
    ch = k.b("iron_chain", axis="x")
    for i, kd in enumerate(kinds):
        L = _wagon(k, x, tz, kd)
        x += L
        if i < len(kinds) - 1:
            if chain:
                k.set(x, 2, tz, ch)
            x += 1
    return x


@design("railyard")
def railyard(k):
    """Continental railyard: eleven parallel tracks across the middle (along x) packed with freight trains - box cars,
    tank cars, container flats, hoppers - so the halves meet through gaps between trains and over a long footbridge.
    Defenders: a brick roundhouse with a turntable (site A) and a coal tipple yard (site B) with a goods shed between;
    attackers: the passenger station with platforms and canopy, a water tower and a maintenance shed."""
    n, r = k.n, k.r
    X, Z = _grid(k)
    k.ground("coarse_dirt", ["gravel", "dirt", "packed_mud", "coarse_dirt"], patches=170, rmin=2, rmax=6)
    k.border(3, "bricks", top="stone_brick_slab")
    k.reserve(0, 0, n - 1, 26); k.reserve(0, 229, n - 1, n - 1)
    RAIL = k.b("rail", shape="east_west", waterlogged="false")
    RAILNS = k.b("rail", shape="north_south", waterlogged="false")
    TIE = k.b("stripped_spruce_log", axis="z")
    TIEX = k.b("stripped_spruce_log", axis="x")

    def track_x(tz, x1=2, x2=None):
        x2 = x2 or n - 3
        k.paint(x1, tz - 2, x2, tz + 2, "gravel")
        k.a[x1:x2 + 1:2, 0, tz - 1:tz + 2] = TIE
        k.fill(x1, 1, tz, x2, 1, tz, RAIL)

    def track_z(tx, z1, z2):
        k.paint(tx - 2, z1, tx + 2, z2, "gravel")
        k.a[tx - 1:tx + 2, 0, z1:z2 + 1:2] = TIEX
        k.fill(tx, 1, z1, tx, 1, z2, RAILNS)

    # ---- the track field (z 96..160) + station tracks
    k.paint(2, 95, n - 3, 161, "gravel")
    k.noise_paint(2, 95, n - 3, 161, ["andesite", "stone", "coarse_dirt"], 0.06)
    tracks = list(range(98, 160, 6))
    for tz in tracks + [172, 178]:
        track_x(tz)
    # trains: rows with random gaps (gaps never line up for long)
    plans = {
        98: [(8, ["loco", "box", "box", "tank", "tank"]), (98, ["flat", "flat", "flat"]), (160, ["hopper", "hopper", "hopper", "hopper", "box"])],
        104: [(30, ["tank", "tank", "tank"]), (88, ["box", "box", "flat", "flat"]), (180, ["flat", "flat", "box"])],
        110: [(4, ["flat", "flat"]), (52, ["hopper", "hopper", "hopper", "box", "box"]), (140, ["loco", "tank", "tank", "tank", "tank"])],
        116: [(20, ["box", "box", "box"]), (96, ["tank", "flat"]), (156, ["box", "box", "box", "box"]), (226, ["flat"])],
        122: [(60, ["loco", "coach", "coach"]), (190, ["hopper", "hopper"])],
        128: [(14, ["flat", "flat", "flat"]), (150, ["loco"])],
        134: [(40, ["box", "box"]), (100, ["hopper", "hopper", "hopper"]), (178, ["tank", "tank", "box", "box"])],
        140: [(6, ["tank", "tank", "tank", "tank"]), (84, ["flat", "flat", "box"]), (150, ["box", "flat", "flat", "flat"]), (230, ["box"])],
        146: [(28, ["box", "box", "hopper", "hopper"]), (122, ["tank", "tank"]), (176, ["flat", "flat", "flat", "flat"])],
        152: [(10, ["hopper", "hopper"]), (60, ["box", "flat", "flat", "box"]), (150, ["tank", "tank", "tank"]), (212, ["box", "box"])],
        158: [(36, ["flat", "flat", "flat", "loco"]), (120, ["box", "box"]), (182, ["tank", "box", "box", "box"])],
        172: [(150, ["box", "box", "box"])],
        178: [(90, ["loco", "coach", "coach", "coach", "coach"])],
    }
    for tz, trains in plans.items():
        for x0, kinds in trains:
            _train(k, x0, tz, kinds)
    # ladders up some box cars / tanks (car roofs are a second layer of play)
    for (lx, lz) in ((60, 117), (170, 117), (110, 141), (200, 141), (30, 105), (224, 153)):
        nm = k.name(lx, 3, lz - 1)
        if nm != "air" and k.a[lx, 1:4, lz].sum() == 0:
            k.ladder(lx, lz, 1, 4, "s")

    # ---- footbridge over the tracks (x 126..129, deck y 8 from z 92 to z 180), stairs at both ends
    FX, FY = 126, 8
    k.fill(FX, FY, 92, FX + 3, FY, 180, "spruce_planks")
    k.fill(FX - 1, FY, 92, FX - 1, FY + 1, 180, "iron_bars"); k.fill(FX + 4, FY, 92, FX + 4, FY + 1, 180, "iron_bars")
    k.fill(FX - 1, FY - 1, 92, FX + 4, FY - 1, 180, "iron_block")
    for z in range(95, 181, 6):
        if z % 6 == 101 % 6:
            k.fill(FX - 1, 1, z, FX - 1, FY - 2, z, "iron_block"); k.fill(FX + 4, 1, z, FX + 4, FY - 2, z, "iron_block")
    for z in range(96, 180, 12):    # roof over the bridge
        k.fill(FX - 1, FY + 2, z, FX - 1, FY + 3, z, "iron_bars"); k.fill(FX + 4, FY + 2, z, FX + 4, FY + 3, z, "iron_bars")
    k.fill(FX - 1, FY + 4, 92, FX + 4, FY + 4, 180, k.b("dark_oak_slab"))
    _ramp(k, FX, 84, "s", 8, 4, "spruce_stairs", "spruce_planks")
    _ramp(k, FX, 188, "n", 8, 4, "spruce_stairs", "spruce_planks")
    k.reserve(FX - 2, 82, FX + 5, 190)

    # ---- signal towers at the corners of the track field + signal gantries
    for (tx, tz, f) in ((6, 86, "e"), (246, 86, "w"), (6, 164, "e"), (246, 164, "w")):
        k.tower(tx, tz, 3, 9, "bricks", "spruce_planks", facing=f, roof="dark_oak_planks")
        k.set(tx + 1, 11, tz - 1, "redstone_lamp"); k.set(tx + 1, 11, tz + 3, "redstone_block")
    for gx in (64, 194):
        for z in (95, 113, 131, 149, 161):
            if z in (95, 161) or k.a[gx, 1:8, z].sum() == 0:
                k.fill(gx, 1, z, gx, 7, z, "iron_block")
        k.fill(gx, 8, 95, gx, 8, 161, "iron_bars")
        for tz in tracks:
            k.set(gx, 9, tz - 1, r.choice(["redstone_block", "emerald_block", "redstone_lamp"]))

    # ---- defenders' half: roundhouse + turntable (site A), goods shed, coal tipple (site B)
    cx, cz = 60, 66
    d = np.hypot(X - cx, Z - cz)
    ang = np.degrees(np.arctan2(Z - cz, X - cx)) % 360           # 180..360 = north half
    north = Z <= cz - 1
    shed = north & (d >= 17) & (d <= 31)
    _mfill(k, shed, 0, 0, "polished_andesite")
    _mfill(k, north & (d >= 30) & (d <= 31.4), 1, 6, "bricks")
    win = north & (d >= 30) & (d <= 31.4) & (((ang - 180) % 12) < 3)
    _mfill(k, win, 3, 4, "glass")
    radial = shed & (np.abs(((ang - 180 + 10) % 20) - 10) * np.pi / 180 * d < 0.75)
    _mfill(k, radial, 1, 6, "bricks")
    _mfill(k, shed, 7, 7, "gray_concrete")
    _mfill(k, north & (d >= 16) & (d <= 31.4), 7, 7, "gray_concrete")
    _mfill(k, north & (d >= 30) & (d <= 31.4), 8, 8, "bricks")
    _mfill(k, north & (d >= 16) & (d < 17), 8, 8, "bricks")
    k.air(cx - 32, 1, cz - 1, cx + 32, 6, cz - 1)                    # the open south ends
    # radial tracks into the stalls + engines in a few stalls
    for a_ in range(190, 360, 20):
        ex, ez = cx + 30 * math.cos(math.radians(a_)), cz + 30 * math.sin(math.radians(a_))
        sx, sz = cx + 12 * math.cos(math.radians(a_)), cz + 12 * math.sin(math.radians(a_))
        k.line(sx, sz, ex, ez, 1, 0, "stripped_spruce_log")
    for a_ in (210, 270, 330):
        ex, ez = cx + 27 * math.cos(math.radians(a_)), cz + 27 * math.sin(math.radians(a_))
        sx, sz = cx + 19 * math.cos(math.radians(a_)), cz + 19 * math.sin(math.radians(a_))
        k.line(sx, sz, ex, ez, 3, 1, r.choice(["black_concrete", "green_concrete"]), 3)
        k.line(sx + (ex - sx) * 0.7, sz + (ez - sz) * 0.7, ex, ez, 3, 4, "black_concrete")
    # ladder to the roundhouse roof (outside, west end)
    k.ladder(cx - 32, cz - 4, 1, 7, "w")
    # turntable
    tt = d <= 12.6
    _mfill(k, tt, 0, 0, "polished_andesite")
    _mfill(k, (d > 11.4) & (d <= 12.6), 0, 0, "iron_block")
    k.paint(cx - 11, cz - 1, cx + 11, cz + 1, "spruce_planks")
    k.fill(cx - 11, 1, cz, cx + 11, 1, cz, RAIL)
    k.fill(cx - 2, 1, cz - 1, cx + 2, 1, cz - 1, "iron_bars"); k.fill(cx - 2, 1, cz + 1, cx + 2, 1, cz + 1, "iron_bars")
    k.box(cx + 13, 1, cz - 2, cx + 15, 3, cz + 2, "white_terracotta", roof="red_terracotta")   # turntable cabin
    k.door(cx + 13, cz - 2, cx + 15, cz + 2, "w", w=1)
    k.reserve(cx - 32, cz - 32, cx + 32, cz + 16)
    track_z(cx, cz + 13, 95)
    # goods shed with a loading dock (defenders' middle)
    k.box(100, 1, 40, 156, 7, 64, "bricks", roof="dark_oak_planks")
    k.windows(100, 40, 156, 64, 4, 2, 4, "glass")
    for dx in (108, 126, 144):
        k.door(100, 40, 156, 64, "s", w=4, h=4, at=dx); k.door(100, 40, 156, 64, "n", w=3, h=3, at=dx + 1)
    k.door(100, 40, 156, 64, "w", w=3, h=4); k.door(100, 40, 156, 64, "e", w=3, h=4)
    for i in range(10):
        bx_, bz_ = r.randint(103, 151), r.randint(43, 59)
        k.crates(bx_, bz_, r.choice(["barrel", "spruce_planks", "hay_block"]))
    k.fill(100, 8, 40, 156, 8, 40, "bricks"); k.fill(100, 8, 64, 156, 8, 64, "bricks")
    k.fill(98, 1, 65, 158, 1, 69, k.b("smooth_stone_slab"))
    k.reserve(98, 38, 158, 70)
    track_x(74, 88, 168)
    _train(k, 92, 74, ["box", "box"]); _train(k, 140, 74, ["flat"])
    # coal tipple over a spur (defenders' east) + coal piles
    track_x(80, 170, n - 3)
    tx1, tz1, tx2, tz2 = 212, 74, 220, 86
    for px_ in (tx1, tx2):
        for pz_ in (tz1, tz2):
            k.fill(px_, 1, pz_, px_, 8, pz_, "dark_oak_log")
    k.fill(tx1, 9, tz1, tx2, 15, tz2, "dark_oak_planks")
    k.fill(tx1 + 1, 16, tz1 + 1, tx2 - 1, 16, tz2 - 1, "coal_block")
    k.fill(tx1, 16, tz1, tx2, 17, tz1, "dark_oak_planks"); k.fill(tx1, 16, tz2, tx2, 17, tz2, "dark_oak_planks")
    k.fill(tx1 + 3, 6, 79, tx2 - 3, 8, 81, "iron_block")                           # chute
    k.tower(206, 88, 3, 9, "dark_oak_planks", "spruce_planks", facing="w")            # tipple stair tower
    k.reserve(tx1 - 1, tz1 - 1, tx2 + 1, tz2 + 1)
    _train(k, 176, 80, ["hopper", "hopper", "hopper"])
    for (px_, pz_, rr) in ((176, 42, 6), (232, 46, 6), (204, 40, 4)):
        k.mound(px_, pz_, rr, 4, "coal_block", "coal_block")
        k.reserve(px_ - rr, pz_ - rr, px_ + rr, pz_ + rr)
    # signal box (2 floors, pitched roof) between goods shed and coal yard
    k.house(164, 44, 172, 54, 2, "bricks", "dark_oak_planks", floor_blk="spruce_planks", glass="glass",
            doors=("s", "w"), pitched="dark_oak_stairs", fh=4)
    A, B = (60, 71), (194, 58)
    for (px_, pz_) in ((188, 66), (200, 50), (186, 50)):       # pallets / crates on the coal yard
        if k.empty(px_, pz_, px_ + 1, pz_ + 1):
            k.crates(px_, pz_, "barrel")

    # ---- attackers' half: station (platform + canopy), water tower, maintenance shed, coal pile
    k.fill(70, 1, 182, 186, 1, 188, k.b("smooth_stone_slab"))
    k.paint(70, 181, 186, 181, "yellow_concrete")
    k.fill(76, 6, 182, 180, 6, 189, k.b("spruce_slab"))
    for x in range(76, 181, 8):
        k.fill(x, 2, 188, x, 5, 188, "dark_oak_log")
    k.air(FX - 1, 6, 181, FX + 4, 6, 189)
    k.house(84, 192, 172, 208, 2, "bricks", "dark_oak_planks", floor_blk="spruce_planks", band="stone_bricks",
            glass="glass", doors=("n", "s", "e", "w"), pitched="dark_oak_stairs", fh=5)
    for dx in (100, 112, 140, 152):
        k.door(84, 192, 172, 208, "n", w=3, at=dx); k.door(84, 192, 172, 208, "s", w=2, at=dx)
    # clock turret on the station roof
    k.fill(124, 11, 198, 131, 22, 203, "stone_bricks")
    k.fill(125, 17, 198, 130, 20, 198, "white_concrete"); k.set(127, 19, 198, "black_concrete"); k.set(128, 18, 198, "black_concrete")
    k.fill(123, 23, 197, 132, 23, 204, "dark_oak_planks"); k.fill(125, 24, 199, 130, 24, 202, "dark_oak_planks")
    # benches on the platform
    for x in range(80, 180, 12):
        if not (FX - 2 <= x <= FX + 5):
            k.fill(x, 2, 186, x + 2, 2, 186, k.b("spruce_stairs", facing="south"))
    # water tower (west)
    wx, wz = 38, 200
    for px_, pz_ in ((wx - 3, wz - 3), (wx + 3, wz - 3), (wx - 3, wz + 3), (wx + 3, wz + 3)):
        k.fill(px_, 1, pz_, px_, 10, pz_, "spruce_log")
    k.disc(wx, wz, 6, 10, "spruce_planks")
    k.disc(wx, wz, 4, 11, "spruce_planks", 16)
    k.disc(wx, wz, 4, 13, "dark_oak_planks")
    k.disc(wx, wz, 3, 17, "dark_oak_planks"); k.disc(wx, wz, 1, 18, "dark_oak_planks")
    k.ring(wx, wz, 5.5, 6.6, 11, 11, "spruce_fence")
    k.ladder(wx - 3, wz - 4, 1, 10, "n")
    k.air(wx - 3, 10, wz - 4, wx - 3, 10, wz - 4); k.ladder(wx - 3, wz - 4, 1, 10, "n")
    k.reserve(wx - 7, wz - 7, wx + 7, wz + 7)
    # maintenance shed (east): tracks run through it
    k.box(188, 1, 186, 244, 8, 214, "light_gray_concrete", roof="gray_concrete")
    k.windows(188, 186, 244, 214, 5, 2, 4, "glass")
    for zz in (194, 206):
        track_x(zz, 172, 244)
        k.air(188, 1, zz - 2, 188, 6, zz + 2); k.air(244, 1, zz - 2, 244, 6, zz + 2)
    k.door(188, 186, 244, 214, "n", w=3, at=200); k.door(188, 186, 244, 214, "n", w=3, at=230)
    k.door(188, 186, 244, 214, "s", w=3, at=210)
    _train(k, 196, 194, ["loco"]); _train(k, 214, 206, ["tank", "box"])
    for px_ in (200, 222):                      # work platforms beside the engines
        k.fill(px_, 1, 199, px_ + 8, 2, 201, "yellow_concrete")
    k.reserve(186, 184, 246, 216)
    # attackers' signal box and coal pile
    k.house(50, 184, 58, 194, 2, "bricks", "dark_oak_planks", floor_blk="spruce_planks", glass="glass",
            doors=("n", "e"), pitched="dark_oak_stairs", fh=4)
    k.mound(68, 214, 6, 4, "coal_block", "coal_block"); k.reserve(62, 208, 74, 220)
    k.mound(174, 222, 4, 3, "coal_block", "coal_block"); k.reserve(170, 218, 178, 226)

    # ---- depots filling the corners: fuel tanks, a workers' hut, rail stacks, a container transfer yard, station road
    def fuel_tank(x, z, rr=4, h=6, col="white_concrete"):
        k.disc(x, z, rr, 1, col, h)
        k.disc(x, z, rr - 1, h + 1, "light_gray_concrete")
        k.ring(x, z, rr - 0.4, rr + 0.6, h + 1, h + 1, "iron_bars")
        k.ladder(x, z + rr + 1, 1, h, "s")
        k.reserve(x - rr - 1, z - rr - 1, x + rr + 1, z + rr + 2)
    fuel_tank(16, 78, 5, 6); fuel_tank(38, 84, 4, 5, "light_gray_concrete")
    fuel_tank(18, 176, 5, 6); fuel_tank(238, 176, 4, 5, "light_gray_concrete")
    k.box(6, 1, 34, 20, 4, 46, "spruce_planks", roof="dark_oak_planks")          # workers' hut (NW)
    k.windows(6, 34, 20, 46, 2, 1, 3, "glass_pane"); k.door(6, 34, 20, 46, "e", w=2); k.door(6, 34, 20, 46, "s", w=2)
    k.reserve(5, 33, 21, 47)
    def rails_stack(x, z):
        k.fill(x, 1, z, x + 6, 1, z + 1, "iron_block")
        k.fill(x, 2, z, x + 6, 2, z, TIEX)
    for (x, z) in ((8, 54), (8, 60), (230, 60), (238, 100 - 4)):
        if k.empty(x, z, x + 6, z + 1):
            rails_stack(x, z); k.reserve(x, z, x + 6, z + 1)
    # container transfer yard (attackers' west): stacks + a gantry over the lane
    for i, (x, z) in enumerate(((62, 196), (62, 206), (62, 216), (80, 196), (80, 216))):
        k.container(x, z, True, stack=r.randint(0, 1))
        k.reserve(x, z, x + 6, z + 2)
    for gz in (194, 220):
        k.fill(72, 1, gz, 72, 9, gz, "orange_concrete"); k.fill(78, 1, gz, 78, 9, gz, "orange_concrete")
    k.fill(72, 10, 194, 78, 10, 220, "orange_concrete"); k.air(73, 10, 195, 77, 10, 219)
    k.fill(73, 10, 205, 77, 10, 207, "yellow_concrete"); k.fill(75, 7, 206, 75, 9, 206, "iron_chain")
    # the same on the defenders' east (a small transfer yard beside the coal tipple)
    # station road with parked buses (between the station and the attackers' spawn yard)
    k.paint(84, 212, 172, 220, "cobblestone")
    for x in range(86, 172, 8):
        k.paint(x, 216, x + 3, 216, "white_concrete")
    for x in (92, 140):
        _bus(k, x, 213, True, r.choice(["green_concrete", "red_concrete"]))
    for x in (110, 120, 158):
        _car(k, x, 217, True, r.choice(_CAR_COLS))
    k.reserve(84, 212, 172, 220)
    # defenders' road north of the goods shed
    k.paint(96, 30, 160, 36, "cobblestone")
    for x in (102, 146):
        k.truck(x, 31, True, "blue_concrete", "white_concrete")
    k.reserve(96, 30, 160, 36)

    # ---- props: sleepers stacks, barrels, lamp posts, low cover in both halves
    def sleepers(x, z):
        k.fill(x, 1, z, x + 3, 1, z + 1, TIEX)
        if r.random() < 0.5:
            k.fill(x, 2, z, x + 3, 2, z, TIEX)
    k.scatter(14, sleepers, 8, 30, n - 12, 90, 4, 2, 2)
    k.scatter(14, sleepers, 8, 164, n - 12, 226, 4, 2, 2)
    def shed(x, z):
        w, d_ = 7, 5
        k.box(x, 1, z, x + w - 1, 3, z + d_ - 1, r.choice(["spruce_planks", "oak_planks", "bricks"]), roof="dark_oak_slab")
        k.door(x, z, x + w - 1, z + d_ - 1, r.choice("nsew"), w=2)
        k.set(x + 2, 1, z + 2, "barrel")
    k.scatter(6, shed, 8, 30, n - 14, 88, 7, 5, 3)
    k.scatter(6, shed, 8, 164, n - 14, 222, 7, 5, 3)
    def heap(x, z):
        k.mound(x + 2, z + 2, 3, 2, r.choice(["gravel", "coarse_dirt"]), "dirt")
    k.scatter(5, heap, 8, 30, n - 14, 88, 5, 5, 3)
    k.scatter(5, heap, 8, 164, n - 14, 222, 5, 5, 3)
    k.cover_field(34, 8, 28, n - 10, 92, "barrel")
    k.cover_field(34, 8, 162, n - 10, 226, "barrel")
    for (lx, lz) in ((20, 92), (90, 92), (166, 92), (236, 92), (20, 164), (90, 164), (166, 164), (236, 164)):
        if k.empty(lx, lz, lx, lz):
            k.lamp(lx, lz, 5, "dark_oak_fence")
    # spawn yards: a few pallets
    for zz in (14, 241):
        for x in range(36, 226, 38):
            k.fill(x, 1, zz, x + 2, 1, zz, TIEX)
    return {"site": {"a": A, "b": B}, "accent": "orange_concrete"}


# ======================================================================= 3. CRATER
def _trailer(k, x, z, along_x=True, wall="white_terracotta", roof="smooth_stone_slab", stripe="orange_terracotta"):
    """Site office trailer 9 x 4 (walk-in, 3 high)."""
    if along_x:
        x2, z2 = x + 8, z + 3
    else:
        x2, z2 = x + 3, z + 8
    k.box(x, 1, z, x2, 3, z2, wall, roof=k.b(roof) if roof.endswith("_slab") else roof)
    if along_x:
        k.fill(x, 1, z, x2, 1, z, stripe); k.fill(x, 1, z2, x2, 1, z2, stripe)
    else:
        k.fill(x, 1, z, x, 1, z2, stripe); k.fill(x2, 1, z, x2, 1, z2, stripe)
    k.windows(x, z, x2, z2, 2, 1, 3, "glass_pane")
    k.door(x, z, x2, z2, "s" if along_x else "e", w=1)
    k.reserve(x, z, x2, z2, 1)


def _dish(k, x, z, h=7, rr=4):
    """Radar / satellite dish on a pylon: a shallow bowl facing up."""
    k.fill(x, 1, z, x, h - 1, z, "iron_block")
    k.disc(x, z, rr - 2, h, "light_gray_concrete")
    k.ring(x, z, rr - 2, rr - 0.5, h + 1, h + 1, "white_concrete")
    k.ring(x, z, rr - 0.5, rr + 0.6, h + 2, h + 2, "white_concrete")
    k.fill(x, h + 1, z, x, h + 3, z, "iron_bars"); k.set(x, h + 4, z, "redstone_lamp")
    k.reserve(x - rr, z - rr, x + rr, z + rr)


def _excavator(k, x, z, facing="e"):
    """Yellow excavator: tracks, body, cab, a boom reaching out toward `facing`, bucket on the ground."""
    k.fill(x, 1, z, x + 6, 1, z, "black_concrete"); k.fill(x, 1, z + 4, x + 6, 1, z + 4, "black_concrete")
    k.fill(x + 1, 2, z, x + 5, 3, z + 4, "yellow_concrete")
    k.fill(x + 1, 4, z + 3, x + 3, 5, z + 4, "yellow_concrete"); k.fill(x + 1, 4, z + 3, x + 2, 4, z + 4, "black_stained_glass")
    sx = 1 if facing == "e" else -1
    bx = x + 6 if facing == "e" else x
    k.line(bx, z + 2, bx + sx * 5, z + 2, 1, 4, "yellow_concrete")
    k.line(bx, z + 2, bx, z + 2, 1, 4, "yellow_concrete", 6)
    k.fill(bx + sx * 5, 2, z + 2, bx + sx * 5, 3, z + 2, "yellow_concrete")
    k.fill(bx + sx * 6, 1, z + 1, bx + sx * 6, 2, z + 3, "gray_concrete")
    k.reserve(min(x, bx + sx * 6), z, max(x + 6, bx + sx * 6), z + 4)


@design("crater")
def crater(k):
    """Meteor crater: a raised, layered rim (up to y 10, gentle outside, steep inside with four ramps) around a
    scorched basin with the black meteorite in the middle under a research scaffold ring; four gaps cut the rim on the
    diagonals. Outside: the research base with domes, trailers, an antenna mast and a radar dish (site A, west), the
    excavation camp with diggers and spoil heaps (site B, east), and the attackers' field camp in the south."""
    n, r = k.n, k.r
    X, Z = _grid(k)
    rnd = _rnd(k)
    k.ground("sand")
    _mfill(k, rnd < 0.12, 0, 0, "smooth_sandstone")
    _mfill(k, (rnd > 0.93), 0, 0, "red_sand")
    k.border(3, "cut_sandstone", top="sandstone_slab")
    k.reserve(0, 0, n - 1, 26); k.reserve(0, 229, n - 1, n - 1)
    cx, cz = 128, 128
    d = np.hypot(X - cx, Z - cz)
    th = np.arctan2(Z - cz, X - cx)
    Rp = 60 + 4 * np.sin(3 * th + 1) + 3 * np.sin(5 * th + 2) + 1.5 * np.sin(9 * th)
    dd = d - Rp
    hm = np.where(dd < 0, 20 * (1 + dd / 11.0), 20 * (1 - dd / 22.0))
    # four ramps on the inner face (N, S, E, W): a gentler tongue into the basin
    for a0 in (0, 90, 180, 270):
        off = np.abs(((np.degrees(th) - a0 + 180) % 360) - 180) * np.pi / 180 * d
        ramp = (off < 2.6) & (dd < 0)
        hm = np.where(ramp, np.maximum(hm, 20 * (1 + dd / 22.0)), hm)
    # four gaps on the diagonals, with sloped sides
    for a0 in (45, 135, 225, 315):
        off = np.abs(((np.degrees(th) - a0 + 180) % 360) - 180) * np.pi / 180 * d
        hm = np.where(off < 30, np.minimum(hm, np.maximum(0, (off - 4.5) * 3.0)), hm)
    hm2 = np.clip(np.floor(hm), 0, 20).astype(int)
    full = hm2 // 2
    inner = dd < 0
    # strata by height (visible on the steep inner face)
    STRATA = ["terracotta", "orange_terracotta", "terracotta", "yellow_terracotta", "white_terracotta", "orange_terracotta",
              "brown_terracotta", "terracotta", "yellow_terracotta", "sandstone", "sandstone"]
    for y in range(1, 11):
        sl = k.a[:, y, :]
        sl[full > y] = k._id(STRATA[y])
        sl[(full == y) & inner] = k._id("red_sand")
        sl[(full == y) & ~inner] = k._id("sand")
    SL = k.b("sandstone_slab", type="bottom")
    SLR = k.b("red_sandstone_slab", type="bottom")
    for y in range(1, 12):
        m = ((hm2 % 2) == 1) & (full + 1 == y)
        sl = k.a[:, y, :]
        sl[m & inner] = SLR
        sl[m & ~inner] = SL
    k.reserve(0, 0, 0, 0)
    rim = d < Rp + 23
    k.occ[rim & (hm2 > 0)] = True

    # ---- basin: scorched floor, cracks glowing, the meteorite
    basin = dd < -10
    _mfill(k, basin, 0, 0, "smooth_basalt")
    _mfill(k, basin & (rnd < 0.35), 0, 0, "tuff")
    _mfill(k, (d < 30) & (rnd < 0.55), 0, 0, "blackstone")
    _mfill(k, (d < 18), 0, 0, "polished_blackstone")
    for a_ in range(0, 360, 40):
        a2 = a_ + r.randint(-12, 12)
        x2_, z2_ = cx + 40 * math.cos(math.radians(a2)), cz + 40 * math.sin(math.radians(a2))
        k.line(cx, cz, x2_, z2_, 1, 0, "basalt")
        k.set(int((cx + x2_) / 2), 0, int((cz + z2_) / 2), "shroomlight")
    rock = ((X - cx) / 10.5) ** 2 + ((Z - cz) / 8.5) ** 2
    rk = _rnd(k)
    spike = np.zeros_like(rock)
    for _ in range(7):                                   # jagged shards sticking out of the rock
        sx_, sz_ = cx + r.randint(-7, 7), cz + r.randint(-6, 6)
        spike = np.maximum(spike, np.clip(1 - np.hypot(X - sx_, Z - sz_) / 2.2, 0, 1) * r.randint(3, 6))
    for y in range(1, 17):
        m = (rock + ((y - 1) / 11.5) ** 2 <= 1.0) | ((spike > 0) & (rock < 1) & (y <= 10 + spike) & (rock + ((y - 1 - spike) / 11.5) ** 2 <= 1.0))
        if not m.any():
            continue
        sl = k.a[:, y, :]
        sl[m] = k._id("blackstone")
        sl[m & (rk < 0.3)] = k._id("obsidian")
        sl[m & (rk > 0.9)] = k._id("amethyst_block")
        sl[m & (rk > 0.97)] = k._id("shroomlight")
        sl[m & (rk > 0.85) & (rk <= 0.9)] = k._id("gilded_blackstone")
    # amethyst clusters on top of the rock
    for _ in range(50):
        x, z = r.randint(cx - 10, cx + 10), r.randint(cz - 8, cz + 8)
        col = k.a[x, :, z]
        top = int(np.nonzero(col)[0].max()) if col.any() else 0
        if top >= 1 and top < 20 and k.name(x, top, z) in ("blackstone", "obsidian", "amethyst_block"):
            k.set(x, top + 1, z, k.b("amethyst_cluster", facing="up", waterlogged="false"))
    k.reserve(cx - 10, cz - 9, cx + 10, cz + 9)
    # research scaffold ring (walkway y 7, scaffolding posts you can climb) + light towers
    SC = k.b("scaffolding", bottom="false", distance="0", waterlogged="false")
    k.ring(cx, cz, 14, 16.4, 7, 7, "spruce_planks")
    k.ring(cx, cz, 16.4, 17.4, 8, 8, "spruce_fence")
    k.ring(cx, cz, 13.0, 14.0, 8, 8, "spruce_fence")
    for a_ in range(0, 360, 45):
        px_, pz_ = int(round(cx + 15 * math.cos(math.radians(a_ + 22)))), int(round(cz + 15 * math.sin(math.radians(a_ + 22))))
        k.fill(px_, 1, pz_, px_, 7, pz_, SC)
        k.air(px_, 8, pz_, px_, 8, pz_)
    for a_ in (0, 90, 180, 270):           # instrument stations on the ring
        px_, pz_ = int(round(cx + 15 * math.cos(math.radians(a_)))), int(round(cz + 15 * math.sin(math.radians(a_))))
        k.set(px_, 8, pz_, "lodestone")
    k.reserve(cx - 18, cz - 18, cx + 18, cz + 18)
    for (lx, lz) in ((cx - 30, cz - 6), (cx + 30, cz + 6), (cx - 6, cz + 30), (cx + 6, cz - 30)):
        k.fill(lx, 1, lz, lx, 6, lz, "iron_bars"); k.fill(lx - 1, 7, lz, lx + 1, 7, lz, "glowstone")
        k.reserve(lx - 1, lz - 1, lx + 1, lz + 1)
    # basin props: lab trailers, sample crates, generator carts
    for (x, z, ax) in ((cx - 36, cz - 4, False), (cx + 32, cz - 6, False), (cx - 10, cz - 38, True), (cx + 2, cz + 34, True)):
        _trailer(k, x, z, ax, "white_concrete", "smooth_stone_slab", "light_blue_terracotta")
    k.cover_field(26, cx - 44, cz - 44, cx + 44, cz + 44, "barrel", "light_gray_concrete")

    # ---- outside: roads (packed dirt) from the spawn yards to the rim gaps
    for (x1_, z1_, x2_, z2_) in ((40, 26, 92, 92), (216, 26, 164, 92), (40, 229, 92, 164), (216, 229, 164, 164),
                                 (128, 26, 128, 52), (128, 229, 128, 204)):
        k.line(x1_, z1_, x2_, z2_, 4, 0, "coarse_dirt")
    # research base (defenders' west, site A)
    A = (52, 64)
    k.reserve(A[0] - 8, A[1] - 8, A[0] + 8, A[1] + 8)
    k.paint(40, 52, 66, 78, "smooth_stone"); k.paint(42, 54, 64, 76, "light_gray_concrete")
    _dome(k, 28, 42, 7, "white_concrete", "glass", door="e")
    _dome(k, 80, 38, 6, "white_concrete", "glass", door="s")
    _trailer(k, 14, 60, False); _trailer(k, 70, 60, False); _trailer(k, 40, 86, True)
    k.fill(22, 1, 84, 22, 22, 84, "iron_bars"); k.set(22, 23, 84, k.b("lightning_rod")); k.fill(21, 1, 83, 23, 1, 85, "iron_block")
    for y_ in (8, 14, 20):
        k.fill(21, y_, 84, 23, y_, 84, "iron_bars")
    k.reserve(20, 82, 24, 86)
    _dish(k, 84, 88, 8, 5)
    k.fence(36, 48, 70, 48, "iron_bars"); k.air(50, 1, 48, 54, 1, 48)
    # excavation camp (defenders' east, site B)
    B = (204, 64)
    k.reserve(B[0] - 8, B[1] - 8, B[0] + 8, B[1] + 8)
    k.paint(192, 52, 216, 76, "coarse_dirt")
    _excavator(k, 170, 50, "w"); _excavator(k, 226, 80, "e")
    for (hx, hz, hr) in ((232, 44, 6), (180, 86, 5), (222, 98, 4)):
        k.mound(hx, hz, hr, 4, "sand", "sandstone"); k.reserve(hx - hr, hz - hr, hx + hr, hz + hr)
    k.truck(186, 36, True, "yellow_concrete", "orange_terracotta"); k.reserve(186, 36, 192, 38)
    _trailer(k, 236, 60, False, "yellow_terracotta"); _trailer(k, 198, 88, True, "yellow_terracotta")
    # drill rig: a lattice tower over a drill pad
    k.paint(168, 70, 174, 76, "polished_andesite")
    for px_, pz_ in ((168, 70), (174, 70), (168, 76), (174, 76)):
        k.line(px_, pz_, 171, 73, 1, 1, "iron_bars")
    k.fill(170, 1, 72, 172, 14, 74, "iron_bars"); k.air(171, 1, 73, 171, 14, 73); k.fill(171, 1, 73, 171, 12, 73, "iron_chain")
    k.fill(169, 15, 71, 173, 15, 75, "yellow_concrete")
    k.reserve(167, 69, 175, 77)
    # attackers' field camp (south): tents, trucks, a dome, a dish, generators
    _dome(k, 60, 196, 6, "light_gray_concrete", "glass", door="n")
    _dish(k, 196, 200, 7, 4)
    for (tx_, tz_) in ((96, 206), (150, 206), (112, 216), (136, 216)):
        k.tent(tx_, tz_, 8, 5, "green_wool", "spruce_fence"); k.reserve(tx_, tz_, tx_ + 7, tz_ + 4)
    k.truck(30, 210, True, "green_concrete", "green_terracotta"); k.truck(214, 214, True, "green_concrete", "green_terracotta")
    k.reserve(30, 210, 36, 212); k.reserve(214, 214, 220, 216)
    _trailer(k, 26, 180, True, "white_terracotta"); _trailer(k, 222, 178, True, "white_terracotta")
    _excavator(k, 84, 170, "e")
    k.mound(110, 178, 4, 3, "sand", "sandstone"); k.reserve(106, 174, 114, 182)
    # ejecta: black meteorite chunks thrown out around the rim (radial streaks)
    for _ in range(90):
        a_ = r.uniform(0, 2 * math.pi)
        dist = r.uniform(84, 120)
        x, z = int(cx + dist * math.cos(a_)), int(cz + dist * math.sin(a_))
        if 6 <= x < n - 6 and 30 <= z < n - 30 and k.free(x - 2, z - 2, x + 2, z + 2) and k.empty(x - 2, z - 2, x + 2, z + 2):
            rr = r.choice((1, 1, 2, 2, 3))
            k.rock(x, z, rr, r.choice(["blackstone", "basalt", "blackstone", "obsidian"]), "blackstone" if rr > 1 else None)
            k.disc(x, z, rr + 2, 0, "red_sand")
            k.reserve(x - rr, z - rr, x + rr, z + rr)
    # terracotta buttes at the map sides (sight-line breakers) and low dunes
    for (bx, bz, br, bh) in ((14, 128, 7, 13), (242, 128, 7, 13), (20, 160, 5, 9), (236, 96, 5, 9), (120, 30 + 8, 0, 0)):
        if br == 0:
            continue
        for y in range(1, bh + 1):
            rr = br - (y * 3) // (bh + 1) + (1 if y < 3 else 0)
            k.disc(bx, bz, rr, y, ["terracotta", "orange_terracotta", "white_terracotta", "brown_terracotta"][(y // 3) % 4])
        k.disc(bx, bz, br - 3, bh + 1, "red_sand")
        k.reserve(bx - br - 1, bz - br - 1, bx + br + 1, bz + br + 1)
    def dune(x, z):
        k.mound(x + 4, z + 4, r.randint(5, 8), r.randint(2, 3), "sand", "sandstone")
    k.scatter(12, dune, 6, 30, n - 16, 92, 9, 9, 4)
    k.scatter(12, dune, 6, 164, n - 16, n - 40, 9, 9, 4)
    # supply crates / sandbag nests between the camps
    k.cover_field(30, 8, 30, n - 10, 96, "barrel", "mud_bricks")
    k.cover_field(30, 8, 160, n - 10, n - 30, "barrel", "mud_bricks")
    # desert boulders and dry bushes everywhere outside the rim
    outside = dd > 24
    def boulder(x, z):
        if outside[x, z]:
            k.rock(x, z, r.randint(1, 2), r.choice(["sandstone", "smooth_sandstone", "terracotta"]))
    k.scatter(40, boulder, 6, 30, n - 7, n - 30, 3, 3, 3)
    for _ in range(140):
        x, z = r.randint(4, n - 5), r.randint(4, n - 5)
        if outside[x, z] and k.a[x, 1, z] == 0 and k.name(x, 0, z) == "sand":
            k.set(x, 1, z, "dead_bush")
    # low cover in the spawn yards
    for zz in (14, 241):
        for x in range(34, 222, 30):
            k.fill(x, 1, zz, x + 2, 1, zz, "sandstone_wall")
    return {"site": {"a": A, "b": B}, "accent": "light_blue_concrete"}


# ======================================================================= 4. HARBOR
def _sts_crane(k, zc, xl=156, xs=172, tip=216, col="red_concrete", col2="white_concrete"):
    """Ship-to-shore gantry crane: four legs on the quay, a girder at y 21 reaching over the water, an A-frame."""
    for x in (xl, xs):
        for z in (zc - 6, zc + 5):
            k.fill(x, 1, z, x + 1, 20, z + 1, col)
        k.fill(x, 9, zc - 6, x + 1, 10, zc + 6, col)                     # portal beam
    k.fill(xl, 20, zc - 6, xs + 1, 20, zc - 5, col); k.fill(xl, 20, zc + 5, xs + 1, 20, zc + 6, col)
    for z in (zc - 2, zc + 2):                                             # girder (two box beams)
        k.fill(xl - 8, 21, z, tip, 22, z, col2)
    k.fill(xl - 8, 21, zc - 2, xl - 8, 22, zc + 2, col2)
    k.fill(xl - 8, 23, zc - 3, xl - 1, 25, zc + 3, col)                    # machinery house
    k.fill(xs + 6, 20, zc - 2, xs + 9, 20, zc + 2, "light_gray_concrete")  # operator cab under the girder
    k.fill(xs + 6, 19, zc - 1, xs + 9, 19, zc + 1, "black_stained_glass")
    for x in (xs - 2, xs + 2):                                             # A-frame
        k.line(x, zc - 2, x, zc - 2, 1, 23, col, 27); k.line(x, zc + 2, x, zc + 2, 1, 23, col, 27)
    k.fill(xs - 2, 28, zc - 2, xs + 2, 28, zc + 2, col)
    for i in range(1, 9):                                                  # stays to the boom tip (chains)
        x = xs + int((tip - xs) * i / 9)
        y = 28 - int(5 * i / 9)
        k.set(x, y, zc - 2, "iron_chain"); k.set(x, y, zc + 2, "iron_chain")
    tx = tip - 14                                                          # trolley + spreader over the ship
    k.fill(tx, 20, zc - 1, tx + 2, 20, zc + 1, "yellow_concrete")
    k.fill(tx + 1, 14, zc, tx + 1, 19, zc, "iron_chain")
    k.fill(tx - 2, 13, zc - 1, tx + 4, 13, zc + 1, "yellow_concrete")
    k.reserve(xl, zc - 6, xs + 1, zc - 5); k.reserve(xl, zc + 5, xs + 1, zc + 6)


@design("harbor")
def harbor(k):
    """Grand harbor: a quay along the east with a walled sea basin, a huge cargo ship moored along it (walkable deck with
    container bays, raised forecastle at the bow, a five-deck bridge at the stern, gangways from the quay), three red
    ship-to-shore cranes reaching over the ship, a container yard with zig-zag lanes, big warehouses on the west and a
    breakwater with a lighthouse beyond the basin. Site A = west loading yard, B = quay apron under the cranes."""
    n, r = k.n, k.r
    X, Z = _grid(k)
    k.ground("gray_concrete")
    k.border(3, "stone_bricks", top="stone_brick_slab")
    k.reserve(0, 0, n - 1, 26); k.reserve(0, 229, n - 1, n - 1)
    # paving zones
    k.paint(1, 1, n - 2, 26, "smooth_stone"); k.paint(1, 229, n - 2, n - 2, "smooth_stone")
    k.paint(140, 27, 175, 228, "smooth_stone")                 # quay apron
    k.paint(4, 27, 58, 228, "polished_andesite")               # warehouse district
    for z in range(30, 228, 4):
        k.paint(141, z, 141, z + 1, "yellow_concrete")
    k.paint(58, 27, 64, 228, "gray_concrete")
    for z in range(30, 228, 6):
        k.paint(61, z, 61, z + 2, "white_concrete")
    # ---- sea basin (x 176..236, z 34..222), quay edge + breakwater with a lighthouse
    k.paint(175, 33, 237, 223, "stone_bricks")
    k.paint(176, 34, 236, 222, "water")
    k.paint(238, 27, n - 2, 228, "cobblestone")
    br = (X >= 246) & (X <= n - 2) & (Z >= 27) & (Z <= 228)
    rk = _rnd(k)
    _mfill(k, br & (rk < 0.35), 1, 1, "andesite")
    _mfill(k, br & (rk < 0.12), 2, 2, "stone")
    k.reserve(238, 27, n - 1, 228)
    for z in range(36, 222, 9):                    # bollards along the quay
        k.set(174, 1, z, "polished_blackstone")
    for z in range(40, 222, 18):
        k.fill(174, 1, z + 3, 174, 1, z + 5, "stone_brick_wall")
    lx, lz = 243, 128
    for y in range(1, 21):
        k.disc(lx, lz, 3, y, "red_concrete" if (y // 3) % 2 == 0 else "white_concrete")
    k.disc(lx, lz, 5, 21, "smooth_stone"); k.ring(lx, lz, 4.5, 5.6, 22, 22, "iron_bars")
    k.disc(lx, lz, 2, 22, "glass", 24); k.set(lx, 23, lz, "sea_lantern"); k.disc(lx, lz, 3, 25, "red_concrete"); k.set(lx, 26, lz, "red_concrete")
    k.air(lx - 1, 1, lz - 3, lx + 1, 3, lz - 3)                     # door
    k.reserve(lx - 6, lz - 6, lx + 6, lz + 6)
    # tug boat in the north of the basin
    k.fill(214, 0, 42, 220, 2, 54, "red_concrete"); k.fill(215, 3, 46, 219, 5, 50, "white_concrete")
    k.fill(215, 4, 46, 219, 4, 50, "black_stained_glass"); k.fill(217, 6, 48, 217, 8, 48, "black_concrete")

    # ---- the cargo ship (x 186..206, z 66..190), deck y 6
    S0, S1, SZ0, SZ1 = 186, 206, 66, 190
    sw = S1 - S0
    for z in range(SZ0, SZ1 + 1):
        t = min(1.0, (z - SZ0) / 16.0)                     # bow taper
        half = int(round(1 + (sw / 2 - 1) * math.sqrt(t)))
        if z > SZ1 - 4:
            half = sw // 2 - (z - (SZ1 - 4))               # rounded stern
        c = (S0 + S1) // 2
        x1, x2 = c - half, c + half
        k.fill(x1, 0, z, x2, 1, z, "red_concrete")
        k.fill(x1, 2, z, x2, 5, z, "blue_concrete")
        k.fill(x1, 6, z, x2, 6, z, "gray_concrete")
        k.set(x1, 7, z, "white_concrete"); k.set(x2, 7, z, "white_concrete")
    k.fill(S0, 7, SZ1, S1, 7, SZ1, "white_concrete")
    k.reserve(S0 - 1, SZ0 - 1, S1 + 1, SZ1 + 1)
    # forecastle (raised bow deck y 8) with stairs, mast, windlass
    for z in range(SZ0, SZ0 + 18):
        row = k.a[:, 6, z]
        xs_ = np.nonzero(row == k._id("gray_concrete"))[0]
        if len(xs_):
            k.fill(int(xs_.min()), 7, z, int(xs_.max()), 8, z, "white_concrete")
            k.fill(int(xs_.min()) + 1, 8, z, int(xs_.max()) - 1, 8, z, "gray_concrete")
    for z in range(SZ0, SZ0 + 18):
        row = k.a[:, 8, z]
        xs_ = np.nonzero(row)[0]
        if len(xs_):
            k.set(int(xs_.min()), 9, z, "white_concrete"); k.set(int(xs_.max()), 9, z, "white_concrete")
    _ramp(k, 195, SZ0 + 19, "n", 2, 3, "stone_brick_stairs", "gray_concrete", y=7)
    k.fill(196, 9, SZ0 + 6, 196, 17, SZ0 + 6, "white_concrete"); k.set(196, 18, SZ0 + 6, "redstone_lamp")
    k.fill(194, 9, SZ0 + 10, 198, 9, SZ0 + 11, "black_concrete")
    # container bays across the deck (z 88..160), hatch covers between
    for bz in range(88, 162, 12):
        for (bx1, bx2) in ((188, 194), (198, 204)):
            hgt = r.randint(1, 3)
            for s_ in range(hgt):
                c = r.choice(["orange_concrete", "blue_concrete", "red_concrete", "green_concrete", "cyan_concrete",
                              "white_concrete", "brown_concrete", "gray_concrete", "yellow_concrete"])
                k.fill(bx1, 7 + 3 * s_, bz, bx2, 9 + 3 * s_, bz + 3, c)
        k.fill(188, 7, bz + 6, 204, 7, bz + 8, k.b("smooth_stone_slab"))
    # deck cranes
    for cz_ in (100, 148):
        k.fill(196, 7, cz_, 196, 16, cz_, "yellow_concrete")
        k.line(196, cz_, 196, cz_ + 9, 1, 16, "yellow_concrete")
        k.fill(196, 12, cz_ + 9, 196, 15, cz_ + 9, "iron_chain")
    # superstructure at the stern: level A (y 7..12, walk-in) + bridge (y 14..18) + wings + funnel
    k.box(189, 7, 170, 203, 12, 184, "white_concrete", roof="white_concrete")
    k.windows(189, 170, 203, 184, 9, 2, 3, "black_stained_glass")
    k.door(189, 170, 203, 184, "n", w=3, y=7); k.door(189, 170, 203, 184, "w", w=2, y=7); k.door(189, 170, 203, 184, "e", w=2, y=7)
    k.box(191, 14, 174, 201, 17, 184, "white_concrete", roof="white_concrete")
    k.fill(191, 16, 174, 201, 17, 174, "black_stained_glass"); k.fill(192, 15, 174, 200, 15, 174, "white_concrete")
    k.fill(187, 14, 174, 205, 14, 177, "white_concrete")                  # bridge wings (walkable)
    k.fill(187, 15, 174, 187, 15, 177, "iron_bars"); k.fill(205, 15, 174, 205, 15, 177, "iron_bars")
    k.door(191, 174, 201, 184, "w", w=2, y=14); k.door(191, 174, 201, 184, "e", w=2, y=14)
    k.fill(194, 13, 186, 198, 22, 189, "black_concrete"); k.fill(194, 18, 186, 198, 19, 189, "orange_concrete")
    k.air(195, 13, 187, 197, 22, 188)
    k.fill(188, 7, 186, 204, 7, 189, "gray_concrete")
    # stairs: main deck -> level A roof (y 13) on the west side, roof -> wings (y 14) one step
    _ramp(k, 188, 184, "n", 7, 1, "stone_brick_stairs", "white_concrete", y=7)
    _ramp(k, 204, 184, "n", 7, 1, "stone_brick_stairs", "white_concrete", y=7)
    k.fill(188, 13, 177, 188, 13, 178, "white_concrete"); k.fill(204, 13, 177, 204, 13, 178, "white_concrete")
    # gangways from the quay (y 1 -> deck y 6)
    for gz in (96, 160):
        for i in range(3):
            k.stairs_run(176, 1, gz + i, "e", 6, "spruce_stairs", "spruce_planks")
        k.fill(182, 6, gz, 186, 6, gz + 2, "spruce_planks")
        k.fill(176, 7, gz - 1, 185, 7, gz - 1, "iron_bars"); k.fill(176, 7, gz + 3, 185, 7, gz + 3, "iron_bars")
        k.air(186, 7, gz, 186, 7, gz + 2)
        k.reserve(175, gz - 1, 186, gz + 3)

    # ---- three ship-to-shore cranes over the quay
    for zc in (92, 128, 164):
        _sts_crane(k, zc, col=("red_concrete" if zc != 128 else "orange_concrete"))
    # straddle carriers + trucks on the apron
    def straddle(x, z):
        for dx in (0, 5):
            for dz in (0, 8):
                k.fill(x + dx, 1, z + dz, x + dx, 6, z + dz, "yellow_concrete")
        k.fill(x, 7, z, x + 5, 7, z + 8, "yellow_concrete"); k.air(x + 1, 7, z + 1, x + 4, 7, z + 7)
        k.fill(x, 7, z, x + 1, 8, z + 1, "black_stained_glass")
    for (x, z) in ((144, 48), (148, 200), (144, 140)):
        straddle(x, z); k.reserve(x, z, x + 5, z + 8)
    k.truck(150, 60, False, "white_concrete", "blue_concrete"); k.reserve(150, 60, 152, 66)
    k.truck(160, 180, False, "red_concrete", "orange_concrete"); k.reserve(160, 180, 162, 186)

    # ---- container yard (x 66..136): blocks of stacked containers with zig-zag lanes
    cols = ["orange_concrete", "blue_concrete", "red_concrete", "green_concrete", "cyan_concrete", "white_concrete",
            "brown_concrete", "gray_concrete", "light_blue_concrete", "purple_concrete"]
    zrow = 0
    for bz in range(32, 222, 13):
        off = 0 if zrow % 2 == 0 else 11
        zrow += 1
        for bx in range(68 + off, 132, 22):
            if bx + 14 > 136:
                continue
            if 116 <= bz <= 132 and 88 <= bx <= 110:     # the yard office square in the middle
                continue
            for row in range(2):
                for j in range(2):
                    x = bx + 7 * j
                    z = bz + 3 * row
                    h_ = r.choice((1, 1, 2, 2, 3))
                    for s_ in range(h_):
                        k.fill(x, 1 + 3 * s_, z, x + 6, 3 + 3 * s_, z + 2, r.choice(cols))
            k.reserve(bx, bz, bx + 13, bz + 5)
    # yard office (2 floors) in the middle of the container yard
    k.house(90, 118, 108, 130, 2, "white_terracotta", "smooth_stone", floor_blk="smooth_stone", band="blue_terracotta",
            glass="glass", doors=("n", "s", "e", "w"), fh=4)
    k.ladder(107, 129, 1, 9, "w")
    k.air(107, 9, 129, 107, 9, 129); k.ladder(107, 129, 1, 9, "w")

    # ---- warehouses on the west (3 big sheds, loading doors to the east)
    def warehouse(z1, z2, wall, roof):
        x1, x2 = 10, 52
        k.box(x1, 1, z1, x2, 8, z2, wall, roof=roof)
        k.fill(x1, 9, z1, x2, 9, z2, roof)
        for z in range(z1 + 4, z2 - 3, 8):                       # roller doors (east) and doors (west)
            k.air(x2, 1, z, x2, 4, z + 3)
            k.fill(x2, 5, z - 1, x2, 5, z + 4, "yellow_concrete")
        k.door(x1, z1, x2, z2, "w", w=2); k.door(x1, z1, x2, z2, "n", w=3); k.door(x1, z1, x2, z2, "s", w=3)
        k.windows(x1, z1, x2, z2, 6, 1, 4, "glass")
        for x in range(x1 + 5, x2 - 4, 8):                        # shelving rows (barrels) with aisles
            for z in range(z1 + 3, z2 - 3, 12):
                k.fill(x, 1, z, x + 1, r.randint(2, 4), z + 6, r.choice(["barrel", "spruce_planks", "oak_planks"]))
        k.reserve(x1, z1, x2, z2, 1)
    warehouse(34, 70, "cyan_terracotta", "light_gray_concrete")
    warehouse(104, 152, "white_terracotta", "gray_concrete")
    warehouse(186, 222, "light_blue_terracotta", "light_gray_concrete")
    A, B = (36, 86), (164, 110)
    k.reserve(A[0] - 8, A[1] - 8, A[0] + 8, A[1] + 8); k.reserve(B[0] - 7, B[1] - 7, B[0] + 7, B[1] + 7)
    k.truck(14, 78, True, "white_concrete", "red_concrete"); k.truck(44, 94, True, "blue_concrete", "white_concrete")
    k.reserve(14, 78, 20, 80); k.reserve(44, 94, 50, 96)
    k.truck(14, 168, True, "white_concrete", "orange_concrete"); k.truck(40, 160, True, "green_concrete", "white_concrete")
    k.reserve(14, 168, 20, 170); k.reserve(40, 160, 46, 162)
    # forklifts, pallets and barrels on every yard
    def pallet(x, z):
        k.fill(x, 1, z, x + 1, 1, z + 1, k.b("spruce_slab"))
        k.fill(x, 2, z, x + 1, r.randint(2, 3), z + 1, r.choice(["barrel", "hay_block", "oak_planks"]))
    k.scatter(30, pallet, 6, 30, 170, 226, 2, 2, 2)
    def forklift(x, z):
        k.fill(x, 1, z, x + 1, 2, z + 2, "orange_concrete"); k.fill(x, 3, z, x + 1, 3, z, "black_concrete")
        k.fill(x - 1, 1, z, x - 1, 3, z, "iron_bars")
    k.scatter(8, forklift, 8, 30, 170, 226, 3, 3, 2)
    # low cover in the spawn yards
    for zz in (14, 241):
        for x in range(32, 224, 32):
            k.fill(x, 1, zz, x + 1, 2, zz + 1, "barrel")
    return {"site": {"a": A, "b": B}, "accent": "yellow_concrete"}


# ======================================================================= 5. CAMPUS
def _bleachers(k, x1, x2, z, rows, d, seat="spruce_stairs", body="stone_bricks"):
    """Stepped stands rising toward d (n / s): row i at y 1 + i."""
    dz = 1 if d == "s" else -1
    st = k.b(seat, facing={"s": "south", "n": "north"}[d])
    for i in range(rows):
        zz = z + dz * i
        if i:
            k.fill(x1, 1, zz, x2, i, zz, body)
        k.fill(x1, 1 + i, zz, x2, 1 + i, zz, st)
    zt = z + dz * rows
    k.fill(x1, 1, zt, x2, rows + 1, zt, body)                 # back wall
    for x in (x1, x2):
        k.fill(x, 1, min(z, zt), x, rows + 1, max(z, zt), body)
    k.reserve(x1, min(z, zt), x2, max(z, zt))


@design("campus")
def campus(k):
    """University campus: brick lecture halls (2-3 floors, open windows) around lawns, the library with bookshelf aisles
    and a clock tower (ladder to the belfry) facing the main quad with its fountain; the attackers' side has the dorms,
    a parking lot and the sports field with a running track and bleachers. Site A = west plaza, B = east plaza."""
    n, r = k.n, k.r
    X, Z = _grid(k)
    k.ground("grass_block")
    # campus fence: brick base + iron railings + brick posts
    k.border(1, "bricks")
    for (x1_, z1_, x2_, z2_) in ((0, 0, n - 1, 0), (0, n - 1, n - 1, n - 1), (0, 0, 0, n - 1), (n - 1, 0, n - 1, n - 1)):
        k.fill(x1_, 2, z1_, x2_, 3, z2_, "iron_bars")
    for i in range(0, n, 12):
        for (x_, z_) in ((i, 0), (i, n - 1), (0, i), (n - 1, i)):
            k.fill(x_, 1, z_, x_, 4, z_, "bricks")
    k.reserve(0, 0, n - 1, 26); k.reserve(0, 229, n - 1, n - 1)
    # paths: spawn promenades, two cross walks, the main walk and quad diagonals
    P1, P2 = "polished_andesite", "stone_bricks"
    k.paint(4, 12, n - 5, 17, P1); k.paint(4, 238, n - 5, 243, P1)
    k.paint(4, 88, n - 5, 94, P1); k.paint(4, 160, n - 5, 166, P1)
    for xc in (64, 192):
        k.paint(xc - 2, 4, xc + 2, n - 5, P1)
    k.paint(125, 4, 131, 34, P1); k.paint(125, 60, 131, 98, P1); k.paint(125, 158, 131, 170, P1); k.paint(125, 218, 131, n - 5, P1)
    for x in range(6, n - 6, 7):
        k.paint(x, 90, x, 92, P2); k.paint(x, 162, x, 164, P2)
    # ---- main quad (x 76..180, z 98..158): lawn, diagonal paths, fountain
    k.line(80, 98, 176, 158, 3, 0, P1); k.line(176, 98, 80, 158, 3, 0, P1)
    k.paint(125, 98, 131, 158, P1); k.paint(76, 125, 180, 131, P1)
    k.disc(128, 128, 12, 0, P2); k.disc(128, 128, 10, 0, "polished_andesite")
    k.ring(128, 128, 7.2, 8.4, 1, 1, "quartz_bricks")
    k.disc(128, 128, 7, 0, "quartz_bricks"); k.disc(128, 128, 7, 1, "water")
    k.ring(128, 128, 7.2, 8.4, 1, 1, "quartz_bricks")
    k.disc(128, 128, 2, 1, "quartz_bricks", 3); k.fill(128, 4, 128, 128, 6, 128, "quartz_pillar")
    k.reserve(118, 118, 138, 138)
    # avenues of trees and benches in the quad
    for t in range(6):
        for (ax, az, bx, bz) in ((82, 101, 122, 125), (174, 101, 134, 125), (82, 155, 122, 131), (174, 155, 134, 131)):
            px_ = int(ax + (bx - ax) * (t + 0.5) / 6); pz_ = int(az + (bz - az) * (t + 0.5) / 6)
            for o in (-3, 3):
                x_, z_ = px_ + o, pz_ - o if (ax - bx) * (az - bz) > 0 else pz_ + o
                if k.empty(x_ - 1, z_ - 1, x_ + 1, z_ + 1) and k.free(x_, z_, x_, z_):
                    k.tree(x_, z_, "oak", 5); k.reserve(x_ - 1, z_ - 1, x_ + 1, z_ + 1)
    for (bx, bz) in ((110, 112), (144, 112), (110, 144), (144, 144), (100, 128), (156, 128)):
        if k.empty(bx, bz, bx + 2, bz):
            k.bench(bx, bz, True); k.reserve(bx, bz, bx + 2, bz)
    # statue of the founder (west of the fountain)
    k.fill(96, 1, 104, 98, 2, 106, "stone_bricks"); k.fill(97, 3, 105, 97, 5, 105, "polished_andesite")
    k.set(97, 6, 105, "chiseled_stone_bricks"); k.reserve(95, 103, 99, 107)
    k.fill(158, 1, 150, 160, 2, 152, "stone_bricks"); k.fill(159, 3, 151, 159, 6, 151, "oxidized_copper")
    k.reserve(157, 149, 161, 153)

    # ---- library + clock tower (defenders' middle)
    LX1, LZ1, LX2, LZ2 = 98, 34, 158, 58
    k.house(LX1, LZ1, LX2, LZ2, 2, "stone_bricks", "dark_oak_planks", floor_blk="dark_oak_planks",
            band="chiseled_stone_bricks", glass=None, doors=("s", "n", "e", "w"), fh=6)
    for x in range(LX1 + 6, LX2 - 5, 6):                          # bookshelf aisles
        for z in (LZ1 + 4, LZ1 + 14):
            k.fill(x, 1, z, x + 3, 3, z + 5, "bookshelf")
            k.fill(x, 7, z, x + 3, 9, z + 5, "bookshelf")
    for x in range(LX1 + 4, LX2 - 3, 10):                         # reading tables
        k.fill(x, 1, LZ2 - 4, x + 2, 1, LZ2 - 3, "dark_oak_planks")
    TX1, TZ1 = 123, 58
    k.fill(TX1, 1, TZ1, TX1 + 9, 18, TZ1 + 9, "stone_bricks")
    k.air(TX1 + 1, 1, TZ1 + 1, TX1 + 8, 17, TZ1 + 8)
    k.door(TX1, TZ1, TX1 + 9, TZ1 + 9, "s", w=3, h=4); k.door(TX1, TZ1, TX1 + 9, TZ1 + 9, "e", w=2); k.door(TX1, TZ1, TX1 + 9, TZ1 + 9, "w", w=2)
    k.air(TX1 + 3, 1, TZ1, TX1 + 6, 4, TZ1)                         # opens into the library
    k.ladder(TX1 + 8, TZ1 + 2, 1, 18, "w")
    k.fill(TX1, 18, TZ1, TX1 + 9, 18, TZ1 + 9, "stone_bricks"); k.set(TX1 + 8, 18, TZ1 + 2, k.b("ladder", facing="west"))
    for x_ in (TX1, TX1 + 9):                                        # belfry: corner posts, open arches
        for z_ in (TZ1, TZ1 + 9):
            k.fill(x_, 19, z_, x_, 22, z_, "stone_bricks")
    k.fill(TX1, 19, TZ1, TX1 + 9, 19, TZ1, "stone_brick_wall"); k.fill(TX1, 19, TZ1 + 9, TX1 + 9, 19, TZ1 + 9, "stone_brick_wall")
    k.fill(TX1, 19, TZ1, TX1, 19, TZ1 + 9, "stone_brick_wall"); k.fill(TX1 + 9, 19, TZ1, TX1 + 9, 19, TZ1 + 9, "stone_brick_wall")
    k.fill(TX1, 23, TZ1, TX1 + 9, 23, TZ1 + 9, "stone_bricks")
    k.set(TX1 + 4, 22, TZ1 + 4, k.b("bell", attachment="ceiling", facing="north", powered="false"))
    for i in range(4):                                               # pyramid roof
        k.fill(TX1 + i, 24 + i, TZ1 + i, TX1 + 9 - i, 24 + i, TZ1 + 9 - i, "dark_oak_planks" if i < 3 else "gold_block")
    for (fx, fz, fd) in ((TX1 + 4, TZ1 + 10, "s"), (TX1 + 4, TZ1 - 1, "n")):   # clock faces
        k.fill(fx - 2, 12, fz, fx + 3, 16, fz, "white_concrete")
        k.fill(fx, 14, fz, fx, 16, fz, "black_concrete"); k.fill(fx + 1, 14, fz, fx + 2, 14, fz, "black_concrete")
    k.reserve(TX1 - 1, TZ1 - 1, TX1 + 10, TZ1 + 11)

    # ---- lecture halls (open windows, 2-3 floors) + an observatory
    halls = [((20, 34, 54, 60), 2, "bricks", "red_terracotta", "deepslate_tile_stairs"),
             ((202, 34, 236, 60), 3, "bricks", "white_terracotta", None),
             ((14, 104, 46, 150), 3, "red_nether_bricks", "stone_bricks", None),
             ((210, 104, 242, 150), 2, "mud_bricks", "bricks", None),
             ((150, 70, 176, 84), 2, "bricks", "stone_bricks", "deepslate_tile_stairs"),
             ((80, 70, 106, 84), 2, "bricks", "stone_bricks", "deepslate_tile_stairs")]
    for (x1_, z1_, x2_, z2_), fl, wall, band, pitch in halls:
        k.house(x1_, z1_, x2_, z2_, fl, wall, "stone_bricks", floor_blk="spruce_planks", band=band, glass=None,
                doors=("n", "s", "e", "w"), fh=5, pitched=pitch)
        for f in range(fl):                                          # lecture desks
            for x in range(x1_ + 4, x2_ - 3, 5):
                z = z1_ + (z2_ - z1_) // 2
                k.fill(x, 5 * f + 1, z - 2, x + 2, 5 * f + 1, z - 2, k.b("spruce_slab", type="top"))
    _dome(k, 219, 47, 5, "white_concrete", None, door="s", y=17)
    # ---- west / east plazas (bomb sites)
    A, B = (66, 92), (190, 92)
    for (sx, sz, c) in ((A[0], A[1], "bricks"), (B[0], B[1], "terracotta")):
        k.disc(sx, sz, 9, 0, c); k.disc(sx, sz, 7, 0, "polished_andesite")
        k.reserve(sx - 8, sz - 8, sx + 8, sz + 8)
        for (dx, dz) in ((-11, 0), (11, 0), (0, -11), (0, 11)):
            if k.empty(sx + dx - 1, sz + dz - 1, sx + dx + 1, sz + dz + 1):
                k.fill(sx + dx - 1, 1, sz + dz - 1, sx + dx + 1, 1, sz + dz + 1, "stone_bricks")
                k.fill(sx + dx - 1, 2, sz + dz - 1, sx + dx + 1, 2, sz + dz + 1, "azalea_leaves")
    k.fill(196, 1, 98, 197, 4, 99, "cut_copper"); k.fill(195, 5, 97, 198, 5, 100, "cut_copper")   # sculpture

    # ---- dorms (attackers' middle): two 3-floor blocks with a courtyard
    for (x1_, z1_, x2_, z2_) in ((104, 172, 152, 188), (104, 200, 152, 216)):
        k.house(x1_, z1_, x2_, z2_, 3, "white_terracotta", "smooth_stone", floor_blk="oak_planks", band="light_gray_terracotta",
                glass="glass_pane", doors=("n", "s", "e", "w"), fh=4, pitched="dark_oak_stairs")
        k.door(x1_, z1_, x2_, z2_, "n", w=2, at=x1_ + 8); k.door(x1_, z1_, x2_, z2_, "s", w=2, at=x2_ - 10)
    k.paint(104, 190, 152, 198, P1)
    for x in range(108, 150, 10):
        k.bench(x, 194, True)
    # ---- parking lot (attackers' west)
    k.paint(14, 172, 96, 224, "gray_concrete")
    for z in (178, 194, 210):
        for x in range(16, 95, 4):
            k.paint(x, z - 4, x, z + 4, "white_concrete")
        for x in range(17, 93, 4):
            if r.random() < 0.6:
                _car(k, x, z - 3 if r.random() < 0.5 else z + 1, False, r.choice(_CAR_COLS))
    k.box(88, 1, 216, 94, 3, 222, "white_terracotta", roof=k.b("smooth_stone_slab"))
    k.door(88, 216, 94, 222, "n", w=1); k.windows(88, 216, 94, 222, 2, 1, 2, "glass_pane")
    for (lx_, lz_) in ((30, 186), (60, 186), (30, 202), (60, 202)):
        k.lamp(lx_, lz_, 5, "polished_blackstone_wall", "sea_lantern")
    k.reserve(14, 172, 96, 224)
    # ---- sports field with running track and bleachers (attackers' east)
    fcx, fcz = 199, 196
    e = ((X - fcx) / 44.0) ** 2 + ((Z - fcz) / 22.0) ** 2
    ei = ((X - fcx) / 36.0) ** 2 + ((Z - fcz) / 15.0) ** 2
    _mfill(k, (e <= 1) & (ei > 1), 0, 0, "red_terracotta")
    for lane in (0.92, 0.84, 0.76):
        _mfill(k, (np.abs(np.sqrt(e) - np.sqrt(lane) * 1.0) < 0.012), 0, 0, "white_concrete")
    k.paint(fcx - 30, fcz - 12, fcx + 30, fcz + 12, "grass_block")
    k.paint(fcx, fcz - 12, fcx, fcz + 12, "white_concrete")
    k.paint(fcx - 30, fcz - 12, fcx + 30, fcz - 12, "white_concrete"); k.paint(fcx - 30, fcz + 12, fcx + 30, fcz + 12, "white_concrete")
    k.paint(fcx - 30, fcz - 12, fcx - 30, fcz + 12, "white_concrete"); k.paint(fcx + 30, fcz - 12, fcx + 30, fcz + 12, "white_concrete")
    for gx, side in ((fcx - 31, -1), (fcx + 31, 1)):                 # goals
        k.fill(gx, 1, fcz - 3, gx, 3, fcz - 3, "white_concrete"); k.fill(gx, 1, fcz + 3, gx, 3, fcz + 3, "white_concrete")
        k.fill(gx, 4, fcz - 3, gx, 4, fcz + 3, "white_concrete")
        k.fill(gx + side, 1, fcz - 3, gx + side, 3, fcz + 3, "iron_bars")
    k.disc(fcx, fcz, 4, 0, "white_concrete"); k.disc(fcx, fcz, 3, 0, "grass_block")
    _bleachers(k, fcx - 30, fcx + 30, fcz + 24, 5, "s")
    _bleachers(k, fcx - 20, fcx + 20, fcz - 24, 4, "n")
    k.fill(fcx - 3, 6, fcz + 30, fcx + 3, 9, fcz + 30, "black_concrete"); k.fill(fcx - 2, 7, fcz + 30, fcx + 2, 8, fcz + 30, "yellow_concrete")
    for (bx, bz) in ((fcx - 12, fcz - 10), (fcx + 12, fcz + 8), (fcx - 20, fcz + 6), (fcx + 18, fcz - 6)):    # training dummies / hurdles
        k.fill(bx, 1, bz, bx + 2, 1, bz, "white_concrete"); k.fill(bx, 2, bz, bx + 2, 2, bz, "oak_fence")
    k.reserve(fcx - 45, fcz - 23, fcx + 45, fcz + 23)
    # ---- trees, hedges and lamps everywhere on the lawns
    def ctree(x, z):
        k.tree(x, z, r.choice(["oak", "oak", "birch", "cherry"]))
    k.scatter(70, ctree, 6, 28, n - 7, n - 30, 1, 1, 3)
    def hedge(x, z):
        if r.random() < 0.5:
            k.fill(x, 1, z, x + 4, 1, z, "oak_leaves")
        else:
            k.fill(x, 1, z, x, 1, z + 4, "oak_leaves")
    k.scatter(40, hedge, 6, 28, n - 7, n - 30, 5, 5, 2)
    for x in range(10, n - 10, 16):
        for z in (19, 236, 86, 96, 158, 168):
            if k.empty(x, z, x, z) and k.free(x, z, x, z):
                k.lamp(x, z, 4, "polished_blackstone_wall")
    k.flowers(4, 28, n - 5, n - 30, 0.03)
    return {"site": {"a": A, "b": B}, "accent": "red_concrete"}


# ======================================================================= 6. HILLSIDE
def _climb(k, hm, x0, z0, dx, dz, pick, w=3, stair="stone_brick_stairs"):
    """Stairs up a terraced hill: walk from (x0, z0) toward (dx, dz); at the i-th rise (pick(i) true) put a flight of
    stairs: one on the lower terrace, the rest cut into the upper terrace's edge. w lines side by side."""
    face = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}[(dx, dz)]
    st = k.b(stair, facing=face)
    px, pz = (0, 1) if dx else (1, 0)
    for j in range(-(w // 2), w // 2 + 1):
        x, z = x0 + px * j, z0 + pz * j
        i = 0
        for _ in range(k.n):
            nx, nz = x + dx, z + dz
            if not (2 <= nx < k.n - 2 and 2 <= nz < k.n - 2):
                break
            lo, hi = int(hm[x, z]), int(hm[nx, nz])
            if hi < lo:
                break
            if hi > lo:
                if pick(i):
                    for s_ in range(hi - lo):
                        cx_, cz_ = x + dx * s_, z + dz * s_
                        y = lo + 1 + s_
                        k.set(cx_, y, cz_, st)
                        k.air(cx_, y + 1, cz_, cx_, max(y + 3, hi + 3), cz_)
                i += 1
            x, z = nx, nz


def _cottage(k, x1, z1, x2, z2, wall, roof, floors=1, garden=True):
    r = k.r
    k.house(x1, z1, x2, z2, floors, wall, "spruce_planks", floor_blk="spruce_planks", band=None, glass="glass_pane",
            doors=(r.choice("ns"), r.choice("ew")), pitched=roof, fh=4)
    k.fill(x1, 1, z1, x1, floors * 4, z1, "stripped_oak_log"); k.fill(x2, 1, z1, x2, floors * 4, z1, "stripped_oak_log")
    k.fill(x1, 1, z2, x1, floors * 4, z2, "stripped_oak_log"); k.fill(x2, 1, z2, x2, floors * 4, z2, "stripped_oak_log")
    if garden:
        gx1, gz1, gx2, gz2 = x1 - 4, z1 - 4, x2 + 4, z2 + 4
        if k.free(gx1, gz1, gx2, gz2, 0) or True:
            for (a1, b1, a2, b2) in ((gx1, gz1, gx2, gz1), (gx1, gz2, gx2, gz2), (gx1, gz1, gx1, gz2), (gx2, gz1, gx2, gz2)):
                for x in range(min(a1, a2), max(a1, a2) + 1):
                    for z in range(min(b1, b2), max(b1, b2) + 1):
                        if k.inside(x, z, 2) and not k.a[x, 1, z] and not k.occ[x, z]:
                            k.set(x, 1, z, "oak_fence")
            for (gx, gz) in (((x1 + x2) // 2, gz1), ((x1 + x2) // 2, gz2), (gx1, (z1 + z2) // 2), (gx2, (z1 + z2) // 2)):
                if k.inside(gx, gz, 2) and k.name(gx, 1, gz) == "oak_fence":
                    k.air(gx, 1, gz, gx + (1 if gz in (gz1, gz2) else 0), 1, gz + (0 if gz in (gz1, gz2) else 1))
            k.flowers(gx1 + 1, gz1 + 1, gx2 - 1, gz2 - 1, 0.25,
                      ("poppy", "dandelion", "cornflower", "oxeye_daisy", "allium", "azure_bluet", "red_tulip"))
        k.reserve(gx1, gz1, gx2, gz2)


@design("hillside")
def hillside(k):
    """Hillside village: a big terraced hill (seven 2-block terraces up to y 14, stone retaining walls) with switchback
    stairs on the north and south faces and straight stairways on the west and east; on the top a windmill and a chapel
    with a bell tower. Around the foot: cottages with fenced flower gardens, dry-stone walls, two orchards and a creek with
    stone bridges on both sides of the hill. Site A = west village green, B = east market square."""
    n, r = k.n, k.r
    X, Z = _grid(k)
    rnd = _rnd(k)
    k.ground("grass_block")
    _mfill(k, rnd < 0.025, 0, 0, "coarse_dirt"); _mfill(k, rnd > 0.985, 0, 0, "podzol")
    k.border(2, "mossy_cobblestone", top="mossy_cobblestone_wall")
    k.reserve(0, 0, n - 1, 26); k.reserve(0, 229, n - 1, n - 1)
    cx, cz = 128, 128
    d = np.hypot(X - cx, Z - cz)
    th = np.arctan2(Z - cz, X - cx)
    dn = d * (1 + 0.05 * np.sin(3 * th + 0.4) + 0.035 * np.sin(5 * th + 1.3))
    hm = np.zeros((n, n), dtype=int)
    for rad, lvl in ((62, 2), (51, 5), (40, 8), (29, 11), (19, 14)):
        hm[dn <= rad] = lvl
    # retaining walls (cobble / mossy) under grass terraces
    for y in range(1, 15):
        sl = k.a[:, y, :]
        body = hm > y
        sl[body & (rnd < 0.7)] = k._id("cobblestone")
        sl[body & (rnd >= 0.7)] = k._id("mossy_cobblestone")
        sl[hm == y] = k._id("grass_block")
    k.occ[hm > 0] = True
    # low stone parapets on the outer edge of every terrace (cover; the stairs cut through them)
    lower = np.zeros((n, n), dtype=bool)
    for (a_, b_) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sh = np.roll(np.roll(hm, a_, axis=0), b_, axis=1)
        lower |= sh < hm
    edge = lower & (hm > 0)
    rp = _rnd(k)
    for lv in np.unique(hm[edge]).tolist():
        m = edge & (hm == lv) & (rp < 0.85)
        sl = k.a[:, lv + 1, :]
        sl[m] = k._id("mossy_cobblestone_wall" if lv % 2 else "cobblestone_wall")
    # a dirt path ring along each terrace
    for rad in (57, 46, 35, 24):
        ring = (np.abs(dn - rad) < 1.0)
        for lv in (2, 5, 8, 11):
            m = ring & (hm == lv)
            sl = k.a[:, lv, :]
            sl[m] = k._id("dirt_path")
    # stairs: switchbacks on N and S (alternating sides), straight stairways W and E
    for (x0, z0, dx, dz) in ((128 - 9, 30, 0, 1), (128 + 9, 226, 0, -1)):
        _climb(k, hm, x0, z0, dx, dz, lambda i: i % 2 == 0)
    for (x0, z0, dx, dz) in ((128 + 9, 30, 0, 1), (128 - 9, 226, 0, -1)):
        _climb(k, hm, x0, z0, dx, dz, lambda i: i % 2 == 1)
    for (x0, z0, dx, dz) in ((30, 128 - 3, 1, 0), (226, 128 + 3, -1, 0)):
        _climb(k, hm, x0, z0, dx, dz, lambda i: True, w=3, stair="mossy_stone_brick_stairs")
    for (x0, z0, dx, dz) in ((30, 146, 1, 0), (226, 110, -1, 0), (110, 30, 0, 1), (146, 226, 0, -1)):
        _climb(k, hm, x0, z0, dx, dz, lambda i: i in (0, 1, 2), w=1, stair="cobblestone_stairs")
    # terrace life: flower boxes, hay, barrels, benches on the terraces
    for _ in range(140):
        x, z = r.randint(70, 186), r.randint(70, 186)
        lv = int(hm[x, z])
        if 2 <= lv <= 11 and k.a[x, lv + 1, z] == 0 and all(int(hm[x + a_, z + b_]) == lv for a_, b_ in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            c = r.random()
            if c < 0.3:
                if k.name(x, lv, z) == "grass_block":
                    k.set(x, lv + 1, z, r.choice(["poppy", "dandelion", "cornflower", "allium"]))
            elif c < 0.5:
                k.set(x, lv + 1, z, "hay_block")
            elif c < 0.65:
                k.set(x, lv + 1, z, "barrel")
            elif c < 0.75:
                k.set(x, lv + 1, z, "oak_leaves")
    # small terrace houses (built on their terrace level)
    def terrace_house(x1, z1, x2, z2, lv, wall):
        if not (hm[x1:x2 + 1, z1:z2 + 1] == lv).all():
            return
        k.fill(x1, lv + 1, z1, x2, lv + 4, z2, wall)
        k.air(x1 + 1, lv + 1, z1 + 1, x2 - 1, lv + 3, z2 - 1)
        k.fill(x1, lv + 5, z1, x2, lv + 5, z2, "spruce_planks")
        k.fill(x1 - 1, lv + 5, z1 - 1, x2 + 1, lv + 5, z1 - 1, k.b("spruce_stairs", facing="south"))
        k.fill(x1 - 1, lv + 5, z2 + 1, x2 + 1, lv + 5, z2 + 1, k.b("spruce_stairs", facing="north"))
        k.air((x1 + x2) // 2, lv + 1, z1, (x1 + x2) // 2, lv + 2, z1); k.air((x1 + x2) // 2, lv + 1, z2, (x1 + x2) // 2, lv + 2, z2)
        k.air(x1, lv + 1, (z1 + z2) // 2, x1, lv + 2, (z1 + z2) // 2); k.air(x2, lv + 1, (z1 + z2) // 2, x2, lv + 2, (z1 + z2) // 2)
        k.set(x1 + 2, lv + 2, z1, "glass_pane"); k.set(x2 - 2, lv + 2, z2, "glass_pane")
    for _ in range(300):
        x, z = r.randint(72, 180), r.randint(72, 180)
        lv = int(hm[x, z])
        if lv in (2, 5, 8) and abs(x - 128) > 12 and abs(z - 128) > 12:
            if not k.a[x:x + 7, lv + 1:lv + 5, z:z + 6].any() and k.a[x - 1:x + 8, lv + 1, z - 1:z + 7].sum() == 0:
                terrace_house(x, z, x + 6, z + 5, lv, r.choice(["white_terracotta", "oak_planks", "cobblestone"]))
    # ---- the hill top (level 14): windmill + chapel + a little square
    T = 15
    k.disc(cx, cz, 8, 14, "cobblestone"); k.disc(cx, cz, 6, 14, "stone_bricks")
    # well
    k.ring(cx, cz, 1.5, 2.6, T, T + 1, "cobblestone_wall")
    k.disc(cx, cz, 1, T, "cobblestone"); k.disc(cx, cz, 2, T + 3, "spruce_planks")
    for (wx, wz) in ((cx - 2, cz - 2), (cx + 2, cz - 2), (cx - 2, cz + 2), (cx + 2, cz + 2)):
        k.fill(wx, T, wz, wx, T + 2, wz, "oak_fence")
    # windmill (west of the top)
    wx, wz = cx - 11, cz - 2
    for y in range(T, T + 11):
        rr = 4 if y < T + 4 else 3
        k.disc(wx, wz, rr, y, "white_terracotta" if y % 4 else "stripped_oak_log")
    k.air(wx - 2, T, wz - 2, wx + 2, T + 9, wz + 2)
    k.air(wx + 3, T, wz - 1, wx + 4, T + 2, wz)                                     # door (east)
    k.ladder(wx - 2, wz, T, T + 10, "e")
    for i in range(4):
        k.disc(wx, wz, 3 - i, T + 11 + i, "spruce_planks")
    hx, hy, hz = wx, T + 8, wz - 5                                                  # sails on the north face
    k.fill(hx, hy, hz + 1, hx, hy, hz + 1, "oak_log")
    for (sx, sy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for t in range(1, 8):
            px_, py_ = hx + sx * t, hy + sy * t
            if py_ <= 30:
                k.set(px_, py_, hz, "oak_fence" if t < 2 else "white_wool")
                if t >= 2:
                    ox, oy = (0, 1) if sx else (1, 0)
                    if py_ + oy <= 30:
                        k.set(px_ + ox, py_ + oy, hz, "white_wool")
    k.set(hx, hy, hz, "oak_log")
    # chapel (east of the top), bell tower at its west end
    c1x, c1z, c2x, c2z = cx + 5, cz - 5, cx + 17, cz + 4
    k.fill(c1x, T, c1z, c2x, T + 5, c2z, "stone_bricks")
    k.air(c1x + 1, T, c1z + 1, c2x - 1, T + 4, c2z - 1)
    k.roof_pitched(c1x, c1z, c2x, c2z, T + 6, "deepslate_tile_stairs", "stone_bricks")
    for x in range(c1x + 2, c2x - 1, 3):
        k.fill(x, T + 2, c1z, x, T + 3, c1z, "light_blue_stained_glass"); k.fill(x, T + 2, c2z, x, T + 3, c2z, "light_blue_stained_glass")
    k.air(c2x, T, cz - 1, c2x, T + 2, cz)
    k.air(c1x, T, cz - 1, c1x, T + 2, cz)
    k.fill(c1x - 4, T, cz - 2, c1x - 1, T + 12, cz + 1, "stone_bricks")      # bell tower (solid, belfry top)
    k.air(c1x - 3, T + 9, cz - 2, c1x - 2, T + 11, cz + 1); k.air(c1x - 4, T + 9, cz - 1, c1x - 1, T + 11, cz)
    k.set(c1x - 3, T + 11, cz - 1, k.b("bell", attachment="ceiling", facing="north", powered="false"))
    k.fill(c1x - 4, T + 12, cz - 2, c1x - 1, T + 12, cz + 1, "deepslate_tiles")
    k.fill(c1x - 3, T + 13, cz - 1, c1x - 2, T + 14, cz, "deepslate_tiles"); k.fill(c1x - 3, T + 15, cz - 1, c1x - 3, T + 15, cz - 1, "gold_block")
    for x in range(c1x + 2, c2x - 1, 3):
        k.fill(x, T, cz - 3, x + 1, T, cz - 3, k.b("spruce_stairs", facing="east")); k.fill(x, T, cz + 2, x + 1, T, cz + 2, k.b("spruce_stairs", facing="east"))

    # ---- the creek (west and east of the hill) with bridges
    for side in (-1, 1):
        xs = np.arange(6, 72) if side < 0 else np.arange(184, n - 6)
        for x in xs.tolist():
            zc = 128 + 7 * math.sin(x / 10.0 + (0 if side < 0 else 2)) + 1.5 * math.sin(x / 4.3)
            if hm[x, int(zc)] > 0:
                continue
            for z in range(int(zc) - 2, int(zc) + 2):
                if hm[x, z] == 0:
                    k.set(x, 0, z, "water")
            for z in (int(zc) - 3, int(zc) + 2):
                if hm[x, z] == 0 and k.name(x, 0, z) != "water":
                    k.set(x, 0, z, "gravel" if r.random() < 0.5 else "mud")
        k.reserve(int(xs.min()), 116, int(xs.max()), 140)
    for bx in (22, 48, 208, 234):
        zc = 128 + 7 * math.sin(bx / 10.0 + (0 if bx < 128 else 2)) + 1.5 * math.sin(bx / 4.3)
        z1_, z2_ = int(zc) - 5, int(zc) + 4
        k.fill(bx - 1, 1, z1_, bx + 1, 1, z2_, k.b("stone_brick_slab"))
        k.fill(bx - 1, 1, z1_ + 2, bx + 1, 1, z2_ - 2, "stone_bricks")
        k.fill(bx - 1, 2, z1_ + 2, bx + 1, 2, z2_ - 2, k.b("stone_brick_slab"))
        k.fill(bx - 2, 2, z1_ + 1, bx - 2, 3, z2_ - 1, "stone_brick_wall"); k.fill(bx + 2, 2, z1_ + 1, bx + 2, 3, z2_ - 1, "stone_brick_wall")
        k.reserve(bx - 2, z1_, bx + 2, z2_)

    # ---- village around the hill: cottages + gardens, village green (A) and market square (B)
    A, B = (46, 78), (210, 78)
    k.disc(A[0], A[1], 9, 0, "dirt_path"); k.disc(A[0], A[1], 7, 0, "grass_block")
    k.reserve(A[0] - 9, A[1] - 9, A[0] + 9, A[1] + 9)
    k.paint(B[0] - 9, B[1] - 9, B[0] + 9, B[1] + 9, "cobblestone"); k.paint(B[0] - 7, B[1] - 7, B[0] + 7, B[1] + 7, "stone_bricks")
    k.reserve(B[0] - 9, B[1] - 9, B[0] + 9, B[1] + 9)
    for (mx, mz, col) in ((B[0] - 12, B[1] - 4, "red_wool"), (B[0] + 11, B[1] - 4, "yellow_wool"), (B[0] - 4, B[1] + 11, "blue_wool")):
        k.fill(mx, 1, mz, mx, 2, mz, "oak_fence"); k.fill(mx + 2, 1, mz, mx + 2, 2, mz, "oak_fence")
        k.fill(mx, 1, mz + 3, mx, 2, mz + 3, "oak_fence"); k.fill(mx + 2, 1, mz + 3, mx + 2, 2, mz + 3, "oak_fence")
        k.fill(mx, 3, mz, mx + 2, 3, mz + 3, col)
        k.fill(mx, 1, mz + 1, mx + 2, 1, mz + 2, "barrel")
        k.reserve(mx, mz, mx + 2, mz + 3)
    k.tree(A[0] - 12, A[1] + 2, "oak", 7); k.reserve(A[0] - 14, A[1], A[0] - 10, A[1] + 4)
    # lanes
    for (x1_, z1_, x2_, z2_) in ((46, 26, 46, 64), (210, 26, 210, 64), (46, 229, 46, 190), (210, 229, 210, 190),
                                 (56, 78, 90, 100), (200, 78, 166, 100), (60, 190, 90, 160), (196, 190, 166, 160),
                                 (119, 26, 119, 66), (137, 229, 137, 190)):
        k.line(x1_, z1_, x2_, z2_, 3, 0, "dirt_path")
    lots = [(10, 32, 22, 42), (28, 34, 38, 44), (62, 30, 74, 40), (82, 34, 92, 44), (164, 32, 176, 42), (184, 30, 194, 40),
            (222, 32, 234, 42), (240, 50, 250, 60), (8, 54, 18, 64), (66, 52, 78, 62), (230, 92, 242, 102), (12, 94, 22, 104),
            (10, 152, 22, 162), (232, 152, 244, 162), (14, 192, 26, 202), (34, 208, 46, 218), (64, 204, 76, 214),
            (84, 190, 96, 200), (160, 204, 172, 214), (182, 190, 192, 200), (220, 206, 232, 216), (240, 186, 250, 196),
            (150, 34, 158, 44), (100, 208, 110, 218)]
    walls = ["white_terracotta", "oak_planks", "cobblestone", "spruce_planks", "bricks", "stripped_birch_log"]
    roofs = ["spruce_stairs", "dark_oak_stairs", "brick_stairs", "deepslate_tile_stairs"]
    for (x1_, z1_, x2_, z2_) in lots:
        if k.free(x1_, z1_, x2_, z2_, 0) and k.empty(x1_, z1_, x2_, z2_):
            _cottage(k, x1_, z1_, x2_, z2_, r.choice(walls), r.choice(roofs), floors=r.choice((1, 1, 2)))
    # orchards (defenders' north-east of the hill, attackers' south-west)
    for (ox1, oz1, ox2, oz2) in ((176, 46, 226, 66), (30, 192, 80, 214)):
        for x in range(ox1, ox2 + 1, 6):
            for z in range(oz1, oz2 + 1, 6):
                if k.empty(x - 2, z - 2, x + 2, z + 2) and k.free(x, z, x, z):
                    k.tree(x, z, r.choice(["oak", "azalea", "oak"]), 4)
                    k.reserve(x - 1, z - 1, x + 1, z + 1)
    # dry-stone walls along the fields (low cover) and hay carts
    def stone_wall(x, z):
        if r.random() < 0.5:
            k.fill(x, 1, z, x + r.randint(5, 9), 1, z, "cobblestone_wall")
        else:
            k.fill(x, 1, z, x, 1, z + r.randint(5, 9), "mossy_cobblestone_wall")
    k.scatter(26, stone_wall, 6, 30, n - 16, 100, 10, 10, 2)
    k.scatter(26, stone_wall, 6, 156, n - 16, n - 30, 10, 10, 2)
    def hay(x, z):
        k.fill(x, 1, z, x + 1, 1, z + 1, "hay_block")
        if r.random() < 0.5:
            k.set(x, 2, z, "hay_block")
    k.scatter(16, hay, 6, 30, n - 8, n - 30, 2, 2, 2)
    def ftree(x, z):
        k.tree(x, z, r.choice(["oak", "birch", "spruce"]))
    k.scatter(70, ftree, 6, 30, n - 7, n - 30, 1, 1, 3)
    k.scatter(40, lambda x, z: k.bush(x + 1, z + 1, r.choice(["oak_leaves", "azalea_leaves", "birch_leaves"]), 1),
              6, 30, n - 8, n - 30, 3, 3, 2)
    k.flowers(4, 4, n - 5, n - 5, 0.02)
    # spawn meadows: a few hay bales and a stone wall stub
    for zz in (14, 241):
        for x in range(36, 222, 37):
            k.fill(x, 1, zz, x + 1, 1, zz + 1, "hay_block")
    return {"site": {"a": A, "b": B}, "accent": "white_concrete"}


# ======================================================================= 7. AIRBASE
def _quonset(k, x1, z1, x2, z2, shell="gray_concrete", rib="light_gray_concrete", floor="smooth_stone", door_w=24, door_h=12,
             door_side="s"):
    """Arched (half-cylinder) hangar along z; the end at door_side is open in the middle."""
    cx = (x1 + x2) / 2.0
    R = (x2 - x1) / 2.0
    k.paint(x1, z1, x2, z2, floor)
    S, RB = k._id(shell), k._id(rib)
    za, zb = (z1, z2)
    for x in range(x1, x2 + 1):
        for y in range(1, int(R) + 2):
            dd = math.hypot(x - cx, y - 0.5)
            if R - 1.1 <= dd <= R + 0.2 and y < k.h - 1:
                k.a[x, y, za:zb + 1] = S
                k.a[x, y, za:zb + 1:6] = RB
            if dd <= R + 0.2 and y < k.h - 1:
                k.a[x, y, z1 if door_side == "s" else z2] = S          # closed back wall
                k.a[x, y, z2 if door_side == "s" else z1] = S          # front wall (opened below)
    zf = z2 if door_side == "s" else z1
    k.air(int(cx - door_w / 2), 1, zf, int(cx + door_w / 2), door_h, zf)
    k.fill(int(cx - door_w / 2) - 1, door_h + 1, zf, int(cx + door_w / 2) + 1, door_h + 1, zf, "yellow_concrete")
    k.reserve(x1, z1, x2, z2, 1)


def _spiral(k, x1, z1, y0, steps, stair, core):
    """Spiral stair around the inside of a 6 x 6 shaft (x1..x1+5, z1..z1+5) with a 4 x 4 core."""
    k.fill(x1 + 1, y0, z1 + 1, x1 + 4, y0 + steps, z1 + 4, core)
    ring = [(x1 + i, z1) for i in range(5)] + [(x1 + 5, z1 + i) for i in range(5)] + \
           [(x1 + 5 - i, z1 + 5) for i in range(5)] + [(x1, z1 + 5 - i) for i in range(5)]
    dirs = ["east"] * 5 + ["south"] * 5 + ["west"] * 5 + ["north"] * 5
    cells = []
    for i in range(steps):
        x, z = ring[i % 20]
        y = y0 + i
        k.set(x, y, z, k.b(stair, facing=dirs[i % 20]))
        k.air(x, y + 1, z, x, y + 3, z)
        cells.append((x, y, z))
    return cells


@design("airbase")
def airbase(k):
    """Air base: a long runway (along x) with threshold stripes, centre line and edge lights between two taxiways;
    arched hangars with jets inside (sites A and B are the two defenders' hangars), an operations block with a radar
    dome and a fuel farm on the north apron; on the attackers' side a control tower with a spiral stair up to the glass
    cab, another hangar and the barracks. Parked jets, fuel trucks, blast walls and a perimeter fence."""
    n, r = k.n, k.r
    rnd = _rnd(k)
    k.ground("grass_block")
    _mfill(k, rnd < 0.05, 0, 0, "coarse_dirt")
    # perimeter fence: concrete base + iron bars, posts, corner guard towers
    k.border(1, "smooth_stone")
    for (x1_, z1_, x2_, z2_) in ((0, 0, n - 1, 0), (0, n - 1, n - 1, n - 1), (0, 0, 0, n - 1), (n - 1, 0, n - 1, n - 1)):
        k.fill(x1_, 2, z1_, x2_, 3, z2_, "iron_bars")
    for i in range(0, n, 10):
        for (x_, z_) in ((i, 0), (i, n - 1), (0, i), (n - 1, i)):
            k.fill(x_, 1, z_, x_, 4, z_, "gray_concrete")
    k.reserve(0, 0, n - 1, 26); k.reserve(0, 229, n - 1, n - 1)
    # ---- aprons, taxiways, runway
    k.paint(8, 28, n - 9, 98, "light_gray_concrete")              # north apron
    k.paint(8, 157, n - 9, 227, "light_gray_concrete")            # south apron
    k.paint(4, 6, n - 5, 22, "light_gray_concrete"); k.paint(4, 233, n - 5, 249, "light_gray_concrete")
    for x in range(10, n - 10, 12):
        k.paint(x, 6, x, 22, "gray_concrete"); k.paint(x, 233, x, 249, "gray_concrete")
        if x % 24 == 10:
            k.paint(x, 28, x, 98, "gray_concrete")
    for (za, zb) in ((101, 107), (148, 154)):
        k.paint(16, za, n - 17, zb, "gray_concrete")
        for x in range(16, n - 17, 4):
            k.paint(x, (za + zb) // 2, x + 1, (za + zb) // 2, "yellow_concrete")
    for xc in (40, 128, 216):                                       # connectors (apron - taxiway - runway)
        k.paint(xc - 4, 98, xc + 4, 118, "gray_concrete"); k.paint(xc - 4, 137, xc + 4, 157, "gray_concrete")
        k.paint(xc, 98, xc, 118, "yellow_concrete"); k.paint(xc, 137, xc, 157, "yellow_concrete")
    RZ1, RZ2, RX1, RX2 = 118, 137, 10, n - 11
    k.paint(RX1, RZ1, RX2, RZ2, "black_concrete")
    k.paint(RX1, RZ1, RX2, RZ1, "white_concrete"); k.paint(RX1, RZ2, RX2, RZ2, "white_concrete")
    for x in range(RX1 + 14, RX2 - 14, 10):
        k.paint(x, 127, x + 5, 128, "white_concrete")
    for x0, sgn in ((RX1 + 2, 1), (RX2 - 2, -1)):                   # threshold piano keys + touchdown marks
        for z in range(RZ1 + 2, RZ2 - 1, 2):
            k.paint(min(x0, x0 + sgn * 8), z, max(x0, x0 + sgn * 8), z, "white_concrete")
        for z in (RZ1 + 4, RZ2 - 5):
            k.paint(min(x0 + sgn * 18, x0 + sgn * 26), z, max(x0 + sgn * 18, x0 + sgn * 26), z + 1, "white_concrete")
    for x in range(RX1, RX2 + 1, 10):                                # edge lights (flush)
        k.set(x, 0, RZ1 - 1, "sea_lantern"); k.set(x, 0, RZ2 + 1, "sea_lantern")
    for z in range(RZ1, RZ2 + 1, 3):
        k.set(RX1 - 1, 0, z, "redstone_lamp"); k.set(RX2 + 1, 0, z, "redstone_lamp")
    # ILS antenna arrays at both ends, windsocks
    for xa in (4, n - 5):
        for z in range(120, 137, 2):
            k.fill(xa, 1, z, xa, 2, z, "iron_bars")
    for (wx, wz) in ((30, 112), (226, 143)):
        k.fill(wx, 1, wz, wx, 5, wz, "iron_bars"); k.fill(wx + 1, 5, wz, wx + 3, 5, wz, "orange_wool"); k.set(wx + 2, 5, wz, "white_wool")
        k.reserve(wx, wz, wx + 3, wz)
    k.reserve(RX1 - 1, RZ1 - 1, RX2 + 1, RZ2 + 1)

    # ---- defenders' hangars (sites A, B) with jets inside and a catwalk
    A, B = (44, 70), (212, 70)
    for (hx1, hx2, site) in ((26, 62, A), (194, 230, B)):
        _quonset(k, hx1, 32, hx2, 80, door_side="s")
        cxh = (hx1 + hx2) // 2
        _jet(k, cxh, 40, "s", "light_gray_concrete")
        k.fill(hx1 + 3, 1, 36, hx1 + 5, 2, 38, "red_concrete"); k.fill(hx2 - 5, 1, 36, hx2 - 3, 1, 38, "yellow_concrete")
        for zz in (56, 62):                                          # tool carts / crates
            k.fill(hx1 + 3, 1, zz, hx1 + 4, 2, zz + 1, "barrel"); k.fill(hx2 - 4, 1, zz + 2, hx2 - 3, 1, zz + 3, "iron_block")
        k.fill(hx1 + 2, 6, 34, hx1 + 3, 6, 78, "iron_block"); k.fill(hx2 - 3, 6, 34, hx2 - 2, 6, 78, "iron_block")   # catwalks
        k.fill(hx1 + 4, 7, 34, hx1 + 4, 7, 78, "iron_bars"); k.fill(hx2 - 4, 7, 34, hx2 - 4, 7, 78, "iron_bars")
        k.fill(hx1 + 2, 1, 79, hx1 + 2, 5, 79, "iron_block"); k.ladder(hx1 + 2, 78, 1, 6, "n")
        k.fill(hx2 - 2, 1, 79, hx2 - 2, 5, 79, "iron_block"); k.ladder(hx2 - 2, 78, 1, 6, "n")
        k.air(hx1 + 2, 7, 76, hx1 + 3, 9, 78); k.air(hx2 - 3, 7, 76, hx2 - 2, 9, 78)
    # operations block + radar dome (defenders' middle), fuel farm
    k.house(100, 36, 156, 56, 2, "light_gray_terracotta", "smooth_stone", floor_blk="smooth_stone", band="gray_concrete",
            glass="glass", doors=("n", "s", "e", "w"), fh=5)
    k.door(100, 36, 156, 56, "s", w=3, at=110); k.door(100, 36, 156, 56, "s", w=3, at=144)
    k.ladder(155, 54, 1, 11, "w")
    k.disc(128, 46, 5, 11, "light_gray_concrete", 12)
    _dome(k, 128, 46, 5, "white_concrete", None, door="n", y=13)
    for (tx_, tz_) in ((80, 42), (80, 60), (176, 42), (176, 60)):
        k.disc(tx_, tz_, 4, 1, "white_concrete", 5); k.disc(tx_, tz_, 3, 6, "light_gray_concrete")
        k.ring(tx_, tz_, 4.5, 5.6, 1, 1, "stone_brick_wall")
        k.reserve(tx_ - 5, tz_ - 5, tx_ + 5, tz_ + 5)
    k.reserve(A[0] - 8, A[1] - 8, A[0] + 8, A[1] + 8); k.reserve(B[0] - 8, B[1] - 8, B[0] + 8, B[1] + 8)

    # ---- attackers' side: control tower (spiral stair to the cab), hangar, barracks
    k.house(110, 186, 146, 202, 2, "white_concrete", "light_gray_concrete", floor_blk="smooth_stone", band="blue_terracotta",
            glass="glass", doors=("n", "s", "e", "w"), fh=5)
    SX, SZ = 125, 172
    k.fill(SX - 1, 1, SZ - 1, SX + 6, 19, SZ + 6, "white_concrete")
    k.air(SX, 1, SZ, SX + 5, 19, SZ + 5)
    for y in range(3, 19, 4):
        k.fill(SX - 1, y, SZ + 2, SX - 1, y + 1, SZ + 3, "glass"); k.fill(SX + 6, y, SZ + 2, SX + 6, y + 1, SZ + 3, "glass")
    k.air(SX + 2, 1, SZ - 1, SX + 3, 3, SZ - 1)                       # door (north)
    k.air(SX + 2, 1, SZ + 6, SX + 3, 3, SZ + 6)                       # door (south, into the base building's yard)
    k.fill(SX - 4, 19, SZ - 4, SX + 9, 19, SZ + 9, "light_gray_concrete")
    cells = _spiral(k, SX, SZ, 1, 19, "quartz_stairs", "white_concrete")
    for (x_, y_, z_) in cells[-4:]:
        if y_ < 19:
            k.air(x_, 19, z_, x_, 19, z_)
    k.fill(SX - 4, 20, SZ - 4, SX + 9, 23, SZ - 4, "glass_pane"); k.fill(SX - 4, 20, SZ + 9, SX + 9, 23, SZ + 9, "glass_pane")
    k.fill(SX - 4, 20, SZ - 4, SX - 4, 23, SZ + 9, "glass_pane"); k.fill(SX + 9, 20, SZ - 4, SX + 9, 23, SZ + 9, "glass_pane")
    for x_ in range(SX - 3, SX + 9, 3):
        k.fill(x_, 21, SZ - 4, x_, 22, SZ - 4, 0); k.fill(x_, 21, SZ + 9, x_, 22, SZ + 9, 0)
    k.fill(SX - 5, 24, SZ - 5, SX + 10, 24, SZ + 10, "gray_concrete")
    k.fill(SX + 2, 25, SZ + 2, SX + 2, 28, SZ + 2, "iron_bars"); k.set(SX + 2, 29, SZ + 2, "redstone_lamp")
    for (x_, y_, z_) in cells:
        if y_ >= 17:
            k.air(x_, y_ + 1, z_, x_, min(y_ + 3, 23), z_)
    k.reserve(SX - 5, SZ - 5, SX + 10, SZ + 10)
    _quonset(k, 26, 176, 62, 222, shell="gray_concrete", door_side="n")
    _jet(k, 44, 214, "n", "gray_concrete")
    k.fill(30, 1, 210, 31, 2, 211, "barrel"); k.fill(57, 1, 186, 58, 1, 188, "iron_block")
    for (bz1, bz2) in ((172, 182), (190, 200), (208, 218)):
        k.house(184, bz1, 236, bz2, 1, "green_terracotta", "spruce_planks", floor_blk="spruce_planks", glass="glass_pane",
                doors=("n", "s", "e", "w"), pitched="dark_oak_stairs", fh=4)
        k.door(184, bz1, 236, bz2, "n", w=2, at=196); k.door(184, bz1, 236, bz2, "s", w=2, at=222)
    # sandbag ring + flag pole between the barracks and the tower
    k.ring(166, 196, 4, 5, 1, 2, "mud_bricks", gaps=2); k.fill(166, 1, 196, 166, 8, 196, "iron_bars")
    k.fill(167, 7, 196, 169, 8, 196, "blue_wool"); k.reserve(161, 191, 171, 201)
    for (tx_, tz_) in ((80, 212), (176, 160 + 50)):
        k.disc(tx_, tz_, 4, 1, "white_concrete", 5); k.disc(tx_, tz_, 3, 6, "light_gray_concrete")
        k.reserve(tx_ - 5, tz_ - 5, tx_ + 5, tz_ + 5)

    # ---- parked jets, fuel trucks, tugs on aprons, taxiways and the runway
    for (jx, jz, f) in ((96, 82, "s"), (160, 82, "s"), (96, 172, "n"), (164, 172, "n"), (84, 130, "e"), (190, 151, "w")):
        if f in ("e", "w"):
            _jet(k, jx, jz, f, "light_gray_concrete")
        else:
            _jet(k, jx, jz, f, "gray_concrete")
        k.reserve(jx - 13, jz - 13, jx + 13, jz + 13)
    for (tx_, tz_) in ((70, 88), (180, 86), (70, 162), (150, 216), (112, 160)):
        k.truck(tx_, tz_, True, "red_concrete", "white_concrete")
        k.fill(tx_ + 2, 4, tz_ + 1, tx_ + 6, 4, tz_ + 1, k.b("smooth_stone_slab"))
        k.reserve(tx_, tz_, tx_ + 6, tz_ + 2)
    def carts(x, z):                                  # tug + baggage carts
        k.fill(x, 1, z, x + 1, 2, z + 1, "yellow_concrete")
        for i in range(3):
            k.fill(x + 3 + i * 3, 1, z, x + 4 + i * 3, 1, z + 1, "gray_concrete")
            k.fill(x + 3 + i * 3, 2, z, x + 4 + i * 3, 2, z + 1, r.choice(["blue_wool", "brown_wool", "barrel"]))
    for (cx_, cz_) in ((150, 122), (60, 132), (200, 104), (110, 150)):
        carts(cx_, cz_)
    # blast walls (T-walls) along the aprons, with gaps
    def twall(x, z, along_x=True, ln=9):
        for i in range(0, ln, 4):
            if along_x:
                k.fill(x + i, 1, z, x + i + 2, 4, z, "light_gray_concrete"); k.fill(x + i, 1, z - 1, x + i + 2, 1, z + 1, "light_gray_concrete")
            else:
                k.fill(x, 1, z + i, x, 4, z + i + 2, "light_gray_concrete"); k.fill(x - 1, 1, z + i, x + 1, 1, z + i + 2, "light_gray_concrete")
    for (wx, wz, ax, ln) in ((14, 92, True, 11), (232, 92, True, 11), (100, 90, True, 11), (146, 90, True, 11),
                             (14, 163, True, 11), (232, 163, True, 11), (100, 164, True, 11), (146, 164, True, 11),
                             (70, 30, False, 11), (186, 30, False, 11), (70, 214, False, 11), (170, 170, False, 11),
                             (86, 66, False, 7), (170, 66, False, 7)):
        if k.free(wx - 1, wz - 1, wx + (ln if ax else 1), wz + (1 if ax else ln)):
            twall(wx, wz, ax, ln)
            k.reserve(wx - 1, wz - 1, wx + (ln if ax else 1), wz + (1 if ax else ln))
    # revetments: U-shaped blast-wall bays with a jet in each (open toward the runway)
    def revet(x1, z1, open_side):
        x2, z2 = x1 + 16, z1 + 16
        if not k.free(x1, z1, x2, z2) or not k.empty(x1, z1, x2, z2):
            return
        k.fill(x1, 1, z1, x1 + 1, 4, z2, "mud_bricks"); k.fill(x2 - 1, 1, z1, x2, 4, z2, "mud_bricks")
        zb = z1 if open_side == "s" else z2
        k.fill(x1, 1, zb, x2, 4, zb + (1 if open_side == "s" else -1), "mud_bricks")
        k.fill(x1, 5, z1, x1 + 1, 5, z2, "packed_mud"); k.fill(x2 - 1, 5, z1, x2, 5, z2, "packed_mud")
        _jet(k, x1 + 8, z1 + 2 if open_side == "s" else z2 - 2, "s" if open_side == "s" else "n", "gray_concrete")
        k.reserve(x1, z1, x2, z2)
    for (x1_, z1_, o) in ((66, 68, "s"), (174, 66, "s"), (66, 186, "n")):
        revet(x1_, z1_, o)
    # apron flood-light masts
    for (fx, fz) in ((90, 30), (166, 30), (94, 226), (160, 226), (64, 140 - 30), (192, 145)):
        if k.empty(fx - 1, fz - 1, fx + 1, fz + 1):
            k.fill(fx, 1, fz, fx, 11, fz, "iron_bars"); k.fill(fx - 1, 1, fz - 1, fx + 1, 1, fz + 1, "light_gray_concrete")
            k.fill(fx - 1, 12, fz, fx + 1, 12, fz, "iron_block")
            k.fill(fx - 1, 11, fz, fx - 1, 11, fz, "glowstone"); k.fill(fx + 1, 11, fz, fx + 1, 11, fz, "glowstone")
            k.reserve(fx - 1, fz - 1, fx + 1, fz + 1)
    k.cover_field(26, 10, 30, n - 12, 96, "barrel", "light_gray_concrete")
    k.cover_field(26, 10, 158, n - 12, 226, "barrel", "light_gray_concrete")
    # grass verges: a few hedges and sandbag nests between the taxiways and the runway
    def nest(x, z):
        k.ring(x + 2, z + 2, 1.5, 2.6, 1, 1, "mud_bricks", gaps=1)
    k.scatter(6, nest, 14, 109, n - 18, 113, 5, 4, 3)
    k.scatter(6, nest, 14, 140, n - 18, 145, 5, 4, 3)
    # spawn yards: hangar doors are behind them, a few crates
    for zz in (14, 241):
        for x in range(34, 222, 30):
            k.fill(x, 1, zz, x + 1, 1, zz + 1, "barrel")
    return {"site": {"a": A, "b": B}, "accent": "orange_concrete"}


# ======================================================================= 8. ANCIENT CITY
_DS = ["deepslate_bricks", "cracked_deepslate_bricks", "deepslate_tiles", "cracked_deepslate_tiles", "polished_deepslate"]


def _ruin(k, x1, z1, x2, z2, hmin=2, hmax=6, roof=True):
    """Ruined deepslate house: walls of random height per column, doorways, a broken roof, candles and wool inside."""
    r = k.r
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                h = r.randint(hmin, hmax)
                if (x in (x1, x2)) and (z in (z1, z2)):
                    h = hmax
                k.fill(x, 1, z, x, h, z, r.choice(_DS))
    for side in "nsew":
        if r.random() < 0.8:
            k.door(x1, z1, x2, z2, side, w=2, h=3)
    if roof and hmax >= 5:
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if r.random() < 0.45:
                    k.set(x, hmax + 1, z, k.b("deepslate_tile_slab"))
    k.paint(x1 + 1, z1 + 1, x2 - 1, z2 - 1, "polished_deepslate")
    for _ in range(2):
        x, z = r.randint(x1 + 1, x2 - 1), r.randint(z1 + 1, z2 - 1)
        if not k.a[x, 1, z]:
            k.set(x, 1, z, k.b("candle", candles=str(r.randint(1, 4)), lit="true", waterlogged="false"))
    if r.random() < 0.5:
        x, z = r.randint(x1 + 1, x2 - 2), r.randint(z1 + 1, z2 - 2)
        k.fill(x, 1, z, x + 1, 1, z + 1, "gray_wool")
    if hmax >= 5 and r.random() < 0.6:                      # a dark oak beam across the top
        zz = (z1 + z2) // 2
        k.fill(x1, hmax, zz, x2, hmax, zz, k.b("dark_oak_log", axis="x"))
    for x in range(x1, x2 + 1):                             # sculk creeping over the wall tops
        for z in (z1, z2):
            col = k.a[x, 1:, z]
            if col.any() and r.random() < 0.3:
                top = int(np.nonzero(col)[0].max()) + 1
                k.set(x, top, z, "sculk")
    k.reserve(x1, z1, x2, z2, 1)


@design("ancient")
def ancient(k):
    """Ancient city in the deep dark: a deepslate metropolis split by two bottomless chasms (west and east, crossed by
    four bridges); between them the giant reinforced-deepslate gate on a stepped plinth, walk-through at its base.
    Colonnaded avenues with soul lanterns, ruined houses, sculk spreading over the paving, candle shrines.
    Site A = west plaza with an arch, B = east plaza with a sculk altar."""
    n, r = k.n, k.r
    X, Z = _grid(k)
    rnd = _rnd(k)
    k.ground("deepslate_tiles")
    _mfill(k, rnd < 0.25, 0, 0, "cobbled_deepslate")
    _mfill(k, (rnd >= 0.25) & (rnd < 0.33), 0, 0, "cracked_deepslate_tiles")
    _mfill(k, (rnd >= 0.33) & (rnd < 0.4), 0, 0, "polished_deepslate")
    # sculk spreading in blobs
    sc = np.zeros((n, n))
    for _ in range(40):
        bx, bz, br = r.randint(5, n - 6), r.randint(5, n - 6), r.uniform(4, 11)
        sc = np.maximum(sc, 1 - np.hypot(X - bx, Z - bz) / br)
    rs = _rnd(k)
    _mfill(k, (sc > 0.15) & (rs < sc * 1.4), 0, 0, "sculk")
    k.border(5, "deepslate_bricks", top="deepslate_brick_wall")
    k.reserve(0, 0, n - 1, 26); k.reserve(0, 229, n - 1, n - 1)
    # avenues (paved) : a ring road and the three north-south ways
    for xc in (54, 128, 202):
        k.paint(xc - 3, 4, xc + 3, n - 5, "polished_deepslate")
    k.paint(4, 62, n - 5, 66, "polished_deepslate"); k.paint(4, 190, n - 5, 194, "polished_deepslate")

    # ---- the two chasms (void), with sculk lips
    chasm = np.zeros((n, n), dtype=bool)
    for (xa, xb, ph) in ((12, 102, 0.0), (154, 244, 2.0)):
        xs = np.arange(n)
        zc = 128 + 5 * np.sin(xs / 11.0 + ph) + 2 * np.sin(xs / 5.0 + ph)
        hw = 5.5 + 2.0 * np.sin(xs / 7.0 + 1 + ph)
        taper = np.clip(np.minimum(xs - xa, xb - xs) / 9.0, 0, 1)
        hw = hw * taper
        m = (X >= xa) & (X <= xb) & (np.abs(Z - zc[:, None]) <= hw[:, None])
        chasm |= m
    lip = np.zeros_like(chasm)
    for (a_, b_) in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
        lip |= np.roll(np.roll(chasm, a_, axis=0), b_, axis=1)
    lip &= ~chasm
    _mfill(k, lip, 0, 0, "sculk")
    _mfill(k, lip & (rs < 0.3), 0, 0, "deepslate_bricks")
    _mfill(k, chasm, 0, k.h - 2, 0)
    k.occ[chasm | lip] = True
    # bridges (deck at floor level, walls as rails, lantern posts at the ends)
    for bx in (34, 78, 178, 222):
        zs = np.nonzero(chasm[bx - 2:bx + 3].any(axis=0))[0]
        if not len(zs):
            continue
        z1_, z2_ = int(zs.min()) - 2, int(zs.max()) + 2
        k.paint(bx - 2, z1_, bx + 2, z2_, "deepslate_bricks")
        k.paint(bx - 1, z1_, bx + 1, z2_, "polished_deepslate")
        k.fill(bx - 3, 0, z1_, bx - 3, 0, z2_, "deepslate_bricks"); k.fill(bx + 3, 0, z1_, bx + 3, 0, z2_, "deepslate_bricks")
        k.fill(bx - 3, 1, z1_ + 1, bx - 3, 1, z2_ - 1, "deepslate_brick_wall"); k.fill(bx + 3, 1, z1_ + 1, bx + 3, 1, z2_ - 1, "deepslate_brick_wall")
        for z in (z1_, z2_):
            for x in (bx - 3, bx + 3):
                k.fill(x, 1, z, x, 3, z, "polished_deepslate"); k.set(x, 4, z, "soul_lantern")
        k.reserve(bx - 3, z1_, bx + 3, z2_)

    # ---- the great gate on its plinth (centre)
    PX1, PZ1, PX2, PZ2 = 104, 114, 152, 142
    for i, (dx, dz) in enumerate(((0, 0), (3, 2), (6, 4))):
        k.fill(PX1 + dx, 1 + i, PZ1 + dz, PX2 - dx, 1 + i, PZ2 - dz, "deepslate_tiles" if i != 1 else "polished_deepslate")
    k.fill(PX1, 1, PZ1, PX2, 1, PZ1, "deepslate_bricks"); k.fill(PX1, 1, PZ2, PX2, 1, PZ2, "deepslate_bricks")
    for (sz, d) in ((PZ1 - 1, "s"), (PZ2 + 1, "n")):                    # grand stairs N and S
        _ramp(k, 116, sz, d, 3, 25, "deepslate_tile_stairs", "deepslate_tiles")
        dz = 1 if d == "s" else -1
        k.fill(116, 1, sz + 3 * dz, 140, 3, sz + 4 * dz, "deepslate_tiles")      # fill the plinth steps behind the stairs
    for (sx, d) in ((PX1 - 1, "e"), (PX2 + 1, "w")):                    # side stairs W and E
        _ramp(k, sx, 124, d, 3, 9, "deepslate_brick_stairs", "deepslate_bricks")
    G = 4                                                                # top of the plinth (standing at y 4)
    # the gate frame in the x-y plane at z 126..130, walk-through opening x 120..136
    FX1, FX2, FZ1, FZ2 = 112, 144, 126, 130
    k.fill(FX1, G, FZ1, FX2, 22, FZ2, "reinforced_deepslate")
    k.air(FX1 + 7, G, FZ1, FX2 - 7, 17, FZ2)
    k.fill(FX1 + 1, G, FZ1 + 1, FX1 + 5, 20, FZ2 - 1, "deepslate_tiles")
    k.fill(FX2 - 5, G, FZ1 + 1, FX2 - 1, 20, FZ2 - 1, "deepslate_tiles")
    for x in range(FX1, FX2 + 1):                                        # stepped crown
        h = 22 + max(0, 4 - abs(x - 128) // 3)
        k.fill(x, 23, FZ1 + 1, x, min(h, 26), FZ2 - 1, "reinforced_deepslate" if abs(x - 128) < 6 else "deepslate_bricks")
    for (ex, ez) in ((124, FZ1 - 1), (132, FZ1 - 1), (124, FZ2 + 1), (132, FZ2 + 1)):     # sculk "eyes"
        k.set(ex, 20, ez, "sculk_catalyst")
    k.fill(FX1 + 7, 18, FZ1, FX2 - 7, 18, FZ2, "chiseled_deepslate")
    for x in (FX1 - 4, FX2 + 4):                                         # guardian pillars on the plinth
        k.fill(x - 1, G, 118, x + 1, 16, 120, "polished_basalt"); k.fill(x - 2, 17, 117, x + 2, 17, 121, "chiseled_deepslate")
        k.fill(x - 1, G, 136, x + 1, 16, 138, "polished_basalt"); k.fill(x - 2, 17, 135, x + 2, 17, 139, "chiseled_deepslate")
        k.set(x, 18, 119, "soul_lantern"); k.set(x, 18, 137, "soul_lantern")
    for x in range(PX1 + 8, PX2 - 7, 6):                                 # candles along the plinth top
        for z in (PZ1 + 5, PZ2 - 5):
            if not k.a[x, G, z]:
                k.set(x, G, z, k.b("candle", candles="3", lit="true", waterlogged="false"))
    k.reserve(PX1 - 2, PZ1 - 4, PX2 + 2, PZ2 + 4)

    # ---- plazas for the bomb sites
    A, B = (54, 82), (202, 82)
    for (sx, sz) in (A, B):
        k.disc(sx, sz, 10, 0, "polished_deepslate"); k.disc(sx, sz, 8, 0, "deepslate_tiles")
        k.ring(sx, sz, 9.5, 10.6, 0, 0, "chiseled_deepslate")
        k.reserve(sx - 10, sz - 10, sx + 10, sz + 10)
    # A: an arch on the plaza's north edge
    k.fill(46, 1, 70, 47, 9, 71, "deepslate_bricks"); k.fill(61, 1, 70, 62, 9, 71, "deepslate_bricks")
    k.fill(46, 10, 70, 62, 11, 71, "deepslate_tiles"); k.fill(50, 12, 70, 58, 12, 71, "reinforced_deepslate")
    k.set(54, 13, 70, "soul_lantern")
    # B: sculk altar beside the plaza
    k.fill(213, 1, 78, 217, 1, 86, "deepslate_tiles"); k.fill(214, 2, 79, 216, 2, 85, "polished_deepslate")
    k.set(215, 3, 82, "sculk_catalyst")
    for z in (79, 85):
        k.set(214, 3, z, k.b("candle", candles="4", lit="true", waterlogged="false"))
        k.set(216, 3, z, k.b("candle", candles="2", lit="true", waterlogged="false"))
    k.reserve(212, 77, 218, 87)

    # ---- colonnades along the avenues (basalt columns, lanterns)
    for xc in (54, 128, 202):
        for z in list(range(32, 104, 10)) + list(range(156, 226, 10)):
            for x in (xc - 5, xc + 5):
                if k.empty(x, z, x, z) and k.free(x, z, x, z):
                    h = r.choice((4, 5, 6, 6))
                    k.fill(x, 1, z, x, h, z, "polished_basalt"); k.set(x, h + 1, z, "chiseled_deepslate")
                    if r.random() < 0.4:
                        k.set(x, h + 2, z, "soul_lantern")
                    k.reserve(x, z, x, z)
    # ---- four great halls (2 floors, dark oak roofs, broken upper walls)
    for (tx1, tz1) in ((74, 34), (164, 34), (74, 202), (164, 202)):
        tx2, tz2 = tx1 + 18, tz1 + 18
        k.house(tx1, tz1, tx2, tz2, 2, "deepslate_bricks", "dark_oak_planks", floor_blk="polished_deepslate",
                band="chiseled_deepslate", glass=None, doors=("n", "s", "e", "w"), fh=5)
        for _ in range(14):
            x, z = r.randint(tx1, tx2), r.choice((tz1, tz2))
            k.air(x, r.randint(7, 10), z, x, 11, z)
            z, x = r.randint(tz1, tz2), r.choice((tx1, tx2))
            k.air(x, r.randint(7, 10), z, x, 11, z)
        for _ in range(10):
            x, z = r.randint(tx1 + 1, tx2 - 1), r.randint(tz1 + 1, tz2 - 1)
            k.air(x, 11, z, x, 11, z)
        k.fill(tx1 + 3, 1, tz1 + 3, tx1 + 4, 1, tz1 + 4, "gray_wool"); k.set(tx2 - 3, 1, tz2 - 3, "soul_lantern")
        k.fill(tx1 + 8, 6, tz1 + 8, tx1 + 10, 6, tz1 + 10, "gray_wool")
        for (cx_, cz_) in ((tx1 - 1, tz1 - 1), (tx2 + 1, tz1 - 1), (tx1 - 1, tz2 + 1), (tx2 + 1, tz2 + 1)):
            k.fill(cx_, 1, cz_, cx_, 12, cz_, "polished_basalt"); k.set(cx_, 13, cz_, "soul_lantern")
        k.reserve(tx1 - 2, tz1 - 2, tx2 + 2, tz2 + 2)
    # ---- ruined houses on the blocks between avenues
    blocks = [(8, 30, 46, 58), (62, 30, 120, 58), (136, 30, 194, 58), (210, 30, 248, 58),
              (8, 70, 40, 108), (70, 70, 120, 108), (136, 70, 186, 108), (216, 70, 248, 108),
              (8, 146, 46, 186), (62, 146, 120, 186), (136, 146, 194, 186), (210, 146, 248, 186),
              (8, 198, 46, 226), (62, 198, 120, 226), (136, 198, 194, 226), (210, 198, 248, 226)]
    for (bx1, bz1, bx2, bz2) in blocks:
        for _ in range(6):
            w, d_ = r.randint(6, 11), r.randint(6, 10)
            p = k.spot(bx1, bz1, bx2 - w, bz2 - d_, w, d_, pad=2, tries=60)
            if p:
                _ruin(k, p[0], p[1], p[0] + w - 1, p[1] + d_ - 1, hmax=r.choice((3, 5, 6)))
    # broken walls, rubble and candle shrines in between
    def rubble(x, z):
        k.fill(x, 1, z, x + r.randint(1, 3), 1, z + r.randint(0, 1), r.choice(_DS))
        if r.random() < 0.4:
            k.set(x, 2, z, r.choice(_DS))
    k.scatter(70, rubble, 6, 30, n - 8, n - 30, 4, 2, 2)
    def shrine(x, z):
        k.fill(x, 1, z, x + 2, 1, z + 2, "chiseled_deepslate")
        k.set(x + 1, 2, z + 1, "soul_lantern")
        for (a_, b_) in ((x, z), (x + 2, z + 2), (x + 2, z), (x, z + 2)):
            k.set(a_, 2, b_, k.b("candle", candles=str(r.randint(1, 4)), lit="true", waterlogged="false"))
    k.scatter(12, shrine, 8, 30, n - 10, n - 30, 3, 3, 2)
    # sculk veins on bare floor (thin, bullets and walking pass over the floor anyway)
    for _ in range(120):
        x, z = r.randint(4, n - 5), r.randint(28, n - 29)
        if not k.a[x, 1, z] and k.name(x, 0, z) == "sculk" and not k.occ[x, z]:
            k.set(x, 1, z, k.b("sculk_vein", down="true", up="false", north="false", south="false", east="false",
                               west="false", waterlogged="false"))
    # spawn plazas: low broken walls
    for zz in (14, 241):
        for x in range(34, 222, 30):
            k.fill(x, 1, zz, x + 3, 1, zz, "cracked_deepslate_bricks")
    return {"site": {"a": A, "b": B}, "accent": "cyan_concrete"}
