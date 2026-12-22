"""Medium team maps (128 x 128), part 3 (2026-12-16 map redesign): launch, western, bay, oilrig, monastery, safari,
cathedral. One compose function per map (rules: mapkit.py docstring).

Coordinates: x 0..127 east, z 0..127 south, y 0 = floor. Defenders (blue) spawn in the top strip (z 3..12), attackers
(red) in the bottom strip (z 115..124); bomb sites A (west) and B (east) lie on the defenders' half (z 18..53).
"""
import math

import numpy as np

from mapreg import design


# ====================================================================== shared helpers
def _sphere(k, cx, cy, cz, r, blk):
    """Solid ball."""
    n, h = k.n, k.h
    x1, x2 = max(0, int(cx - r - 1)), min(n - 1, int(cx + r + 1))
    y1, y2 = max(0, int(cy - r - 1)), min(h - 2, int(cy + r + 1))
    z1, z2 = max(0, int(cz - r - 1)), min(n - 1, int(cz + r + 1))
    xs, ys, zs = np.ogrid[x1:x2 + 1, y1:y2 + 1, z1:z2 + 1]
    m = (xs - cx) ** 2 + (ys - cy) ** 2 + (zs - cz) ** 2 <= r * r + r * 0.6
    k.a[x1:x2 + 1, y1:y2 + 1, z1:z2 + 1][m] = k._id(blk)


def _ellipsoid(k, cx, cy, cz, rx, ry, rz, blk, ymin=1):
    n, h = k.n, k.h
    x1, x2 = max(0, int(cx - rx - 1)), min(n - 1, int(cx + rx + 1))
    y1, y2 = max(ymin, int(cy - ry - 1)), min(h - 2, int(cy + ry + 1))
    z1, z2 = max(0, int(cz - rz - 1)), min(n - 1, int(cz + rz + 1))
    if y1 > y2:
        return
    xs, ys, zs = np.ogrid[x1:x2 + 1, y1:y2 + 1, z1:z2 + 1]
    m = ((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2 + ((zs - cz) / rz) ** 2 <= 1.0
    k.a[x1:x2 + 1, y1:y2 + 1, z1:z2 + 1][m] = k._id(blk)


def _tube(k, cx, cz, r, y1, y2, blk):
    """Hollow upright cylinder (wall 1 thick)."""
    k.disc(cx, cz, r, y1, blk, y2)
    k.disc(cx, cz, r - 1, y1, 0, y2)


def _line3(k, p1, p2, blk, w=1):
    """3D straight line of blocks (w: square cross-section)."""
    (x1, y1, z1), (x2, y2, z2) = p1, p2
    steps = int(max(abs(x2 - x1), abs(y2 - y1), abs(z2 - z1)) * 2) + 1
    bid = k._id(blk)
    for i in range(steps + 1):
        t = i / steps
        x, y, z = round(x1 + (x2 - x1) * t), round(y1 + (y2 - y1) * t), round(z1 + (z2 - z1) * t)
        k.g.fill(x, y, z, x + w - 1, y, z + w - 1, bid)


def _tufts(k, x1, z1, x2, z2, chance, kinds=("short_grass",), skip=None):
    """Plants on soil (grass / dirt / podzol ...) where the column above is empty."""
    soil = {"grass_block", "dirt", "coarse_dirt", "podzol", "moss_block", "rooted_dirt", "mud"}
    for x in range(max(x1, 1), min(x2, k.n - 2) + 1):
        for z in range(max(z1, 1), min(z2, k.n - 2) + 1):
            if skip and skip(x, z):
                continue
            if k.r.random() < chance and not k.a[x, 1:4, z].any() and k.name(x, 0, z) in soil:
                k.set(x, 1, z, k.r.choice(kinds))


def _rail_box(k, x1, z1, x2, z2, y, blk, skip=()):
    """Railing on the 4 edges of a rectangle at height y; skip = [(x1, z1, x2, z2)] openings."""
    for xa, za, xb, zb in ((x1, z1, x2, z1), (x1, z2, x2, z2), (x1, z1, x1, z2), (x2, z1, x2, z2)):
        k.fill(xa, y, za, xb, y, zb, blk)
    for sx1, sz1, sx2, sz2 in skip:
        k.air(sx1, y, sz1, sx2, y, sz2)


def _roof_z(k, x1, z1, x2, z2, y, stair, gable):
    """Gable roof with the ridge along z (k.roof_pitched has it along x)."""
    w = x2 - x1
    for i in range((w + 2) // 2):
        yy = y + i
        if yy >= k.h - 1:
            break
        xa, xb = x1 - 1 + i, x2 + 1 - i
        if xa > xb:
            break
        k.fill(xa, yy, z1 - 1, xa, yy, z2 + 1, k.b(stair, facing="east"))
        k.fill(xb, yy, z1 - 1, xb, yy, z2 + 1, k.b(stair, facing="west"))
        if xa + 1 <= xb - 1:
            k.fill(xa + 1, yy, z1, xb - 1, yy, z1, gable)
            k.fill(xa + 1, yy, z2, xb - 1, yy, z2, gable)
        if xa == xb or xa + 1 == xb:
            k.fill(xa, yy, z1 - 1, xb, yy, z2 + 1, k.b(stair.replace("_stairs", "_slab")))


def _hipped(k, x1, z1, x2, z2, y, blk, top=None):
    """Pyramid / hipped roof of full blocks stepping in by 1 each layer."""
    i = 0
    while x1 + i <= x2 - i and z1 + i <= z2 - i and y + i < k.h - 1:
        k.fill(x1 + i, y + i, z1 + i, x2 - i, y + i, z2 - i, blk)
        k.air(x1 + i + 1, y + i, z1 + i + 1, x2 - i - 1, y + i, z2 - i - 1) if i == 0 and False else None
        i += 1
    if top and y + i < k.h - 1:
        k.set((x1 + x2) // 2, y + i, (z1 + z2) // 2, top)


def _flags(k, x1, z1, x2, z2, y, colors, post="spruce_fence"):
    """A string of hanging flags between two posts (posts y1..y, chain at y, wool flags below it)."""
    k.fill(x1, 1, z1, x1, y, z1, post)
    k.fill(x2, 1, z2, x2, y, z2, post)
    along_x = abs(x2 - x1) >= abs(z2 - z1)
    ch = k.b("iron_chain", axis="x" if along_x else "z")
    if along_x:
        k.fill(min(x1, x2) + 1, y, z1, max(x1, x2) - 1, y, z1, ch)
        for i, x in enumerate(range(min(x1, x2) + 1, max(x1, x2), 2)):
            k.set(x, y - 1, z1, colors[i % len(colors)])
    else:
        k.fill(x1, y, min(z1, z2) + 1, x1, y, max(z1, z2) - 1, ch)
        for i, z in enumerate(range(min(z1, z2) + 1, max(z1, z2), 2)):
            k.set(x1, y - 1, z, colors[i % len(colors)])


# ====================================================================== 1. launch site
@design("launch")
def launch(k):
    """Space launch site on a sandy cape: a white rocket (y 7..30) on its launch mount over an E-W flame trench in the
    middle of a concrete pad, a red service gantry with swing arms and a ladder core, blast walls round the pad, a
    spherical fuel tank farm (A), the launch control centre (B), low slit-window bunkers on both halves, a crawlerway
    with the crawler-transporter for the attackers, booster segments and a truck depot."""
    n, r = k.n, k.r
    k.ground("sand", ["coarse_dirt", "grass_block", "sand", "grass_block"], patches=70, rmin=2, rmax=6)
    # security fence: concrete curb + chain link
    k.border(1, "light_gray_concrete")
    for x1, z1, x2, z2 in ((0, 0, n - 1, 0), (0, n - 1, n - 1, n - 1), (0, 0, 0, n - 1), (n - 1, 0, n - 1, n - 1)):
        k.fill(x1, 2, z1, x2, 3, z2, "iron_bars")
    # service roads: a ring road + the crawlerway (two gravel treads, grass median)
    road = "gray_concrete"
    k.paint(8, 18, 119, 21, road); k.paint(8, 106, 119, 109, road)
    k.paint(8, 18, 11, 109, road); k.paint(116, 18, 119, 109, road)
    for z in range(18, 110, 6):
        k.paint(9, z, 10, z + 2, "white_concrete") if 22 <= z <= 104 else None
        k.paint(117, z, 118, z + 2, "white_concrete") if 22 <= z <= 104 else None
    k.paint(55, 84, 72, 125, "grass_block")
    k.paint(55, 84, 60, 125, "gravel"); k.paint(67, 84, 72, 125, "gravel")
    # launch pad: octagonal hardstand with a yellow edge line
    cx, cz = 64, 64
    for x in range(cx - 23, cx + 24):
        for z in range(cz - 23, cz + 24):
            d = abs(x - cx) + abs(z - cz)
            if d <= 33:
                k.set(x, 0, z, "yellow_concrete" if d >= 32 or max(abs(x - cx), abs(z - cz)) >= 23 else "light_gray_concrete")
    k.paint(cx - 23, cz - 1, cx + 23, cz + 1, "light_gray_concrete")       # pad keeps the E-W access open
    # flame trench (E-W): scorched floor, 2-high walls with crossings, open under the rocket
    k.paint(38, 61, 90, 67, "polished_blackstone")
    k.noise_paint(40, 61, 88, 67, ["blackstone", "basalt", "black_concrete"], 0.3)
    for z in (60, 68):
        k.fill(38, 1, z, 90, 2, z, "gray_concrete")
        k.fill(38, 3, z, 90, 3, z, "smooth_stone_slab")
        for gx in (44, 54, 74, 83):
            k.air(gx, 1, z, gx + 1, 3, z)
    k.air(56, 1, 60, 72, 3, 60); k.air(56, 1, 68, 72, 3, 68)
    k.reserve(38, 60, 90, 68)
    # launch mount: table on 4 legs, flame hole in the middle
    for lx in (56, 71):
        for lz in (56, 71):
            k.fill(lx, 1, lz, lx + 1, 4, lz + 1, "gray_concrete")
    k.fill(56, 5, 56, 72, 6, 72, "gray_concrete")
    k.fill(56, 6, 56, 72, 6, 72, "smooth_stone")
    k.disc(cx, cz, 5, 5, 0, 6)
    # rocket (r 5 first stage, r 3 upper stage, nose cone)
    k.disc(cx, cz, 2, 4, "polished_deepslate", 6)                          # engine bell
    k.disc(cx, cz, 5, 7, "white_concrete", 23)
    k.disc(cx, cz, 5, 7, "light_gray_concrete", 7)
    k.disc(cx, cz, 5, 10, "black_concrete", 10); k.disc(cx, cz, 5, 17, "black_concrete", 18)
    k.disc(cx, cz, 5, 23, "light_gray_concrete", 23)
    k.disc(cx, cz, 4, 24, "white_concrete", 27)
    k.disc(cx, cz, 4, 25, "black_concrete", 25)
    k.disc(cx, cz, 3, 28, "white_concrete", 28)
    k.disc(cx, cz, 2, 29, "white_concrete", 29)
    k.set(cx, 30, cz, "light_gray_concrete")
    for d in range(6, 9):                                                   # 4 fins
        top = 14 - (d - 6) * 3
        for sx, sz in ((d, 0), (-d, 0), (0, d), (0, -d)):
            k.fill(cx + sx, 7, cz + sz, cx + sx, top, cz + sz, "black_concrete")
    k.reserve(54, 54, 74, 74)
    # service gantry (east of the rocket): red frame, decks, ladder core, swing arms
    gx1, gz1, gx2, gz2 = 76, 61, 82, 67
    for px in (gx1, gx2):
        for pz in (gz1, gz2):
            k.fill(px, 1, pz, px, 27, pz, "red_concrete")
    for y in (4, 10, 16, 22):
        _rail_box(k, gx1, gz1, gx2, gz2, y, "red_concrete")
    k.fill(80, 1, 64, 81, 27, 65, "light_gray_concrete")                   # lift core
    for y in (7, 13, 19, 25):
        k.fill(gx1, y, gz1, gx2, y, gz2, "waxed_copper_grate")
        _rail_box(k, gx1, gz1, gx2, gz2, y + 1, "iron_bars")
        k.fill(80, y, 64, 81, y, 65, "light_gray_concrete")
    k.air(gx1 + 1, 4, gz1, gx2 - 1, 4, gz1); k.air(gx1 + 1, 4, gz2, gx2 - 1, 4, gz2)
    k.air(gx1, 4, gz1 + 1, gx1, 4, gz2 - 1); k.air(gx2, 4, gz1 + 1, gx2, 4, gz2 - 1)
    k.ladder(79, 64, 1, 25, "w")
    k.fill(gx1, 28, gz1, gx2, 28, gz2, "red_concrete")
    k.fill(79, 29, 64, 79, 30, 64, "iron_bars")
    for y in (13, 19):                                                       # swing arms to the rocket
        k.fill(70, y, 63, 75, y, 65, "waxed_copper_grate")
        k.fill(70, y + 1, 62, 75, y + 1, 62, "iron_bars"); k.fill(70, y + 1, 66, 75, y + 1, 66, "iron_bars")
        k.air(gx1, y + 1, 63, gx1, y + 1, 65)
    k.reserve(gx1 - 1, gz1 - 1, gx2 + 1, gz2 + 1)
    # blast walls round the pad (L shapes at the 4 corners, gaps on the axes)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ex, ez = cx + sx * 25, cz + sz * 25
            k.fill(ex, 1, ez, ex - sx * 10, 4, ez, "gray_concrete")
            k.fill(ex, 1, ez, ex, 4, ez - sz * 10, "gray_concrete")
            k.fill(ex, 5, ez, ex - sx * 10, 5, ez, "yellow_concrete")
            k.fill(ex, 5, ez, ex, 5, ez - sz * 10, "yellow_concrete")
            k.reserve(min(ex, ex - sx * 10), min(ez, ez - sz * 10), max(ex, ex - sx * 10), max(ez, ez - sz * 10), 1)
    # short blast shields inside the pad (cover on the open pad)
    for x, z, ax in ((46, 50, "x"), (78, 50, "x"), (46, 78, "x"), (78, 78, "x"), (50, 44, "z"), (76, 84, "z")):
        if ax == "x":
            k.fill(x, 1, z, x + 4, 2, z, "smooth_stone")
        else:
            k.fill(x, 1, z, x, 2, z + 4, "smooth_stone")
    # floodlight masts at the pad corners
    for x, z in ((44, 44), (84, 44), (44, 84), (84, 84)):
        k.fill(x, 1, z, x, 11, z, "iron_bars")
        k.fill(x - 1, 12, z, x + 1, 12, z, "pearlescent_froglight")
        k.set(x, 1, z, "gray_concrete")
    # ---- A: spherical fuel tank farm (north-west)
    tanks = [(17, 27, "white_concrete"), (17, 45, "white_concrete"), (37, 24, "light_gray_concrete")]
    for tx, tz, col in tanks:
        for dx in (-3, 3):
            for dz in (-3, 3):
                k.fill(tx + dx, 1, tz + dz, tx + dx, 5, tz + dz, "gray_concrete")
        _sphere(k, tx, 8, tz, 5, col)
        k.disc(tx, tz, 5, 8, "orange_concrete", 8)                         # hazard band
        k.fill(tx, 14, tz, tx, 14, tz, "iron_block")
        k.reserve(tx - 5, tz - 5, tx + 5, tz + 5)
    # bund curb (1 high, jumpable) round the farm with openings
    k.fill(12, 1, 36, 26, 1, 36, "smooth_stone"); k.air(18, 1, 36, 20, 1, 36)
    k.fill(30, 1, 31, 44, 1, 31, "smooth_stone"); k.air(36, 1, 31, 38, 1, 31)
    # pipes from the farm to the pad (low, jumpable)
    k.fill(22, 1, 50, 40, 1, 50, "iron_block"); k.fill(40, 1, 50, 40, 1, 56, "iron_block")
    k.fill(43, 1, 22, 52, 1, 22, "iron_block")
    # pump house (A)
    k.box(26, 1, 40, 33, 3, 45, "white_terracotta", roof="smooth_stone_slab")
    k.door(26, 40, 33, 45, "s", w=2); k.door(26, 40, 33, 45, "e", w=1)
    k.windows(26, 40, 33, 45, 2, 1, 3, "glass_pane")
    k.set(28, 1, 42, "blast_furnace"); k.set(31, 1, 42, "barrel")
    k.reserve(26, 40, 33, 45, 1)
    # ---- B: launch control centre (north-east), 2 floors, radar dish on the roof
    bx1, bz1, bx2, bz2 = 92, 15, 114, 27
    k.house(bx1, bz1, bx2, bz2, 2, "white_concrete", "light_gray_concrete", band="cyan_terracotta",
            glass="light_blue_stained_glass_pane", doors=("s", "w"), crate="barrel")
    k.fill(bx1 + 3, 1, bz1 + 2, bx2 - 3, 1, bz1 + 2, "polished_deepslate")   # console row
    k.fill(bx1 + 3, 6, bz1 + 2, bx2 - 3, 6, bz1 + 2, "polished_deepslate")
    k.fill(108, 12, 20, 108, 14, 20, "iron_bars")
    k.disc(108, 20, 2, 15, "white_concrete")
    k.disc(108, 20, 1, 15, "light_gray_concrete")
    k.fill(97, 12, 22, 97, 18, 22, "iron_bars")
    # apron cover: a radar dish on a stand + parked vans
    k.fill(86, 1, 44, 87, 3, 45, "light_gray_concrete")
    _ellipsoid(k, 86.5, 5, 44.5, 3, 1, 3, "white_concrete", 4)
    k.truck(98, 34, True, "white_concrete", "light_gray_concrete")
    k.car(108, 44, False, "white_concrete")
    k.reserve(84, 32, 112, 48)
    # ---- bunkers with slit windows (two per half)
    def bunker(x1, z1, x2, z2):
        k.box(x1, 1, z1, x2, 3, z2, "gray_concrete", roof="smooth_stone")
        for x in range(x1 + 1, x2, 2):
            k.air(x, 2, z1, x, 2, z1); k.air(x, 2, z2, x, 2, z2)
        k.door(x1, z1, x2, z2, "w", w=2); k.door(x1, z1, x2, z2, "e", w=2)
        k.set((x1 + x2) // 2, 1, (z1 + z2) // 2, "barrel")
        k.reserve(x1, z1, x2, z2, 1)
    bunker(16, 56, 28, 61); bunker(99, 54, 111, 59)
    bunker(16, 78, 28, 83); bunker(99, 76, 111, 81)
    # ---- attackers: crawler-transporter on the crawlerway (deck y 4, walk under it, ladder up)
    tx1, tz1, tx2, tz2 = 54, 94, 73, 106
    for ax in (tx1, tx2 - 3):
        for az in (tz1, tz2 - 3):
            k.fill(ax, 1, az, ax + 3, 2, az + 3, "black_concrete")
    k.fill(tx1, 3, tz1, tx2, 4, tz2, "light_gray_concrete")
    k.fill(tx1, 4, tz1, tx2, 4, tz2, "smooth_stone")
    _rail_box(k, tx1, tz1, tx2, tz2, 5, "iron_bars", skip=((58, tz1, 60, tz1), (67, tz2, 69, tz2)))
    k.box(tx1 + 1, 5, tz1 + 1, tx1 + 4, 6, tz1 + 3, "white_concrete", roof="gray_concrete")
    k.fill(tx1 + 1, 6, tz1 + 1, tx1 + 4, 6, tz1 + 1, "black_stained_glass")
    k.fill(58, 1, tz1 - 1, 58, 4, tz1 - 1, "light_gray_concrete")          # ladder spine
    k.ladder(59, tz1 - 1, 1, 4, "e")
    k.fill(67, 1, tz2 + 1, 67, 4, tz2 + 1, "light_gray_concrete")
    k.ladder(68, tz2 + 1, 1, 4, "e")
    k.reserve(tx1 - 1, tz1 - 2, tx2 + 1, tz2 + 2)
    # booster segments lying in a storage yard (south-west)
    for i, (bx, bz) in enumerate(((18, 90), (26, 92), (34, 89), (20, 100))):
        ln = 8 if i % 2 == 0 else 6
        k.fill(bx - 1, 1, bz, bx + 1, 3, bz + ln - 1, "white_concrete")
        k.fill(bx - 1, 1, bz, bx - 1, 1, bz + ln - 1, "light_gray_concrete")
        k.fill(bx + 1, 3, bz, bx + 1, 3, bz + ln - 1, "light_gray_concrete")
        k.fill(bx - 1, 2, bz + ln // 2, bx + 1, 2, bz + ln // 2, "black_concrete")
        k.reserve(bx - 2, bz - 1, bx + 2, bz + ln)
    # truck depot (south-east): fuel trucks + a car park
    k.paint(88, 88, 112, 102, "gray_concrete")
    for x in range(90, 112, 4):
        k.paint(x, 88, x, 92, "white_concrete")
    k.truck(90, 94, True, "red_concrete", "white_concrete")
    k.truck(102, 98, True, "orange_concrete", "white_concrete")
    k.car(93, 89, False, "blue_concrete"); k.car(105, 89, False, "black_concrete")
    k.reserve(88, 88, 112, 102)
    # sound-suppression water tower (north, centre): tank on 4 legs, blocks the long view up the middle
    for dx in (-3, 3):
        for dz in (-3, 3):
            k.fill(64 + dx, 1, 30 + dz, 64 + dx, 12, 30 + dz, "light_gray_concrete")
    _rail_box(k, 61, 27, 67, 33, 6, "light_gray_concrete")
    k.disc(64, 30, 4, 13, "white_concrete", 19)
    k.disc(64, 30, 4, 16, "light_blue_concrete", 16)
    k.disc(64, 30, 3, 20, "white_concrete", 20)
    k.fill(64, 1, 30, 64, 12, 30, "iron_block")
    k.reserve(59, 25, 69, 35)
    # instrument pillboxes (small concrete boxes with a periscope) round the north and south approaches
    for px, pz in ((50, 34), (78, 34), (48, 96), (80, 92)):
        k.fill(px, 1, pz, px + 2, 2, pz + 2, "smooth_stone")
        k.set(px + 1, 3, pz + 1, "iron_bars")
        k.reserve(px, pz, px + 2, pz + 2, 1)
    # lightning masts round the pad
    for x, z in ((40, 64), (88, 64)):
        k.fill(x, 1, z, x, 22, z, "iron_bars")
        k.set(x, 1, z, "gray_concrete")
    # LOX storage: two horizontal tanks on saddles (west, middle)
    for tz in (68, 74):
        for x in (14, 20, 26):
            k.fill(x, 1, tz - 1, x, 1, tz + 1, "gray_concrete")
        k.fill(13, 2, tz - 1, 28, 3, tz + 1, "white_concrete")
        k.fill(13, 4, tz, 28, 4, tz, "white_concrete")
        k.fill(13, 2, tz, 13, 3, tz, "light_gray_concrete"); k.fill(28, 2, tz, 28, 3, tz, "light_gray_concrete")
        k.reserve(12, tz - 2, 29, tz + 2)
    # mission support trailers (east, middle): walk-in offices
    for tx, tz in ((96, 63), (106, 66)):
        k.box(tx, 1, tz, tx + 8, 3, tz + 4, "white_terracotta", roof="light_gray_concrete")
        k.door(tx, tz, tx + 8, tz + 4, "n", w=1); k.door(tx, tz, tx + 8, tz + 4, "s", w=1)
        k.windows(tx, tz, tx + 8, tz + 4, 2, 1, 3, "glass_pane")
        k.set(tx + 2, 1, tz + 1, "crafting_table")
        k.reserve(tx, tz, tx + 8, tz + 4, 1)
    # storage shed (south-west): open front facing the crawlerway
    k.box(28, 1, 94, 41, 6, 104, "light_gray_concrete", roof="gray_concrete")
    k.air(41, 1, 96, 41, 4, 102)
    k.door(28, 94, 41, 104, "n", w=2); k.door(28, 94, 41, 104, "s", w=2)
    k.windows(28, 94, 41, 104, 4, 1, 3, "glass_pane")
    k.crates(31, 97, "barrel"); k.crates(35, 100, "white_concrete")
    k.reserve(28, 94, 41, 104, 1)
    # fuel station canopy (south-east)
    for x in (90, 98):
        for z in (80, 84):
            k.fill(x, 1, z, x, 3, z, "white_concrete")
    k.fill(89, 4, 79, 99, 4, 85, "red_concrete")
    k.fill(93, 1, 82, 95, 1, 82, "light_gray_concrete"); k.set(94, 2, 82, "iron_block")
    k.reserve(89, 79, 99, 85, 1)
    # payload processing hall (north-east of the pad) and containers on the south approaches
    k.box(73, 1, 24, 84, 5, 31, "white_concrete", roof="light_gray_concrete")
    k.fill(73, 3, 24, 84, 3, 31, "light_blue_concrete")
    k.door(73, 24, 84, 31, "w", w=2); k.door(73, 24, 84, 31, "s", w=3); k.door(73, 24, 84, 31, "e", w=2)
    k.windows(73, 24, 84, 31, 2, 1, 4, "glass")
    k.fill(77, 1, 27, 80, 2, 28, "light_gray_concrete"); k.set(78, 3, 27, "iron_block")
    k.reserve(73, 24, 84, 31, 1)
    k.container(78, 100, False, "blue_concrete", 0); k.reserve(78, 100, 80, 106, 1)
    k.container(44, 84, True, "orange_concrete", 0); k.reserve(44, 84, 50, 86, 1)
    # dunes with palms outside the ring road
    for x, z in ((4, 30), (4, 58), (4, 92), (123, 40), (123, 72), (123, 100)):
        k.mound(x, z, 4, 3, "sand", "sandstone")
        if k.r.random() < 0.8:
            k.tree(x + (2 if x < 64 else -2), z + 3, "palm")
    # scattered cover: gas cylinder racks, crates
    def rack(x, z):
        k.fill(x, 1, z, x + 2, 1, z, "white_concrete")
        k.fill(x, 2, z, x + 2, 2, z, "iron_bars")
        k.set(x + 1, 2, z, "orange_concrete")
    k.scatter(6, rack, 14, 24, 113, 104, 3, 1, 3)
    k.cover_field(22, 14, 24, 113, 104, "barrel", "light_gray_concrete", pad=3)
    k.cover_field(5, 16, 3, 112, 12, "barrel", "smooth_stone_slab", pad=4)     # sparse low cover in the spawn strips
    k.cover_field(5, 16, 115, 112, 124, "barrel", "smooth_stone_slab", pad=4)
    _tufts(k, 2, 13, n - 3, 113, 0.04, ("short_grass", "short_grass", "fern"))
    return {"site": {"a": (30, 36), "b": (102, 40)}, "accent": "orange_concrete"}


# ====================================================================== 2. frontier town
_STRATA = {1: "terracotta", 2: "terracotta", 3: "orange_terracotta", 4: "red_terracotta", 5: "red_terracotta",
           6: "white_terracotta", 7: "orange_terracotta", 8: "orange_terracotta", 9: "yellow_terracotta",
           10: "terracotta", 11: "brown_terracotta", 12: "red_terracotta", 13: "orange_terracotta", 14: "light_gray_terracotta"}


def _mesa_col(k, x, z, h):
    for y in range(1, h + 1):
        k.set(x, y, z, _STRATA.get(y, "terracotta"))


def _wagon(k, x, z, along_z=True, covered=True):
    """Covered wagon 3 x 6: wheels, plank bed, white canvas hoops (canvas above head height)."""
    if along_z:
        for dz in (0, 5):
            k.set(x - 1, 1, z + dz, k.b("dark_oak_log", axis="x")); k.set(x + 1, 1, z + dz, k.b("dark_oak_log", axis="x"))
        k.fill(x - 1, 2, z, x + 1, 2, z + 5, "spruce_planks")
        k.fill(x, 1, z + 6, x, 1, z + 7, "spruce_fence")
        if covered:
            k.fill(x - 1, 3, z + 1, x - 1, 4, z + 4, "white_wool"); k.fill(x + 1, 3, z + 1, x + 1, 4, z + 4, "white_wool")
            k.fill(x, 5, z + 1, x, 5, z + 4, "white_wool")
    else:
        for dx in (0, 5):
            k.set(x + dx, 1, z - 1, k.b("dark_oak_log", axis="z")); k.set(x + dx, 1, z + 1, k.b("dark_oak_log", axis="z"))
        k.fill(x, 2, z - 1, x + 5, 2, z + 1, "spruce_planks")
        k.fill(x + 6, 1, z, x + 7, 1, z, "spruce_fence")
        if covered:
            k.fill(x + 1, 3, z - 1, x + 4, 4, z - 1, "white_wool"); k.fill(x + 1, 3, z + 1, x + 4, 4, z + 1, "white_wool")
            k.fill(x + 1, 5, z, x + 4, 5, z, "white_wool")


def _frontier(k, x1, z1, x2, z2, side, floors, wall, trim, balcony=False, glass="glass_pane"):
    """False-front frontier building: walk-in (front + back door), the street wall rises above the flat roof with a
    cornice, a porch roof on posts over the boardwalk (or a balcony on the upper floor)."""
    k.house(x1, z1, x2, z2, floors, wall, "dark_oak_planks", floor_blk="spruce_planks", band=trim, glass=glass,
            doors=(side, "w" if side == "e" else "e"), crate="barrel")
    h = 5 * floors
    fx, d = (x2, 1) if side == "e" else (x1, -1)
    k.fill(fx, h + 1, z1, fx, h + 4, z2, wall)
    k.fill(fx, h + 5, z1 + 2, fx, h + 5, z2 - 2, wall)
    k.fill(fx + d, h + 4, z1, fx + d, h + 4, z2, trim)
    k.fill(fx, h + 2, z1 + 1, fx, h + 3, z2 - 1, trim)                       # name board
    px = fx + 3 * d
    if balcony and floors >= 2:
        k.fill(fx + d, 5, z1, px, 5, z2, "spruce_planks")
        for z in range(z1, z2 + 1, 4):
            k.fill(px, 1, z, px, 4, z, "spruce_fence")
        k.fill(px, 1, z2, px, 4, z2, "spruce_fence")
        k.fill(px, 6, z1, px, 6, z2, "spruce_fence")
        k.fill(fx + d, 6, z1, px, 6, z1, "spruce_fence"); k.fill(fx + d, 6, z2, px, 6, z2, "spruce_fence")
        m = (z1 + z2) // 2
        k.air(fx, 6, m, fx, 7, m)                                            # balcony door
        k.fill(fx + d, 10, z1, px, 10, z2, k.b("spruce_slab"))
    else:
        k.fill(fx + d, 4, z1, px, 4, z2, k.b("spruce_slab"))
        for z in range(z1, z2 + 1, 4):
            k.fill(px, 1, z, px, 3, z, "spruce_fence")
        k.fill(px, 1, z2, px, 3, z2, "spruce_fence")
    k.reserve(min(fx, px), z1, max(fx, px), z2)


@design("western")
def western(k):
    """Frontier town in the badlands: a N-S dirt main street lined with false-front buildings (two-storey saloon with a
    balcony, sheriff's jail, brick bank with a vault, general store, hotels, smithy, livery stable), boardwalks with
    porch roofs, a water tower in the middle plaza, a white church closing the north end, back lots with a corral (A),
    a stagecoach depot (B), a windmill pump, wagons, cacti, a lumber yard and a mine adit in the east mesa."""
    n, r = k.n, k.r
    k.ground("coarse_dirt", ["red_sand", "dirt", "packed_mud", "red_sand"], patches=80, rmin=2, rmax=6)
    # mesa cliffs along the west and east edges (striped terracotta), low rock rim north / south
    for z in range(n):
        for x in range(n):
            e = min(x, n - 1 - x)
            wob = 3 + 2.2 * math.sin(z / 7.0 + (0 if x < 64 else 2)) + 1.5 * math.sin(z / 3.1 + x)
            if e < wob:
                _mesa_col(k, x, z, int(7 + 4 * math.sin(z / 11.0 + x * 0.3) + (wob - e) * 1.5))
        k.set(0, 1, z, "terracotta")
    for x in range(n):
        for z in (0, n - 1):
            _mesa_col(k, x, z, 2)
    k.reserve(0, 0, 9, n - 1); k.reserve(n - 10, 0, n - 1, n - 1)
    # main street + boardwalks
    k.paint(54, 14, 73, 113, "dirt_path")
    k.noise_paint(54, 14, 73, 113, ["coarse_dirt", "packed_mud"], 0.12)
    for x in (59, 68):
        k.paint(x, 30, x, 113, "coarse_dirt")
    k.paint(51, 20, 53, 112, "spruce_planks"); k.paint(74, 20, 76, 112, "spruce_planks")
    k.paint(36, 58, 91, 70, "packed_mud")                                     # plaza
    k.noise_paint(36, 58, 91, 70, ["dirt_path", "coarse_dirt"], 0.2)
    # --- west row (fronts face east), east row (fronts face west)
    _frontier(k, 38, 22, 50, 30, "e", 1, "stripped_spruce_log", "dark_oak_planks")            # assay office
    _frontier(k, 36, 34, 50, 46, "e", 2, "spruce_planks", "dark_oak_planks", balcony=True)    # saloon
    _frontier(k, 39, 50, 50, 56, "e", 1, "oak_planks", "stripped_dark_oak_log")              # sheriff
    _frontier(k, 36, 72, 50, 82, "e", 2, "bricks", "stone_bricks")                           # bank
    _frontier(k, 39, 86, 50, 94, "e", 1, "birch_planks", "dark_oak_planks")                  # undertaker
    _frontier(k, 36, 98, 50, 110, "e", 2, "acacia_planks", "dark_oak_planks", balcony=True)  # hotel
    _frontier(k, 77, 22, 88, 30, "w", 1, "birch_planks", "spruce_planks")                    # telegraph
    _frontier(k, 77, 34, 91, 45, "w", 1, "oak_planks", "dark_oak_planks")                    # general store
    _frontier(k, 77, 49, 87, 56, "w", 1, "dark_oak_planks", "stripped_spruce_log")           # gunsmith
    _frontier(k, 77, 72, 91, 82, "w", 2, "acacia_planks", "spruce_planks", balcony=True)     # grand hotel
    _frontier(k, 77, 86, 88, 94, "w", 1, "cobblestone", "spruce_planks")                     # smithy
    # saloon bar + tables, jail cells, bank vault, store shelves
    k.fill(38, 1, 37, 38, 1, 43, "dark_oak_planks"); k.fill(38, 2, 37, 38, 2, 43, k.b("spruce_slab"))
    for tx, tz in ((44, 38), (44, 43)):
        k.set(tx, 1, tz, "spruce_fence"); k.set(tx, 2, tz, k.b("spruce_slab"))
    k.fill(40, 1, 51, 40, 3, 55, "iron_bars"); k.fill(41, 1, 53, 42, 3, 53, "iron_bars")
    k.box(39, 1, 75, 43, 3, 79, "iron_block"); k.door(39, 75, 43, 79, "e", w=1)
    k.fill(80, 1, 36, 80, 2, 43, "barrel")
    # livery stable (east, south): barn with a pitched roof, open ends, stalls and hay
    lx1, lz1, lx2, lz2 = 77, 98, 92, 110
    k.box(lx1, 1, lz1, lx2, 6, lz2, "spruce_planks")
    k.fill(lx1, 1, lz1, lx1, 6, lz1, "stripped_dark_oak_log"); k.fill(lx2, 1, lz1, lx2, 6, lz1, "stripped_dark_oak_log")
    k.fill(lx1, 1, lz2, lx1, 6, lz2, "stripped_dark_oak_log"); k.fill(lx2, 1, lz2, lx2, 6, lz2, "stripped_dark_oak_log")
    k.air(lx1, 1, 101, lx1, 4, 107); k.air(lx2, 1, 102, lx2, 3, 106)
    k.door(lx1, lz1, lx2, lz2, "n", w=2); k.door(lx1, lz1, lx2, lz2, "s", w=2)
    k.roof_pitched(lx1, lz1, lx2, lz2, 7, "dark_oak_stairs", "spruce_planks")
    for z in range(lz1 + 2, lz2 - 1, 3):
        k.fill(87, 1, z, 91, 1, z, "spruce_fence")
    k.fill(88, 1, 100, 91, 2, 100, "hay_block"); k.fill(90, 1, 107, 91, 1, 108, "hay_block")
    k.reserve(lx1, lz1 - 1, lx2, lz2 + 1, 1)
    # --- church at the north end of the street (white boards, steeple over the door)
    cx1, cz1, cx2, cz2 = 57, 14, 70, 26
    k.box(cx1, 1, cz1, cx2, 6, cz2, "white_terracotta")
    k.fill(cx1, 1, cz1, cx2, 1, cz2, "stripped_birch_log"); k.air(cx1 + 1, 1, cz1 + 1, cx2 - 1, 1, cz2 - 1)
    for x in range(cx1 + 2, cx2 - 1, 3):
        k.fill(x, 3, cz1, x, 5, cz1, "glass_pane")
    for z in range(cz1 + 2, cz2 - 1, 3):
        k.fill(cx1, 2, z, cx1, 5, z, "white_stained_glass_pane"); k.fill(cx2, 2, z, cx2, 5, z, "white_stained_glass_pane")
    _roof_z(k, cx1, cz1, cx2, cz2, 7, "spruce_stairs", "white_terracotta")
    k.door(cx1, cz1, cx2, cz2, "e", w=2); k.door(cx1, cz1, cx2, cz2, "w", w=2)
    for z in range(cz1 + 4, cz2 - 2, 2):                                       # pews (backs to the south)
        k.fill(cx1 + 2, 1, z, cx1 + 5, 1, z, k.b("spruce_stairs", facing="south"))
        k.fill(cx2 - 5, 1, z, cx2 - 2, 1, z, k.b("spruce_stairs", facing="south"))
    k.fill(62, 1, cz1 + 1, 65, 1, cz1 + 2, "spruce_planks")
    # steeple
    sx1, sz1, sx2, sz2 = 61, 26, 66, 30
    k.box(sx1, 1, sz1, sx2, 14, sz2, "white_terracotta")
    k.door(sx1, sz1, sx2, sz2, "s", w=2, h=3)
    k.air(62, 1, 26, 65, 3, 26)                                                # into the nave
    for y in (11,):
        k.air(sx1, y, 28, sx1, y + 1, 28); k.air(sx2, y, 28, sx2, y + 1, 28); k.air(63, y, sz2, 64, y + 1, sz2)
    for i, y in enumerate(range(15, 23)):
        a = min(i // 2, 2)
        k.fill(sx1 + a, y, sz1 + a, sx2 - a, y, sz2 - a, "dark_oak_planks")
    k.fill(63, 23, 28, 64, 24, 28, "white_terracotta")
    k.reserve(cx1, cz1, cx2, sz2 + 1, 1)
    # --- water tower in the plaza (legs, deck at y 10 with a rail, barrel tank, ladder on the south side)
    tx, tz = 64, 64
    for dx in (-3, 3):
        for dz in (-3, 3):
            k.fill(tx + dx, 1, tz + dz, tx + dx, 9, tz + dz, "spruce_log")
    _rail_box(k, tx - 3, tz - 3, tx + 3, tz + 3, 6, "spruce_planks")
    k.disc(tx, tz, 5, 10, "spruce_planks")
    k.disc(tx, tz, 4, 11, "spruce_planks", 16)
    k.disc(tx, tz, 4, 12, "dark_oak_planks", 12); k.disc(tx, tz, 4, 15, "dark_oak_planks", 15)
    k.disc(tx, tz, 3, 17, "dark_oak_planks"); k.disc(tx, tz, 2, 18, "dark_oak_planks"); k.set(tx, 19, tz, "dark_oak_planks")
    k.ring(tx, tz, 4.6, 5.6, 11, 11, "spruce_fence")
    k.fill(tx, 1, tz + 6, tx, 10, tz + 6, "spruce_log")
    k.ladder(tx, tz + 7, 1, 10, "s")
    k.air(tx, 11, tz + 5, tx, 11, tz + 6)
    k.reserve(tx - 5, tz - 5, tx + 5, tz + 7)
    # well + troughs in the plaza
    k.fill(48, 1, 62, 50, 1, 64, "cobblestone"); k.set(49, 1, 63, "water")
    k.fill(48, 2, 62, 48, 3, 62, "spruce_fence"); k.fill(50, 2, 64, 50, 3, 64, "spruce_fence")
    k.fill(48, 4, 62, 50, 4, 64, k.b("spruce_slab"))
    k.fill(80, 1, 62, 84, 1, 64, "spruce_planks"); k.fill(81, 1, 63, 83, 1, 63, "water")
    k.reserve(47, 61, 51, 65); k.reserve(79, 61, 85, 65)
    # hitching rails and barrels on the street edge
    for x in (54, 73):
        for z in (36, 52, 76, 90, 104):
            k.fill(x, 1, z, x, 1, z + 3, "oak_fence")
    for x, z in ((52, 33), (75, 47), (52, 85), (75, 96), (52, 57), (75, 71)):
        k.set(x, 1, z, "barrel")
    # wagons in the street and the back lots
    _wagon(k, 63, 80, True); _wagon(k, 66, 44, True, covered=False); _wagon(k, 60, 96, True)
    # town gate at the south end
    for x in (53, 74):
        k.fill(x, 1, 113, x, 8, 113, "spruce_log")
    k.fill(53, 8, 113, 74, 8, 113, k.b("spruce_log", axis="x"))
    k.fill(58, 7, 113, 69, 7, 113, "dark_oak_planks")
    # --- west back lot: A corral, windmill pump, outhouses, ranch shed, lumber yard (south)
    k.fence(12, 26, 30, 26, "oak_fence", gaps=(4, 13)); k.fence(12, 46, 30, 46, "oak_fence", gaps=(8,))
    k.fence(12, 26, 12, 46, "oak_fence", gaps=(9,)); k.fence(30, 26, 30, 46, "oak_fence", gaps=(4, 15))
    k.fill(14, 1, 28, 18, 1, 28, "spruce_planks"); k.fill(15, 1, 28, 17, 1, 28, "water")       # trough
    k.fill(14, 1, 27, 18, 1, 27, "spruce_planks")
    k.fill(14, 1, 29, 18, 1, 29, "spruce_planks")
    k.fill(25, 1, 41, 27, 2, 43, "hay_block"); k.fill(14, 1, 40, 15, 1, 44, "hay_block")
    k.reserve(11, 25, 31, 47)
    wx, wz = 20, 60                                                           # windmill pump
    for dx in (-1, 1):
        for dz in (-1, 1):
            k.fill(wx + dx, 1, wz + dz, wx + dx, 12, wz + dz, "spruce_fence")
    k.fill(wx - 1, 13, wz - 1, wx + 1, 13, wz + 1, "spruce_planks")
    k.fill(wx, 1, wz, wx, 16, wz, "stripped_spruce_log")
    for i in range(8):
        ang = i * math.pi / 4
        for s in range(1, 5):
            k.set(wx + round(math.cos(ang) * s), 16 + round(math.sin(ang) * s), wz - 1, "white_wool" if s > 1 else "spruce_planks")
    k.fill(wx, 16, wz + 1, wx, 16, wz + 4, "spruce_planks"); k.fill(wx, 15, wz + 4, wx, 17, wz + 4, "red_terracotta")
    k.fill(wx + 2, 1, wz - 1, wx + 4, 1, wz + 1, "spruce_planks"); k.set(wx + 3, 1, wz, "water")
    k.reserve(wx - 4, wz - 4, wx + 4, wz + 4)
    for ox, oz in ((26, 74), (30, 84)):                                       # outhouses
        k.box(ox, 1, oz, ox + 2, 3, oz + 2, "spruce_planks", roof=k.b("spruce_slab"))
        k.air(ox + 1, 1, oz, ox + 1, 2, oz)
        k.reserve(ox, oz, ox + 2, oz + 2, 1)
    k.box(13, 1, 70, 22, 4, 80, "stripped_spruce_log", roof="spruce_planks")   # ranch shed
    k.door(13, 70, 22, 80, "e", w=2); k.door(13, 70, 22, 80, "s", w=2); k.door(13, 70, 22, 80, "n", w=2)
    k.windows(13, 70, 22, 80, 2, 1, 3, "glass_pane")
    k.reserve(13, 70, 22, 80, 1)
    for lz in (92, 97, 102):                                                  # lumber yard: log piles
        k.fill(14, 1, lz, 26, 1, lz + 2, k.b("oak_log", axis="x"))
        k.fill(15, 2, lz, 24, 2, lz + 1, k.b("oak_log", axis="x"))
        k.reserve(14, lz, 26, lz + 2)
    k.box(16, 1, 105, 27, 4, 110, "spruce_planks", roof=k.b("spruce_slab"))   # sawmill shed, open east side
    k.air(27, 1, 106, 27, 3, 109); k.door(16, 105, 27, 110, "n", w=2)
    k.set(20, 1, 108, "stonecutter")
    k.reserve(16, 105, 27, 110, 1)
    _wagon(k, 34, 66, True); _wagon(k, 30, 102, False)
    # --- east back lot: B stagecoach depot (freight platform, coaches), mine adit in the mesa, cattle pen
    k.fill(98, 1, 24, 110, 1, 30, "spruce_planks")                           # freight platform (1 high)
    k.fill(99, 2, 25, 100, 3, 26, "barrel"); k.fill(106, 2, 27, 108, 2, 29, "spruce_planks")
    k.box(102, 2, 24, 109, 5, 28, "spruce_planks", roof="dark_oak_planks")     # depot office on the platform
    k.door(102, 24, 109, 28, "s", w=2, y=2); k.door(102, 24, 109, 28, "w", w=1, y=2)
    k.windows(102, 24, 109, 28, 3, 1, 3, "glass_pane")
    k.reserve(97, 23, 111, 31)
    _wagon(k, 104, 40, False); _wagon(k, 98, 46, True, covered=False)
    k.fill(112, 1, 36, 113, 2, 38, "barrel"); k.fill(96, 1, 36, 97, 1, 37, "hay_block")
    # mine adit: timber-framed tunnel into the east mesa with rails
    k.air(112, 1, 78, 121, 3, 82)
    k.paint(112, 78, 121, 82, "gravel")
    for x in range(112, 122, 3):
        k.fill(x, 1, 78, x, 3, 78, "stripped_oak_log"); k.fill(x, 1, 82, x, 3, 82, "stripped_oak_log")
        k.fill(x, 4, 78, x, 4, 82, k.b("oak_log", axis="z"))
    k.fill(105, 1, 80, 121, 1, 80, k.b("rail", shape="east_west"))
    k.paint(105, 79, 111, 81, "gravel")
    k.fill(104, 1, 77, 105, 1, 78, "iron_ore"); k.fill(104, 1, 82, 104, 2, 83, "barrel")
    k.reserve(104, 76, 121, 84)
    k.fence(98, 92, 112, 92, "spruce_fence", gaps=(6,)); k.fence(98, 104, 112, 104, "spruce_fence", gaps=(4, 10))
    k.fence(98, 92, 98, 104, "spruce_fence", gaps=(5,)); k.fence(112, 92, 112, 104, "spruce_fence", gaps=(7,))
    k.fill(104, 1, 97, 106, 2, 99, "hay_block")
    k.reserve(97, 91, 113, 105)
    _wagon(k, 102, 60, True); _wagon(k, 108, 68, True, covered=False)
    # cacti on red sand, dead bushes
    def cactus(x, z):
        k.set(x, 0, z, "red_sand"); k.fill(x, 1, z, x, r.randint(1, 3), z, "green_terracotta")   # 2026-12-16: real cactus hurts on touch
    k.scatter(14, cactus, 12, 14, 115, 112, 1, 1, 2)
    for _ in range(60):
        x, z = r.randint(10, n - 11), r.randint(10, n - 11)
        if not k.a[x, 1:4, z].any() and not k.occ[x, z] and not k.a[x - 1:x + 2, 1, z - 1:z + 2].any():
            k.set(x, 0, z, "red_sand"); k.set(x, 1, z, "dead_bush")
    # barrels / crates for cover in the back lots and spawn strips
    k.cover_field(12, 12, 14, 115, 112, "barrel", "spruce_planks", pad=2)
    k.cover_field(4, 16, 3, 112, 11, "hay_block", "spruce_planks", pad=4)
    k.cover_field(4, 16, 116, 112, 124, "hay_block", "spruce_planks", pad=4)
    return {"site": {"a": (21, 36), "b": (104, 37)}, "accent": "red_terracotta"}


# ====================================================================== 3. shipwreck bay
def _wreck(k, ox, oz, L, W, H, roll, pitch, sink, wood, keel, breaches=(), ribs=(), mast=True, holes=0.12):
    """Broken wooden hull lying along z from (ox, oz) (bow at oz + L - 1), heeled over: roll = rise per block across
    (x), pitch = rise per block along z, sink = how deep it is buried. The bottom is buried (the floor inside is the
    beach); breaches = [(u1, u2)] torn-open stretches of the side walls (walk-in, low part), ribs = [(u1, u2)] stretches
    where only every 3rd frame is left. Side planks resting above the ground get a sand bank under them."""
    a, r = k.a, k.r
    wid, kid, deck_id = k._id(wood), k._id(keel), k._id("spruce_planks")
    sand = k._id("sand")
    side_cols = {}
    for u in range(L):
        t = u / (L - 1)
        bow = min(1.0, (1 - t) / 0.32) ** 0.55
        stern = min(1.0, 0.55 + t / 0.12)
        wu = W / 2 * bow * stern
        if wu < 0.6:
            continue
        torn = any(u1 <= u <= u2 for u1, u2 in breaches)
        rib = any(u1 <= u <= u2 for u1, u2 in ribs)
        for y in range(1, H + 2):
            hw = wu * (0.45 + 0.55 * math.sqrt(min(y, H) / H))
            vmax = int(math.floor(hw + 0.5))
            for v in range(-vmax, vmax + 1):
                wy = y + round(v * roll + u * pitch) - sink
                if wy < 1 or wy >= k.h - 1:
                    continue
                x, z = ox + v, oz + u
                if not (1 <= x < k.n - 1 and 1 <= z < k.n - 1):
                    continue
                edge = abs(v) >= vmax
                if y == H and not edge:
                    if r.random() > holes and not (rib and u % 3):
                        a[x, wy, z] = deck_id
                    continue
                if y == H + 1:
                    if edge and not (rib and u % 3) and r.random() > 0.2:
                        a[x, wy, z] = wid                                   # bulwark
                    continue
                if not edge:
                    continue
                if torn and wy <= 4:
                    continue
                if rib and u % 3:
                    continue
                a[x, wy, z] = kid if (y == 1 or y == H - 1) else wid
                side_cols.setdefault((x, z), []).append(wy)
    for (x, z), ys in side_cols.items():
        lo = min(ys)
        if lo > 1 and not a[x, 1:lo, z].any():
            a[x, 1:lo, z] = sand
    if mast:
        u = int(L * 0.42)
        dy = H + round(u * pitch) - sink
        sgn = 1 if roll > 0 else -1
        _line3(k, (ox, dy + 1, oz + u), (ox + sgn * 7, min(dy + 12, k.h - 3), oz + u + 2), "dark_oak_log")
        _line3(k, (ox + sgn * 3, dy + 6, oz + u), (ox + sgn * 3, dy + 6, oz + u + 4), "dark_oak_log")
    k.reserve(ox - W // 2 - 1, oz, ox + W // 2 + 1, oz + L - 1)


def _rowboat(k, x, z, along_x=True, wood="oak_planks"):
    """Small boat upside down on the sand (1 high, 2 wide)."""
    if along_x:
        k.fill(x + 1, 1, z, x + 4, 1, z + 1, wood); k.set(x, 1, z, k.b("oak_slab")); k.set(x + 5, 1, z + 1, k.b("oak_slab"))
    else:
        k.fill(x, 1, z + 1, x + 1, 1, z + 4, wood); k.set(x, 1, z, k.b("oak_slab")); k.set(x + 1, 1, z + 5, k.b("oak_slab"))


def _driftwood(k, x, z, ln, along_x):
    if along_x:
        k.fill(x, 1, z, x + ln - 1, 1, z, k.b("stripped_oak_log", axis="x"))
    else:
        k.fill(x, 1, z, x, 1, z + ln - 1, k.b("stripped_oak_log", axis="z"))


def _boulder(k, x, z, rad, blocks=("stone", "andesite", "cobblestone")):
    """Irregular boulder: 2-3 overlapping squashed blobs sitting on the floor."""
    r = k.r
    for i in range(r.randint(2, 3)):
        bx, bz = x + r.uniform(-rad * 0.5, rad * 0.5), z + r.uniform(-rad * 0.5, rad * 0.5)
        rr = rad * r.uniform(0.6, 1.0)
        _ellipsoid(k, bx, 0.5, bz, rr, rr * r.uniform(0.9, 1.4), rr * r.uniform(0.7, 1.1), blocks[i % len(blocks)])


@design("bay")
def bay(k):
    """Shipwreck bay at night: a sand beach with grassy dunes on the west, a shallow sea along the east side held in by
    a rock sea wall, a big heeled-over galleon wreck in the middle of the beach (walk in through the torn sides), a
    smaller wreck in the shallows, a red-and-white lighthouse on a rocky headland (ladder up to the gallery), a fishing
    pier with a hut, a fishing village (A), a boathouse beach (B), beach cabins and a lifeguard tower for the attackers."""
    n, r = k.n, k.r
    k.ground("sand", ["sand", "smooth_sandstone"], patches=10, rmin=2, rmax=4)
    shore = {z: int(round(90 + 5 * math.sin(z / 14.0) + 2 * math.sin(z / 5.3))) for z in range(n)}
    # grassy dunes (west)
    for z in range(n):
        for x in range(0, 34):
            if x < 18 + 6 * math.sin(z / 9.0) + 3 * math.sin(z / 3.7) and r.random() < 0.85:
                k.set(x, 0, z, "grass_block")
    # sea: water from the shore to the sea wall; wet sand / gravel along the shore
    for z in range(7, 121):
        xs = shore[z]
        for x in range(xs - 4, xs):
            if r.random() < 0.35:
                k.set(x, 0, z, r.choice(["gravel", "clay", "sandstone"]))
        k.fill(xs, 0, z, 120, 0, z, "water")
    # rock sea wall along the east edge and rock headlands closing the sea north and south
    rocks = ["stone", "andesite", "cobblestone", "stone", "mossy_cobblestone"]
    for z in range(n):
        x0 = 121 - int(1.5 + 1.5 * math.sin(z / 4.3))
        for x in range(x0, n):
            k.set(x, 0, z, "stone")
            k.fill(x, 1, z, x, 2 + int(2 + 2 * math.sin(z / 5.0 + x)), z, r.choice(rocks))
    for z0, z1 in ((0, 7), (120, n - 1)):
        for z in range(z0, z1 + 1):
            for x in range(shore[min(max(z, 7), 120)] - 6, n):
                k.set(x, 0, z, "stone")
                k.fill(x, 1, z, x, 1 + int(3 + 2 * math.sin(x / 3.0 + z)), z, r.choice(rocks))
    k.reserve(80, 0, n - 1, 7); k.reserve(80, 120, n - 1, n - 1); k.reserve(116, 0, n - 1, n - 1)
    # west cliff and low rock rim north / south
    for z in range(n):
        top = int(5 + 2 * math.sin(z / 6.0) + math.sin(z / 2.3))
        for x in range(0, 4):
            k.fill(x, 1, z, x, top - x // 2, z, r.choice(["stone", "andesite", "stone"]))
            k.set(x, top - x // 2 + 1, z, "grass_block")
    for x in range(n):
        for z in (0, n - 1):
            if not k.a[x, 1, z]:
                k.fill(x, 1, z, x, 2, z, r.choice(rocks))
    k.reserve(0, 0, 4, n - 1)
    # dunes with palms and beach grass
    for x, z in ((12, 24), (10, 50), (14, 76), (9, 98), (22, 112), (24, 62)):
        k.mound(x, z, 5, 3, "grass_block", "sand")
        k.tree(x + 1, z + 2, "palm") if k.a[x + 1, 4:6, z + 2].sum() == 0 else None
        k.reserve(x - 5, z - 5, x + 5, z + 5)
    # ---- the galleon: big heeled-over wreck in the middle of the beach
    _wreck(k, 46, 44, 38, 13, 8, -0.28, 0.06, 2, "dark_oak_planks", "stripped_dark_oak_log",
           breaches=((6, 11), (19, 23), (29, 33)), ribs=((14, 18),))
    k.fill(40, 1, 84, 43, 1, 85, "barrel"); k.set(52, 1, 40, "barrel")
    _driftwood(k, 34, 58, 5, False); _driftwood(k, 56, 70, 6, False)
    # ---- the sloop: smaller wreck in the shallows (attackers' side)
    _wreck(k, 104, 84, 26, 9, 6, 0.42, 0.0, 2, "spruce_planks", "stripped_spruce_log",
           breaches=((5, 9), (15, 18)), ribs=(), holes=0.2)
    # ---- rocky headland with the lighthouse (middle of the east side)
    hx, hz = 108, 64
    for x in range(92, 121):
        for z in range(54, 75):
            d = ((x - hx) / 14.0) ** 2 + ((z - hz) / 9.0) ** 2
            if d <= 1.0:
                top = 2 if d < 0.55 else 1
                k.fill(x, 0, z, x, top, z, r.choice(["stone", "andesite", "cobblestone"]))
    for x in range(93, 97):
        k.fill(x, 0, 63, x, 0, 65, "stone")
    k.fill(97, 1, 62, 101, 1, 66, "stone_bricks")                           # path up the rocks
    _tube(k, hx, hz, 3, 3, 21, "white_concrete")
    for y in (5, 6, 11, 12, 17, 18):
        k.ring(hx, hz, 2.5, 3.6, y, y, "red_concrete")
    k.disc(hx, hz, 2, 2, "stone_bricks")
    k.air(hx - 3, 3, hz - 1, hx - 3, 5, hz)                                 # door (west)
    k.ladder(hx, hz - 2, 3, 22, "s")
    k.disc(hx, hz, 5, 22, "smooth_stone")
    k.ring(hx, hz, 4.6, 5.7, 23, 23, "iron_bars")
    k.set(hx, 22, hz - 2, k.b("ladder", facing="south"))
    k.fill(hx - 1, 23, hz - 1, hx + 1, 25, hz + 1, "yellow_stained_glass")
    k.set(hx, 24, hz, "glowstone")
    k.disc(hx, hz, 2, 26, "red_concrete"); k.disc(hx, hz, 1, 27, "red_concrete"); k.set(hx, 28, hz, "iron_bars")
    k.reserve(92, 54, 120, 75)
    # ---- fishing pier + hut on stilts (B side)
    pz = 30
    xs = shore[pz]
    k.fill(xs - 3, 1, pz - 1, 110, 1, pz + 1, "spruce_planks")
    for x in range(xs, 111, 4):
        for zz in (pz - 2, pz + 2):
            k.fill(x, 0, zz, x, 2, zz, "spruce_log")
    k.fill(xs + 2, 2, pz - 2, 109, 2, pz - 2, "spruce_fence")
    k.fill(108, 1, 24, 118, 1, 36, "spruce_planks")
    for x, z in ((108, 24), (118, 24), (108, 36), (118, 36)):
        k.fill(x, 0, z, x, 0, z, "spruce_log")
    k.box(111, 2, 26, 117, 5, 34, "stripped_spruce_log", roof="spruce_planks")
    k.door(111, 26, 117, 34, "w", w=2, y=2); k.door(111, 26, 117, 34, "s", w=1, y=2)
    k.windows(111, 26, 117, 34, 3, 1, 3, "glass_pane")
    k.set(115, 2, 28, "barrel"); k.set(114, 2, 32, "crafting_table")
    k.roof_pitched(111, 26, 117, 34, 6, "spruce_stairs", "stripped_spruce_log")
    k.fill(110, 2, 24, 118, 2, 24, "spruce_fence"); k.fill(110, 2, 36, 118, 2, 36, "spruce_fence")
    k.reserve(xs - 3, pz - 2, 118, pz + 2); k.reserve(108, 24, 118, 36)
    # boathouse on the beach next to the pier (B)
    k.box(72, 1, 17, 84, 5, 25, "spruce_planks")
    k.air(84, 1, 18, 84, 4, 24)                                               # open to the sea side
    k.door(72, 17, 84, 25, "w", w=2); k.door(72, 17, 84, 25, "s", w=2)
    k.windows(72, 17, 84, 25, 3, 1, 3, "glass_pane")
    k.roof_pitched(72, 17, 84, 25, 6, "dark_oak_stairs", "spruce_planks")
    _rowboat(k, 75, 20, True); k.crates(79, 22, "barrel")
    k.reserve(72, 17, 84, 25, 1)
    _rowboat(k, 88, 44, False); _rowboat(k, 76, 47, True, "spruce_planks")
    # ---- fishing village (A, north-west): huts, net racks, upturned boats
    for hx1, hz1, hx2, hz2 in ((14, 16, 22, 23), (34, 18, 42, 25), (10, 40, 18, 47), (24, 44, 32, 51)):
        k.box(hx1, 1, hz1, hx2, 4, hz2, "stripped_oak_log")
        k.fill(hx1, 1, hz1, hx1, 4, hz1, "spruce_log"); k.fill(hx2, 1, hz1, hx2, 4, hz1, "spruce_log")
        k.fill(hx1, 1, hz2, hx1, 4, hz2, "spruce_log"); k.fill(hx2, 1, hz2, hx2, 4, hz2, "spruce_log")
        k.door(hx1, hz1, hx2, hz2, "s", w=2); k.door(hx1, hz1, hx2, hz2, "e" if hx1 < 30 else "w", w=1); k.door(hx1, hz1, hx2, hz2, "n", w=1)
        k.windows(hx1, hz1, hx2, hz2, 2, 1, 3, "glass_pane")
        k.roof_pitched(hx1, hz1, hx2, hz2, 5, "spruce_stairs", "stripped_oak_log")
        k.set(hx1 + 2, 1, hz1 + 2, "barrel")
        k.reserve(hx1, hz1, hx2, hz2, 1)
    for x, z in ((24, 29), (30, 40)):                                          # net drying racks
        k.fill(x, 1, z, x, 3, z, "spruce_fence"); k.fill(x + 4, 1, z, x + 4, 3, z, "spruce_fence")
        k.fill(x + 1, 3, z, x + 3, 3, z, "spruce_fence")
        k.fill(x + 1, 2, z, x + 3, 2, z, k.b("iron_chain", axis="x"))
    _rowboat(k, 18, 31, True); _rowboat(k, 38, 34, False)
    k.crates(26, 44, "barrel")
    # ---- attackers' beach: cabins, lifeguard tower, boats
    for i, cx in enumerate((18, 30, 42)):
        col = ("light_blue_terracotta", "yellow_terracotta", "pink_terracotta")[i]
        k.box(cx, 1, 103, cx + 6, 4, 108, col, roof="white_terracotta")
        k.door(cx, 103, cx + 6, 108, "n", w=2); k.door(cx, 103, cx + 6, 108, "e", w=1)
        k.windows(cx, 103, cx + 6, 108, 2, 1, 3, "glass_pane")
        k.reserve(cx, 103, cx + 6, 108, 1)
    lx, lz = 74, 96                                                            # lifeguard tower
    for dx in (0, 3):
        for dz in (0, 3):
            k.fill(lx + dx, 1, lz + dz, lx + dx, 5, lz + dz, "stripped_birch_log")
    k.fill(lx - 1, 6, lz - 1, lx + 4, 6, lz + 4, "birch_planks")
    _rail_box(k, lx - 1, lz - 1, lx + 4, lz + 4, 7, "birch_fence", skip=((lx + 1, lz + 4, lx + 1, lz + 4),))
    k.fill(lx, 10, lz, lx + 3, 10, lz + 3, "red_wool")
    for dx in (0, 3):
        for dz in (0, 3):
            k.fill(lx + dx, 7, lz + dz, lx + dx, 9, lz + dz, "birch_fence")
    k.fill(lx + 1, 1, lz + 4, lx + 1, 5, lz + 4, "birch_planks")
    k.ladder(lx + 1, lz + 5, 1, 6, "s")
    k.reserve(lx - 1, lz - 1, lx + 4, lz + 5)
    _rowboat(k, 58, 110, True, "spruce_planks"); _rowboat(k, 86, 108, False)
    # ---- the open beach: sea-stack rocks, driftwood, palms, beached boat (sight-line blockers)
    for x, z, rr in ((70, 56, 3), (73, 70, 4), (62, 90, 3), (64, 36, 2.5), (84, 82, 2.5), (30, 86, 3), (24, 66, 2),
                     (56, 104, 2.5), (82, 54, 2), (36, 34, 2)):
        _boulder(k, x, z, rr)
        k.reserve(int(x - rr), int(z - rr), int(x + rr), int(z + rr), 1)
    # washed-up cargo and a beach bar
    for x, z in ((58, 30), (78, 90), (28, 94), (88, 70)):
        k.fill(x, 1, z, x + 1, 2, z + 1, "spruce_planks"); k.set(x + 2, 1, z, "barrel"); k.set(x, 3, z, "barrel")
        k.reserve(x, z, x + 2, z + 1, 1)
    k.box(52, 1, 92, 58, 3, 96, "stripped_jungle_log", roof="jungle_planks")
    k.air(52, 1, 93, 52, 2, 95); k.air(58, 1, 93, 58, 2, 95); k.door(52, 92, 58, 96, "n", w=2)
    k.fill(53, 1, 94, 57, 1, 94, "jungle_planks")
    k.reserve(52, 92, 58, 96, 1)
    for x, z, col in ((44, 24, "red_wool"), (66, 80, "yellow_wool"), (40, 112, "light_blue_wool"), (86, 60, "white_wool")):
        if k.empty(x - 1, z - 1, x + 1, z + 1):
            k.fill(x, 1, z, x, 2, z, "birch_fence"); k.fill(x - 1, 3, z - 1, x + 1, 3, z + 1, col)
    for x, z, ln, ax in ((60, 24, 5, True), (80, 64, 4, False), (36, 96, 6, True), (90, 96, 4, True), (58, 50, 4, False)):
        if k.empty(x, z, x + (ln if ax else 1), z + (1 if ax else ln)):
            _driftwood(k, x, z, ln, ax)
    def palm(x, z):
        k.tree(x, z, "palm")
    k.scatter(14, palm, 20, 12, 84, 116, 1, 1, 3)
    def wreckage(x, z):
        k.fill(x, 1, z, x + 2, 1, z, r.choice(["dark_oak_planks", "spruce_planks", "barrel"]))
        if r.random() < 0.5:
            k.set(x + 1, 2, z, "barrel")
    k.scatter(22, wreckage, 10, 12, 88, 116, 3, 1, 2)
    k.cover_field(4, 16, 3, 80, 11, "barrel", "spruce_planks", pad=4)
    k.cover_field(4, 16, 116, 80, 124, "barrel", "spruce_planks", pad=4)
    _tufts(k, 4, 10, 40, 118, 0.08, ("short_grass", "short_grass", "fern"))
    return {"site": {"a": (28, 33), "b": (86, 38)}, "accent": "yellow_terracotta"}


# ====================================================================== 4. oil rig (void)
def _deck(k, x1, z1, x2, z2, base, edge="yellow_terracotta", grates=4):
    """Steel deck platform at y 0: base plate, panel seams every 8, a few grate panels, a hazard edge."""
    r = k.r
    k.paint(x1, z1, x2, z2, base)
    for x in range(x1 + 8, x2, 8):
        k.paint(x, z1, x, z2, "gray_concrete" if base != "gray_concrete" else "light_gray_concrete")
    for z in range(z1 + 8, z2, 8):
        k.paint(x1, z, x2, z, "gray_concrete" if base != "gray_concrete" else "light_gray_concrete")
    for _ in range(grates):
        gx, gz = r.randint(x1 + 2, max(x1 + 2, x2 - 5)), r.randint(z1 + 2, max(z1 + 2, z2 - 5))
        k.paint(gx, gz, gx + 2, gz + 2, "waxed_copper_grate")
    for xa, za, xb, zb in ((x1, z1, x2, z1), (x1, z2, x2, z2), (x1, z1, x1, z2), (x2, z1, x2, z2)):
        k.paint(xa, za, xb, zb, edge)


def _catwalk(k, x1, z1, x2, z2):
    """Grate catwalk (rails on the two long sides) between two decks; give the full width incl. the rail rows."""
    k.paint(x1, z1, x2, z2, "waxed_copper_grate")
    if x2 - x1 < z2 - z1:
        k.fill(x1, 1, z1, x1, 1, z2, "iron_bars"); k.fill(x2, 1, z1, x2, 1, z2, "iron_bars")
    else:
        k.fill(x1, 1, z1, x2, 1, z1, "iron_bars"); k.fill(x1, 1, z2, x2, 1, z2, "iron_bars")


def _edge_rails(k, x1, z1, x2, z2, chance=0.55):
    """Iron railing on parts of a rectangular deck's edges (runs of 5..9, only where the edge cell is free)."""
    r = k.r
    for xa, za, xb, zb in ((x1, z1, x2, z1), (x1, z2, x2, z2), (x1, z1, x1, z2), (x2, z1, x2, z2)):
        cells = [(x, za) for x in range(xa, xb + 1)] if za == zb else [(xa, z) for z in range(za, zb + 1)]
        i = 0
        while i < len(cells):
            ln = r.randint(5, 9)
            if r.random() < chance:
                for x, z in cells[i:i + ln]:
                    if not k.a[x, 1, z] and k.a[x, 0, z]:
                        # keep catwalk mouths open: no rail where the outside neighbour is floor
                        out = [(x + dx, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                        if all(not (0 <= ox < k.n and 0 <= oz < k.n) or not k.a[ox, 0, oz] or (x1 <= ox <= x2 and z1 <= oz <= z2)
                               for ox, oz in out):
                            k.set(x, 1, z, "iron_bars")
            i += ln + r.randint(2, 6)


def _htank(k, x1, x2, z, cy, col, cap="light_gray_concrete"):
    """Horizontal tank along x on saddles (cross-section 3 x 3 with cut corners)."""
    k.fill(x1, cy - 1, z - 1, x2, cy + 1, z + 1, col)
    for x in (x1, x2):
        for dy, dz in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            k.set(x, cy + dy, z + dz, 0)
    k.fill(x1, cy, z, x1, cy, z, cap); k.fill(x2, cy, z, x2, cy, z, cap)
    for x in range(x1 + 1, x2, 4):
        k.fill(x, 1, z - 1, x, cy - 2, z + 1, "gray_concrete") if cy - 2 >= 1 else None


@design("oilrig")
def oilrig(k):
    """Offshore oil rig in the rain over an open sea (void: falling off kills). Steel deck platforms at y 0 joined by
    railed grate catwalks: the two spawn decks (north / south), a big central drill deck with the red derrick (stairs
    up to the drill floor, ladder up the drill pipe to the monkey board), a process deck with separators and a flare
    stack (A), a crane deck (B; the crane's boom swings over the centre), a round helipad with a parked helicopter and the
    living-quarters block for the attackers; pipes, tanks, containers and lifeboats on davits."""
    n, r = k.n, k.r
    k.fill(0, 0, 0, n - 1, k.h - 1, n - 1, 0)
    decks = {"N": (12, 2, 115, 17), "S": (12, 110, 115, 125), "C": (34, 40, 93, 87),
             "A": (4, 22, 30, 52), "B": (97, 22, 123, 52), "Q": (97, 75, 123, 105)}
    _deck(k, *decks["N"], "gray_concrete", grates=6)
    _deck(k, *decks["S"], "gray_concrete", grates=6)
    _deck(k, *decks["C"], "smooth_stone", grates=10)
    _deck(k, *decks["A"], "light_gray_concrete")
    _deck(k, *decks["B"], "light_gray_concrete")
    _deck(k, *decks["Q"], "smooth_stone")
    hx, hz = 17, 92                                                         # helipad: round deck
    k.disc(hx, hz, 13, 0, "yellow_terracotta")
    k.disc(hx, hz, 12, 0, "gray_concrete")
    k.ring(hx, hz, 8.5, 9.6, 0, 0, "yellow_concrete")
    for dz in range(-4, 5):
        k.set(hx - 3, 0, hz + dz, "white_concrete"); k.set(hx + 3, 0, hz + dz, "white_concrete")
    k.paint(hx - 3, hz, hx + 3, hz, "white_concrete")
    # catwalks
    for c in ((13, 18, 17, 21), (110, 18, 114, 21), (61, 18, 66, 39),
              (13, 106, 17, 109), (110, 106, 114, 109), (61, 88, 66, 109),
              (31, 43, 33, 47), (94, 43, 96, 47), (94, 81, 96, 85), (28, 90, 33, 94),
              (7, 53, 11, 81), (116, 53, 120, 74)):
        x1, z1, x2, z2 = c
        if x2 - x1 < z2 - z1:
            _catwalk(k, x1, z1, x2, z2)
        else:
            k.paint(x1, z1, x2, z2, "waxed_copper_grate")
            k.fill(x1, 1, z1, x2, 1, z1, "iron_bars"); k.fill(x1, 1, z2, x2, 1, z2, "iron_bars")
        k.reserve(x1, z1, x2, z2)
    # ---- derrick on the central deck: drill floor y 4 on legs (stairs N + S), tapering red tower, monkey board y 17
    cx, cz = 64, 64
    k.fill(56, 4, 56, 72, 4, 72, "polished_andesite")
    for lx in (56, 71):
        for lz in (56, 71):
            k.fill(lx, 1, lz, lx + 1, 3, lz + 1, "gray_concrete")
    k.fill(63, 1, 63, 65, 3, 65, "iron_block")                               # BOP stack under the floor
    for sx in (63, 64, 65):
        k.stairs_run(sx, 1, 52, "s", 4, "andesite_stairs", fill="gray_concrete")
        k.stairs_run(sx, 1, 76, "n", 4, "andesite_stairs", fill="gray_concrete")
    _rail_box(k, 56, 56, 72, 72, 5, "iron_bars", skip=((63, 56, 65, 56), (63, 72, 65, 72)))
    for y in range(5, 28):
        d = int(round(7 - (y - 5) * 5 / 22))
        for sx in (-1, 1):
            for sz in (-1, 1):
                k.set(cx + sx * d, y, cz + sz * d, "red_concrete")
        if y in (11, 16, 21, 25):
            _rail_box(k, cx - d, cz - d, cx + d, cz + d, y, "red_concrete")
    k.fill(62, 28, 62, 66, 28, 66, "gray_concrete"); k.fill(63, 29, 63, 65, 29, 65, "red_concrete")
    k.fill(cx, 5, cz, cx, 27, cz, "iron_block")                              # drill pipe / kelly
    k.fill(cx - 1, 5, cz - 1, cx + 1, 5, cz + 1, "iron_block")              # rotary table
    k.fill(61, 18, 61, 67, 18, 67, "waxed_copper_grate")                     # monkey board
    _rail_box(k, 61, 61, 67, 67, 19, "iron_bars")
    k.ladder(cx, cz - 1, 6, 18, "n")
    k.set(cx, 5, cz - 1, "iron_block")
    k.reserve(55, 51, 73, 77)
    # pipe racks, tanks, mud pumps, containers on the central deck
    k.fill(38, 1, 50, 52, 1, 50, "iron_block"); k.fill(38, 1, 52, 52, 1, 52, "yellow_terracotta")
    k.fill(76, 1, 78, 90, 1, 78, "iron_block"); k.fill(76, 1, 76, 90, 1, 76, "yellow_terracotta")
    for tx, tz in ((40, 44), (88, 44), (40, 83), (88, 83)):
        k.disc(tx, tz, 2, 1, "white_concrete", 6); k.disc(tx, tz, 1, 7, "light_gray_concrete")
        k.reserve(tx - 3, tz - 3, tx + 3, tz + 3)
    for bx, bz in ((76, 46), (42, 74)):
        k.box(bx, 1, bz, bx + 7, 3, bz + 4, "light_gray_concrete", roof="gray_concrete")
        k.door(bx, bz, bx + 7, bz + 4, "w", w=2); k.door(bx, bz, bx + 7, bz + 4, "e", w=2)
        k.windows(bx, bz, bx + 7, bz + 4, 2, 1, 2, "iron_bars")
        k.reserve(bx, bz, bx + 7, bz + 4, 1)
    k.container(44, 58, False, "orange_concrete"); k.reserve(44, 58, 46, 64, 1)
    k.container(81, 62, False, "blue_concrete", 1); k.reserve(81, 62, 83, 68, 1)
    k.container(50, 81, True, "red_concrete"); k.reserve(50, 81, 56, 83, 1)
    k.container(72, 42, True, "green_concrete"); k.reserve(72, 42, 78, 44, 1)
    # two raised pipe decks (y 3) on the central deck's west and east sides, stairs up, cover under them
    for x1, z1, x2, z2, st in ((36, 60, 45, 68, "s"), (83, 58, 91, 66, "n")):
        k.fill(x1, 3, z1, x2, 3, z2, "waxed_copper_grate")
        for px in (x1, x2):
            for pz in (z1, z2):
                k.fill(px, 1, pz, px, 2, pz, "gray_concrete")
        _rail_box(k, x1, z1, x2, z2, 4, "iron_bars", skip=((x1 + 3, z1 if st == "n" else z2, x1 + 4, z1 if st == "n" else z2),))
        sz = z2 + 3 if st == "s" else z1 - 3
        for sx in (x1 + 3, x1 + 4):
            k.stairs_run(sx, 1, sz, "n" if st == "s" else "s", 3, "andesite_stairs", fill="gray_concrete")
        k.fill(x1 + 1, 1, z1 + 2, x1 + 1, 1, z2 - 2, "iron_block")
        k.reserve(x1, min(z1, sz), x2, max(z2, sz))
    # ---- A: process deck (separators, manifold, flare stack)
    _htank(k, 8, 20, 28, 3, "white_concrete")
    _htank(k, 12, 24, 46, 3, "light_gray_concrete")
    k.reserve(7, 26, 25, 30); k.reserve(11, 44, 25, 48)
    k.fill(24, 1, 32, 24, 2, 40, "iron_block"); k.fill(24, 3, 32, 27, 3, 32, "iron_block")
    k.fill(8, 1, 38, 11, 2, 39, "yellow_concrete")
    for x, z in ((5, 23), (7, 23), (5, 25), (7, 25)):
        k.fill(x, 1, z, x, 20, z, "iron_bars")
    for y in range(4, 21, 4):
        k.fill(5, y, 23, 7, y, 25, "gray_concrete"); k.set(6, y, 24, 0)
    k.fill(6, 21, 24, 6, 21, 24, "shroomlight")
    k.reserve(4, 22, 8, 26)
    # ---- B: crane deck (pedestal, cab, boom over the centre with a hanging load) + control cabin
    px, pz = 117, 28
    k.disc(px, pz, 2, 1, "yellow_concrete", 10)
    k.box(px - 3, 11, pz - 2, px + 2, 13, pz + 2, "yellow_concrete", roof="gray_concrete")
    k.fill(px - 3, 12, pz - 1, px - 3, 12, pz + 1, "black_stained_glass")
    _line3(k, (px - 3, 12, pz), (82, 21, 50), "yellow_concrete")
    _line3(k, (px, 14, pz), (px, 17, pz), "yellow_concrete")
    _line3(k, (px, 17, pz), (82, 21, 50), "iron_chain")
    k.fill(82, 9, 50, 82, 20, 50, k.b("iron_chain", axis="y"))
    k.fill(81, 6, 49, 83, 8, 51, "orange_concrete")                        # hanging load over the deck
    k.reserve(px - 3, pz - 3, px + 3, pz + 3)
    k.box(100, 1, 24, 107, 4, 29, "white_concrete", roof="gray_concrete")
    k.door(100, 24, 107, 29, "s", w=2); k.door(100, 24, 107, 29, "w", w=1)
    k.windows(100, 24, 107, 29, 2, 1, 2, "light_blue_stained_glass_pane")
    k.reserve(100, 24, 107, 29, 1)
    k.fill(116, 1, 44, 121, 2, 46, "barrel"); k.fill(100, 1, 46, 101, 2, 50, "light_gray_concrete")
    # ---- helipad: parked helicopter + windsock mast
    k.fill(hx - 1, 1, hz - 3, hx + 1, 3, hz + 2, "gray_concrete")
    k.fill(hx - 1, 2, hz - 3, hx + 1, 2, hz - 3, "black_stained_glass")
    k.fill(hx, 2, hz + 3, hx, 2, hz + 8, "gray_concrete"); k.fill(hx, 3, hz + 8, hx, 4, hz + 8, "red_concrete")
    k.fill(hx, 4, hz - 4, hx, 4, hz + 5, "black_concrete"); k.fill(hx - 5, 4, hz, hx + 5, 4, hz, "black_concrete")
    k.fill(hx - 2, 1, hz - 2, hx - 2, 1, hz + 1, "iron_bars"); k.fill(hx + 2, 1, hz - 2, hx + 2, 1, hz + 1, "iron_bars")
    k.reserve(hx - 3, hz - 5, hx + 3, hz + 9)
    k.fill(6, 1, 86, 6, 6, 86, "iron_bars"); k.set(6, 7, 86, "orange_wool")
    # ---- attackers: living quarters (3 floors, roof deck) + lifeboats
    k.house(101, 80, 118, 96, 3, "white_concrete", "light_gray_concrete", band="orange_concrete",
            glass="light_blue_stained_glass_pane", doors=("w", "n", "s"), crate="barrel")
    k.fill(110, 17, 84, 110, 22, 84, "iron_bars"); k.fill(109, 22, 84, 111, 22, 84, "iron_bars")
    k.fill(100, 1, 100, 102, 2, 101, "light_gray_concrete")
    def lifeboat(x, z, along_x, out):
        if along_x:
            k.fill(x, 1, z + out, x + 5, 2, z + out, "orange_concrete"); k.fill(x + 1, 3, z + out, x + 4, 3, z + out, "white_concrete")
            for dx in (0, 5):
                k.set(x + dx, 3, z, "iron_bars"); k.set(x + dx, 2, z, "iron_bars"); k.set(x + dx, 1, z, "iron_bars")
        else:
            k.fill(x + out, 1, z, x + out, 2, z + 5, "orange_concrete"); k.fill(x + out, 3, z + 1, x + out, 3, z + 4, "white_concrete")
            for dz in (0, 5):
                k.set(x, 1, z + dz, "iron_bars"); k.set(x, 2, z + dz, "iron_bars"); k.set(x, 3, z + dz, "iron_bars")
    for x in (24, 50, 80, 100):
        lifeboat(x, 2, True, -1)
        lifeboat(x + 6, 125, True, 1)
    lifeboat(123, 80, False, 1); lifeboat(123, 92, False, 1); lifeboat(4, 40, False, -1)
    # spawn decks: low cover, pipe bundles, tool crates
    for z0 in (6, 119):
        for x in (22, 46, 74, 98):
            k.fill(x, 1, z0, x + 4, 1, z0, "iron_block") if r.random() < 0.6 else k.fill(x, 1, z0, x + 1, 2, z0 + 1, "barrel")
    k.fill(40, 1, 12, 44, 2, 13, "light_gray_concrete"); k.fill(84, 1, 114, 88, 2, 115, "light_gray_concrete")
    # railings on parts of the deck edges (never at catwalk mouths)
    for d in decks.values():
        _edge_rails(k, *d)
    # extra cover on the side decks
    def crate(x, z):
        if k.a[x - 1:x + 4, 0, z - 1:z + 4].all():
            k.cover(x, z, "barrel", "light_gray_concrete")
    for d in ("A", "B", "Q"):
        x1, z1, x2, z2 = decks[d]
        k.scatter(4, crate, x1 + 2, z1 + 2, x2 - 4, z2 - 4, 3, 3, 2)
    k.scatter(10, crate, 36, 42, 90, 84, 3, 3, 2)
    return {"site": {"a": (17, 37), "b": (109, 39)}, "accent": "orange_terracotta"}


# ====================================================================== 5. mountain monastery
def _terrace(k, x1, z1, x2, z2, level, wall="stone_bricks", top="grass_block"):
    """Raised garden terrace: retaining wall body up to level - 1, `top` at level."""
    if level > 1:
        k.fill(x1, 1, z1, x2, level - 1, z2, wall)
    k.fill(x1, level, z1, x2, level, z2, top)


@design("monastery")
def monastery(k):
    """Mountain monastery among pines: rock outcrops along both side edges, terraced gardens stepping up toward them,
    a stone church with a west bell tower (ladder up to the belfry) and a round apse on the north, the square cloister in
    the middle (arcaded walk round a grass garth with a well, monks' cells, chapter house, refectory, dormitory, gate
    passages on all sides), stone paths with strings of prayer flags, a herb garden (A), the bell yard (B), and a guest
    house, stables and the gate for the attackers."""
    n, r = k.n, k.r
    k.ground("grass_block", ["podzol", "coarse_dirt", "podzol", "moss_block"], patches=60, rmin=2, rmax=5)
    # rock outcrops (both side edges)
    rocks = ("stone", "andesite", "stone", "tuff", "cobblestone")
    for z in range(n):
        for side in (0, 1):
            wob = 7 + 3 * math.sin(z / 9.0 + side * 3) + 2 * math.sin(z / 4.1 + side)
            for e in range(0, int(wob) + 1):
                x = e if side == 0 else n - 1 - e
                hh = int(min(22, (wob - e) * 1.8 + 3 + 2 * math.sin(z / 5.0 + e)))
                if hh < 1:
                    continue
                k.fill(x, 1, z, x, hh, z, rocks[(z * 7 + e * 3 + side) % len(rocks)])
                k.set(x, hh + 1, z, "snow_block" if hh > 14 else ("grass_block" if hh < 9 else "stone"))
    for x in range(n):
        for z in (0, n - 1):
            if not k.a[x, 1, z]:
                k.fill(x, 1, z, x, 2, z, "cobblestone")
    k.reserve(0, 0, 12, n - 1); k.reserve(n - 13, 0, n - 1, n - 1)
    # terraced gardens rising toward the rocks (west and east), stairs between the levels
    for lvl, xa, xb in ((3, 13, 17), (2, 18, 23), (1, 24, 29)):
        _terrace(k, xa, 34, xb, 98, lvl, "mossy_stone_bricks" if lvl == 3 else "stone_bricks")
    for lvl, xa, xb in ((1, 98, 103), (2, 104, 109), (3, 110, 114)):
        _terrace(k, xa, 32, xb, 96, lvl, "mossy_stone_bricks" if lvl == 3 else "stone_bricks")
    for z in (44, 66, 88):                                                   # stairs up the terraces
        for xs, d in ((29, "w"), (23, "w")):
            lvl = 1 if xs == 29 else 2
            k.set(xs + 1, 1, z, k.b("stone_brick_stairs", facing="west")) if lvl == 1 else k.set(xs, lvl, z, k.b("stone_brick_stairs", facing="west"))
        for xs in (98, 104):
            lvl = 1 if xs == 98 else 2
            k.set(xs - 1, 1, z, k.b("stone_brick_stairs", facing="east")) if lvl == 1 else k.set(xs, lvl, z, k.b("stone_brick_stairs", facing="east"))
    # planted beds and trellises on the terraces
    for z in range(36, 97, 4):
        for x, y in ((15, 4), (20, 3), (26, 2), (101, 2), (106, 3), (112, 4)):
            if r.random() < 0.55:
                k.set(x, y, z, r.choice(["azalea", "flowering_azalea", "poppy", "cornflower", "oxeye_daisy", "fern"]))
    for z in (50, 76):
        for x, y in ((20, 3), (106, 3)):
            k.fill(x, y, z, x, y + 2, z, "spruce_fence"); k.fill(x, y, z + 4, x, y + 2, z + 4, "spruce_fence")
            k.fill(x, y + 2, z + 1, x, y + 2, z + 3, "oak_leaves")
    for (xa, xb, lvl) in ((13, 17, 3), (18, 23, 2), (24, 29, 1), (98, 103, 1), (104, 109, 2), (110, 114, 3)):
        for z in range(35, 97, 3):                                             # furrows between the planted rows
            k.fill(xa + 1, lvl, z, xb - 1, lvl, z, "rooted_dirt" if lvl != 2 else "coarse_dirt")
        for z in range(40, 95, 9):                                             # small fruit trees
            tx = (xa + xb) // 2
            if not k.a[tx, lvl + 1, z]:
                k.fill(tx, lvl + 1, z, tx, lvl + 3, z, "oak_log")
                k.fill(tx - 1, lvl + 3, z - 1, tx + 1, lvl + 4, z + 1, "flowering_azalea_leaves")
                k.set(tx, lvl + 3, z, "oak_log"); k.set(tx, lvl + 5, z, "azalea_leaves")
    k.reserve(13, 32, 29, 98); k.reserve(98, 30, 114, 96)
    # stone paths
    k.paint(62, 86, 65, 125, "cobblestone"); k.paint(62, 2, 65, 30, "cobblestone")
    k.noise_paint(62, 2, 65, 125, ["mossy_cobblestone", "gravel"], 0.25)
    k.paint(30, 45, 97, 46, "gravel")                                         # church yard lane
    k.paint(32, 64, 43, 67, "cobblestone"); k.paint(84, 64, 97, 67, "cobblestone")
    # ---- church: nave (E-W), round apse at the east end, bell tower at the west end
    nx1, nz1, nx2, nz2 = 46, 30, 79, 42
    k.box(nx1, 1, nz1, nx2, 8, nz2, "stone_bricks")
    k.fill(nx1, 1, nz1, nx2, 1, nz2, "mossy_stone_bricks"); k.air(nx1 + 1, 1, nz1 + 1, nx2 - 1, 1, nz2 - 1)
    for x in range(nx1 + 3, nx2 - 1, 4):
        k.fill(x, 4, nz1, x, 6, nz1, "glass_pane"); k.fill(x, 4, nz2, x, 6, nz2, "glass_pane")
        k.fill(x - 1, 1, nz1 - 1, x - 1, 5, nz1 - 1, "stone_bricks"); k.fill(x - 1, 1, nz2 + 1, x - 1, 5, nz2 + 1, "stone_bricks")
    k.roof_pitched(nx1, nz1, nx2, nz2, 9, "spruce_stairs", "stone_bricks")
    k.paint(nx1 + 1, nz1 + 1, nx2 - 1, nz2 - 1, "polished_andesite")
    k.door(nx1, nz1, nx2, nz2, "n", w=3, at=57); k.door(nx1, nz1, nx2, nz2, "s", w=3, at=68)
    for x in range(nx1 + 4, nx2 - 6, 3):                                      # pews facing the apse (east)
        k.fill(x, 1, nz1 + 2, x, 1, 34, k.b("spruce_stairs", facing="west"))
        k.fill(x, 1, 38, x, 1, nz2 - 2, k.b("spruce_stairs", facing="west"))
    ax, az = 80, 36
    for x in range(80, 87):
        for z in range(29, 44):
            d = math.hypot(x - ax, z - az)
            if d <= 6.5 and x >= 80:
                k.fill(x, 0, z, x, 0, z, "polished_andesite")
                if d > 5.5:
                    k.fill(x, 1, z, x, 7, z, "stone_bricks")
                else:
                    k.air(x, 1, z, x, 7, z)
    for i in range(4):
        k.disc(ax, az, 6 - i * 1.5, 8 + i, "spruce_planks")
    k.air(nx2, 1, 33, nx2, 6, 39)                                             # nave open into the apse
    k.fill(82, 1, 35, 83, 1, 37, "smooth_quartz"); k.set(82, 2, 36, "candle"); k.set(83, 2, 36, "candle")
    tx1, tz1, tx2, tz2 = 38, 32, 45, 40                                       # bell tower
    k.box(tx1, 1, tz1, tx2, 22, tz2, "stone_bricks")
    k.fill(tx1, 1, tz1, tx2, 2, tz2, "mossy_cobblestone"); k.air(tx1 + 1, 1, tz1 + 1, tx2 - 1, 2, tz2 - 1)
    k.door(tx1, tz1, tx2, tz2, "w", w=2); k.door(tx1, tz1, tx2, tz2, "n", w=2)
    k.air(tx2, 1, 35, nx1, 3, 37)                                             # into the nave
    for y in (6, 11, 16):
        k.fill(tx1 + 1, y, tz1 + 1, tx2 - 1, y, tz2 - 1, "spruce_planks")
        k.air(tx1 + 1, y, tz1 + 1, tx1 + 1, y, tz1 + 1)
        k.fill(tx1, y + 1, 36, tx1, y + 2, 36, "glass_pane")
    k.ladder(tx1 + 1, tz1 + 1, 1, 18, "s")
    k.fill(tx1 + 1, 18, tz1 + 1, tx2 - 1, 18, tz2 - 1, "spruce_planks")
    k.set(tx1 + 1, 18, tz1 + 1, k.b("ladder", facing="south"))
    for y in range(19, 22):                                                    # belfry openings
        k.air(tx1, y, 35, tx1, y, 37); k.air(tx2, y, 35, tx2, y, 37)
        k.air(40, y, tz1, 43, y, tz1); k.air(40, y, tz2, 43, y, tz2)
    k.fill(tx1, 19, 35, tx1, 19, 37, "stone_brick_wall"); k.fill(tx2, 19, 35, tx2, 19, 37, "stone_brick_wall")
    k.fill(40, 19, tz1, 43, 19, tz1, "stone_brick_wall"); k.fill(40, 19, tz2, 43, 19, tz2, "stone_brick_wall")
    k.set(42, 22, 36, k.b("bell", attachment="ceiling", facing="north", powered="false"))
    k.fill(tx1, 22, tz1, tx2, 22, tz2, "stone_bricks"); k.air(42, 22, 36, 42, 22, 36)
    k.set(42, 22, 36, k.b("bell", attachment="ceiling", facing="north", powered="false"))
    k.fill(tx1, 23, tz1, tx2, 23, tz2, "stone_bricks")
    _hipped(k, tx1 - 1, tz1 - 1, tx2 + 1, tz2 + 1, 24, "dark_oak_planks")
    k.reserve(tx1 - 1, tz1 - 1, 87, nz2 + 1)
    # ---- cloister: arcaded walk round the garth, ranges of rooms on the 4 sides
    ox1, oz1, ox2, oz2 = 44, 48, 83, 85                                       # outer walls
    gx1, gz1, gx2, gz2 = 55, 59, 72, 74                                       # garth
    k.paint(ox1, oz1, ox2, oz2, "stone_bricks")
    k.paint(gx1, gz1, gx2, gz2, "grass_block")
    k.box(ox1, 1, oz1, ox2, 5, oz2, "cobblestone")
    k.fill(ox1, 5, oz1, ox2, 5, oz2, "stone_bricks"); k.air(ox1 + 1, 5, oz1 + 1, ox2 - 1, 5, oz2 - 1)
    # walk: between the range walls (x 51 / 76, z 55 / 78) and the garth arcade (x 54 / 73, z 58 / 75)
    wx1, wz1, wx2, wz2 = 51, 55, 76, 78
    k.box(wx1, 1, wz1, wx2, 5, wz2, "cobblestone")                            # inner range walls
    k.fill(wx1 + 1, 4, wz1 + 1, wx2 - 1, 4, wz2 - 1, "spruce_slab")           # walk roof
    k.air(gx1 - 1, 4, gz1 - 1, gx2 + 1, 5, gz2 + 1)
    k.fill(gx1 - 1, 1, gz1 - 1, gx2 + 1, 3, gz2 + 1, "stone_bricks")          # arcade
    k.air(gx1, 1, gz1, gx2, 3, gz2)
    for x in range(gx1, gx2 + 1):
        if (x - gx1) % 3:
            k.air(x, 1, gz1 - 1, x, 2, gz1 - 1); k.air(x, 1, gz2 + 1, x, 2, gz2 + 1)
    for z in range(gz1, gz2 + 1):
        if (z - gz1) % 3:
            k.air(gx1 - 1, 1, z, gx1 - 1, 2, z); k.air(gx2 + 1, 1, z, gx2 + 1, 2, z)
    k.fill(gx1 - 1, 3, gz1 - 1, gx2 + 1, 3, gz2 + 1, k.b("stone_brick_slab", type="top"))
    k.air(gx1, 3, gz1, gx2, 3, gz2)
    k.fill(gx1 - 1, 4, gz1 - 1, gx2 + 1, 4, gz2 + 1, "spruce_slab"); k.air(gx1, 4, gz1, gx2, 4, gz2)
    # garth: cross paths, a well, a yew
    k.paint(63, gz1, 64, gz2, "gravel"); k.paint(gx1, 66, gx2, 67, "gravel")
    k.fill(62, 1, 65, 65, 1, 68, "cobblestone"); k.fill(63, 1, 66, 64, 1, 67, "water")
    k.fill(62, 2, 65, 62, 3, 65, "spruce_fence"); k.fill(65, 2, 68, 65, 3, 68, "spruce_fence")
    k.fill(62, 4, 65, 65, 4, 68, "spruce_slab")
    k.tree(58, 62, "spruce", 7); k.tree(69, 71, "dark_oak")
    # ranges: west = monks' cells, east = chapter house, north = dormitory, south = refectory; gates on 4 sides
    for z in range(wz1 + 1, wz2, 5):
        k.fill(ox1 + 1, 1, z - 1, wx1 - 1, 4, z - 1, "cobblestone") if z > wz1 + 1 else None
        k.air(wx1, 1, z + 1, wx1, 2, z + 2)                                    # cell doors onto the walk
        k.set(ox1 + 2, 1, z + 1, "spruce_slab"); k.set(ox1 + 2, 1, z + 2, "spruce_slab")
        k.fill(ox1, 2, z + 1, ox1, 3, z + 1, "glass_pane")
    k.fill(ox1 + 1, 1, 65, wx1 - 1, 4, 66, 0)
    k.air(ox1, 1, 65, ox1, 3, 66); k.air(wx1, 1, 65, wx1, 3, 66)              # west gate
    k.air(ox2, 1, 65, ox2, 3, 66); k.air(wx2, 1, 64, wx2, 3, 69)              # east gate + chapter house door
    for z in range(58, 76, 3):
        k.fill(80, 1, z, 81, 1, z, k.b("spruce_stairs", facing="west"))
    k.fill(ox2, 2, 58, ox2, 3, 76, "glass_pane"); k.fill(ox2, 2, 64, ox2, 3, 67, 0)
    for zz in (oz1, oz2):                                                      # north + south gates
        k.air(62, 1, zz, 65, 3, zz)
    k.air(62, 1, wz1, 65, 3, wz1); k.air(62, 1, wz2, 65, 3, wz2)
    for x in range(ox1 + 3, ox2 - 2, 4):                                       # refectory tables
        k.fill(x, 1, 81, x + 2, 1, 81, "spruce_planks") if not (61 <= x <= 66 or 61 <= x + 2 <= 66) else None
        k.fill(x, 2, oz2, x, 3, oz2, "glass_pane") if not 60 <= x <= 67 else None
        k.fill(x, 2, oz1, x, 3, oz1, "glass_pane") if not 60 <= x <= 67 else None
    for x in (ox1 + 6, 56, 71, ox2 - 6):
        k.air(x, 1, wz1, x + 1, 2, wz1); k.air(x, 1, wz2, x + 1, 2, wz2)
    k.roof_pitched(ox1, oz1, ox2, wz1, 6, "spruce_stairs", "cobblestone")
    k.roof_pitched(ox1, wz2, ox2, oz2, 6, "spruce_stairs", "cobblestone")
    _roof_z(k, ox1, wz1 + 1, wx1, wz2 - 1, 6, "spruce_stairs", "cobblestone")
    _roof_z(k, wx2, wz1 + 1, ox2, wz2 - 1, 6, "spruce_stairs", "cobblestone")
    k.reserve(ox1 - 1, oz1 - 1, ox2 + 1, oz2 + 1)
    # ---- A: herb garden (north-west) with low beds and a sundial; B: bell yard (north-east) with a shrine
    for bx, bz in ((22, 16), (36, 16), (22, 28), (36, 28)):
        k.fill(bx, 1, bz, bx + 3, 1, bz + 1, "spruce_planks")
        k.fill(bx, 1, bz, bx + 3, 1, bz + 1, "moss_block")
    k.fill(29, 1, 12, 31, 1, 12, "chiseled_stone_bricks"); k.set(30, 2, 12, "stone_brick_wall")     # sundial
    k.reserve(20, 14, 42, 32)
    k.fill(96, 1, 16, 100, 1, 18, "stone_bricks")                              # wayside shrine
    k.fill(97, 2, 17, 99, 4, 17, "stone_bricks"); k.set(98, 2, 18, "candle")
    k.fill(96, 5, 16, 100, 5, 18, "spruce_slab")
    for x, z in ((88, 26), (108, 22)):
        k.fill(x, 1, z, x, 2, z, "stone_brick_wall"); k.set(x, 3, z, "lantern")
    k.reserve(94, 14, 102, 20)
    # ---- attackers: guest house + stables (south-west), gatehouse on the path, wood store (south-east)
    k.house(18, 100, 34, 110, 2, "spruce_planks", "dark_oak_planks", band="stripped_spruce_log", glass="glass_pane",
            doors=("n", "e"), pitched="dark_oak_stairs", crate="barrel")
    k.box(40, 1, 102, 52, 4, 110, "stripped_spruce_log", roof="spruce_slab")
    k.air(40, 1, 103, 40, 3, 109); k.door(40, 102, 52, 110, "n", w=2)
    for z in range(104, 110, 2):
        k.fill(44, 1, z, 49, 1, z, "spruce_fence")
    k.fill(50, 1, 104, 51, 2, 106, "hay_block")
    k.reserve(40, 102, 52, 110, 1)
    for x in (58, 69):                                                         # gatehouse on the south path
        k.fill(x, 1, 96, x + 1, 7, 99, "stone_bricks")
    k.fill(58, 6, 96, 70, 7, 99, "stone_bricks"); k.fill(58, 8, 96, 70, 8, 99, "spruce_slab")
    k.fill(46, 1, 97, 57, 3, 97, "cobblestone_wall"); k.fill(71, 1, 97, 82, 3, 97, "cobblestone_wall")
    k.air(52, 1, 97, 53, 3, 97); k.air(76, 1, 97, 77, 3, 97)
    k.reserve(46, 95, 82, 100)
    k.box(84, 1, 102, 96, 4, 110, "spruce_planks", roof="spruce_slab")
    k.air(84, 1, 104, 84, 3, 108); k.door(84, 102, 96, 110, "n", w=2)
    for z in (104, 107):
        k.fill(88, 1, z, 94, 2, z + 1, k.b("spruce_log", axis="x"))
    k.reserve(84, 102, 96, 110, 1)
    # fish pond (south-east) and stone cairns
    for x in range(100, 113):
        for z in range(100, 110):
            if ((x - 106) / 6.5) ** 2 + ((z - 105) / 4.5) ** 2 <= 1:
                k.set(x, 0, z, "water")
            elif ((x - 106) / 7.5) ** 2 + ((z - 105) / 5.5) ** 2 <= 1:
                k.set(x, 0, z, "mossy_cobblestone")
    k.set(103, 1, 104, "lily_pad"); k.set(108, 1, 106, "lily_pad")
    k.reserve(98, 98, 114, 111)
    for x, z in ((48, 22), (80, 18), (24, 86), (104, 90)):
        if k.empty(x, z, x, z):
            k.fill(x, 1, z, x, 1, z, "cobblestone"); k.set(x, 2, z, "andesite")
    # prayer-flag strings over the paths
    flags = ["red_wool", "yellow_wool", "white_wool", "green_wool", "blue_wool"]
    for z in (20, 92, 113):
        _flags(k, 58, z, 69, z, 5, flags)
    _flags(k, 33, 52, 33, 62, 5, flags); _flags(k, 94, 52, 94, 62, 5, flags)
    # pines and boulders
    def pine(x, z):
        k.tree(x, z, "spruce")
    k.scatter(14, pine, 14, 12, 113, 30, 1, 1, 3)
    k.scatter(12, pine, 14, 86, 113, 112, 1, 1, 3)
    k.scatter(6, pine, 30, 34, 43, 94, 1, 1, 3)
    k.scatter(6, pine, 84, 34, 97, 94, 1, 1, 3)
    def boulder(x, z):
        _ellipsoid(k, x, 0.5, z, r.uniform(1.3, 2.4), r.uniform(1.5, 2.5), r.uniform(1.2, 2.2), r.choice(["mossy_cobblestone", "andesite", "stone"]))
    k.scatter(10, boulder, 14, 14, 113, 113, 3, 3, 2)
    k.cover_field(6, 14, 50, 113, 94, "barrel", "mossy_cobblestone", pad=2)
    k.cover_field(4, 16, 3, 112, 11, "hay_block", "cobblestone_wall", pad=4)
    k.cover_field(4, 16, 116, 112, 124, "hay_block", "cobblestone_wall", pad=4)
    _tufts(k, 12, 2, 116, 125, 0.06, ("short_grass", "fern", "short_grass"))
    return {"site": {"a": (30, 23), "b": (98, 27)}, "accent": "white_terracotta"}


# ====================================================================== 6. safari camp
def _jeep(k, x, z, along_x=True, color="green_terracotta"):
    """Open safari jeep 5 x 3: body, wheels, windscreen, roll bar with a canvas top."""
    if along_x:
        k.fill(x, 1, z, x + 4, 1, z + 2, color)
        k.fill(x + 1, 2, z, x + 1, 2, z + 2, "glass_pane")
        k.set(x + 4, 2, z, "acacia_fence"); k.set(x + 4, 2, z + 2, "acacia_fence")
        k.fill(x + 3, 3, z, x + 4, 3, z + 2, "brown_wool")
        k.set(x + 3, 2, z, "acacia_fence"); k.set(x + 3, 2, z + 2, "acacia_fence")
        k.set(x, 2, z + 1, "black_concrete")
    else:
        k.fill(x, 1, z, x + 2, 1, z + 4, color)
        k.fill(x, 2, z + 1, x + 2, 2, z + 1, "glass_pane")
        k.set(x, 2, z + 4, "acacia_fence"); k.set(x + 2, 2, z + 4, "acacia_fence")
        k.set(x, 2, z + 3, "acacia_fence"); k.set(x + 2, 2, z + 3, "acacia_fence")
        k.fill(x, 3, z + 3, x + 2, 3, z + 4, "brown_wool")
        k.set(x + 1, 2, z, "black_concrete")


def _termites(k, x, z):
    c = k.r.choice(["brown_terracotta", "red_terracotta", "terracotta"])
    k.fill(x, 1, z, x + 1, 2, z + 1, c)
    k.fill(x, 3, z, x, 3 + k.r.randint(1, 3), z, c)
    k.set(x + 1, 3, z + 1, c)


def _kopje(k, cx, cz, rad, h, tunnel_dx):
    """Granite hill (stepped) with boulders on it and a winding cave tunnel through it (N-S)."""
    r = k.r
    k.mound(cx, cz, rad, h, "granite", "granite", steep=1.4)
    for _ in range(9):
        ang, d = r.uniform(0, 2 * math.pi), r.uniform(0, rad * 0.75)
        bx, bz = cx + math.cos(ang) * d, cz + math.sin(ang) * d
        top = int(round(h * (1 - (d / rad) ** 1.4)))
        rr = r.uniform(1.5, 3.0)
        _ellipsoid(k, bx, top + rr * 0.4, bz, rr, rr * 0.9, rr * r.uniform(0.8, 1.2), r.choice(["granite", "polished_granite", "stone", "granite"]))
    for z in range(int(cz - rad - 2), int(cz + rad + 3)):
        x = int(round(cx + tunnel_dx * math.sin((z - cz) / 4.5)))
        k.air(x - 1, 1, z, x + 1, 3, z)
        k.paint(x - 1, z, x + 1, z, "coarse_dirt")
    k.air(cx - 4, 1, cz - 2, cx + 4, 3, cz + 2)                             # cave chamber
    k.paint(cx - 4, cz - 2, cx + 4, cz + 2, "coarse_dirt")
    k.fill(cx - 4, 4, cz - 2, cx + 4, 4, cz + 2, "granite")
    k.reserve(int(cx - rad), int(cz - rad), int(cx + rad), int(cz + rad))


def _rondavel(k, x, z, rad=3, wall="white_terracotta", door="s"):
    """Round hut with a conical thatch roof (door gap, small windows)."""
    _tube(k, x, z, rad, 1, 3, wall)
    dx, dz = {"s": (0, 1), "n": (0, -1), "e": (1, 0), "w": (-1, 0)}[door]
    k.air(x + dx * rad, 1, z + dz * rad, x + dx * rad, 2, z + dz * rad)
    k.air(x - dx * rad, 2, z - dz * rad, x - dx * rad, 2, z - dz * rad)
    for i, rr in enumerate((rad + 1, rad, rad - 1, rad - 2)):
        if rr >= 1:
            k.disc(x, z, rr, 4 + i, "hay_block")
    if rad >= 3:
        k.set(x, 8, z, "hay_block")
    k.reserve(x - rad - 1, z - rad - 1, x + rad + 1, z + rad + 1)


@design("safari")
def safari(k):
    """Savanna safari camp: a watering hole with reeds and rocks in the middle, two granite kopjes with caves (west and
    east), the camp lodge on stilts with a wrap-around deck (defenders' side), a ring of canvas tents round a fire pit
    (A), the vehicle depot with jeeps (B), and a ranger outpost with a lookout tower and a thorn boma for the
    attackers; dirt tracks, acacia trees, termite mounds, hides at the water."""
    n, r = k.n, k.r
    k.ground("grass_block", ["coarse_dirt", "coarse_dirt", "rooted_dirt", "dirt"], patches=90, rmin=2, rmax=6)
    # boundary: bush line of acacia fence with posts and scrub
    k.border(1, "acacia_fence")
    for i in range(0, n, 8):
        for x, z in ((i, 0), (i, n - 1), (0, i), (n - 1, i)):
            k.fill(x, 1, z, x, 2, z, "acacia_log")
    # tracks
    trk = [(64, 126), (62, 108), (46, 92), (42, 74), (44, 52), (52, 38), (64, 34)]
    k.curve(trk, 3, 0, "coarse_dirt")
    k.curve([(x if True else x, z) for x, z in [(64, 108), (82, 92), (86, 74), (84, 52), (76, 38), (64, 34)]], 3, 0, "coarse_dirt")
    k.curve([(20, 36), (40, 40), (64, 34), (88, 40), (108, 36)], 3, 0, "dirt_path")
    # watering hole
    blobs = ((60, 63, 9), (70, 66, 7), (64, 71, 6), (55, 68, 5))
    def wet(x, z, m=0.0):
        return any((x - bx) ** 2 + (z - bz) ** 2 <= (br + m) ** 2 for bx, bz, br in blobs)
    for x in range(40, 90):
        for z in range(44, 86):
            if wet(x, z):
                k.set(x, 0, z, "water")
            elif wet(x, z, 1.6):
                k.set(x, 0, z, "mud")
            elif wet(x, z, 3.0) and r.random() < 0.6:
                k.set(x, 0, z, "coarse_dirt")
    for x in range(40, 90):
        for z in range(44, 86):
            if k.name(x, 0, z) == "mud" and r.random() < 0.16:
                if any(k.name(x + dx, 0, z + dz) == "water" for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    k.fill(x, 1, z, x, r.randint(1, 2), z, "sugar_cane")
            elif k.name(x, 0, z) == "water" and r.random() < 0.03:
                k.set(x, 1, z, "lily_pad")
    for x, z, rr in ((51, 56, 2.2), (75, 58, 2.6), (72, 76, 2.0), (52, 76, 2.4)):
        _ellipsoid(k, x, 0.5, z, rr, rr * 1.1, rr * 0.9, r.choice(["granite", "stone"]))
    _driftw = k.b("acacia_log", axis="x")
    k.fill(58, 1, 58, 63, 1, 58, _driftw)                                   # fallen tree in the shallows
    k.reserve(44, 50, 84, 82)
    # hides on the north and south banks (slit windows facing the water)
    for hx, hz, dr in ((60, 44, "s"), (64, 84, "n")):
        k.box(hx, 1, hz, hx + 6, 3, hz + 3, "stripped_acacia_log", roof="hay_block")
        z_slit = hz + 3 if dr == "s" else hz
        k.air(hx + 1, 2, z_slit, hx + 5, 2, z_slit)
        k.door(hx, hz, hx + 6, hz + 3, "e", w=1); k.door(hx, hz, hx + 6, hz + 3, "w", w=1)
        k.reserve(hx, hz, hx + 6, hz + 3, 1)
    # kopjes (west, east)
    _kopje(k, 23, 64, 13, 9, 3)
    _kopje(k, 105, 64, 13, 9, -3)
    # ---- lodge on stilts with a wrap-around deck (north centre)
    dx1, dz1, dx2, dz2 = 48, 15, 80, 30
    for x in range(dx1, dx2 + 1, 4):
        for z in (dz1, dz1 + 5, dz1 + 10, dz2):
            k.fill(x, 1, z, x, 4, z, "acacia_log")
    k.fill(dx1, 5, dz1, dx2, 5, dz2, "acacia_planks")
    _rail_box(k, dx1, dz1, dx2, dz2, 6, "acacia_fence", skip=((dx1, 26, dx1, 27), (dx2, 26, dx2, 27)))
    k.stairs_run(dx1 - 1, 1, 30, "n", 5, "acacia_stairs", fill="acacia_planks")
    k.stairs_run(dx1 - 2, 1, 30, "n", 5, "acacia_stairs", fill="acacia_planks")
    k.stairs_run(dx2 + 1, 1, 30, "n", 5, "acacia_stairs", fill="acacia_planks")
    k.stairs_run(dx2 + 2, 1, 30, "n", 5, "acacia_stairs", fill="acacia_planks")
    k.air(dx1, 6, 26, dx1, 6, 27); k.air(dx2, 6, 26, dx2, 6, 27)
    lx1, lz1, lx2, lz2 = 54, 18, 74, 27
    k.box(lx1, 6, lz1, lx2, 10, lz2, "acacia_planks")
    for x, z in ((lx1, lz1), (lx2, lz1), (lx1, lz2), (lx2, lz2)):
        k.fill(x, 6, z, x, 10, z, "stripped_acacia_log")
    k.door(lx1, lz1, lx2, lz2, "s", y=6, w=3); k.door(lx1, lz1, lx2, lz2, "e", y=6); k.door(lx1, lz1, lx2, lz2, "w", y=6)
    k.windows(lx1, lz1, lx2, lz2, 7, 2, 3, None)
    k.fill(lx1 + 1, 6, lz1 + 4, lx2 - 1, 6, lz1 + 4, "acacia_planks"); k.air(62, 6, lz1 + 4, 65, 6, lz1 + 4)
    _hipped(k, lx1 - 1, lz1 - 1, lx2 + 1, lz2 + 1, 11, "hay_block")
    k.reserve(dx1 - 3, dz1, dx2 + 3, dz2 + 1)
    # ---- A: tent camp round a fire pit (north-west)
    for tx, tz in ((13, 20), (33, 20), (12, 45), (33, 45)):
        k.tent(tx, tz, 7, 5, r.choice(["white_wool", "light_gray_wool", "white_wool"]), "acacia_fence")
        k.fill(tx, 0, tz, tx + 6, 0, tz + 4, "coarse_dirt")
        k.reserve(tx, tz, tx + 6, tz + 4, 1)
    for x, z in ((15, 31), (19, 31), (15, 37), (19, 37)):                     # mess canopy
        k.fill(x, 1, z, x, 3, z, "acacia_fence")
    k.fill(14, 4, 30, 20, 4, 38, "orange_wool")
    k.fill(16, 1, 33, 18, 1, 35, "acacia_planks")
    k.reserve(14, 30, 20, 38, 1)
    k.fill(37, 1, 32, 38, 2, 33, "barrel"); k.fill(40, 1, 36, 41, 1, 38, "hay_block")
    # ---- B: vehicle depot (north-east): open shed on posts, jeeps, fuel drums, water tank on a stand
    sx1, sz1, sx2, sz2 = 100, 18, 117, 28
    for x in range(sx1, sx2 + 1, 4):
        for z in (sz1, sz2):
            k.fill(x, 1, z, x, 4, z, "stripped_acacia_log")
    k.fill(sx1 - 1, 5, sz1 - 1, sx2 + 1, 5, sz2 + 1, "dark_oak_planks")
    k.fill(sx1, 1, sz1, sx2, 3, sz1, "acacia_planks"); k.air(104, 1, sz1, 106, 3, sz1)
    _jeep(k, 102, 21, True); _jeep(k, 110, 23, True, "brown_terracotta")
    k.reserve(sx1 - 1, sz1 - 1, sx2 + 1, sz2 + 1, 1)
    for x in (88, 89):
        for z in (19, 20):
            k.fill(x, 1, z, x, 4, z, "acacia_log")
    k.fill(87, 5, 18, 90, 7, 21, "dark_oak_planks"); k.fill(88, 8, 19, 89, 8, 20, "dark_oak_planks")
    k.reserve(87, 18, 90, 21, 1)
    k.fill(112, 1, 34, 113, 2, 35, "barrel"); k.fill(92, 1, 44, 92, 2, 46, "barrel")
    _jeep(k, 96, 32, False, "yellow_terracotta")
    # ---- attackers: ranger outpost (lookout tower, ranger hut, thorn boma, jeeps)
    tx, tz = 38, 100
    for ddx in (0, 3):
        for ddz in (0, 3):
            k.fill(tx + ddx, 1, tz + ddz, tx + ddx, 9, tz + ddz, "acacia_log")
    k.fill(tx - 1, 10, tz - 1, tx + 4, 10, tz + 4, "acacia_planks")
    _rail_box(k, tx - 1, tz - 1, tx + 4, tz + 4, 11, "acacia_fence", skip=((tx + 1, tz - 1, tx + 1, tz - 1),))
    for ddx in (0, 3):
        for ddz in (0, 3):
            k.fill(tx + ddx, 11, tz + ddz, tx + ddx, 12, tz + ddz, "acacia_fence")
    _hipped(k, tx - 1, tz - 1, tx + 4, tz + 4, 13, "hay_block")
    k.fill(tx + 1, 1, tz - 1, tx + 1, 9, tz - 1, "acacia_planks")
    k.ladder(tx + 1, tz - 2, 1, 10, "n")
    k.reserve(tx - 1, tz - 3, tx + 4, tz + 4)
    k.box(22, 1, 104, 31, 4, 111, "stripped_acacia_log")                      # ranger hut
    k.door(22, 104, 31, 111, "n", w=2); k.door(22, 104, 31, 111, "e", w=1)
    k.windows(22, 104, 31, 111, 2, 1, 3, "glass_pane")
    _hipped(k, 21, 103, 32, 112, 5, "hay_block")
    k.reserve(21, 103, 32, 112, 1)
    k.ring(88, 100, 7.5, 8.4, 1, 1, "oak_fence", gaps=4, gap_w=3)            # thorn boma
    k.disc(88, 100, 2.5, 1, "stripped_acacia_log", 3); k.disc(88, 100, 2.5, 4, "hay_block")
    k.air(88, 1, 97, 88, 2, 97)
    k.reserve(79, 91, 97, 109)
    _jeep(k, 54, 106, True, "green_terracotta"); _jeep(k, 70, 110, True, "white_terracotta")
    # rondavels (round huts with thatch cones)
    for x, z, w in ((16, 86, "white_terracotta"), (29, 92, "terracotta"), (99, 84, "white_terracotta"),
                    (113, 96, "terracotta"), (88, 44, "white_terracotta"), (40, 26, "terracotta")):
        if k.empty(x - 4, z - 4, x + 4, z + 4):
            _rondavel(k, x, z, 3, w, "n" if z > 64 else "s")
    # acacias, termite mounds, boulders, fallen logs (bomb sites kept open)
    for sx, sz in ((26, 33), (104, 40)):
        k.reserve(sx - 5, sz - 5, sx + 5, sz + 5)
    def acacia(x, z):
        k.tree(x, z, "acacia")
    k.scatter(24, acacia, 12, 12, 116, 114, 1, 1, 4)
    k.scatter(16, lambda x, z: _termites(k, x, z), 10, 12, 117, 115, 2, 2, 2)
    def boulder(x, z):
        _ellipsoid(k, x, 0.5, z, r.uniform(1.4, 2.6), r.uniform(1.5, 2.8), r.uniform(1.2, 2.4), r.choice(["granite", "stone", "granite"]))
    k.scatter(10, boulder, 10, 14, 117, 112, 3, 3, 2)
    def log(x, z):
        k.fill(x, 1, z, x + 4, 1, z, k.b("stripped_acacia_log", axis="x"))
    k.scatter(6, log, 10, 14, 112, 112, 5, 1, 2)
    def bush(x, z):
        leaf = r.choice(["acacia_leaves", "oak_leaves", "azalea_leaves", "acacia_leaves"])
        k.fill(x, 1, z, x + 1, 1, z + 1, leaf)
        for ddx, ddz in ((0, 0), (1, 0), (0, 1), (1, 1)):
            if r.random() < 0.5:
                k.set(x + ddx, 2, z + ddz, leaf)
        if r.random() < 0.5:
            k.set(x + r.choice((-1, 2)), 1, z + r.randint(0, 1), leaf)
    k.scatter(34, bush, 10, 14, 116, 112, 2, 2, 2)
    k.scatter(8, boulder, 10, 14, 117, 112, 3, 3, 2)
    k.cover_field(4, 16, 3, 112, 11, "hay_block", "acacia_planks", pad=4)
    k.cover_field(4, 16, 116, 112, 124, "hay_block", "acacia_planks", pad=4)
    _tufts(k, 2, 2, n - 3, n - 3, 0.1, ("short_grass", "short_grass", "short_dry_grass", "tall_dry_grass"),
           skip=lambda x, z: (x - 26) ** 2 + (z - 33) ** 2 < 49 or (x - 104) ** 2 + (z - 40) ** 2 < 49)
    return {"site": {"a": (26, 33), "b": (104, 40)}, "accent": "orange_terracotta"}


# ====================================================================== 7. cathedral square
_GLASS = ["red_stained_glass_pane", "blue_stained_glass_pane", "yellow_stained_glass_pane", "purple_stained_glass_pane",
          "light_blue_stained_glass_pane", "orange_stained_glass_pane", "magenta_stained_glass_pane"]


def _lancet(k, x1, z1, x2, z2, y1, y2):
    """Tall stained-glass window in a wall (x1 == x2: in an x wall, else in a z wall); colours in bands."""
    r = k.r
    cols = r.sample(_GLASS, 3)
    for y in range(y1, y2 + 1):
        k.fill(x1, y, z1, x2, y, z2, cols[(y - y1) // 3 % 3])
    # pointed head: one pane above the middle
    if x1 == x2:
        k.set(x1, y2 + 1, (z1 + z2 + 1) // 2, cols[0]) if z2 - z1 >= 2 else None
    else:
        k.set((x1 + x2 + 1) // 2, y2 + 1, z1, cols[0]) if x2 - x1 >= 2 else None


def _rose(k, cx, cy, z, rad):
    """Rose window in a wall along x (at z): yellow centre, red / blue petals, stone tracery ring."""
    for x in range(int(cx - rad - 1), int(cx + rad + 2)):
        for y in range(int(cy - rad - 1), int(cy + rad + 2)):
            d = math.hypot(x - cx, y - cy)
            if d > rad + 0.3:
                continue
            if d > rad - 0.7:
                k.set(x, y, z, "chiseled_stone_bricks")
            elif d < 1.3:
                k.set(x, y, z, "yellow_stained_glass_pane")
            else:
                ang = math.atan2(y - cy, x - cx)
                petal = int(((ang + math.pi) / (2 * math.pi)) * 8) % 2
                k.set(x, y, z, "red_stained_glass_pane" if petal else "blue_stained_glass_pane")
                if abs(d - rad * 0.55) < 0.5:
                    k.set(x, y, z, "purple_stained_glass_pane")


def _stall(k, x, z, color):
    """Market stall 4 x 3: posts, striped awning, counter."""
    for dx in (0, 3):
        for dz in (0, 2):
            k.fill(x + dx, 1, z + dz, x + dx, 2, z + dz, "spruce_fence")
    for dx in range(4):
        k.fill(x + dx, 3, z, x + dx, 3, z + 2, color if dx % 2 == 0 else "white_wool")
    k.fill(x + 1, 1, z, x + 2, 1, z, "barrel"); k.set(x + 1, 1, z + 2, "spruce_planks")


@design("cathedral")
def cathedral(k):
    """Gothic cathedral square: a cross-shaped cathedral fills the middle (nave E-W with pillared aisles, transept N-S,
    walls to y 18, deepslate roofs to y 28, stepped buttresses, stained-glass lancets, rose windows over the north and
    south transept portals, choir stalls and altar in the round apse) entered by the west tower portal and the two
    transept portals; the west tower rises to a belfry (ladder) and a spire. Round it: the paved square with a fountain
    and market stalls (attackers' side), the bishop's garden (A) and the walled cemetery with a crypt (B), and rows of
    town houses along the side edges."""
    n, r = k.n, k.r
    k.ground("polished_andesite")
    for x in range(0, n, 6):
        k.paint(x, 0, x, n - 1, "stone_bricks")
    for z in range(0, n, 6):
        k.paint(0, z, n - 1, z, "stone_bricks")
    k.noise_paint(1, 1, n - 2, n - 2, ["andesite", "cracked_stone_bricks"], 0.04)
    k.paint(0, 0, n - 1, 1, "cobblestone"); k.paint(0, n - 2, n - 1, n - 1, "cobblestone")
    # ---- town houses along the west and east edges (walk-in ground floors)
    walls = ["white_terracotta", "light_gray_terracotta", "yellow_terracotta", "pink_terracotta", "white_terracotta", "brown_terracotta"]
    for side in (0, 1):
        z = 13
        while z < 112:
            ln = r.randint(7, 10)
            z2 = min(z + ln, 113)
            x1, x2 = (1, 8) if side == 0 else (n - 9, n - 2)
            h = r.choice((7, 8, 9, 10))
            col = r.choice(walls)
            k.box(x1, 1, z, x2, h, z2, col)
            k.fill(x1, 1, z, x2, 1, z2, "stone_bricks"); k.air(x1 + 1, 1, z + 1, x2 - 1, 1, z2 - 1)
            k.fill(x1 + 1, 5, z + 1, x2 - 1, 5, z2 - 1, "spruce_planks")
            k.fill(x1, 5, z, x2, 5, z2, "dark_oak_planks"); k.fill(x1 + 1, 5, z + 1, x2 - 1, 5, z2 - 1, "spruce_planks")
            front = x2 if side == 0 else x1
            for zz in range(z + 2, z2 - 1, 3):
                k.fill(front, 2, zz, front, 3, zz, "glass_pane"); k.fill(front, 7, zz, front, 8, zz, "glass_pane") if h >= 9 else None
            k.door(x1, z, x2, z2, "e" if side == 0 else "w", w=2)
            _roof_z(k, x1, z, x2, z2, h + 1, "deepslate_tile_stairs" if r.random() < 0.5 else "brick_stairs", col)
            k.reserve(x1, z, x2, z2, 1)
            z = z2 + 1 + (r.randint(2, 3) if r.random() < 0.3 else 0)
    k.fill(0, 1, 0, n - 1, 3, 0, "stone_bricks"); k.fill(0, 1, n - 1, n - 1, 3, n - 1, "stone_bricks")
    k.fill(0, 1, 0, 0, 3, n - 1, "stone_bricks"); k.fill(n - 1, 1, 0, n - 1, 3, n - 1, "stone_bricks")
    # ---- cathedral body: nave (x 32..95, z 55..73) + transept (x 66..80, z 37..91) + apse + west tower
    W, T, WH = "stone_bricks", "polished_andesite", 15
    RS = "waxed_oxidized_cut_copper_stairs"                                  # green copper roofs
    nx1, nz1, nx2, nz2 = 32, 55, 95, 73
    tx1, tz1, tx2, tz2 = 66, 37, 80, 91
    k.fill(nx1, 1, nz1, nx2, WH, nz2, W)
    k.fill(tx1, 1, tz1, tx2, WH, tz2, W)
    k.air(nx1 + 1, 1, nz1 + 1, nx2 - 1, WH - 1, nz2 - 1)
    k.air(tx1 + 1, 1, tz1 + 1, tx2 - 1, WH - 1, tz2 - 1)
    k.fill(nx1, 1, nz1, nx2, 1, nz2, "andesite"); k.fill(tx1, 1, tz1, tx2, 1, tz2, "andesite")
    k.air(nx1 + 1, 1, nz1 + 1, nx2 - 1, 1, nz2 - 1); k.air(tx1 + 1, 1, tz1 + 1, tx2 - 1, 1, tz2 - 1)
    for x in range(nx1 + 1, nx2):                                              # checkered marble floor
        for z in range(nz1 + 1, nz2):
            k.set(x, 0, z, "polished_diorite" if (x // 2 + z // 2) % 2 else "polished_deepslate")
    for x in range(tx1 + 1, tx2):
        for z in range(tz1 + 1, tz2):
            k.set(x, 0, z, "polished_diorite" if (x // 2 + z // 2) % 2 else "polished_deepslate")
    # pillars and pointed arcades (nave), then the vault ceiling
    pil = [36, 42, 48, 54, 60, 84, 90]
    for px in pil:
        for pz in (59, 68):
            k.fill(px, 1, pz, px + 1, WH - 1, pz + 1, T)
            k.fill(px, 9, pz, px + 1, 9, pz + 1, "chiseled_stone_bricks")
    for a, b in zip(pil, pil[1:]):
        if b - a != 6:
            continue
        for pz in (59, 68):
            k.fill(a + 2, 11, pz, b - 1, WH - 1, pz + 1, W)
            k.fill(a + 2, 10, pz, a + 2, 10, pz + 1, W); k.fill(b - 1, 10, pz, b - 1, 10, pz + 1, W)
    k.fill(nx1 + 1, WH, nz1 + 1, nx2 - 1, WH, nz2 - 1, W)
    k.fill(tx1 + 1, WH, tz1 + 1, tx2 - 1, WH, tz2 - 1, W)
    # roofs
    k.roof_pitched(nx1, nz1, nx2, nz2, WH + 1, RS, W)
    _roof_z(k, tx1, tz1, tx2, tz2, WH + 1, RS, W)
    # stepped buttresses with pinnacles + lancet windows on the nave walls; transept windows
    bx = [34, 40, 46, 52, 58, 82, 88]
    for x in bx:
        for zw, dz in ((nz1, -1), (nz2, 1)):
            for i, top in enumerate((13, 10, 7)):
                k.fill(x, 1, zw + dz * (i + 1), x + 1, top, zw + dz * (i + 1), W)
            k.fill(x, 14, zw + dz, x + 1, 15, zw + dz, "stone_brick_wall")
        for zw in (nz1, nz2):
            _lancet(k, x + 3, zw, x + 4, zw, 3, 11)
    for z in (40, 46, 82, 88):
        for xw, dx in ((tx1, -1), (tx2, 1)):
            for i, top in enumerate((13, 9)):
                k.fill(xw + dx * (i + 1), 1, z, xw + dx * (i + 1), top, z + 1, W)
        if z in (40, 82):
            for xw in (tx1, tx2):
                _lancet(k, xw, z + 3, xw, z + 4, 3, 11)
    k.reserve(nx1 - 4, nz1 - 4, nx2 + 1, nz2 + 4); k.reserve(tx1 - 3, tz1, tx2 + 3, tz2)
    # transept facades: pointed portals + rose windows, pinnacles on the gable corners
    for zf in (tz1, tz2):
        k.air(71, 1, zf, 75, 5, zf); k.air(72, 6, zf, 74, 6, zf); k.set(73, 7, zf, 0)
        k.fill(70, 1, zf, 70, 7, zf, "chiseled_stone_bricks"); k.fill(76, 1, zf, 76, 7, zf, "chiseled_stone_bricks")
        _rose(k, 73, 11, zf, 3.7)
        for x in (66, 80):
            k.fill(x, WH + 1, zf, x, WH + 4, zf, "stone_brick_wall")
    # small side doors in the aisles (north + south)
    k.air(45, 1, nz1, 45, 3, nz1); k.air(45, 1, nz2, 45, 3, nz2)
    k.air(87, 1, nz1, 87, 3, nz1); k.air(87, 1, nz2, 87, 3, nz2)
    # apse (round east end) with tall windows, choir stalls, altar
    acx, acz = 95, 64
    for x in range(95, 106):
        for z in range(54, 75):
            d = math.hypot(x - acx, z - acz)
            if d <= 9.5:
                if d > 8.5:
                    k.fill(x, 1, z, x, WH, z, W)
                else:
                    k.air(x, 1, z, x, WH - 1, z)
                    k.set(x, 0, z, "polished_diorite" if (x // 2 + z // 2) % 2 else "polished_deepslate")
                    k.set(x, WH, z, W)
                for i in range(6):
                    if d <= 9.5 - i * 1.6:
                        k.set(x, WH + 1 + i, z, "waxed_oxidized_cut_copper")
    for ang in (-60, -25, 25, 60):
        x = int(round(acx + 9 * math.cos(math.radians(ang)))); z = int(round(acz + 9 * math.sin(math.radians(ang))))
        k.fill(x, 3, z, x, 11, z, r.choice(_GLASS))
    k.air(nx2, 1, 57, nx2, WH - 1, 71)
    k.fill(97, 1, 62, 99, 1, 66, "smooth_quartz")
    k.fill(98, 2, 63, 98, 2, 65, "smooth_quartz"); k.set(98, 3, 64, "gold_block")
    k.set(97, 2, 62, "candle"); k.set(97, 2, 66, "candle")
    for x in range(84, 94, 2):
        if x in (84, 85, 90, 91):
            continue
        k.set(x, 1, 57, k.b("spruce_stairs", facing="north")); k.set(x, 1, 71, k.b("spruce_stairs", facing="south"))
    for x in range(38, 62, 2):                                                 # pews in the nave (facing east)
        if any(p <= x <= p + 1 for p in pil):
            continue
        k.fill(x, 1, 62, x, 1, 63, k.b("spruce_stairs", facing="west")); k.fill(x, 1, 65, x, 1, 66, k.b("spruce_stairs", facing="west"))
    k.reserve(95, 54, 106, 75)
    # west tower over the main portal: floors, ladder to the belfry, parapet, slate spire
    wx1, wz1, wx2, wz2 = 22, 59, 32, 69
    k.fill(wx1, 1, wz1, wx2, 23, wz2, W)
    k.air(wx1 + 1, 1, wz1 + 1, wx2 - 1, 21, wz2 - 1)
    k.air(wx1, 1, 62, wx2, 6, 66); k.air(wx1, 7, 63, wx1, 7, 65); k.air(wx1, 8, 64, wx1, 8, 64)
    k.air(wx2, 7, 63, wx2, 7, 65)
    k.fill(wx1, 1, 61, wx1, 9, 61, "chiseled_stone_bricks"); k.fill(wx1, 1, 67, wx1, 9, 67, "chiseled_stone_bricks")
    for (px, pz) in ((wx1 - 1, wz1), (wx1 - 1, wz2), (wx2 + 1, wz1 - 1), (wx2 + 1, wz2 + 1), (wx1, wz1 - 1), (wx1, wz2 + 1)):
        k.fill(px, 1, pz, px, 18, pz, W)
    k.paint(wx1 + 1, 62, wx2 - 1, 66, "polished_deepslate")
    for y in (9, 17):
        k.fill(wx1 + 1, y, wz1 + 1, wx2 - 1, y, wz2 - 1, "spruce_planks")
    k.ladder(wx1 + 1, wz1 + 1, 1, 17, "s")
    for y in range(18, 21):                                                    # belfry openings
        k.air(wx1, y, 62, wx1, y, 66); k.air(wx2, y, 62, wx2, y, 66)
        k.air(25, y, wz1, 29, y, wz1); k.air(25, y, wz2, 29, y, wz2)
    for y in (12, 13, 14):
        k.fill(wx1, y, 63, wx1, y, 65, "light_blue_stained_glass_pane"); k.fill(27, y, wz1, 27, y, wz1, "glass_pane")
        k.fill(27, y, wz2, 27, y, wz2, "glass_pane")
    k.fill(wx1, 18, 62, wx1, 18, 66, "stone_brick_wall"); k.fill(wx2, 18, 62, wx2, 18, 66, "stone_brick_wall")
    k.fill(25, 18, wz1, 29, 18, wz1, "stone_brick_wall"); k.fill(25, 18, wz2, 29, 18, wz2, "stone_brick_wall")
    k.fill(wx1 + 1, 22, wz1 + 1, wx2 - 1, 22, wz2 - 1, W)
    k.set(27, 21, 64, k.b("bell", attachment="ceiling", facing="east", powered="false"))
    _rail_box(k, wx1, wz1, wx2, wz2, 24, "stone_brick_wall")
    for px, pz in ((wx1, wz1), (wx2, wz1), (wx1, wz2), (wx2, wz2)):
        k.fill(px, 24, pz, px, 26, pz, "stone_brick_wall")
    for i, y in enumerate(range(24, 31)):
        a = 2 + min(i, 3)
        k.fill(wx1 + a, y, wz1 + a, wx2 - a, y, wz2 - a, "deepslate_tiles")
    k.reserve(wx1 - 2, wz1 - 2, wx2 + 1, wz2 + 2)
    # ---- the square: A bishop's garden (north-west), B cemetery (north-east), fountain + market (south)
    # A: lawns, lime trees, benches, a statue on a plinth, the bishop's house
    for gx1, gz1, gx2, gz2 in ((14, 18, 22, 26), (36, 18, 46, 26), (14, 44, 22, 50), (36, 44, 46, 50)):
        k.paint(gx1, gz1, gx2, gz2, "grass_block")
        k.tree((gx1 + gx2) // 2, (gz1 + gz2) // 2, "oak", 6)
        k.flowers(gx1, gz1, gx2, gz2, 0.25)
        k.reserve(gx1, gz1, gx2, gz2)
    k.fill(42, 1, 35, 44, 1, 37, "chiseled_stone_bricks"); k.fill(43, 2, 36, 43, 4, 36, "polished_andesite")
    k.set(43, 5, 36, "chiseled_stone_bricks")
    k.reserve(41, 34, 45, 38)
    for x, z in ((18, 30), (18, 40)):
        k.bench(x, z, True, "spruce_stairs")
    # B: walled cemetery with gravestones, crosses and a crypt
    cx1, cz1, cx2, cz2 = 86, 16, 114, 50
    k.paint(cx1, cz1, cx2, cz2, "grass_block")
    k.noise_paint(cx1, cz1, cx2, cz2, ["podzol", "coarse_dirt"], 0.15)
    k.paint(98, cz1, 101, cz2, "gravel"); k.paint(cx1, 32, cx2, 35, "gravel")
    k.fill(cx1, 1, cz1, cx2, 1, cz1, "mossy_stone_brick_wall"); k.fill(cx1, 1, cz2, cx2, 1, cz2, "mossy_stone_brick_wall")
    k.fill(cx1, 1, cz1, cx1, 1, cz2, "mossy_stone_brick_wall"); k.fill(cx2, 1, cz1, cx2, 1, cz2, "mossy_stone_brick_wall")
    k.fill(cx1, 2, cz1, cx2, 2, cz1, "iron_bars"); k.fill(cx1, 2, cz2, cx2, 2, cz2, "iron_bars")
    k.fill(cx1, 2, cz1, cx1, 2, cz2, "iron_bars"); k.fill(cx2, 2, cz1, cx2, 2, cz2, "iron_bars")
    for gx, gz in ((98, cz1), (98, cz2), (cx1, 32), (cx2, 32)):
        if gz in (cz1, cz2):
            k.air(gx, 1, gz, gx + 3, 3, gz)
        else:
            k.air(gx, 1, gz, gx, 3, gz + 3)
    for z in range(19, 49, 3):
        if 30 <= z <= 37:
            continue
        for x in range(88, 113, 3):
            if 95 <= x <= 104:
                continue
            kind = r.random()
            if kind < 0.5:
                k.set(x, 1, z, "stone_brick_wall"); k.set(x, 2, z, "chiseled_stone_bricks") if r.random() < 0.3 else None
            elif kind < 0.8:
                k.fill(x, 1, z, x, 2, z, "stone_brick_wall")
            else:
                k.fill(x, 1, z, x + 1, 1, z, "mossy_stone_bricks")
    k.box(105, 1, 40, 112, 5, 47, "mossy_stone_bricks", roof="stone_bricks")   # crypt
    k.door(105, 40, 112, 47, "w", w=2)
    k.fill(104, 1, 40, 104, 6, 40, "chiseled_stone_bricks"); k.fill(104, 1, 47, 104, 6, 47, "chiseled_stone_bricks")
    k.fill(108, 1, 43, 109, 1, 44, "polished_andesite")
    _hipped(k, 104, 39, 113, 48, 6, "deepslate_tiles")
    for x, z in ((90, 22), (110, 26), (90, 44)):
        k.tree(x, z, "dark_oak", 6)
    k.reserve(cx1, cz1, cx2, cz2)
    # fountain (south-west)
    fx, fz = 36, 96
    k.ring(fx, fz, 4.6, 5.6, 1, 1, "stone_bricks")
    k.disc(fx, fz, 4, 0, "water")
    k.fill(fx - 1, 1, fz - 1, fx + 1, 2, fz + 1, "chiseled_stone_bricks")
    k.fill(fx - 1, 3, fz - 1, fx + 1, 3, fz + 1, "stone_bricks"); k.set(fx, 3, fz, "water")
    k.reserve(fx - 6, fz - 6, fx + 6, fz + 6)
    # market stalls (south-east), a covered market hall (south-west)
    cols = ["red_wool", "blue_wool", "green_wool", "yellow_wool", "orange_wool", "cyan_wool"]
    for i, (sx, sz) in enumerate(((84, 94), (92, 94), (100, 94), (84, 104), (100, 104), (108, 99), (90, 99))):
        _stall(k, sx, sz, cols[i % len(cols)])
        k.reserve(sx, sz, sx + 3, sz + 2, 1)
    mx1, mz1, mx2, mz2 = 14, 100, 28, 110
    for x in range(mx1, mx2 + 1, 4):
        for z in (mz1, mz2):
            k.fill(x, 1, z, x, 4, z, T)
    k.fill(mx1, 5, mz1, mx2, 5, mz2, "stone_bricks")
    k.roof_pitched(mx1, mz1, mx2, mz2, 6, "brick_stairs", "stone_bricks")
    k.fill(18, 1, 104, 24, 1, 106, "spruce_planks"); k.fill(19, 2, 105, 23, 2, 105, "barrel")
    k.reserve(mx1, mz1, mx2, mz2, 1)
    # octagonal baptistery in front of the north portal (blocks the view from the north strip into the church)
    bcx, bcz = 73, 23
    for x in range(bcx - 7, bcx + 8):
        for z in range(bcz - 7, bcz + 8):
            d = max(abs(x - bcx), abs(z - bcz), (abs(x - bcx) + abs(z - bcz)) * 0.72)
            if d <= 6.5:
                if d > 5.5:
                    k.fill(x, 1, z, x, 7, z, W)
                else:
                    k.set(x, 0, z, "polished_diorite")
                for i in range(5):
                    if d <= 6.5 - i * 1.4:
                        k.set(x, 8 + i, z, "waxed_oxidized_cut_copper")
    for dx, dz in ((0, -6), (0, 6), (-6, 0), (6, 0)):
        k.air(bcx + dx - (1 if dz else 0), 1, bcz + dz - (1 if dx else 0), bcx + dx + (1 if dz else 0), 3, bcz + dz + (1 if dx else 0))
    k.fill(bcx - 1, 1, bcz - 1, bcx + 1, 1, bcz + 1, "polished_andesite"); k.set(bcx, 1, bcz, "water")
    k.reserve(bcx - 7, bcz - 7, bcx + 7, bcz + 7)
    # market column (plague column) on the south square with stalls round it
    mcx, mcz = 73, 104
    k.fill(mcx - 2, 1, mcz - 2, mcx + 2, 1, mcz + 2, "polished_andesite")
    k.fill(mcx - 1, 2, mcz - 1, mcx + 1, 2, mcz + 1, "chiseled_stone_bricks")
    k.fill(mcx, 3, mcz, mcx, 11, mcz, "quartz_pillar"); k.set(mcx, 12, mcz, "gold_block")
    k.reserve(mcx - 3, mcz - 3, mcx + 3, mcz + 3)
    for i, (sx, sz) in enumerate(((58, 98), (58, 107), (52, 103))):
        _stall(k, sx, sz, cols[(i + 3) % len(cols)])
        k.reserve(sx, sz, sx + 3, sz + 2, 1)
    # hedges (low box hedges) and a kiosk on the north square
    for x1, z1, x2, z2 in ((50, 16, 58, 16), (54, 40, 60, 40), (12, 86, 20, 86), (108, 86, 116, 86)):
        k.fill(x1, 1, z1, x2, 1, z2, "azalea_leaves")
    k.box(50, 1, 30, 55, 3, 34, "white_terracotta", roof="waxed_oxidized_cut_copper")
    k.door(50, 30, 55, 34, "e", w=1); k.door(50, 30, 55, 34, "w", w=1)
    k.windows(50, 30, 55, 34, 2, 1, 2, "glass_pane")
    k.reserve(50, 30, 55, 34, 1)
    # well-placed cover on the square: planters, a well, carts, lamps
    def planter(x, z):
        k.fill(x, 1, z, x + 1, 1, z + 1, "stone_bricks")
        k.fill(x, 2, z, x + 1, 2, z + 1, "azalea_leaves")
    for x, z in ((50, 30), (58, 44), (88, 80), (54, 84), (62, 108), (76, 108), (50, 104), (112, 58), (14, 76), (112, 80),
                 (14, 58), (104, 86), (50, 50), (88, 28), (60, 26)):
        if k.empty(x - 1, z - 1, x + 2, z + 2) and k.free(x, z, x + 1, z + 1):
            planter(x, z); k.reserve(x, z, x + 1, z + 1)
    for x, z in ((20, 60), (108, 64)):
        _wagon(k, x, z, True, covered=False)
    def lamp(x, z):
        k.fill(x, 1, z, x, 3, z, "polished_blackstone_wall"); k.set(x, 4, z, "lantern")
    k.scatter(16, lamp, 12, 13, 116, 114, 1, 1, 3)
    k.cover_field(6, 12, 76, 116, 114, "barrel", "stone_bricks", pad=3)
    for x in range(18, 112, 16):                                               # benches in the spawn strips
        k.bench(x, 8, True, "spruce_stairs"); k.bench(x + 6, 119, True, "spruce_stairs")
    return {"site": {"a": (28, 35), "b": (100, 34)}, "accent": "red_terracotta"}

