"""Small maps (64 x 64), 2026-12-16 map redesign: one compose function per map (see mapkit.py for the rules).

Coordinates: x 0..63 east, z 0..63 south, y 0 = floor. Small maps are free-for-all / 2 teams split west | east.
"""
from mapreg import design

CARS = ["red_concrete", "blue_concrete", "white_concrete", "light_gray_concrete", "green_terracotta", "yellow_terracotta",
        "cyan_terracotta", "black_concrete"]
RUST = ["orange_terracotta", "brown_terracotta", "brown_concrete", "red_terracotta", "terracotta"]


@design("scrapyard")
def scrapyard(k):
    """Scrap yard: aisles between walls of stacked car wrecks, a crusher hall in the middle, a magnet crane tower with a
    catwalk to the crusher roof, an office trailer, tyre stacks and oil drums."""
    n, r = k.n, k.r
    k.ground("coarse_dirt", ["gravel", "packed_mud", "dirt"], patches=40, rmin=2, rmax=4)
    k.noise_paint(2, 2, n - 3, n - 3, ["black_terracotta"], 0.015)            # oil stains
    # fence: planks with a row of bars on top
    k.border(3, "spruce_planks")
    k.fill(0, 4, 0, n - 1, 4, 0, "iron_bars"); k.fill(0, 4, n - 1, n - 1, 4, n - 1, "iron_bars")
    k.fill(0, 4, 0, 0, 4, n - 1, "iron_bars"); k.fill(n - 1, 4, 0, n - 1, 4, n - 1, "iron_bars")
    # gravel drive: a ring road around the crusher + the gate road
    k.paint(8, 8, n - 9, 11, "gravel"); k.paint(8, n - 12, n - 9, n - 9, "gravel")
    k.paint(8, 8, 11, n - 9, "gravel"); k.paint(n - 12, 8, n - 9, n - 9, "gravel")
    for z in range(9, n - 9, 1):
        if k.name(9, 0, z) == "gravel" and r.random() < 0.05:
            k.set(9, 0, z, "coarse_dirt")
    # crusher hall in the middle: iron walls, open on two sides, a press block hanging over the bed
    cx, cz = n // 2, n // 2
    x1, z1, x2, z2 = cx - 6, cz - 5, cx + 5, cz + 4
    k.box(x1, 1, z1, x2, 6, z2, "iron_block", roof="smooth_stone")
    k.air(x1, 1, z1 + 2, x1, 3, z2 - 2)                                       # west mouth (where cars go in)
    k.air(x2, 1, z1 + 2, x2, 3, z2 - 2)                                       # east mouth
    k.door(x1, z1, x2, z2, "n", w=2); k.door(x1, z1, x2, z2, "s", w=2)
    k.windows(x1, z1, x2, z2, 4, 1, 3, "iron_bars")
    k.fill(cx - 2, 1, cz - 2, cx + 1, 1, cz + 1, "polished_blackstone")        # crusher bed
    k.fill(cx - 2, 5, cz - 2, cx + 1, 5, cz + 1, "polished_deepslate")        # the press
    k.fill(cx - 1, 4, cz - 1, cx, 4, cz, "iron_chain")
    k.reserve(x1, z1, x2, z2, 1)
    # magnet crane tower (north-east) and a catwalk to the crusher roof
    tx, tz = n - 16, 14
    k.tower(tx, tz, 3, 10, "yellow_concrete", "iron_block", facing="w")
    k.fill(tx + 1, 11, tz - 6, tx + 1, 11, tz + 1, "yellow_concrete")         # jib arm
    k.fill(tx + 1, 8, tz - 6, tx + 1, 10, tz - 6, "iron_chain")
    k.fill(tx, 7, tz - 7, tx + 2, 7, tz - 5, "iron_block")                    # magnet
    # catwalk: from the tower deck (y 10) down a stair to the crusher roof (y 7)
    k.fill(x2 - 3, 7, z1 - 1, x2 - 1, 7, z1 - 1, "smooth_stone")
    k.line(tx - 1, tz + 1, tx - 1, z1 - 1, 2, 7, "iron_block")
    # walls of stacked wrecks: rows along x with gaps (aisles)
    rows = [(14, 3), (20, 2), (n - 22, 2), (n - 16, 3)]
    for zz, height in rows:
        x = 3
        while x < n - 7:
            ln = r.randint(4, 9)
            if x + ln > n - 4:
                break
            if not (x1 - 3 <= x + ln and x <= x2 + 3 and abs(zz - cz) < 9) and k.free(x, zz, x + ln - 1, zz + 2):
                for i in range(0, ln, 4):
                    for lv in range(r.randint(1, height)):
                        c = r.choice(CARS if lv == 0 else CARS + RUST)
                        k.fill(x + i, 1 + lv, zz, x + min(i + 3, ln - 1), 1 + lv, zz + 1, c)
                        if lv == 0 and r.random() < 0.5:
                            k.fill(x + i + 1, 1, zz, x + min(i + 2, ln - 1), 1, zz, "black_stained_glass")
                k.reserve(x, zz, x + ln - 1, zz + 1)
            x += ln + r.randint(3, 5)
    # scrap heaps (gravel over dirt) in two corners
    k.mound(10, n - 8, 6, 4, "gravel", "dirt")
    k.mound(n - 9, n - 8, 5, 3, "gravel", "dirt")
    k.reserve(4, n - 14, 16, n - 3); k.reserve(n - 14, n - 13, n - 4, n - 3)
    # office trailer (south-west of the hall)
    ox, oz = 14, n - 20
    k.box(ox, 1, oz, ox + 7, 3, oz + 4, "white_terracotta", roof="smooth_stone_slab")
    k.door(ox, oz, ox + 7, oz + 4, "n", w=1)
    k.windows(ox, oz, ox + 7, oz + 4, 2, 1, 3, "glass_pane")
    k.set(ox + 2, 1, oz + 3, "crafting_table"); k.set(ox + 5, 1, oz + 3, "barrel")
    k.reserve(ox, oz, ox + 7, oz + 4, 1)
    # tyre stacks and oil drums
    def tyres(x, z):
        for dx in (0, 1):
            h = r.randint(1, 3)
            k.fill(x + dx, 1, z, x + dx, h, z, "black_concrete")
    k.scatter(7, tyres, 4, 4, n - 6, n - 6, 2, 1, 2)
    def drums(x, z):
        k.set(x, 1, z, "barrel")
        if r.random() < 0.6:
            k.set(x + 1, 1, z, "barrel")
        if r.random() < 0.3:
            k.set(x, 2, z, "barrel")
    k.scatter(8, drums, 4, 4, n - 6, n - 6, 2, 1, 2)
    # a flatbed truck at the gate road
    k.truck(n - 12, n - 7, True, "red_concrete", "light_gray_concrete")
    k.reserve(n - 12, n - 7, n - 6, n - 5)
    # lamp posts
    for x, z in ((12, 12), (n - 13, n - 13), (12, n - 13)):
        if k.empty(x, z, x, z):
            k.lamp(x, z, 4)
    return {}


# ====================================================================== garage .. maze (2026-12-16)
import math  # noqa: E402

import numpy as np  # noqa: E402

PAINT = ["red_concrete", "blue_concrete", "white_concrete", "black_concrete", "light_gray_concrete", "orange_concrete",
         "cyan_concrete", "green_concrete", "yellow_terracotta", "purple_concrete", "brown_concrete"]


def _car_z(k, x, z, y, color, south=True):
    """Parked car 2 wide (x, x + 1) x 4 long (z .. z + 3) standing on the floor block at y - 1: body, cabin glass,
    roof slab, lights at both ends."""
    k.fill(x, y, z, x + 1, y, z + 3, color)
    k.fill(x, y + 1, z + 1, x + 1, y + 1, z + 2, "black_stained_glass")
    hz, tz = (z + 3, z) if south else (z, z + 3)
    k.fill(x, y, hz, x + 1, y, hz, "smooth_quartz")                    # headlights end
    k.fill(x, y, tz, x + 1, y, tz, "red_terracotta" if color != "red_concrete" else "black_concrete")


def _ramp_z(k, x1, x2, z0, dz, steps, y0, full, slab):
    """Car ramp along z: starts at z0 going toward dz (+1 / -1), rises half a block per step (slab, full, slab ...),
    solid under it. Top surface after `steps` steps = y0 + steps / 2."""
    for i in range(steps):
        z = z0 + dz * i
        h = (i + 1) / 2
        nf = int(h)
        if nf:
            k.fill(x1, y0, z, x2, y0 + nf - 1, z, full)
        if h > nf:
            k.fill(x1, y0 + nf, z, x2, y0 + nf, z, slab)
        k.air(x1, y0 + int(math.ceil(h)), z, x2, y0 + int(math.ceil(h)) + 2, z)


def _ffa_near(k, targets, rmax=6):
    """Spawn points: for each target (x, z) the nearest cell with floor and an open 3 x 3 above it."""
    a, n, out = k.a, k.n, []
    for tx, tz in targets:
        best = None
        for rad in range(0, rmax + 1):
            for x in range(int(tx) - rad, int(tx) + rad + 1):
                for z in range(int(tz) - rad, int(tz) + rad + 1):
                    if best is None and 1 < x < n - 2 and 1 < z < n - 2 and a[x, 0, z] and \
                       k.name(x, 0, z) != "water" and not a[x - 1:x + 2, 1:3, z - 1:z + 2].any():
                        best = (x, z)
            if best:
                break
        if best and best not in out:
            out.append(best)
    return out


@design("garage")
def garage(k):
    """Underground car park: concrete ceiling with light strips, a pillar grid, painted bays with parked cars, two car
    ramps (west / east) and a lift-and-stair core up to the mezzanine deck over the north half (two light wells cut
    through it), the entrance ramp with a ticket booth and barrier arms in the south, puddles and oil stains."""
    n, r = k.n, k.r
    CEIL, DECK = 8, 4
    k.ground("gray_concrete", ["light_gray_concrete"], patches=10, rmin=2, rmax=4)
    k.noise_paint(2, 2, n - 3, n - 3, ["black_concrete", "cyan_terracotta"], 0.02)         # oil stains, damp
    # outer walls + ceiling (sea lantern strips, warm froglights in the south half, some dead lamps)
    k.border(CEIL - 1, "light_gray_concrete")
    k.fill(0, 1, 0, n - 1, 1, 0, "polished_andesite"); k.fill(0, 1, n - 1, n - 1, 1, n - 1, "polished_andesite")
    k.fill(0, 1, 0, 0, 1, n - 1, "polished_andesite"); k.fill(n - 1, 1, 0, n - 1, 1, n - 1, "polished_andesite")
    for y in (DECK + 2, 3):
        k.fill(0, y, 0, n - 1, y, 0, "yellow_concrete"); k.fill(0, y, n - 1, n - 1, y, n - 1, "yellow_concrete")
        k.fill(0, y, 0, 0, y, n - 1, "yellow_concrete"); k.fill(n - 1, y, 0, n - 1, y, n - 1, "yellow_concrete")
    k.fill(0, CEIL, 0, n - 1, CEIL, n - 1, "smooth_stone")
    for z in range(5, n - 3, 8):
        for x in range(4, n - 6, 9):
            lamp = "pearlescent_froglight" if z < 30 else "ochre_froglight"
            if r.random() < 0.1:
                lamp = "redstone_lamp"
            k.fill(x, CEIL - 1, z, x + 1, CEIL - 1, z, lamp)
    # ventilation ducts and sprinkler pipes under the ceiling (south half)
    for z in (30, 47):
        k.fill(2, CEIL - 1, z, n - 3, CEIL - 1, z + 1, "light_gray_concrete")
    k.fill(2, CEIL - 1, 39, n - 3, CEIL - 1, 39, k.b("iron_chain", axis="x"))

    # ---- mezzanine deck over the north half (z 1 .. 24), two light wells
    DZ = 24
    k.fill(1, DECK, 1, n - 2, DECK, DZ, "gray_concrete")
    k.fill(1, DECK, DZ, n - 2, DECK, DZ, "yellow_concrete")                 # painted deck edge
    wells = [(12, 9, 17, 14), (46, 9, 51, 14)]
    for x1, z1, x2, z2 in wells:
        k.air(x1, DECK, z1, x2, DECK, z2)
        k.fill(x1 - 1, DECK, z1 - 1, x2 + 1, DECK, z1 - 1, "yellow_concrete"); k.fill(x1 - 1, DECK, z2 + 1, x2 + 1, DECK, z2 + 1, "yellow_concrete")
        k.fill(x1 - 1, DECK, z1, x1 - 1, DECK, z2, "yellow_concrete"); k.fill(x2 + 1, DECK, z1, x2 + 1, DECK, z2, "yellow_concrete")
        for x in range(x1 - 1, x2 + 2):
            for z in (z1 - 1, z2 + 1):
                k.set(x, DECK + 1, z, "iron_bars")
        for z in range(z1, z2 + 1):
            k.set(x1 - 1, DECK + 1, z, "iron_bars"); k.set(x2 + 1, DECK + 1, z, "iron_bars")
        k.air((x1 + x2) // 2, DECK + 1, z2 + 1, (x1 + x2) // 2 + 1, DECK + 1, z2 + 1)   # gap: drop down
    # deck edge railing: concrete posts + bars (shoot through), open where the ramps arrive
    for x in range(6, n - 6):
        k.set(x, DECK + 1, DZ, "light_gray_concrete" if x % 5 == 0 else "iron_bars")
    # ---- pillars (2 x 2, floor to ceiling, hazard stripe at the foot)
    pil = [(9, 7), (21, 7), (41, 7), (53, 7), (9, 18), (21, 18), (41, 18), (53, 18),
           (13, 38), (22, 38), (40, 38), (49, 38), (9, 50), (21, 52), (41, 52), (53, 50)]
    for x, z in pil:
        k.fill(x, 1, z, x + 1, CEIL - 1, z + 1, "light_gray_concrete")
        k.fill(x, 1, z, x + 1, 1, z + 1, "yellow_concrete")
        k.set(x, 1, z, "black_concrete"); k.set(x + 1, 1, z + 1, "black_concrete")
        if z < DZ:
            k.fill(x, DECK + 1, z, x + 1, DECK + 1, z + 1, "yellow_concrete")
    # ---- car ramps west / east: up to the deck going north (8 half steps), curb on the inner side
    RZ = DZ + 1
    for x1, x2, cx in ((1, 5, 6), (n - 6, n - 2, n - 7)):
        _ramp_z(k, x1, x2, RZ + 7, -1, 8, 1, "polished_andesite", "polished_andesite_slab")
        k.fill(x1, 0, RZ, x2, 0, RZ + 9, "light_gray_concrete")
        for i in range(8):
            z = RZ + 7 - i
            top = 1 + (i + 1) // 2
            k.fill(cx, 1, z, cx, top, z, "smooth_stone")
        for z in range(RZ + 1, RZ + 8, 2):                                  # direction arrows
            k.set((x1 + x2) // 2, 0, RZ + 9, "white_concrete")
        k.air(x1, DECK + 1, DZ, x2, DECK + 3, DZ)
    # ---- lift / stair core in the middle of the deck edge
    cx1, cz1, cx2, cz2 = 28, 18, 35, 25
    k.box(cx1, 1, cz1, cx2, CEIL - 1, cz2, "stone_bricks")
    k.fill(cx1, 1, cz1, cx2, 1, cz2, "polished_andesite")
    k.air(cx1 + 1, 1, cz1 + 1, cx2 - 1, CEIL - 1, cz2 - 1)
    k.paint(cx1 + 1, cz1 + 1, cx2 - 1, cz2 - 1, "polished_andesite")
    k.stairs_run(cx1 + 1, 1, cz2 - 1, "n", 4, "stone_brick_stairs", fill="stone_bricks")
    k.fill(cx1 + 1, DECK, cz1 + 1, cx2 - 1, DECK, cz1 + 2, "polished_andesite")       # landing at deck level
    k.door(cx1, cz1, cx2, cz2, "n", y=DECK + 1, w=2, h=2, at=cx1 + 3)                # out onto the deck
    k.door(cx1, cz1, cx2, cz2, "s", w=2, h=3, at=cx1 + 3)
    k.door(cx1, cz1, cx2, cz2, "e", w=2, h=3, at=cz2 - 2)
    k.door(cx1, cz1, cx2, cz2, "w", w=2, h=3, at=cz1 + 2)
    k.fill(cx2 - 2, 1, cz1 + 1, cx2 - 1, 3, cz1 + 2, "iron_block")                   # the lift car
    k.fill(cx1, CEIL - 1, cz1, cx2, CEIL - 1, cz2, "yellow_concrete")
    k.fill(cx1 + 2, 6, cz2, cx1 + 5, 6, cz2, "green_concrete")                        # EXIT sign
    k.reserve(cx1 - 1, cz1 - 1, cx2 + 1, cz2 + 1)
    # ---- south entrance: entry ramp up to the closed shutter, ticket booth between the lanes, barrier arms
    ex1, ex2 = 26, 37
    _ramp_z(k, ex1, ex2, 54, 1, 8, 1, "polished_andesite", "polished_andesite_slab")
    k.fill(ex1, 1, 62, ex2, 4, 62, "polished_andesite")
    k.fill(ex1, 5, n - 1, ex2, CEIL - 1, n - 1, "iron_block")                        # rolling shutter
    for y in range(5, CEIL, 2):
        k.fill(ex1, y, n - 1, ex2, y, n - 1, "light_gray_concrete")
    for z in range(54, 62):
        top = 1 + (z - 53) // 2
        k.set(ex1 - 1, top, z, "smooth_stone"); k.set(ex2 + 1, top, z, "smooth_stone")
        k.fill(ex1 - 1, 1, z, ex1 - 1, top, z, "smooth_stone"); k.fill(ex2 + 1, 1, z, ex2 + 1, top, z, "smooth_stone")
    k.fill(31, 1, 47, 32, 1, 53, "smooth_stone")                                       # lane island
    k.box(31, 2, 48, 32, 3, 50, "glass_pane")
    k.fill(31, 2, 48, 32, 2, 50, "white_concrete"); k.fill(31, 4, 47, 32, 4, 51, "smooth_stone_slab")
    for i, x in enumerate(range(27, 31)):
        k.set(x, 2, 47, "red_concrete" if i % 2 else "white_concrete")               # entry arm (down)
    k.fill(33, 2, 47, 33, 5, 47, "white_concrete"); k.set(33, 4, 47, "red_concrete")    # exit arm (up)
    k.set(30, 1, 47, "yellow_concrete")
    k.paint(ex1, 44, ex1 + 4, 53, "gray_concrete"); k.paint(ex2 - 4, 44, ex2, 53, "gray_concrete")
    for z in range(44, 53, 3):
        k.set(28, 0, z, "white_concrete"); k.set(35, 0, z, "white_concrete")
    k.reserve(ex1 - 1, 46, ex2 + 1, n - 1)

    # ---- parking bays: lines + cars (both levels)
    def bays(x1, x2, z1, z2, y, south, chance=0.6):
        line = "white_concrete" if y == 1 else "yellow_concrete"
        for x in range(x1, x2 + 1, 4):
            for z in range(z1, z2 + 1):
                if k.name(x, y - 1, z) not in ("air", "yellow_concrete") and not k.a[x, y, z]:
                    k.set(x, y - 1, z, line)
        for bx in range(x1 + 1, x2 - 2, 4):
            if r.random() > chance:
                continue
            x = bx + r.randint(0, 1)
            z = z1 + (1 if south else 0)
            if (k.a[x:x + 2, y:y + 2, z:z + 4] == 0).all() and (k.a[x:x + 2, y - 1, z:z + 4] != 0).all():
                _car_z(k, x, z, y, r.choice(PAINT), south)
    # ground, under the deck
    bays(2, 58, 1, 5, 1, False, 0.55)
    bays(6, 26, 13, 17, 1, True, 0.5); bays(37, 57, 13, 17, 1, True, 0.5)
    # ground, south
    bays(8, 28, 33, 37, 1, False, 0.75); bays(8, 28, 38, 42, 1, True, 0.75)
    bays(36, 56, 33, 37, 1, False, 0.75); bays(36, 56, 38, 42, 1, True, 0.75)
    bays(1, 21, 57, 61, 1, True, 0.65); bays(42, 62, 57, 61, 1, True, 0.65)
    # deck
    bays(6, 58, 1, 5, DECK + 1, False, 0.5)
    bays(6, 26, 17, 21, DECK + 1, True, 0.45); bays(37, 57, 17, 21, DECK + 1, True, 0.45)
    # a van and a crashed car as bigger cover
    k.fill(24, 1, 27, 26, 3, 32, "white_concrete"); k.fill(24, 2, 32, 26, 2, 32, "black_stained_glass")
    k.fill(37, 1, 27, 39, 3, 32, "white_concrete"); k.fill(37, 2, 27, 39, 2, 27, "black_stained_glass")
    k.fill(14, 1, 45, 17, 1, 46, "orange_concrete"); k.set(15, 2, 45, "black_stained_glass")
    k.fill(46, 1, 45, 49, 1, 46, "cyan_concrete"); k.set(48, 2, 46, "black_stained_glass")
    # aisle centre dashes, walkway hatching at the core
    for x in range(7, n - 7, 3):
        k.set(x, 0, 29, "yellow_concrete")
    for x in range(8, n - 8, 3):
        if not (11 <= x <= 18 or 45 <= x <= 52):
            k.set(x, 0, 10, "yellow_concrete")
        if k.name(x, DECK, 10) == "gray_concrete":
            k.set(x, DECK, 10, "white_concrete")
    for i in range(0, 8):
        k.set(cx1 + i, 0, cz2 + 2, "yellow_concrete" if i % 2 else "black_concrete")
    # puddles (shallow water in the floor)
    for _ in range(9):
        x, z = r.randint(4, n - 6), r.randint(27, n - 10)
        if not k.a[x - 1:x + 3, 1, z - 1:z + 2].any():
            k.fill(x, 0, z, x + r.randint(0, 2), 0, z + r.randint(0, 1), "water")
    for x, z in ((14, 21), (48, 21), (30, 9)):
        if not k.a[x:x + 2, 1, z:z + 2].any():
            k.fill(x, 0, z, x + 1, 0, z, "water")
    # concrete barriers (jersey) along the aisles as extra cover
    for x, z in ((17, 26), (44, 26), (6, 47), (55, 47), (27, 11), (34, 11)):
        if not k.a[x:x + 3, 1, z].any():
            k.fill(x, 1, z, x + 2, 1, z, "smooth_stone"); k.fill(x, 2, z, x + 2, 2, z, "smooth_stone_slab")
    # ---- the street above (the ceiling's top side): road with markings, pavements, trees, lamps, kiosk
    k.fill(0, CEIL, 26, n - 1, CEIL, 37, "black_concrete")
    k.fill(0, CEIL, 0, n - 1, CEIL, 0, "smooth_stone"); k.fill(0, CEIL, n - 1, n - 1, CEIL, n - 1, "smooth_stone")
    for x in range(1, n - 1, 4):
        k.fill(x, CEIL, 31, x + 1, CEIL, 31, "white_concrete")
    k.fill(0, CEIL, 25, n - 1, CEIL, 25, "stone_bricks"); k.fill(0, CEIL, 38, n - 1, CEIL, 38, "stone_bricks")
    k.fill(29, CEIL, 0, 34, CEIL, 24, "black_concrete"); k.fill(29, CEIL, 39, 34, CEIL, n - 1, "black_concrete")
    for z in range(27, 37, 2):
        k.fill(24, CEIL, z, 27, CEIL, z, "white_concrete"); k.fill(36, CEIL, z, 39, CEIL, z, "white_concrete")
    for x, z in ((6, 21), (20, 21), (44, 21), (58, 21), (6, 42), (20, 42), (44, 42), (58, 42)):
        k.fill(x - 1, CEIL + 1, z - 1, x + 1, CEIL + 1, z + 1, "stone_brick_wall")
        k.set(x, CEIL + 1, z, "oak_log")
        k.fill(x, CEIL + 2, z, x, CEIL + 4, z, "oak_log")
        k.fill(x - 1, CEIL + 4, z - 1, x + 1, CEIL + 5, z + 1, "oak_leaves"); k.set(x, CEIL + 6, z, "oak_leaves")
    for x in (13, 51):
        for z in (24, 39):
            k.fill(x, CEIL + 1, z, x, CEIL + 3, z, "iron_bars"); k.set(x, CEIL + 4, z, k.b("lantern"))
    k.box(cx1 + 1, CEIL + 1, cz1 - 6, cx2 - 1, CEIL + 3, cz1 - 2, "glass", roof="blue_concrete")   # stair kiosk
    k.fill(cx1 + 3, CEIL + 4, cz1 - 2, cx1 + 4, CEIL + 4, cz1 - 2, "white_concrete")
    _car_z(k, 45, 32, CEIL + 1, "yellow_concrete", True); _car_z(k, 16, 27, CEIL + 1, "red_concrete", False)
    k.fill(8, CEIL + 1, 39, 12, CEIL + 3, 40, "glass"); k.fill(8, CEIL + 4, 39, 12, CEIL + 4, 40, "smooth_stone_slab")  # bus shelter
    return {}


def _out_face(dx, dz):
    """Facing (north / south / east / west) of the main direction (dx, dz)."""
    if abs(dx) >= abs(dz):
        return "east" if dx > 0 else "west"
    return "south" if dz > 0 else "north"


@design("colosseum")
def colosseum(k):
    """Colosseum: a round sand arena inside stepped stands and a tall arcaded outer wall. Four gated tunnels on the
    diagonals lead to the square corners outside the ring (armoury, lion cages, stables, store) that are joined by a
    narrow service corridor behind the wall; aisle stairs (east / west / south) and the emperor's loge (north) climb
    the stands. In the arena: the obelisk on its round dais, a ring of broken columns, weapon racks, chariot wrecks."""
    n, r = k.n, k.r
    cx = cz = (n - 1) / 2
    k.ground("smooth_sandstone", ["sandstone", "cut_sandstone"], patches=25, rmin=1, rmax=3)
    k.border(6, "sandstone", top="cut_sandstone")
    # height map of the stands
    R_AR, R_POD, R_T = 22.0, 23.2, (24.4, 25.5, 26.6)
    R_WALK, R_OUT = 27.6, 29.0
    xs = np.arange(n)[:, None] - cx
    zs = np.arange(n)[None, :] - cz
    d = np.hypot(xs, zs)
    ang = np.degrees(np.arctan2(zs, xs)) % 360
    sand = k.b("sand")
    a = k.a
    arena = d < R_AR
    a[:, 0, :][arena] = sand
    for x, z in zip(*np.nonzero((d < R_AR) & (d > R_AR - 1.2))):
        a[x, 0, z] = k.b("cut_red_sandstone")
    face = k.b("smooth_red_sandstone"); body = k.b("sandstone"); walk = k.b("smooth_sandstone")
    outer = k.b("sandstone"); band = k.b("chiseled_sandstone")
    for x in range(n):
        for z in range(n):
            dd = d[x, z]
            if dd < R_AR:
                continue
            if dd < R_POD:
                k.fill(x, 1, z, x, 3, z, face); k.set(x, 3, z, "cut_sandstone")
            elif dd < R_T[2]:
                h = 4 if dd < R_T[0] else 5 if dd < R_T[1] else 6
                a[x, 1:h, z] = body
                seat = {4: "smooth_quartz_stairs", 5: "smooth_sandstone_stairs", 6: "smooth_red_sandstone_stairs"}[h]
                a[x, h, z] = k.b(seat, facing=_out_face(x - cx, z - cz))
            elif dd < R_WALK:
                a[x, 1:7, z] = body; a[x, 7, z] = walk
            elif dd < R_OUT:
                a[x, 1:12, z] = outer; a[x, 7, z] = band; a[x, 11, z] = band
                if int(ang[x, z] // 7.5) % 2 == 0:
                    a[x, 12, z] = outer                                               # crenels
                if int((ang[x, z] + 3) // 7.5) % 2 == 0:
                    a[x, 8:11, z] = k.b("iron_bars")                                  # arcade windows
    # tunnels on the diagonals (gated), with gladiator cells on one side
    for deg in (45, 135, 225, 315):
        t = math.radians(deg)
        ux, uz = math.cos(t), math.sin(t)
        x1, z1 = cx + ux * (R_AR - 2), cz + uz * (R_AR - 2)
        x2, z2 = cx + ux * (R_OUT + 3), cz + uz * (R_OUT + 3)
        k.line(x1, z1, x2, z2, 3, 1, 0, 3)
        k.line(x1, z1, x2, z2, 3, 0, "cut_sandstone")
        k.line(cx + ux * (R_AR - 1), cz + uz * (R_AR - 1), cx + ux * (R_OUT + 2), cz + uz * (R_OUT + 2), 1, 0, "smooth_red_sandstone")
        # raised portcullis (iron bars hanging at y 3) at both mouths
        for rr in (R_POD - 0.6, R_OUT - 0.3):
            px, pz = cx + ux * rr, cz + uz * rr
            for s in (-2, -1, 0, 1, 2):
                qx, qz = int(round(px - uz * s)), int(round(pz + ux * s))
                if not a[qx, 3, qz]:
                    a[qx, 3, qz] = k.b("iron_bars")
        # a torch-lit cell behind bars, off the tunnel
        mx, mz = cx + ux * (R_T[1]), cz + uz * (R_T[1])
        sx, sz = -uz, ux
        bx, bz = int(round(mx + sx * 2.6)), int(round(mz + sz * 2.6))
        k.air(bx - 1, 1, bz - 1, bx + 1, 2, bz + 1)
        k.fill(bx - 1, 0, bz - 1, bx + 1, 0, bz + 1, "coarse_dirt")
        k.set(int(round(mx + sx * 1.6)), 1, int(round(mz + sz * 1.6)), "iron_bars")
        k.set(int(round(mx + sx * 1.6)), 2, int(round(mz + sz * 1.6)), "iron_bars")
        k.set(bx, 1, bz, "bone_block")
    # aisle stairs (east, west, south) from the arena up to the walkway
    for dx, dz in ((1, 0), (-1, 0), (0, 1)):
        d_ = {(1, 0): "e", (-1, 0): "w", (0, 1): "s"}[(dx, dz)]
        for off in (0, 1):
            if dz:
                x, z = 31 + off, int(cz + R_AR - 0.5)
            else:
                z = 31 + off
                x = int(cx + R_AR - 0.5) if dx > 0 else int(math.ceil(cx - R_AR + 0.5))
            k.stairs_run(x, 1, z, d_, 7, "smooth_sandstone_stairs", fill="sandstone")
    # emperor's loge (north): stair from the arena, gold-trimmed box under a red canopy
    for off in (0, 1, 2, 3):
        k.stairs_run(30 + off, 1, int(cz - R_AR + 1.5), "n", 7, "smooth_sandstone_stairs", fill="sandstone")
    lz1, lz2 = 5, 9
    k.fill(27, 7, lz1, 36, 7, lz2, "smooth_quartz")
    k.air(27, 8, lz1, 36, 11, lz2)
    k.fill(27, 8, lz1, 36, 8, lz1, "quartz_bricks")
    for px in (27, 36):
        for pz in (lz1, lz2):
            k.fill(px, 8, pz, px, 10, pz, "quartz_pillar"); k.set(px, 11, pz, "gold_block")
    k.fill(27, 11, lz1, 36, 11, lz2, "red_wool"); k.fill(28, 11, lz1 + 1, 35, 11, lz2 - 1, "red_wool")
    k.fill(27, 11, lz2, 36, 11, lz2, "gold_block")
    k.fill(29, 8, lz2, 29, 8, lz2, "quartz_slab"); k.fill(34, 8, lz2, 34, 8, lz2, "quartz_slab")
    k.set(31, 8, lz1 + 1, k.b("quartz_stairs", facing="north")); k.set(32, 8, lz1 + 1, k.b("quartz_stairs", facing="north"))
    k.fill(30, 8, lz1 + 2, 33, 8, lz2 - 1, "red_carpet")
    # obelisk on the emperor's dais in the middle
    k.disc(cx, cz, 4.6, 0, "cut_sandstone")
    k.disc(cx, cz, 4.2, 1, "smooth_sandstone_slab")
    k.disc(cx, cz, 2.6, 1, "chiseled_sandstone")
    k.fill(30, 2, 30, 33, 2, 33, "smooth_quartz")
    k.fill(31, 2, 31, 32, 13, 32, "smooth_quartz"); k.fill(31, 14, 31, 32, 14, 32, "gold_block")
    k.fill(31, 6, 31, 32, 6, 32, "chiseled_quartz_block")
    for x, z, f in ((29, 31, "west"), (29, 32, "west"), (34, 31, "east"), (34, 32, "east"),
                    (31, 29, "north"), (32, 29, "north"), (31, 34, "south"), (32, 34, "south")):
        k.set(x, 2, z, k.b("quartz_stairs", facing={"west": "east", "east": "west", "north": "south", "south": "north"}[f]))
    k.reserve(26, 26, 37, 37)
    # broken columns on a ring, some fallen
    for i in range(6):
        t = math.radians(30 + i * 60)
        x, z = int(round(cx + math.cos(t) * 14)), int(round(cz + math.sin(t) * 14))
        if r.random() < 0.3:
            ax = "x" if abs(math.cos(t)) < 0.7 else "z"
            if ax == "x":
                k.fill(x - 2, 1, z, x + 2, 1, z, k.b("quartz_pillar", axis="x"))
            else:
                k.fill(x, 1, z - 2, x, 1, z + 2, k.b("quartz_pillar", axis="z"))
            k.set(x + 3 if ax == "x" else x, 1, z if ax == "x" else z + 3, "chiseled_sandstone")
        else:
            h = r.randint(2, 6)
            k.fill(x, 1, z, x + 1, 1, z + 1, "chiseled_sandstone")
            k.fill(x, 2, z, x + 1, h, z + 1, k.b("quartz_pillar"))
            if h >= 5:
                k.fill(x, h + 1, z, x + 1, h + 1, z + 1, "chiseled_sandstone")
            elif r.random() < 0.5:
                k.set(x, h, z, "air")
        k.reserve(x - 1, z - 1, x + 2, z + 2)
    # chariot wrecks and weapon racks as cover
    def chariot(x, z):
        k.fill(x, 1, z, x + 1, 1, z + 2, "spruce_planks")
        k.fill(x, 2, z, x + 1, 2, z, "spruce_planks")
        k.set(x, 2, z + 1, k.b("spruce_stairs", facing="north")); k.set(x + 1, 2, z + 1, k.b("spruce_stairs", facing="north"))
        k.set(x - 1, 1, z + 1, k.b("stripped_spruce_log", axis="x")); k.set(x + 2, 1, z + 1, k.b("stripped_spruce_log", axis="x"))
        if r.random() < 0.5:
            k.set(x - 1, 2, z + 1, "dark_oak_trapdoor")
        k.set(x, 1, z + 3, k.b("spruce_fence")); k.set(x + 1, 1, z + 4, k.b("spruce_fence"))
    k.scatter(2, chariot, 8, 8, n - 10, n - 10, 4, 6, 2)
    def rack(x, z):
        along = r.random() < 0.5
        x2, z2 = (x + 2, z) if along else (x, z + 2)
        k.fill(x, 1, z, x2, 1, z2, "spruce_planks")
        k.fill(x, 2, z, x2, 2, z2, "spruce_fence")
        k.fill(x, 3, z, x2, 3, z2, "lightning_rod")
    racks = []
    for _ in range(400):
        if len(racks) >= 2:
            break
        x, z = r.randint(6, n - 8), r.randint(6, n - 8)
        dd = math.hypot(x - cx, z - cz)
        if R_AR - 5 < dd < R_AR - 2 and k.empty(x - 1, z - 1, x + 3, z + 3) and k.free(x, z, x + 2, z + 2, 1):
            rack(x, z)
            k.reserve(x, z, x + 2, z + 2)
            racks.append((x, z))
    # curved barricades of fallen masonry round the edge of the arena (in front of the tunnels and stairs)
    for i in range(4):
        t = math.radians(45 + 90 * i)
        rr = 17.0
        for s_ in (-1.5, -0.5, 0.5, 1.5):
            x = int(round(cx + math.cos(t) * rr - math.sin(t) * s_))
            z = int(round(cz + math.sin(t) * rr + math.cos(t) * s_))
            k.fill(x, 1, z, x, 2 if abs(s_) < 1 else 1, z, "cut_sandstone" if i % 2 else "smooth_sandstone")
        k.reserve(int(cx + math.cos(t) * rr) - 2, int(cz + math.sin(t) * rr) - 2, int(cx + math.cos(t) * rr) + 2, int(cz + math.sin(t) * rr) + 2)
    # the four corners behind the wall
    corners = {"nw": (1, 1), "ne": (n - 2, 1), "sw": (1, n - 2), "se": (n - 2, n - 2)}
    outside = d >= R_OUT
    for key, (ox, oz) in corners.items():
        sx, sz = (1 if ox < cx else -1), (1 if oz < cz else -1)
        # pavement in the corner pocket
        for i in range(0, 14):
            for j in range(0, 14):
                x, z = ox + sx * i, oz + sz * j
                if outside[x, z] and not a[x, 1, z]:
                    a[x, 0, z] = k.b("packed_mud") if (i + j) % 7 else k.b("mud_bricks")
        ix, iz = ox + sx * 2, oz + sz * 2
        if key == "nw":            # armoury: racks and barrels
            k.fill(ix, 1, iz, ix + sx * 4, 1, iz, "spruce_planks"); k.fill(ix, 2, iz, ix + sx * 4, 2, iz, "spruce_fence")
            k.fill(ix, 3, iz, ix + sx * 4, 3, iz, "lightning_rod")
            k.crates(ix, iz + sz * 3, "barrel"); k.set(ix + sx * 4, 1, iz + sz * 3, "anvil")
        elif key == "ne":          # lion cages
            for c in (0, 5):
                x1, z1 = ix + sx * c, iz
                xa, xb = sorted((x1, x1 + sx * 3)); za, zb = sorted((z1, z1 + sz * 3))
                k.box(xa, 1, za, xb, 3, zb, "iron_bars", roof="spruce_slab")
                k.set(xa + 1, 1, za + 1, "bone_block")
        elif key == "sw":          # stables
            for c in range(3):
                x1 = ix + sx * c * 3
                k.fill(x1, 1, iz, x1, 2, iz + sz * 3, "spruce_fence")
                k.set(x1 + sx, 1, iz, "hay_block")
            k.fill(ix, 3, iz, ix + sx * 8, 3, iz + sz * 3, "spruce_slab")
        else:                      # store: amphorae (decorated pots) and crates
            for i in range(4):
                k.set(ix + sx * i * 2, 1, iz, "decorated_pot")
            k.crates(ix, iz + sz * 3, "barrel"); k.crates(ix + sx * 4, iz + sz * 4, "chiseled_sandstone")
        for (lx, lz) in ((ox + sx * 9, oz + sz * 1), (ox + sx * 1, oz + sz * 9)):
            if outside[lx, lz] and not a[lx, 1, lz]:
                k.lamp(lx, lz, 3, post="sandstone_wall")
    # corridor floor behind the wall (between the corners)
    for x in range(1, n - 1):
        for z in range(1, n - 1):
            if outside[x, z] and a[x, 0, z] == k.b("smooth_sandstone") and not a[x, 1, z]:
                a[x, 0, z] = k.b("packed_mud")
    # spawns: one in each corner pocket, eight round the edge of the arena (keeps the middle free for the pits)
    ffa = []
    targets = [(5, 5), (n - 6, 5), (5, n - 6), (n - 6, n - 6), (12, 3), (n - 13, n - 4), (3, n - 13), (n - 4, 12)]
    targets += [(cx + math.cos(math.radians(67.5 + 90 * i)) * (R_AR - 4), cz + math.sin(math.radians(67.5 + 90 * i)) * (R_AR - 4))
                for i in range(4)]
    for tx, tz in targets:
        best = None
        for rad in range(0, 6):
            for x in range(int(tx) - rad, int(tx) + rad + 1):
                for z in range(int(tz) - rad, int(tz) + rad + 1):
                    if best is None and 1 < x < n - 2 and 1 < z < n - 2 and a[x, 0, z] and not a[x - 1:x + 2, 1:3, z - 1:z + 2].any():
                        best = (x, z)
        if best:
            ffa.append(best)
    return {"ffa": ffa}


def _sunflower(k, x, z):
    k.set(x, 1, z, k.b("sunflower", half="lower"))
    k.set(x, 2, z, k.b("sunflower", half="upper"))


@design("windmill")
def windmill(k):
    """Windmill farm: the stone windmill with big cloth sails and a gallery on a low hill (north), the red barn with
    a hay loft (west) and the farmhouse (east) facing each other across the yard, a silo, fields of hay bales,
    sunflowers and meadow split by fences and dirt tracks, a pond with a jetty (south), scarecrows and a tractor."""
    n, r = k.n, k.r
    k.ground("grass_block", ["coarse_dirt", "podzol"], patches=10, rmin=1, rmax=2)
    # dry-stone wall round the farm with a rail on top
    k.border(2, "mossy_cobblestone"); k.fill(0, 3, 0, n - 1, 3, 0, "oak_fence"); k.fill(0, 3, n - 1, n - 1, 3, n - 1, "oak_fence")
    k.fill(0, 3, 0, 0, 3, n - 1, "oak_fence"); k.fill(n - 1, 3, 0, n - 1, 3, n - 1, "oak_fence")
    for x in range(0, n, 3):
        k.set(x, 1, 0, "cobblestone"); k.set(x, 1, n - 1, "cobblestone")
    # ---- dirt tracks: yard road E-W, lane to the windmill (N) and to the pond (S)
    k.curve([(2, 40), (16, 41), (32, 40), (48, 41), (61, 40)], 3, 0, "dirt_path")
    k.curve([(32, 40), (31, 30), (32, 22)], 3, 0, "dirt_path")
    k.curve([(32, 41), (33, 47), (31, 52)], 2, 0, "dirt_path")
    k.curve([(14, 40), (9, 30), (12, 20)], 2, 0, "dirt_path")
    k.curve([(50, 40), (54, 30), (52, 21)], 2, 0, "dirt_path")
    # ---- windmill on a hill (north centre)
    wx, wz = 32, 12
    k.mound(wx, wz, 10, 2, "grass_block", "dirt")
    k.disc(wx, wz, 5.5, 2, "cobblestone")                                   # stone apron at the foot
    def rad(y):
        return 4.2 - y * 0.06
    for y in range(1, 19):
        rr = rad(y)
        for x in range(wx - 5, wx + 6):
            for z in range(wz - 5, wz + 6):
                d = math.hypot(x - wx, z - wz)
                if d < rr:
                    if d >= rr - 1.1:
                        k.set(x, y, z, "stone_bricks" if y % 6 else "mossy_stone_bricks")
                    else:
                        k.set(x, y, z, "spruce_planks" if y <= 2 else "air")
    k.air(wx - 1, 3, wz + 3, wx + 1, 5, wz + 4)                              # door (south)
    k.fill(wx - 1, 6, wz + 3, wx + 1, 6, wz + 4, "spruce_planks")
    for y in (8, 14):
        k.set(wx + 3, y, wz, "glass_pane"); k.set(wx - 3, y, wz, "glass_pane")
    k.ladder(wx, wz - 2, 3, 11, "s")                                        # ladder up the north inner wall
    k.fill(wx - 2, 11, wz - 2, wx + 2, 11, wz + 2, "spruce_planks")
    k.set(wx, 11, wz - 2, k.b("ladder", facing="south"))
    for x in range(wx - 2, wx + 3):
        for z in range(wz - 2, wz + 3):
            if math.hypot(x - wx, z - wz) >= rad(11) - 1.1:
                k.set(x, 11, z, k.b("stone_bricks"))
    k.air(wx - 1, 12, wz + 3, wx + 1, 13, wz + 4)                           # gallery door
    for x in range(wx - 7, wx + 8):                                         # gallery round the tower
        for z in range(wz - 7, wz + 8):
            d = math.hypot(x - wx, z - wz)
            if rad(11) - 0.2 <= d < 5.0:
                k.set(x, 11, z, "spruce_planks")
            elif 5.0 <= d < 5.9:
                k.set(x, 11, z, "spruce_planks"); k.set(x, 12, z, "spruce_fence")
    for x, z in ((wx - 4, wz - 4), (wx + 4, wz - 4), (wx - 4, wz + 4), (wx + 4, wz + 4)):
        k.fill(x, 3, z, x, 10, z, "spruce_log")                             # gallery props
    for y, rr in ((19, 4.4), (20, 3.6), (21, 2.7), (22, 1.8), (23, 0.9)):   # cap
        k.disc(wx, wz, rr, y, "dark_oak_planks")
    k.set(wx, 24, wz, "dark_oak_fence")
    # sails: hub on the south face, four arms on the diagonals in the x-y plane
    hz, hy = wz + 6, 18
    k.fill(wx, hy, wz + 3, wx, hy, hz, k.b("dark_oak_log", axis="z"))
    k.set(wx, hy, hz, "dark_oak_planks")
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        for i in range(2, 25):
            t = i / 2
            x, y = wx + round(sx * t * 0.707), hy + round(sy * t * 0.707)
            k.set(x, y, hz, "stripped_spruce_log")
            if t >= 2.5:
                # cloth on the trailing side of the arm (turning clockwise from the south)
                for s_ in (1, 2, 3):
                    px, py = x + round(-sy * s_ * 0.707), y + round(sx * s_ * 0.707)
                    if 1 <= py < 30 and k.name(px, py, hz) == "air":
                        k.set(px, py, hz, "white_wool")
    k.reserve(wx - 8, wz - 8, wx + 8, wz + 8)
    # ---- red barn (west) with hay loft, ladder, big doors at both gable ends
    bx1, bz1, bx2, bz2 = 3, 25, 18, 35
    k.box(bx1, 1, bz1, bx2, 6, bz2, "red_terracotta")
    k.paint(bx1 + 1, bz1 + 1, bx2 - 1, bz2 - 1, "spruce_planks")
    for x in (bx1, bx2):
        for z in (bz1, bz2):
            k.fill(x, 1, z, x, 6, z, "white_terracotta")
    k.fill(bx1, 6, bz1, bx2, 6, bz2, "white_terracotta")
    k.air(bx1 + 1, 6, bz1 + 1, bx2 - 1, 6, bz2 - 1)
    k.roof_pitched(bx1, bz1, bx2, bz2, 7, "dark_oak_stairs", "red_terracotta")
    for x in (bx1, bx2):
        k.air(x, 1, 28, x, 4, 32)                                           # big doors
        k.fill(x, 5, 28, x, 5, 32, "white_terracotta")
    k.air(bx1 + 6, 1, bz2, bx1 + 7, 3, bz2)                                 # side door to the yard
    for x in range(bx1 + 2, bx2 - 1, 4):
        k.set(x, 3, bz1, "glass_pane")
        if not bx1 + 6 <= x <= bx1 + 7:
            k.set(x, 3, bz2, "glass_pane")
    k.fill(bx1 + 1, 5, bz1 + 1, bx1 + 7, 5, bz2 - 1, "spruce_planks")       # hay loft (west half)
    k.ladder(bx1 + 4, bz1 + 1, 1, 6, "s")
    k.fill(bx1 + 1, 6, bz1 + 1, bx1 + 7, 6, bz1 + 1, "spruce_fence") ; k.set(bx1 + 4, 6, bz1 + 1, k.b("ladder", facing="south"))
    k.fill(bx1 + 8, 6, bz1 + 1, bx1 + 8, 6, bz2 - 1, "spruce_fence")
    for x, z in ((bx1 + 1, bz2 - 1), (bx1 + 2, bz2 - 1), (bx1 + 1, bz2 - 2), (bx1 + 6, bz1 + 3), (bx1 + 6, bz1 + 4)):
        k.set(x, 6, z, "hay_block")
    k.fill(bx1, 6, 29, bx1, 7, 31, "air")                                   # hay door high in the west gable
    for x in (bx1 + 10, bx1 + 12):                                          # stalls
        k.fill(x, 1, bz1 + 1, x, 1, bz1 + 3, "spruce_fence")
    k.fill(bx1 + 10, 1, bz2 - 2, bx1 + 12, 1, bz2 - 1, "hay_block"); k.set(bx1 + 11, 2, bz2 - 1, "hay_block")
    k.reserve(bx1, bz1, bx2, bz2, 1)
    # ---- farmhouse (east): two storeys, porch
    fx1, fz1, fx2, fz2 = 46, 26, 58, 35
    k.house(fx1, fz1, fx2, fz2, 2, "birch_planks", "spruce_planks", band="stripped_spruce_log", glass="glass_pane",
            doors=("w", "s"), pitched="spruce_stairs", fh=4)
    for x in (fx1, fx2):
        for z in (fz1, fz2):
            k.fill(x, 1, z, x, 8, z, "stripped_spruce_log")
    k.fill(fx1 - 3, 0, fz1 + 2, fx1 - 1, 0, fz2 - 2, "spruce_planks")       # porch
    k.fill(fx1 - 3, 1, fz1 + 2, fx1 - 3, 3, fz1 + 2, "spruce_fence"); k.fill(fx1 - 3, 1, fz2 - 2, fx1 - 3, 3, fz2 - 2, "spruce_fence")
    k.fill(fx1 - 3, 4, fz1 + 2, fx1 - 1, 4, fz2 - 2, "spruce_slab")
    k.fill(fx2 - 2, 9, fz1 + 2, fx2 - 2, 14, fz1 + 2, "bricks")             # chimney
    k.set(fx1 + 3, 1, fz1 + 2, "crafting_table"); k.set(fx1 + 5, 1, fz1 + 2, "barrel")
    # ---- silo (north-west) and a tool shed (north-east)
    k.disc(13, 13, 2.6, 1, "light_gray_terracotta", 13)
    for y in (4, 8, 12):
        k.disc(13, 13, 2.6, y, "iron_block")
    k.disc(13, 13, 2.0, 14, "light_gray_concrete"); k.disc(13, 13, 1.0, 15, "light_gray_concrete")
    k.reserve(10, 10, 16, 16, 1)
    k.box(49, 1, 10, 55, 4, 15, "spruce_planks", roof="dark_oak_slab")
    k.air(49, 1, 12, 49, 3, 13); k.air(52, 1, 15, 52, 2, 15)
    k.set(53, 1, 11, "barrel"); k.set(54, 1, 11, "grindstone"); k.set(51, 1, 14, "composter")
    k.reserve(49, 10, 55, 15, 1)
    # ---- pond with a jetty and lily pads (south)
    for x in range(20, 45):
        for z in range(46, 61):
            if ((x - 32) / 10.5) ** 2 + ((z - 54) / 5.5) ** 2 <= 1:
                k.set(x, 0, z, "water")
                if r.random() < 0.08:
                    k.set(x, 1, z, "lily_pad")
            elif ((x - 32) / 11.8) ** 2 + ((z - 54) / 6.6) ** 2 <= 1:
                k.set(x, 0, z, r.choice(["mud", "grass_block", "coarse_dirt"]))
    k.fill(30, 0, 47, 31, 0, 53, "spruce_planks")
    k.fill(29, 1, 53, 32, 1, 53, "spruce_fence"); k.set(29, 1, 47, "spruce_log"); k.set(32, 1, 47, "spruce_log")
    for x, z in ((22, 50), (42, 57)):
        k.rock(x, z, 1, "mossy_cobblestone")
    k.reserve(20, 46, 44, 61)
    # ---- fields: fences with gaps, hay bale rows, sunflowers, meadow
    def field(x1, z1, x2, z2, gaps_n, gaps_s, gaps_w=(), gaps_e=()):
        k.fence(x1, z1, x2, z1, "oak_fence", gaps_n); k.fence(x1, z2, x2, z2, "oak_fence", gaps_s)
        k.fence(x1, z1, x1, z2, "oak_fence", gaps_w); k.fence(x2, z1, x2, z2, "oak_fence", gaps_e)
    # hay field (south-west)
    field(3, 44, 18, 60, (6,), (), (), (8,))
    for z in range(46, 60, 3):
        for x in range(5, 17, 4):
            if r.random() < 0.75:
                h = r.randint(1, 2)
                k.fill(x, 1, z, x + 1, h, z, k.b("hay_block", axis="x"))
    # sunflower field (south-east)
    field(45, 44, 60, 60, (6,), (), (8,), ())
    for z in range(46, 60, 2):
        for x in range(46, 60):
            if k.name(x, 0, z) == "grass_block" and r.random() < 0.7:
                _sunflower(k, x, z)
    k.reserve(3, 44, 18, 60); k.reserve(45, 44, 60, 60)
    # meadows round the windmill: flowers, short grass, scarecrows, hay piles
    k.fence(21, 18, 21, 36, "oak_fence", (5, 13)); k.fence(42, 18, 42, 36, "oak_fence", (5, 13))
    # tufts of grass only along fences, walls and buildings (the open meadow stays clear)
    solid1 = k.a[:, 1, :] != 0
    near = np.zeros_like(solid1)
    near[1:, :] |= solid1[:-1, :]; near[:-1, :] |= solid1[1:, :]; near[:, 1:] |= solid1[:, :-1]; near[:, :-1] |= solid1[:, 1:]
    for x, z in zip(*np.nonzero(near & ~solid1)):
        if k.name(x, 0, z) == "grass_block" and r.random() < 0.45:
            k.set(x, 1, z, r.choice(["short_grass", "short_grass", "fern", "dandelion", "poppy"]))
    def scarecrow(x, z):
        k.set(x, 1, z, "oak_fence"); k.set(x, 2, z, "hay_block"); k.set(x, 3, z, k.b("carved_pumpkin", facing="south"))
        k.set(x - 1, 2, z, "oak_fence"); k.set(x + 1, 2, z, "oak_fence")
    for x, z in ((10, 52), (52, 52), (26, 28), (37, 33)):
        k.air(x - 1, 1, z, x + 1, 3, z)
        scarecrow(x, z)
    def bales(x, z):
        k.fill(x, 1, z, x + 1, 1, z + 1, k.b("hay_block", axis="z"))
        if r.random() < 0.6:
            k.set(x, 2, z, "hay_block")
    k.scatter(6, bales, 22, 18, 41, 38, 2, 2, 2)
    # tractor + trailer by the barn, a hay wagon by the farmhouse
    tx, tz = 22, 38
    k.fill(tx, 1, tz, tx + 3, 1, tz + 1, "green_concrete"); k.fill(tx + 2, 2, tz, tx + 3, 3, tz + 1, "green_concrete")
    k.fill(tx + 2, 2, tz, tx + 2, 2, tz + 1, "glass"); k.set(tx, 2, tz, "iron_bars")
    k.set(tx, 1, tz - 1, "black_concrete"); k.set(tx + 3, 1, tz - 1, "black_concrete")
    k.set(tx, 1, tz + 2, "black_concrete"); k.set(tx + 3, 1, tz + 2, "black_concrete")
    k.fill(40, 1, 37, 44, 1, 38, "spruce_slab"); k.fill(40, 2, 37, 43, 2, 38, k.b("hay_block", axis="x"))
    k.set(39, 1, 37, "spruce_fence")
    # yard props: a well, woodpiles, troughs, crates
    k.fill(25, 1, 32, 27, 1, 34, "cobblestone"); k.set(26, 1, 33, "water")
    for x, z in ((25, 32), (27, 32), (25, 34), (27, 34)):
        k.fill(x, 2, z, x, 3, z, "oak_fence")
    k.fill(25, 4, 32, 27, 4, 34, "oak_slab")
    k.reserve(24, 31, 28, 35)
    k.fill(37, 1, 23, 39, 2, 23, k.b("oak_log", axis="x")); k.set(38, 3, 23, k.b("oak_log", axis="x"))
    k.fill(24, 1, 22, 24, 1, 24, k.b("spruce_log", axis="z")); k.set(24, 2, 23, k.b("spruce_log", axis="z"))
    k.fill(38, 1, 30, 39, 1, 30, "cauldron"); k.fill(19, 1, 38, 20, 1, 38, "cauldron")
    k.crates(36, 34, "barrel"); k.crates(28, 25, "barrel")
    # trees along the wall
    for x, z in ((5, 5), (22, 4), (43, 4), (59, 5), (4, 20), (60, 20), (59, 41), (4, 41)):
        if k.empty(x - 2, z - 2, x + 2, z + 2, 1, 6):
            k.tree(x, z, "oak" if (x + z) % 2 else "birch")
    return {}


CORAL_BLOCKS = ["tube_coral_block", "brain_coral_block", "bubble_coral_block", "fire_coral_block", "horn_coral_block"]
CORALS = ["tube_coral", "brain_coral", "bubble_coral", "fire_coral", "horn_coral", "tube_coral_fan", "brain_coral_fan",
          "fire_coral_fan", "horn_coral_fan", "bubble_coral_fan"]


def _stock_tank(k, cells, ytop, r, kelp=0.12, coral=0.18, jelly=0.0):
    """Fill tank water cells [(x, z)] from y 1 to ytop with sand floor, coral, kelp, seagrass and floating froglights."""
    wat = k.b("water")
    for x, z in cells:
        k.fill(x, 1, z, x, ytop, z, wat)
        k.set(x, 0, z, r.choice(["sand", "sand", "gravel"]))
    for x, z in cells:
        q = r.random()
        if q < kelp:
            h = r.randint(max(2, ytop - 3), ytop - 1)
            k.fill(x, 1, z, x, h - 1, z, "kelp_plant")
            k.set(x, h, z, k.b("kelp", age=str(r.randint(10, 24))))
        elif q < kelp + coral:
            k.set(x, 1, z, r.choice(CORAL_BLOCKS))
            if r.random() < 0.5:
                k.set(x, 2, z, k.b(r.choice(CORALS), waterlogged="true"))
        elif q < kelp + coral + 0.12:
            k.set(x, 1, z, "seagrass")
        elif q < kelp + coral + 0.12 + jelly:
            k.set(x, r.randint(3, ytop), z, "pearlescent_froglight")


@design("aquarium")
def aquarium(k):
    """Aquarium hall under one roof: the big ocean tank across the north with a glass walk tunnel through it, wall
    tanks along the west and east sides, the round reef tank in the middle with kelp columns round it, the gift shop
    (south-west), the dark jellyfish room (south-east) and the lobby with a whale model hanging over it."""
    n, r = k.n, k.r
    CEIL = 9
    k.ground("smooth_quartz")
    # floor pattern: teal wave paths
    for x in range(1, n - 1):
        z = int(round(44 + 1.5 * math.sin(x / 4)))
        k.fill(x, 0, z, x, 0, z + 1, "cyan_terracotta")
        z = int(round(20 + 1.2 * math.sin(x / 5 + 1)))
        k.fill(x, 0, z, x, 0, z, "light_blue_terracotta")
    k.border(CEIL - 1, "white_concrete")
    for y in (1, CEIL - 1):
        k.fill(0, y, 0, n - 1, y, 0, "dark_prismarine"); k.fill(0, y, n - 1, n - 1, y, n - 1, "dark_prismarine")
        k.fill(0, y, 0, 0, y, n - 1, "dark_prismarine"); k.fill(n - 1, y, 0, n - 1, y, n - 1, "dark_prismarine")
    k.fill(0, CEIL, 0, n - 1, CEIL, n - 1, "white_concrete")
    for z in range(4, n - 2, 7):
        for x in range(5, n - 4, 8):
            k.fill(x, CEIL, z, x + 1, CEIL, z, "pearlescent_froglight" if (x + z) % 3 else "ochre_froglight")
    # ---- the ocean tank (north) with the walk tunnel through it
    tx1, tz1, tx2, tz2 = 12, 1, 51, 17
    k.fill(tx1, 1, tz1, tx2, CEIL - 1, tz2, "glass")
    k.fill(tx1, 1, tz1, tx2, 1, tz2, "prismarine_bricks")                  # base course
    cells = [(x, z) for x in range(tx1 + 1, tx2) for z in range(tz1 + 1, tz2)]
    _stock_tank(k, cells, 7, r, kelp=0.1, coral=0.16, jelly=0.01)
    k.air(tx1 + 1, CEIL - 1, tz1 + 1, tx2 - 1, CEIL - 1, tz2 - 1)            # open top, glass rim only
    k.fill(tx1, 1, 7, tx2, 4, 11, "glass")                                  # tunnel shell
    k.air(tx1, 1, 8, tx2, 3, 10)
    k.paint(tx1, 8, tx2, 10, "light_blue_terracotta")
    for x in range(tx1 + 2, tx2 - 1, 6):
        k.fill(x, 1, 7, x, 4, 7, "prismarine_bricks"); k.fill(x, 1, 11, x, 4, 11, "prismarine_bricks")
        k.fill(x, 4, 7, x, 4, 11, "prismarine_bricks")
    # a sunken wreck and a reef ridge in the tank
    for x in range(18, 25):
        k.set(x, 1, 4, "dark_oak_planks")
        if x % 3:
            k.set(x, 2, 4, "dark_oak_planks")
    k.fill(20, 1, 3, 20, 5, 3, "stripped_dark_oak_log")
    for x in range(36, 46):
        k.fill(x, 1, 13, x, 1 + (x * 7) % 3, 14, r.choice(CORAL_BLOCKS))
    k.reserve(tx1, tz1, tx2, tz2, 1)
    # ---- wall tanks (west / east)
    for x1, x2, wx1, wx2 in ((1, 5, 1, 4), (n - 6, n - 2, n - 5, n - 2)):
        k.fill(x1, 1, 23, x2, 7, 41, "glass")
        k.fill(x1, 1, 23, x2, 1, 41, "prismarine_bricks")
        _stock_tank(k, [(x, z) for x in range(wx1, wx2 + 1) for z in range(24, 41)], 6, r, kelp=0.2, coral=0.2)
        k.fill(x1, 7, 23, x2, 7, 41, "prismarine_bricks")
        k.air(wx1, 7, 24, wx2, 7, 40)
        k.reserve(x1, 23, x2, 41, 1)
    # ---- round reef tank in the middle
    cx, cz = 31.5, 32.5
    ring, water = [], []
    for x in range(22, 42):
        for z in range(23, 43):
            d = math.hypot(x - cx, z - cz)
            if d < 5.0:
                water.append((x, z))
            elif d < 6.1:
                ring.append((x, z))
    for x, z in ring:
        k.fill(x, 1, z, x, CEIL - 1, z, "glass")
        k.set(x, 1, z, "prismarine_bricks"); k.set(x, CEIL - 1, z, "prismarine_bricks")
    _stock_tank(k, water, 8, r, kelp=0.18, coral=0.25, jelly=0.03)
    k.fill(31, 1, 32, 32, 4, 33, "brain_coral_block"); k.fill(31, 5, 32, 31, 6, 32, "tube_coral_block")
    k.fill(32, 5, 33, 32, 7, 33, "fire_coral_block")
    for x, z in ring:                                                         # skylight over it
        k.set(x, CEIL, z, "light_blue_stained_glass")
    for x, z in water:
        k.set(x, CEIL, z, "light_blue_stained_glass")
    for y, rr in ((CEIL + 1, 5.6), (CEIL + 2, 4.6), (CEIL + 3, 3.2), (CEIL + 4, 1.5)):      # glass dome on the roof
        for x in range(23, 41):
            for z in range(24, 42):
                d = math.hypot(x - cx, z - cz)
                if rr - 1.2 <= d < rr or (y == CEIL + 4 and d < rr):
                    k.set(x, y, z, "light_blue_stained_glass" if y < CEIL + 4 else "cyan_stained_glass")
    # roof: skylight over the ocean tank, teal wave stripes, plant room
    k.fill(tx1 + 2, CEIL, tz1 + 2, tx2 - 2, CEIL, tz2 - 2, "light_blue_stained_glass")
    for x in range(1, n - 1):
        for zz in (21, 46):
            z = int(round(zz + 1.3 * math.sin(x / 3.5)))
            if k.name(x, CEIL, z) == "white_concrete":
                k.set(x, CEIL, z, "cyan_concrete")
    k.fill(4, CEIL + 1, 50, 12, CEIL + 3, 57, "light_gray_concrete"); k.fill(5, CEIL + 4, 51, 11, CEIL + 4, 56, "iron_bars")
    k.reserve(25, 26, 38, 39, 1)
    # benches round it
    for x, z, f in ((24, 24, "south"), (37, 24, "south"), (24, 41, "north"), (37, 41, "north")):
        k.fill(x - 1, 1, z, x + 1, 1, z, k.b("quartz_stairs", facing=f))
    # kelp columns (3 x 3 glass pillars)
    for x, z in ((17, 26), (44, 26), (17, 38), (44, 38)):
        k.fill(x - 1, 1, z - 1, x + 1, CEIL - 1, z + 1, "glass")
        k.fill(x - 1, 1, z - 1, x + 1, 1, z + 1, "dark_prismarine"); k.fill(x - 1, CEIL - 1, z - 1, x + 1, CEIL - 1, z + 1, "dark_prismarine")
        k.set(x, 0, z, "sand"); k.fill(x, 1, z, x, 6, z, "kelp_plant"); k.set(x, 7, z, k.b("kelp", age="20"))
        k.reserve(x - 1, z - 1, x + 1, z + 1, 1)
    # ---- gift shop (south-west)
    sx1, sz1, sx2, sz2 = 3, 48, 19, 60
    k.box(sx1, 1, sz1, sx2, 4, sz2, "white_concrete", roof="cyan_terracotta")
    k.fill(sx1, 4, sz1, sx2, 4, sz2, "cyan_terracotta")
    k.air(sx1 + 1, 4, sz1 + 1, sx2 - 1, 4, sz2 - 1)
    for x in range(sx1 + 2, sx2 - 1):
        if x not in (8, 9, 14, 15):
            k.fill(x, 2, sz1, x, 3, sz1, "light_blue_stained_glass_pane")
    k.air(8, 1, sz1, 9, 3, sz1); k.air(14, 1, sz1, 15, 3, sz1); k.air(sx2, 1, 53, sx2, 3, 54)
    for x in range(sx1 + 2, sx2 - 2, 4):                                    # shelves with plush toys
        k.fill(x, 1, 52, x + 1, 2, 52, "bookshelf")
        k.set(x, 3, 52, r.choice(["light_blue_wool", "pink_wool", "yellow_wool", "gray_wool"]))
        k.set(x + 1, 3, 52, r.choice(["cyan_wool", "orange_wool", "white_wool"]))
    k.fill(sx1 + 1, 1, sz2 - 2, sx1 + 6, 1, sz2 - 2, "cyan_terracotta"); k.fill(sx1 + 1, 2, sz2 - 2, sx1 + 6, 2, sz2 - 2, "smooth_quartz_slab")
    k.set(sx1 + 3, 2, sz2 - 2, "light_gray_concrete")
    k.fill(sx1 + 9, 1, sz2 - 1, sx2 - 1, 2, sz2 - 1, "chiseled_bookshelf")
    k.reserve(sx1, sz1, sx2, sz2, 1)
    # ---- jellyfish room (south-east): dark walls, round tanks with glowing jellies
    jx1, jz1, jx2, jz2 = 44, 48, 60, 60
    k.box(jx1, 1, jz1, jx2, 5, jz2, "blue_terracotta", roof="blue_terracotta")
    k.air(48, 1, jz1, 49, 3, jz1); k.air(54, 1, jz1, 55, 3, jz1); k.air(jx1, 1, 53, jx1, 3, 54)
    k.paint(jx1 + 1, jz1 + 1, jx2 - 1, jz2 - 1, "black_concrete")
    for x, z in ((48, 52), (55, 52), (48, 57), (55, 57)):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k.fill(x + dx, 1, z + dz, x + dx, 5, z + dz, "light_blue_stained_glass")
        k.fill(x, 1, z, x, 4, z, "water"); k.set(x, 0, z, "sand")
        k.set(x, r.randint(2, 3), z, "pearlescent_froglight")
        k.set(x, 5, z, "dark_prismarine")
    k.reserve(jx1, jz1, jx2, jz2, 1)
    # ---- lobby (south centre): ticket desk, turnstiles, whale model under the roof
    k.fill(25, 1, 58, 38, 1, 58, "cyan_terracotta"); k.fill(25, 2, 58, 38, 2, 58, "smooth_quartz_slab")
    k.air(30, 1, 58, 33, 2, 58)
    for x in (27, 30, 33, 36):
        k.set(x, 1, 54, "iron_bars"); k.set(x + 1, 1, 54, "polished_diorite")
    k.fill(24, 1, n - 2, 39, 3, n - 2, "glass")                              # glass front
    wcx, wcz = 32, 50
    for x in range(20, 45):
        t = (x - 20) / 24
        rr = 2.4 * math.sin(math.pi * min(1, t * 1.15)) + 0.3
        for z in range(wcz - 4, wcz + 5):
            for y in range(5, 9):
                if ((z - wcz) / max(rr, 0.4)) ** 2 + ((y - 7) / max(rr * 0.8, 0.4)) ** 2 <= 1:
                    k.set(x, y, z, "light_gray_concrete" if y >= 7 else "white_concrete")
    k.fill(44, 7, wcz - 2, 45, 8, wcz + 2, "light_gray_concrete")             # tail flukes
    for x in (24, 36):
        k.set(x, CEIL - 1, wcz, "iron_chain")
    # roof columns and touch pools in the halls
    for x, z in ((21, 21), (41, 21), (21, 43), (41, 43), (8, 45), (54, 45)):
        k.fill(x, 1, z, x + 1, CEIL - 1, z + 1, "quartz_pillar")
        k.fill(x, 1, z, x + 1, 1, z + 1, "dark_prismarine"); k.fill(x, CEIL - 1, z, x + 1, CEIL - 1, z + 1, "dark_prismarine")
    for x1, z1 in ((26, 46), (33, 46)):
        k.fill(x1, 1, z1, x1 + 4, 1, z1 + 3, "prismarine_bricks")
        k.fill(x1 + 1, 1, z1 + 1, x1 + 3, 1, z1 + 2, "water")
        k.set(x1 + 1, 0, z1 + 1, "sand"); k.set(x1 + 3, 0, z1 + 2, "sand")
    # info desks / coral planters as cover in the halls
    for x, z in ((7, 9), (56, 9), (8, 18), (55, 18), (12, 44), (51, 44)):
        k.fill(x, 1, z, x + 1, 1, z + 1, "dark_prismarine")
        k.set(x, 2, z, "prismarine_slab"); k.set(x + 1, 2, z + 1, "prismarine_slab")
    return {}


_RAIL_SHAPE = {frozenset("ns"): "north_south", frozenset("ew"): "east_west", frozenset("se"): "south_east",
               frozenset("sw"): "south_west", frozenset("ne"): "north_east", frozenset("nw"): "north_west"}


def _rails(k, pts, y=1):
    """Rail track through the cells pts [(x, z), ...] (4-connected), corners shaped."""
    def dirn(a, b):
        dx, dz = b[0] - a[0], b[1] - a[1]
        return {(1, 0): "e", (-1, 0): "w", (0, 1): "s", (0, -1): "n"}[(dx, dz)]
    for i, p in enumerate(pts):
        ds = set()
        if i:
            ds.add(dirn(p, pts[i - 1]))
        if i + 1 < len(pts):
            ds.add(dirn(p, pts[i + 1]))
        if len(ds) == 1:
            ds.add({"n": "s", "s": "n", "e": "w", "w": "e"}[next(iter(ds))])
        k.set(p[0], y, p[1], k.b("rail", shape=_RAIL_SHAPE[frozenset(ds)], waterlogged="false"))


def _seg(a, b):
    """4-connected cells from a to b (straight along x or z)."""
    (x1, z1), (x2, z2) = a, b
    if x1 == x2:
        s = 1 if z2 >= z1 else -1
        return [(x1, z) for z in range(z1, z2 + s, s)]
    s = 1 if x2 >= x1 else -1
    return [(x, z1) for x in range(x1, x2 + s, s)]


@design("quarry")
def quarry(k):
    """Stone quarry: the floor is the pit bottom, stepped cliffs (strata of stone, andesite, tuff) rise in 3-block
    terraces round three sides, with stairs and ladders cut into the faces. Timber-framed mine shafts run inside the
    west and east cliffs, a minecart line leaves them, a conveyor belt climbs to the north rim, a gantry crane spans the
    pit with a block hanging from it; cut stone stacks, gravel heaps, a pool and the two-storey site office."""
    n, r = k.n, k.r
    k.ground("stone", ["andesite", "gravel", "cobblestone"], patches=30, rmin=1, rmax=3)
    # ---- terraces: height map (top block y) from the distance to each edge
    bands = {"n": [3, 3, 3, 3], "w": [3, 3, 3, 2], "e": [3, 3, 3, 2], "s": [3, 2]}
    levels = {"n": [12, 9, 6, 3], "w": [12, 9, 6, 3], "e": [12, 9, 6, 3], "s": [6, 3]}
    ph = {s_: r.random() * 6.28 for s_ in "nswe"}
    H = np.zeros((n, n), dtype=int)
    for x in range(n):
        for z in range(n):
            best = 0
            for side, dist, along in (("n", z, x), ("s", n - 1 - z, x), ("w", x, z), ("e", n - 1 - x, z)):
                jit = int(round(1.1 * math.sin(along / 6.0 + ph[side])))
                edge = 0
                for w, lv in zip(bands[side], levels[side]):
                    edge += w
                    if dist < edge + (jit if lv < levels[side][0] else 0):
                        best = max(best, lv)
                        break
            H[x, z] = best
    strata = {1: "stone", 2: "stone", 3: "stone", 4: "andesite", 5: "andesite", 6: "andesite", 7: "tuff", 8: "tuff",
              9: "tuff", 10: "stone", 11: "diorite", 12: "stone"}
    ids = {y: k.b(b) for y, b in strata.items()}
    tops = {3: k.b("gravel"), 6: k.b("smooth_stone"), 9: k.b("coarse_dirt"), 12: k.b("grass_block")}
    for x in range(n):
        for z in range(n):
            h = H[x, z]
            for y in range(1, h + 1):
                k.a[x, y, z] = ids[y]
            if h:
                k.a[x, h, z] = tops[h]
    # rim fence so nobody walks off the top
    for x in range(n):
        for z in (0, n - 1):
            k.set(x, H[x, z] + 1, z, "spruce_fence")
    for z in range(n):
        for x in (0, n - 1):
            k.set(x, H[x, z] + 1, z, "spruce_fence")
    k.occ[:, :] = H > 0
    # ---- access: stairs and ladders on the terrace faces
    def faces(lo):
        """Cells at level lo next to a cell at lo + 3 (toward the edge): (x, z, dx, dz)."""
        out = []
        for x in range(2, n - 2):
            for z in range(2, n - 2):
                if H[x, z] != lo:
                    continue
                for dx, dz in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                    if H[x + dx, z + dz] == lo + 3:
                        out.append((x, z, dx, dz))
        return out
    used = []
    def far(x, z, d):
        return all((x - a) ** 2 + (z - b) ** 2 >= d * d for a, b in used)
    for lo in (0, 3, 6, 9):
        cand = faces(lo)
        r.shuffle(cand)
        nst, nld = 0, 0
        for x, z, dx, dz in cand:
            if nst < 4 and far(x, z, 10):
                # stairs: 3 steps on the lower level, ending at the face
                cells = [(x - dx * i, z - dz * i) for i in range(2, -1, -1)]
                if all(0 < cx_ < n - 1 and 0 < cz_ < n - 1 and H[cx_, cz_] == lo for cx_, cz_ in cells) and \
                   all(H[cx_ - dz, cz_ - dx] == lo or H[cx_ - dz, cz_ - dx] > lo for cx_, cz_ in cells):
                    d_ = {(0, -1): "n", (0, 1): "s", (-1, 0): "w", (1, 0): "e"}[(dx, dz)]
                    sx_, sz_ = cells[0]
                    k.stairs_run(sx_, lo + 1, sz_, d_, 3, "cobblestone_stairs", fill="cobblestone")
                    for cx_, cz_ in cells:
                        H[cx_, cz_] = -1
                    used.append((x, z)); nst += 1
                    continue
            if nld < 3 and far(x, z, 8) and H[x - dx, z - dz] in (lo,):
                k.ladder(x, z, lo + 1, lo + 3, {(0, -1): "s", (0, 1): "n", (-1, 0): "e", (1, 0): "w"}[(dx, dz)])
                k.fill(x + dx, lo + 1, z + dz, x + dx, lo + 3, z + dz, "spruce_planks")    # boarded face behind it
                used.append((x, z)); nld += 1
    # ---- mine shafts inside the west and east cliffs (timber frames, rails, lanterns)
    def shaft(path, side):
        """path: corner points of the tunnel centre line (axis-aligned legs)."""
        cells = []
        for a_, b_ in zip(path, path[1:]):
            seg = _seg(a_, b_)
            cells += seg if not cells else seg[1:]
        for i, (x, z) in enumerate(cells):
            k.air(x - 2, 1, z - 2, x + 2, 4, z + 2)
            k.fill(x - 2, 0, z - 2, x + 2, 0, z + 2, "gravel")
        for i, (x, z) in enumerate(cells):
            k.fill(x - 1, 0, z - 1, x + 1, 0, z + 1, "gravel")
        # frames every 3 cells on straight stretches: posts left / right, a beam on top
        for i, (x, z) in enumerate(cells):
            if i % 3 or i == 0 or i == len(cells) - 1:
                continue
            px, pz = cells[i - 1]
            if px == x:          # running along z: posts at x +- 2
                k.fill(x - 2, 1, z, x - 2, 3, z, "oak_log"); k.fill(x + 2, 1, z, x + 2, 3, z, "oak_log")
                k.fill(x - 2, 4, z, x + 2, 4, z, k.b("stripped_oak_log", axis="x"))
                k.set(x, 3, z, k.b("lantern", hanging="true"))
            else:
                k.fill(x, 1, z - 2, x, 3, z - 2, "oak_log"); k.fill(x, 1, z + 2, x, 3, z + 2, "oak_log")
                k.fill(x, 4, z - 2, x, 4, z + 2, k.b("stripped_oak_log", axis="z"))
                k.set(x, 3, z, k.b("lantern", hanging="true"))
        return cells
    west = shaft([(12, 19), (5, 19), (5, 44), (12, 44)], "w")
    east = shaft([(n - 13, 19), (n - 6, 19), (n - 6, 44), (n - 13, 44)], "e")
    for cells in (west, east):
        _rails(k, cells)
        k.reserve(min(c[0] for c in cells) - 2, min(c[1] for c in cells) - 2, max(c[0] for c in cells) + 2, max(c[1] for c in cells) + 2)
    # portals: timber frame at each shaft mouth
    for x, z, ax in ((10, 19, "z"), (10, 44, "z"), (n - 11, 19, "z"), (n - 11, 44, "z")):
        k.fill(x, 1, z - 2, x, 4, z - 2, "spruce_log"); k.fill(x, 1, z + 2, x, 4, z + 2, "spruce_log")
        k.fill(x, 5, z - 2, x, 5, z + 2, k.b("spruce_log", axis="z"))
    # mine carts (cauldrons) and rails out onto the floor
    for x, z in ((8, 30), (n - 9, 36)):
        k.set(x, 1, z, "cauldron")
    for x in (5, n - 6):
        k.set(x, 1, 26, "cauldron")
    # ---- conveyor belt from the crusher up to the north rim
    bx = 41
    for i in range(26):
        z = 38 - i
        h = (i + 1) / 2
        y = int(h)
        top = "polished_blackstone_slab" if h > y else "polished_blackstone"
        yy = y + (1 if h > y else 0)
        if yy > 12:
            break
        if yy > H[bx, z]:
            k.air(bx, yy, z, bx + 1, yy + 3, z)
        if h > y:
            k.fill(bx, yy, z, bx + 1, yy, z, top)
        else:
            k.fill(bx, y, z, bx + 1, y, z, top)
        if i % 4 == 2 and yy > 2:
            k.fill(bx - 1, 1, z, bx - 1, yy - 1, z, "iron_bars"); k.fill(bx + 2, 1, z, bx + 2, yy - 1, z, "iron_bars")
    k.fill(bx - 1, 1, 39, bx + 2, 4, 42, "iron_block"); k.fill(bx - 1, 1, 39, bx + 2, 1, 42, "polished_blackstone")  # crusher
    k.fill(bx, 4, 39, bx + 1, 4, 41, "gravel")
    k.reserve(bx - 1, 12, bx + 2, 42, 1)
    # ---- gantry crane across the pit with a block on a chain
    gz = 28
    for lx in (17, 46):
        k.fill(lx, 1, gz, lx, 11, gz + 1, "orange_concrete")
        for y in range(2, 11, 3):
            k.fill(lx, y, gz, lx, y, gz + 1, "black_concrete")
        k.fill(lx - 1, 1, gz - 1, lx + 1, 1, gz + 2, "smooth_stone")
    k.fill(16, 12, gz, 47, 12, gz + 1, "orange_concrete")
    k.fill(29, 11, gz, 31, 11, gz + 1, "iron_block")                        # trolley
    k.fill(30, 6, gz, 30, 10, gz, "iron_chain")
    k.fill(29, 4, gz - 1, 31, 5, gz + 1, "smooth_stone")                    # the hanging stone block
    k.reserve(15, gz - 1, 48, gz + 2)
    # ---- site office: two stacked cabins with an outside stair
    ox1, oz1, ox2, oz2 = 15, 47, 23, 51
    for lv in (0, 1):
        y = 1 + lv * 4
        k.box(ox1, y, oz1, ox2, y + 2, oz2, "cyan_terracotta" if lv == 0 else "white_terracotta", roof="smooth_stone_slab")
        if lv:
            k.fill(ox1, y - 1, oz1, ox2, y - 1, oz2, "smooth_stone")
        k.windows(ox1, oz1, ox2, oz2, y + 1, 1, 3, "glass_pane")
    k.door(ox1, oz1, ox2, oz2, "n", w=1, at=ox1 + 2)
    k.air(ox2, 5, oz1 + 1, ox2, 6, oz1 + 1)
    k.stairs_run(ox2 + 1, 1, oz2, "n", 4, "spruce_stairs", fill="spruce_planks")
    k.fill(ox2 + 1, 4, oz1 + 1, ox2 + 1, 4, oz2 - 4, "spruce_planks")
    k.set(ox1 + 2, 1, oz2 - 1, "crafting_table")
    k.reserve(ox1, oz1, ox2 + 2, oz2, 1)
    # ---- gravel heaps, a pool, cut stone stacks, lamps
    for x, z, rr in ((22, 16, 3), (n - 21, 52, 3)):
        k.mound(x, z, rr, 3, "gravel", "gravel")
        k.reserve(x - rr, z - rr, x + rr, z + rr)
    for x in range(32, 39):
        for z in range(45, 51):
            if ((x - 35) / 3.6) ** 2 + ((z - 48) / 2.8) ** 2 <= 1 and not k.a[x, 1, z]:
                k.set(x, 0, z, "water")
    k.reserve(31, 44, 39, 51)
    def stack(x, z):
        b = r.choice(["smooth_stone", "stone", "polished_andesite", "stone_bricks"])
        k.fill(x, 1, z, x + 1, r.randint(1, 2), z + 1, b)
        if r.random() < 0.5:
            k.fill(x, 1, z + 2, x + 2, 1, z + 2, b)
    k.scatter(6, stack, 13, 14, n - 15, n - 9, 3, 3, 2)
    for x, z in ((22, 36), (n - 23, 22), (30, 15), (n - 30, 46)):
        if k.empty(x, z, x, z):
            k.lamp(x, z, 4, post="oak_fence")
    # spawns round the foot of the cliffs (keeps the pit floor open)
    tg = [(13, 31), (n - 14, 31), (15, 14), (32, 13), (48, 14), (13, 50), (28, 55), (40, 56), (51, 50), (31, 37),
          (22, 22), (41, 22)]
    return {"ffa": _ffa_near(k, tg)}


@design("frost")
def frost(k):
    """Ice fishing camp: a big frozen lake (packed ice and clear ice) fills the middle, fishing holes cut into it and
    small coloured fishing huts and pressure ridges on it; on the snowy shore the log lodge (north-west), an igloo
    (south-east), spruce woods, sleds, a snowman and a wooden pier reaching out onto the ice."""
    n, r = k.n, k.r
    k.ground("snow_block", ["podzol", "coarse_dirt"], patches=8, rmin=1, rmax=2)
    # snowbank round the camp with spruce posts
    k.border(2, "snow_block")
    for x in range(0, n, 6):
        k.fill(x, 1, 0, x, 3, 0, "spruce_log"); k.fill(x, 1, n - 1, x, 3, n - 1, "spruce_log")
    for z in range(0, n, 6):
        k.fill(0, 1, z, 0, 3, z, "spruce_log"); k.fill(n - 1, 1, z, n - 1, 3, z, "spruce_log")
    # ---- the frozen lake
    lx, lz, rx, rz = 31.5, 31.5, 24.0, 17.5
    lake = np.zeros((n, n), dtype=bool)
    for x in range(n):
        for z in range(n):
            e = ((x - lx) / rx) ** 2 + ((z - lz) / rz) ** 2
            if e <= 1:
                lake[x, z] = True
                k.set(x, 0, z, "packed_ice" if e > 0.55 or (x * 7 + z * 3) % 11 < 3 else "ice")
            elif e <= 1.12:
                k.set(x, 0, z, r.choice(["gravel", "snow_block", "stone"]))
    # cracks of clear ice
    for _ in range(5):
        x, z = r.randint(14, 49), r.randint(20, 43)
        for i in range(r.randint(5, 10)):
            if lake[x, z]:
                k.set(x, 0, z, "ice")
            x += r.choice((-1, 0, 1)); z += r.choice((-1, 0, 1))
    # ---- fishing huts on the ice (open doorway, window, tilted roof), each with a hole and a stool
    huts = [(14, 25, "red_terracotta", "e"), (22, 38, "blue_terracotta", "n"), (36, 22, "yellow_terracotta", "s"),
            (45, 34, "green_terracotta", "w")]
    for hx, hz, col, door in huts:
        k.box(hx, 1, hz, hx + 4, 3, hz + 4, "spruce_planks")
        k.fill(hx, 4, hz, hx + 4, 4, hz + 4, col)
        k.fill(hx, 5, hz + 1, hx + 4, 5, hz + 3, col)
        k.door(hx, hz, hx + 4, hz + 4, door, w=1, h=2)
        for side in "nsew":
            if side != door:
                if r.random() < 0.6:
                    k.door(hx, hz, hx + 4, hz + 4, side, y=2, w=1, h=1)
        k.set(hx + 2, 0, hz + 2, "water")
        k.set(hx + 1, 1, hz + 1, "barrel"); k.set(hx + 3, 1, hz + 3, k.b("lantern"))
        k.reserve(hx, hz, hx + 4, hz + 4, 1)
    # open fishing holes with gear (stool, rod post, bucket)
    holes = 0
    for _ in range(400):
        if holes >= 6:
            break
        x, z = r.randint(10, 53), r.randint(17, 46)
        if lake[x - 2:x + 3, z - 2:z + 3].all() and k.free(x, z, x + 1, z + 1, 2) and k.empty(x - 1, z - 1, x + 2, z + 2):
            w = r.choice((0, 1))
            k.fill(x, 0, z, x + w, 0, z + w, "water")
            if r.random() < 0.7:
                k.set(x - 1, 1, z, "spruce_fence")
            if r.random() < 0.5:
                k.set(x + w + 1, 1, z + w, "barrel")
            k.reserve(x - 1, z - 1, x + w + 1, z + w + 1)
            holes += 1
    # pressure ridges: broken slabs of ice pushed up
    for _ in range(5):
        x, z = r.randint(12, 51), r.randint(18, 45)
        if not lake[x, z]:
            continue
        ln = r.randint(3, 6)
        along = r.random() < 0.5
        for i in range(ln):
            px, pz = (x + i, z + (i // 3)) if along else (x + (i // 3), z + i)
            if 1 < px < n - 2 and 1 < pz < n - 2 and lake[px, pz] and not k.occ[px, pz] and not k.a[px, 1, pz] and k.name(px, 0, pz) != "water":
                k.fill(px, 1, pz, px, r.randint(1, 2), pz, r.choice(["packed_ice", "packed_ice", "ice"]))
    # ---- the pier from the south shore onto the ice
    k.fill(29, 1, 44, 33, 1, 55, "spruce_slab")
    for z in range(44, 56, 4):
        k.set(28, 1, z, "spruce_log"); k.set(34, 1, z, "spruce_log")
        k.set(28, 2, z, "spruce_fence"); k.set(34, 2, z, "spruce_fence")
    k.set(28, 3, 44, k.b("lantern")); k.set(34, 3, 44, k.b("lantern"))
    k.reserve(28, 44, 34, 55)
    # ---- log lodge (north-west shore): log walls, stone chimney, pitched roof, porch
    x1, z1, x2, z2 = 3, 2, 18, 11
    k.box(x1, 1, z1, x2, 5, z2, "spruce_log")
    for y in range(1, 6):
        k.fill(x1 + 1, y, z1, x2 - 1, y, z1, k.b("stripped_spruce_log" if y % 2 else "spruce_log", axis="x"))
        k.fill(x1 + 1, y, z2, x2 - 1, y, z2, k.b("stripped_spruce_log" if y % 2 else "spruce_log", axis="x"))
        k.fill(x1, y, z1 + 1, x1, y, z2 - 1, k.b("stripped_spruce_log" if y % 2 else "spruce_log", axis="z"))
        k.fill(x2, y, z1 + 1, x2, y, z2 - 1, k.b("stripped_spruce_log" if y % 2 else "spruce_log", axis="z"))
    k.paint(x1 + 1, z1 + 1, x2 - 1, z2 - 1, "spruce_planks")
    k.roof_pitched(x1, z1, x2, z2, 6, "dark_oak_stairs", "spruce_planks")
    k.windows(x1, z1, x2, z2, 2, 2, 4, "glass_pane")
    k.door(x1, z1, x2, z2, "s", w=2); k.door(x1, z1, x2, z2, "e", w=1)
    k.fill(x1 + 1, 1, z1 + 1, x1 + 3, 1, z1 + 2, "cobblestone"); k.fill(x1 + 2, 2, z1 + 1, x1 + 2, 13, z1 + 1, "cobblestone")
    k.set(x1 + 2, 1, z1 + 2, "furnace")
    k.fill(x1 + 6, 1, z1 + 3, x1 + 9, 1, z1 + 4, "spruce_planks"); k.fill(x1 + 6, 2, z1 + 3, x1 + 9, 2, z1 + 4, "spruce_slab")
    k.fill(x1 + 5, 1, z1 + 3, x1 + 5, 1, z1 + 4, k.b("spruce_stairs", facing="west"))
    k.fill(x1 + 1, 1, z2 - 2, x1 + 2, 1, z2 - 1, "red_wool")
    k.fill(x1 + 2, 0, z2 + 1, x2 - 2, 0, z2 + 3, "spruce_planks")                   # porch
    for px in (x1 + 2, x2 - 2):
        k.fill(px, 1, z2 + 3, px, 4, z2 + 3, "spruce_fence")
    k.fill(x1 + 2, 5, z2 + 1, x2 - 2, 5, z2 + 3, "spruce_slab")
    k.reserve(x1, z1, x2, z2 + 3, 1)
    # ---- igloo (south-east shore)
    ix, iz = 51, 53
    for x in range(ix - 6, ix + 7):
        for z in range(iz - 6, iz + 7):
            for y in range(1, 6):
                d = math.sqrt((x - ix) ** 2 + (z - iz) ** 2 + ((y - 0.5) * 1.25) ** 2)
                if d < 5.6:
                    k.set(x, y, z, "snow_block" if d >= 4.5 else "air")
    k.air(ix - 1, 1, iz - 6, ix + 1, 2, iz - 3)                               # entrance tunnel (north)
    k.fill(ix - 2, 1, iz - 7, ix - 2, 3, iz - 5, "snow_block"); k.fill(ix + 2, 1, iz - 7, ix + 2, 3, iz - 5, "snow_block")
    k.fill(ix - 1, 3, iz - 7, ix + 1, 3, iz - 5, "snow_block")
    k.air(ix - 1, 1, iz - 7, ix + 1, 2, iz - 7)
    k.paint(ix - 3, iz - 3, ix + 3, iz + 3, "white_wool")
    k.set(ix, 1, iz + 2, k.b("lantern")); k.set(ix - 2, 1, iz, "barrel")
    k.reserve(ix - 6, iz - 8, ix + 6, iz + 6)
    # ---- spruce woods on the shores, snowy rocks, sleds, a snowman, firewood
    def spruce(x, z):
        k.tree(x, z, "spruce", r.randint(6, 9))
    k.scatter(6, spruce, 3, 3, 26, 13, 1, 1, 3)
    k.scatter(6, spruce, 36, 3, n - 4, 12, 1, 1, 3)
    k.scatter(5, spruce, 3, 50, 26, n - 4, 1, 1, 3)
    k.scatter(3, spruce, 36, 50, 42, n - 4, 1, 1, 3)
    k.scatter(3, spruce, 2, 16, 6, 46, 1, 1, 3)
    k.scatter(3, spruce, n - 7, 16, n - 3, 46, 1, 1, 3)
    def snowrock(x, z):
        k.rock(x, z, 1, "stone")
        k.set(x, 3, z, k.b("snow", layers="2"))
    k.scatter(4, snowrock, 4, 4, n - 5, n - 5, 2, 2, 2)
    def sled(x, z):
        k.fill(x, 1, z, x, 1, z + 2, "spruce_slab"); k.set(x, 1, z + 3, k.b("spruce_stairs", facing="north"))
        k.fill(x + 1, 1, z, x + 1, 1, z + 2, "spruce_slab"); k.set(x + 1, 1, z + 3, k.b("spruce_stairs", facing="north"))
        k.set(x, 2, z, "barrel")
    for x, z in ((22, 8), (40, 54), (8, 46)):
        if k.empty(x, z, x + 1, z + 3) and not k.occ[x:x + 2, z:z + 4].any():
            sled(x, z); k.reserve(x, z, x + 1, z + 3)
    k.set(24, 1, 52, "snow_block"); k.set(24, 2, 52, "snow_block"); k.set(24, 3, 52, k.b("carved_pumpkin", facing="north"))
    k.fill(37, 1, 9, 41, 2, 10, k.b("spruce_log", axis="x")); k.fill(38, 3, 9, 40, 3, 10, k.b("spruce_log", axis="x"))
    k.crates(44, 9, "barrel"); k.crates(16, 55, "barrel")
    # snow layers on the shore
    solid1 = (k.a[:, 1, :] != 0)
    near = np.zeros_like(solid1)
    near[1:, :] |= solid1[:-1, :]; near[:-1, :] |= solid1[1:, :]; near[:, 1:] |= solid1[:, :-1]; near[:, :-1] |= solid1[:, 1:]
    for x, z in zip(*np.nonzero(near & ~solid1 & ~lake)):
        if k.name(x, 0, z) in ("snow_block", "podzol", "coarse_dirt") and r.random() < 0.6:
            k.set(x, 1, z, k.b("snow", layers=str(r.choice((1, 1, 2)))))
    for x, z in ((26, 15), (37, 48)):
        k.lamp(x, z, 4, post="spruce_fence")
    # spawns round the shore (the open ice in the middle is the killing ground)
    tg = [(lx + math.cos(t) * rx * 1.12, lz + math.sin(t) * rz * 1.12) for t in [i * math.pi / 6 + 0.26 for i in range(12)]]
    return {"ffa": _ffa_near(k, tg)}


def _statue(k, x, z, face="south"):
    k.set(x, 1, z, "chiseled_stone_bricks")
    k.fill(x, 2, z, x, 3, z, "polished_diorite")
    k.set(x, 4, z, k.b("skeleton_skull", rotation={"south": "0", "west": "4", "north": "8", "east": "12"}[face]))


@design("maze")
def maze(k):
    """Hedge maze: leaf walls 3 high round 3-wide gravel-and-grass corridors (a braided maze, so there are loops and
    a few dead ends with statues), a garden path round the outside with four rose-arch entrances, the stone
    courtyard with a two-tier fountain and statues in the middle (four arched openings), a gazebo (north-west), a
    rose garden (south-east) and two viewing platforms (north-east, south-west) that look over the hedges."""
    n, r = k.n, k.r
    k.ground("grass_block", ["coarse_dirt", "moss_block"], patches=12, rmin=1, rmax=2)
    k.border(4, "stone_bricks", top="stone_brick_slab")
    k.fill(0, 1, 0, n - 1, 1, 0, "mossy_stone_bricks"); k.fill(0, 1, n - 1, n - 1, 1, n - 1, "mossy_stone_bricks")
    k.fill(1, 1, 1, n - 2, 4, 1, "stone_bricks"); k.fill(1, 1, n - 2, n - 2, 4, n - 2, "stone_bricks")
    k.fill(1, 1, 1, 1, 4, n - 2, "stone_bricks"); k.fill(n - 2, 1, 1, n - 2, 4, n - 2, "stone_bricks")
    k.paint(2, 2, n - 3, n - 3, "gravel")
    k.paint(5, 5, 57, 57, "grass_block")
    NC, W0 = 13, 5                                    # 13 x 13 cells, wall lines at 5 + 4 i
    def cx0(c):
        return W0 + 1 + 4 * c                         # first corridor block of cell c
    court = {(c, q) for c in range(4, 9) for q in range(4, 9)}
    rooms = {"nw": {(0, 0), (1, 0), (0, 1), (1, 1)}, "ne": {(11, 0), (12, 0), (11, 1), (12, 1)},
             "sw": {(0, 11), (1, 11), (0, 12), (1, 12)}, "se": {(11, 11), (12, 11), (11, 12), (12, 12)}}
    special = set(court)
    for v in rooms.values():
        special |= v
    hedge, hedge2 = k.b("oak_leaves"), k.b("azalea_leaves")
    k.fill(W0, 1, W0, W0 + 4 * NC, 3, W0 + 4 * NC, hedge)
    for _ in range(40):                               # a few azalea patches in the hedge
        x, z = r.randint(W0, W0 + 4 * NC - 3), r.randint(W0, W0 + 4 * NC - 3)
        k.a[x:x + 3, 1:4, z:z + 3][k.a[x:x + 3, 1:4, z:z + 3] == hedge] = hedge2
    # perfect maze over the normal cells (iterative backtracker), then braid
    cells = [(c, q) for c in range(NC) for q in range(NC) if (c, q) not in special]
    links = set()
    seen = {cells[0]}
    stack = [cells[0]]
    while stack:
        c, q = stack[-1]
        nb = [(c + dc, q + dq) for dc, dq in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= c + dc < NC and 0 <= q + dq < NC and (c + dc, q + dq) not in special and (c + dc, q + dq) not in seen]
        if not nb:
            stack.pop()
            continue
        nxt = r.choice(nb)
        links.add(frozenset(((c, q), nxt)))
        seen.add(nxt)
        stack.append(nxt)
    def deg(cell):
        return sum(1 for l in links if cell in l)
    for cell in cells:                                # braid: open most dead ends into a loop
        if deg(cell) == 1 and r.random() < 0.7:
            c, q = cell
            opts = [(c + dc, q + dq) for dc, dq in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if 0 <= c + dc < NC and 0 <= q + dq < NC and (c + dc, q + dq) not in special
                    and frozenset((cell, (c + dc, q + dq))) not in links]
            if opts:
                links.add(frozenset((cell, r.choice(opts))))
    for _ in range(18):                               # and some extra cross links
        c, q = r.choice(cells)
        dc, dq = r.choice(((1, 0), (0, 1)))
        if (c + dc, q + dq) in cells:
            links.add(frozenset(((c, q), (c + dc, q + dq))))
    # room / courtyard openings into the maze
    extra = [((6, 3), (6, 4)), ((6, 9), (6, 8)), ((3, 6), (4, 6)), ((9, 6), (8, 6)),            # courtyard
             ((1, 2), (1, 1)), ((2, 0), (1, 0)), ((11, 2), (11, 1)), ((10, 1), (11, 1)),
             ((1, 10), (1, 11)), ((2, 12), (1, 12)), ((11, 10), (11, 11)), ((10, 11), (11, 11))]
    for a_, b_ in extra:
        links.add(frozenset((a_, b_)))
    # carve cells and links
    for c, q in cells:
        k.air(cx0(c), 1, cx0(q), cx0(c) + 2, 3, cx0(q) + 2)
    for l in links:
        (c1, q1), (c2, q2) = sorted(l)
        if c1 != c2:
            wx = W0 + 4 * c2
            k.air(wx, 1, cx0(q1), wx, 3, cx0(q1) + 2)
        else:
            wz = W0 + 4 * q2
            k.air(cx0(c1), 1, wz, cx0(c1) + 2, 3, wz)
    # corridor floor: gravel strips on grass
    for c, q in cells:
        if r.random() < 0.5:
            k.paint(cx0(c), cx0(q), cx0(c) + 2, cx0(q) + 2, "dirt_path" if r.random() < 0.5 else "grass_block")
    # rooms and courtyard: open them up
    for name, cs in rooms.items():
        c1, q1 = min(cs)
        k.air(cx0(c1), 1, cx0(q1), cx0(c1) + 6, 3, cx0(q1) + 6)
    k.air(cx0(4), 1, cx0(4), cx0(8) + 2, 3, cx0(8) + 2)
    # four entrances from the outer path (middle of each side) with rose arches
    mid = cx0(6)
    gates = [(mid, W0, "x"), (mid, W0 + 4 * NC, "x"), (W0, mid, "z"), (W0 + 4 * NC, mid, "z")]
    for gx, gz, ax in gates:
        if ax == "x":
            k.air(gx, 1, gz, gx + 2, 3, gz)
            k.fill(gx - 1, 4, gz, gx + 3, 4, gz, "flowering_azalea_leaves"); k.fill(gx, 5, gz, gx + 2, 5, gz, "cherry_leaves")
            k.fill(gx - 1, 1, gz, gx - 1, 3, gz, "dark_oak_fence"); k.fill(gx + 3, 1, gz, gx + 3, 3, gz, "dark_oak_fence")
        else:
            k.air(gx, 1, gz, gx, 3, gz + 2)
            k.fill(gx, 4, gz - 1, gx, 4, gz + 3, "flowering_azalea_leaves"); k.fill(gx, 5, gz, gx, 5, gz + 2, "cherry_leaves")
            k.fill(gx, 1, gz - 1, gx, 3, gz - 1, "dark_oak_fence"); k.fill(gx, 1, gz + 3, gx, 3, gz + 3, "dark_oak_fence")
    # arches over the courtyard openings too
    for c, q, ax in ((6, 4, "x"), (6, 9, "x"), (4, 6, "z"), (9, 6, "z")):
        if ax == "x":
            wz = W0 + 4 * q
            k.fill(cx0(c) - 1, 4, wz, cx0(c) + 3, 4, wz, "flowering_azalea_leaves")
        else:
            wx = W0 + 4 * c
            k.fill(wx, 4, cx0(q) - 1, wx, 4, cx0(q) + 3, "flowering_azalea_leaves")
    # ---- courtyard: paving, two-tier fountain, statues, benches
    q1, q2 = cx0(4), cx0(8) + 2
    ccx = ccz = (q1 + q2) / 2
    k.paint(q1, q1, q2, q2, "polished_andesite")
    for x in range(q1, q2 + 1):
        for z in range(q1, q2 + 1):
            d = math.hypot(x - ccx, z - ccz)
            if (x + z) % 2 == 0 and d > 6:
                k.set(x, 0, z, "stone_bricks")
            if 5.0 <= d < 6.0:
                k.set(x, 0, z, "mossy_stone_bricks")
    for x in range(q1, q2 + 1):
        for z in range(q1, q2 + 1):
            d = math.hypot(x - ccx, z - ccz)
            if 3.0 <= d < 4.1:
                k.set(x, 1, z, "stone_bricks")
            elif d < 3.0:
                k.set(x, 1, z, "water"); k.set(x, 0, z, "prismarine_bricks")
    ix, iz = int(ccx), int(ccz)
    k.fill(ix, 1, iz, ix, 3, iz, "chiseled_stone_bricks")
    k.fill(ix - 1, 4, iz - 1, ix + 1, 4, iz + 1, "stone_bricks"); k.set(ix, 4, iz, "water")
    k.reserve(ix - 4, iz - 4, ix + 4, iz + 4)
    for x, z, f in ((q1 + 1, q1 + 1, "south"), (q2 - 1, q1 + 1, "south"), (q1 + 1, q2 - 1, "north"), (q2 - 1, q2 - 1, "north")):
        _statue(k, x, z, f)
        k.set(x + (1 if x < ccx else -1), 0, z, "chiseled_stone_bricks")
    for x, z in ((ix - 6, ix - 6), (ix + 4, ix - 6), (ix - 6, ix + 6), (ix + 4, ix + 6)):
        k.fill(x, 1, z, x + 2, 1, z, k.b("spruce_stairs", facing="north" if z < ccz else "south"))
    # ---- gazebo (north-west room)
    gx, gz = cx0(0) + 3, cx0(0) + 3
    k.disc(gx, gz, 3.4, 0, "smooth_stone")
    for i in range(8):
        t = i * math.pi / 4
        px, pz = int(round(gx + 3 * math.cos(t))), int(round(gz + 3 * math.sin(t)))
        if i % 2 == 0:
            k.fill(px, 1, pz, px, 3, pz, "birch_fence")
    for y, rr, b in ((4, 3.6, "dark_oak_planks"), (5, 2.5, "dark_oak_planks"), (6, 1.4, "dark_oak_slab")):
        k.disc(gx, gz, rr, y, b)
    k.set(gx, 7, gz, "dark_oak_fence")
    k.fill(gx - 1, 1, gz - 1, gx + 1, 1, gz - 1, k.b("birch_stairs", facing="north"))
    k.set(gx, 3, gz, k.b("lantern", hanging="true"))
    k.reserve(gx - 4, gz - 4, gx + 4, gz + 4)
    # ---- rose garden (south-east room): rose bushes, peonies, a statue, a bench
    sx0, sz0 = cx0(11), cx0(11)
    for x in range(sx0, sx0 + 7):
        for z in range(sz0, sz0 + 7):
            if (x - sx0) in (0, 6) or (z - sz0) in (0, 6):
                if (x + z) % 2 == 0 and k.name(x, 0, z) == "grass_block":
                    k.set(x, 1, z, k.b("rose_bush" if (x * z) % 3 else "peony", half="lower"))
                    k.set(x, 2, z, k.b("rose_bush" if (x * z) % 3 else "peony", half="upper"))
    k.paint(sx0 + 1, sz0 + 1, sx0 + 5, sz0 + 5, "dirt_path")
    _statue(k, sx0 + 3, sz0 + 3, "north")
    k.fill(sx0 + 2, 1, sz0 + 5, sx0 + 4, 1, sz0 + 5, k.b("spruce_stairs", facing="south"))
    k.reserve(sx0, sz0, sx0 + 6, sz0 + 6)
    # ---- viewing platforms (north-east and south-west rooms)
    for c, q in ((11, 0), (0, 11)):
        x0, z0 = cx0(c) + 1, cx0(q) + 1
        k.fill(x0, 4, z0, x0 + 4, 4, z0 + 4, "spruce_planks")
        for px, pz in ((x0, z0), (x0 + 4, z0), (x0, z0 + 4), (x0 + 4, z0 + 4)):
            k.fill(px, 1, pz, px, 3, pz, "spruce_log")
        k.fill(x0 + 2, 1, z0 + 2, x0 + 2, 3, z0 + 2, "spruce_log")                   # centre post
        k.ladder(x0 + 2, z0 + 3, 1, 4, "s")
        for x in range(x0, x0 + 5):
            for z in (z0, z0 + 4):
                k.set(x, 5, z, "spruce_fence")
        for z in range(z0, z0 + 5):
            k.set(x0, 5, z, "spruce_fence"); k.set(x0 + 4, 5, z, "spruce_fence")
        k.set(x0 + 2, 5, z0 + 4, "air")
        k.set(x0, 6, z0, k.b("lantern")); k.set(x0 + 4, 6, z0 + 4, k.b("lantern"))
        k.reserve(x0 - 1, z0 - 1, x0 + 5, z0 + 5)
    # ---- dead ends: statues, benches, flower patches
    dead = [cell for cell in cells if deg(cell) == 1]
    for i, (c, q) in enumerate(dead):
        x, z = cx0(c) + 1, cx0(q) + 1
        if i % 3 == 0:
            _statue(k, x, z)
        elif i % 3 == 1:
            k.paint(x - 1, z - 1, x + 1, z + 1, "grass_block")
            k.flowers(x - 1, z - 1, x + 1, z + 1, 0.6, ("poppy", "cornflower", "allium", "azure_bluet"))
        else:
            k.set(x, 0, z, "grass_block"); k.set(x, 1, z, "flowering_azalea")
    # lamps along the outer path
    for t in range(6, n - 6, 10):
        for x, z in ((3, t), (n - 4, t), (t, 3), (t, n - 4)):
            if k.empty(x, z, x, z):
                k.lamp(x, z, 3, post="dark_oak_fence")
    return {}
