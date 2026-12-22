"""Medium team maps (128 x 128), 2026-12-16 map redesign: one compose function per map (rules: mapkit.py docstring).

Coordinates: x 0..127 east, z 0..127 south, y 0 = floor. Defenders (blue) spawn in the top strip (z 3..12), attackers
(red) in the bottom strip (z 115..124); bomb sites A (west) and B (east) lie on the defenders' half.

Maps: dune (desert citadel), reactor (two cooling towers + turbine hall), canal (canal city + campanile), dam (hydro dam
wall with spillway tunnels), vault (bank with a round vault door), glasshouse (glass greenhouses + conservatory dome),
forge (blast furnaces + casting hall), skiresort (snow hill, chair lift, A-frame lodge).
"""
import math

import numpy as np

from mapreg import design


# ---------------------------------------------------------------------- helpers
def _id(k, blk):
    return blk if isinstance(blk, int) else k.b(blk)


def _rect_wall(k, x1, z1, x2, z2, y1, y2, blk, t=1):
    """Hollow rectangle wall t thick (outer edge x1..x2 · z1..z2)."""
    k.fill(x1, y1, z1, x2, y2, z1 + t - 1, blk)
    k.fill(x1, y1, z2 - t + 1, x2, y2, z2, blk)
    k.fill(x1, y1, z1, x1 + t - 1, y2, z2, blk)
    k.fill(x2 - t + 1, y1, z1, x2, y2, z2, blk)


def _crenels(k, x1, z1, x2, z2, y, blk, step=2):
    """Merlons on a rectangle outline at height y (every other block)."""
    for x in range(x1, x2 + 1, step):
        k.set(x, y, z1, blk); k.set(x, y, z2, blk)
    for z in range(z1, z2 + 1, step):
        k.set(x1, y, z, blk); k.set(x2, y, z, blk)


def _shell(k, cx, cz, r, y0, blk, thick=1.0, y_min=None, y_max=None, squash=1.0, frame=None, ribs=8):
    """Hemisphere shell (dome) centred at (cx, y0, cz), radius r, vertical radius r * squash.
    frame: block for meridian ribs + a ring every 4 blocks (glass domes)."""
    n = k.n
    x1, x2 = max(int(cx - r - 1), 0), min(int(cx + r + 1), n - 1)
    z1, z2 = max(int(cz - r - 1), 0), min(int(cz + r + 1), n - 1)
    ya = y0 if y_min is None else y_min
    yb = min(int(y0 + r * squash + 1), k.h - 2) if y_max is None else y_max
    X, Y, Z = np.meshgrid(np.arange(x1, x2 + 1), np.arange(ya, yb + 1), np.arange(z1, z2 + 1), indexing="ij")
    d = np.sqrt((X - cx) ** 2 + ((Y - y0) / squash) ** 2 + (Z - cz) ** 2)
    m = (d <= r) & (d > r - thick)
    sub = k.a[x1:x2 + 1, ya:yb + 1, z1:z2 + 1]
    sub[m] = _id(k, blk)
    if frame:
        ang = np.arctan2(Z - cz, X - cx)
        step = 2 * math.pi / ribs
        off = np.abs(((ang + step / 2) % step) - step / 2) * np.hypot(X - cx, Z - cz)
        fm = m & ((off < 0.6) | ((Y - y0) % 4 == 3))
        sub[fm] = _id(k, frame)
    return m


def _cyl(k, cx, cz, r, y1, y2, blk, hollow=False, thick=1.0, rfn=None):
    """Cylinder (or tube) from y1 to y2; rfn(y) -> radius for curved shapes (cooling towers)."""
    n = k.n
    rr = r if rfn is None else max(rfn(y) for y in range(y1, y2 + 1))
    x1, x2 = max(int(cx - rr - 1), 0), min(int(cx + rr + 1), n - 1)
    z1, z2 = max(int(cz - rr - 1), 0), min(int(cz + rr + 1), n - 1)
    X, Z = np.meshgrid(np.arange(x1, x2 + 1), np.arange(z1, z2 + 1), indexing="ij")
    D = np.hypot(X - cx, Z - cz)
    bid = _id(k, blk)
    for y in range(y1, y2 + 1):
        ry = r if rfn is None else rfn(y)
        m = D <= ry + 0.3
        if hollow:
            m &= D > ry + 0.3 - thick
        k.a[x1:x2 + 1, y, z1:z2 + 1][m] = bid


def _stripes(k, x1, z1, x2, z2, a="yellow_concrete", b="black_concrete", y=0):
    """Diagonal hazard stripes on a rectangle (floor by default)."""
    ia, ib = _id(k, a), _id(k, b)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            k.a[x, y, z] = ia if ((x + z) // 2) % 2 == 0 else ib


def _stair_up(k, x, z, d, steps, blk, fill, y=1, w=1):
    """stairs_run w wide (side by side, perpendicular to d)."""
    for i in range(w):
        if d in ("n", "s"):
            k.stairs_run(x + i, y, z, d, steps, blk, fill)
        else:
            k.stairs_run(x, y, z + i, d, steps, blk, fill)


def _palm(k, x, z, h=None):
    k.tree(x, z, "palm", h)




def _adobe(k, x1, z1, x2, z2, h=4, wall="mud_bricks", roof="packed_mud", trim="mud_brick_slab", doors=("s",)):
    """Small flat-roofed mud-brick hut (walk-in)."""
    k.box(x1, 1, z1, x2, h, z2, wall)
    k.fill(x1, h + 1, z1, x2, h + 1, z2, roof)
    k.fill(x1, h + 2, z1, x2, h + 2, z2, trim)
    k.air(x1 + 1, h + 2, z1 + 1, x2 - 1, h + 2, z2 - 1)
    k.windows(x1, z1, x2, z2, 2, 1, 3)
    for d in doors:
        k.door(x1, z1, x2, z2, d)
    # wooden beam ends (vigas)
    for x in range(x1 + 1, x2, 2):
        k.set(x, h, z1 - 1, k.b("stripped_spruce_log", axis="z")); k.set(x, h, z2 + 1, k.b("stripped_spruce_log", axis="z"))
    k.reserve(x1, z1, x2, z2, 1)


def _stall(k, x, z, w, cloth, along_x=True):
    """Market stall: a counter and a cloth awning on fence posts."""
    if along_x:
        k.fill(x, 1, z, x + w - 1, 1, z, "spruce_planks")
        for px in (x, x + w - 1):
            k.fill(px, 2, z, px, 2, z, "spruce_fence"); k.fill(px, 1, z + 2, px, 2, z + 2, "spruce_fence")
        k.fill(x, 3, z, x + w - 1, 3, z + 2, cloth)
    else:
        k.fill(x, 1, z, x, 1, z + w - 1, "spruce_planks")
        for pz in (z, z + w - 1):
            k.set(x, 2, pz, "spruce_fence"); k.fill(x + 2, 1, pz, x + 2, 2, pz, "spruce_fence")
        k.fill(x, 3, z, x + 2, 3, z + w - 1, cloth)


# ====================================================================== 1. dune
@design("dune")
def dune(k):
    """Desert citadel: a crenellated sandstone fortress across the defenders' half with 4 corner watchtowers, a domed
    keep and two paved inner courtyards (the bomb sites); outside: dunes, a palm oasis with an adobe hamlet, a tent
    market street (west) and a caravan camp (east)."""
    n, r = k.n, k.r
    k.ground("sand", ["sandstone"], patches=14, rmin=2, rmax=3)
    k.noise_paint(2, 2, n - 3, n - 3, ["red_sand"], 0.03)
    k.border(5, "sandstone", "cut_red_sandstone")
    SS, CUT, SMO, CHI = "sandstone", "cut_sandstone", "smooth_sandstone", "chiseled_sandstone"
    RS, CRS = "red_sandstone", "cut_red_sandstone"
    X1, Z1, X2, Z2 = 14, 20, 113, 66
    WH = 7
    # --- courtyard paving (inside the walls)
    k.paint(X1 + 2, Z1 + 2, X2 - 2, Z2 - 2, SMO)
    for x in range(X1 + 2, X2 - 1):
        for z in range(Z1 + 2, Z2 - 1):
            if (x - X1) % 7 == 0 or (z - Z1) % 7 == 0:
                k.set(x, 0, z, CUT)
    k.noise_paint(X1 + 2, Z1 + 2, X2 - 2, Z2 - 2, ["sand"], 0.05)
    # --- dunes outside (mound skips columns that already have blocks)
    for cx, cz, rad, h in ((22, 106, 8, 4), (48, 98, 6, 3), (86, 106, 8, 4), (108, 84, 6, 3), (7, 42, 5, 3),
                           (121, 46, 5, 3), (63, 110, 6, 3), (30, 84, 4, 2), (98, 72, 4, 2), (8, 100, 6, 3), (120, 104, 6, 3)):
        k.mound(cx, cz, rad, h, "sand", "sandstone", steep=1.4)
        k.reserve(cx - rad + 2, cz - rad + 2, cx + rad - 2, cz + rad - 2)
    # --- the citadel walls: red plinth, sandstone body, smooth walk, red merlons
    _rect_wall(k, X1, Z1, X2, Z2, 1, WH, SS, t=2)
    _rect_wall(k, X1, Z1, X2, Z2, 1, 1, CRS, t=2)
    _rect_wall(k, X1, Z1, X2, Z2, 4, 4, CUT, t=2)
    _rect_wall(k, X1, Z1, X2, Z2, WH, WH, SMO, t=2)
    _crenels(k, X1, Z1, X2, Z2, WH + 1, RS)
    k.reserve(X1, Z1, X2, Z2)

    def gate(x, z, along_x, w=4):
        if along_x:
            k.air(x, 1, z, x + w - 1, 4, z + 1)
            k.fill(x - 1, 1, z - 1, x - 1, 6, z + 2, CHI); k.fill(x + w, 1, z - 1, x + w, 6, z + 2, CHI)
            k.fill(x, 4, z, x, 4, z + 1, k.b("sandstone_stairs", facing="east", half="top"))
            k.fill(x + w - 1, 4, z, x + w - 1, 4, z + 1, k.b("sandstone_stairs", facing="west", half="top"))
        else:
            k.air(x, 1, z, x + 1, 4, z + w - 1)
            k.fill(x - 1, 1, z - 1, x + 2, 6, z - 1, CHI); k.fill(x - 1, 1, z + w, x + 2, 6, z + w, CHI)
            k.fill(x, 4, z, x + 1, 4, z, k.b("sandstone_stairs", facing="south", half="top"))
            k.fill(x, 4, z + w - 1, x + 1, 4, z + w - 1, k.b("sandstone_stairs", facing="north", half="top"))
    for gx in (30, 94):                                  # south gates (attackers)
        gate(gx, Z2 - 1, True)
    for gx in (36, 88):                                  # north gates (defenders)
        gate(gx, Z1, True)
    gate(X1, 41, False); gate(X2 - 1, 41, False)         # side gates
    # the great gate (south, middle): tall portal with a pointed crown
    k.fill(58, 1, Z2 - 2, 69, 11, Z2 + 1, CUT)
    k.fill(59, 11, Z2 - 2, 68, 11, Z2 + 1, SMO); k.fill(61, 12, Z2 - 2, 66, 12, Z2 + 1, CHI)
    k.fill(62, 13, Z2 - 2, 65, 13, Z2 + 1, RS); k.fill(63, 14, Z2 - 2, 64, 14, Z2 + 1, "gold_block")
    k.air(61, 1, Z2 - 2, 66, 5, Z2 + 1)
    k.fill(61, 6, Z2 - 2, 66, 6, Z2 + 1, k.b("sandstone_stairs", facing="south", half="top"))
    k.fill(62, 6, Z2 - 2, 65, 6, Z2 + 1, SS)
    k.fill(62, 8, Z2 + 1, 65, 9, Z2 + 1, "orange_terracotta"); k.fill(63, 8, Z2 + 1, 64, 9, Z2 + 1, CHI)
    k.air(61, WH + 1, Z2 - 1, 66, WH + 2, Z2)            # the wall walk passes through the portal
    # corner watchtowers (shaft + ladder + deck with a terracotta canopy)
    for tx, tz, face in ((X1, Z1, "e"), (X2 - 5, Z1, "w"), (X1, Z2 - 5, "e"), (X2 - 5, Z2 - 5, "w")):
        k.tower(tx, tz, 6, 13, SS, SMO, facing=face, roof="orange_terracotta")
        k.fill(tx, 1, tz, tx + 5, 1, tz + 5, CRS); k.air(tx + 1, 1, tz + 1, tx + 4, 1, tz + 4)
        k.door(tx, tz, tx + 5, tz + 5, face, h=2)
        k.fill(tx - 1, 18, tz - 1, tx + 6, 18, tz + 6, "orange_terracotta")
        k.fill(tx, 19, tz, tx + 5, 19, tz + 5, "orange_terracotta"); k.fill(tx + 2, 20, tz + 2, tx + 3, 20, tz + 3, "gold_block")
        k.air(tx + 2, WH + 1, tz, tx + 3, WH + 2, tz + 5)  # openings from the wall walk into the shaft
        k.air(tx, WH + 1, tz + 2, tx + 5, WH + 2, tz + 3)
        k.fill(tx + 1, 1, tz + 1, tx + 1, 13, tz + 1, k.b("ladder", facing="south"))
        k.windows(tx, tz, tx + 5, tz + 5, 10, 1, 2)
    # stairs from the courtyards up to the wall walk
    for x, z, d in ((22, Z2 - 2, "e"), (99, Z2 - 2, "w"), (20, Z1 + 2, "e"), (101, Z1 + 2, "w"),
                    (X1 + 2, 50, "n"), (X2 - 2, 50, "n")):
        k.stairs_run(x, 1, z, d, WH, "sandstone_stairs", fill=SS)
    # --- the keep: two floors, a big striped dome, corner minarets
    KX1, KZ1, KX2, KZ2 = 52, 29, 75, 55
    k.house(KX1, KZ1, KX2, KZ2, 2, CUT, SMO, band=CRS, doors=(), fh=5)
    for side in ("n", "s"):
        k.door(KX1, KZ1, KX2, KZ2, side, w=4)
    for side in ("e", "w"):
        k.door(KX1, KZ1, KX2, KZ2, side, w=3)
        k.door(KX1, KZ1, KX2, KZ2, side, w=2, at=KZ1 + 4)
    k.fill(KX1 + 3, 11, KZ1 + 3, KX2 - 3, 11, KZ2 - 3, CRS)
    _shell(k, 63.5, 42, 9, 12, SMO, thick=1.3, squash=1.0)
    for y in (14, 17, 19):
        _shell(k, 63.5, 42, 9, 12, "orange_terracotta", thick=1.3, y_min=y, y_max=y)
    _shell(k, 63.5, 42, 9, 12, "orange_terracotta", thick=1.3, y_min=20)
    k.fill(63, 22, 42, 64, 23, 42, "gold_block")
    for px, pz in ((KX1, KZ1), (KX2, KZ1), (KX1, KZ2), (KX2, KZ2)):       # corner minarets
        k.fill(px, 11, pz, px, 17, pz, CUT); k.set(px, 15, pz, CHI)
        k.fill(px, 18, pz, px, 18, pz, "orange_terracotta"); k.set(px, 19, pz, "gold_block")
    for px in (57, 63, 69):                              # hall pillars + carpet runner
        for pz in (35, 48):
            k.fill(px, 1, pz, px, 4, pz, CHI)
    k.fill(56, 0, 38, 71, 0, 46, "red_terracotta"); k.fill(57, 0, 39, 70, 0, 45, "orange_terracotta")
    k.fill(61, 1, 41, 66, 1, 43, "orange_wool")         # a low divan as cover
    # --- along the north wall inside: storerooms (walk-in, doors to the courtyards)
    for x1 in (24, 82):
        _adobe(k, x1, Z1 + 2, x1 + 9, Z1 + 7, 4, SS, CUT, "sandstone_slab", doors=("s",))
        k.door(x1, Z1 + 2, x1 + 9, Z1 + 7, "e" if x1 < 64 else "w")
    # --- courtyard A (west): colonnade along the west wall, a well, palms, crates
    k.fill(X1 + 2, 4, 26, X1 + 5, 4, 60, "smooth_sandstone_slab")
    for pz in range(26, 61, 4):
        k.fill(X1 + 5, 1, pz, X1 + 5, 3, pz, CHI)
    k.air(X1 + 2, 1, 40, X1 + 5, 4, 45)                  # gap at the side gate

    def well(x, z):
        k.fill(x - 1, 0, z - 1, x + 1, 1, z + 1, CUT)
        k.set(x, 1, z, "water")
        for dx, dz in ((-1, -1), (1, 1), (-1, 1), (1, -1)):
            k.fill(x + dx, 2, z + dz, x + dx, 3, z + dz, "oak_fence")
        k.fill(x - 1, 4, z - 1, x + 1, 4, z + 1, "smooth_sandstone_slab")
    well(40, 56)
    _palm(k, 46, 30); _palm(k, 46, 60); _palm(k, 26, 34)
    for x, z in ((38, 33), (25, 50), (42, 48)):
        k.crates(x, z, "barrel")
    k.fill(31, 1, 58, 34, 2, 58, SS)
    k.fill(47, 1, 38, 47, 2, 41, SS); k.fill(47, 1, 46, 47, 2, 49, SS)
    # --- courtyard B (east): a pillared market hall with a red roof, a well, palms
    k.fill(97, 5, 49, 109, 5, 61, CRS)
    k.fill(98, 6, 50, 108, 6, 60, "smooth_red_sandstone")
    k.fill(100, 7, 52, 106, 7, 58, "red_sandstone_slab")
    for px in (97, 101, 105, 109):
        for pz in (49, 55, 61):
            k.fill(px, 1, pz, px, 4, pz, CHI)
    for x, z in ((99, 51), (106, 58)):
        k.fill(x, 1, z, x + 1, 1, z, "barrel")
    k.fill(102, 1, 52, 103, 1, 52, "orange_wool"); k.fill(99, 1, 58, 100, 1, 58, "red_wool")
    well(88, 32)
    _palm(k, 81, 30); _palm(k, 81, 60); _palm(k, 108, 40)
    for x, z in ((88, 40), (101, 40), (86, 50)):
        k.crates(x, z, "barrel")
    k.fill(80, 1, 38, 80, 2, 41, SS); k.fill(80, 1, 46, 80, 2, 49, SS)
    k.fill(91, 1, 58, 94, 2, 58, SS)
    for x, z in ((49, 24), (77, 24), (49, 61), (77, 61)):   # corridors north / south of the keep
        k.fill(x, 1, z, x + 1, 2, z, SS)
    k.reserve(X1, Z1, X2, Z2, 1)
    # --- oasis (south-middle): pool, grass ring, palms; adobe hamlet beside it
    ox, oz = 64, 88
    k.disc(ox, oz, 8, 0, "grass_block")
    k.disc(ox, oz, 6, 0, "sand")
    k.disc(ox, oz, 5, 0, "water")
    k.disc(ox, oz, 1, 0, "sand"); _palm(k, ox, oz, 7)
    for ang in range(15, 360, 45):
        px, pz = int(round(ox + 7 * math.cos(math.radians(ang)))), int(round(oz + 7 * math.sin(math.radians(ang))))
        _palm(k, px, pz, r.randint(5, 7))
    k.flowers(ox - 8, oz - 8, ox + 8, oz + 8, 0.3, ("short_grass", "fern", "short_grass", "dead_bush"))
    k.reserve(ox - 9, oz - 9, ox + 9, oz + 9)
    _adobe(k, 46, 76, 52, 81, 4, doors=("s", "e"))
    _adobe(k, 76, 77, 83, 82, 4, doors=("s", "w"))
    _adobe(k, 72, 100, 78, 105, 4, doors=("n", "w"))
    _adobe(k, 44, 101, 50, 106, 3, doors=("n", "e"))
    # --- tent market street (south-west): two rows of stalls and tents with an alley between
    cols = ["red_wool", "orange_wool", "yellow_wool", "white_wool", "brown_wool", "cyan_wool"]
    for i, tx in enumerate((8, 17, 26, 35)):
        _stall(k, tx, 73, 6, cols[i % len(cols)])
        k.reserve(tx, 73, tx + 5, 75, 1)
        if i != 1:
            k.tent(tx, 84, 7, 5, cols[(i + 2) % len(cols)], "spruce_fence")
            k.set(tx + 3, 1, 86, "barrel")
            k.reserve(tx, 84, tx + 6, 88, 1)
    for x, z in ((14, 79), (31, 80), (40, 92)):
        k.crates(x, z, "barrel")
    # --- caravan camp (south-east): covered wagons in a loose ring, hay and bundles
    wag = ((90, 74, True), (102, 73, True), (114, 80, False), (92, 92, True), (106, 94, True))
    for wx, wz, ax in wag:
        if ax:
            k.fill(wx, 1, wz, wx + 5, 1, wz + 2, "spruce_planks")
            k.fill(wx, 2, wz, wx + 5, 2, wz, "spruce_fence"); k.fill(wx, 2, wz + 2, wx + 5, 2, wz + 2, "spruce_fence")
            k.fill(wx + 1, 3, wz, wx + 4, 3, wz + 2, "white_wool"); k.fill(wx + 1, 4, wz + 1, wx + 4, 4, wz + 1, "white_wool")
            k.set(wx + 1, 2, wz + 1, "hay_block"); k.set(wx + 4, 2, wz + 1, "barrel")
            k.reserve(wx - 1, wz, wx + 6, wz + 2, 1)
        else:
            k.fill(wx, 1, wz, wx + 2, 1, wz + 5, "spruce_planks")
            k.fill(wx, 2, wz, wx, 2, wz + 5, "spruce_fence"); k.fill(wx + 2, 2, wz, wx + 2, 2, wz + 5, "spruce_fence")
            k.fill(wx, 3, wz + 1, wx + 2, 3, wz + 4, "white_wool"); k.fill(wx + 1, 4, wz + 1, wx + 1, 4, wz + 4, "white_wool")
            k.set(wx + 1, 2, wz + 1, "hay_block")
            k.reserve(wx, wz - 1, wx + 2, wz + 6, 1)
    for x, z in ((99, 84), (108, 86), (96, 82)):
        k.fill(x, 1, z, x + 1, 1, z, "hay_block"); k.set(x, 2, z, "hay_block")
    # --- ruined colonnade on the approach (south-middle) and outer posts on the flanks
    for px in range(52, 77, 6):
        h = r.choice((2, 3, 4, 5))
        k.fill(px, 1, 70, px + 1, h, 71, CUT); k.set(px, h + 1, 70, CHI) if h >= 4 else None
    for x, z in ((5, 28), (5, 58), (121, 28), (121, 60), (7, 76), (119, 72)):
        k.fill(x, 1, z, x + 1, 3, z + 1, SS); k.set(x, 4, z, RS)
    for x, z in ((24, 116 - 8), (58, 99), (100, 109), (20, 94), (38, 66), (90, 66)):
        if k.empty(x - 1, z - 1, x + 1, z + 1):
            k.rock(x, z, 1, "sandstone", "smooth_sandstone")
    for x in (24, 50, 78, 104):                          # low walls at the strips
        k.fill(x, 1, 15, x + 2, 1, 15, "sandstone_wall")
    for x in (20, 46, 82, 108):
        k.fill(x, 1, 112, x + 2, 1, 112, "sandstone_wall")
    for _ in range(120):                                 # dead bushes on the sand
        x, z = r.randint(3, n - 4), r.randint(3, n - 4)
        if k.name(x, 0, z) in ("sand", "red_sand") and not k.a[x, 1, z] and not (Z1 <= z <= Z2 and X1 <= x <= X2):
            k.set(x, 1, z, "dead_bush")
    return {"site": {"a": (32, 42), "b": (95, 42)}, "accent": "red_terracotta"}


# ====================================================================== 2. reactor
def _pipe(k, x1, z1, x2, z2, y, body, flange="iron_block", w=2, every=6, supports=None):
    """Thick pipe (w x w cross-section, bottom at y) along x or z; flanges every `every`; supports (block) under raised
    pipes every 8."""
    along_x = abs(x2 - x1) >= abs(z2 - z1)
    xa, xb = sorted((x1, x2)); za, zb = sorted((z1, z2))
    if along_x:
        k.fill(xa, y, za, xb, y + w - 1, za + w - 1, body)
        for x in range(xa, xb + 1, every):
            k.fill(x, y, za, x, y + w - 1, za + w - 1, flange)
        if supports and y > 1:
            for x in range(xa + 2, xb, 8):
                k.fill(x, 1, za, x, y - 1, za, supports); k.fill(x, 1, za + w - 1, x, y - 1, za + w - 1, supports)
    else:
        k.fill(xa, y, za, xa + w - 1, y + w - 1, zb, body)
        for z in range(za, zb + 1, every):
            k.fill(xa, y, z, xa + w - 1, y + w - 1, z, flange)
        if supports and y > 1:
            for z in range(za + 2, zb, 8):
                k.fill(xa, 1, z, xa, y - 1, z, supports); k.fill(xa + w - 1, 1, z, xa + w - 1, y - 1, z, supports)


def _stepover(k, x, z, along_x, blk="andesite_stairs", fill="polished_andesite", w=2):
    """Stairs up and over a 2-high ground pipe whose near corner is (x, z) (pipe along x: cross it going south)."""
    if along_x:
        for i in range(w):
            k.stairs_run(x + i, 1, z - 2, "s", 2, blk, fill)
            k.stairs_run(x + i, 1, z + 3, "n", 2, blk, fill)
    else:
        for i in range(w):
            k.stairs_run(x - 2, 1, z + i, "e", 2, blk, fill)
            k.stairs_run(x + 3, 1, z + i, "w", 2, blk, fill)


def _ring_floor(k, cx, cz, r1, r2, a="yellow_concrete", b="black_concrete"):
    ia, ib = _id(k, a), _id(k, b)
    for x in range(int(cx - r2 - 1), int(cx + r2 + 2)):
        for z in range(int(cz - r2 - 1), int(cz + r2 + 2)):
            if 0 <= x < k.n and 0 <= z < k.n and r1 <= math.hypot(x - cx, z - cz) <= r2 and k.a[x, 0, z]:
                k.a[x, 0, z] = ia if ((x + z) // 2) % 2 == 0 else ib


@design("reactor")
def reactor(k):
    """Nuclear plant: two huge hollow cooling towers (hyperboloid, open top, 4 base entrances, a shallow basin inside)
    on the attackers' half, a long turbine hall with catwalks across the middle, a containment dome (defenders' middle),
    a transformer yard (A) and a coolant tank farm (B); thick pipes form lanes with stairs over them."""
    n, r = k.n, k.r
    k.ground("gray_concrete", ["light_gray_concrete", "polished_andesite"], patches=30, rmin=2, rmax=5)
    k.border(5, "light_gray_concrete", "yellow_concrete")
    # roads
    for z1, z2 in ((14, 16), (110, 112)):
        k.paint(4, z1, n - 5, z2, "polished_andesite")
    for x1, x2 in ((5, 7), (120, 122)):
        k.paint(x1, 14, x2, 112, "polished_andesite")
    # --- cooling towers (attackers' half)
    def rfn(y):
        return 7.6 + 3.6 * ((y - 21) / 20) ** 2
    for cx, cz in ((28, 83), (99, 83)):
        _ring_floor(k, cx, cz, 11.5, 13.5)
        _cyl(k, cx, cz, 11, 1, 27, "white_concrete", hollow=True, thick=1.6, rfn=rfn)
        for y in (6, 7, 14, 15, 22):
            _cyl(k, cx, cz, 11, y, y, "light_gray_concrete", hollow=True, thick=1.6, rfn=rfn)
        for y in (25, 26, 27):
            _cyl(k, cx, cz, 11, y, y, "red_concrete" if y != 26 else "white_concrete", hollow=True, thick=1.6, rfn=rfn)
        # base entrances (4) with stripes
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if dz:
                k.air(cx - 2, 1, cz + dz * 8, cx + 2, 4, cz + dz * 13)
                k.fill(cx - 3, 5, cz + dz * 9, cx + 3, 5, cz + dz * 12, "light_gray_concrete")
            else:
                k.air(cx + dx * 8, 1, cz - 2, cx + dx * 13, 4, cz + 2)
                k.fill(cx + dx * 9, 5, cz - 3, cx + dx * 12, 5, cz + 3, "light_gray_concrete")
        # inside: a basin ring, packing pillars, a central riser
        k.disc(cx, cz, 9, 0, "smooth_stone")
        k.disc(cx, cz, 6, 0, "water")
        k.disc(cx, cz, 1, 0, "light_gray_concrete")
        k.fill(cx, 1, cz, cx, 6, cz, "iron_block"); k.fill(cx - 1, 6, cz - 1, cx + 1, 6, cz + 1, "iron_block")
        for ang in range(0, 360, 45):
            px, pz = int(round(cx + 4 * math.cos(math.radians(ang + 22)))), int(round(cz + 4 * math.sin(math.radians(ang + 22))))
            k.fill(px, 1, pz, px, 3, pz, "light_gray_concrete")
        for ang in range(0, 360, 60):
            px, pz = int(round(cx + 8.3 * math.cos(math.radians(ang + 30)))), int(round(cz + 8.3 * math.sin(math.radians(ang + 30))))
            k.fill(px, 1, pz, px + 1, 2, pz, "gray_concrete")
        k.reserve(cx - 14, cz - 14, cx + 14, cz + 14)
    # --- turbine hall (middle, long along x)
    HX1, HZ1, HX2, HZ2 = 40, 51, 87, 70
    k.box(HX1, 1, HZ1, HX2, 11, HZ2, "light_gray_concrete")
    k.fill(HX1, 12, HZ1, HX2, 12, HZ2, "gray_concrete")
    k.fill(HX1, 13, HZ1, HX2, 13, HZ2, "gray_concrete"); k.air(HX1 + 1, 13, HZ1 + 1, HX2 - 1, 13, HZ2 - 1)
    for x in range(HX1 + 4, HX2 - 2, 6):                # skylights
        k.fill(x, 12, HZ1 + 3, x + 1, 12, HZ2 - 3, "glass")
    for y in (5, 11):
        _rect_wall(k, HX1, HZ1, HX2, HZ2, y, y, "cyan_terracotta")
    k.windows(HX1, HZ1, HX2, HZ2, 7, 3, 3, "glass_pane")
    k.fill(HX1, 1, HZ1, HX2, 1, HZ1, "gray_concrete"); k.fill(HX1, 1, HZ2, HX2, 1, HZ2, "gray_concrete")
    for x in (45, 62, 79):
        k.air(x, 1, HZ1, x + 2, 4, HZ1)
        _stripes(k, x - 1, HZ1 - 3, x + 3, HZ1 - 1)
    for x in (48, 63, 77):
        k.air(x, 1, HZ2, x + 2, 4, HZ2)
        _stripes(k, x - 1, HZ2 + 1, x + 3, HZ2 + 3)
    k.air(HX1, 1, 58, HX1, 5, 63); k.air(HX2, 1, 58, HX2, 5, 63)
    # turbines + generators down the middle
    for tx1, tx2 in ((45, 57), (70, 82)):
        k.fill(tx1, 1, 59, tx2, 3, 62, "cyan_terracotta")
        k.fill(tx1 + 1, 4, 60, tx2 - 1, 4, 61, "cyan_terracotta")
        for x in range(tx1, tx2 + 1, 4):
            k.fill(x, 1, 59, x, 4, 62, "iron_block")
        k.fill(tx2 - 3, 1, 59, tx2, 4, 62, "yellow_concrete")
        k.fill(tx1 - 1, 0, 58, tx2 + 1, 0, 63, "black_concrete")
    # catwalks along both long walls (y 6) with stairs and a railing
    for cz, rz in ((HZ1 + 1, HZ1 + 3), (HZ2 - 2, HZ2 - 3)):
        k.fill(HX1 + 1, 6, min(cz, cz + 1), HX2 - 1, 6, max(cz, cz + 1), "polished_andesite")
        k.fill(HX1 + 1, 7, rz, HX2 - 1, 7, rz, "iron_bars")
        k.fill(HX1 + 1, 6, rz, HX2 - 1, 6, rz, "polished_andesite_slab")
    k.air(HX1 + 2, 7, HZ1 + 3, HX1 + 2, 7, HZ1 + 3); k.air(HX2 - 2, 7, HZ2 - 3, HX2 - 2, 7, HZ2 - 3)
    k.stairs_run(HX1 + 2, 1, HZ1 + 9, "n", 6, "andesite_stairs", fill="polished_andesite")
    k.stairs_run(HX2 - 2, 1, HZ2 - 9, "s", 6, "andesite_stairs", fill="polished_andesite")
    k.air(HX1 + 2, 7, HZ1 + 3, HX1 + 2, 9, HZ1 + 3); k.air(HX2 - 2, 7, HZ2 - 3, HX2 - 2, 9, HZ2 - 3)
    # cross bridge over the turbines at x 64 (links the catwalks) + gantry crane
    k.fill(63, 6, HZ1 + 3, 65, 6, HZ2 - 3, "polished_andesite")
    k.fill(62, 7, HZ1 + 4, 62, 7, HZ2 - 4, "iron_bars"); k.fill(66, 7, HZ1 + 4, 66, 7, HZ2 - 4, "iron_bars")
    k.fill(55, 10, HZ1 + 1, 55, 10, HZ2 - 1, "yellow_concrete"); k.fill(55, 8, 60, 55, 9, 60, "iron_chain")
    for x, z in ((43, 54), (84, 66), (60, 55), (68, 66)):
        k.crates(x, z, "barrel")
    k.reserve(HX1, HZ1, HX2, HZ2, 1)
    # --- containment dome (defenders' middle)
    DX, DZ, DR = 64, 30, 12
    _ring_floor(k, DX, DZ, 12.6, 14.6)
    _cyl(k, DX, DZ, DR, 1, 6, "white_concrete", hollow=True, thick=1.5)
    _cyl(k, DX, DZ, DR, 1, 1, "light_gray_concrete", hollow=True, thick=1.5)
    _shell(k, DX, DZ, DR, 6, "light_gray_concrete", thick=1.5, y_min=7, squash=0.95)
    _shell(k, DX, DZ, DR, 6, "white_concrete", thick=1.5, y_min=12, squash=0.95)
    for dx, dz in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        if dz:
            k.air(DX - 1, 1, DZ + dz * 10, DX + 2, 4, DZ + dz * 13)
            k.fill(DX - 2, 5, DZ + dz * 12, DX + 3, 5, DZ + dz * 13, "yellow_concrete")
        else:
            k.air(DX + dx * 10, 1, DZ - 1, DX + dx * 13, 4, DZ + 2)
            k.fill(DX + dx * 12, 5, DZ - 2, DX + dx * 13, 5, DZ + 3, "yellow_concrete")
    k.disc(DX, DZ, 10, 0, "smooth_stone")
    _cyl(k, DX, DZ, 3, 1, 4, "light_gray_concrete")                      # reactor vessel
    _cyl(k, DX, DZ, 3, 1, 1, "cyan_terracotta")
    _cyl(k, DX, DZ, 2, 5, 5, "light_blue_stained_glass"); k.set(DX, 5, DZ, "sea_lantern")
    for ang in (45, 135, 225, 315):                    # steam generators
        px, pz = DX + 7 * math.cos(math.radians(ang)), DZ + 7 * math.sin(math.radians(ang))
        _cyl(k, px, pz, 1.2, 1, 8, "white_concrete")
        _cyl(k, px, pz, 1.2, 4, 4, "orange_terracotta")
    # inner ring catwalk at the top of the drum wall (y 6) with two ladders
    _cyl(k, DX, DZ, 10.5, 6, 6, "polished_andesite", hollow=True, thick=1.6)
    k.fill(DX - 10, 1, DZ - 4, DX - 10, 6, DZ - 4, "polished_andesite")
    k.ladder(DX - 9, DZ - 4, 1, 6, "e")
    k.fill(DX + 10, 1, DZ + 4, DX + 10, 6, DZ + 4, "polished_andesite")
    k.ladder(DX + 9, DZ + 4, 1, 6, "w")
    k.reserve(DX - 15, DZ - 15, DX + 15, DZ + 15)
    # --- elevated pipes: dome -> turbine hall, hall -> cooling towers
    _pipe(k, 58, 42, 58, 51, 6, "orange_terracotta", supports="iron_block")
    _pipe(k, 69, 42, 69, 51, 6, "light_blue_terracotta", supports="iron_block")
    _stripes(k, 57, 44, 71, 48)
    _pipe(k, 30, 66, 40, 66, 8, "light_blue_terracotta", supports="iron_block")
    _pipe(k, 30, 66, 30, 73, 8, "light_blue_terracotta", supports="iron_block")
    _pipe(k, 87, 66, 97, 66, 8, "light_blue_terracotta", supports="iron_block")
    _pipe(k, 97, 66, 97, 73, 8, "light_blue_terracotta", supports="iron_block")
    # --- ground pipes (lanes) with stairs over them
    for xa, xb in ((9, 26), (40, 58), (70, 88), (102, 119)):
        _pipe(k, xa, 101, xb, 101, 1, "orange_terracotta")
    for x in (16, 48, 80, 110):
        _stepover(k, x, 101, True)
    for x in (46, 81):
        _pipe(k, x, 74, x, 95, 1, "light_blue_terracotta")
        _stepover(k, x, 84, False)
    for xa, xb in ((12, 40), (88, 116)):
        _pipe(k, xa, 49, xb, 49, 1, "orange_terracotta")
        _stepover(k, (xa + xb) // 2, 49, True)
    # --- A: transformer yard (west)
    k.paint(10, 21, 40, 46, "light_gray_concrete")
    k.noise_paint(10, 21, 40, 46, ["gravel"], 0.25)

    def transformer(x, z):
        k.fill(x, 1, z, x + 3, 3, z + 2, "gray_concrete")
        k.fill(x - 1, 1, z, x - 1, 3, z + 2, "iron_bars"); k.fill(x + 4, 1, z, x + 4, 3, z + 2, "iron_bars")
        for i in range(3):
            k.set(x + i + 0, 4, z + 1, "lightning_rod")
        k.fill(x, 4, z, x + 3, 4, z, "polished_andesite_slab")
    for x, z in ((12, 23), (31, 23), (12, 42), (31, 42), (22, 23)):
        transformer(x, z)
    k.fence(9, 20, 41, 20, "iron_bars", gaps=(8, 24)); k.fence(9, 47, 41, 47, "iron_bars", gaps=(6, 15, 26))
    k.fence(9, 20, 9, 47, "iron_bars", gaps=(12,)); k.fence(41, 20, 41, 47, "iron_bars", gaps=(10, 18))
    k.fill(18, 1, 33, 20, 2, 33, "gray_concrete"); k.fill(28, 1, 35, 28, 2, 37, "gray_concrete")
    k.reserve(9, 20, 41, 47)
    # control building (west lane)
    k.house(4, 54, 16, 66, 2, "white_concrete", "gray_concrete", band="cyan_terracotta", glass="glass_pane", doors=("n", "s", "e"))
    # --- B: coolant tank farm (east)
    k.paint(88, 21, 118, 46, "light_gray_concrete")
    for tx, tz, tr, th in ((93, 25, 3, 9), (114, 25, 3, 9), (114, 42, 3, 7), (93, 43, 2.5, 6)):
        _cyl(k, tx, tz, tr, 1, th, "white_concrete")
        _cyl(k, tx, tz, tr, th, th, "light_gray_concrete")
        _cyl(k, tx, tz, tr, 3, 3, "light_blue_terracotta")
        k.fill(tx - int(tr) - 1, 1, tz, tx - int(tr) - 1, th, tz, k.b("ladder", facing="west"))
    k.fill(100, 1, 30, 106, 3, 31, "cyan_terracotta"); k.fill(100, 4, 30, 106, 4, 31, "iron_block")   # pump skid
    k.fill(108, 1, 37, 108, 2, 39, "gray_concrete")
    k.reserve(88, 21, 118, 46)
    # pump house (east lane)
    k.house(110, 54, 122, 66, 2, "white_concrete", "gray_concrete", band="cyan_terracotta", glass="glass_pane", doors=("n", "s", "w"))
    # --- small props: waste drums, barriers, lamps
    def drums(x, z):
        k.fill(x, 1, z, x + 1, 1, z, "yellow_terracotta")
        if r.random() < 0.6:
            k.set(x, 2, z, "yellow_terracotta")
    k.scatter(10, drums, 6, 18, n - 8, 46, 2, 1, 2)
    k.scatter(10, drums, 6, 70, n - 8, 108, 2, 1, 2)
    k.cover_field(10, 6, 17, n - 8, 108, "gray_concrete", "andesite_wall")
    for x in range(10, n - 10, 16):
        for z in (17, 108):
            if k.empty(x, z, x, z):
                k.lamp(x, z, 5)
    # security booths + jersey barriers on the perimeter roads (break the long road sight lines)
    for bx, bz in ((60, 104), (86, 17), (34, 17)):
        k.box(bx, 1, bz, bx + 4, 3, bz + 3, "white_concrete", roof="gray_concrete")
        k.windows(bx, bz, bx + 4, bz + 3, 2, 1, 2, "glass_pane")
        k.door(bx, bz, bx + 4, bz + 3, "e", w=1)
    for x, z in ((20, 106), (100, 107), (112, 15), (14, 15)):
        k.fill(x, 1, z, x + 3, 1, z, "smooth_stone"); k.fill(x, 2, z, x + 3, 2, z, "smooth_stone_slab")
    return {"site": {"a": (24, 33), "b": (104, 36)}, "accent": "yellow_concrete"}


# ====================================================================== 3. canal
PLASTER = ["orange_terracotta", "yellow_terracotta", "pink_terracotta", "white_terracotta", "red_terracotta",
           "light_blue_terracotta", "terracotta", "magenta_terracotta"]


def _row(k, x1, x2, z1, z2, doors, cols, floors=(2, 3), wmin=6, wmax=8, alley=0.25, roof="brick_stairs", along_x=True,
         band="white_terracotta", fh=4, glass=None, jitter=1, flat=0.25):
    """A row of narrow walk-in houses side by side (along x, or along z if along_x is False), random colours /
    storeys / setbacks (jitter), sometimes a 3-wide alley between two houses, some flat roofs with a wooden terrace."""
    r = k.r
    p, end = (x1, x2) if along_x else (z1, z2)
    out = []
    while p <= end - wmin + 1:
        w = r.randint(wmin, wmax)
        if p + w - 1 > end:
            w = end - p + 1
        if w < wmin:
            break
        c = r.choice(cols)
        fl = r.choice(floors)
        j1, j2 = r.randint(0, jitter), r.randint(0, jitter)
        pit = roof if (along_x and r.random() >= flat) else None
        if along_x:
            bx = (p, z1 + j1, p + w - 1, z2 - j2)
        else:
            bx = (x1 + j1, p, x2 - j2, p + w - 1)
        k.house(*bx, fl, c, "spruce_planks", band=band, doors=doors, pitched=pit, fh=fh, glass=glass)
        if not pit:
            yy = fh * fl + 2
            k.fill(bx[0] + 1, yy - 1, bx[1] + 1, bx[2] - 1, yy - 1, bx[3] - 1, "spruce_planks")
            if r.random() < 0.6:                       # altana: a little wooden roof terrace on posts
                k.fill(bx[0] + 1, yy, bx[1] + 1, bx[0] + 1, yy + 1, bx[1] + 1, "spruce_fence")
                k.fill(bx[2] - 1, yy, bx[3] - 1, bx[2] - 1, yy + 1, bx[3] - 1, "spruce_fence")
                k.fill(bx[0] + 1, yy + 2, bx[1] + 1, bx[2] - 1, yy + 2, bx[3] - 1, "spruce_slab")
        out.append(bx)
        p += w + (3 if r.random() < alley else 0)
    return out


def _flat_bridge(k, x1, z1, x2, z2, w=3, deck="stone_brick_slab", rail="stone_brick_wall"):
    """Low bridge at y 1 (walkable) across a canal; parapets rising in the middle (arched look)."""
    along_x = abs(x2 - x1) >= abs(z2 - z1)
    if along_x:
        za = (z1 + z2) // 2 - w // 2
        k.fill(x1, 1, za, x2, 1, za + w - 1, deck)
        for zz in (za - 1, za + w):
            k.fill(x1, 1, zz, x2, 2, zz, rail)
            m = (x1 + x2) // 2
            k.fill(m - 1, 3, zz, m + 1, 3, zz, rail)
        k.air(x1, 2, za, x2, 4, za + w - 1)
    else:
        xa = (x1 + x2) // 2 - w // 2
        k.fill(xa, 1, z1, xa + w - 1, 1, z2, deck)
        for xx in (xa - 1, xa + w):
            k.fill(xx, 1, z1, xx, 2, z2, rail)
            m = (z1 + z2) // 2
            k.fill(xx, 3, m - 1, xx, 3, m + 1, rail)
        k.air(xa, 2, z1, xa + w - 1, 4, z2)


def _boat(k, x, z, along_x=True, cush="red_wool"):
    """Moored gondola on the water (hull replaces the water at y 0)."""
    if along_x:
        k.fill(x, 0, z, x + 5, 0, z + 1, "dark_oak_planks")
        k.fill(x, 1, z, x, 1, z + 1, k.b("dark_oak_stairs", facing="east"))
        k.fill(x + 5, 1, z, x + 5, 1, z + 1, k.b("dark_oak_stairs", facing="west"))
        k.fill(x + 2, 1, z, x + 3, 1, z + 1, cush)
    else:
        k.fill(x, 0, z, x + 1, 0, z + 5, "dark_oak_planks")
        k.fill(x, 1, z, x + 1, 1, z, k.b("dark_oak_stairs", facing="south"))
        k.fill(x, 1, z + 5, x + 1, 1, z + 5, k.b("dark_oak_stairs", facing="north"))
        k.fill(x, 1, z + 2, x + 1, 1, z + 3, cush)


def _pole(k, x, z, c="red_wool"):
    k.fill(x, 0, z, x, 3, z, "stripped_spruce_log")
    k.set(x, 2, z, c)
    k.set(x, 4, z, "spruce_slab")


@design("canal")
def canal(k):
    """Canal city: a grand canal across the middle and side canals (shallow water, closed at the map edges) cut the
    town into islands of narrow 2-3 storey plaster houses; low stone bridges and a covered high bridge cross them;
    the grand square has a red-brick campanile and a copper-domed basilica; A = a small campo with a well (west
    island), B = the fish market hall (east island); gondolas are moored along the quays."""
    n, r = k.n, k.r
    k.ground("polished_andesite", ["andesite", "stone_bricks"], patches=40, rmin=1, rmax=3)
    k.border(6, "bricks", "stone_bricks")
    QUAY = "stone_bricks"
    # --- canals (water y 0) with stone quay edges
    canals = [(6, 68, 121, 72), (40, 18, 43, 67), (85, 18, 88, 67), (62, 73, 65, 100)]
    for x1, z1, x2, z2 in canals:
        k.paint(x1 - 1, z1 - 1, x2 + 1, z2 + 1, QUAY)
    for x1, z1, x2, z2 in canals:
        k.water(x1, z1, x2, z2)
        k.reserve(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
    # --- grand square (middle island): pale paving with a grid of lines
    SX1, SZ1, SX2, SZ2 = 46, 26, 82, 63
    k.paint(SX1, SZ1, SX2, SZ2, "polished_diorite")
    for x in range(SX1, SX2 + 1):
        for z in range(SZ1, SZ2 + 1):
            if (x - SX1) % 6 == 0 or (z - SZ1) % 6 == 0:
                k.set(x, 0, z, "light_gray_terracotta")
    # basilica (north end of the square): pale walls, 3 green copper domes, a doorway on both sides
    BX1, BZ1, BX2, BZ2 = 51, 14, 77, 24
    k.box(BX1, 1, BZ1, BX2, 8, BZ2, "white_terracotta")
    k.fill(BX1, 9, BZ1, BX2, 9, BZ2, "smooth_quartz")
    k.fill(BX1, 10, BZ1, BX2, 10, BZ2, "smooth_quartz"); k.air(BX1 + 1, 10, BZ1 + 1, BX2 - 1, 10, BZ2 - 1)
    for i, dx in enumerate((57, 64, 71)):
        k.fill(dx - 3, 9, 16, dx + 3, 10, 22, "smooth_quartz")
        _shell(k, dx, 19, 4 if i != 1 else 5, 10, "waxed_oxidized_copper", thick=1.3)
        k.set(dx, 16 if i != 1 else 17, 19, "gold_block")
    for x in range(BX1 + 2, BX2 - 1, 5):                # facade arches (south and north)
        for z in (BZ1, BZ2):
            k.air(x, 1, z, x + 2, 4, z)
            k.fill(x, 5, z, x + 2, 5, z, "gold_block" if x == 61 else "smooth_quartz")
    for x in range(BX1 + 2, BX2 - 1, 5):
        k.fill(x + 3, 1, BZ1 + 3, x + 3, 7, BZ1 + 3, "quartz_pillar"); k.fill(x + 3, 1, BZ2 - 3, x + 3, 7, BZ2 - 3, "quartz_pillar")
    k.fill(BX1 + 1, 0, BZ1 + 1, BX2 - 1, 0, BZ2 - 1, "polished_granite")
    k.reserve(BX1, BZ1, BX2, BZ2, 1)
    # campanile (red brick shaft, loggia at y 10 reached by a ladder, white belfry, copper spire)
    CX, CZ = 72, 31
    k.box(CX, 1, CZ, CX + 4, 17, CZ + 4, "bricks")
    k.door(CX, CZ, CX + 4, CZ + 4, "w", w=1, h=2)
    k.ladder(CX + 1, CZ + 1, 1, 10, "s")
    k.fill(CX + 1, 10, CZ + 1, CX + 3, 10, CZ + 3, "spruce_planks")                       # loggia floor (y 10)
    k.set(CX + 1, 10, CZ + 1, k.b("ladder", facing="south"))
    k.air(CX + 2, 11, CZ, CX + 2, 12, CZ + 4); k.air(CX, 11, CZ + 2, CX + 4, 12, CZ + 2)         # loggia openings
    k.fill(CX, 18, CZ, CX + 4, 18, CZ + 4, "smooth_quartz")
    k.box(CX, 19, CZ, CX + 4, 21, CZ + 4, "smooth_quartz")
    k.air(CX + 1, 19, CZ, CX + 3, 21, CZ + 4); k.air(CX, 19, CZ + 1, CX + 4, 21, CZ + 3)
    k.fill(CX + 2, 20, CZ + 2, CX + 2, 21, CZ + 2, "gold_block")                       # the bell
    k.fill(CX, 22, CZ, CX + 4, 22, CZ + 4, "smooth_quartz")
    for i, y in enumerate(range(23, 27)):
        k.fill(CX + min(i, 2), y, CZ + min(i, 2), CX + 4 - min(i, 2), y, CZ + 4 - min(i, 2), "waxed_oxidized_copper")
    k.set(CX + 2, 27, CZ + 2, "gold_block")
    k.reserve(CX - 1, CZ - 1, CX + 5, CZ + 5, 1)
    # arcaded wings (procuratie) along the west and east sides of the square: open ground-floor arcade
    for x1, x2, face in ((SX1, SX1 + 5, "e"), (SX2 - 5, SX2, "w")):
        k.box(x1, 1, 28, x2, 9, 60, "white_terracotta")
        k.fill(x1, 5, 28, x2, 5, 60, "smooth_quartz")
        k.fill(x1, 10, 28, x2, 10, 60, "spruce_planks")
        k.fill(x1, 11, 28, x2, 11, 60, k.b("brick_slab"))
        ax = x2 if face == "e" else x1
        for z in range(30, 59, 3):
            k.air(ax, 1, z, ax, 3, z + 1)
            k.air(ax, 7, z, ax, 8, z)
            k.air(x1 if face == "e" else x2, 7, z, x1 if face == "e" else x2, 8, z)
        k.air(x1 + 1, 1, 29, x2 - 1, 4, 59)
        for z in range(29, 60, 3):
            k.fill(x1 + 2, 1, z, x1 + 2, 4, z, "quartz_pillar") if face == "w" else k.fill(x2 - 2, 1, z, x2 - 2, 4, z, "quartz_pillar")
        k.door(x1, 28, x2, 60, "n", w=2); k.door(x1, 28, x2, 60, "s", w=2)
        k.air(x1 if face == "e" else x2, 1, 43, x1 if face == "e" else x2, 3, 45)    # back doors to the canal quay
        sx = x1 + 1 if face == "e" else x2 - 1
        k.stairs_run(sx, 1, 50, "n", 4, "brick_stairs", fill="white_terracotta")   # inner stair to the upper floor
        k.air(sx, 5, 47, sx, 5, 49)
        k.reserve(x1, 28, x2, 60, 1)
    # square furniture: two well-heads, flag poles, café tables
    for x, z in ((58, 46), (66, 54)):
        k.fill(x - 1, 1, z - 1, x + 1, 1, z + 1, "chiseled_stone_bricks"); k.set(x, 1, z, "water")
        k.fill(x - 1, 2, z - 1, x + 1, 2, z + 1, "stone_brick_slab"); k.set(x, 2, z, 0)
        k.fill(x, 2, z, x, 2, z, 0)
    k.fill(58, 2, 46, 58, 2, 46, 0); k.fill(66, 2, 54, 66, 2, 54, 0)
    for x in (55, 64, 73):
        k.fill(x, 1, 27, x, 7, 27, "iron_bars"); k.set(x, 8, 27, "gold_block")
        k.fill(x + 1, 6, 27, x + 1, 7, 27, "red_wool")
    for x, z in ((54, 36), (60, 38), (68, 40), (74, 44), (55, 58), (76, 56)):
        k.set(x, 1, z, "spruce_fence"); k.set(x, 2, z, "white_carpet")
        k.set(x + 1, 1, z, k.b("spruce_stairs", facing="west")); k.set(x - 1, 1, z, k.b("spruce_stairs", facing="east"))
    k.fill(61, 1, 61, 67, 1, 61, "stone_brick_wall")        # low wall + steps to the quay
    k.fill(62, 1, 42, 66, 2, 46, "chiseled_stone_bricks"); k.fill(63, 3, 43, 65, 3, 45, "smooth_quartz")   # monument
    k.fill(64, 4, 44, 64, 6, 44, "gold_block"); k.fill(63, 5, 44, 65, 5, 44, "gold_block")
    for x, z in ((53, 52), (71, 52), (53, 32), (59, 32)):                     # market stalls
        _stall(k, x, z, 5, r.choice(["red_wool", "white_wool", "blue_wool", "green_wool"]))
    for x, z in ((49, 61), (79, 61)):                                         # the two columns at the quay
        k.fill(x, 1, z, x, 7, z, "quartz_pillar"); k.set(x, 8, z, "gold_block")
    k.reserve(SX1, SZ1, SX2, SZ2)
    # --- west island: houses round a small campo (site A) with a well
    k.paint(13, 33, 28, 48, "bricks")
    k.reserve(12, 32, 29, 49)
    _row(k, 4, 35, 20, 27, ("s", "n"), PLASTER)
    _row(k, 4, 35, 54, 62, ("n", "s"), PLASTER)
    _row(k, 3, 9, 31, 50, ("e",), PLASTER, along_x=False, alley=0.4)
    _row(k, 31, 36, 31, 50, ("w", "e"), PLASTER, along_x=False, alley=0.5)
    for x, z in ((14, 34), (26, 46)):
        k.set(x, 1, z, "flower_pot"); k.set(x + 1, 1, z, "barrel")
    # --- east island: fish market hall (site B) + houses
    MX1, MZ1, MX2, MZ2 = 96, 32, 116, 49
    k.paint(MX1, MZ1, MX2, MZ2, "smooth_stone")
    for x in range(MX1, MX2 + 1, 5):
        for z in (MZ1, MZ2):
            k.fill(x, 1, z, x, 5, z, "stone_bricks")
    for z in range(MZ1, MZ2 + 1, 6):
        for x in (MX1, MX2):
            k.fill(x, 1, z, x, 5, z, "stone_bricks")
    k.fill(MX1, 6, MZ1, MX2, 6, MZ2, "spruce_planks")
    k.roof_pitched(MX1, MZ1, MX2, MZ2, 7, "brick_stairs", "white_terracotta")
    k.fill(MX1, 6, MZ1, MX2, 6, MZ2, "spruce_planks")
    for x, z in ((99, 35), (112, 35), (99, 45), (112, 45)):
        k.fill(x, 1, z, x + 1, 1, z, "spruce_planks"); k.set(x, 2, z, "barrel")
    k.reserve(MX1, MZ1, MX2, MZ2, 1)
    _row(k, 92, 123, 20, 27, ("s", "n"), PLASTER)
    _row(k, 92, 123, 54, 62, ("n", "s"), PLASTER)
    _row(k, 119, 124, 31, 50, ("w",), PLASTER, along_x=False, alley=0.4)
    # --- attackers' south-west island: canal-side houses, a campo with a small domed church, back-street houses
    _row(k, 4, 37, 79, 86, ("n", "s"), PLASTER, alley=0.45)
    CH1, CZ1_, CH2, CZ2_ = 43, 80, 56, 90
    k.box(CH1, 1, CZ1_, CH2, 7, CZ2_, "white_terracotta")
    k.fill(CH1, 8, CZ1_, CH2, 8, CZ2_, "smooth_quartz")
    _shell(k, (CH1 + CH2) / 2, (CZ1_ + CZ2_) / 2, 4, 8, "waxed_oxidized_copper", thick=1.3)
    k.set((CH1 + CH2) // 2, 13, (CZ1_ + CZ2_) // 2, "gold_block")
    k.door(CH1, CZ1_, CH2, CZ2_, "s", w=3, h=4); k.door(CH1, CZ1_, CH2, CZ2_, "n", w=2)
    k.door(CH1, CZ1_, CH2, CZ2_, "e", w=2); k.door(CH1, CZ1_, CH2, CZ2_, "w", w=2)
    k.windows(CH1, CZ1_, CH2, CZ2_, 4, 2, 4)
    k.fill(CH1 + 2, 9, CZ1_ - 0, CH1 + 2, 9, CZ1_, "smooth_quartz")
    k.paint(40, 92, 58, 101, "bricks"); k.reserve(CH1, CZ1_, CH2, CZ2_, 1); k.reserve(41, 92, 57, 100)
    k.fill(48, 1, 96, 50, 1, 98, "chiseled_stone_bricks"); k.set(49, 1, 97, "water")
    _row(k, 4, 11, 90, 104, ("e",), PLASTER, along_x=False, alley=0.3)
    _row(k, 16, 36, 93, 101, ("n", "s"), PLASTER, alley=0.5)
    # --- attackers' south-east island: a palazzo round an arcaded courtyard + a row of houses
    PX1, PZ1, PX2, PZ2 = 71, 79, 103, 101
    k.box(PX1, 1, PZ1, PX2, 10, PZ2, "pink_terracotta")
    k.fill(PX1, 5, PZ1, PX2, 5, PZ2, "white_terracotta")
    k.fill(PX1 + 1, 5, PZ1 + 1, PX2 - 1, 5, PZ2 - 1, "spruce_planks")
    k.fill(PX1, 11, PZ1, PX2, 11, PZ2, "white_terracotta")
    k.air(PX1 + 7, 1, PZ1 + 6, PX2 - 7, 11, PZ2 - 6)             # the courtyard (open to the sky)
    k.paint(PX1 + 7, PZ1 + 6, PX2 - 7, PZ2 - 6, "polished_diorite")
    k.fill(PX1 + 1, 12, PZ1 + 1, PX2 - 1, 12, PZ2 - 1, 0)
    _rect_wall(k, PX1 + 6, PZ1 + 5, PX2 - 6, PZ2 - 5, 1, 4, "white_terracotta")
    for x in range(PX1 + 8, PX2 - 7, 3):
        k.air(x, 1, PZ1 + 5, x + 1, 3, PZ1 + 5); k.air(x, 1, PZ2 - 5, x + 1, 3, PZ2 - 5)
    for z in range(PZ1 + 7, PZ2 - 6, 3):
        k.air(PX1 + 6, 1, z, PX1 + 6, 3, z + 1); k.air(PX2 - 6, 1, z, PX2 - 6, 3, z + 1)
    k.windows(PX1, PZ1, PX2, PZ2, 2, 2, 3); k.windows(PX1, PZ1, PX2, PZ2, 7, 2, 3)
    for side in ("n", "s", "e", "w"):
        k.door(PX1, PZ1, PX2, PZ2, side, w=3, h=4)
    for x, z, d in ((PX1 + 1, PZ2 - 2, "n"), (PX2 - 1, PZ1 + 2, "s")):
        k.stairs_run(x, 1, z, d, 4, "spruce_stairs", fill="pink_terracotta")
        k.air(x, 5, z - 3 if d == "n" else z + 1, x, 5, z if d == "n" else z + 3)
    k.fill(PX1 + 1, 1, PZ1 + 10, PX1 + 4, 3, PZ1 + 10, "pink_terracotta"); k.fill(PX2 - 4, 1, PZ2 - 10, PX2 - 1, 3, PZ2 - 10, "pink_terracotta")
    k.set(87, 1, 90, "chiseled_stone_bricks"); k.fill(86, 1, 89, 88, 1, 91, "chiseled_stone_bricks"); k.set(87, 1, 90, "water")
    k.reserve(PX1, PZ1, PX2, PZ2, 1)
    _row(k, 108, 124, 79, 86, ("n", "s"), PLASTER, alley=0.3)
    _row(k, 109, 124, 91, 104, ("w",), PLASTER, along_x=False, alley=0.4)
    # --- bridges: flat ones (walkable at y 1) and one covered high bridge
    for x in (18, 77, 106):
        _flat_bridge(k, x, 66, x, 74)
    for z in (30, 52):
        _flat_bridge(k, 38, z, 45, z); _flat_bridge(k, 83, z, 90, z)
    for z in (84, 97):
        _flat_bridge(k, 60, z, 67, z)
    # covered high bridge over the grand canal (stairs up, arcade on top)
    for x in range(49, 55):
        k.stairs_run(x, 1, 64, "s", 3, "stone_brick_stairs", fill="stone_bricks")
        k.stairs_run(x, 1, 76, "n", 3, "stone_brick_stairs", fill="stone_bricks")
    k.fill(49, 3, 67, 54, 3, 73, "stone_bricks")
    k.fill(49, 1, 67, 54, 2, 67, "stone_bricks"); k.fill(49, 1, 73, 54, 2, 73, "stone_bricks")
    k.fill(48, 4, 66, 48, 4, 74, "stone_brick_wall"); k.fill(55, 4, 66, 55, 4, 74, "stone_brick_wall")
    for z in (66, 70, 74):
        k.fill(48, 4, z, 48, 7, z, "stone_bricks"); k.fill(55, 4, z, 55, 7, z, "stone_bricks")
    k.fill(47, 8, 65, 56, 8, 75, "brick_slab")
    k.air(49, 4, 64, 54, 7, 76)
    k.fill(47, 8, 65, 56, 8, 75, "brick_slab")
    # --- boats and mooring poles
    for x, z, ax in ((24, 69, True), (34, 70, True), (90, 69, True), (112, 70, True), (63, 88, False),
                     (63, 76, False), (41, 40, False), (86, 38, False), (8, 69, True)):
        _boat(k, x, z, ax, r.choice(["red_wool", "blue_wool", "yellow_wool"]))
    for x, z in ((30, 68), (96, 68), (70, 72), (40, 24), (88, 60), (65, 92)):
        _pole(k, x, z, r.choice(["red_wool", "blue_wool"]))
    # --- quays: lamps, crates, benches
    for x in range(12, 120, 14):
        for z in (65, 75):
            if k.empty(x, z, x, z) and k.name(x, 0, z) != "water":
                k.lamp(x, z, 4, "dark_oak_fence")
    k.cover_field(10, 4, 63, n - 5, 78, "barrel", "spruce_planks", pad=1)
    k.cover_field(8, 4, 103, n - 5, 112, "barrel", "stone_bricks", pad=2)
    k.cover_field(6, 4, 13, n - 5, 18, "barrel", "stone_bricks", pad=2)
    return {"site": {"a": (20, 40), "b": (106, 40)}, "accent": "red_terracotta"}


# ====================================================================== 4. dam
def _pylon(k, x, z, h=14, arm=4):
    """Lattice power pylon: 4 iron-bar legs, cross rings, an iron cross-arm with insulators."""
    for dx in (-1, 1):
        for dz in (-1, 1):
            k.fill(x + dx, 1, z + dz, x + dx, h, z + dz, "iron_bars")
    for y in range(4, h + 1, 4):
        _rect_wall(k, x - 1, z - 1, x + 1, z + 1, y, y, "iron_bars")
    k.fill(x - arm, h, z, x + arm, h, z, "iron_block")
    k.fill(x, h + 1, z, x, h + 2, z, "iron_bars")
    for ax in (x - arm, x + arm, x):
        k.set(ax, h - 1, z, "iron_chain") if ax != x else None
    k.set(x - arm, h + 1, z, "lightning_rod"); k.set(x + arm, h + 1, z, "lightning_rod")


@design("dam")
def dam(k):
    """Hydro dam: a massive concrete wall across the middle (along x) with four ground tunnels and a water-filled
    spillway tunnel through it, a crest road on top (stairs on both faces, huts and a gantry crane break the long
    view) and a bridge from the crest to a round intake tower standing in the reservoir. Reservoir side (defenders):
    grassy shores, shallow water, a boathouse dock (A) and a stop-log yard (B). Downstream (attackers): the power
    house with three generators fed by penstocks, a tailrace pool, a pylon switchyard and the spillway channel."""
    n, r = k.n, k.r
    # ground: reservoir shore (north) / concrete apron (south)
    k.ground("grass_block", ["coarse_dirt", "gravel", "moss_block"], patches=30, rmin=2, rmax=4)
    k.paint(1, 58, n - 2, n - 2, "gray_concrete")
    for _ in range(26):
        k.disc(r.randint(4, n - 5), r.randint(68, n - 5), r.randint(2, 4), 0, r.choice(["light_gray_concrete", "gravel", "andesite"]))
    k.border(5, "stone_bricks", "polished_andesite")
    DZ1, DZ2, DH = 58, 65, 12
    # --- reservoir water (shallow, y 0) before anything stands on it
    k.disc(64, 40, 12, 0, "gravel"); k.disc(64, 40, 11, 0, "water")
    for cx, cz, rad in ((44, 49, 5), (84, 49, 5), (20, 22, 4), (108, 22, 4), (48, 24, 3), (82, 26, 3)):
        k.disc(cx, cz, rad + 1, 0, "sand"); k.disc(cx, cz, rad, 0, "water")
    k.paint(111, 48, 119, 57, "gravel"); k.water(112, 49, 118, 57)              # spillway intake basin
    k.reserve(51, 27, 77, 53)
    # --- the dam wall
    k.fill(0, 1, DZ1, n - 1, DH, DZ2, "light_gray_concrete")
    for x in range(0, n, 8):                                        # vertical joints
        k.fill(x, 1, DZ1, x, DH, DZ1, "white_concrete"); k.fill(x, 1, DZ2, x, DH, DZ2, "white_concrete")
    k.fill(0, DH, DZ1, n - 1, DH, DZ2, "smooth_stone")
    k.fill(1, DH, DZ1 + 2, n - 2, DH, DZ2 - 2, "gray_concrete")       # crest road
    for x in range(2, n - 2, 4):
        k.set(x, DH, 61, "yellow_concrete")
    k.fill(0, DH + 1, DZ1, n - 1, DH + 1, DZ1, "light_gray_concrete"); k.fill(0, DH + 1, DZ2, n - 1, DH + 1, DZ2, "light_gray_concrete")
    for x in range(2, n - 2, 3):
        k.set(x, DH + 1, DZ1, "iron_bars"); k.set(x, DH + 1, DZ2, "iron_bars")
    for x in range(4, n - 4, 16):                                   # downstream buttress ribs
        k.fill(x, 1, DZ2 + 1, x + 1, 9, DZ2 + 1, "polished_andesite"); k.fill(x, 1, DZ2 + 2, x + 1, 5, DZ2 + 2, "polished_andesite")
    k.reserve(0, DZ1, n - 1, DZ2, 2)
    # tunnels through the dam (4 wide, 4 high) + the spillway tunnel (water)
    for tx in (11, 35, 89):
        k.air(tx, 1, DZ1 - 3, tx + 3, 4, DZ2 + 3)
        k.fill(tx, 0, DZ1, tx + 3, 0, DZ2, "polished_andesite")
        k.fill(tx - 1, 5, DZ1 - 1, tx + 4, 5, DZ1 - 1, "yellow_concrete"); k.fill(tx - 1, 5, DZ2 + 1, tx + 4, 5, DZ2 + 1, "yellow_concrete")
        k.fill(tx - 1, 1, DZ1 - 1, tx - 1, 4, DZ1 - 1, "white_concrete"); k.fill(tx + 4, 1, DZ1 - 1, tx + 4, 4, DZ1 - 1, "white_concrete")
        _stripes(k, tx, DZ1 - 4, tx + 3, DZ1 - 2); _stripes(k, tx, DZ2 + 2, tx + 3, DZ2 + 4)
    k.air(112, 1, DZ1, 118, 4, DZ2 + 2)
    k.water(112, 57, 118, 66)
    k.fill(111, 5, DZ2 + 1, 119, 5, DZ2 + 1, "yellow_concrete")
    # stairs to the crest: two on each face
    for x, d in ((46, "e"), (81, "w")):
        k.stairs_run(x, 1, DZ1 - 1, d, DH, "andesite_stairs", fill="light_gray_concrete")
        k.stairs_run(x, 1, DZ1 - 2, d, DH, "andesite_stairs", fill="light_gray_concrete")
        k.air(x + (11 if d == "e" else -11), DH + 1, DZ1, x + (11 if d == "e" else -11), DH + 1, DZ1)
    for x, d in ((22, "e"), (105, "w")):
        k.stairs_run(x, 1, DZ2 + 1, d, DH, "andesite_stairs", fill="light_gray_concrete")
        k.stairs_run(x, 1, DZ2 + 2, d, DH, "andesite_stairs", fill="light_gray_concrete")
        k.air(x + (11 if d == "e" else -11), DH + 1, DZ2, x + (11 if d == "e" else -11), DH + 1, DZ2)
    # crest huts (walk-through) and a gantry crane
    for hx in (26, 98):
        k.box(hx, DH + 1, DZ1 + 1, hx + 5, DH + 4, DZ2 - 1, "white_concrete", roof="blue_terracotta")
        k.air(hx, DH + 1, 61, hx + 5, DH + 3, 62)
        k.windows(hx, DZ1 + 1, hx + 5, DZ2 - 1, DH + 2, 1, 2, "glass_pane")
    for lx in (59, 69):
        k.fill(lx, DH + 1, DZ1 + 1, lx, DH + 7, DZ1 + 1, "yellow_concrete"); k.fill(lx, DH + 1, DZ2 - 1, lx, DH + 7, DZ2 - 1, "yellow_concrete")
    k.fill(59, DH + 8, DZ1 + 1, 69, DH + 8, DZ2 - 1, "yellow_concrete")
    k.fill(64, DH + 5, 61, 64, DH + 7, 61, "iron_chain"); k.fill(63, DH + 4, 60, 65, DH + 4, 62, "iron_block")
    # --- intake tower in the lake + bridge from the crest
    TX, TZ = 64, 40
    _cyl(k, TX, TZ, 4, 0, DH, "light_gray_concrete")
    _cyl(k, TX, TZ, 3, 1, DH - 1, 0)
    for y in (4, 8):
        _cyl(k, TX, TZ, 4, y, y, "white_concrete", hollow=True, thick=1.2)
    k.fill(TX - 5, DH, TZ - 5, TX + 5, DH, TZ + 5, 0)
    _cyl(k, TX, TZ, 5, DH, DH, "smooth_stone")
    _cyl(k, TX, TZ, 5, DH + 1, DH + 1, "iron_bars", hollow=True, thick=1.0)
    k.box(TX - 2, DH + 1, TZ - 2, TX + 2, DH + 3, TZ + 2, "white_concrete", roof="blue_terracotta")
    k.door(TX - 2, TZ - 2, TX + 2, TZ + 2, "s", w=1, h=2); k.door(TX - 2, TZ - 2, TX + 2, TZ + 2, "n", w=1, h=2)
    k.ladder(TX + 3, TZ, 1, DH, "w")                    # ladder up the inside of the shaft, out through the deck
    k.air(TX - 1, 1, TZ - 4, TX + 1, 3, TZ - 3)          # base door (north) onto the causeway
    k.fill(TX - 1, 0, TZ - 13, TX + 1, 0, TZ - 4, "polished_andesite")   # causeway from the north shore
    k.fill(TX - 2, 1, TZ - 12, TX - 2, 1, TZ - 5, "andesite_wall"); k.fill(TX + 2, 1, TZ - 12, TX + 2, 1, TZ - 5, "andesite_wall")
    k.fill(TX - 1, DH, TZ + 5, TX + 1, DH, DZ1 - 1, "smooth_stone")
    k.fill(TX - 2, DH + 1, TZ + 5, TX - 2, DH + 1, DZ1 - 1, "iron_bars"); k.fill(TX + 2, DH + 1, TZ + 5, TX + 2, DH + 1, DZ1 - 1, "iron_bars")
    k.air(TX - 1, DH + 1, DZ1, TX + 1, DH + 1, DZ1)
    for z in (TZ + 9, DZ1 - 3):
        k.fill(TX - 1, 0, z, TX - 1, DH - 1, z, "light_gray_concrete"); k.fill(TX + 1, 0, z, TX + 1, DH - 1, z, "light_gray_concrete")
    # --- A: boathouse dock (west reservoir shore)
    k.paint(17, 31, 38, 47, "gravel")
    k.house(4, 28, 13, 42, 1, "spruce_planks", "spruce_planks", doors=("e", "n"), pitched="spruce_stairs", fh=5)
    k.door(4, 28, 13, 42, "e", w=4, h=4, at=36)
    for bx, bz in ((19, 33), (33, 44)):              # boats on trailers
        k.fill(bx, 1, bz, bx + 4, 1, bz + 1, "gray_concrete")
        k.fill(bx, 2, bz, bx + 4, 2, bz + 1, "white_concrete"); k.set(bx + 4, 2, bz, k.b("quartz_stairs", facing="west"))
    k.fill(30, 1, 33, 32, 2, 33, "spruce_planks")
    k.fill(18, 1, 41, 18, 2, 43, "spruce_planks")
    k.reserve(4, 28, 38, 47)
    # --- B: stop-log yard (east reservoir shore): stacked beams, a mobile crane, a site office
    k.paint(90, 30, 112, 46, "gray_concrete")
    for bx, bz, hh in ((92, 31, 3), (92, 44, 2), (108, 39, 3)):
        k.fill(bx, 1, bz, bx + 6, hh, bz + 1, "light_gray_concrete")
        for y in range(1, hh + 1):
            k.fill(bx, y, bz, bx, y, bz + 1, "yellow_concrete")
    k.fill(104, 1, 31, 109, 2, 34, "yellow_concrete")                         # crane carrier
    k.fill(106, 3, 32, 107, 4, 33, "orange_concrete")
    for i in range(6):
        k.set(105 - i, 5 + i, 32, "yellow_concrete")
    k.fill(99, 6, 32, 99, 10, 32, "iron_chain")
    k.box(114, 1, 28, 122, 4, 34, "white_concrete", roof="blue_terracotta")
    k.door(114, 28, 122, 34, "w", w=2); k.windows(114, 28, 122, 34, 2, 1, 3, "glass_pane")
    k.reserve(90, 28, 122, 46)
    # shore props: rocks, reeds, a few trees, lamp posts along the shore path
    for x, z in ((8, 50), (30, 18), (96, 18), (120, 50), (40, 36), (86, 36)):
        if k.empty(x - 2, z - 2, x + 2, z + 2):
            k.rock(x, z, 1, "stone", "mossy_cobblestone")
    for x, z in ((12, 18), (118, 18), (34, 52), (94, 52)):
        if k.empty(x - 2, z - 2, x + 2, z + 2):
            k.tree(x, z, "birch")
    k.flowers(3, 14, n - 4, 56, 0.08, ("short_grass", "fern"))
    # --- downstream: penstocks into the power house
    PX1, PZ1, PX2, PZ2 = 45, 74, 82, 90
    for px in (55, 62, 69):
        for z in range(DZ2 + 1, PZ1):
            y = 9 - int((z - DZ2 - 1) * 7 / (PZ1 - DZ2 - 1))
            k.fill(px, y, z, px + 2, y + 2, z, "iron_block")
        k.fill(px, 1, 69, px + 2, 1, 69, "gray_concrete")
    # power house
    k.box(PX1, 1, PZ1, PX2, 9, PZ2, "white_concrete")
    k.fill(PX1, 10, PZ1, PX2, 10, PZ2, "gray_concrete")
    k.fill(PX1 + 4, 11, PZ1 + 3, PX2 - 4, 13, PZ2 - 3, "white_concrete"); k.fill(PX1 + 4, 14, PZ1 + 3, PX2 - 4, 14, PZ2 - 3, "gray_concrete")
    k.windows(PX1 + 4, PZ1 + 3, PX2 - 4, PZ2 - 3, 12, 1, 2, "glass")
    k.air(PX1 + 5, 10, PZ1 + 4, PX2 - 5, 10, PZ2 - 4)
    _rect_wall(k, PX1, PZ1, PX2, PZ2, 6, 6, "blue_terracotta")
    k.windows(PX1, PZ1, PX2, PZ2, 7, 2, 3, "glass_pane")
    for x in (49, 77):
        k.air(x, 1, PZ1, x + 2, 4, PZ1)
    for x in (50, 62, 74):
        k.air(x, 1, PZ2, x + 2, 4, PZ2)
    k.air(PX1, 1, 80, PX1, 4, 83); k.air(PX2, 1, 80, PX2, 4, 83)
    k.paint(PX1 + 1, PZ1 + 1, PX2 - 1, PZ2 - 1, "smooth_stone")
    for gx in (56, 63, 70):                                          # generators
        gx += 0.5
        _cyl(k, gx, 81.5, 3, 1, 2, "iron_block")
        _cyl(k, gx, 81.5, 3, 3, 3, "orange_concrete")
        _cyl(k, gx, 81.5, 1.6, 4, 4, "red_concrete")
        k.fill(int(gx) - 1, 1, PZ1 + 1, int(gx) + 1, 2, 77, "iron_block")          # penstock inlet
    k.fill(PX1 + 1, 5, PZ2 - 3, PX2 - 1, 5, PZ2 - 1, "polished_andesite")           # mezzanine
    k.fill(PX1 + 1, 6, PZ2 - 4, PX2 - 1, 6, PZ2 - 4, "iron_bars")
    k.air(PX1 + 2, 6, PZ2 - 4, PX1 + 2, 6, PZ2 - 4)
    k.stairs_run(PX1 + 2, 1, PZ2 - 8, "s", 5, "andesite_stairs", fill="white_concrete")
    k.air(63, 6, PZ2 - 4, 64, 6, PZ2 - 4); k.fill(63, 1, PZ2 - 4, 64, 4, PZ2 - 4, 0)
    k.fill(PX1 + 1, 9, 80, PX2 - 1, 9, 80, "yellow_concrete")
    k.reserve(PX1, PZ1 - 6, PX2, PZ2, 1)
    # tailrace pool behind the power house + bridges
    k.paint(PX1, PZ2 + 1, PX2, 99, "stone_bricks")
    k.water(PX1 + 1, PZ2 + 3, PX2 - 1, 98)
    for x in (51, 63, 76):
        _flat_bridge(k, x, PZ2 + 2, x, 99, deck="smooth_stone_slab", rail="andesite_wall")
    k.reserve(PX1, PZ2 + 1, PX2, 99)
    # spillway channel (east) with energy-dissipating teeth and a footbridge
    k.paint(110, 66, 120, 106, "light_gray_concrete")
    k.water(112, 67, 118, 104)
    for x, z in ((113, 90), (116, 90), (114, 94), (117, 94), (113, 98), (116, 98)):
        k.fill(x, 0, z, x, 1, z, "light_gray_concrete")
    _flat_bridge(k, 111, 80, 119, 80, deck="smooth_stone_slab", rail="andesite_wall")
    k.fill(110, 1, 66, 110, 2, 78, "light_gray_concrete"); k.fill(120, 1, 66, 120, 2, 78, "light_gray_concrete")
    k.reserve(109, 66, 121, 106)
    # switchyard (west downstream): pylons, transformers, cables
    k.paint(6, 72, 38, 104, "gravel")
    for px, pz in ((14, 78), (30, 78), (14, 98), (30, 98)):
        _pylon(k, px, pz, 14, 4)
    for x in range(11, 34):
        for z in (78, 98):
            if not k.a[x, 13, z]:
                k.set(x, 13, z, k.b("iron_chain", axis="x"))
    for tx, tz in ((10, 86), (20, 87), (30, 86)):
        k.fill(tx, 1, tz, tx + 3, 3, tz + 2, "green_terracotta")
        k.fill(tx - 1, 1, tz, tx - 1, 2, tz + 2, "iron_bars")
        k.set(tx + 1, 4, tz + 1, "lightning_rod"); k.set(tx + 2, 4, tz + 1, "lightning_rod")
    k.fence(5, 71, 39, 71, "iron_bars", gaps=(6, 22)); k.fence(39, 71, 39, 105, "iron_bars", gaps=(8, 20, 30))
    k.reserve(5, 71, 39, 105)
    # downstream props: parked service trucks, barriers, lamps
    k.truck(88, 98, True, "orange_concrete", "white_concrete"); k.reserve(88, 98, 95, 101)
    k.truck(96, 72, False, "orange_concrete", "white_concrete"); k.reserve(96, 72, 99, 79)
    k.cover_field(8, 40, 100, 108, 112, "gray_concrete", "andesite_wall")
    k.cover_field(7, 84, 68, 108, 98, "gray_concrete", "andesite_wall")
    k.cover_field(6, 4, 14, n - 5, 26, "barrel", "spruce_planks")
    k.cover_field(6, 14, 46, n - 15, 56, "barrel", "stone")
    for x in range(10, n - 10, 18):
        for z in (70, 108):
            if k.empty(x, z, x, z):
                k.lamp(x, z, 5)
    # reservoir side: tree groves, gauge houses, riprap boulders, a fishing pier
    for x, z in ((30, 16), (37, 20), (92, 17), (99, 21), (6, 52), (121, 44)):
        if k.empty(x - 2, z - 2, x + 2, z + 2):
            k.tree(x, z, r.choice(["oak", "birch"]))
    for gx, gz in ((40, 28), (84, 28)):
        k.box(gx, 1, gz, gx + 4, 4, gz + 4, "light_gray_concrete", roof="blue_terracotta")
        k.door(gx, gz, gx + 4, gz + 4, "s", w=1); k.windows(gx, gz, gx + 4, gz + 4, 2, 1, 2)
        k.reserve(gx, gz, gx + 4, gz + 4, 1)
    for x, z in ((50, 54), (78, 54), (24, 54), (104, 54), (56, 16), (72, 18)):
        if k.empty(x - 2, z - 2, x + 2, z + 2):
            k.rock(x, z, 1, "cobblestone", "mossy_cobblestone")
    # downstream south: visitor centre and a car park
    k.house(42, 103, 58, 111, 1, "white_concrete", "blue_terracotta", glass="glass_pane", doors=("n", "s", "e", "w"), fh=5)
    k.paint(66, 102, 86, 111, "black_concrete")
    for x in range(67, 86, 5):
        k.fill(x - 1, 0, 102, x - 1, 0, 105, "white_concrete"); k.fill(x - 1, 0, 108, x - 1, 0, 111, "white_concrete")
    for x, z in ((67, 102), (77, 103), (72, 108), (82, 108)):
        k.car(x, z, False, r.choice(["red_concrete", "white_concrete", "blue_concrete", "black_concrete"]))
    k.reserve(66, 102, 86, 111)
    return {"site": {"a": (27, 39), "b": (100, 38)}, "accent": "yellow_concrete"}


# ====================================================================== 5. vault
def _armoured(k, x, z, along_x=True):
    """Armoured cash truck (8 x 3, 3 high): black cab, grey armoured box with a yellow stripe."""
    if along_x:
        k.fill(x, 1, z, x + 1, 2, z + 2, "black_concrete"); k.fill(x, 2, z, x, 2, z + 2, "black_stained_glass")
        k.fill(x + 2, 1, z, x + 7, 3, z + 2, "gray_concrete"); k.fill(x + 2, 2, z, x + 7, 2, z + 2, "yellow_concrete")
        k.fill(x + 3, 2, z, x + 6, 2, z + 2, "gray_concrete")
        k.reserve(x, z, x + 7, z + 2, 1)
    else:
        k.fill(x, 1, z, x + 2, 2, z + 1, "black_concrete"); k.fill(x, 2, z, x + 2, 2, z, "black_stained_glass")
        k.fill(x, 1, z + 2, x + 2, 3, z + 7, "gray_concrete"); k.fill(x, 2, z + 2, x + 2, 2, z + 7, "yellow_concrete")
        k.fill(x, 2, z + 3, x + 2, 2, z + 6, "gray_concrete")
        k.reserve(x, z, x + 2, z + 7, 1)


@design("vault")
def vault(k):
    """Financial district: a grand quartz bank (columned portico, pediment, glass skylight dome) whose marble lobby
    with teller counters leads through a giant round vault door (swung open) into a gold-filled vault (A, also reached
    through a blasted hole from the west alley); armoured trucks in the loading bay (B); a fountain plaza in front;
    office blocks, a round glass tower and a two-level car park on the attackers' side."""
    n, r = k.n, k.r
    k.ground("gray_concrete", ["light_gray_concrete"], patches=10, rmin=1, rmax=2)
    k.border(7, "quartz_bricks", "smooth_quartz")
    # --- streets and sidewalks
    k.paint(2, 13, n - 3, 15, "smooth_stone")                          # north sidewalk
    k.paint(2, 49, n - 3, 55, "smooth_stone"); k.paint(2, 52, n - 3, 55, "gray_concrete")
    k.paint(2, 79, n - 3, 85, "gray_concrete")                         # main avenue
    for x in range(4, n - 4, 6):
        k.fill(x, 0, 82, x + 2, 0, 82, "yellow_concrete")
    for x1, x2 in ((25, 31), (97, 103)):                              # cross streets
        k.paint(x1, 49, x2, 112, "gray_concrete")
        for z in range(52, 112, 6):
            k.fill((x1 + x2) // 2, 0, z, (x1 + x2) // 2, 0, z + 2, "white_concrete")
    for x1, z1 in ((25, 79), (97, 79), (25, 52), (97, 52)):           # crosswalk stripes
        for i in range(0, 7, 2):
            k.fill(x1 - 3, 0, z1 + i, x1 - 1, 0, z1 + i, "white_concrete")
    # --- the bank
    BX1, BZ1, BX2, BZ2 = 14, 16, 80, 48
    k.box(BX1, 1, BZ1, BX2, 10, BZ2, "quartz_bricks")
    k.fill(BX1, 11, BZ1, BX2, 11, BZ2, "smooth_quartz")
    k.fill(BX1, 12, BZ1, BX2, 12, BZ2, "smooth_quartz"); k.air(BX1 + 1, 12, BZ1 + 1, BX2 - 1, 12, BZ2 - 1)
    _rect_wall(k, BX1, BZ1, BX2, BZ2, 1, 1, "smooth_quartz")
    k.windows(BX1, BZ1, BX2, BZ2, 3, 5, 4, "iron_bars")
    k.paint(BX1 + 1, BZ1 + 1, BX2 - 1, BZ2 - 1, "polished_diorite")
    for x in range(30, BX2):
        for z in range(27, BZ2):
            if (x // 3 + z // 3) % 2:
                k.set(x, 0, z, "polished_andesite")
    # vault wall (thick, dark) and office partition
    k.fill(28, 1, BZ1 + 1, 29, 10, BZ2 - 1, "polished_deepslate")
    k.fill(30, 1, 26, BX2 - 1, 10, 26, "quartz_bricks")
    for x in (36, 54, 72):
        k.air(x, 1, 26, x + 2, 3, 26)
    # vault room: dark floor, deposit-box walls, gold pallets
    k.paint(BX1 + 1, BZ1 + 1, 27, BZ2 - 1, "polished_blackstone")
    for z in range(BZ1 + 1, BZ2):
        for x in (BX1 + 1,):
            k.fill(x, 1, z, x, 5, z, "iron_block" if z % 2 else "light_gray_concrete")
    k.fill(BX1 + 1, 1, BZ1 + 1, 27, 5, BZ1 + 1, "iron_block")
    for x, z in ((17, 20), (24, 20), (17, 44), (24, 44), (17, 32), (25, 28)):
        k.fill(x, 1, z, x + 1, 1, z + 1, "gold_block")
        if r.random() < 0.6:
            k.fill(x, 2, z, x + 1, 2, z, "gold_block")
    k.fill(BX1 + 1, 10, BZ1 + 1, 27, 10, BZ2 - 1, "polished_deepslate")
    # the round vault door: hole in the vault wall, the open door swung into the lobby
    VY, VZ, VR = 4, 37, 3.4
    for y in range(1, 9):
        for z in range(VZ - 5, VZ + 6):
            d = math.hypot(y - VY, z - VZ)
            if d <= VR:
                k.air(28, y, z, 29, y, z)
            elif d <= VR + 1.3 and y >= 2:
                k.set(30, y, z, "iron_block"); k.set(27, y, z, "iron_block")
    for y in range(1, 9):                                              # the door disc, open (in the z = 33 plane)
        for x in range(30, 38):
            d = math.hypot(x - 33.5, y - VY)
            if d <= VR + 0.4:
                k.set(x, y, 32, "iron_block")
                k.set(x, y, 33, "polished_blackstone" if d > VR - 0.6 else "iron_block")
    k.fill(33, 3, 34, 34, 5, 34, "gold_block")                             # the door's wheel
    k.fill(30, 1, 31, 30, 7, 31, "polished_blackstone")                   # hinge
    # lobby: two rows of pillars, teller counters with bars, a skylight dome
    for x in range(36, 79, 8):
        for z in (34, 43):
            k.fill(x, 1, z, x, 10, z, "quartz_pillar")
    for x1, x2 in ((34, 46), (52, 64), (68, 77)):
        k.fill(x1, 1, 29, x2, 1, 29, "polished_diorite"); k.fill(x1, 2, 29, x2, 2, 29, "iron_bars")
        k.fill(x1, 1, 28, x2, 1, 28, "dark_oak_planks")
    k.fill(40, 1, 38, 42, 1, 39, "polished_diorite"); k.fill(64, 1, 38, 66, 1, 39, "polished_diorite")   # writing desks
    k.fill(46, 11, 31, 64, 11, 44, "glass")
    _shell(k, 55, 37.5, 8, 11, "glass", thick=1.2, squash=0.7, frame="smooth_quartz", ribs=12)
    k.set(55, 17, 37, "gold_block")
    # back offices: cubicles
    for x in range(33, 79, 6):
        k.fill(x, 1, 18, x, 2, 23, "white_concrete")
        k.set(x + 2, 1, 20, "dark_oak_planks"); k.set(x + 2, 1, 22, "dark_oak_planks")
    # doors: facade (3), staff doors north (2), east doors to the loading bay (2), the blasted hole (west)
    for x, w in ((36, 3), (45, 5), (56, 3)):
        k.air(x, 1, BZ2, x + w - 1, 6 if w == 5 else 4, BZ2)
    for x in (40, 62):
        k.air(x, 1, BZ1, x + 1, 3, BZ1)
    for z in (30, 40):
        k.air(BX2, 1, z, BX2, 3, z + 2)
    k.air(BX1, 1, 35, BX1, 3, 39); k.air(BX1, 4, 36, BX1, 4, 38)
    k.air(BX1 + 1, 1, 36, BX1 + 1, 3, 38)
    for x, z in ((11, 33), (12, 40), (10, 37), (12, 36)):
        k.set(x, 1, z, r.choice(["cobblestone", "andesite", "quartz_bricks"]))
    k.set(12, 2, 40, "quartz_bricks")
    k.door(BX1, BZ1, 27, BZ2, "n", w=2)                                 # vault service door (defenders)
    k.reserve(BX1, BZ1, BX2, BZ2, 1)
    # portico: slab floor, columns, entablature, pediment
    k.fill(30, 1, 49, 64, 1, 51, "smooth_quartz_slab")
    for x in range(31, 65, 3):
        k.fill(x, 1, 50, x, 10, 50, "quartz_pillar")
        k.set(x, 2, 50, "quartz_pillar")
    k.fill(30, 11, 48, 64, 11, 51, "smooth_quartz")
    for i in range(6):
        k.fill(31 + 3 * i, 12 + i, 49, 63 - 3 * i, 12 + i, 51, "smooth_quartz" if i < 5 else "gold_block")
    k.fill(44, 13, 51, 50, 14, 51, "gold_block")
    k.reserve(30, 48, 64, 52)
    for px, pz in ((BX1, BZ1), (BX2 - 6, BZ1), (BX1, BZ2 - 6), (BX2 - 6, BZ2 - 6)):   # corner pavilions, copper caps
        k.fill(px, 11, pz, px + 6, 14, pz + 6, "quartz_bricks")
        k.fill(px, 14, pz, px + 6, 14, pz + 6, "smooth_quartz")
        k.fill(px + 1, 15, pz + 1, px + 5, 15, pz + 5, "waxed_oxidized_copper")
        k.fill(px + 2, 16, pz + 2, px + 4, 16, pz + 4, "waxed_oxidized_copper"); k.set(px + 3, 17, pz + 3, "gold_block")
        for i in range(px + 1, px + 6, 2):
            k.set(i, 12, pz, "iron_bars"); k.set(i, 12, pz + 6, "iron_bars"); k.set(px, 12, pz + i - px, "iron_bars"); k.set(px + 6, 12, pz + i - px, "iron_bars")
    for x in range(BX1 + 7, BX2 - 6, 2):                                  # balustrade
        k.set(x, 12, BZ1, "quartz_pillar"); k.set(x, 12, BZ2, "quartz_pillar")
    k.fill(98, 1, 92, 100, 3, 102, "white_concrete"); k.fill(98, 2, 92, 100, 2, 102, "light_blue_stained_glass")   # bus
    k.fill(98, 1, 92, 100, 3, 92, "orange_concrete")
    k.fill(26, 1, 66, 30, 1, 66, "smooth_stone"); k.fill(26, 2, 66, 30, 2, 66, "smooth_stone_slab")             # barriers
    k.fill(98, 1, 72, 102, 1, 72, "smooth_stone"); k.fill(98, 2, 72, 102, 2, 72, "smooth_stone_slab")
    # --- B: loading bay (east): dock, armoured trucks, cash pallets, guard booth
    k.paint(81, 17, 123, 47, "gray_concrete")
    k.fill(81, 1, 18, 84, 1, 46, "smooth_stone_slab")
    for z in range(18, 47, 6):
        k.fill(84, 0, z, 84, 0, z, "yellow_concrete")
    for x in range(88, 121, 7):
        k.fill(x, 0, 18, x, 0, 23, "white_concrete"); k.fill(x, 0, 42, x, 0, 46, "white_concrete")
    _armoured(k, 89, 19); _armoured(k, 108, 42); _armoured(k, 117, 20, False); _armoured(k, 96, 40, True)
    for x, z in ((92, 30), (110, 31)):
        k.fill(x, 1, z, x + 1, 1, z + 1, "spruce_slab"); k.fill(x, 1, z, x + 1, 2, z, "green_wool"); k.set(x + 1, 1, z + 1, "lime_wool")
    k.box(117, 1, 33, 122, 3, 37, "white_concrete", roof="smooth_quartz")
    k.windows(117, 33, 122, 37, 2, 1, 2, "glass_pane"); k.door(117, 33, 122, 37, "w", w=1)
    k.fill(86, 1, 48, 95, 1, 48, "iron_bars"); k.fill(105, 1, 48, 122, 1, 48, "iron_bars")
    k.fill(86, 2, 48, 95, 2, 48, "iron_bars"); k.fill(105, 2, 48, 122, 2, 48, "iron_bars")
    k.reserve(81, 17, 123, 47)
    # west alley next to the vault: dumpsters, AC units
    for x, z in ((4, 20), (8, 26), (3, 44)):
        k.fill(x, 1, z, x + 2, 2, z + 1, "green_concrete")
    for x, z in ((10, 18), (11, 30)):
        k.fill(x, 1, z, x + 1, 2, z + 1, "light_gray_concrete")
    # --- fountain plaza (between the bank and the avenue)
    PX1, PZ1, PX2, PZ2 = 34, 56, 94, 78
    k.paint(PX1, PZ1, PX2, PZ2, "polished_andesite")
    _rect_wall(k, PX1, PZ1, PX2, PZ2, 0, 0, "smooth_quartz")
    for x in range(PX1, PX2 + 1):
        for z in range(PZ1, PZ2 + 1):
            if math.hypot(x - 64, z - 67) < 11 and (x + z) % 3 == 0:
                k.set(x, 0, z, "polished_diorite")
    FX, FZ = 64, 67
    _cyl(k, FX, FZ, 6, 1, 1, "smooth_quartz")
    _cyl(k, FX, FZ, 5, 1, 1, "water")
    _cyl(k, FX, FZ, 1, 1, 5, "quartz_pillar"); k.fill(FX - 1, 4, FZ - 1, FX + 1, 4, FZ + 1, "smooth_quartz")
    k.set(FX, 6, FZ, "gold_block")
    for px, pz in ((42, 60), (86, 60), (42, 74), (86, 74)):              # tree planters
        k.fill(px - 1, 1, pz - 1, px + 1, 1, pz + 1, "smooth_quartz"); k.set(px, 1, pz, "grass_block")
        k.tree(px, pz, "oak", 5)
        k.fill(px, 1, pz, px, 5, pz, "oak_log"); k.set(px, 1, pz, "grass_block")
        k.fill(px, 2, pz, px, 5, pz, "oak_log")
    for x, z, ax in ((52, 58, True), (74, 58, True), (52, 76, True), (74, 76, True), (36, 66, False), (91, 66, False)):
        k.bench(x, z, ax, "dark_oak_stairs")
    k.fill(46, 1, 64, 48, 2, 64, "polished_diorite"); k.fill(80, 1, 70, 82, 2, 70, "polished_diorite")   # plinths
    k.fill(46, 3, 64, 48, 3, 64, "gold_block"); k.fill(80, 3, 70, 82, 3, 70, "gold_block")
    k.reserve(PX1, PZ1, PX2, PZ2)
    for x in range(36, 93, 8):
        k.lamp(x, 54, 5, "iron_bars") if k.empty(x, 54, x, 54) else None
    # --- attackers' side: offices west, round glass tower + car park east, surface parking in the middle
    k.house(3, 58, 21, 76, 2, "white_concrete", "gray_concrete", band="light_gray_concrete", glass="light_blue_stained_glass",
            doors=("n", "s", "e"), fh=5)
    k.house(3, 88, 22, 108, 3, "light_gray_concrete", "gray_concrete", band="cyan_terracotta", glass="light_blue_stained_glass",
            doors=("n", "e", "s"), fh=5)
    k.door(3, 88, 22, 108, "e", w=2, at=100)
    # round glass office tower
    TX, TZ, TR = 113, 66, 8
    _cyl(k, TX, TZ, TR, 1, 16, "light_blue_stained_glass", hollow=True, thick=1.2)
    for y in (1, 5, 10, 15, 16):
        _cyl(k, TX, TZ, TR, y, y, "white_concrete", hollow=True, thick=1.2)
    _cyl(k, TX, TZ, TR - 0.5, 5, 5, "smooth_stone"); _cyl(k, TX, TZ, TR - 0.5, 10, 10, "smooth_stone")
    _cyl(k, TX, TZ, TR, 17, 17, "white_concrete")
    _cyl(k, TX, TZ, 2, 1, 16, "gray_concrete")                         # core
    for ang in (0, 90, 180, 270):
        x, z = int(round(TX + TR * math.cos(math.radians(ang)))), int(round(TZ + TR * math.sin(math.radians(ang))))
        k.air(x - 1, 1, z - 1, x + 1, 3, z + 1)
    for y0 in (1, 6):                                                  # stairs to the upper floors
        k.stairs_run(TX - 6, y0, TZ + 2, "n", 5, "smooth_quartz_stairs", fill="white_concrete")
        k.air(TX - 6, y0 + 4, TZ - 2, TX - 6, y0 + 4, TZ + 1)
    for x, z in ((TX + 4, TZ - 3), (TX + 3, TZ + 4)):
        k.fill(x, 1, z, x + 1, 1, z, "dark_oak_planks")
    k.reserve(TX - TR - 1, TZ - TR - 1, TX + TR + 1, TZ + TR + 1)
    # two-level car park (south-east)
    GX1, GZ1, GX2, GZ2 = 106, 89, 123, 110
    k.fill(GX1, 5, GZ1, GX2, 5, GZ2, "smooth_stone")
    k.fill(GX1, 6, GZ1, GX2, 6, GZ1, "andesite_wall"); k.fill(GX1, 6, GZ2, GX2, 6, GZ2, "andesite_wall")
    k.fill(GX2, 6, GZ1, GX2, 6, GZ2, "andesite_wall")
    for x in range(GX1, GX2 + 1, 6):
        for z in range(GZ1, GZ2 + 1, 7):
            k.fill(x, 1, z, x, 4, z, "light_gray_concrete")
    k.air(GX1 + 1, 5, GZ1 + 1, GX1 + 2, 5, GZ1 + 6)
    for i in range(2):
        k.stairs_run(GX1 + 1 + i, 1, GZ1 + 1, "s", 5, "stone_stairs", fill="smooth_stone")
    k.fill(GX1 + 1, 5, GZ1 + 6, GX1 + 2, 5, GZ1 + 6, "smooth_stone")
    for x, z in ((GX1 + 5, GZ1 + 3), (GX1 + 11, GZ1 + 9), (GX1 + 5, GZ1 + 15)):
        k.car(x, z, True, r.choice(["red_concrete", "white_concrete", "black_concrete"]))
    for x, z in ((GX1 + 6, GZ1 + 2), (GX1 + 12, GZ1 + 14)):
        k.fill(x, 6, z, x + 3, 6, z + 1, r.choice(["blue_concrete", "white_concrete"])); k.fill(x + 1, 7, z, x + 2, 7, z + 1, "black_stained_glass")
    k.reserve(GX1, GZ1, GX2, GZ2, 1)
    # surface parking (middle south) + kiosk + bus shelter
    k.paint(36, 88, 92, 109, "black_concrete")
    for x in range(38, 92, 5):
        k.fill(x, 0, 88, x, 0, 92, "white_concrete"); k.fill(x, 0, 101, x, 0, 105, "white_concrete")
    for x in range(39, 90, 5):
        if r.random() < 0.7:
            k.car(x, 88 + r.randint(0, 1), False, r.choice(["red_concrete", "white_concrete", "blue_concrete", "black_concrete", "light_gray_concrete"]))
        if r.random() < 0.6:
            k.car(x, 101 + r.randint(0, 1), False, r.choice(["red_concrete", "white_concrete", "yellow_concrete", "black_concrete"]))
    k.fill(36, 1, 96, 92, 1, 96, "smooth_stone_slab")
    for x in range(40, 90, 12):
        k.fill(x, 1, 96, x + 2, 1, 96, "grass_block"); k.set(x + 1, 2, 96, "oak_leaves")
    k.box(62, 1, 94, 66, 3, 98, "red_terracotta", roof="smooth_stone_slab"); k.door(62, 94, 66, 98, "s", w=1); k.door(62, 94, 66, 98, "n", w=1)
    k.reserve(36, 88, 92, 109)
    k.fill(32, 1, 86, 36, 3, 86, "light_blue_stained_glass"); k.fill(32, 4, 85, 36, 4, 87, "smooth_stone_slab")   # bus shelter
    k.truck(40, 80, True, "white_concrete", "light_gray_concrete"); k.truck(78, 83, True, "blue_concrete", "white_concrete")
    k.car(12, 80, True, "black_concrete"); k.car(110, 81, True, "red_concrete"); k.car(55, 53, True, "white_concrete")
    k.car(99, 60, False, "yellow_concrete"); k.car(27, 92, False, "white_concrete")
    k.cover_field(6, 4, 16, 12, 47, "barrel", "light_gray_concrete", pad=1)
    for x in range(8, n - 8, 14):
        for z in (14, 112):
            if k.empty(x, z, x, z):
                k.lamp(x, z, 5)
    return {"site": {"a": (21, 32), "b": (102, 32)}, "accent": "gold_block"}


# ====================================================================== 6. glasshouse
def _glass_gable(k, x1, z1, x2, z2, y, glass="glass", frame="white_concrete", every=4):
    """Stepped glass gable roof (ridge along x) from height y, white rafters every `every` blocks."""
    w = z2 - z1
    for i in range((w + 2) // 2):
        yy = y + i
        za, zb = z1 + i, z2 - i
        if za > zb:
            break
        k.fill(x1, yy, za, x2, yy, za, glass); k.fill(x1, yy, zb, x2, yy, zb, glass)
        for x in range(x1, x2 + 1, every):
            k.set(x, yy, za, frame); k.set(x, yy, zb, frame)
        k.fill(x1, yy, za, x1, yy, zb, glass); k.fill(x2, yy, za, x2, yy, zb, glass)
        k.air(x1 + 1, yy, za + 1, x2 - 1, yy, zb - 1)
        if za >= zb - 1:
            k.fill(x1, yy, za, x2, yy, zb, frame)


def _glass_barrel(k, x1, z1, x2, z2, y0, glass="glass", frame="white_concrete", every=4):
    """Half-cylinder glass vault (axis along x) springing at y0."""
    zc, R = (z1 + z2) / 2, (z2 - z1) / 2
    for z in range(z1, z2 + 1):
        hgt = math.sqrt(max(R * R - (z - zc) ** 2, 0))
        top = y0 + int(round(hgt * 0.9))
        inner = y0 + int(round(math.sqrt(max((R - 1.2) ** 2 - (z - zc) ** 2, 0)) * 0.9)) if abs(z - zc) < R - 1.2 else y0 - 1
        for yy in range(max(inner + 1, y0), top + 1):
            k.fill(x1, yy, z, x2, yy, z, glass)
            for x in range(x1, x2 + 1, every):
                k.set(x, yy, z, frame)
        # end walls (glass) under the vault
        k.fill(x1, y0, z, x1, top, z, glass); k.fill(x2, y0, z, x2, top, z, glass)


def _greenhouse(k, x1, z1, x2, z2, h=5, roof="gable", doors=(("s", 4), ("n", 4)), base="white_concrete", glass="glass"):
    """Walk-in glass greenhouse: a 1-high white base, glass walls with white posts, a glass roof."""
    k.fill(x1, 1, z1, x2, h, z2, glass)
    k.air(x1 + 1, 1, z1 + 1, x2 - 1, h, z2 - 1)
    _rect_wall(k, x1, z1, x2, z2, 1, 1, base)
    for x in range(x1, x2 + 1, 4):
        k.fill(x, 1, z1, x, h, z1, base); k.fill(x, 1, z2, x, h, z2, base)
    for z in range(z1, z2 + 1, 4):
        k.fill(x1, 1, z, x1, h, z, base); k.fill(x2, 1, z, x2, h, z, base)
    _rect_wall(k, x1, z1, x2, z2, h, h, base)
    if roof == "gable":
        _glass_gable(k, x1, z1, x2, z2, h + 1, glass, base)
    else:
        _glass_barrel(k, x1, z1, x2, z2, h + 1, glass, base)
    for side, w in doors:
        k.door(x1, z1, x2, z2, side, w=w, h=3)
    k.reserve(x1, z1, x2, z2, 1)


def _bed(k, x1, z1, x2, z2, plants=("fern", "short_grass", "poppy", "allium", "blue_orchid", "oxeye_daisy"), chance=0.55,
         rim="mud_bricks", soil="grass_block"):
    """Raised planter bed (1 high): a rim with soil inside and plants on top."""
    k.fill(x1, 1, z1, x2, 1, z2, rim)
    if x2 - x1 >= 2 and z2 - z1 >= 2:
        k.fill(x1 + 1, 1, z1 + 1, x2 - 1, 1, z2 - 1, soil)
        for x in range(x1 + 1, x2):
            for z in range(z1 + 1, z2):
                if k.r.random() < chance and not k.a[x, 2, z]:
                    k.set(x, 2, z, k.r.choice(plants))


@design("glasshouse")
def glasshouse(k):
    """Botanical glasshouses: a huge glass-and-white-frame conservatory dome in the middle (tiered fountain, planted
    beds, a raised ring gallery), a gabled fern house (A) and a barrel-vaulted palm house (B) on the defenders' side,
    a long cactus house and an orchid dome on the attackers' side; outside, gravel paths, a rose garden with a
    gazebo and a clipped hedge parterre. Glass stops bullets: see-through cover everywhere."""
    n, r = k.n, k.r
    k.ground("grass_block", ["moss_block"], patches=12, rmin=2, rmax=3)
    k.border(4, "stone_bricks", "mossy_stone_bricks")
    k.fill(0, 5, 0, n - 1, 5, 0, "oak_leaves"); k.fill(0, 5, n - 1, n - 1, 5, n - 1, "oak_leaves")
    k.fill(0, 5, 0, 0, 5, n - 1, "oak_leaves"); k.fill(n - 1, 5, 0, n - 1, 5, n - 1, "oak_leaves")
    # --- gravel paths: a ring round the dome, the main cross, side walks
    DX, DZ, DR = 64, 63, 16
    k.ring(DX, DZ, DR + 1, DR + 4, 0, 0, "gravel")
    k.paint(62, 13, 66, n - 14, "gravel"); k.paint(4, 61, n - 5, 65, "gravel")
    for x1 in (5, 120):
        k.paint(x1, 13, x1 + 2, n - 14, "gravel")
    for z1 in (13, n - 15):
        k.paint(4, z1, n - 5, z1 + 1, "gravel")
    k.paint(4, 49, n - 5, 50, "gravel"); k.paint(4, 76, n - 5, 77, "gravel")
    # --- the conservatory dome
    k.disc(DX, DZ, DR, 0, "polished_andesite")
    _shell(k, DX, DZ, DR, 1, "glass", thick=1.3, squash=0.85, frame="white_concrete", ribs=16)
    _cyl(k, DX, DZ, DR, 1, 1, "white_concrete", hollow=True, thick=1.3)
    for dx, dz in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        if dz:
            k.air(DX - 2, 1, DZ + dz * (DR - 3), DX + 2, 4, DZ + dz * (DR + 1))
            k.fill(DX - 3, 5, DZ + dz * (DR - 1), DX + 3, 5, DZ + dz * (DR - 1), "white_concrete")
        else:
            k.air(DX + dx * (DR - 3), 1, DZ - 2, DX + dx * (DR + 1), 4, DZ + 2)
            k.fill(DX + dx * (DR - 1), 5, DZ - 3, DX + dx * (DR - 1), 5, DZ + 3, "white_concrete")
    # tiered fountain
    _cyl(k, DX, DZ, 5, 1, 1, "smooth_quartz"); _cyl(k, DX, DZ, 4, 1, 1, "water")
    _cyl(k, DX, DZ, 2, 1, 2, "smooth_quartz"); _cyl(k, DX, DZ, 2.4, 3, 3, "smooth_quartz"); _cyl(k, DX, DZ, 1.4, 3, 3, "water")
    k.fill(DX, 3, DZ, DX, 5, DZ, "quartz_pillar"); k.set(DX, 6, DZ, "sea_lantern")
    # beds in 4 quadrants (leave the cross paths), small flowering trees
    for qx, qz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        x1, x2 = sorted((DX + qx * 4, DX + qx * 9)); z1, z2 = sorted((DZ + qz * 4, DZ + qz * 9))
        _bed(k, x1, z1, x2, z2)
        k.tree(DX + qx * 7, DZ + qz * 7, "azalea", 4)
    # raised ring gallery inside (y 5) on posts, two stairs
    _cyl(k, DX, DZ, 13.4, 5, 5, "white_concrete", hollow=True, thick=2.2)
    _cyl(k, DX, DZ, 11.4, 6, 6, "birch_fence", hollow=True, thick=1.0)
    for ang in range(0, 360, 30):
        px, pz = int(round(DX + 12.3 * math.cos(math.radians(ang + 15)))), int(round(DZ + 12.3 * math.sin(math.radians(ang + 15))))
        k.fill(px, 1, pz, px, 4, pz, "white_concrete")
    k.stairs_run(DX - 13, 1, DZ - 4, "n", 5, "quartz_stairs", fill="white_concrete")
    k.stairs_run(DX + 13, 1, DZ + 4, "s", 5, "quartz_stairs", fill="white_concrete")
    k.air(DX - 13, 6, DZ - 9, DX - 13, 6, DZ - 7); k.air(DX + 13, 6, DZ + 7, DX + 13, 6, DZ + 9)
    k.reserve(DX - DR - 1, DZ - DR - 1, DX + DR + 1, DZ + DR + 1)
    # --- A: fern house (west, gabled): beds along the walls, an open middle
    AX1, AZ1, AX2, AZ2 = 9, 20, 42, 44
    k.paint(AX1 + 1, AZ1 + 1, AX2 - 1, AZ2 - 1, "coarse_dirt")
    _greenhouse(k, AX1, AZ1, AX2, AZ2, 5, "gable", doors=(("s", 4), ("n", 3), ("e", 3), ("w", 3)))
    k.door(AX1, AZ1, AX2, AZ2, "s", w=3, at=AX1 + 4); k.door(AX1, AZ1, AX2, AZ2, "s", w=3, at=AX2 - 6)
    ferns = ("fern", "fern", "short_grass", "fern", "lily_of_the_valley")
    for x1 in (AX1 + 2, AX1 + 13, AX1 + 23):
        _bed(k, x1, AZ1 + 2, x1 + 7, AZ1 + 4, ferns, 0.7, soil="podzol")
        _bed(k, x1, AZ2 - 4, x1 + 7, AZ2 - 2, ferns, 0.7, soil="podzol")
    _bed(k, AX1 + 2, AZ1 + 8, AX1 + 4, AZ2 - 8, ferns, 0.7, soil="podzol")
    _bed(k, AX2 - 4, AZ1 + 8, AX2 - 2, AZ2 - 8, ferns, 0.7, soil="podzol")
    k.tree(AX1 + 9, AZ1 + 12, "jungle", 5); k.tree(AX2 - 9, AZ2 - 12, "jungle", 5)
    k.fill(AX1 + 15, 1, AZ1 + 14, AX1 + 17, 1, AZ1 + 14, "mud_bricks")
    # --- B: palm house (east, barrel vault)
    BX1, BZ1, BX2, BZ2 = 86, 20, 119, 44
    k.paint(BX1 + 1, BZ1 + 1, BX2 - 1, BZ2 - 1, "sand")
    for x, z in ((BX1 + 4, BZ1 + 4), (BX2 - 4, BZ1 + 4), (BX1 + 4, BZ2 - 4), (BX2 - 4, BZ2 - 4)):
        k.disc(x, z, 1, 0, "grass_block")
    _greenhouse(k, BX1, BZ1, BX2, BZ2, 4, "barrel", doors=(("s", 4), ("n", 3), ("e", 3), ("w", 3)))
    k.door(BX1, BZ1, BX2, BZ2, "s", w=3, at=BX1 + 5); k.door(BX1, BZ1, BX2, BZ2, "s", w=3, at=BX2 - 7)
    for x, z in ((BX1 + 4, BZ1 + 4), (BX2 - 4, BZ1 + 4), (BX1 + 4, BZ2 - 4), (BX2 - 4, BZ2 - 4)):
        _palm(k, x, z, 8)
    for x1 in (BX1 + 9, BX1 + 20):
        _bed(k, x1, BZ1 + 2, x1 + 4, BZ1 + 4, ("fern", "short_grass", "orange_tulip", "red_tulip"), 0.6)
        _bed(k, x1, BZ2 - 4, x1 + 4, BZ2 - 2, ("fern", "short_grass", "orange_tulip", "red_tulip"), 0.6)
    k.fill(BX1 + 2, 1, BZ1 + 11, BX1 + 2, 1, BZ1 + 13, "mud_bricks"); k.fill(BX2 - 2, 1, BZ1 + 11, BX2 - 2, 1, BZ1 + 13, "mud_bricks")
    # --- rose garden with a gazebo (defenders' middle, north of the dome)
    for x1, z1 in ((46, 18), (70, 18), (46, 34), (70, 34)):
        _bed(k, x1, z1, x1 + 10, z1 + 8, ("rose_bush", "poppy", "red_tulip", "pink_tulip", "peony"), 0.0)
        for x in range(x1 + 1, x1 + 10):
            for z in range(z1 + 1, z1 + 8):
                if r.random() < 0.5:
                    k.set(x, 2, z, r.choice(["poppy", "red_tulip", "pink_tulip", "white_tulip", "allium"]))
    for z in (24, 38):
        k.fill(60, 1, z, 60, 3, z, "birch_fence"); k.fill(68, 1, z, 68, 3, z, "birch_fence")
        k.fill(60, 4, z, 68, 4, z, "flowering_azalea_leaves")
    GZX, GZZ = 64, 31                                    # gazebo
    k.disc(GZX, GZZ, 4, 0, "polished_andesite")
    for ang in range(0, 360, 60):
        px, pz = int(round(GZX + 3.4 * math.cos(math.radians(ang)))), int(round(GZZ + 3.4 * math.sin(math.radians(ang))))
        k.fill(px, 1, pz, px, 4, pz, "white_concrete")
    k.disc(GZX, GZZ, 4, 5, "white_concrete"); k.disc(GZX, GZZ, 2, 6, "white_concrete"); k.set(GZX, 7, GZZ, "white_concrete")
    k.reserve(44, 16, 84, 44)
    # --- attackers' side: long cactus house (west, along z) and orchid dome (east)
    CX1, CZ1, CX2, CZ2 = 12, 82, 34, 108
    k.paint(CX1 + 1, CZ1 + 1, CX2 - 1, CZ2 - 1, "sand")
    _greenhouse(k, CX1, CZ1, CX2, CZ2, 4, "gable", doors=(("n", 4), ("s", 4), ("e", 3), ("w", 3)))
    for x, z in ((15, 86), (20, 92), (28, 88), (16, 100), (25, 103), (30, 97)):
        k.fill(x - 1, 1, z - 1, x + 1, 1, z + 1, "smooth_sandstone"); k.set(x, 1, z, "sand")     # stylised cacti
        hh = r.randint(3, 4)
        k.fill(x, 2, z, x, hh, z, "green_terracotta"); k.set(x + 1, 3, z, "green_terracotta"); k.set(x + 1, 4, z, "green_terracotta")
    OX, OZ, OR = 102, 95, 10
    k.disc(OX, OZ, OR, 0, "moss_block")
    _shell(k, OX, OZ, OR, 1, "glass", thick=1.2, squash=0.9, frame="white_concrete", ribs=10)
    _cyl(k, OX, OZ, OR, 1, 1, "white_concrete", hollow=True, thick=1.2)
    for dx, dz in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        if dz:
            k.air(OX - 1, 1, OZ + dz * (OR - 2), OX + 1, 3, OZ + dz * (OR + 1))
        else:
            k.air(OX + dx * (OR - 2), 1, OZ - 1, OX + dx * (OR + 1), 3, OZ + 1)
    for qx, qz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        x1, x2 = sorted((OX + qx * 3, OX + qx * 6)); z1, z2 = sorted((OZ + qz * 3, OZ + qz * 6))
        _bed(k, x1, z1, x2, z2, ("blue_orchid", "allium", "azure_bluet", "pink_tulip"), 0.7, rim="white_concrete", soil="moss_block")
    k.fill(OX, 1, OZ, OX, 2, OZ, "white_concrete"); k.set(OX, 3, OZ, "flowering_azalea_leaves")
    k.reserve(OX - OR - 1, OZ - OR - 1, OX + OR + 1, OZ + OR + 1)
    # --- clipped hedge parterre (attackers' middle): nested squares with openings
    PX, PZ = 64, 98
    for rad, gap in ((11, 0), (7, 1), (3, 0)):
        x1, z1, x2, z2 = PX - rad, PZ - rad, PX + rad, PZ + rad
        _rect_wall(k, x1, z1, x2, z2, 1, 2, "oak_leaves")
        if gap:
            for d in ((PX - 1, z1, PX + 1, z1), (PX - 1, z2, PX + 1, z2)):
                k.air(d[0], 1, d[1], d[2], 2, d[3])
        else:
            for d in ((x1, PZ - 1, x1, PZ + 1), (x2, PZ - 1, x2, PZ + 1)):
                k.air(d[0], 1, d[1], d[2], 2, d[3])
    k.paint(PX - 1, PZ - 1, PX + 1, PZ + 1, "gravel"); k.fill(PX, 1, PZ, PX, 2, PZ, "mossy_stone_bricks"); k.set(PX, 3, PZ, "flowering_azalea_leaves")
    for x, z in ((PX - 9, PZ - 9), (PX + 9, PZ - 9), (PX - 9, PZ + 9), (PX + 9, PZ + 9)):
        k.fill(x, 1, z, x, 3, z, "oak_leaves")
    k.flowers(PX - 10, PZ - 10, PX + 10, PZ + 10, 0.15, ("poppy", "dandelion", "cornflower"))
    k.reserve(PX - 12, PZ - 12, PX + 12, PZ + 12)
    # --- outdoor hedges, topiary, benches, lamps, potting sheds
    for x1, z1, x2, z2 in ((8, 52, 30, 52), (98, 52, 120, 52), (8, 72, 30, 72), (98, 72, 120, 72),
                           (44, 46, 44, 56), (84, 46, 84, 56), (44, 70, 44, 80), (84, 70, 84, 80)):
        k.wall_line(x1, z1, x2, z2, 2, "oak_leaves", gaps=((8, 16) if x2 - x1 > 10 else ()))
    for x, z in ((36, 58), (92, 58), (36, 68), (92, 68), (20, 112), (108, 112), (20, 16), (108, 16)):
        if k.empty(x, z, x, z):
            k.fill(x, 1, z, x, 2, z, "oak_leaves"); k.set(x, 3, z, "flowering_azalea_leaves")
    for sx, sz in ((40, 104), (82, 82)):
        k.house(sx, sz, sx + 6, sz + 5, 1, "spruce_planks", "spruce_planks", doors=("w", "e"), pitched="spruce_stairs", fh=4)
    # propagation houses (small, low glasshouses) and hedge rooms on the east / west middle
    for gx, gz in ((10, 56), (24, 66), (104, 56), (90, 66)):
        _greenhouse(k, gx, gz, gx + 11, gz + 6, 3, "gable", doors=(("e", 2), ("w", 2)))
        _bed(k, gx + 3, gz + 2, gx + 8, gz + 4, ("fern", "short_grass", "dandelion"), 0.6)
    for x1, z1 in ((28, 54), (8, 66), (88, 54), (110, 66)):
        _rect_wall(k, x1, z1, x1 + 8, z1 + 6, 1, 2, "oak_leaves")
        k.air(x1 + 3, 1, z1, x1 + 5, 2, z1); k.air(x1 + 3, 1, z1 + 6, x1 + 5, 2, z1 + 6)
        k.set(x1 + 4, 1, z1 + 3, "mossy_stone_bricks"); k.set(x1 + 4, 2, z1 + 3, "flowering_azalea_leaves")
    # rose garden: 2-high hedges on the outer sides of the beds
    for x in (45, 81):
        k.fill(x, 1, 17, x, 2, 27, "oak_leaves"); k.fill(x, 1, 33, x, 2, 43, "oak_leaves")
    # garden props: potting benches, compost bins, pot stacks, wheelbarrows
    def prop(x, z):
        c = r.random()
        if c < 0.3:
            k.fill(x, 1, z, x + 2, 1, z, "spruce_planks"); k.set(x, 2, z, "flower_pot"); k.set(x + 2, 2, z, "flower_pot")
        elif c < 0.55:
            k.fill(x, 1, z, x + 1, 1, z + 1, "spruce_planks"); k.set(x, 2, z, "spruce_planks"); k.set(x, 2, z + 1, "composter")
        elif c < 0.8:
            k.fill(x, 1, z, x, 2, z, "terracotta"); k.set(x + 1, 1, z, "terracotta"); k.set(x + 1, 1, z + 1, "decorated_pot")
        else:
            k.fill(x, 1, z, x + 1, 1, z, "iron_block"); k.set(x + 2, 1, z, "spruce_fence"); k.set(x, 2, z, "dirt")
    k.scatter(26, prop, 4, 14, n - 5, 112, 3, 2, 2)
    k.cover_field(8, 4, 14, n - 5, 112, "mud_bricks", "oak_leaves", pad=2)
    for x in range(10, n - 10, 12):
        for z in (15, 112):
            if k.empty(x, z, x, z):
                k.lamp(x, z, 4, "birch_fence")
    k.flowers(3, 3, n - 4, n - 4, 0.04, ("dandelion", "poppy", "short_grass", "oxeye_daisy"))
    return {"site": {"a": (25, 32), "b": (103, 32)}, "accent": "white_concrete"}


# ====================================================================== 7. forge
def _ladle(k, x, z, molten=True):
    """Ladle / slag pot: 3x3 iron bowl, glowing metal inside."""
    k.fill(x - 1, 1, z - 1, x + 1, 2, z + 1, "iron_block")
    k.set(x, 2, z, "orange_concrete" if molten else "black_concrete")


def _rail(k, x1, x2, z):
    k.fill(x1, 1, z, x2, 1, z, k.b("rail", shape="east_west", waterlogged="false"))


@design("forge")
def forge(k):
    """Steelworks at night: three blast furnaces in a row across the middle (blackstone hearths with glowing tapholes,
    iron-banded shafts, white hot-blast stoves, brick chimneys) joined by a catwalk at y 8 with ring platforms and
    stairs; molten-iron runners to ladles; a sawtooth casting hall (A) and an ore yard with iron, coal and limestone
    piles under a conveyor gallery (B); a coke-oven battery, rail lines and slag heaps on the attackers' side."""
    n, r = k.n, k.r
    k.ground("tuff", ["gravel", "coarse_dirt", "deepslate"], patches=40, rmin=2, rmax=5)
    k.noise_paint(2, 2, n - 3, n - 3, ["black_concrete_powder", "gravel"], 0.04)
    k.border(6, "polished_blackstone_bricks", "iron_block")
    FZ = 62
    FURN = (26, 64, 102)
    # --- slag heaps first (mounds)
    for cx, cz, rad, h in ((13, 100, 9, 6), (115, 100, 9, 6), (64, 110, 6, 3), (40, 104, 5, 3), (88, 104, 5, 3)):
        k.mound(cx, cz, rad, h, "blackstone", "basalt", steep=1.2)
        k.reserve(cx - rad + 2, cz - rad + 2, cx + rad - 2, cz + rad - 2)
    # --- blast furnaces
    for i, fx in enumerate(FURN):
        k.disc(fx, FZ, 10, 0, "polished_blackstone")
        _cyl(k, fx, FZ, 6, 1, 5, "polished_blackstone_bricks")
        _cyl(k, fx, FZ, 6, 5, 5, "iron_block")
        _cyl(k, fx, FZ, 5, 6, 22, "blackstone", rfn=lambda y: 5 if y <= 14 else 5 - (y - 14) * 0.18)
        for y in (10, 16, 21):
            _cyl(k, fx, FZ, 5, y, y, "iron_block", rfn=lambda y: 5.3 if y <= 14 else 5.3 - (y - 14) * 0.18)
        _cyl(k, fx, FZ, 3.6, 23, 23, "iron_block")
        for dx in (-2, 2):                                      # gas uptakes
            k.fill(fx + dx, 24, FZ, fx + dx, 27, FZ, "iron_block")
        k.fill(fx - 2, 27, FZ, fx + 2, 27, FZ, "iron_block")
        # glowing tapholes, runners, ladles (diagonals)
        for ang in (45, 135, 225, 315):
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            for t in range(4, 7):
                k.set(int(round(fx + t * ca)), 1, int(round(FZ + t * sa)), "shroomlight" if t >= 5 else "orange_concrete")
                k.set(int(round(fx + t * ca)), 2, int(round(FZ + t * sa)), "orange_stained_glass" if t >= 5 else "orange_concrete")
            for t in range(6, 10):
                k.set(int(round(fx + t * ca)), 0, int(round(FZ + t * sa)), "orange_concrete")
            if ang in (45, 135):
                _ladle(k, int(round(fx + 11 * ca)), int(round(FZ + 11 * sa)))
        for y in (3, 13, 19):                                   # glow ring windows
            for ang in range(0, 360, 90):
                rr = 6 if y < 6 else (5 if y <= 14 else 5 - (y - 14) * 0.18)
                k.set(int(round(fx + rr * math.cos(math.radians(ang)))), y, int(round(FZ + rr * math.sin(math.radians(ang)))), "shroomlight")
        # ring platform at y 8 + railing
        _cyl(k, fx, FZ, 8.5, 8, 8, "polished_deepslate", hollow=True, thick=3.3)
        _cyl(k, fx, FZ, 8.9, 9, 9, "iron_bars", hollow=True, thick=1.0)
        # hot-blast stoves (north) and a brick chimney (south-east)
        for sx in (fx - 5, fx + 5):
            _cyl(k, sx, FZ - 13, 2.5, 1, 17, "iron_block")
            for y in (5, 11, 17):
                _cyl(k, sx, FZ - 13, 2.5, y, y, "polished_blackstone")
            _shell(k, sx, FZ - 13, 2.5, 17, "iron_block", thick=2.6, y_min=18)
        k.fill(fx - 5, 9, FZ - 11, fx + 5, 10, FZ - 11, "iron_block")            # hot blast main
        k.fill(fx, 9, FZ - 11, fx, 10, FZ - 9, "iron_block")
        cx, cz = fx + 9, FZ + 10
        _cyl(k, cx, cz, 1.6, 1, 27, "bricks")
        for y in (8, 18, 26):
            _cyl(k, cx, cz, 1.6, y, y, "red_nether_bricks")
        k.fill(cx, 27, cz, cx, 27, cz, 0)
        k.reserve(fx - 10, FZ - 16, fx + 11, FZ + 12)
    # catwalk bridges between the rings (y 8) with railings
    for xa, xb in ((34, 56), (72, 94)):
        k.fill(xa, 8, FZ - 1, xb, 8, FZ + 1, "polished_deepslate")
        k.fill(xa, 9, FZ - 2, xb, 9, FZ - 2, "iron_bars"); k.fill(xa, 9, FZ + 2, xb, 9, FZ + 2, "iron_bars")
        k.air(xa - 1, 9, FZ - 1, xa + 1, 9, FZ + 1); k.air(xb - 1, 9, FZ - 1, xb + 1, 9, FZ + 1)
        for x in range(xa + 3, xb, 6):
            k.fill(x, 1, FZ - 1, x, 7, FZ - 1, "iron_block"); k.fill(x, 1, FZ + 1, x, 7, FZ + 1, "iron_block")
    # stairs up to the rings: south side of the outer furnaces, north side of the middle one, + a ladder each
    for fx, side in ((26, "s"), (102, "s"), (64, "n"), (64, "s")):
        if side == "s":
            k.stairs_run(fx - 8, 1, FZ + 9, "e", 8, "polished_blackstone_brick_stairs", fill="polished_blackstone_bricks")
            k.stairs_run(fx - 8, 1, FZ + 10, "e", 8, "polished_blackstone_brick_stairs", fill="polished_blackstone_bricks")
            k.fill(fx - 1, 8, FZ + 8, fx, 8, FZ + 10, "polished_deepslate"); k.air(fx - 1, 9, FZ + 8, fx, 9, FZ + 9)
        else:
            k.stairs_run(fx + 8, 1, FZ - 9, "w", 8, "polished_blackstone_brick_stairs", fill="polished_blackstone_bricks")
            k.stairs_run(fx + 8, 1, FZ - 10, "w", 8, "polished_blackstone_brick_stairs", fill="polished_blackstone_bricks")
            k.fill(fx, 8, FZ - 10, fx + 1, 8, FZ - 8, "polished_deepslate"); k.air(fx, 9, FZ - 9, fx + 1, 9, FZ - 8)
    for fx in (26, 102):
        k.fill(fx - 9, 1, FZ - 1, fx - 9, 8, FZ - 1, "polished_blackstone_bricks") if fx == 26 else k.fill(fx + 9, 1, FZ - 1, fx + 9, 8, FZ - 1, "polished_blackstone_bricks")
        if fx == 26:
            k.ladder(fx - 10, FZ - 1, 1, 8, "w")
        else:
            k.ladder(fx + 10, FZ - 1, 1, 8, "e")
        k.air(fx - 9 if fx == 26 else fx + 9, 9, FZ - 1, fx - 9 if fx == 26 else fx + 9, 9, FZ - 1)
    # --- A: casting hall (west): sawtooth roof, casting beds, ingot stacks, crane
    HX1, HZ1, HX2, HZ2 = 6, 17, 46, 44
    k.box(HX1, 1, HZ1, HX2, 9, HZ2, "deepslate_bricks")
    _rect_wall(k, HX1, HZ1, HX2, HZ2, 1, 2, "polished_blackstone_bricks")
    k.fill(HX1, 10, HZ1, HX2, 10, HZ2, "deepslate_tiles")
    for x in range(HX1 + 3, HX2 - 2, 6):                   # sawtooth: glazed north faces
        k.fill(x, 11, HZ1, x + 3, 11, HZ2, "deepslate_tiles"); k.fill(x + 3, 12, HZ1, x + 3, 12, HZ2, "deepslate_tiles")
        k.fill(x + 3, 11, HZ1 + 1, x + 3, 11, HZ2 - 1, "orange_stained_glass")
        k.fill(x + 4, 10, HZ1 + 1, x + 4, 10, HZ2 - 1, "glass")
    k.windows(HX1, HZ1, HX2, HZ2, 5, 2, 4, "iron_bars")
    for x, w in ((12, 4), (24, 5), (37, 4)):
        k.air(x, 1, HZ2, x + w - 1, 5, HZ2)
    for x in (14, 34):
        k.air(x, 1, HZ1, x + 2, 4, HZ1)
    for z in (24, 36):
        k.air(HX2, 1, z, HX2, 4, z + 2)
    k.air(HX1, 1, 29, HX1, 4, 31)
    k.paint(HX1 + 1, HZ1 + 1, HX2 - 1, HZ2 - 1, "polished_blackstone")
    for x1, z1 in ((10, 20), (31, 20), (10, 38), (31, 38)):            # casting beds (sand + moulds)
        k.paint(x1, z1, x1 + 5, z1 + 3, "sand")
        for x in range(x1, x1 + 6, 2):
            k.set(x, 0, z1 + 1, "orange_concrete"); k.set(x, 0, z1 + 2, "orange_concrete")
    for x, z in ((18, 25), (35, 28), (15, 34), (38, 35), (27, 40)):    # ingot stacks
        k.fill(x, 1, z, x + 1, 1, z + 1, "iron_block")
        if r.random() < 0.6:
            k.fill(x, 2, z, x + 1, 2, z, "iron_block")
    _ladle(k, 22, 22); _ladle(k, 42, 31, False)
    k.fill(HX1 + 1, 7, HZ1 + 1, HX2 - 1, 7, HZ1 + 1, "iron_block"); k.fill(HX1 + 1, 7, HZ2 - 1, HX2 - 1, 7, HZ2 - 1, "iron_block")
    k.fill(28, 8, HZ1 + 1, 29, 8, HZ2 - 1, "yellow_concrete"); k.fill(28, 5, 30, 29, 7, 30, "iron_chain")
    k.fill(28, 4, 30, 29, 4, 31, "iron_block")
    k.reserve(HX1, HZ1, HX2, HZ2, 1)
    # --- B: ore yard (east): three piles, conveyor gallery on trestles, rail with ore cars
    k.paint(82, 17, 123, 47, "gravel")
    k.mound(89, 23, 5, 4, "raw_iron_block", "raw_iron_block")
    k.mound(117, 23, 5, 4, "coal_block", "coal_block")
    k.mound(117, 41, 4, 3, "calcite", "calcite")
    k.reserve(83, 17, 123, 29); k.reserve(112, 36, 123, 47)
    GZ = 37
    k.fill(84, 6, GZ, 112, 6, GZ + 2, "black_concrete")
    k.fill(84, 7, GZ - 1, 112, 7, GZ - 1, "iron_bars"); k.fill(84, 7, GZ + 3, 112, 7, GZ + 3, "iron_bars")
    for x in range(86, 112, 7):
        k.fill(x, 1, GZ, x, 5, GZ, "iron_block"); k.fill(x, 1, GZ + 2, x, 5, GZ + 2, "iron_block")
    for x in range(85, 112, 3):
        k.set(x, 7, GZ + 1, r.choice(["raw_iron_block", "coal_block"]))
    k.fill(82, 6, GZ - 1, 84, 9, GZ + 3, "iron_block")                  # transfer house
    _rail(k, 84, 122, 47)
    for x in (88, 101, 113):
        k.fill(x, 1, 46, x + 2, 2, 48, "iron_block"); k.fill(x, 3, 46, x + 2, 3, 48, "raw_iron_block") if x != 101 else k.fill(x, 3, 47, x + 2, 3, 47, "coal_block")
    k.fill(96, 1, 31, 97, 2, 31, "iron_block"); k.fill(108, 1, 28, 108, 2, 30, "iron_block")
    # --- gas holder (defenders' middle): a big steel drum on a ring of columns, ladder, pipe to the stoves
    GX, GZ = 64, 29
    _cyl(k, GX, GZ, 7, 5, 15, "light_gray_concrete")
    for y in (5, 9, 13):
        _cyl(k, GX, GZ, 7, y, y, "iron_block")
    _shell(k, GX, GZ, 7, 15, "light_gray_concrete", thick=1.5, squash=0.35, y_min=16)
    for ang in range(0, 360, 45):
        px, pz = int(round(GX + 6 * math.cos(math.radians(ang)))), int(round(GZ + 6 * math.sin(math.radians(ang))))
        k.fill(px, 1, pz, px, 4, pz, "iron_block")
    _cyl(k, GX, GZ, 2, 1, 4, "polished_blackstone_bricks")
    k.fill(GX - 1, 11, GZ + 7, GX + 1, 12, FZ - 15, "iron_block")
    k.fill(GX, 1, GZ + 12, GX, 10, GZ + 12, "iron_block")
    k.reserve(GX - 8, GZ - 8, GX + 8, GZ + 8)
    # --- coke-oven battery (attackers' middle): narrow ovens, three passages, a quench tower
    OX1, OZ1, OX2, OZ2 = 40, 85, 88, 92
    k.fill(OX1, 1, OZ1, OX2, 5, OZ2, "bricks")
    for x in range(OX1, OX2 + 1, 2):
        k.fill(x, 1, OZ1, x, 4, OZ1, "nether_bricks"); k.fill(x, 1, OZ2, x, 4, OZ2, "nether_bricks")
    k.fill(OX1, 6, OZ1, OX2, 6, OZ2, "nether_bricks")
    for x in range(OX1 + 2, OX2, 4):
        k.set(x, 7, OZ1 + 3, "iron_block")
    for px in (50, 63, 76):
        k.air(px, 1, OZ1, px + 2, 4, OZ2)
        k.fill(px - 1, 5, OZ1 - 1, px + 3, 5, OZ1 - 1, "orange_concrete")
    k.box(OX2 + 2, 1, OZ1 - 1, OX2 + 6, 14, OZ1 + 3, "bricks"); k.door(OX2 + 2, OZ1 - 1, OX2 + 6, OZ1 + 3, "w", w=2)
    k.fill(OX2 + 2, 15, OZ1 - 1, OX2 + 6, 15, OZ1 + 3, "red_nether_bricks")
    k.reserve(OX1, OZ1, OX2 + 6, OZ2, 1)
    # rails on the attackers' side with slag-pot cars, more on the defenders' side
    _rail(k, 22, 106, 98)
    for x in (30, 58, 84):
        k.fill(x, 1, 97, x + 3, 1, 99, "iron_block"); _ladle(k, x + 1, 98, x != 58)
        k.fill(x + 3, 2, 97, x + 3, 2, 99, "iron_block")
    _rail(k, 48, 80, 46)
    k.fill(55, 1, 45, 58, 2, 47, "iron_block"); k.fill(56, 3, 46, 57, 3, 46, "orange_concrete")
    # pipes, sheds, scrap and lamp posts
    for x1, z1, x2, z2 in ((4, 50, 10, 54), (118, 50, 124, 54), (6, 76, 12, 80), (116, 76, 122, 80)):
        k.box(x1, 1, z1, x2, 4, z2, "deepslate_bricks", roof="iron_block")
        k.door(x1, z1, x2, z2, "e" if x1 < 64 else "w", w=2)
        k.reserve(x1, z1, x2, z2, 1)
    k.cover_field(10, 4, 14, n - 5, 112, "iron_block", "polished_blackstone_bricks", pad=2)

    def scrap(x, z):
        k.fill(x, 1, z, x + 1, 1, z, r.choice(["iron_block", "brown_terracotta"]))
        k.set(x, 2, z, r.choice(["iron_bars", "iron_block", "anvil"]))
    k.scatter(10, scrap, 4, 14, n - 5, 112, 2, 1, 2)
    for x in range(10, n - 10, 16):
        for z in (15, 112):
            if k.empty(x, z, x, z):
                k.lamp(x, z, 5)
    return {"site": {"a": (26, 30), "b": (102, 31)}, "accent": "orange_concrete"}


# ====================================================================== 8. skiresort
def _top(k, x, z):
    """Highest solid y in a column (0 if only the floor)."""
    col = np.nonzero(k.a[x, :, z])[0]
    return int(col.max()) if len(col) else 0


def _spruce_at(k, x, y0, z, h=None):
    """Small snowy spruce standing on y0 (top of the ground there)."""
    h = h or k.r.randint(5, 8)
    log, leaf = k.b("spruce_log"), k.b("spruce_leaves")
    for y in range(y0 + 3, y0 + h + 1):
        rr = max(0, 2 - (y - y0 - 3) // 2)
        k.fill(x - rr, y, z - rr, x + rr, y, z + rr, leaf)
    k.fill(x, y0 + 1, z, x, y0 + h, z, log)
    k.set(x, y0 + h + 1, z, leaf)
    k.set(x, y0 + h + 2, z, k.b("snow", layers="2"))


def _aframe(k, x1, z1, x2, z2, stair="spruce_stairs", gable="spruce_planks", glass="glass_pane"):
    """A-frame building, ridge along z: the roof comes down to the ground on the east and west sides; gable ends
    (north, south) planked with a big triangle window; doors in both gables."""
    w = x2 - x1
    top = 0
    for i in range((w + 2) // 2):
        y = 1 + i
        xa, xb = x1 + i, x2 - i
        if xa > xb:
            break
        top = y
        if xa >= xb - 1:
            k.fill(xa, y, z1, xb, y, z2, k.b(stair.replace("_stairs", "_slab")))
            k.fill(xa, y, z1, xb, y, z1, gable); k.fill(xa, y, z2, xb, y, z2, gable)
            break
        k.fill(xa, y, z1, xa, y, z2, k.b(stair, facing="east"))
        k.fill(xb, y, z1, xb, y, z2, k.b(stair, facing="west"))
        k.fill(xa + 1, y, z1, xb - 1, y, z1, gable); k.fill(xa + 1, y, z2, xb - 1, y, z2, gable)
        if 3 <= y and xb - xa >= 4:
            k.fill(xa + 2, y, z1, xb - 2, y, z1, glass); k.fill(xa + 2, y, z2, xb - 2, y, z2, glass)
        k.air(xa + 1, y, z1 + 1, xb - 1, y, z2 - 1)
    # snow on the roof ridge
    return top


@design("skiresort")
def skiresort(k):
    """Ski resort: a big stepped snow mountain (east, across the middle) with spruce-free ski runs marked by poles,
    a chair lift (pylons, chain cables, chairs) from the base station up to a summit hut, an A-frame spruce lodge
    with a loft at the base, a ski-jump tower with its inrun on the attackers' side, chalets, a ski school with racks
    and snowmen (A), a snowcat garage (B), a snowed-in car park."""
    n, r = k.n, k.r
    k.ground("snow_block")
    k.border(5, "spruce_log", "stripped_spruce_log")
    k.paint(2, 13, n - 3, 16, "gravel"); k.paint(2, 110, n - 3, 112, "gravel")
    # --- the mountain (centre-east, on the middle line) with a flat summit
    HX, HZ, HR, HH = 98, 64, 27, 17
    k.mound(HX, HZ, HR, HH, "snow_block", "snow_block", steep=1.0)
    _cyl(k, HX, HZ, 5, 1, HH - 1, "snow_block")
    _cyl(k, HX, HZ, 5.6, HH, HH + 1, 0)
    for cx, cz, rad in ((84, 50, 3), (108, 80, 3), (112, 54, 2), (88, 82, 2)):              # rock outcrops
        t = _top(k, cx, cz)
        k.disc(cx, cz, rad, t, "stone", t + 1); k.disc(cx, cz, max(rad - 1, 1), t + 2, "snow_block")
    k.reserve(HX - HR + 3, HZ - HR + 3, min(HX + HR - 3, n - 3), HZ + HR - 3)
    # spruces on the mountain, except on three ski runs (towards the west, south-west, north-west)
    runs = [(-1.0, 0.0), (-0.6, 0.8), (-0.6, -0.8)]
    for _ in range(260):
        x, z = r.randint(HX - HR + 2, n - 4), r.randint(HZ - HR + 2, HZ + HR - 2)
        d = math.hypot(x - HX, z - HZ)
        if d < 7 or d > HR - 1:
            continue
        ux, uz = (x - HX) / d, (z - HZ) / d
        if any(ux * a + uz * b > 0.9 for a, b in runs) or abs(z - HZ) <= 4:
            continue
        t = _top(k, x, z)
        if t >= 1 and not k.a[x, t + 1:t + 4, z].any() and not k.a[x - 2:x + 3, t + 3:t + 5, z - 2:z + 3].any():
            hh = min(r.randint(4, 7), 25 - t)
            if hh >= 3:
                _spruce_at(k, x, t, z, hh)
    wc = k.b("white_concrete")
    for x in range(HX - HR, min(HX + HR, n - 2)):         # groomed pistes: bright white surface on the runs
        for z in range(HZ - HR, HZ + HR):
            d = math.hypot(x - HX, z - HZ)
            if 6 <= d <= HR - 1 and any(((x - HX) * a + (z - HZ) * b) / d > 0.93 for a, b in runs):
                t = _top(k, x, z)
                if t >= 1 and k.name(x, t, z) == "snow_block":
                    k.a[x, t, z] = wc
    for a, b in runs:                                    # run marker poles (red / blue) along both run edges
        for d in range(8, HR - 1, 4):
            for side in (-1, 1):
                x = int(round(HX + a * d - b * side * 4)); z = int(round(HZ + b * d + a * side * 4))
                if 2 < x < n - 3 and 2 < z < n - 3:
                    t = _top(k, x, z)
                    if not k.a[x, t + 1, z]:
                        k.fill(x, t + 1, z, x, t + 2, z, "spruce_fence"); k.set(x, t + 3, z, "red_wool" if side < 0 else "blue_wool")
    # summit hut + upper lift station
    k.box(HX - 3, HH + 1, HZ - 4, HX + 4, HH + 4, HZ + 4, "spruce_planks")
    k.door(HX - 3, HZ - 4, HX + 4, HZ + 4, "w", y=HH + 1, w=3); k.door(HX - 3, HZ - 4, HX + 4, HZ + 4, "n", y=HH + 1, w=2)
    k.door(HX - 3, HZ - 4, HX + 4, HZ + 4, "s", y=HH + 1, w=2)
    k.windows(HX - 3, HZ - 4, HX + 4, HZ + 4, HH + 2, 1, 2, "glass_pane")
    k.fill(HX - 4, HH + 5, HZ - 5, HX + 5, HH + 5, HZ + 5, "dark_oak_slab")
    k.fill(HX - 3, HH + 6, HZ - 3, HX + 4, HH + 6, HZ + 3, "dark_oak_slab")
    _cyl(k, HX - 6, HZ, 2.6, HH + 6, HH + 6, "iron_block", hollow=True, thick=1.0)                   # bull wheel
    k.fill(HX - 6, HH + 1, HZ, HX - 6, HH + 5, HZ, "iron_block")
    # --- chair lift: base station, pylons, cables, chairs
    BX = 67
    k.platform(BX - 3, 59, BX + 3, 69, 7, "spruce_planks", posts="spruce_log")
    k.fill(BX - 3, 8, 59, BX + 3, 8, 59, "spruce_fence"); k.fill(BX - 3, 8, 69, BX + 3, 8, 69, "spruce_fence")
    k.fill(BX - 4, 11, 58, BX + 4, 11, 70, "dark_oak_slab")
    for px, pz in ((BX - 3, 59), (BX + 3, 59), (BX - 3, 69), (BX + 3, 69)):
        k.fill(px, 8, pz, px, 10, pz, "spruce_log")
    _cyl(k, BX, 64, 2.6, 9, 9, "iron_block", hollow=True, thick=1.0)
    k.stairs_run(BX - 4, 1, 69, "n", 7, "spruce_stairs", fill="spruce_planks")
    k.reserve(BX - 5, 58, BX + 4, 70)
    x0, y0, x1, y1 = BX + 3, 9, HX - 8, HH + 6

    def cab_y(x):
        return int(round(y0 + (y1 - y0) * (x - x0) / (x1 - x0)))
    for z in (62, 66):
        for x in range(x0, x1 + 1):
            k.set(x, cab_y(x), z, k.b("iron_chain", axis="x"))
    for px in (76, 84):
        t = _top(k, px, 64)
        cy = cab_y(px)
        k.fill(px, t + 1, 64, px, cy + 1, 64, "iron_block")
        k.fill(px, cy + 1, 61, px, cy + 1, 67, "iron_block")
    for z in (62, 66):
        for x in range(x0 + 3, x1 - 1, 4):
            if x in (76, 84):
                continue
            cy = cab_y(x)
            if cy - 3 > _top(k, x, z) + 2:
                k.fill(x, cy - 2, z, x, cy - 1, z, "iron_chain")
                k.set(x, cy - 3, z, k.b("spruce_stairs", facing="east" if z == 62 else "west"))
                k.set(x, cy - 3, z + (1 if z == 62 else -1), "red_wool")
    # --- A-frame lodge (centre-west) with loft, chimney, deck, ski racks
    LX1, LZ1, LX2, LZ2 = 44, 52, 60, 76
    k.paint(LX1 - 2, LZ1 - 3, LX2 + 2, LZ2 + 3, "spruce_planks")
    _aframe(k, LX1, LZ1, LX2, LZ2)
    k.air(50, 1, LZ1, 54, 3, LZ1); k.air(50, 1, LZ2, 54, 3, LZ2)
    k.air(LX1 + 3, 1, 62, LX1 + 3, 2, 65)
    k.fill(LX1 + 4, 4, LZ1 + 1, LX2 - 4, 4, LZ2 - 9, "spruce_planks")                         # loft
    k.stairs_run(52, 1, LZ2 - 6, "n", 4, "spruce_stairs", fill="spruce_planks")
    k.air(52, 4, LZ2 - 9, 52, 4, LZ2 - 7)
    k.fill(LX1 + 4, 5, LZ2 - 9, LX2 - 4, 5, LZ2 - 9, "spruce_fence"); k.air(52, 5, LZ2 - 9, 52, 5, LZ2 - 9)
    k.fill(56, 1, 70, 57, 2, 71, "stone_bricks"); k.fill(56, 3, 70, 57, 10, 71, "cobblestone")      # fireplace + chimney
    for x, z in ((48, 58), (48, 66), (55, 60)):
        k.set(x, 1, z, "spruce_fence"); k.set(x, 2, z, "red_carpet")
        k.set(x + 1, 1, z, k.b("spruce_stairs", facing="west"))
    k.reserve(LX1 - 2, LZ1 - 3, LX2 + 2, LZ2 + 3)

    def rack(x, z):
        k.fill(x, 1, z, x + 4, 1, z, "spruce_fence")
        for i in range(5):
            k.set(x + i, 2, z, k.b("spruce_trapdoor", facing="north", half="bottom", open="true", powered="false", waterlogged="false"))
    for x, z in ((40, 50), (40, 79), (56, 79)):
        rack(x, z)
    # --- ski-jump tower + inrun (attackers' south-west) and its landing hill
    JX, JZ = 14, 72
    k.mound(JX + 1, 104, 8, 3, "snow_block", "snow_block", steep=1.3)
    k.box(JX - 1, 1, JZ - 4, JX + 4, 14, JZ, "spruce_planks")
    k.door(JX - 1, JZ - 4, JX + 4, JZ, "e", w=2)
    k.ladder(JX, JZ - 3, 1, 14, "s")
    k.fill(JX - 2, 15, JZ - 5, JX + 5, 15, JZ + 1, "spruce_planks")
    k.fill(JX - 2, 16, JZ - 5, JX + 5, 16, JZ - 5, "spruce_fence"); k.fill(JX - 2, 16, JZ - 5, JX - 2, 16, JZ + 1, "spruce_fence")
    k.fill(JX + 5, 16, JZ - 5, JX + 5, 16, JZ + 1, "spruce_fence")
    k.set(JX, 15, JZ - 3, k.b("ladder", facing="south"))
    k.fill(JX - 2, 17, JZ - 5, JX - 2, 19, JZ - 5, "spruce_log"); k.fill(JX - 2, 20, JZ - 5, JX + 5, 20, JZ + 1, "dark_oak_slab")
    k.fill(JX + 5, 17, JZ - 5, JX + 5, 19, JZ - 5, "spruce_log"); k.fill(JX - 2, 17, JZ + 1, JX - 2, 19, JZ + 1, "spruce_log")
    k.fill(JX + 5, 17, JZ + 1, JX + 5, 19, JZ + 1, "spruce_log")
    for i in range(14):                                  # inrun: stairs down to the south, on stilts
        z, y = JZ + 1 + i, 14 - i
        if y < 2:
            break
        k.fill(JX, y, z, JX + 3, y, z, k.b("spruce_stairs", facing="north"))
        k.fill(JX - 1, y + 1, z, JX - 1, y + 1, z, "spruce_fence"); k.fill(JX + 4, y + 1, z, JX + 4, y + 1, z, "spruce_fence")
        if i % 3 == 0 and y > 2:
            k.fill(JX, 1, z, JX, y - 1, z, "spruce_log"); k.fill(JX + 3, 1, z, JX + 3, y - 1, z, "spruce_log")
    k.fill(JX, 1, JZ + 14, JX + 3, 1, JZ + 16, "snow_block")                                  # take-off table
    k.reserve(JX - 3, JZ - 6, JX + 6, JZ + 17); k.reserve(JX - 6, 97, JX + 8, 111)
    # --- chalets (defenders' middle)
    for cx, cz in ((44, 22), (58, 30), (30, 52)):
        k.house(cx, cz, cx + 7, cz + 7, 1, "spruce_planks", "spruce_planks", band="stripped_spruce_log", glass="glass_pane",
                doors=("s", "n"), pitched="dark_oak_stairs", fh=5)
    # --- A: ski school (north-west): rental hut, racks, benches, snowmen
    k.house(4, 22, 12, 32, 1, "spruce_planks", "spruce_planks", band="stripped_spruce_log", glass="glass_pane",
            doors=("e",), pitched="dark_oak_stairs", fh=5)
    for x, z in ((16, 24), (16, 41), (28, 41)):
        rack(x, z)

    def snowman(x, z):
        k.fill(x, 1, z, x, 2, z, "snow_block"); k.set(x, 3, z, k.b("carved_pumpkin", facing="south"))
    for x, z in ((14, 33), (34, 27), (36, 38), (8, 40), (74, 22), (60, 100), (96, 100)):
        if k.empty(x, z, x, z):
            snowman(x, z)
    for x, z in ((20, 30), (28, 35)):
        k.bench(x, z, True, "spruce_stairs")
    # --- B: snowcat garage (north-east)
    k.paint(88, 20, 122, 34, "gravel")
    k.house(108, 19, 123, 30, 1, "spruce_planks", "dark_oak_planks", band="stripped_spruce_log", doors=(), fh=6)
    k.air(110, 1, 30, 115, 4, 30); k.air(117, 1, 30, 121, 4, 30); k.door(108, 19, 123, 30, "w", w=2)

    def snowcat(x, z, along_x=True, col="red_concrete"):
        if along_x:
            k.fill(x, 1, z, x + 5, 1, z, "black_concrete"); k.fill(x, 1, z + 2, x + 5, 1, z + 2, "black_concrete")
            k.fill(x, 2, z, x + 5, 2, z + 2, col); k.fill(x + 1, 3, z, x + 3, 3, z + 2, col)
            k.fill(x + 1, 3, z, x + 1, 3, z + 2, "black_stained_glass"); k.fill(x - 1, 1, z, x - 1, 2, z + 2, "iron_block")
            k.set(x, 1, z + 1, "black_concrete"); k.fill(x + 1, 1, z + 1, x + 4, 1, z + 1, "black_concrete")
    snowcat(92, 22); snowcat(96, 30, True, "orange_concrete")
    k.crates(102, 21, "barrel")
    k.fill(90, 1, 31, 92, 1, 33, "spruce_planks")
    k.reserve(88, 19, 123, 34)
    # --- car park (attackers' south-east): snowed-in cars, a bus, a ticket booth
    k.paint(70, 94, 122, 108, "gray_concrete")
    for x in range(72, 121, 6):
        if r.random() < 0.65:
            k.car(x, r.choice((95, 96)), False, r.choice(["red_concrete", "blue_concrete", "white_concrete", "black_concrete"]))
        if r.random() < 0.5:
            k.car(x, 103, False, r.choice(["red_concrete", "green_concrete", "white_concrete"]))
    k.fill(76, 1, 100, 87, 3, 101, "yellow_concrete"); k.fill(76, 2, 100, 87, 2, 101, "black_stained_glass")   # bus
    k.fill(76, 4, 100, 87, 4, 101, "snow_block")
    k.box(110, 1, 99, 114, 3, 102, "spruce_planks", roof="dark_oak_slab"); k.door(110, 99, 114, 102, "w", w=1)
    k.reserve(70, 94, 122, 108)
    # --- spruce trees on the flat, snow piles, lamps
    for _ in range(60):
        x, z = r.randint(4, n - 5), r.randint(18, n - 18)
        if k.free(x - 2, z - 2, x + 2, z + 2) and k.empty(x - 2, z - 2, x + 2, z + 2) and _top(k, x, z) == 0:
            _spruce_at(k, x, 0, z, r.randint(5, 8))
            k.reserve(x - 2, z - 2, x + 2, z + 2)
    k.cover_field(8, 4, 17, n - 5, 108, "spruce_planks", "snow_block", pad=2)
    for x in range(10, n - 10, 16):
        for z in (17, 109):
            if k.empty(x, z, x, z):
                k.lamp(x, z, 4, "spruce_fence")
    for _ in range(120):                                  # snow layers
        x, z = r.randint(3, n - 4), r.randint(3, n - 4)
        t = _top(k, x, z)
        if k.name(x, t, z) == "snow_block" and not k.a[x, t + 1, z] and t + 1 < k.h - 2:
            k.set(x, t + 1, z, k.b("snow", layers="1"))
    return {"site": {"a": (24, 34), "b": (100, 26)}, "accent": "red_concrete"}
