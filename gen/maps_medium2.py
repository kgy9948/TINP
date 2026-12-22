"""Medium team maps (128 x 128), part 2 (2026-12-16 map redesign): casino, jungle, neon, canyon, sakura, construct, metro.

Coordinates: x 0..127 east, z 0..127 south, y 0 = the floor. Defenders (blue) spawn in the top strip (z 3..12),
attackers (red) in the bottom strip (z 115..125); bomb sites A (west) / B (east) lie on the defenders' half.
Every map draws on a mapkit.Kit (see mapkit.py for the rules and helpers).
"""
import math

from mapreg import design

_DIR = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}
_FACE = {"n": "north", "s": "south", "e": "east", "w": "west"}

# 5 x 7 pixel letters for roof / floor lettering
_FONT = {
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
}


def _text(k, word, x0, z0, y, blk, sc=2):
    """Pixel letters lying flat at height y (read west -> east, top row north)."""
    for i, ch in enumerate(word):
        rows = _FONT[ch]
        for r_, row in enumerate(rows):
            for c_, v in enumerate(row):
                if v == "1":
                    x, z = x0 + (i * 6 + c_) * sc, z0 + r_ * sc
                    k.fill(x, y, z, x + sc - 1, y, z + sc - 1, blk)


def _hang(k, x, y, z, blk="lantern"):
    """Hanging lantern under a solid block."""
    k.set(x, y, z, k.b(blk, hanging="true"))


def _stair(k, x, y, z, d, blk):
    k.set(x, y, z, k.b(blk, facing=_FACE[d]))


def _ramp(k, x, z, d, steps, w, blk, fill, y0=1):
    """Stair ramp w wide going up toward d from (x, y0, z); filled under; clears 3 above each step.
    Returns the (x, z) just past the top step."""
    dx, dz = _DIR[d]
    px, pz = (1, 0) if dz else (0, 1)
    for i in range(steps):
        for j in range(w):
            cx, cz = x + dx * i + px * j, z + dz * i + pz * j
            if i:
                k.fill(cx, y0, cz, cx, y0 + i - 1, cz, fill)
            _stair(k, cx, y0 + i, cz, d, blk)
            k.air(cx, y0 + i + 1, cz, cx, y0 + i + 3, cz)
    return x + dx * steps, z + dz * steps


def _vine(k, x, y1, y2, z, side):
    """Vines hanging on the face of the block at side (n s e w) of (x, z)."""
    nm = {"n": "north", "s": "south", "e": "east", "w": "west"}[side]
    for y in range(y1, y2 + 1):
        if not k.a[x, y, z]:
            k.set(x, y, z, k.b("vine", **{nm: "true"}))


_SMALL_PROPS = {"dead_bush", "short_grass", "fern", "poppy", "dandelion", "pink_petals", "lily_pad", "oxeye_daisy",
                "cornflower", "allium", "azure_bluet"}


def _clear_sites(k, pts, rad=4):
    """Remove small plants around the bomb sites (the scaffold wants free floor there)."""
    for x, z in pts:
        for px in range(x - rad, x + rad + 1):
            for pz in range(z - rad, z + rad + 1):
                if 0 < px < k.n - 1 and 0 < pz < k.n - 1 and k.name(px, 1, pz) in _SMALL_PROPS:
                    k.set(px, 1, pz, 0)


def _open_floor_ok(k, x, z, r=5):
    """Share of open floor within radius r (for checking bomb sites while drawing)."""
    tot = ok = 0
    for px in range(x - r, x + r + 1):
        for pz in range(z - r, z + r + 1):
            if (px - x) ** 2 + (pz - z) ** 2 <= r * r:
                tot += 1
                ok += bool(k.a[px, 0, pz]) and not k.a[px, 1:3, pz].any()
    return ok / tot


# ====================================================================================================== casino
@design("casino")
def casino(k):
    """Lucky Casino: a huge black-and-gold hall under one roof (CASINO lettered on it). Inside: a card room with green
    tables (A), a cashier cage behind iron bars with roulette tables (B), a raised stage with a red curtain, a round bar
    in the middle under a chandelier, rows of slot machines, VIP balconies on both sides and red-carpet aisles. Outside:
    the staff lot behind (defenders), the entrance plaza with a fountain, valet parking and a neon arch, the street
    (attackers), and service alleys down both sides."""
    n, r = k.n, k.r
    k.ground("gray_concrete", ["light_gray_concrete"], patches=12, rmin=2, rmax=4)
    k.border(4, "polished_blackstone_bricks", top="polished_blackstone_slab")
    BX1, BZ1, BX2, BZ2 = 10, 15, 117, 92          # the hall
    TOP = 9                                        # roof layer
    # ---- outside: staff lot (north), street (south), alleys
    for x in range(14, 114, 6):                    # parking lines in the staff lot
        k.paint(x, 2, x, 6, "white_concrete")
    k.paint(1, 8, n - 2, 8, "yellow_concrete")
    k.truck(2, 2, False, "white_concrete", "light_gray_concrete")
    k.truck(n - 5, 2, False, "red_concrete", "white_concrete")
    k.reserve(1, 1, 5, 9); k.reserve(n - 6, 1, n - 2, 9)
    for x in (30, 64, 96):                         # low jersey barriers
        k.fill(x, 1, 11, x + 2, 1, 11, "smooth_stone")
    # street
    k.paint(1, 116, n - 2, n - 2, "black_concrete")
    k.paint(1, 113, n - 2, 115, "smooth_stone")
    for x in range(3, n - 3, 5):
        k.paint(x, 121, x + 2, 121, "yellow_concrete")
    for x in (20, 100):
        k.fill(x, 1, 124, x + 3, 1, 124, "smooth_stone")
    # ---- the hall shell
    k.paint(BX1, BZ1, BX2, BZ2, "polished_blackstone")
    k.fill(BX1, 1, BZ1, BX2, TOP - 1, BZ2, "black_concrete")
    k.air(BX1 + 1, 1, BZ1 + 1, BX2 - 1, TOP - 1, BZ2 - 1)
    k.fill(BX1, TOP, BZ1, BX2, TOP, BZ2, "black_concrete")
    k.fill(BX1, TOP - 1, BZ1, BX2, TOP - 1, BZ1, "gold_block"); k.fill(BX1, TOP - 1, BZ2, BX2, TOP - 1, BZ2, "gold_block")
    k.fill(BX1, TOP - 1, BZ1, BX1, TOP - 1, BZ2, "gold_block"); k.fill(BX2, TOP - 1, BZ1, BX2, TOP - 1, BZ2, "gold_block")
    # roof: gold rim, parapet, skylight bands, CASINO lettering
    k.fill(BX1, TOP + 1, BZ1, BX2, TOP + 1, BZ2, "gold_block"); k.air(BX1 + 1, TOP + 1, BZ1 + 1, BX2 - 1, TOP + 1, BZ2 - 1)
    for z in (30, 76):
        k.fill(BX1 + 6, TOP, z, BX2 - 6, TOP, z + 1, "yellow_stained_glass")
    _text(k, "CASINO", 28, 42, TOP, "red_concrete", sc=2)
    k.fill(24, TOP, 38, 103, TOP, 38, "gold_block"); k.fill(24, TOP, 60, 103, TOP, 60, "gold_block")
    # facade pillars (outside) with neon strips
    for x in range(BX1, BX2 + 1, 9):
        if 50 <= x <= 77 or 22 <= x <= 29 or 98 <= x <= 105:
            continue
        k.fill(x, 1, BZ2 + 1, x, TOP, BZ2 + 1, "polished_blackstone")
        k.fill(x, 3, BZ2 + 1, x, 7, BZ2 + 1, "red_stained_glass")
    # doors: north (staff lot) 4, south (plaza) main + 2, west / east 2 each
    for x in (22, 40, 86, 103):
        k.air(x, 1, BZ1, x + 2, 3, BZ1)
    k.air(56, 1, BZ2, 71, 4, BZ2)
    k.air(24, 1, BZ2, 27, 3, BZ2); k.air(100, 1, BZ2, 103, 3, BZ2)
    for z in (38, 72):
        k.air(BX1, 1, z, BX1, 3, z + 2); k.air(BX2, 1, z, BX2, 3, z + 2)
    k.air(56, 1, BZ2 + 1, 71, 4, BZ2 + 1)
    k.reserve(BX1, BZ1, BX2, BZ2)
    # ---- marquee over the main entrance
    k.fill(52, 5, BZ2 + 1, 75, 5, BZ2 + 5, "polished_blackstone_slab")
    k.fill(52, 5, BZ2 + 5, 75, 5, BZ2 + 5, "gold_block")
    k.fill(53, 4, BZ2 + 5, 74, 4, BZ2 + 5, "glowstone")
    k.air(56, 4, BZ2 + 5, 71, 4, BZ2 + 5)
    for x in range(54, 74, 3):
        k.set(x, 4, BZ2 + 3, k.b("lantern", hanging="true"))
    for x in (52, 75):
        k.fill(x, 1, BZ2 + 5, x, 4, BZ2 + 5, "gold_block")
    k.fill(52, 6, BZ2 + 5, 75, 6, BZ2 + 5, "red_stained_glass")
    for x in range(53, 75, 2):
        k.set(x, 6, BZ2 + 5, "yellow_stained_glass")
    # ---- inside: red-carpet aisles with gold edges
    k.paint(59, 27, 68, BZ2 - 1, "gold_block"); k.paint(60, 27, 67, BZ2 - 1, "red_wool")
    k.paint(BX1 + 1, 51, BX2 - 1, 58, "gold_block"); k.paint(BX1 + 1, 52, BX2 - 1, 57, "red_wool")
    k.paint(60, 52, 67, 57, "red_wool")
    # ---- stage (north centre): 1 high, steps, red curtain, spotlights
    sx1, sx2, sz1, sz2 = 49, 78, BZ1 + 1, 25
    k.fill(sx1, 0, sz1, sx2, 1, sz2, "smooth_quartz")
    k.fill(sx1, 1, sz2, sx2, 1, sz2, "gold_block")
    for x in range(56, 72):
        _stair(k, x, 1, sz2 + 1, "n", "quartz_stairs")
    k.fill(sx1, 2, sz1, sx2, TOP - 1, sz1, "red_wool")
    k.fill(sx1, TOP - 1, sz1, sx2, TOP - 1, sz1 + 1, "gold_block")
    for x in (sx1, sx2):
        k.fill(x, 2, sz1, x, TOP - 1, sz1 + 2, "red_wool")
    for x in range(52, 78, 5):
        k.set(x, TOP - 1, sz1 + 4, "pearlescent_froglight")
    k.fill(62, 2, 20, 65, 2, 21, "black_concrete")                # piano
    k.fill(62, 3, 20, 65, 3, 20, "black_concrete")
    k.reserve(sx1, sz1, sx2, sz2 + 1)
    # ---- VIP balconies (west / east walls, y 4) with stairs from the south end
    for bx1, bx2, sx in ((BX1 + 1, BX1 + 5, BX1 + 2), (BX2 - 5, BX2 - 1, BX2 - 3)):
        k.fill(bx1, 4, BZ1 + 1, bx2, 4, 48, "dark_oak_planks")
        rail_x = bx2 if bx1 == BX1 + 1 else bx1
        k.fill(rail_x, 5, BZ1 + 1, rail_x, 5, 48, "iron_bars")
        k.fill(bx1, 5, 48, bx2, 5, 48, "iron_bars")
        for z in range(BZ1 + 3, 48, 6):
            k.fill(rail_x, 1, z, rail_x, 3, z, "gold_block")
            k.set(rail_x, 5, z, "gold_block")
        k.air(sx, 5, 48, sx + 1, 5, 48)
        _ramp(k, sx, 52, "n", 4, 2, "dark_oak_stairs", "dark_oak_planks")
        k.fill(sx, 4, 48, sx + 1, 4, 48, "dark_oak_planks")
        for z in range(BZ1 + 4, 46, 7):                            # lounge sofas on the balcony
            k.set((bx1 + bx2) // 2 - (1 if bx1 == BX1 + 1 else -1), 5, z, k.b("red_wool"))
        k.reserve(bx1, BZ1 + 1, bx2, 56)
    # ---- card room (A, west): green tables around the site, glass partition with openings
    def table(x, z):
        k.fill(x, 1, z, x + 4, 1, z + 2, "dark_oak_planks")
        k.fill(x + 1, 1, z + 1, x + 3, 1, z + 1, "green_wool")
        k.set(x + 2, 2, z, "gold_block"); k.set(x, 2, z + 2, "red_concrete")       # dealer's chip rack, card shoe
        for cx in (x + 1, x + 3):
            _stair(k, cx, 1, z - 1, "n", "dark_oak_stairs")
            _stair(k, cx, 1, z + 3, "s", "dark_oak_stairs")
        k.reserve(x, z - 1, x + 4, z + 3)
    for x, z in ((18, 22), (37, 22), (18, 46), (37, 46), (17, 34)):
        table(x, z)
    for z in (28, 40):                                             # red glass privacy screens
        k.fill(24, 1, z, 26, 3, z, "red_stained_glass"); k.fill(34, 1, z, 36, 3, z, "red_stained_glass")
    k.fill(46, 1, BZ1 + 1, 46, 4, 49, "gold_block")
    k.fill(46, 1, BZ1 + 1, 46, 3, 49, "yellow_stained_glass")
    for z in (24, 36, 44):
        k.air(46, 1, z, 46, 3, z + 2)
    # ---- cashier cage (B, east): counter + bars, gold stacks, back office; roulette tables in front
    cx1, cz1, cx2, cz2 = 90, BZ1 + 1, 110, 28
    k.fill(cx1, 1, cz2, cx2, 1, cz2, "dark_oak_planks")
    k.fill(cx1, 2, cz2, cx2, 4, cz2, "iron_bars")
    k.fill(cx1, 1, cz1, cx1, 4, cz2, "polished_blackstone_bricks"); k.fill(cx2, 1, cz1, cx2, 4, cz2, "polished_blackstone_bricks")
    k.fill(cx1, 5, cz1, cx2, 5, cz2, "polished_blackstone_slab")
    k.air(cx1, 1, 22, cx1, 3, 23)                                  # side door into the cage
    for x in range(cx1 + 2, cx2 - 1, 4):
        k.fill(x, 1, cz1 + 1, x + 1, 2, cz1 + 2, "gold_block")
    k.fill(cx1 + 1, 1, cz2 - 1, cx2 - 1, 1, cz2 - 1, "dark_oak_slab")
    k.reserve(cx1, cz1, cx2, cz2 + 1)

    def roulette(x, z):
        k.disc(x, z, 2, 1, "dark_oak_planks")
        k.disc(x, z, 1, 1, "green_wool")
        k.set(x, 1, z, "red_wool")
        k.set(x, 2, z, "gold_block")
        k.reserve(x - 3, z - 3, x + 3, z + 3)
    for x, z in ((88, 38), (112, 38), (88, 48), (112, 48)):
        roulette(x, z)
    # ---- round bar in the middle of the cross aisle (under the big chandelier)
    k.ring(64, 55, 4, 5.3, 1, 1, "dark_oak_planks", gaps=2, gap_w=2)
    k.ring(64, 55, 4, 5.3, 2, 2, "smooth_quartz_slab", gaps=2, gap_w=2)
    k.fill(63, 1, 54, 64, TOP - 1, 55, "gold_block")
    k.fill(62, 1, 53, 65, 3, 56, "barrel"); k.fill(63, 1, 54, 64, 3, 55, "gold_block")
    k.reserve(58, 49, 70, 61)
    # ---- jackpot car on a turntable (north-west of the aisle)
    k.disc(52, 39, 4, 1, "smooth_quartz")
    k.ring(52, 39, 3.5, 4.6, 1, 1, "gold_block")
    k.fill(51, 2, 37, 52, 2, 41, "red_concrete"); k.fill(51, 3, 38, 52, 3, 40, "black_stained_glass")
    k.fill(51, 2, 37, 52, 2, 37, "glowstone")
    for x, z in ((47, 33), (57, 33), (47, 45), (57, 45)):
        k.fill(x, 1, z, x, 2, z, "gold_block"); k.set(x, 3, z, "lantern")
    k.reserve(46, 32, 58, 46)
    # ---- high-roller pit (north-east of the aisle): black-and-gold partitions, blackjack tables inside
    px1, pz1, px2, pz2 = 72, 30, 86, 46
    k.fill(px1, 1, pz1, px2, 3, pz2, "polished_blackstone_bricks")
    k.air(px1 + 1, 1, pz1 + 1, px2 - 1, 3, pz2 - 1)
    k.fill(px1, 2, pz1, px2, 2, pz2, "yellow_stained_glass")
    k.fill(px1, 3, pz1, px2, 3, pz2, "gold_block")
    k.air(px1 + 1, 1, pz1 + 1, px2 - 1, 3, pz2 - 1)
    k.air(px1, 1, 36, px1, 3, 39); k.air(px2, 1, 36, px2, 3, 39); k.air(77, 1, pz2, 80, 3, pz2)
    for z in (33, 42):
        k.disc(79, z, 2, 1, "dark_oak_planks"); k.disc(79, z, 1, 1, "green_wool")
        k.fill(77, 1, z - 1 if z == 33 else z + 1, 81, 1, z - 1 if z == 33 else z + 1, "dark_oak_planks")
        k.set(79, 2, z, "gold_block")
    k.reserve(px1, pz1, px2, pz2, 1)
    # ---- queue posts in front of the cashier
    for x in (93, 107):
        k.fill(x, 1, 32, x, 4, 32, "gold_block"); k.set(x, 5, 32, "glowstone")
    # ---- slot machine rows (south half, both sides of the aisle)
    cols = ["red_concrete", "yellow_concrete", "black_concrete", "red_terracotta", "orange_concrete"]
    tops = ["glowstone", "gold_block", "shroomlight"]
    for zi, z in enumerate(range(63, 89, 6)):
        for xa, xb in ((14, 54), (73, 113)):
            x = xa + (zi % 2) * 3
            while x + 5 <= xb:
                for i in range(5):
                    c = cols[(i + zi) % len(cols)]
                    k.fill(x + i, 1, z, x + i, 1, z + 1, c)
                    k.fill(x + i, 2, z, x + i, 2, z + 1, "glass")
                    k.fill(x + i, 3, z, x + i, 3, z + 1, tops[(i + zi) % 3])
                    _stair(k, x + i, 1, z - 1, "n", "red_nether_brick_stairs") if (i % 2 == 0) else None
                k.reserve(x, z - 1, x + 4, z + 1)
                x += 5 + 4
    # ---- black-and-gold pillars
    for x in (30, 48, 79, 97):
        for z in (60, 74, 88):
            if k.empty(x - 1, z - 1, x + 2, z + 2):
                k.fill(x, 1, z, x + 1, TOP - 1, z + 1, "polished_blackstone")
                k.fill(x, 1, z, x + 1, 1, z + 1, "gold_block"); k.fill(x, 6, z, x + 1, 6, z + 1, "gold_block")
    # ---- chandeliers
    for x, z in ((64, 40), (64, 72), (30, 55), (97, 55), (28, 36), (100, 36), (64, 86)):
        k.set(x, TOP - 1, z, "iron_chain")
        for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            k.set(x + dx, TOP - 2, z + dz, "gold_block" if (dx or dz) else "glowstone")
        for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            _hang(k, x + dx, TOP - 3, z + dz)
    # ---- outside: plaza with fountain, valet parking, neon arch
    k.paint(BX1, 93, BX2, 112, "smooth_stone")
    for x in range(BX1, BX2 + 1, 4):
        k.paint(x, 93, x, 112, "polished_andesite")
    k.paint(61, 93, 66, 112, "red_wool"); k.paint(60, 93, 60, 112, "gold_block"); k.paint(67, 93, 67, 112, "gold_block")
    k.disc(64, 104, 5, 0, "quartz_bricks")
    k.disc(64, 104, 5, 1, "quartz_block")
    k.disc(64, 104, 4, 1, "water")
    k.fill(63, 1, 103, 64, 3, 104, "quartz_pillar")
    k.fill(63, 4, 103, 64, 4, 104, "gold_block")
    k.reserve(58, 98, 70, 110)
    car_cols = ["red_concrete", "black_concrete", "white_concrete", "yellow_concrete", "gray_concrete"]
    for xa, xb in ((14, 46), (82, 114)):
        for z in (97, 105):
            for x in range(xa, xb, 6):
                if r.random() < 0.75:
                    k.car(x, z, False, r.choice(car_cols))
                k.reserve(x, z, x + 1, z + 3)
    k.box(48, 1, 107, 51, 3, 110, "polished_blackstone_bricks", roof="gold_block")   # valet booth
    k.door(48, 107, 51, 110, "e", w=1); k.fill(48, 2, 108, 48, 2, 109, "glass")
    for x1 in (50, 76):                                              # neon arch over the runway
        k.fill(x1, 1, 111, x1 + 1, 10, 112, "polished_blackstone")
        k.fill(x1, 2, 111, x1 + 1, 2, 112, "gold_block")
    k.fill(50, 11, 111, 77, 12, 112, "gold_block")
    for x in range(52, 76):
        k.set(x, 11, 111, ["red_stained_glass", "yellow_stained_glass", "glowstone"][x % 3])
        k.set(x, 12, 112, ["glowstone", "red_stained_glass", "yellow_stained_glass"][x % 3])
    for x in (20, 40, 88, 108):                                      # planters
        k.fill(x, 1, 111, x + 2, 1, 112, "polished_blackstone_bricks")
        k.fill(x, 2, 111, x + 2, 2, 112, "azalea_leaves")
    # ---- service alleys: dumpsters, AC units, pipes, trash
    for ax in (2, n - 8):
        for z in range(18, 90, 13):
            t = r.random()
            if t < 0.4:
                k.fill(ax + 1, 1, z, ax + 3, 2, z + 1, "green_concrete")
                k.fill(ax + 1, 3, z, ax + 3, 3, z + 1, "dark_oak_slab")
            elif t < 0.7:
                k.fill(ax + 2, 1, z, ax + 3, 2, z + 1, "iron_block")
                k.set(ax + 2, 3, z, "iron_bars")
            else:
                k.fill(ax + 1, 1, z, ax + 2, 1, z, "black_wool")
                k.set(ax + 1, 2, z, "black_wool")
        px = BX1 - 1 if ax == 2 else BX2 + 1
        k.fill(px, 6, BZ1, px, 6, BZ2, "iron_block")                  # pipe on the wall
    return {"site": {"a": (30, 34), "b": (100, 41)}, "accent": "gold_block"}


# ====================================================================================================== jungle
_RUIN = ["mossy_stone_bricks", "stone_bricks", "cracked_stone_bricks", "mossy_cobblestone"]


def _ruin_mix(k, x1, y1, z1, x2, y2, z2, chance=0.5):
    """Replace stone-brick blocks in the box with random ruin variants."""
    names = {"mossy_stone_bricks", "stone_bricks", "cracked_stone_bricks", "mossy_cobblestone"}
    ids = {k.b(nm) for nm in names}
    for x in range(max(x1, 0), min(x2, k.n - 1) + 1):
        for z in range(max(z1, 0), min(z2, k.n - 1) + 1):
            col = k.a[x, y1:y2 + 1, z]
            for i, v in enumerate(col):
                if int(v) in ids and k.r.random() < chance:
                    k.a[x, y1 + i, z] = k.b(k.r.choice(_RUIN))


@design("jungle")
def jungle(k):
    """Jungle Temple: a mossy step pyramid in the centre (front and back staircases up to a temple room on top, three
    corridors and a pillared chamber through its base), a ruined column plaza (A) and a walled shrine courtyard (B),
    a river with a stone bridge and two log bridges across the attackers' half, small shrines, broken walls, giant
    jungle trees, bushes and vines everywhere."""
    n, r = k.n, k.r
    k.ground("grass_block", ["podzol", "moss_block", "coarse_dirt", "rooted_dirt"], patches=70, rmin=2, rmax=5)
    k.border(3, "mossy_stone_bricks")
    k.fill(0, 4, 0, n - 1, 4, 0, "jungle_leaves"); k.fill(0, 4, n - 1, n - 1, 4, n - 1, "jungle_leaves")
    k.fill(0, 4, 0, 0, 4, n - 1, "jungle_leaves"); k.fill(n - 1, 4, 0, n - 1, 4, n - 1, "jungle_leaves")
    # ---- trails (dirt path) along three lanes
    for pts in ([(24, 4), (20, 30), (28, 60), (22, 84), (30, 110), (28, 124)],
                [(64, 4), (64, 38)], [(64, 72), (64, 124)],
                [(104, 4), (108, 30), (98, 60), (106, 86), (98, 110), (100, 124)],
                [(20, 30), (48, 48)], [(108, 30), (80, 48)], [(28, 60), (48, 56)], [(98, 60), (80, 56)]):
        k.curve(pts, 3, 0, "dirt_path")
    # ---- river across the attackers' half (water 1 deep), culverts in the border wall
    riv = k.curve([(1, 88), (18, 83), (40, 92), (64, 93), (88, 86), (108, 95), (126, 90)], 6, 0, "water")
    k.fill(0, 0, 0, 0, 0, n - 1, "mossy_stone_bricks"); k.fill(n - 1, 0, 0, n - 1, 0, n - 1, "mossy_stone_bricks")
    zc = {}
    for x, z in riv:
        zc.setdefault(int(round(x)), int(round(z)))
    for x in range(n):
        if x not in zc:
            zc[x] = zc.get(x - 1, 90)
    for ex in (0, n - 1):
        z = zc[1 if ex == 0 else n - 2]
        k.fill(ex, 1, z - 3, ex, 2, z + 3, "iron_bars")
    # muddy banks + lily pads
    for x in range(1, n - 1):
        for z in range(zc[x] - 6, zc[x] + 7):
            if 0 < z < n - 1 and k.name(x, 0, z) != "water" and r.random() < 0.5:
                if any(k.name(x + dx, 0, z + dz) == "water" for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    k.set(x, 0, z, r.choice(["mud", "muddy_mangrove_roots", "moss_block"]))
            elif k.name(x, 0, z) == "water" and r.random() < 0.06:
                k.set(x, 1, z, "lily_pad")
    k.reserve(0, 0, n - 1, 0)
    for x in range(1, n - 1):
        k.reserve(x, zc[x] - 4, x, zc[x] + 4)
    # stone bridge (centre): stairs up, deck at y 2 on piers, wall rails
    bz1, bz2 = zc[64] - 7, zc[64] + 7
    _ramp(k, 61, bz1, "s", 2, 6, "stone_brick_stairs", "stone_bricks")
    _ramp(k, 61, bz2, "n", 2, 6, "stone_brick_stairs", "stone_bricks")
    k.fill(61, 2, bz1 + 2, 66, 2, bz2 - 2, "stone_bricks")
    for z in range(bz1 + 2, bz2 - 1, 4):
        k.fill(61, 1, z, 61, 1, z, "stone_bricks"); k.fill(66, 1, z, 66, 1, z, "stone_bricks")
    k.fill(60, 1, bz1 + 1, 60, 3, bz2 - 1, "mossy_stone_brick_wall"); k.fill(67, 1, bz1 + 1, 67, 3, bz2 - 1, "mossy_stone_brick_wall")
    k.air(60, 1, bz1 + 2, 60, 1, bz2 - 2); k.air(67, 1, bz1 + 2, 67, 1, bz2 - 2)
    k.air(60, 2, bz1 + 1, 60, 2, bz1 + 1); k.air(67, 2, bz1 + 1, 67, 2, bz1 + 1)
    for x in (60, 67):
        for z in (bz1 + 1, bz2 - 1):
            k.fill(x, 1, z, x, 4, z, "chiseled_stone_bricks")
            k.set(x, 5, z, "lantern")
    _ruin_mix(k, 60, 1, bz1, 67, 4, bz2, 0.4)
    k.reserve(58, bz1 - 1, 69, bz2 + 1)
    # log bridges (west / east): flat planks over the water at y 1, log rails
    for bx in (24, 103):
        z1, z2 = zc[bx] - 5, zc[bx] + 5
        k.fill(bx, 1, z1, bx + 2, 1, z2, "jungle_planks")
        _stair(k, bx, 1, z1 - 1, "s", "jungle_stairs"); _stair(k, bx + 1, 1, z1 - 1, "s", "jungle_stairs"); _stair(k, bx + 2, 1, z1 - 1, "s", "jungle_stairs")
        _stair(k, bx, 1, z2 + 1, "n", "jungle_stairs"); _stair(k, bx + 1, 1, z2 + 1, "n", "jungle_stairs"); _stair(k, bx + 2, 1, z2 + 1, "n", "jungle_stairs")
        k.fill(bx - 1, 2, z1, bx - 1, 2, z2, k.b("jungle_log", axis="z")); k.fill(bx + 3, 2, z1, bx + 3, 2, z2, k.b("jungle_log", axis="z"))
        k.fill(bx - 1, 1, z1, bx - 1, 1, z2, "jungle_fence"); k.fill(bx + 3, 1, z1, bx + 3, 1, z2, "jungle_fence")
        for z in (z1, z2):
            for xx in (bx - 1, bx + 3):
                k.fill(xx, 1, z, xx, 3, z, "jungle_log")
        k.reserve(bx - 2, z1 - 2, bx + 4, z2 + 2)
    # ---- the step pyramid: 4 tiers of 3, staircases front and back, temple room on top
    cx1, cz1, cx2, cz2 = 48, 38, 79, 69
    TH = 3
    for t in range(4):
        i = 3 * t
        k.fill(cx1 + i, 1 + TH * t, cz1 + i, cx2 - i, TH + TH * t, cz2 - i, "mossy_stone_bricks")
        for zz in (cz1 + i, cz2 - i):
            k.fill(cx1 + i, TH + TH * t, zz, cx2 - i, TH + TH * t, zz, "chiseled_stone_bricks")
        for xx in (cx1 + i, cx2 - i):
            k.fill(xx, TH + TH * t, cz1 + i, xx, TH + TH * t, cz2 - i, "chiseled_stone_bricks")
    TOPY = 4 * TH
    k.paint(cx1 - 2, cz1 - 2, cx2 + 2, cz2 + 2, "stone_bricks")
    _ruin_mix(k, cx1 - 2, 0, cz1 - 2, cx2 + 2, 0, cz2 + 2, 0.6)
    _ramp(k, 62, cz2 + 1, "n", TOPY, 4, "mossy_stone_brick_stairs", "stone_bricks")
    _ramp(k, 62, cz1 - 1, "s", TOPY, 4, "mossy_stone_brick_stairs", "stone_bricks")
    for x in (61, 66):                                              # balustrades beside the stairs
        for i in range(TOPY - 1):
            for z, y in ((cz2 + 1 - i, 1 + i), (cz1 - 1 + i, 1 + i)):
                if not k.a[x, y, z]:
                    k.fill(x, 1, z, x, y - 1, z, "stone_bricks") if y > 1 else None
                    k.set(x, y, z, "mossy_stone_bricks")
                if not k.a[x, y + 1, z]:
                    k.set(x, y + 1, z, "mossy_stone_brick_wall")
    # corridors through the base + a pillared chamber
    k.air(cx1, 1, 52, cx2, 3, 54)                                   # east-west
    for x in (51, 76):
        k.air(x - 1, 1, cz1, x + 1, 3, cz2)                         # north-south
    k.air(57, 1, 47, 70, 4, 60)                                     # chamber
    for x, z in ((59, 49), (68, 49), (59, 58), (68, 58)):
        k.fill(x, 1, z, x, 4, z, "chiseled_stone_bricks")
    k.fill(63, 1, 53, 64, 1, 54, "gold_block"); k.fill(63, 2, 53, 64, 2, 54, "chiseled_stone_bricks")
    for x1, z1, x2, z2 in ((cx1, 51, cx1, 55), (cx2, 51, cx2, 55), (49, cz1, 53, cz1), (74, cz1, 78, cz1), (49, cz2, 53, cz2), (74, cz2, 78, cz2)):
        k.fill(x1, 4, z1, x2, 4, z2, "chiseled_stone_bricks")
    # temple room on top
    tx1, tz1, tx2, tz2 = 59, 50, 68, 57
    ty = TOPY + 1
    k.box(tx1, ty, tz1, tx2, ty + 4, tz2, "mossy_stone_bricks", roof="stone_bricks")
    for x, z in ((tx1, tz1), (tx2, tz1), (tx1, tz2), (tx2, tz2)):
        k.fill(x, ty, z, x, ty + 4, z, "chiseled_stone_bricks")
    k.air(62, ty, tz1, 65, ty + 2, tz1); k.air(62, ty, tz2, 65, ty + 2, tz2)
    k.air(tx1, ty + 1, 52, tx1, ty + 2, 55); k.air(tx2, ty + 1, 52, tx2, ty + 2, 55)
    k.fill(tx1 - 1, ty + 5, tz1 - 1, tx2 + 1, ty + 5, tz2 + 1, "mossy_stone_brick_slab")
    k.fill(tx1 + 1, ty + 6, tz1 + 1, tx2 - 1, ty + 6, tz2 - 1, "mossy_stone_bricks")
    k.fill(tx1 + 3, ty + 7, tz1 + 2, tx2 - 3, ty + 7, tz2 - 2, "chiseled_stone_bricks")
    k.fill(63, ty + 8, 53, 64, ty + 8, 54, "gold_block")
    k.fill(63, ty, 53, 64, ty, 54, "gold_block")
    for x in (tx1 + 1, tx2 - 1):
        _hang(k, x, ty + 4, 53); _hang(k, x, ty + 4, 54)
    _ruin_mix(k, cx1, 1, cz1, cx2, ty + 7, cz2, 0.35)
    # vines down the pyramid faces
    for _ in range(140):
        t = r.randint(0, 3)
        i = 3 * t
        side = r.choice("nsew")
        if side in "ns":
            x = r.randint(cx1 + i, cx2 - i)
            z = cz1 + i - 1 if side == "n" else cz2 - i + 1
            att = "s" if side == "n" else "n"
        else:
            z = r.randint(cz1 + i, cz2 - i)
            x = cx1 + i - 1 if side == "w" else cx2 - i + 1
            att = "e" if side == "w" else "w"
        dx, dz = _DIR[att]
        ytop = TH + TH * t
        if k.a[x + dx, ytop, z + dz] and not k.a[x, ytop, z]:
            _vine(k, x, max(1, ytop - r.randint(1, 3)), ytop, z, att)
    k.reserve(cx1 - 2, cz1 - 9, cx2 + 2, cz2 + 9)
    # ---- A: ruined column plaza (west)
    ax, az = 24, 32
    k.disc(ax, az, 9, 0, "stone_bricks")
    _ruin_mix(k, ax - 10, 0, az - 10, ax + 10, 0, az + 10, 0.6)
    for i in range(10):
        ang = i * 2 * math.pi / 10 + 0.3
        px, pz = int(round(ax + 8.5 * math.cos(ang))), int(round(az + 8.5 * math.sin(ang)))
        h = r.choice([1, 2, 3, 4, 5, 5])
        k.fill(px, 1, pz, px, h, pz, "stone_bricks")
        k.set(px, h + 1, pz, "chiseled_stone_bricks") if h >= 4 else None
        if h <= 2 and r.random() < 0.7:                            # fallen drum beside it
            dx, dz = r.choice([(1, 0), (0, 1), (-1, 0), (0, -1)])
            k.fill(px + dx, 1, pz + dz, px + 2 * dx, 1, pz + 2 * dz, "mossy_stone_bricks")
    k.fill(ax - 1, 1, az - 12, ax + 1, 3, az - 12, "mossy_stone_bricks")   # broken gate at the north edge
    _ruin_mix(k, ax - 12, 1, az - 12, ax + 12, 6, az + 12, 0.6)
    k.reserve(ax - 11, az - 12, ax + 11, az + 11)
    # ---- B: walled shrine courtyard (east)
    bx, bz = 104, 33
    k.paint(bx - 9, bz - 9, bx + 9, bz + 9, "stone_bricks")
    _ruin_mix(k, bx - 9, 0, bz - 9, bx + 9, 0, bz + 9, 0.5)
    k.wall_line(bx - 10, bz - 10, bx + 10, bz - 10, 2, "mossy_stone_bricks", gaps=(4, 15))
    k.wall_line(bx - 10, bz + 10, bx + 10, bz + 10, 2, "mossy_stone_bricks", gaps=(3, 9, 16))
    k.wall_line(bx - 10, bz - 10, bx - 10, bz + 10, 2, "mossy_stone_bricks", gaps=(5, 13))
    k.wall_line(bx + 10, bz - 10, bx + 10, bz + 10, 2, "mossy_stone_bricks", gaps=(9,))
    for x in range(bx - 10, bx + 11):
        for z in (bz - 10, bz + 10):
            if k.a[x, 2, z] and r.random() < 0.3:
                k.set(x, 2, z, 0)
    k.fill(bx - 2, 1, bz - 8, bx + 2, 1, bz - 6, "chiseled_stone_bricks")   # the shrine at the back
    k.fill(bx - 1, 2, bz - 8, bx + 1, 3, bz - 7, "mossy_stone_bricks")
    k.set(bx, 4, bz - 8, "gold_block")
    for x in (bx - 3, bx + 3):
        k.fill(x, 1, bz - 7, x, 3, bz - 7, "chiseled_stone_bricks"); k.set(x, 4, bz - 7, "lantern")
    _ruin_mix(k, bx - 10, 1, bz - 10, bx + 10, 3, bz + 10, 0.5)
    k.reserve(bx - 11, bz - 11, bx + 11, bz + 11)
    # ---- clearings (kept free of trees; room for the terrain gimmicks)
    for x, z in ((14, 60), (113, 62), (40, 77), (88, 75), (30, 103), (97, 101), (64, 22), (14, 24), (114, 24)):
        k.disc(x, z, 4, 0, "coarse_dirt")
        k.reserve(x - 5, z - 5, x + 5, z + 5)
    # ---- small shrines and broken walls
    def shrine(x, z):
        k.fill(x, 1, z, x + 4, 1, z + 4, "stone_bricks")
        k.fill(x + 1, 2, z + 1, x + 3, 2, z + 3, "mossy_stone_bricks")
        k.fill(x + 2, 3, z + 2, x + 2, 4, z + 2, "chiseled_stone_bricks")
        for px, pz in ((x, z), (x + 4, z), (x, z + 4), (x + 4, z + 4)):
            k.fill(px, 2, pz, px, 3, pz, "mossy_stone_brick_wall")
        _ruin_mix(k, x, 1, z, x + 4, 4, z + 4, 0.5)
    for x, z in ((30, 66), (93, 66), (14, 104), (44, 106), (80, 104), (108, 108), (40, 18), (84, 18)):
        if k.free(x, z, x + 4, z + 4, 1):
            shrine(x, z)
            k.reserve(x, z, x + 4, z + 4, 1)

    def broken_wall(x, z):
        ln = r.randint(4, 7)
        along = r.random() < 0.5
        for i in range(ln):
            h = r.choice([1, 2, 2, 3])
            px, pz = (x + i, z) if along else (x, z + i)
            k.fill(px, 1, pz, px, h, pz, r.choice(_RUIN))
    k.scatter(16, broken_wall, 8, 16, n - 9, 112, 7, 7, 2)
    # ---- trees, bushes, ground plants
    def jtree(x, z, h, big=False):
        w = 2 if big else 1
        k.fill(x, 1, z, x + w - 1, h, z + w - 1, "jungle_log")
        cx, cz = x + (w - 1) / 2, z + (w - 1) / 2
        rad = 4 if big else 3
        k.disc(cx, cz, rad, h - 1, "jungle_leaves")
        k.disc(cx, cz, rad, h, "jungle_leaves")
        k.disc(cx, cz, rad - 1.5, h + 1, "jungle_leaves")
        k.disc(cx, cz, rad - 2.5, h + 2, "jungle_leaves")
        k.fill(x, 1, z, x + w - 1, h, z + w - 1, "jungle_log")
        if big:                                                     # buttress roots
            for dx, dz in ((-1, 0), (2, 1), (0, 2), (1, -1)):
                k.set(x + dx, 1, z + dz, k.b("jungle_wood"))
        for _ in range(10 if big else 5):                           # vines hanging from the canopy edge
            ang = r.random() * 2 * math.pi
            vx, vz = int(round(cx + rad * math.cos(ang))), int(round(cz + rad * math.sin(ang)))
            if 0 < vx < n - 1 and 0 < vz < n - 1 and k.name(vx, h - 1, vz) == "jungle_leaves" and not k.a[vx, h - 2, vz]:
                k.set(vx, h - 2, vz, k.b("vine", up="true"))
    k.scatter(11, lambda x, z: jtree(x, z, r.randint(12, 15), True), 6, 16, n - 8, 110, 2, 2, 4)
    k.scatter(60, lambda x, z: jtree(x, z, r.randint(6, 9)), 4, 16, n - 5, 111, 1, 1, 3)
    k.scatter(80, lambda x, z: k.bush(x, z, r.choice(["jungle_leaves", "oak_leaves", "azalea_leaves"]), 1), 3, 15, n - 4, 112, 2, 2, 1)
    for x in range(2, n - 2):
        for z in range(2, n - 2):
            if k.name(x, 0, z) in ("grass_block", "podzol", "moss_block") and not k.a[x, 1, z] and r.random() < 0.09:
                k.set(x, 1, z, r.choice(["fern", "short_grass", "short_grass"]))
    # vines on big trunks
    for x in range(2, n - 2):
        for z in range(2, n - 2):
            if k.name(x, 5, z) == "jungle_log" and r.random() < 0.5:
                for side, (dx, dz) in _DIR.items():
                    if not k.a[x - dx, 5, z - dz] and r.random() < 0.5:
                        _vine(k, x - dx, r.randint(2, 4), 6, z - dz, side)
    return {"site": {"a": (ax, az), "b": (bx, bz + 1)}, "accent": "gold_block"}


# ====================================================================================================== neon
_NEON = ["magenta_stained_glass", "pink_stained_glass", "cyan_stained_glass", "light_blue_stained_glass",
         "purple_stained_glass", "red_stained_glass", "orange_stained_glass", "yellow_stained_glass"]
_NEON_C = ["magenta_concrete", "pink_concrete", "cyan_concrete", "light_blue_concrete", "purple_concrete", "red_concrete",
           "orange_concrete", "yellow_concrete"]
_GLOW = ["ochre_froglight", "verdant_froglight", "pearlescent_froglight", "glowstone"]
_FACADE = ["black_concrete", "gray_concrete", "cyan_terracotta", "gray_terracotta", "black_terracotta", "blackstone",
           "polished_deepslate", "deepslate_tiles", "blue_terracotta", "purple_terracotta", "light_gray_terracotta"]


def _neon_building(k, x1, z1, x2, z2, h, shop=False):
    r = k.r
    wall = r.choice(_FACADE)
    k.fill(x1, 1, z1, x2, h, z2, wall)
    trim = r.choice(["polished_blackstone", "smooth_stone", "polished_andesite", "dark_prismarine"])
    k.fill(x1, h + 1, z1, x2, h + 1, z2, trim)
    k.air(x1 + 1, h + 1, z1 + 1, x2 - 1, h + 1, z2 - 1) if x2 - x1 >= 2 and z2 - z1 >= 2 else None
    # windows: one row per floor (every 4), lit or dark
    lit = r.choice(_NEON + ["yellow_stained_glass", "light_gray_stained_glass"])
    for y in range(6 if shop else 2, h - 1, 4):
        for x in range(x1 + 1, x2, 2):
            for z in (z1, z2):
                k.fill(x, y, z, x, y + 1, z, lit if r.random() < 0.5 else "black_stained_glass")
        for z in range(z1 + 1, z2, 2):
            for x in (x1, x2):
                k.fill(x, y, z, x, y + 1, z, lit if r.random() < 0.5 else "black_stained_glass")
    # roof clutter: AC units, tanks, antennas
    for _ in range(max(1, (x2 - x1) * (z2 - z1) // 30)):
        rx, rz = r.randint(x1 + 1, max(x1 + 1, x2 - 1)), r.randint(z1 + 1, max(z1 + 1, z2 - 1))
        t = r.random()
        if t < 0.4:
            k.set(rx, h + 1, rz, "iron_block")
        elif t < 0.7:
            k.fill(rx, h + 1, rz, rx, h + 2, rz, "barrel")
        elif h <= 20:
            k.fill(rx, h + 1, rz, rx, h + 4, rz, "iron_bars")
            k.set(rx, h + 5, rz, "lightning_rod")
    if shop:                                                         # walk-through shop on the ground floor
        k.air(x1 + 1, 1, z1 + 1, x2 - 1, 3, z2 - 1)
        k.paint(x1 + 1, z1 + 1, x2 - 1, z2 - 1, r.choice(["white_concrete", "polished_diorite", "cyan_terracotta"]))
        if x2 - x1 >= z2 - z1:
            k.door(x1, z1, x2, z2, "w", w=2); k.door(x1, z1, x2, z2, "e", w=2)
            k.fill(x1 + 2, 1, z1 + 1, x2 - 2, 1, z1 + 1, "dark_oak_planks")
            k.fill(x1 + 2, 1, z2 - 1, x2 - 2, 2, z2 - 1, r.choice(["bookshelf", "barrel", "white_concrete"]))
        else:
            k.door(x1, z1, x2, z2, "n", w=2); k.door(x1, z1, x2, z2, "s", w=2)
            k.fill(x1 + 1, 1, z1 + 2, x1 + 1, 1, z2 - 2, "dark_oak_planks")
            k.fill(x2 - 1, 1, z1 + 2, x2 - 1, 2, z2 - 2, r.choice(["bookshelf", "barrel", "white_concrete"]))
        k.fill(x1, 4, z1, x2, 4, z2, r.choice(_NEON_C))              # neon band over the shop front
    k.reserve(x1, z1, x2, z2)


def _neon_signs(k, x1, z1, x2, z2, h):
    """Vertical signs sticking out of the walls (y 4 ..) and flat sign boards."""
    r = k.r
    for _ in range(r.randint(1, 3)):
        side = r.choice("nsew")
        col = r.choice(_NEON)
        glow = r.choice(_GLOW)
        top = min(h - 1, r.randint(8, 14))
        if side in "ns":
            x = r.randint(x1 + 1, x2 - 1); z = z1 - 1 if side == "n" else z2 + 1
        else:
            z = r.randint(z1 + 1, z2 - 1); x = x1 - 1 if side == "w" else x2 + 1
        if not (1 <= x < k.n - 1 and 1 <= z < k.n - 1) or top < 5:
            continue
        if k.a[x, 4:top + 1, z].any():
            continue
        k.fill(x, 4, z, x, top, z, col)
        for y in range(5, top, 3):
            k.set(x, y, z, glow)
    if r.random() < 0.6 and h >= 8:                                  # board on a long wall
        side = r.choice("ns" if x2 - x1 >= z2 - z1 else "ew")
        col = r.choice(_NEON_C)
        y = r.randint(5, min(h - 2, 10))
        if side in "ns":
            z = z1 if side == "n" else z2
            k.fill(x1 + 1, y, z, x2 - 1, y + 1, z, col)
            for x in range(x1 + 1, x2, 2):
                k.set(x, y, z, r.choice(_GLOW))
        else:
            x = x1 if side == "w" else x2
            k.fill(x, y, z1 + 1, x, y + 1, z2 - 1, col)
            for z in range(z1 + 1, z2, 2):
                k.set(x, y, z, r.choice(_GLOW))


def _footbridge(k, x1, x2, z, deck="polished_blackstone", y=6):
    """Footbridge over a north-south street x1..x2 at z..z+2 (deck y), stairs down along both street edges."""
    k.air(x1, y, z - 1, x2, y + 3, z + 3)
    k.fill(x1, y, z, x2, y, z + 2, deck)
    k.fill(x1 + 1, y + 1, z - 1, x2 - 1, y + 1, z - 1, "iron_bars"); k.fill(x1 + 1, y + 1, z + 3, x2 - 1, y + 1, z + 3, "iron_bars")
    k.fill(x1 + 1, y, z - 1, x2 - 1, y, z - 1, "cyan_stained_glass"); k.fill(x1 + 1, y, z + 3, x2 - 1, y, z + 3, "magenta_stained_glass")
    k.set(x1, y, z + 3, deck)
    _ramp(k, x1, z + 3 + y, "n", y, 1, "polished_blackstone_stairs", "polished_blackstone_bricks")
    k.set(x2, y, z - 1, deck)
    _ramp(k, x2, z - 1 - y, "s", y, 1, "polished_blackstone_stairs", "polished_blackstone_bricks")
    for x in range(x1 + 1, x2, 2):
        _hang(k, x, y - 1, z + 1)


@design("neon")
def neon(k):
    """Neon Alley: a dense cyberpunk night city. Three north-south streets (the middle one breaks at a plaza with a
    neon pylon and a noodle bar), jogging cross streets, and blocks cut into tall narrow towers by 1-3 wide alleys.
    Glowing signs on every wall, walk-through shops, footbridges at y 6 with stairs, vending machines, puddles.
    A = a parking lot (west), B = a neon market square under a billboard (east)."""
    n, r = k.n, k.r
    k.ground("gray_concrete", ["polished_andesite", "cyan_terracotta"], patches=30, rmin=1, rmax=3)
    k.border(6, "polished_blackstone_bricks")
    # ---- streets and squares (floor only; everything else becomes blocks)
    streets = [(1, 1, n - 2, 13), (1, 114, n - 2, n - 2),                      # station square / market street (spawns)
               (26, 14, 30, 113), (97, 14, 101, 113),                          # west / east street
               (61, 14, 66, 56), (61, 72, 66, 113), (50, 57, 77, 71),          # middle street + plaza
               (1, 38, 60, 41), (67, 44, n - 2, 47),                           # cross streets (jog at the middle)
               (1, 88, 60, 91), (67, 84, n - 2, 87)]
    for x1, z1, x2, z2 in streets:
        k.paint(x1, z1, x2, z2, "black_concrete")
        k.reserve(x1, z1, x2, z2)
    for x in range(4, n - 4, 6):                                                # lane dashes
        for z in (39, 45, 89, 85):
            if k.name(x, 0, z) == "black_concrete":
                k.paint(x, z, x + 2, z, "white_concrete")
    for x1, x2 in ((28, 28), (63, 64), (99, 99)):
        for z in range(16, 112, 6):
            if k.name(x1, 0, z) == "black_concrete":
                k.paint(x1, z, x2, z + 2, "yellow_concrete")
    k.paint(1, 1, n - 2, 13, "polished_andesite"); k.paint(1, 114, n - 2, n - 2, "gray_concrete")
    for x in range(3, n - 3, 8):
        k.paint(x, 1, x, 13, "cyan_terracotta"); k.paint(x, 114, x, n - 2, "black_concrete")
    # ---- A: parking lot, B: market square
    ax, az = 14, 28
    k.paint(4, 18, 24, 35, "gray_concrete")
    for x in range(5, 24, 4):
        k.paint(x, 18, x, 21, "yellow_concrete"); k.paint(x, 32, x, 35, "yellow_concrete")
    k.reserve(3, 17, 25, 37)
    bx, bz = 113, 29
    k.paint(103, 17, 124, 42, "polished_andesite")
    for x in range(104, 124, 3):
        k.paint(x, 17, x, 42, "pink_terracotta")
    k.reserve(102, 15, 125, 43)
    # ---- blocks: cut into lots by alleys, a building on each lot
    blocks = [(1, 14, 25, 37), (31, 14, 60, 37), (1, 42, 25, 87), (31, 42, 49, 87), (50, 42, 60, 56), (50, 72, 60, 87),
              (1, 92, 25, 113), (31, 92, 60, 113),
              (67, 14, 96, 43), (102, 14, 126, 43), (67, 48, 77, 56), (67, 72, 77, 83), (78, 48, 96, 83), (102, 48, 126, 83),
              (67, 88, 96, 113), (102, 88, 126, 113)]
    lots = []

    def split(x1, z1, x2, z2, depth=0):
        w, d = x2 - x1 + 1, z2 - z1 + 1
        lim = r.randint(8, 13)
        if (w <= lim and d <= lim) or depth > 6 or max(w, d) < 11:
            lots.append((x1, z1, x2, z2))
            return
        aw = r.choice([1, 2, 2, 3, 3])
        if max(w, d) < 9 + aw:
            lots.append((x1, z1, x2, z2))
            return
        if w >= d:
            c = r.randint(x1 + 4, x2 - 4 - aw)
            split(x1, z1, c, z2, depth + 1); split(c + aw + 1, z1, x2, z2, depth + 1)
        else:
            c = r.randint(z1 + 4, z2 - 4 - aw)
            split(x1, z1, x2, c, depth + 1); split(x1, c + aw + 1, x2, z2, depth + 1)
    for b in blocks:
        split(*b)
    built = []
    for x1, z1, x2, z2 in lots:
        x1, z1 = max(x1, 1), max(z1, 1)
        x2, z2 = min(x2, n - 2), min(z2, n - 2)
        if x2 - x1 < 2 or z2 - z1 < 2:
            continue
        if not k.free(x1, z1, x2, z2) and k.occ[x1:x2 + 1, z1:z2 + 1].mean() > 0.3:
            continue
        # trim the part over reserved squares
        if k.occ[x1:x2 + 1, z1:z2 + 1].any():
            continue
        if r.random() < 0.08:                                         # small backyard: crates and a dumpster
            k.crates(x1 + 1, z1 + 1, "barrel")
            continue
        h = r.choice([7, 8, 9, 11, 13, 15, 17, 19, 22, 25])
        shop = (x2 - x1 >= 5 and z2 - z1 >= 5 and r.random() < 0.4)
        _neon_building(k, x1, z1, x2, z2, h, shop)
        built.append((x1, z1, x2, z2, h))
    for x1, z1, x2, z2, h in built:
        _neon_signs(k, x1, z1, x2, z2, h)
    # roof ladders on a few low buildings
    for x1, z1, x2, z2, h in built:
        if h <= 9 and r.random() < 0.5:
            for x, z, f, chk in ((x1 - 1, (z1 + z2) // 2, "w", (x1 - 1, (z1 + z2) // 2)), (x2 + 1, (z1 + z2) // 2, "e", (x2 + 1, (z1 + z2) // 2))):
                wx = x + (1 if f == "w" else -1)
                if 1 <= x < n - 1 and not k.a[x, 1:h + 2, z].any() and k.a[x, 0, z] and k.a[wx, 1:h + 1, z].all() \
                        and k.name(wx, 2, z) not in ("black_stained_glass",) and "glass" not in k.name(wx, 2, z):
                    k.ladder(x, z, 1, h + 1, f)
                    break
    # ---- the plaza: neon pylon + noodle bar
    k.paint(50, 57, 77, 71, "polished_deepslate")
    for x in range(51, 77, 3):
        k.paint(x, 57, x, 71, "purple_terracotta")
    px, pz = 63, 63
    k.fill(px, 1, pz, px + 1, 24, pz + 1, "black_concrete")
    for y in range(3, 24):
        c = _NEON[(y // 3) % len(_NEON)]
        k.fill(px - 1, y, pz, px - 1, y, pz + 1, c); k.fill(px + 2, y, pz, px + 2, y, pz + 1, c)
        k.fill(px, y, pz - 1, px + 1, y, pz - 1, _NEON[(y // 3 + 3) % len(_NEON)])
        k.fill(px, y, pz + 2, px + 1, y, pz + 2, _NEON[(y // 3 + 3) % len(_NEON)])
    for y in (8, 16, 23):
        k.fill(px - 2, y, pz - 2, px + 3, y, pz + 3, "pearlescent_froglight")
        k.air(px - 1, y, pz - 1, px + 2, y, pz + 2); k.fill(px, y, pz, px + 1, y, pz + 1, "black_concrete")
    k.fill(px, 25, pz, px + 1, 26, pz + 1, "magenta_stained_glass")
    # noodle bar: U counter around the pylon's south side, red awning, stools, hanging lanterns
    k.fill(59, 1, 66, 68, 1, 69, "dark_oak_planks")
    k.air(60, 1, 66, 67, 1, 68)
    k.fill(59, 2, 69, 68, 2, 69, "red_concrete")
    for x in (59, 68):
        k.fill(x, 2, 66, x, 4, 66, "dark_oak_fence")
    k.fill(59, 5, 64, 68, 5, 70, "red_wool"); k.fill(59, 5, 64, 68, 5, 64, "white_wool")
    for x in range(60, 68, 2):
        _hang(k, x, 4, 70)
        k.set(x, 1, 70, "dark_oak_slab")
    k.fill(60, 1, 66, 61, 2, 66, "barrel"); k.fill(66, 1, 66, 67, 1, 66, "smoker")
    k.reserve(57, 60, 70, 71)
    # benches and planters on the plaza
    for x, z in ((52, 59), (73, 59), (52, 69), (73, 69)):
        k.fill(x, 1, z, x + 1, 1, z, "polished_blackstone_slab")
    # ---- A: parked cars, B: market stalls and the billboard
    for x in (6, 14, 22):
        k.car(x - 1, 19, False, r.choice(["yellow_concrete", "black_concrete", "magenta_concrete"]))
    k.car(9, 32, False, "cyan_concrete")
    k.fill(4, 1, 17, 24, 1, 17, "polished_blackstone_bricks")
    k.fill(103, 1, 16, 124, 14, 16, "black_concrete")                # billboard wall at the back of B
    k.fill(104, 6, 16, 123, 13, 16, "magenta_concrete")
    k.fill(105, 7, 16, 122, 12, 16, "pink_stained_glass")
    for x in range(105, 123, 3):
        k.set(x, 9, 16, "pearlescent_froglight"); k.set(x + 1, 10, 16, "verdant_froglight")
    k.fill(103, 1, 15, 124, 15, 15, "polished_blackstone_bricks")
    for x, z in ((104, 24), (120, 24), (104, 36), (120, 36)):        # stalls with awnings
        k.fill(x, 1, z, x + 2, 1, z + 1, "spruce_planks")
        k.fill(x, 3, z, x + 2, 3, z + 1, r.choice(["cyan_wool", "magenta_wool", "orange_wool"]))
        k.fill(x, 2, z, x, 2, z, "spruce_fence"); k.fill(x + 2, 2, z + 1, x + 2, 2, z + 1, "spruce_fence")
        k.set(x, 2, z + 1, "spruce_fence"); k.set(x + 2, 2, z, "spruce_fence")
    # ---- footbridges over the streets (y 6) with stairs
    for x1, x2, z in ((26, 30, 22), (26, 30, 70), (61, 66, 26), (61, 66, 96), (97, 101, 62), (97, 101, 100)):
        _footbridge(k, x1, x2, z)
    # ---- street furniture: vending machines, cars, dumpsters, puddles
    def street_cell(x, z):
        return k.name(x, 0, z) == "black_concrete" and not k.a[x, 1:4, z].any()
    vm = 0
    for _ in range(4000):
        if vm >= 16:
            break
        x, z = r.randint(2, n - 3), r.randint(15, 112)
        if not street_cell(x, z):
            continue
        for dx, dz in _DIR.values():
            if k.a[x + dx, 2, z + dz] and k.a[x + dx, 0, z + dz] and k.name(x + dx, 0, z + dz) != "black_concrete":
                c = r.choice(["red_concrete", "blue_concrete", "white_concrete", "cyan_concrete"])
                k.set(x, 1, z, c); k.set(x, 2, z, r.choice(["light_blue_stained_glass", "glass", "pink_stained_glass"]))
                k.set(x, 3, z, r.choice(_GLOW))
                vm += 1
                break
    k.truck(27, 50, False, "orange_concrete", "white_concrete")      # food trucks break the long street views
    k.fill(27, 4, 52, 29, 4, 56, "pink_wool")
    k.truck(98, 76, False, "cyan_concrete", "white_concrete")
    k.fill(98, 4, 78, 100, 4, 82, "yellow_wool")
    k.reserve(26, 49, 30, 57); k.reserve(97, 75, 101, 83)
    for x1, z1, x2, z2 in ((20, 38, 50, 41), (75, 44, 120, 47), (97, 30, 101, 36), (61, 36, 66, 44), (61, 80, 66, 106), (26, 96, 30, 108),
                           (97, 70, 101, 80), (10, 88, 50, 91), (75, 84, 120, 87)):
        ax_ = x2 - x1 > z2 - z1
        for _ in range(200):
            x, z = r.randint(x1, x2), r.randint(z1, z2)
            if k.empty(x - 1, z - 1, x + (4 if ax_ else 2), z + (2 if ax_ else 4), 1, 6):
                k.car(x, z, ax_, r.choice(["yellow_concrete", "black_concrete", "white_concrete", "magenta_concrete"]))
                break
    for _ in range(40):
        x, z = r.randint(3, n - 4), r.randint(3, n - 4)
        if street_cell(x, z) or k.name(x, 0, z) in ("gray_concrete", "polished_andesite"):
            for dx in range(r.randint(1, 3)):
                for dz in range(r.randint(1, 2)):
                    if not k.a[x + dx, 1, z + dz] and k.a[x + dx, 0, z + dz]:
                        k.set(x + dx, 0, z + dz, "water")
    # low cover in the spawn squares
    for x in (20, 44, 84, 108):
        k.fill(x, 1, 10, x + 2, 1, 10, "polished_blackstone_bricks"); k.fill(x, 1, 117, x + 2, 1, 117, "polished_blackstone_bricks")
        k.fill(x + 1, 2, 10, x + 1, 2, 10, r.choice(_NEON)); k.fill(x + 1, 2, 117, x + 1, 2, 117, r.choice(_NEON))
    return {"site": {"a": (ax, az), "b": (bx, bz)}, "accent": "magenta_concrete"}


# ====================================================================================================== canyon
_STRATA = ["red_sandstone", "terracotta", "orange_terracotta", "red_terracotta", "terracotta", "yellow_terracotta",
           "white_terracotta", "red_sandstone", "brown_terracotta", "orange_terracotta", "light_gray_terracotta",
           "red_terracotta", "red_sandstone", "orange_terracotta", "terracotta", "red_terracotta", "white_terracotta"]


@design("canyon")
def canyon(k):
    """Canyon Rail: a red badlands canyon running north-south. Terraced, striped cliffs rise on both sides (rock-cut
    stairways up every terrace, a mine tunnel inside each cliff from the site bay to the south gorge). A double railway
    runs down the canyon floor with a stopped train (locomotive, boxcar to walk through, tanker, flatcar, caboose) as
    cover; a wooden trestle bridge crosses high over the gorge between the cliff terraces. A = the little station in
    the west bay, B = the water tower yard in the east bay."""
    import numpy as np
    n, r = k.n, k.r
    k.ground("coarse_dirt", ["packed_mud", "brown_terracotta", "red_sand", "dirt"], patches=90, rmin=1, rmax=4)
    p1, p2, p3, p4 = (r.random() * 6.28 for _ in range(4))

    def bump(z, c, w):
        return max(0.0, 1 - abs(z - c) / w) ** 0.7

    def ew(z):
        e = 30 + 3 * math.sin(z / 9 + p1) + 2 * math.sin(z / 4.3 + p2)
        e -= 15 * bump(z, 37, 17)                                    # west bay (station)
        e += 9 * bump(z, 66, 12)                                     # the gorge
        t = min(1.0, max(0.0, (18 - z) / 10, (z - 109) / 10))
        return e * (1 - t) + 6 * t

    def ee(z):
        e = 97 + 3 * math.sin(z / 8 + p3) + 2 * math.sin(z / 4.7 + p4)
        e += 14 * bump(z, 37, 17)                                    # east bay (water tower)
        e -= 9 * bump(z, 66, 12)
        t = min(1.0, max(0.0, (18 - z) / 10, (z - 109) / 10))
        return e * (1 - t) + 121 * t
    EW = [int(round(ew(z))) for z in range(n)]
    EE = [int(round(ee(z))) for z in range(n)]
    H = np.zeros((n, n), dtype=np.int32)
    for z in range(n):
        for x in range(n):
            d = EW[z] - x if x <= EW[z] else (x - EE[z] if x >= EE[z] else -1)
            if d >= 0:
                H[x, z] = min(15, 3 * (1 + d // 4))
    stairs = {}
    # rock-cut stairways: 2 wide, from the canyon floor up to the top
    for side, z0 in (("w", 27), ("w", 58), ("w", 95), ("e", 31), ("e", 72), ("e", 92)):
        for zz in (z0, z0 + 1):
            edge = EW[zz] if side == "w" else EE[zz]
            top = H[0, zz] if side == "w" else H[n - 1, zz]
            dd = 0
            while True:
                x = edge - dd if side == "w" else edge + dd
                if not (1 <= x <= n - 2):
                    break
                want = min(dd + 1, top)
                if want >= top and H[x, zz] >= top:
                    break
                if want > (H[x + (1 if side == "w" else -1), zz] if dd else 0) or dd == 0:
                    stairs[(x, zz)] = "w" if side == "w" else "e"
                H[x, zz] = want
                dd += 1
    # build the rock with coloured strata, red sand on the terraces
    for y in range(1, 16):
        m = H >= y
        k.a[:, y, :][m] = k.b(_STRATA[y])
    tops = {3: k.b("red_sand"), 6: k.b("orange_terracotta"), 9: k.b("red_sand"), 12: k.b("orange_terracotta"), 15: k.b("red_sand")}
    xs, zs = np.nonzero(H > 0)
    for x, z in zip(xs.tolist(), zs.tolist()):
        h = int(H[x, z])
        if (x, z) in stairs:
            k.set(x, h, z, k.b("red_sandstone_stairs", facing=_FACE[stairs[(x, z)]]))
        else:
            k.a[x, h, z] = tops.get(h, tops[3]) if r.random() < 0.85 else k.b("terracotta")
            if r.random() < 0.05 and h < 15:
                k.set(x, h + 1, z, "dead_bush")
    k.occ[H > 0] = True
    # border: a rim above the cliff tops, rock walls at the canyon mouths
    for x in range(n):
        for z in (0, n - 1):
            k.fill(x, 1, z, x, max(4, int(H[x, z]) + 2), z, _STRATA[(x // 5) % len(_STRATA)])
    for z in range(n):
        for x in (0, n - 1):
            k.fill(x, 1, z, x, max(4, int(H[x, z]) + 2), z, "red_sandstone")
    # ---- railway (two tracks along z)
    T1, T2 = 60, 66
    for tx in (T1, T2):
        k.paint(tx - 2, 1, tx + 2, n - 2, "gravel")
        for z in range(1, n - 1, 2):
            k.paint(tx - 1, z, tx + 1, z, "spruce_planks")
        k.fill(tx, 1, 1, tx, 1, n - 2, "rail")
    for z in (1, n - 2):                                             # buffer stops
        for tx in (T1, T2):
            k.fill(tx - 1, 1, z, tx + 1, 2, z, "spruce_planks"); k.set(tx, 2, z, "red_concrete")
    k.reserve(T1 - 2, 1, T2 + 2, n - 2)
    # ---- the stopped train on track 1 (north end = locomotive)
    x1, x2 = T1 - 1, T1 + 1

    def wheels(z1, z2):
        k.fill(x1, 1, z1, x2, 1, z2, "black_concrete")
        for z in range(z1 + 1, z2, 3):
            k.fill(x1, 1, z, x2, 1, z, "air"); k.set(T1, 1, z, "rail")
    # locomotive z 40..52
    wheels(40, 52)
    k.fill(x1, 2, 40, x2, 4, 48, "black_concrete")
    k.fill(x1, 2, 40, x2, 2, 48, "coal_block")
    k.fill(T1, 5, 42, T1, 7, 42, "black_concrete")
    k.set(T1, 4, 39, "glowstone")
    _stair(k, x1, 1, 39, "s", "polished_blackstone_stairs"); _stair(k, T1, 1, 39, "s", "polished_blackstone_stairs"); _stair(k, x2, 1, 39, "s", "polished_blackstone_stairs")
    k.fill(x1, 2, 49, x2, 5, 52, "red_concrete")                     # cab
    k.air(T1, 2, 50, T1, 4, 51)
    k.fill(x1, 3, 50, x1, 3, 51, "glass_pane"); k.fill(x2, 3, 50, x2, 3, 51, "glass_pane")
    k.fill(x1 - 1, 6, 48, x2 + 1, 6, 53, "black_concrete")
    k.fill(x1, 5, 44, x2, 5, 46, "gold_block")
    # boxcar z 54..65 (walk-through doors on both sides)
    wheels(54, 65)
    k.fill(x1, 2, 54, x2, 5, 65, "red_terracotta")
    k.air(T1, 2, 55, T1, 4, 64)
    k.fill(T1, 1, 54, T1, 1, 65, "dark_oak_planks")
    for xx in (x1, x2):
        k.air(xx, 2, 58, xx, 4, 61)
    k.fill(x1, 6, 54, x2, 6, 65, "dark_oak_slab")
    # tanker z 67..77
    wheels(67, 77)
    k.fill(x1, 2, 67, x2, 4, 77, "light_gray_concrete")
    k.fill(x1, 2, 67, x2, 2, 67, "gray_concrete"); k.fill(x1, 2, 77, x2, 2, 77, "gray_concrete")
    k.fill(T1, 5, 68, T1, 5, 76, "light_gray_concrete"); k.set(T1, 6, 72, "iron_block")
    # flatcar with timber z 79..89
    wheels(79, 89)
    k.fill(x1, 2, 79, x2, 2, 89, "spruce_planks")
    k.fill(x1, 3, 80, x2, 4, 84, k.b("stripped_spruce_log", axis="z"))
    k.fill(x1, 3, 86, x2, 3, 88, "barrel")
    # caboose z 91..97
    wheels(91, 97)
    k.fill(x1, 2, 91, x2, 5, 97, "red_concrete")
    k.air(T1, 2, 92, T1, 4, 96)
    for xx in (x1, x2):
        k.fill(xx, 3, 93, xx, 3, 95, "glass_pane"); k.air(xx, 2, 92, xx, 4, 92)
    k.fill(x1, 6, 93, x2, 7, 95, "red_concrete"); k.fill(x1, 7, 94, x2, 7, 94, "glass")
    k.fill(x1 - 1, 6, 91, x2 + 1, 6, 97, "dark_oak_slab"); k.fill(x1, 6, 93, x2, 7, 95, "red_concrete")
    # a handcar and a hopper on track 2
    k.fill(T2 - 1, 1, 30, T2 + 1, 1, 32, "spruce_planks"); k.set(T2, 2, 31, "iron_bars")
    k.fill(T2 - 1, 1, 102, T2 + 1, 3, 106, "brown_terracotta"); k.air(T2, 3, 103, T2, 3, 105)
    # ---- trestle bridge over the gorge (deck y 9, rails on top)
    zb = 66
    dy = 9
    xa, xb = EW[zb] - 9, EE[zb] + 9
    k.air(xa, dy + 1, zb - 2, xb, dy + 4, zb + 2)
    k.fill(xa, dy, zb - 1, xb, dy, zb + 1, "spruce_planks")
    k.fill(xa, dy + 1, zb, xb, dy + 1, zb, k.b("rail", shape="east_west"))
    for x in range(xa, xb + 1):
        for zz in (zb - 2, zb + 2):
            if H[x, zz] <= dy and x % 5:
                k.set(x, dy + 1, zz, "spruce_fence")
            if H[x, zz] < dy:
                k.set(x, dy, zz, k.b("spruce_slab", type="top"))
    for x in range(xa + 3, xb - 2, 5):
        if T1 - 3 <= x <= T2 + 3:
            continue
        base = int(H[x, zb])
        if base >= dy - 1:
            continue
        for zz in (zb - 2, zb + 2):
            k.fill(x, base + 1, zz, x, dy - 1, zz, "stripped_spruce_log")
        for y in range(base + 4, dy, 4):
            k.fill(x, y, zb - 1, x, y, zb + 1, k.b("spruce_log", axis="z"))
        k.fill(x, dy - 1, zb - 2, x, dy - 1, zb + 2, k.b("spruce_log", axis="z"))
    # long beams over the tracks
    k.fill(T1 - 3, dy - 1, zb - 1, T2 + 3, dy - 1, zb + 1, k.b("dark_oak_log", axis="x"))
    for x in (T1 - 3, T2 + 3):
        k.fill(x, 1, zb - 2, x, dy - 2, zb - 2, "dark_oak_log"); k.fill(x, 1, zb + 2, x, dy - 2, zb + 2, "dark_oak_log")
    # ---- the station (west bay) : platform, canopy, ticket office
    px1, px2 = T1 - 9, T1 - 3                                         # platform 1 high
    k.fill(px1, 1, 24, px2, 1, 52, "smooth_sandstone")
    k.fill(px2, 1, 24, px2, 1, 52, "yellow_terracotta")
    for x in range(px1, px2 + 1):
        _stair(k, x, 1, 53, "n", "sandstone_stairs"); _stair(k, x, 1, 23, "s", "sandstone_stairs")
    for z in range(26, 52, 6):
        k.fill(px1 + 1, 2, z, px1 + 1, 4, z, "spruce_fence"); k.fill(px2 - 1, 2, z, px2 - 1, 4, z, "spruce_fence")
    k.fill(px1, 5, 25, px2, 5, 51, "dark_oak_slab")
    for z in range(29, 50, 6):
        k.fill(px1 + 3, 2, z, px1 + 4, 2, z, k.b("spruce_stairs", facing="west"))
    ox1, oz1, ox2, oz2 = px1 - 9, 29, px1 - 2, 39
    k.box(ox1, 1, oz1, ox2, 4, oz2, "spruce_planks", roof="dark_oak_planks")
    for x, z in ((ox1, oz1), (ox2, oz1), (ox1, oz2), (ox2, oz2)):
        k.fill(x, 1, z, x, 4, z, "stripped_dark_oak_log")
    k.door(ox1, oz1, ox2, oz2, "e", w=2); k.door(ox1, oz1, ox2, oz2, "w", w=2); k.door(ox1, oz1, ox2, oz2, "n", w=2)
    k.windows(ox1, oz1, ox2, oz2, 2, 1, 3, "glass_pane")
    k.roof_pitched(ox1, oz1, ox2, oz2, 5, "dark_oak_stairs", "spruce_planks")
    k.fill(ox1 + 2, 1, oz1 + 4, ox2 - 2, 1, oz1 + 4, "spruce_planks")         # ticket counter
    k.reserve(ox1 - 1, oz1 - 1, px2, 53)
    ax, az = ox1 - 8, 41
    # ---- water tower yard (east bay)
    wx, wz = T2 + 30, 30
    for dx, dz in ((-3, -3), (3, -3), (-3, 3), (3, 3)):
        k.fill(wx + dx, 1, wz + dz, wx + dx, 8, wz + dz, "stripped_spruce_log")
    k.fill(wx - 3, 5, wz - 3, wx + 3, 5, wz - 3, k.b("spruce_log", axis="x")); k.fill(wx - 3, 5, wz + 3, wx + 3, 5, wz + 3, k.b("spruce_log", axis="x"))
    k.disc(wx, wz, 4, 9, "spruce_planks")
    for y in range(10, 15):
        k.ring(wx, wz, 2.6, 3.6, y, y, "spruce_planks")
    k.disc(wx, wz, 3, 14, "spruce_planks")
    k.disc(wx, wz, 2, 15, "dark_oak_slab"); k.set(wx, 16, wz, "dark_oak_planks")
    for y in (11, 13):
        k.ring(wx, wz, 3.4, 3.9, y, y, "iron_block")
    k.disc(wx, wz, 2, 10, "spruce_planks")
    k.fill(wx + 4, 9, wz, wx + 6, 9, wz, "spruce_planks"); k.fill(wx + 6, 1, wz, wx + 6, 8, wz, "spruce_fence")
    k.reserve(wx - 4, wz - 4, wx + 6, wz + 4)
    bx, bz = wx - 6, 44
    # tool shed + crates in the yard
    k.box(wx + 4, 1, 40, wx + 9, 3, 45, "spruce_planks", roof="dark_oak_slab")
    k.door(wx + 4, 40, wx + 9, 45, "w", w=2); k.door(wx + 4, 40, wx + 9, 45, "n", w=1)
    k.reserve(wx + 3, 39, wx + 10, 46)
    # ---- mine tunnels: from each bay into the cliff and south to the gorge
    def tunnel(pts):
        for (xa_, za_), (xb_, zb_) in zip(pts, pts[1:]):
            xl, xh = sorted((xa_, xb_)); zl, zh = sorted((za_, zb_))
            k.air(xl - 1, 1, zl - 1, xh + 1, 3, zh + 1)
            k.paint(xl - 1, zl - 1, xh + 1, zh + 1, "packed_mud")
            along_x = xh - xl > zh - zl
            for i in range(0, max(xh - xl, zh - zl) + 1, 4):
                cx, cz = (xl + i, zl) if along_x else (xl, zl + i)
                if along_x:
                    for zz in (cz - 2, cz + 2):
                        if k.a[cx, 4, zz]:
                            k.fill(cx, 1, zz, cx, 3, zz, "oak_log")
                    k.fill(cx, 4, cz - 1, cx, 4, cz + 1, k.b("oak_log", axis="z")) if k.a[cx, 4, cz] else None
                else:
                    for xx in (cx - 2, cx + 2):
                        if k.a[xx, 4, cz]:
                            k.fill(xx, 1, cz, xx, 3, cz, "oak_log")
                    k.fill(cx - 1, 4, cz, cx + 1, 4, cz, k.b("oak_log", axis="x")) if k.a[cx, 4, cz] else None
                if k.a[cx, 4, cz]:
                    _hang(k, cx, 3, cz)
    tunnel([(EW[37] + 1, 37), (9, 37), (9, 84), (EW[84] + 1, 84)])
    tunnel([(EE[37] - 1, 37), (118, 37), (118, 84), (EE[84] - 1, 84)])
    for z in (37, 84):                                                # timber portals
        for x in (EW[z], EE[z]):
            if k.a[x, 4, z]:
                k.fill(x, 1, z - 2, x, 3, z - 2, "oak_log"); k.fill(x, 1, z + 2, x, 3, z + 2, "oak_log")
                k.fill(x, 4, z - 2, x, 4, z + 2, k.b("oak_log", axis="z"))
    # ---- canyon floor cover: boulders, crates, signal posts, dead bushes
    def boulder(x, z):
        rad = r.choice([1, 1, 2])
        k.rock(x, z, rad, r.choice(["red_sandstone", "terracotta", "orange_terracotta"]))
    k.reserve(ax - 5, az - 5, ax + 5, az + 5); k.reserve(bx - 5, bz - 5, bx + 5, bz + 5)

    def hoodoo(x, z):                                               # rock spire: striped column with a cap stone
        h = r.randint(5, 9)
        for y in range(1, h + 1):
            k.fill(x, y, z, x + 1, y, z + 1, _STRATA[y])
        k.fill(x - 1, 1, z - 1, x + 2, 1, z + 2, "red_sandstone")
        k.fill(x - 1, h + 1, z - 1, x + 2, h + 1, z + 2, "smooth_red_sandstone")
    k.scatter(9, hoodoo, 8, 16, n - 10, 110, 4, 4, 4)
    k.scatter(26, boulder, 4, 14, n - 5, 113, 4, 4, 2)
    k.scatter(12, lambda x, z: k.crates(x, z, r.choice(["barrel", "spruce_planks"])), 4, 14, n - 5, 113, 2, 2, 2)
    for x, z in ((T1 - 4, 20), (T2 + 4, 108), (T1 - 4, 104), (T2 + 4, 22)):
        k.fill(x, 1, z, x, 4, z, "iron_bars"); k.set(x, 5, z, "redstone_block")
    for x in range(2, n - 2):
        for z in range(2, n - 2):
            if H[x, z] == 0 and k.name(x, 0, z) in ("red_sand", "coarse_dirt", "dirt") and not k.a[x, 1, z] and r.random() < 0.02:
                k.set(x, 1, z, "dead_bush")
    # low cover at the canyon mouths (spawns)
    for x in (30, 48, 80, 96):
        k.fill(x, 1, 11, x + 1, 1, 11, "barrel"); k.fill(x, 1, 116, x + 1, 1, 116, "barrel")
    _clear_sites(k, ((ax, az), (bx, bz)))
    return {"site": {"a": (ax, az), "b": (bx, bz)}, "accent": "white_concrete"}


# ====================================================================================================== sakura
def _toro(k, x, z):
    """Stone lantern."""
    k.set(x, 1, z, "polished_andesite")
    k.set(x, 2, z, "andesite_wall")
    k.set(x, 3, z, "lantern")
    k.fill(x - 1, 4, z - 1, x + 1, 4, z + 1, "stone_brick_slab")
    k.set(x, 4, z, "stone_bricks")


def _plaster_wall(k, x1, z1, x2, z2, gaps=(), h=3):
    k.wall_line(x1, z1, x2, z2, h, "white_concrete", gaps=gaps)
    along_x = abs(x2 - x1) >= abs(z2 - z1)
    for i in range(abs(x2 - x1) + 1 if along_x else abs(z2 - z1) + 1):
        x, z = (min(x1, x2) + i, z1) if along_x else (x1, min(z1, z2) + i)
        if k.a[x, h, z]:
            k.set(x, h + 1, z, "deepslate_tile_slab")
            k.set(x, 1, z, "stone_bricks")
            if i % 6 == 0:
                k.fill(x, 1, z, x, h, z, "dark_oak_log")
    k.reserve(min(x1, x2), min(z1, z2), max(x1, x2), max(z1, z2))


def _arch_bridge(k, x1, z1, z2, w=3):
    """Red arched bridge along z (x1..x1+w-1, z1..z2): stairs up, a hump of 3, rails with red posts."""
    L = z2 - z1 + 1
    for i in range(L):
        z = z1 + i
        h = 1 + min(2, i // 2, (L - 1 - i) // 2)
        hp = 1 + min(2, (i - 1) // 2, (L - i) // 2) if i else 0      # height of the previous column
        k.air(x1 - 1, 1, z, x1 + w, h + 3, z)
        for x in range(x1, x1 + w):
            if h > 1:
                k.set(x, h - 1, z, k.b("dark_oak_slab", type="top"))
            if i < L // 2 and h > hp:
                _stair(k, x, h, z, "s", "spruce_stairs")
            elif i >= L // 2 and h > (1 + min(2, (i + 1) // 2, (L - 2 - i) // 2) if i < L - 1 else 0):
                _stair(k, x, h, z, "n", "spruce_stairs")
            else:
                k.set(x, h, z, "spruce_planks")
        for x in (x1 - 1, x1 + w):
            k.set(x, h, z, "red_concrete" if (i % 3 == 0 or i in (0, L - 1)) else "spruce_planks")
            k.set(x, h + 1, z, "red_concrete" if (i % 3 == 0 or i in (0, L - 1)) else "mangrove_fence")
            if i % 3 == 0 or i in (0, L - 1):
                k.set(x, h + 2, z, "gold_block" if i in (0, L - 1) else "red_concrete")
    k.reserve(x1 - 1, z1, x1 + w, z2)


@design("sakura")
def sakura(k):
    """Sakura Court: a Japanese garden at dawn. A five-storey pagoda stands at the north (climb to its first floor);
    a big koi pond fills the middle, crossed by three red arched bridges; a torii-gate path leads up from the south.
    A = the raked zen gravel garden (west), B = the tea house garden (east). White plaster walls with tile caps, stone
    lanterns, cherry trees with petals everywhere, small hills."""
    n, r = k.n, k.r
    k.ground("grass_block", ["moss_block", "podzol"], patches=40, rmin=2, rmax=4)
    k.border(3, "white_concrete", top="deepslate_tile_slab")
    for i in range(0, n, 8):
        for x, z in ((i, 0), (i, n - 1), (0, i), (n - 1, i)):
            k.fill(x, 1, z, x, 3, z, "dark_oak_log")
    # ---- koi pond (water 1 deep) with a stone rim and islands
    for cx, cz, rad in ((50, 72, 10), (66, 76, 12), (81, 70, 9), (60, 86, 8), (78, 86, 7), (44, 82, 6)):
        k.disc(cx, cz, rad, 0, "water")
    W = k.b("water")
    for x in range(1, n - 1):
        for z in range(1, n - 1):
            if k.a[x, 0, z] != W:
                near = any(k.a[x + dx, 0, z + dz] == W for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))
                if near:
                    k.set(x, 0, z, r.choice(["stone", "andesite", "mossy_cobblestone", "cobblestone"]))
                    if r.random() < 0.12:
                        k.set(x, 1, z, r.choice(["mossy_cobblestone", "stone", "andesite"]))
    for cx, cz in ((53, 74), (79, 75)):
        k.disc(cx, cz, 2, 0, "moss_block")
        _toro(k, cx, cz)
    for x in range(1, n - 1):                                         # lily pads
        for z in range(1, n - 1):
            if k.a[x, 0, z] == W and r.random() < 0.05:
                k.set(x, 1, z, "lily_pad")
    k.reserve(36, 58, 92, 95)
    # ---- the three red bridges (north-south over the pond)
    for bx in (45, 63, 81):
        zs = [z for z in range(n) if k.a[bx + 1, 0, z] == W]
        _arch_bridge(k, bx, min(zs) - 2, max(zs) + 2)
    # ---- torii path from the south
    k.paint(62, 95, 66, n - 2, "gravel"); k.paint(61, 95, 61, n - 2, "stone_bricks"); k.paint(67, 95, 67, n - 2, "stone_bricks")
    for z in (98, 104, 110):
        for x in (60, 68):
            k.fill(x, 1, z, x, 5, z, "red_concrete")
            k.set(x, 1, z, "polished_blackstone")
        k.fill(60, 4, z, 68, 4, z, "red_concrete")
        k.fill(58, 6, z, 70, 6, z, "polished_blackstone")
        _stair(k, 58, 6, z, "e", "polished_blackstone_stairs"); _stair(k, 70, 6, z, "w", "polished_blackstone_stairs")
        k.set(64, 5, z, "gold_block")
        k.reserve(58, z, 70, z)
    for z in (101, 107):
        _toro(k, 58, z); _toro(k, 70, z)
    # gravel paths around the pond to the sites
    k.curve([(62, 96), (40, 98), (24, 90), (20, 60), (26, 46)], 3, 0, "gravel")
    k.curve([(66, 96), (88, 98), (104, 90), (108, 60), (102, 48)], 3, 0, "gravel")
    k.curve([(46, 56), (40, 48), (30, 40)], 2, 0, "gravel")
    k.curve([(82, 56), (88, 48), (98, 40)], 2, 0, "gravel")
    k.paint(62, 47, 66, 56, "gravel")
    # ---- the five-storey pagoda (north centre)
    px, pz = 64, 38
    k.disc(px, pz, 9, 0, "stone_bricks"); k.disc(px, pz, 8, 0, "polished_andesite")
    k.reserve(px - 9, pz - 9, px + 9, pz + 9)
    storeys = [(0, 4, 5), (5, 3, 4), (9, 3, 4), (13, 3, 3), (17, 3, 3)]     # floor y, wall height, half size
    for s, (fy, wh, w) in enumerate(storeys):
        x1, x2, z1, z2 = px - w, px + w, pz - w, pz + w
        if s:
            k.fill(x1, fy, z1, x2, fy, z2, "dark_oak_planks")
        k.fill(x1, fy + 1, z1, x2, fy + wh, z2, "white_concrete")
        k.air(x1 + 1, fy + 1, z1 + 1, x2 - 1, fy + wh, z2 - 1)
        k.fill(x1, fy + 1, z1, x2, fy + 1, z2, "dark_oak_planks")
        k.air(x1 + 1, fy + 1, z1 + 1, x2 - 1, fy + 1, z2 - 1)
        for cx, cz in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
            k.fill(cx, fy + 1, cz, cx, fy + wh, cz, "red_concrete")
        o = 2 if s == 0 else 1                                       # openings: doors below, windows above
        for side in "nsew":
            if s == 0:
                k.door(x1, z1, x2, z2, side, y=1, w=3, h=3)
            elif s == 1:
                k.door(x1, z1, x2, z2, side, y=fy + 1, w=3, h=2)
            else:
                k.door(x1, z1, x2, z2, side, y=fy + 2, w=1, h=1)
        ry = fy + wh + 1
        k.fill(x1 - 2, ry, z1 - 2, x2 + 2, ry, z2 + 2, "deepslate_tile_slab")
        k.fill(x1 - 1, ry, z1 - 1, x2 + 1, ry, z2 + 1, "deepslate_tiles")
        for cx, cz, f in ((x1 - 2, z1 - 2, "s"), (x2 + 2, z1 - 2, "s"), (x1 - 2, z2 + 2, "n"), (x2 + 2, z2 + 2, "n")):
            k.set(cx, ry, cz, k.b("deepslate_tile_stairs", facing=_FACE[f], half="top"))
            k.set(cx, ry + 1, cz, "gold_block") if s == 0 else None
        if s + 1 < len(storeys):
            k.air(px - 1, ry, pz + 1, px - 1, ry, pz + 1)               # ladder hole
    k.fill(px, 1, pz, px, 21, pz, "red_concrete")                       # central pillar (shinbashira)
    k.air(px - 1, 5, pz + 1, px - 1, 5, pz + 1)
    k.fill(px - 1, 1, pz, px - 1, 5, pz, "red_concrete")
    k.ladder(px - 1, pz + 1, 1, 5, "s")
    for y in range(22, 29):                                             # spire with gold rings
        k.set(px, y, pz, "gold_block" if y % 2 else "iron_bars")
    k.fill(px - 1, 23, pz, px + 1, 23, pz, "gold_block"); k.fill(px, 23, pz - 1, px, 23, pz + 1, "gold_block")
    for s, (fy, wh, w) in enumerate(storeys[1:], 1):
        _hang(k, px + 1, fy + wh, pz + 1)
    # ---- A: zen gravel garden (raked stripes, rock groups, low wall, viewing veranda)
    ax, az = 28, 33
    gx1, gz1, gx2, gz2 = 15, 22, 42, 45
    k.paint(gx1, gz1, gx2, gz2, "gravel")
    for z in range(gz1 + 1, gz2, 3):
        k.paint(gx1 + 1, z, gx2 - 1, z, "white_concrete_powder")
    for cx, cz in ((19, 26), (38, 41), (37, 25), (18, 42)):
        k.disc(cx, cz, 2, 0, "moss_block")
        k.rock(cx, cz, 1, r.choice(["stone", "andesite", "tuff"]))
        k.set(cx + 1, 1, cz + 1, "mossy_cobblestone")
    k.fill(gx1, 1, gz1, gx2, 1, gz1, "stone_brick_wall"); k.fill(gx2, 1, gz1, gx2, 1, gz2, "stone_brick_wall")
    k.fill(gx1, 1, gz2, gx2, 1, gz2, "stone_brick_wall")
    for x in (24, 32):
        k.air(x, 1, gz1, x + 1, 1, gz1); k.air(x, 1, gz2, x + 1, 1, gz2)
    k.air(gx2, 1, 31, gx2, 1, 34)
    k.fill(gx1 - 6, 0, 26, gx1 - 1, 0, 40, "spruce_planks")             # veranda + small pavilion
    k.fill(gx1 - 6, 1, 26, gx1 - 1, 1, 40, "spruce_slab")
    for x, z in ((gx1 - 6, 26), (gx1 - 1, 26), (gx1 - 6, 40), (gx1 - 1, 40), (gx1 - 6, 33), (gx1 - 1, 33)):
        k.fill(x, 1, z, x, 4, z, "dark_oak_log")
    k.fill(gx1 - 7, 5, 25, gx1, 5, 41, "deepslate_tile_slab"); k.fill(gx1 - 6, 5, 26, gx1 - 1, 5, 40, "deepslate_tiles")
    k.fill(gx1 - 6, 2, 26, gx1 - 6, 3, 40, "white_concrete"); k.air(gx1 - 6, 2, 31, gx1 - 6, 3, 35)
    k.reserve(gx1 - 7, gz1, gx2, gz2)
    # ---- B: tea house garden (east)
    bx, bz = 102, 38
    tx1, tz1, tx2, tz2 = 106, 18, 120, 28
    k.fill(tx1 - 1, 1, tz1 - 1, tx2 + 1, 1, tz2 + 1, "spruce_slab")                  # engawa
    k.box(tx1, 2, tz1, tx2, 4, tz2, "white_concrete", floor="spruce_planks")
    for x in range(tx1, tx2 + 1, 3):
        k.fill(x, 2, tz1, x, 4, tz1, "dark_oak_log"); k.fill(x, 2, tz2, x, 4, tz2, "dark_oak_log")
    k.fill(tx1, 2, tz1, tx1, 4, tz2, "dark_oak_log"); k.fill(tx2, 2, tz1, tx2, 4, tz2, "dark_oak_log")
    k.door(tx1, tz1, tx2, tz2, "s", y=2, w=4, h=2); k.door(tx1, tz1, tx2, tz2, "w", y=2, w=3, h=2)
    k.windows(tx1, tz1, tx2, tz2, 3, 1, 3, "white_stained_glass_pane")
    k.roof_pitched(tx1, tz1, tx2, tz2, 5, "dark_oak_stairs", "white_concrete")
    k.fill(tx1 + 4, 1, tz1 + 3, tx1 + 8, 1, tz1 + 6, "spruce_planks")
    k.paint(tx1 + 1, tz1 + 1, tx2 - 1, tz2 - 1, "spruce_planks")
    k.fill(tx1 + 1, 2, tz1 + 1, tx2 - 1, 2, tz2 - 1, "green_carpet")
    k.air(tx1 + 1, 2, tz2 - 1, tx1 + 4, 2, tz2 - 1)
    k.reserve(tx1 - 1, tz1 - 1, tx2 + 1, tz2 + 1)
    for x, z in ((110, 34), (116, 36), (112, 40)):                    # stepping stones
        k.paint(x, z, x + 1, z + 1, "smooth_stone")
    k.fill(118, 1, 40, 120, 1, 42, "stone"); k.set(119, 1, 41, "water")   # stone water basin
    _toro(k, 116, 31); _toro(k, 92, 30)
    # ---- plaster garden walls with openings (sight-line blockers)
    _plaster_wall(k, 6, 52, 36, 52, gaps=(8, 20))
    _plaster_wall(k, 92, 52, 122, 52, gaps=(9, 21))
    _plaster_wall(k, 10, 100, 42, 100, gaps=(10, 24))
    _plaster_wall(k, 86, 100, 118, 100, gaps=(7, 21))
    _plaster_wall(k, 48, 14, 48, 30, gaps=(6,))
    _plaster_wall(k, 80, 14, 80, 30, gaps=(9,))
    _plaster_wall(k, 30, 62, 30, 80, gaps=(8,))
    _plaster_wall(k, 98, 62, 98, 80, gaps=(8,))
    # ---- small hills with a cherry tree on top
    for cx, cz in ((16, 78), (112, 80)):
        k.mound(cx, cz, 7, 3, "grass_block", "dirt")
        k.reserve(cx - 7, cz - 7, cx + 7, cz + 7)
    # ---- cherry trees, azalea hedges, lanterns, petals
    k.reserve(ax - 6, az - 6, ax + 6, az + 6); k.reserve(bx - 6, bz - 6, bx + 6, bz + 6)
    trunks = []

    def cherry(x, z):
        h = r.randint(4, 6)
        k.fill(x, 1, z, x, h, z, "cherry_log")
        k.disc(x, z, 3, h - 1, "cherry_leaves"); k.disc(x, z, 3, h, "cherry_leaves")
        k.disc(x, z, 2, h + 1, "cherry_leaves")
        for _ in range(6):
            dx, dz = r.randint(-3, 3), r.randint(-3, 3)
            if k.name(x + dx, h - 1, z + dz) == "cherry_leaves" and abs(dx) + abs(dz) >= 3 and not k.a[x + dx, h - 2, z + dz]:
                k.set(x + dx, h - 2, z + dz, "cherry_leaves")
        k.fill(x, 1, z, x, h, z, "cherry_log")
        trunks.append((x, z))
    k.scatter(34, cherry, 4, 14, n - 5, 112, 1, 1, 3)
    k.scatter(24, lambda x, z: k.bush(x, z, r.choice(["azalea_leaves", "flowering_azalea_leaves"]), 1), 4, 14, n - 5, 112, 3, 3, 1)
    k.scatter(10, lambda x, z: _toro(k, x + 1, z + 1), 4, 14, n - 5, 112, 3, 3, 2)
    def rocks(x, z):
        k.rock(x + 1, z + 1, 1, r.choice(["mossy_cobblestone", "stone", "andesite"]))
        k.set(x, 1, z + 2, "mossy_cobblestone")
    k.scatter(12, rocks, 4, 14, n - 5, 112, 3, 3, 2)
    petal = {}
    for x, z in trunks:
        for dx in range(-4, 5):
            for dz in range(-4, 5):
                petal[(x + dx, z + dz)] = 0.45
    for x in range(2, n - 2):
        for z in range(2, n - 2):
            if k.name(x, 0, z) in ("grass_block", "moss_block", "podzol") and not k.a[x, 1, z]:
                t = r.random()
                if t < petal.get((x, z), 0.03):
                    k.set(x, 1, z, k.b("pink_petals", flower_amount=str(r.randint(1, 4)), facing=r.choice(["north", "south", "east", "west"])))
                elif t < petal.get((x, z), 0.03) + 0.04:
                    k.set(x, 1, z, "short_grass")
    # low cover in the spawn strips (stone benches)
    for x in (24, 50, 78, 104):
        k.fill(x, 1, 10, x + 2, 1, 10, "stone_brick_slab"); k.fill(x, 1, 117, x + 2, 1, 117, "stone_brick_slab")
    _clear_sites(k, ((ax, az), (bx, bz)))
    return {"site": {"a": (ax, az), "b": (bx, bz)}, "accent": "red_concrete"}


# ====================================================================================================== construct
_SCAF = {"bottom": "false", "distance": "0", "waterlogged": "false"}


@design("construct")
def construct(k):
    """Construction Site: a skyscraper skeleton in the middle (columns on a 7-block grid, concrete slabs at y 5 / 10 /
    15 / 20 thinning out toward the top, bare steel beams, an open switchback stair and a concrete lift core,
    scaffolding you can climb on both faces, glass panels only on the lowest floors). A yellow tower crane stands east of
    it (jib over the building, counterweight, cab, hanging pallet). Around it: the materials yard (A: pipes, planks,
    rebar, cement bags), the cement mixer and site cabins (B), dirt piles, a haul road and the hoarding fence."""
    n, r = k.n, k.r
    k.ground("dirt", ["coarse_dirt", "packed_mud", "gravel", "rooted_dirt"], patches=70, rmin=2, rmax=5)
    k.border(3, "white_concrete", top="green_concrete")
    for i in range(4, n, 12):                                         # hoarding posts
        for x, z in ((i, 0), (i, n - 1), (0, i), (n - 1, i)):
            k.fill(x, 1, z, x, 4, z, "gray_concrete")
    # haul road (gravel) around the tower + to the gates
    for x1, z1, x2, z2 in ((34, 36, 39, 90), (88, 36, 93, 90), (34, 85, 93, 90), (34, 36, 93, 40), (60, 90, 66, n - 2), (60, 1, 66, 36)):
        k.paint(x1, z1, x2, z2, "gravel")
    k.paint(1, 1, n - 2, 12, "packed_mud"); k.paint(1, n - 13, n - 2, n - 2, "gray_concrete")
    for x in range(6, n - 6, 6):                                       # parking bays / road marks
        k.paint(x, 1, x, 5, "white_concrete")
    k.paint(1, n - 7, n - 2, n - 7, "yellow_concrete")
    # ---- the skeleton
    X0, Z0, X1, Z1 = 46, 46, 81, 74
    cols_x = list(range(X0, X1 + 1, 7))
    cols_z = [46, 53, 60, 67, 74]
    k.paint(X0 - 1, Z0 - 1, X1 + 1, Z1 + 1, "smooth_stone")
    k.reserve(X0 - 2, Z0 - 2, X1 + 2, Z1 + 2)
    slab = "smooth_stone"
    k.fill(X0, 5, Z0, X1, 5, Z1, slab)
    k.air(X0 + 1, 5, 61, X0 + 6, 5, 66); k.air(74, 5, Z0 + 1, 80, 5, 52)              # holes
    k.fill(X0, 10, Z0, X1, 10, Z1, slab)
    k.air(74, 10, 61, X1, 10, Z1); k.air(X0, 10, Z0, X0 + 7, 10, 52)
    k.fill(X0, 15, Z0, X1, 15, 60, slab)
    k.air(X0, 15, Z0, 52, 15, 52)
    k.fill(53, 20, 53, 74, 20, 67, slab)
    for lvl, beam in ((5, "gray_concrete"), (10, "gray_concrete"), (15, "iron_block"), (20, "iron_block"), (25, "iron_block")):
        for z in cols_z:
            k.fill(X0, lvl, z, X1, lvl, z, beam) if lvl < 25 or z in (53, 67) else None
        for x in cols_x:
            k.fill(x, lvl, Z0, x, lvl, Z1, beam) if lvl < 25 or x in (53, 74) else None
    for x in cols_x:
        for z in cols_z:
            top = 25 if (53 <= x <= 74 and 53 <= z <= 67) else 20
            k.fill(x, 1, z, x, min(top, 10), z, "light_gray_concrete")
            if top > 10:
                k.fill(x, 11, z, x, top, z, "iron_block")
    # safety rails along slab edges (iron bars with yellow posts), only some bays
    for lvl in (5, 10, 15):
        for x in range(X0 + 1, X1):
            for z in (Z0, Z1):
                if k.a[x, lvl, z] and not k.a[x, lvl + 1, z] and (x // 7) % 2 == 0:
                    k.set(x, lvl + 1, z, "iron_bars" if x % 7 else "yellow_concrete")
    # glass curtain panels on the two lowest floors (west and north faces, part)
    for y1, y2 in ((1, 4), (6, 9)):
        for z in range(Z0 + 1, Z1):
            if (z - Z0) % 7 not in (0, 3, 4):
                k.fill(X0, y1, z, X0, y2, z, "light_blue_stained_glass")
        for x in range(X0 + 1, 66):
            if (x - X0) % 7 not in (0, 3, 4):
                k.fill(x, y1, Z0, x, y2, Z0, "light_blue_stained_glass")
    # open switchback stair (2 wide) + lift core
    for f in range(4):
        y = 5 * f + 1
        if f % 2 == 0:
            _ramp(k, 60, 62, "n", 5, 2, "polished_andesite_stairs", "light_gray_concrete", y0=y)
        else:
            _ramp(k, 62, 58, "s", 5, 2, "polished_andesite_stairs", "light_gray_concrete", y0=y)
        lvl = 5 * (f + 1)
        k.fill(60, lvl, 57, 63, lvl, 57, slab); k.fill(60, lvl, 63, 63, lvl, 63, slab)
    k.fill(64, 1, 56, 67, 23, 63, "gray_concrete")                   # lift core
    k.air(65, 1, 57, 66, 23, 62)
    for lvl in (0, 5, 10, 15, 20):
        k.air(64, lvl + 1, 59, 64, lvl + 3, 60)
        k.fill(64, lvl + 4, 59, 64, lvl + 4, 60, "yellow_concrete") if lvl else None
    k.fill(65, 0, 57, 66, 0, 62, "iron_block")
    # ladders up the outside of two columns (to the first floor)
    k.ladder(X0 - 1, 53, 1, 6, "w"); k.ladder(X1 + 1, 67, 1, 6, "e")
    # scaffolding on the north and south faces (climbable, see-through)
    sc = k.b("scaffolding", **_SCAF)
    for z in (Z0 - 1, Z1 + 1):
        for x1, x2 in ((49, 57), (70, 78)):
            k.fill(x1, 1, z, x2, 14, z, sc)
    # ground floor clutter: rebar bundles, pallets, a site office box
    for x, z in ((49, 49), (70, 70), (55, 70), (77, 50)):
        k.fill(x, 1, z, x + 2, 1, z + 1, k.b("stripped_oak_log", axis="x"))
        k.fill(x, 2, z, x + 2, 2, z + 1, "iron_bars")
    for x, z in ((50, 57), (76, 62), (57, 49)):
        k.fill(x, 1, z, x + 1, 1, z + 1, "spruce_slab"); k.fill(x, 2, z, x + 1, 2, z + 1, "white_wool")
    # upper-floor clutter (cover on the slabs)
    for x, z, y in ((50, 50, 6), (72, 66, 6), (56, 68, 11), (70, 48, 11), (58, 50, 16), (70, 56, 16), (56, 56, 21), (70, 64, 21)):
        if k.a[x, y - 1, z] and not k.a[x, y, z]:
            k.fill(x, y, z, x + 1, y, z + 1, r.choice(["white_wool", "spruce_planks", "barrel"]))
    # ---- tower crane (east of the building)
    mx, mz = 96, 57
    k.fill(mx - 2, 1, mz - 2, mx + 4, 1, mz + 4, "gray_concrete")
    for y in range(2, 24):
        for dx, dz in ((0, 0), (2, 0), (0, 2), (2, 2)):
            k.set(mx + dx, y, mz + dz, "yellow_concrete")
        if y % 3 == 0:
            k.fill(mx, y, mz, mx + 2, y, mz, "yellow_concrete"); k.fill(mx, y, mz + 2, mx + 2, y, mz + 2, "yellow_concrete")
            k.fill(mx, y, mz, mx, y, mz + 2, "yellow_concrete"); k.fill(mx + 2, y, mz, mx + 2, y, mz + 2, "yellow_concrete")
        else:
            k.set(mx + 1, y, mz, "iron_bars"); k.set(mx + 1, y, mz + 2, "iron_bars")
            k.set(mx, y, mz + 1, "iron_bars"); k.set(mx + 2, y, mz + 1, "iron_bars")
    k.fill(mx - 1, 24, mz - 1, mx + 3, 24, mz + 3, "yellow_concrete")    # slewing deck
    k.fill(mx + 3, 23, mz - 1, mx + 5, 25, mz + 3, "white_concrete")     # cab
    k.fill(mx + 4, 24, mz - 1, mx + 5, 24, mz + 3, "light_blue_stained_glass")
    k.fill(mx + 1, 25, mz + 1, mx + 1, 28, mz + 1, "yellow_concrete")    # peak
    k.fill(40, 25, mz, mx, 25, mz, "yellow_concrete"); k.fill(40, 25, mz + 2, mx, 25, mz + 2, "yellow_concrete")
    k.fill(40, 26, mz + 1, mx, 26, mz + 1, "yellow_concrete")
    for x in range(40, mx, 2):
        k.set(x, 25, mz + 1, "iron_bars"); k.set(x, 26, mz, "iron_bars"); k.set(x, 26, mz + 2, "iron_bars")
    k.fill(mx + 3, 25, mz, 110, 25, mz + 2, "yellow_concrete")           # counter-jib
    k.fill(105, 22, mz, 109, 24, mz + 2, "gray_concrete")                # counterweight
    k.fill(66, 20, mz + 1, 66, 24, mz + 1, "iron_chain")                 # hook + pallet of planks
    k.set(66, 21, mz + 1, "iron_chain")
    k.reserve(mx - 3, mz - 3, mx + 5, mz + 5)
    # ---- A: materials yard (west): pipe stacks, plank stacks, rebar, cement bags
    ax, az = 24, 32
    k.paint(12, 20, 38, 46, "coarse_dirt")

    def pipes(x, z):
        k.fill(x, 1, z, x + 5, 1, z + 2, "light_gray_concrete")
        k.fill(x, 2, z, x + 5, 2, z + 1, "light_gray_concrete")
        for zz in (z, z + 1, z + 2):
            k.set(x, 1, zz, "gray_concrete"); k.set(x + 5, 1, zz, "gray_concrete")

    def planks(x, z):
        k.fill(x, 1, z, x + 4, 2, z + 1, k.b("oak_planks"))
        k.fill(x, 3, z, x + 4, 3, z + 1, "spruce_slab")
        k.fill(x + 1, 1, z, x + 1, 2, z + 1, k.b("stripped_spruce_log", axis="z"))

    def rebar(x, z):
        k.fill(x, 1, z, x + 4, 1, z, k.b("stripped_oak_log", axis="x")); k.fill(x, 1, z + 2, x + 4, 1, z + 2, k.b("stripped_oak_log", axis="x"))
        k.fill(x, 2, z, x + 4, 2, z + 2, "iron_bars")

    def bags(x, z):
        k.fill(x, 1, z, x + 1, 1, z + 1, "spruce_slab"); k.fill(x, 2, z, x + 1, 3, z + 1, "white_wool")
    for fn, x, z in ((pipes, 14, 22), (planks, 31, 22), (rebar, 14, 42), (bags, 34, 41), (pipes, 30, 43), (planks, 13, 31),
                     (bags, 35, 31)):
        fn(x, z)
    k.reserve(12, 20, 38, 46)
    # ---- B: cement mixer truck, cabins (east)
    bx, bz = 104, 32
    k.truck(110, 22, True, "orange_concrete", "gray_concrete")
    k.air(112, 1, 22, 116, 3, 24)
    k.fill(112, 1, 22, 116, 1, 24, "gray_concrete")
    k.fill(112, 2, 23, 116, 3, 23, "white_concrete"); k.fill(113, 2, 22, 115, 4, 24, "white_concrete")
    k.fill(113, 3, 22, 115, 3, 24, "orange_concrete"); k.fill(117, 3, 23, 117, 4, 23, "gray_concrete")
    k.reserve(109, 21, 118, 25)
    # site cabins: two stacked, external stair to the upper one (north-east and west)
    def cabins(x, z, flip=False):
        for lv in (0, 1):
            y = 1 + lv * 3
            k.box(x, y, z, x + 8, y + 2, z + 3, "white_concrete" if lv == 0 else "blue_concrete")
            k.fill(x, y + 3, z, x + 8, y + 3, z + 3, "gray_concrete") if lv == 1 else None
            k.windows(x, z, x + 8, z + 3, y + 1, 1, 3, "glass_pane")
            k.door(x, z, x + 8, z + 3, "s", y=y, w=1, h=2)
        k.fill(x, 4, z, x + 8, 4, z + 3, "gray_concrete")
        k.air(x + 1, 4, z + 1, x + 7, 4, z + 2)
        k.fill(x + 1, 4, z + 1, x + 7, 4, z + 2, "spruce_planks")
        sx = x - 1 if not flip else x + 9
        # stair along the south side going west -> east up to the upper door
        _ramp(k, x + 1, z + 4, "e", 4, 1, "spruce_stairs", "spruce_planks")
        k.fill(x + 5, 4, z + 4, x + 6, 4, z + 4, "spruce_planks")
        k.air(x + 5, 5, z + 3, x + 5, 6, z + 3)
        k.reserve(x - 1, z - 1, x + 9, z + 5)
    cabins(110, 40)
    cabins(4, 56)
    # ---- formwork foundations of the next two towers (south-west / south-east): low concrete + plank walls, rebar
    for fx1, fz1, fx2, fz2 in ((8, 92, 42, 110), (86, 92, 120, 110)):
        k.paint(fx1, fz1, fx2, fz2, "light_gray_concrete")
        k.wall_line(fx1, fz1, fx2, fz1, 2, "spruce_planks", gaps=(6, 20, 30))
        k.wall_line(fx1, fz2, fx2, fz2, 2, "spruce_planks", gaps=(10, 24))
        k.wall_line(fx1, fz1, fx1, fz2, 2, "gray_concrete", gaps=(8,))
        k.wall_line(fx2, fz1, fx2, fz2, 2, "gray_concrete", gaps=(12,))
        for x in range(fx1 + 8, fx2 - 3, 9):
            k.wall_line(x, fz1 + 1, x, fz2 - 1, 3 if x % 2 else 2, "gray_concrete", gaps=(4 + (x % 5), 12))
        k.wall_line(fx1 + 1, fz1 + 9, fx2 - 1, fz1 + 9, 2, "spruce_planks", gaps=(3, 13, 23, 31))
        for x in range(fx1, fx2 + 1, 3):
            for z in (fz1, fz2):
                if k.a[x, 2, z]:
                    k.set(x, 3, z, "iron_bars")
        k.reserve(fx1, fz1, fx2, fz2)
    # ---- storage containers (west and east lanes)
    for x, z, st in ((8, 60, 1), (16, 64, 0), (8, 70, 0), (113, 60, 0), (105, 66, 1), (113, 72, 1)):
        k.container(x, z, False, stack=st)
        k.reserve(x, z, x + 2, z + 6, 1)
    # ---- rebar shed (open canopy north of the tower) and concrete culvert pipes
    k.fill(52, 1, 20, 52, 4, 20, "iron_block"); k.fill(74, 1, 20, 74, 4, 20, "iron_block")
    k.fill(52, 1, 29, 52, 4, 29, "iron_block"); k.fill(74, 1, 29, 74, 4, 29, "iron_block")
    k.fill(51, 5, 19, 75, 5, 30, "light_gray_concrete"); k.fill(51, 5, 19, 75, 5, 19, "yellow_concrete")
    for x in (55, 63, 70):
        k.fill(x, 1, 23, x + 2, 1, 26, "spruce_planks"); k.fill(x, 2, 24, x + 2, 2, 25, "iron_bars")
    k.reserve(51, 19, 75, 30)

    def culvert(x, z):
        along = r.random() < 0.5
        if along:
            k.fill(x, 1, z, x + 5, 4, z + 3, "light_gray_concrete"); k.air(x, 2, z + 1, x + 5, 3, z + 2)
            k.air(x, 4, z, x + 5, 4, z); k.air(x, 4, z + 3, x + 5, 4, z + 3)
        else:
            k.fill(x, 1, z, x + 3, 4, z + 5, "light_gray_concrete"); k.air(x + 1, 2, z, x + 2, 3, z + 5)
            k.air(x, 4, z, x, 4, z + 5); k.air(x + 3, 4, z, x + 3, 4, z + 5)
    k.scatter(6, culvert, 6, 16, n - 10, 88, 6, 6, 2)
    # excavator next to a dirt pile
    k.fill(28, 1, 76, 33, 1, 79, "black_concrete"); k.fill(29, 2, 76, 32, 4, 79, "yellow_concrete")
    k.fill(29, 3, 76, 30, 4, 77, "light_blue_stained_glass")
    k.fill(33, 4, 77, 38, 4, 78, "yellow_concrete"); k.fill(38, 1, 77, 39, 3, 78, "gray_concrete")
    k.reserve(27, 75, 40, 80)
    # ---- dirt piles, portable toilets, jersey barriers, cones
    for cx, cz, rad, h in ((20, 84, 6, 4), (108, 86, 6, 4), (46, 104, 5, 3), (84, 104, 5, 3), (112, 64, 4, 3), (14, 68, 4, 2)):
        if k.free(cx - rad, cz - rad, cx + rad, cz + rad):
            k.mound(cx, cz, rad, h, "coarse_dirt", "dirt")
            k.reserve(cx - rad, cz - rad, cx + rad, cz + rad)
    for x, z in ((24, 60), (26, 60), (102, 76), (104, 76)):
        k.fill(x, 1, z, x, 2, z, "blue_concrete"); k.set(x, 3, z, "white_concrete")
    k.reserve(23, 59, 27, 61); k.reserve(101, 75, 105, 77)
    def barrier(x, z):
        if r.random() < 0.5:
            k.fill(x, 1, z, x + 3, 1, z, "smooth_stone"); k.fill(x, 2, z, x + 3, 2, z, "smooth_stone_slab")
        else:
            k.fill(x, 1, z, x, 1, z + 3, "smooth_stone"); k.fill(x, 2, z, x, 2, z + 3, "smooth_stone_slab")
    k.scatter(26, barrier, 4, 14, n - 5, 112, 4, 4, 2)
    def cone(x, z):
        k.set(x, 1, z, "orange_concrete"); k.set(x, 2, z, k.b("orange_candle", candles="1", lit="false"))
    k.scatter(14, cone, 4, 14, n - 5, 112, 1, 1, 2)
    k.scatter(14, lambda x, z: k.crates(x, z, r.choice(["barrel", "spruce_planks", "bricks"])), 4, 14, n - 5, 112, 2, 2, 2)
    # gate booths and low cover in the strips
    for x, z in ((54, 2), (70, 2), (54, n - 5), (70, n - 5)):
        k.box(x, 1, z, x + 2, 3, z + 2, "white_concrete", roof="gray_concrete"); k.door(x, z, x + 2, z + 2, "e", w=1)
    for x in (22, 40, 88, 104):
        k.fill(x, 1, 10, x + 2, 1, 10, "smooth_stone"); k.fill(x, 1, n - 11, x + 2, 1, n - 11, "smooth_stone")
    _clear_sites(k, ((ax, az), (bx, bz)))
    return {"site": {"a": (ax, az), "b": (bx, bz)}, "accent": "orange_concrete"}


# ====================================================================================================== metro
def _metro_car(k, xa, z1, body="white_concrete", stripe="green_concrete"):
    """Metro car 15 long along x on z1..z1+4: floor y 1, inside y 2..4, doors on both sides, roof y 5."""
    xb, z2 = xa + 14, z1 + 4
    k.fill(xa, 1, z1, xb, 4, z2, body)
    k.fill(xa, 2, z1, xb, 2, z1, stripe); k.fill(xa, 2, z2, xb, 2, z2, stripe)
    k.fill(xa, 5, z1 + 1, xb, 5, z2 - 1, "light_gray_concrete")
    k.air(xa + 1, 2, z1 + 1, xb - 1, 4, z2 - 1)
    k.fill(xa + 1, 1, z1 + 1, xb - 1, 1, z2 - 1, "gray_concrete")
    for x in range(xa + 1, xb, 2):
        k.set(x, 3, z1, "glass_pane"); k.set(x, 3, z2, "glass_pane")
    for dx in (3, 10):
        k.air(xa + dx, 2, z1, xa + dx + 1, 4, z1); k.air(xa + dx, 2, z2, xa + dx + 1, 4, z2)
    for dx in (1, 6, 8, 13):
        k.set(xa + dx, 2, z1 + 1, "polished_blackstone_slab"); k.set(xa + dx, 2, z2 - 1, "polished_blackstone_slab")
    for dx in (5, 9):
        k.fill(xa + dx, 2, z1 + 2, xa + dx, 4, z1 + 2, "iron_bars")       # grab poles
    k.fill(xa, 1, z1, xa, 1, z2, "black_concrete"); k.fill(xb, 1, z1, xb, 1, z2, "black_concrete")


@design("metro")
def metro(k):
    """Metro Junction: an underground interchange under a city street (ceiling y 9). Four platforms and three track beds
    run east-west across the map; a stopped train on the middle track can be walked through; ticket gates close off the
    north concourse (defenders) and three tiled underpasses lead from the south concourse (attackers). A mezzanine deck at
    y 5 bridges every platform and track in the middle, reached by escalators; service corridors at both ends cross
    the tracks at the tunnel mouths. Platforms keep their line colours (green, orange, blue, purple).
    A = west end of the north platform, B = east end."""
    n, r = k.n, k.r
    CEIL = 9
    k.ground("white_concrete", ["light_gray_concrete"], patches=0)
    k.fill(0, 1, 0, n - 1, CEIL - 1, n - 1, "white_concrete")           # solid rock, rooms are carved out
    k.fill(0, CEIL, 0, n - 1, CEIL, n - 1, "light_gray_concrete")
    k.fill(0, CEIL + 1, 0, n - 1, CEIL + 1, n - 1, "smooth_stone")         # the street above
    # ---- bands (z): concourse N, platforms P1..P4, tracks T1..T3, underpasses, concourse S
    P = [(14, 31, "green_concrete"), (39, 56, "orange_concrete"), (64, 81, "blue_concrete"), (89, 100, "purple_concrete")]
    T = [(32, 38), (57, 63), (82, 88)]
    X0, X1 = 6, 121                                                     # platform ends
    k.air(1, 1, 1, n - 2, CEIL - 1, 12)                                 # north concourse
    k.air(1, 1, 114, n - 2, CEIL - 1, n - 2)                            # south concourse
    for z1, z2, col in P:
        k.air(X0, 1, z1, X1, CEIL - 1, z2)
        k.paint(X0, z1, X1, z2, "polished_diorite")
        for x in range(X0, X1 + 1, 4):
            k.paint(x, z1, x, z2, "white_concrete")
    for z1, z2 in T:
        k.air(1, 1, z1, n - 2, CEIL - 1, z2)
        k.paint(1, z1, n - 2, z2, "gravel")
        zr = (z1 + z2) // 2
        for x in range(1, n - 1, 2):
            k.paint(x, zr - 1, x, zr + 1, "spruce_planks")
        k.fill(1, 1, zr, n - 2, 1, zr, k.b("rail", shape="east_west"))
        k.paint(1, z1, n - 2, z1, "stone_bricks"); k.paint(1, z2, n - 2, z2, "stone_bricks")
        for x in range(2, n - 2, 16):                                   # cross beams over the tracks
            k.fill(x, CEIL - 1, z1, x + 1, CEIL - 1, z2, "gray_concrete")
    # tunnel portals at the ends (dark), service corridors crossing all bands
    for x1, x2 in ((1, 5), (122, n - 2)):
        k.air(x1, 1, 1, x2, 4, n - 2)
        k.paint(x1, 1, x2, n - 2, "gray_concrete")
        for z1, z2 in T:
            k.paint(x1, z1, x2, z2, "gravel")
            k.fill(x1, 1, (z1 + z2) // 2, x2, 1, (z1 + z2) // 2, k.b("rail", shape="east_west"))
    for x in (X0 - 1, X1 + 1):
        for z1, z2, col in P:
            k.fill(x, 1, z1, x, CEIL - 1, z2, "white_concrete")
            k.air(x, 1, (z1 + z2) // 2 - 1, x, 3, (z1 + z2) // 2 + 1)
            k.fill(x, 4, (z1 + z2) // 2 - 1, x, 4, (z1 + z2) // 2 + 1, col)
    for z1, z2 in T:
        for x in (0, n - 1):
            k.fill(x, 1, z1 + 1, x, 5, z2 - 1, "black_concrete")
    # line colours on the platform walls / edges, tactile strips, railing segments with gaps
    for z1, z2, col in P:
        k.paint(X0, z1, X1, z1, "yellow_concrete") if z1 != 14 else None
        k.paint(X0, z2, X1, z2, "yellow_concrete")
        for zz, ok in ((z1, z1 != 14), (z2, True)):
            if not ok:
                continue
            for x in range(X0 + 2, X1 - 2, 10):
                k.fill(x, 1, zz, x + 5, 1, zz, "iron_bars")
                k.set(x, 1, zz, col); k.set(x + 5, 1, zz, col)
        # columns with a colour band
        for x in range(X0 + 6, X1 - 4, 12):
            for zz in (z1 + 4, z2 - 5) if z2 - z1 > 14 else ((z1 + z2) // 2,):
                if k.empty(x, zz, x + 1, zz + 1, 1, 3):
                    k.fill(x, 1, zz, x + 1, CEIL - 1, zz + 1, "smooth_quartz")
                    k.fill(x, 3, zz, x + 1, 3, zz + 1, col)
                    k.fill(x, 7, zz, x + 1, 7, zz + 1, col)
    # north platform back wall: line colour band + station signs
    k.fill(X0, 1, 13, X1, CEIL - 1, 13, "white_concrete")
    k.fill(X0, 3, 13, X1, 3, 13, "green_concrete")
    # ---- ticket gates (north): wall z 13 with a row of gates, ticket machines
    k.air(X0 + 2, 1, 13, X1 - 2, 3, 13)
    for x in range(X0 + 2, X1 - 1, 3):
        k.set(x, 1, 13, "iron_block"); k.set(x, 2, 13, "light_gray_stained_glass")
    for x in range(X0 + 6, X1 - 6, 30):                                  # gate booths (closed parts of the line)
        k.fill(x, 1, 13, x + 4, 4, 13, "white_concrete"); k.fill(x + 1, 2, 13, x + 3, 3, 13, "glass")
    for x in range(10, n - 10, 14):
        k.fill(x, 1, 1, x + 1, 2, 1, "light_blue_concrete"); k.set(x, 3, 1, "pearlescent_froglight")
    _text(k, "METRO", 49, 3, 0, "blue_concrete", sc=1)
    # ---- underpasses (south): three tiled corridors + a cross passage with rooms, gates into the south concourse
    U1, U2 = 101, 112
    k.fill(1, 1, U1, n - 2, CEIL - 1, U2, "white_concrete")
    for x1, x2 in ((8, 13), (58, 69), (114, 119)):
        k.air(x1, 1, U1 - 1, x2, 3, U2 + 1)
        k.paint(x1, U1, x2, U2, "light_gray_concrete")
        k.fill(x1 - 1, 2, U1, x1 - 1, 2, U2, "purple_concrete"); k.fill(x2 + 1, 2, U1, x2 + 1, 2, U2, "purple_concrete")
    k.air(8, 1, 105, 119, 3, 107)
    k.paint(8, 105, 119, 107, "light_gray_concrete")
    for x1, x2, col in ((22, 36, "cyan_concrete"), (44, 52, "yellow_concrete"), (76, 84, "yellow_concrete"), (92, 106, "cyan_concrete")):
        xm = (x1 + x2) // 2
        k.air(x1, 1, 109, x2, 3, 111); k.paint(x1, 109, x2, 111, col)     # restrooms / staff rooms off the passage
        k.fill(x1 + 2, 1, 111, x2 - 2, 1, 111, "smooth_quartz")
        k.air(xm, 1, 108, xm + 1, 3, 108)
        k.air(x1, 1, 101, x2, 3, 103); k.paint(x1, 101, x2, 103, "polished_diorite")
        k.fill(x1 + 1, 1, 101, x1 + 2, 2, 101, "barrel")
        k.air(x1 + 1, 1, 104, x1 + 2, 3, 104); k.air(x2 - 2, 1, 104, x2 - 1, 3, 104)
    for x in range(10, n - 10, 6):
        k.set(x, 3, 106, "air")
    # south concourse: gates line at z 113 (the underpass mouths) and ticket machines
    for x1, x2 in ((8, 13), (58, 69), (114, 119)):
        for x in range(x1, x2 + 1, 3):
            k.set(x, 1, 113, "iron_block")
    for x in range(10, n - 10, 14):
        k.fill(x, 1, n - 2, x + 1, 2, n - 2, "orange_concrete"); k.set(x, 3, n - 2, "ochre_froglight")
    # ---- the stopped train on T2
    tz = T[1][0] + 1
    for xa in range(10, 110, 17):
        _metro_car(k, xa, tz, "white_concrete", "orange_concrete")
        k.fill(xa + 15, 3, tz + 2, xa + 16, 3, tz + 2, "iron_chain") if xa + 16 < 115 else None
    k.fill(9, 1, tz, 9, 4, tz + 4, "orange_concrete")                    # cab front
    k.fill(9, 3, tz + 1, 9, 3, tz + 3, "black_stained_glass")
    # work carts and stacked ties on the other tracks (break the long views)
    for x, (z1, z2) in ((36, T[0]), (92, T[0]), (30, T[2]), (96, T[2])):
        zr = (z1 + z2) // 2
        k.fill(x, 1, zr - 1, x + 4, 2, zr + 1, "yellow_concrete")
        k.fill(x + 1, 3, zr - 1, x + 3, 3, zr + 1, "iron_bars")
        k.fill(x, 1, zr - 1, x, 1, zr + 1, "black_concrete"); k.fill(x + 4, 1, zr - 1, x + 4, 1, zr + 1, "black_concrete")
    for x, (z1, z2) in ((60, T[0]), (66, T[0]), (60, T[2]), (66, T[2])):  # deck support piers between the rails
        k.fill(x, 1, z1 + 1, x + 1, 6, z1 + 2, "smooth_quartz"); k.fill(x, 1, z2 - 2, x + 1, 6, z2 - 1, "smooth_quartz")
    # ---- mezzanine deck (y 5) over the middle, escalators from every platform
    DX0, DX1, DZ0, DZ1 = 56, 71, 26, 94
    k.air(DX0, 5, DZ0, DX1, CEIL - 1, DZ1)
    k.fill(DX0, 5, DZ0, DX1, 5, DZ1, "polished_andesite")
    k.fill(DX0, 6, DZ0, DX0, 6, DZ1, "glass_pane"); k.fill(DX1, 6, DZ0, DX1, 6, DZ1, "glass_pane")
    k.fill(DX0, 6, DZ0, DX1, 6, DZ0, "glass_pane"); k.fill(DX0, 6, DZ1, DX1, 6, DZ1, "glass_pane")
    k.fill(DX0, 5, DZ0, DX0, 5, DZ1, "light_gray_concrete"); k.fill(DX1, 5, DZ0, DX1, 5, DZ1, "light_gray_concrete")
    for x in range(DX0 + 2, DX1 - 1, 4):                               # lights under the deck
        for z in range(DZ0 + 2, DZ1, 6):
            _hang(k, x, 4, z)
    esc = []
    for x in (59, 67):                                                  # P1 (from the north) and P4 (from the south)
        esc.append(("s", x, DZ0 - 5)); esc.append(("n", x, DZ1 + 5))
    for z1, z2, col in P[1:3]:                                          # P2, P3 from the west and east sides
        zm = (z1 + z2) // 2
        esc.append(("e", DX0 - 5, zm)); esc.append(("w", DX1 + 5, zm - 1))
    for d, x, z in esc:
        _ramp(k, x, z, d, 5, 2, "polished_andesite_stairs", "light_gray_concrete")
        dx, dz = _DIR[d]
        tx, tz2 = x + dx * 5, z + dz * 5
        px, pz = (1, 0) if dz else (0, 1)
        for j in (0, 1):
            k.set(tx + px * j, 6, tz2 + pz * j, 0)
            k.set(tx + px * j, 5, tz2 + pz * j, "polished_andesite")
        for j in (-1, 2):                                               # escalator side panels
            for i in range(5):
                cx, cz = x + dx * i + px * j, z + dz * i + pz * j
                if not k.a[cx, 1, cz]:
                    k.fill(cx, 1, cz, cx, i + 1, cz, "light_gray_concrete")
                    k.set(cx, i + 2, cz, "glass_pane")
    # newsstand + benches on the deck
    k.fill(62, 6, 58, 65, 7, 62, "dark_oak_planks"); k.fill(62, 8, 58, 65, 8, 62, "orange_concrete")
    k.air(63, 6, 58, 64, 7, 58)
    for z in (36, 48, 72, 84):
        k.fill(60, 6, z, 62, 6, z, "polished_blackstone_slab"); k.fill(65, 6, z, 67, 6, z, "polished_blackstone_slab")
    # ---- platform furniture: benches, bins, info pillars, vending
    for z1, z2, col in P:
        for x in range(X0 + 3, X1 - 3, 12):
            z = r.randint(z1 + 2, z2 - 2)
            if k.empty(x, z, x + 2, z, 1, 3) and not (DX0 - 6 <= x <= DX1 + 6):
                t = r.random()
                if t < 0.4:
                    k.fill(x, 1, z, x + 2, 1, z, "polished_blackstone_slab")
                elif t < 0.7:
                    k.fill(x, 1, z, x, 3, z, col); k.set(x, 3, z, "pearlescent_froglight")
                else:
                    k.fill(x, 1, z, x + 1, 2, z, "red_concrete")
    # A / B: tiled waiting areas with low info counters, kept open
    ax, az, bx, bz = 28, 22, 100, 22
    for cx in (ax, bx):
        k.fill(cx - 7, 1, 15, cx - 5, 1, 15, "smooth_quartz"); k.fill(cx + 5, 1, 15, cx + 7, 1, 15, "smooth_quartz")
    # ceiling lights (inside) and the street above
    for x in range(4, n - 4, 6):
        for z in range(4, n - 4, 6):
            if not k.a[x, CEIL - 1, z]:
                k.set(x, CEIL, z, "pearlescent_froglight")
    S = CEIL + 1
    k.fill(0, S, 44, n - 1, S, 84, "black_concrete")
    for x in range(2, n - 2, 6):
        k.fill(x, S, 64, x + 2, S, 64, "yellow_concrete")
    k.fill(0, S, 44, n - 1, S, 44, "smooth_stone"); k.fill(0, S, 84, n - 1, S, 84, "smooth_stone")
    for z in range(46, 84, 2):
        k.fill(30, S, z, 36, S, z, "white_concrete"); k.fill(92, S, z, 98, S, z, "white_concrete")
    for x, z, c in ((14, 50, "red_concrete"), (44, 70, "white_concrete"), (80, 56, "black_concrete"), (110, 76, "blue_concrete")):
        k.fill(x, S + 1, z, x + 3, S + 1, z + 1, c); k.fill(x + 1, S + 2, z, x + 2, S + 2, z + 1, "black_stained_glass")
    for x, z in ((18, 6), (104, 6), (18, 118), (104, 118), (60, 24), (60, 100)):    # station entrance canopies
        k.fill(x, S + 1, z, x + 6, S + 3, z + 4, "glass")
        k.air(x + 1, S + 1, z + 1, x + 5, S + 2, z + 3)
        k.fill(x, S + 4, z, x + 6, S + 4, z + 4, "light_gray_concrete")
        k.fill(x + 2, S + 4, z + 1, x + 4, S + 4, z + 3, "green_concrete")
    for x in range(8, n - 8, 12):                                        # street trees
        for z in (38, 90):
            k.fill(x, S + 1, z, x, S + 3, z, "oak_log")
            k.fill(x - 1, S + 3, z - 1, x + 1, S + 4, z + 1, "oak_leaves"); k.set(x, S + 3, z, "oak_log")
    return {"site": {"a": (ax, az), "b": (bx, bz)}, "accent": "yellow_concrete"}
