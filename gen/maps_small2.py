"""Small maps (64 x 64), part 2 (2026-12-16 map redesign): skybridge, trench, rooftop, treehouse, funpark, library,
bamboo, market. One compose function per map (rules: mapkit.py docstring).

Coordinates: x 0..63 east, z 0..63 south, y 0 = floor. Small maps are free-for-all / 2 teams split west | east, so every
map keeps its west and east halves comparable (not mirrored literally).
"""
import math

import numpy as np

from mapreg import design


# ---------------------------------------------------------------------------------------------- helpers
def _rng(k):
    """numpy generator derived from the kit's random generator (deterministic per map)."""
    return np.random.default_rng(k.r.randrange(1 << 30))


def _blob(k, cx, cz, rad, rough=0.22, margin=2):
    """Irregular round blob (x, z) mask."""
    n, r = k.n, k.r
    p1, p2, p3 = r.random() * 6.283, r.random() * 6.283, r.random() * 6.283
    a1, a2 = r.uniform(0.5, 1.0) * rough, r.uniform(0.3, 0.8) * rough
    xs = np.arange(n)[:, None] - cx
    zs = np.arange(n)[None, :] - cz
    ang = np.arctan2(zs, xs)
    rr = rad * (1 + a1 * np.sin(3 * ang + p1) + a2 * np.sin(5 * ang + p2) + 0.5 * a2 * np.sin(2 * ang + p3))
    m = np.hypot(xs, zs) <= rr
    m[:margin, :] = False; m[n - margin:, :] = False; m[:, :margin] = False; m[:, n - margin:] = False
    return m


def _rect(n, x1, z1, x2, z2):
    m = np.zeros((n, n), bool)
    xa, xb = sorted((x1, x2)); za, zb = sorted((z1, z2))
    m[max(xa, 0):min(xb, n - 1) + 1, max(za, 0):min(zb, n - 1) + 1] = True
    return m


def _edge(mask):
    """Cells of the mask with a 4-neighbour outside it."""
    inner = mask.copy()
    inner[1:, :] &= mask[:-1, :]; inner[:-1, :] &= mask[1:, :]
    inner[:, 1:] &= mask[:, :-1]; inner[:, :-1] &= mask[:, 1:]
    inner[0, :] = inner[-1, :] = False; inner[:, 0] = inner[:, -1] = False
    return mask & ~inner


def _grow(mask, d=1):
    m = mask.copy()
    for _ in range(d):
        g = m.copy()
        g[1:, :] |= m[:-1, :]; g[:-1, :] |= m[1:, :]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = g
    return m


def _put(k, mask, y, blk):
    k.a[:, y, :][mask] = k._id(blk)


def _speckle(k, rng, mask, y, blocks, chance):
    sel = mask & (rng.random(mask.shape) < chance)
    idx = rng.integers(0, len(blocks), mask.shape)
    for i, b in enumerate(blocks):
        k.a[:, y, :][sel & (idx == i)] = k._id(b)


def _line3(k, p, q, blk, mask=None):
    (x1, y1, z1), (x2, y2, z2) = p, q
    steps = int(max(abs(x2 - x1), abs(y2 - y1), abs(z2 - z1)) * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        x, y, z = int(round(x1 + (x2 - x1) * t)), int(round(y1 + (y2 - y1) * t)), int(round(z1 + (z2 - z1) * t))
        if mask is None or (0 <= x < k.n and 0 <= z < k.n and mask[x, z]):
            k.set(x, y, z, blk)


def _mscatter(k, mask, count, fn, w=1, d=1, pad=1, tries=2000):
    """fn(x, z) at up to `count` spots whose (padded) footprint lies inside `mask`, is free (occ) and empty."""
    n = k.n
    xs, zs = np.nonzero(mask)
    if not len(xs):
        return []
    out = []
    for _ in range(tries):
        if len(out) >= count:
            break
        i = k.r.randrange(len(xs))
        x, z = int(xs[i]), int(zs[i])
        x1, z1, x2, z2 = x - pad, z - pad, x + w - 1 + pad, z + d - 1 + pad
        if x1 < 1 or z1 < 1 or x2 > n - 2 or z2 > n - 2 or not mask[x1:x2 + 1, z1:z2 + 1].all():
            continue
        if k.occ[x1:x2 + 1, z1:z2 + 1].any() or k.a[x1:x2 + 1, 1:4, z1:z2 + 1].any():
            continue
        fn(x, z)
        k.reserve(x, z, x + w - 1, z + d - 1)
        out.append((x, z))
    return out


def _noise(k, rng, cell=8):
    """Smooth value noise 0..1 over the (x, z) map."""
    n = k.n
    g = rng.random((n // cell + 2, n // cell + 2))
    i = np.arange(n) // cell
    f = (np.arange(n) % cell) / cell
    f = f * f * (3 - 2 * f)
    fx, fz = f[:, None], f[None, :]
    g00, g10, g01, g11 = g[i][:, i], g[i + 1][:, i], g[i][:, i + 1], g[i + 1][:, i + 1]
    return g00 * (1 - fx) * (1 - fz) + g10 * fx * (1 - fz) + g01 * (1 - fx) * fz + g11 * fx * fz


def _st(k, name, facing, half="bottom"):
    return k.b(name, facing=facing, half=half)


def _chain(k, axis):
    return k.b("iron_chain", axis=axis, waterlogged="false")


def _hang(k):
    return k.b("lantern", hanging="true")


# ============================================================================================== 1. skybridge
SKY_ISLES = [  # key, cx, cz, radius, floor, mix, edge
    ("center", 32, 32, 11.0, "grass_block", ["moss_block", "coarse_dirt", "stone"], ["stone", "andesite", "cobblestone"]),
    ("n", 31, 10, 7.0, "grass_block", ["moss_block", "podzol"], ["stone", "andesite"]),
    ("s", 33, 54, 7.0, "stone_bricks", ["mossy_stone_bricks", "cracked_stone_bricks", "grass_block"], ["cobblestone", "mossy_cobblestone"]),
    ("w", 10, 31, 6.8, "podzol", ["coarse_dirt", "grass_block"], ["stone", "tuff"]),
    ("e", 54, 33, 6.8, "moss_block", ["grass_block", "mossy_cobblestone"], ["stone", "tuff"]),
    ("ne", 52, 11, 6.0, "calcite", ["tuff", "amethyst_block", "calcite"], ["smooth_basalt", "deepslate"]),
    ("sw", 12, 53, 6.0, "coarse_dirt", ["dirt", "gravel", "rooted_dirt"], ["stone", "andesite"]),
]


def _sky_bridge(k, land, axis, c, mid, w, deck, mix=(), rail=None, gap=False):
    """Bridge across the void between two islands along `axis`, centred on the line `c`, starting at `mid` (a void cell)
    and running out both ways until it reaches land. rail = fence block: rope rails (posts + chains) outside the deck."""
    n = k.n

    def cell(a, b):
        return (a, b) if axis == "x" else (b, a)
    tot = w + (2 if rail else 0)
    across = list(range(c - tot // 2, c - tot // 2 + tot))

    def is_land(a):
        x, z = cell(a, c)
        return bool(land[x, z])
    for dm in (0, 1, -1, 2, -2, 3, -3):
        if not is_land(mid + dm):
            mid += dm
            break
    else:
        return None
    lo = mid
    while lo > 1 and not is_land(lo - 1):
        lo -= 1
    hi = mid
    while hi < n - 2 and not is_land(hi + 1):
        hi += 1
    g = (lo + hi) // 2 if gap else None
    for a in range(lo - 3, hi + 4):
        for b in across:
            x, z = cell(a, b)
            if not (0 <= x < n and 0 <= z < n) or land[x, z] or a == g:
                continue
            k.set(x, 0, z, mix[k.r.randrange(len(mix))] if mix and k.r.random() < 0.25 else deck)
    if rail:
        ch = _chain(k, axis)
        for a in range(lo - 1, hi + 2):
            if a == g:
                continue
            for b in (across[0], across[-1]):
                x, z = cell(a, b)
                if land[x, z]:
                    continue
                k.set(x, 1, z, rail if (a - lo) % 3 == 0 else ch)
    # lantern posts where the bridge lands
    for a in (lo - 2, hi + 2):
        for b in (across[0] - 1, across[-1] + 1):
            x, z = cell(a, b)
            if 0 < x < n - 1 and 0 < z < n - 1 and land[x, z] and not k.a[x, 1:3, z].any():
                k.set(x, 1, z, rail or "oak_fence")
                k.set(x, 2, z, "lantern")
    xa, za = cell(lo - 3, across[0]); xb, zb = cell(hi + 3, across[-1])
    k.reserve(xa, za, xb, zb, 1)
    return lo, hi


@design("skybridge")
def skybridge(k):
    """Sky bridges: islands floating in the void, a ruined tower on the big middle island, narrow bridges (some with
    rope rails, two with a jump gap) between them; every island has its own little landmark."""
    n, r = k.n, k.r
    rng = _rng(k)
    land = np.zeros((n, n), bool)
    masks = {}
    for key, cx, cz, rad, floor, mix, edge in SKY_ISLES:
        m = _blob(k, cx, cz, rad, 0.16 if key == "center" else 0.24, margin=2) & ~_grow(land, 3)
        masks[key] = m
        land |= m
        _put(k, m, 0, floor)
        _speckle(k, rng, m, 0, mix, 0.22)
        e = _edge(m)
        _speckle(k, rng, e, 0, edge, 0.85)
    # ---- bridges (the walkable network: centre to N S W E, the corner islands through E / W; N-NE and S-SW are jumps)
    _sky_bridge(k, land, "z", 32, 19, 3, "spruce_planks", ("stripped_spruce_wood",))
    _sky_bridge(k, land, "z", 32, 45, 3, "stone_bricks", ("mossy_stone_bricks", "cracked_stone_bricks"))
    _sky_bridge(k, land, "x", 32, 19, 2, "dark_oak_planks", rail="dark_oak_fence")
    _sky_bridge(k, land, "x", 32, 45, 2, "dark_oak_planks", rail="dark_oak_fence")
    _sky_bridge(k, land, "z", 53, 22, 2, "oak_planks", rail="oak_fence")
    _sky_bridge(k, land, "z", 11, 42, 2, "oak_planks", rail="oak_fence")
    _sky_bridge(k, land, "x", 11, 42, 2, "polished_andesite", ("andesite",), gap=True)
    _sky_bridge(k, land, "x", 53, 22, 2, "polished_andesite", ("andesite",), gap=True)
    # ---- the broken tower in the middle
    cx, cz = 32, 32
    ph, ph2 = r.random() * 6.283, r.random() * 6.283
    bricks = ["stone_bricks"] * 6 + ["mossy_stone_bricks"] * 3 + ["cracked_stone_bricks"] * 2
    doors = [(27, 31, 29, 33), (35, 31, 37, 33), (31, 35, 33, 37)]
    for x in range(cx - 6, cx + 7):
        for z in range(cz - 6, cz + 7):
            d = math.hypot(x - cx, z - cz)
            if d < 3.4:
                k.set(x, 0, z, "polished_andesite" if (x + z) % 2 else "stone_bricks")
            elif d <= 4.6:
                ang = math.atan2(z - cz, x - cx)
                h = int(11 + 7 * math.sin(ang + ph) + 3 * math.sin(3 * ang + ph2))
                if z < cz - 2:
                    h = max(h, 12)
                h = max(3, min(22, h))
                for y in range(1, h + 1):
                    k.set(x, y, z, bricks[r.randrange(len(bricks))])
                if any(a1 <= x <= a2 and b1 <= z <= b2 for a1, b1, a2, b2 in doors):
                    k.air(x, 1, z, x, 3, z)
                elif h > 7 and r.random() < 0.3 and not (x == cx and z < cz):
                    k.air(x, 5, z, x, 5, z)                                  # arrow slits
    # ladder up the inside of the north wall to a broken wooden floor at y 8
    for x in range(cx - 4, cx + 5):
        for z in range(cz - 4, cz + 5):
            if math.hypot(x - cx, z - cz) < 3.4 and r.random() > 0.12:
                k.set(x, 8, z, "spruce_planks")
    k.air(cx, 9, cz - 3, cx, 12, cz - 3)
    k.ladder(cx, cz - 3, 1, 8, "s")
    k.reserve(cx - 5, cz - 5, cx + 5, cz + 5)
    # fallen column and rubble around the tower
    _line3(k, (37, 1, 36), (40, 1, 38), "stone_bricks", masks["center"])
    _line3(k, (26, 1, 28), (24, 1, 25), "mossy_stone_bricks", masks["center"])
    k.reserve(22, 23, 26, 28); k.reserve(36, 35, 42, 40)
    cm = masks["center"] & ~_grow(_edge(masks["center"]), 1)

    def rubble(x, z):
        k.set(x, 1, z, r.choice(["cobblestone", "mossy_cobblestone", "stone_bricks"]))
        if r.random() < 0.5:
            k.set(x + 1, 1, z, r.choice(["cobblestone_slab", "stone_brick_slab", "mossy_cobblestone"]))
        if r.random() < 0.35:
            k.set(x, 2, z, "mossy_cobblestone_slab")
    _mscatter(k, cm, 9, rubble, 2, 1, 1)

    def shrub(x, z):
        k.bush(x, z, r.choice(["oak_leaves", "azalea_leaves", "flowering_azalea_leaves"]), 1)
    _mscatter(k, cm, 3, shrub, 1, 1, 2)
    k.flowers(cx - 10, cz - 10, cx + 10, cz + 10, 0.05)
    # ---- N: meadow with a big oak
    k.tree(30, 9, "oak", 7); k.reserve(28, 7, 32, 11)
    nm = masks["n"] & ~_edge(masks["n"])
    _mscatter(k, nm, 3, lambda x, z: k.fill(x, 1, z, x + 1, 1, z, "hay_block"), 2, 1, 1)
    k.flowers(24, 3, 38, 17, 0.12)
    # ---- S: ruined chapel walls
    sx, sz = 30, 51
    for i in range(8):
        k.fill(sx + i, 1, sz, sx + i, r.randint(1, 4), sz, r.choice(bricks))
    for i in range(6):
        k.fill(sx, 1, sz + i, sx, r.randint(1, 4), sz + i, r.choice(bricks))
    k.fill(sx + 3, 1, sz, sx + 4, 3, sz, "air")                               # arch opening
    k.fill(sx + 2, 4, sz, sx + 5, 4, sz, "stone_bricks")
    k.set(sx + 6, 1, sz + 3, "chiseled_stone_bricks"); k.set(sx + 6, 2, sz + 3, "stone_brick_wall")
    k.reserve(sx, sz, sx + 7, sz + 5)
    # ---- W: an old well and a birch
    wx, wz = 10, 31
    k.fill(wx - 1, 1, wz - 1, wx + 1, 1, wz + 1, "cobblestone")
    k.set(wx, 1, wz, "water")
    k.fill(wx - 1, 2, wz, wx - 1, 3, wz, "spruce_fence"); k.fill(wx + 1, 2, wz, wx + 1, 3, wz, "spruce_fence")
    k.fill(wx - 1, 4, wz - 1, wx + 1, 4, wz + 1, "spruce_slab")
    k.reserve(wx - 2, wz - 2, wx + 2, wz + 2)
    wm = masks["w"] & ~_edge(masks["w"])
    _mscatter(k, wm, 1, lambda x, z: k.tree(x, z, "birch", 5), 1, 1, 2)
    _mscatter(k, wm, 2, lambda x, z: k.set(x, 1, z, "barrel"), 1, 1, 1)
    # ---- E: open shrine of quartz pillars
    ex, ez = 54, 33
    for px, pz in ((ex - 2, ez - 2), (ex + 2, ez - 2), (ex - 2, ez + 2), (ex + 2, ez + 2)):
        k.fill(px, 1, pz, px, 4, pz, "quartz_pillar")
    k.fill(ex - 2, 5, ez - 2, ex + 2, 5, ez + 2, "smooth_quartz_slab")
    k.set(ex, 1, ez, "chiseled_quartz_block"); k.set(ex, 2, ez, "lantern")
    k.reserve(ex - 3, ez - 3, ex + 3, ez + 3)
    em = masks["e"] & ~_edge(masks["e"])
    _mscatter(k, em, 2, shrub, 1, 1, 1)
    # ---- NE: amethyst crystals
    am = masks["ne"] & ~_edge(masks["ne"])

    def crystal(x, z):
        h = r.randint(1, 4)
        k.fill(x, 1, z, x, h, z, "amethyst_block")
        k.set(x, h + 1, z, k.b("amethyst_cluster", facing="up", waterlogged="false"))
    _mscatter(k, am, 7, crystal, 1, 1, 1)
    # ---- SW: camp with a tent
    k.tent(9, 51, 5, 4, "white_wool", "spruce_fence"); k.reserve(9, 51, 13, 54)
    sm = masks["sw"] & ~_edge(masks["sw"])
    _mscatter(k, sm, 2, lambda x, z: k.crates(x, z, "barrel"), 2, 2, 1)
    # ---- extra cover on every outer island (its own kind)
    kinds = {"n": ("mossy_cobblestone", "oak_leaves"), "s": ("cracked_stone_bricks", "mossy_stone_bricks"),
             "w": ("barrel", "spruce_planks"), "e": ("mossy_cobblestone", "azalea_leaves"),
             "ne": ("amethyst_block", "calcite"), "sw": ("barrel", "hay_block")}
    for key, (b1, b2) in kinds.items():
        im = masks[key] & ~_edge(masks[key])

        def cov(x, z, b1=b1, b2=b2):
            k.set(x, 1, z, b1); k.set(x + 1, 1, z, b2)
            if r.random() < 0.6:
                k.set(x, 2, z, b2 if b2.endswith("leaves") else b1)
        _mscatter(k, im, 3, cov, 2, 1, 1)
    # ---- a few tiny floating islets in the empty corners (decoration, out of reach)
    for x, y, z in ((5, 7, 5), (57, 9, 58), (44, 12, 20), (19, 6, 45), (56, 14, 48), (4, 11, 44)):
        if not land[x - 2:x + 3, z - 2:z + 3].any():
            k.fill(x - 1, y, z, x + 1, y, z, "grass_block"); k.fill(x, y, z - 1, x, y, z + 1, "grass_block")
            k.set(x, y - 1, z, "dirt"); k.set(x, y - 2, z, "stone")
    return {}


# ============================================================================================== 2. trench
def _corr(n, pts, w):
    """Mask of an axis-aligned trench corridor of width w through the points."""
    m = np.zeros((n, n), bool)
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        if xa == xb:
            m |= _rect(n, xa - w // 2, za, xa - w // 2 + w - 1, zb)
        else:
            m |= _rect(n, xa, za - w // 2, xb, za - w // 2 + w - 1)
    return m


def _trench_side(k, rng, flip):
    """One side's trench system in west coordinates (front edge x 21), mirrored for the east side."""
    n, r = k.n, k.r

    def X(x):
        return n - 1 - x if flip else x

    def M(m):
        return m[::-1, :] if flip else m
    fire = _corr(n, [(14, 2), (14, 9), (18, 9), (18, 17), (14, 17), (14, 25), (18, 25), (18, 33), (14, 33), (14, 41),
                     (18, 41), (18, 49), (14, 49), (14, 57), (18, 57), (18, 61)], 3)
    sup = _corr(n, [(5, 4), (5, 59)], 2)
    comm = (_corr(n, [(5, 12), (9, 12), (9, 16), (13, 16)], 2) | _corr(n, [(5, 34), (13, 34)], 2)
            | _corr(n, [(5, 52), (9, 52), (9, 47), (17, 47)], 2))
    saps = np.zeros((n, n), bool)
    for z in (12, 28, 44, 59):
        saps |= _rect(n, 20, z, 21, z + 1)
    dug = [(7, 21, 11, 26), (7, 38, 11, 43)]
    rooms = np.zeros((n, n), bool)
    for x1, z1, x2, z2 in dug:
        rooms |= _rect(n, x1, z1, x2, z2)
    open_ = fire | sup | comm | saps | rooms
    earth = _rect(n, 0, 0, 21, n - 1) & ~open_
    E, F, O = M(earth), M(fire), M(open_)
    # earth mass: 2 high, mixed soil, rough top
    _put(k, E, 1, "dirt")
    _speckle(k, rng, E, 1, ["coarse_dirt", "mud", "packed_mud"], 0.4)
    _put(k, E, 2, "grass_block")
    _speckle(k, rng, E, 2, ["podzol", "coarse_dirt", "moss_block", "rooted_dirt", "mud"], 0.45)
    # trench floors: duckboards in the fire trench, mud and boards in the others
    _put(k, F | M(saps), 0, "oak_planks")
    _speckle(k, rng, F, 0, ["stripped_oak_wood", "mud"], 0.12)
    _put(k, M(sup | comm), 0, "packed_mud")
    _speckle(k, rng, M(sup | comm), 0, ["oak_planks", "mud"], 0.4)
    # revetments: timber along the fire trench, mud bricks along the others
    wall = E & _grow(O, 1)
    nearf = E & _grow(F, 1)
    _put(k, wall & ~nearf, 1, "mud_bricks"); _put(k, wall & ~nearf, 2, "mud_bricks")
    zz = np.arange(n)[None, :].repeat(n, 0)
    post = nearf & (zz % 3 == 0)
    _put(k, nearf, 1, "spruce_planks"); _put(k, nearf, 2, "spruce_planks")
    _put(k, post, 1, "stripped_spruce_log"); _put(k, post, 2, "stripped_spruce_log")
    # sandbags (crenellated) on the front lip of the fire trench and along the front edge
    front = np.zeros((n, n), bool)
    front[1:, :] = fire[:-1, :]
    front &= earth
    front |= earth & _rect(n, 21, 0, 21, n - 1)
    front &= (zz % 4 != 1)
    _put(k, M(front), 3, "smooth_sandstone_slab")
    # firing steps on the front side of the fire trench
    step = fire & np.roll(earth, -1, axis=0)
    step[:, 1:-1] &= fire[:, :-2] & fire[:, 2:]
    _put(k, M(step), 1, "spruce_planks")
    # dugouts: timber-roofed rooms off the support trench
    for x1, z1, x2, z2 in dug:
        for x in range(x1 - 1, x2 + 2):
            k.set(X(x), 3, z1 - 1, "stripped_spruce_log"); k.set(X(x), 3, z2 + 1, "stripped_spruce_log")
        k.fill(X(x1 - 1), 3, z1, X(x2 + 1), 3, z2, "spruce_planks")
        for z in range(z1, z2 + 1, 2):
            k.fill(X(x1 - 1), 3, z, X(x2 + 1), 3, z, k.b("stripped_spruce_log", axis="x"))
        k.fill(X(x1 - 1), 1, z1 - 1, X(x1 - 1), 2, z2 + 1, "mud_bricks")
        k.air(X(x1 - 1), 1, z1 + 2, X(x1 - 1), 2, z1 + 3)                  # door to the support trench
        k.air(X(x1 - 2), 1, z1 + 2, X(x1 - 2), 2, z1 + 3)
        k.fill(X(x1 - 2), 0, z1 + 2, X(x1 - 1), 0, z1 + 3, "spruce_planks")
        k.paint(X(x1), z1, X(x2), z2, "spruce_planks")
        k.set(X(x2), 1, z1, "barrel"); k.set(X(x2), 1, z1 + 1, "barrel"); k.set(X(x2), 2, z1, "lantern")
        k.set(X(x2), 1, z2, "crafting_table"); k.set(X(x2 - 1), 1, z2, _st(k, "spruce_stairs", "west" if flip else "east"))
        k.set(X(x1 + 1), 1, z2, "barrel")
    k.reserve(X(0), 0, X(21), n - 1)
    # dead trees and wire on the rear earth, crates in the support trench corners
    for z in (6, 30, 55):
        k.set(X(2), 3, z, "stripped_dark_oak_log"); k.set(X(2), 4, z, "stripped_dark_oak_log")
    for x, z in ((4, 4), (5, 59)):
        if not k.a[X(x), 1, z]:
            k.set(X(x), 1, z, "barrel")


def _tank_wreck(k, x, z, flip):
    """WW1 rhomboid tank wreck along z (5 x 9), tracks on both sides, sponson guns, tilted into the mud."""
    hull, mud = "green_terracotta", "brown_terracotta"
    prof = [1, 2, 3, 3, 3, 3, 3, 2, 1]
    if flip:
        prof = prof[::-1]
    for i, h in enumerate(prof):
        zz = z + i
        for xx in (x, x + 4):
            k.fill(xx, 1, zz, xx, h, zz, "gray_concrete" if h < 3 else "iron_block")
        k.fill(x + 1, 1, zz, x + 3, min(h, 2), zz, hull)
        if h == 3:
            k.fill(x + 1, 3, zz, x + 3, 3, zz, mud if (i % 3 == 0) else hull)
    k.fill(x - 1, 2, z + 3, x - 1, 2, z + 5, "iron_block"); k.set(x - 2, 2, z + 4, "iron_bars")
    k.fill(x + 5, 2, z + 3, x + 5, 2, z + 5, "iron_block"); k.set(x + 6, 2, z + 4, "iron_bars")
    k.set(x + 2, 4, z + 4, "iron_block"); k.air(x + 2, 1, z + (8 if flip else 0), x + 2, 2, z + (8 if flip else 0))
    k.reserve(x - 2, z, x + 6, z + 8, 1)


@design("trench")
def trench(k):
    """WW1 front: two zig-zag trench systems (timber revetments, duckboards, sandbag lips, firing steps, support and
    communication trenches, timber-roofed dugouts) facing each other over a shell-cratered no-man's-land with dead trees,
    wire and the ruined farmhouse in the middle."""
    n, r = k.n, k.r
    rng = _rng(k)
    k.ground("mud", ["coarse_dirt", "packed_mud", "dirt", "gravel"], patches=70, rmin=1, rmax=3)
    _trench_side(k, rng, False)
    _trench_side(k, rng, True)
    # ---- the ruined farmhouse in the middle of no-man's land
    hx1, hz1, hx2, hz2 = 27, 26, 36, 37
    walls = ["cobblestone", "cobblestone", "mossy_cobblestone", "stone_bricks", "cracked_stone_bricks"]
    k.paint(hx1, hz1, hx2, hz2, "spruce_planks")
    k.noise_paint(hx1 + 1, hz1 + 1, hx2 - 1, hz2 - 1, ["dirt", "coarse_dirt", "gravel"], 0.35)
    for x in range(hx1, hx2 + 1):
        for z in range(hz1, hz2 + 1):
            if x in (hx1, hx2) or z in (hz1, hz2):
                h = r.choice([1, 2, 3, 4, 4, 5, 5])
                k.fill(x, 1, z, x, h, z, r.choice(walls))
    for d in ("w", "e", "n", "s"):
        k.door(hx1, hz1, hx2, hz2, d, w=2, h=4)
    k.windows(hx1, hz1, hx2, hz2, 2, 1, 4)
    k.fill(hx1 + 1, 1, hz1 + 5, hx1 + 4, 2, hz1 + 5, "cobblestone")            # inner wall
    k.fill(hx2 - 1, 1, hz1 + 1, hx2 - 1, 8, hz1 + 1, "bricks")                 # chimney
    for z in range(hz1, hz2 + 1, 2):                                          # bare rafters
        if r.random() < 0.7:
            k.fill(hx1, 6, z, hx1 + r.randint(4, 9), 6, z, k.b("stripped_spruce_log", axis="x"))
    k.fill(hx1, 6, hz1, hx1, 6, hz2, k.b("stripped_spruce_log", axis="z"))
    k.set(hx1 + 2, 1, hz2 - 2, "barrel"); k.set(hx2 - 3, 1, hz2 - 1, "crafting_table")
    k.reserve(hx1 - 1, hz1 - 1, hx2 + 1, hz2 + 1)
    nml = _rect(n, 22, 2, 41, n - 3)
    # ---- shell craters: raised rims, mud floors, a puddle in some
    def crater(x, z):
        rad = r.choice([2, 2, 3])
        k.ring(x, z, rad - 0.5, rad + 0.6, 0, 0, "gravel")
        k.ring(x, z, rad + 0.3, rad + 1.2, 1, 1, "coarse_dirt")
        for _ in range(5):
            a = r.random() * 6.283
            k.set(int(round(x + (rad + 0.8) * math.cos(a))), 2, int(round(z + (rad + 0.8) * math.sin(a))), "dirt")
        k.disc(x, z, rad - 0.8, 0, "packed_mud")
        k.set(x, 0, z, "mud")
        if r.random() < 0.5:
            k.set(x, 0, z, "water")
    # wrecked tanks (one per half, the landmarks of no man's land)
    for x, z, flip in ((24, 10, False), (35, 46, True)):
        _tank_wreck(k, x, z, flip)
    _mscatter(k, nml, 13, crater, 1, 1, 4)
    # ---- wire obstacles and dead trees
    def wire(x, z):
        ln = r.randint(3, 6)
        if r.random() < 0.5:
            for i in range(ln):
                k.set(x + i, 1, z + (i % 2), "iron_bars")
        else:
            for i in range(ln):
                k.set(x + (i % 2), 1, z + i, "iron_bars")
        k.set(x, 2, z, "iron_bars")
    _mscatter(k, nml, 12, wire, 2, 2, 1)
    _mscatter(k, nml, 6, lambda x, z: k.tree(x, z, "dead"), 1, 1, 2)
    # sandbag nests in no man's land
    for x, z in ((25, 8), (38, 55), (24, 47), (39, 16)):
        if k.empty(x - 1, z - 1, x + 2, z + 1):
            k.fill(x, 1, z, x + 1, 1, z, "smooth_sandstone"); k.set(x - 1, 1, z + 1, "smooth_sandstone")
            k.set(x + 2, 1, z + 1, "smooth_sandstone"); k.fill(x, 2, z, x + 1, 2, z, "smooth_sandstone_slab")
    return {}


# ============================================================================================== 3. rooftop
ROOFS = [  # x1, z1, x2, z2, roof, mix, parapet
    (1, 1, 16, 19, "gray_concrete", ["light_gray_concrete"], "light_gray_concrete"),
    (1, 24, 16, 40, "black_concrete", ["gray_concrete", "black_terracotta"], "bricks"),
    (1, 45, 16, 62, "white_concrete", ["white_terracotta"], "quartz_bricks"),
    (20, 1, 40, 13, "smooth_stone", ["stone"], "stone_bricks"),
    (20, 17, 40, 44, "polished_andesite", ["andesite"], "cyan_terracotta"),
    (20, 49, 40, 62, "red_terracotta", ["terracotta", "orange_terracotta"], "terracotta"),
    (44, 1, 62, 22, "moss_block", ["grass_block", "moss_block"], "mossy_stone_bricks"),
    (44, 25, 62, 37, "gravel", ["andesite", "gravel"], "andesite"),
    (44, 41, 62, 62, "brown_terracotta", ["brown_concrete"], "dark_oak_planks"),
]
ROOF_BRIDGES = [  # axis, centre line, from, to, walk width, deck, rail
    ("x", 8, 16, 20, 2, "spruce_planks", "spruce_fence"),
    ("x", 32, 16, 20, 3, "iron_block", None),
    ("x", 55, 16, 20, 2, "oak_planks", "oak_fence"),
    ("x", 7, 40, 44, 2, "oak_planks", "oak_fence"),
    ("x", 31, 40, 44, 3, "iron_block", None),
    ("x", 56, 40, 44, 2, "spruce_planks", "spruce_fence"),
    ("z", 8, 19, 24, 2, "dark_oak_planks", "dark_oak_fence"),
    ("z", 10, 40, 45, 2, "spruce_planks", "spruce_fence"),
    ("z", 27, 13, 17, 3, "smooth_stone_slab", None),
    ("z", 34, 44, 49, 2, "dark_oak_planks", "dark_oak_fence"),
    ("z", 25, 44, 49, 2, "oak_planks", "oak_fence"),
    ("z", 50, 22, 25, 3, "smooth_stone_slab", None),
    ("z", 56, 37, 41, 2, "dark_oak_planks", "dark_oak_fence"),
]


def _roof_bridge(k, axis, c, a1, a2, w, deck, rail):
    def cell(a, b):
        return (a, b) if axis == "x" else (b, a)
    tot = w + (2 if rail else 0)
    across = list(range(c - tot // 2, c - tot // 2 + tot))
    for a in range(a1, a2 + 1):
        for b in across:
            x, z = cell(a, b)
            k.set(x, 0, z, deck)
            k.air(x, 1, z, x, 3, z)
        if rail and a1 < a < a2:
            for b in (across[0], across[-1]):
                x, z = cell(a, b)
                k.set(x, 1, z, rail)
    xa, za = cell(a1 - 1, across[0]); xb, zb = cell(a2 + 1, across[-1])
    k.reserve(xa, za, xb, zb, 1)


def _tank(k, x, z):
    """Water tank on stilts (walk under it)."""
    for px, pz in ((x - 2, z - 2), (x + 2, z - 2), (x - 2, z + 2), (x + 2, z + 2)):
        k.fill(px, 1, pz, px, 3, pz, "spruce_fence")
    k.disc(x, z, 2, 4, "spruce_planks")
    k.ring(x, z, 1.5, 2.6, 5, 8, "spruce_planks")
    k.ring(x, z, 1.5, 2.6, 6, 6, "stripped_spruce_wood")
    k.disc(x, z, 1.2, 5, "water", 7)
    k.disc(x, z, 2, 9, "spruce_slab")
    k.set(x, 10, z, "spruce_slab")
    k.reserve(x - 2, z - 2, x + 2, z + 2)


def _ac(k, x, z):
    k.fill(x, 1, z, x + 2, 1, z + 1, "light_gray_concrete")
    k.fill(x, 2, z, x + 2, 2, z + 1, "smooth_stone_slab")
    k.set(x + 1, 1, z, "iron_bars")


def _antenna(k, x, z, h):
    k.fill(x, 1, z, x, h, z, "iron_bars")
    k.set(x, h + 1, z, k.b("lightning_rod", facing="up", powered="false", waterlogged="false"))
    k.set(x, 1, z, "polished_andesite")


@design("rooftop")
def rooftop(k):
    """Rooftop duel: nine rooftops over the void, each its own material and roof furniture (AC units, water tanks on
    stilts, stair housings, skylights, antennas, a rooftop pool, a billboard), plank and steel bridges over the alleys,
    a penthouse and an upper deck reachable by stairs."""
    n, r = k.n, k.r
    rng = _rng(k)
    roofs = np.zeros((n, n), bool)
    for x1, z1, x2, z2, top, mix, par in ROOFS:
        m = _rect(n, x1, z1, x2, z2)
        roofs |= m
        _put(k, m, 0, top)
        _speckle(k, rng, m, 0, mix, 0.12)
        k.fill(x1, 1, z1, x2, 1, z2, par)
        k.air(x1 + 1, 1, z1 + 1, x2 - 1, 1, z2 - 1)
        k.fill(x1, 0, z1, x2, 0, z1, par); k.fill(x1, 0, z2, x2, 0, z2, par)  # coping around the edge
        k.fill(x1, 0, z1, x1, 0, z2, par); k.fill(x2, 0, z1, x2, 0, z2, par)
    for b in ROOF_BRIDGES:
        _roof_bridge(k, *b)
    # ---- A1 (grey): stair housing + skylight + AC
    k.box(4, 1, 4, 7, 3, 7, "light_gray_concrete", roof="gray_concrete")
    k.door(4, 4, 7, 7, "s", w=2, h=2)
    k.ladder(8, 6, 1, 4, "e")
    k.reserve(4, 4, 8, 7)
    k.fill(10, 0, 12, 14, 0, 16, "smooth_stone"); k.fill(11, 0, 13, 13, 0, 15, "glass")
    k.reserve(10, 12, 14, 16)
    _ac(k, 11, 3); k.reserve(11, 3, 13, 4)
    # ---- A2 (tar): water tank + chimneys + AC row
    _tank(k, 8, 31)
    for x, z in ((3, 26), (3, 37)):
        k.fill(x, 1, z, x + 1, 3, z, "bricks"); k.set(x, 4, z, "brick_slab")
        k.reserve(x, z, x + 1, z)
    _ac(k, 12, 26); _ac(k, 12, 37); k.reserve(12, 26, 14, 27); k.reserve(12, 37, 14, 38)
    # ---- A3 (white): rooftop pool with deck chairs
    k.fill(4, 0, 49, 11, 0, 57, "smooth_quartz"); k.fill(5, 0, 50, 10, 0, 56, "water")
    for z in (51, 54):
        k.set(13, 1, z, _st(k, "birch_stairs", "east")); k.set(14, 1, z, "white_carpet")
    k.reserve(4, 49, 11, 57)
    _antenna(k, 14, 59, 6); k.reserve(14, 59, 14, 59)
    # ---- B1 (smooth stone): skylights + antennas + AC
    for x in (23, 29, 35):
        k.fill(x, 0, 4, x + 3, 0, 9, "polished_andesite"); k.fill(x + 1, 0, 5, x + 2, 0, 8, "glass")
        k.reserve(x, 4, x + 3, 9)
    _antenna(k, 22, 11, 8); _antenna(k, 38, 3, 10); k.reserve(22, 11, 22, 11); k.reserve(38, 3, 38, 3)
    # ---- B2 (big andesite roof): penthouse with a roof deck, stairs up its west side
    px1, pz1, px2, pz2 = 27, 24, 36, 36
    k.box(px1, 1, pz1, px2, 4, pz2, "cyan_terracotta", roof="polished_andesite")
    k.windows(px1, pz1, px2, pz2, 2, 2, 3, "glass_pane")
    k.door(px1, pz1, px2, pz2, "s", w=2, h=3); k.door(px1, pz1, px2, pz2, "e", w=2, h=3)
    k.fill(px1, 6, pz1, px2, 6, pz2, "white_concrete"); k.air(px1 + 1, 6, pz1 + 1, px2 - 1, 6, pz2 - 1)
    k.stairs_run(px1 - 1, 1, pz2, "n", 5, "andesite_stairs", fill="andesite")
    k.air(px1, 6, pz2 - 4, px1, 6, pz2 - 4)
    k.fill(px1 + 2, 1, pz1 + 2, px1 + 3, 1, pz1 + 3, "light_gray_concrete")      # machinery inside
    k.set(px2 - 2, 1, pz1 + 2, "crafting_table"); k.set(px2 - 2, 1, pz1 + 3, "barrel")
    k.reserve(px1 - 1, pz1, px2, pz2)
    _ac(k, 22, 20); _ac(k, 22, 40); _ac(k, 37, 40); _ac(k, 37, 19)
    for x, z in ((22, 20), (22, 40), (37, 40), (37, 19)):
        k.reserve(x, z, x + 2, z + 1)
    k.fill(23, 1, 29, 23, 2, 33, "cyan_terracotta"); k.reserve(23, 29, 23, 33)  # low walls (vents)
    k.fill(39, 1, 26, 39, 2, 29, "cyan_terracotta"); k.reserve(39, 26, 39, 29)
    # ---- B3 (tiles): billboard over the south edge, chimneys
    k.fill(24, 1, 61, 24, 5, 61, "iron_bars"); k.fill(36, 1, 61, 36, 5, 61, "iron_bars")
    k.fill(22, 6, 61, 38, 12, 61, "yellow_wool")
    k.fill(22, 6, 61, 38, 6, 61, "black_wool"); k.fill(22, 12, 61, 38, 12, 61, "black_wool")
    k.fill(22, 6, 61, 22, 12, 61, "black_wool"); k.fill(38, 6, 61, 38, 12, 61, "black_wool")
    for x in range(22, 39):
        for y in range(7, 12):
            if (x - 30) ** 2 + ((y - 9) * 1.3) ** 2 <= 7:
                k.set(x, y, 61, "red_wool")
    k.fill(32, 8, 61, 36, 8, 61, "blue_wool"); k.fill(32, 10, 61, 35, 10, 61, "blue_wool")
    k.fill(22, 5, 62, 38, 5, 62, "iron_bars")
    k.reserve(22, 60, 38, 62)
    for x, z in ((23, 52), (37, 53)):
        k.fill(x, 1, z, x, 4, z, "terracotta"); k.set(x, 5, z, "flower_pot")
        k.reserve(x, z, x, z)
    k.box(28, 1, 52, 32, 3, 55, "terracotta", roof="red_terracotta"); k.door(28, 52, 32, 55, "n", w=2, h=2)
    k.reserve(28, 52, 32, 55)
    # ---- C1 (green roof): planters, a small tree, elevator machine room with a ladder
    for x, z in ((47, 4), (47, 16), (58, 18)):
        k.fill(x, 1, z, x + 2, 1, z + 1, "spruce_planks"); k.fill(x, 2, z, x + 2, 2, z + 1, "azalea_leaves")
        k.reserve(x, z, x + 2, z + 1)
    k.tree(56, 5, "azalea", 4); k.reserve(54, 3, 58, 7)
    k.box(50, 1, 9, 55, 3, 13, "mossy_stone_bricks", roof="stone_bricks")
    k.door(50, 9, 55, 13, "w", w=2, h=2)
    k.fill(50, 5, 9, 55, 5, 9, "stone_brick_wall"); k.fill(50, 5, 13, 55, 5, 13, "stone_brick_wall")
    k.ladder(56, 11, 1, 4, "e")
    k.reserve(50, 9, 56, 13)
    k.flowers(45, 2, 61, 21, 0.06)
    # ---- C2 (gravel): antenna farm + dish
    for x, z, h in ((47, 28, 7), (49, 34, 11), (59, 29, 9)):
        _antenna(k, x, z, h); k.reserve(x, z, x, z)
    k.fill(53, 1, 30, 54, 2, 31, "iron_block"); k.fill(52, 3, 29, 55, 3, 32, "smooth_quartz_slab")
    k.reserve(52, 29, 55, 32)
    _ac(k, 57, 34); k.reserve(57, 34, 59, 35)
    # ---- C3 (brown): upper roof deck reachable by stairs
    ux1, uz1, ux2, uz2 = 50, 48, 60, 58
    k.box(ux1, 1, uz1, ux2, 3, uz2, "brown_concrete", roof="brown_terracotta")
    k.windows(ux1, uz1, ux2, uz2, 2, 1, 3, "brown_stained_glass_pane")
    k.door(ux1, uz1, ux2, uz2, "n", w=2, h=3); k.door(ux1, uz1, ux2, uz2, "w", w=2, h=3)
    k.fill(ux1, 5, uz1, ux2, 5, uz2, "dark_oak_fence"); k.air(ux1 + 1, 5, uz1 + 1, ux2 - 1, 5, uz2 - 1)
    k.stairs_run(ux1 + 1, 1, uz2 + 1, "e", 4, "dark_oak_stairs", fill="dark_oak_planks")
    k.air(ux1 + 4, 5, uz2, ux1 + 4, 5, uz2)
    k.reserve(ux1, uz1, ux2, uz2 + 1)
    _ac(k, 46, 44); k.reserve(46, 44, 48, 45)
    k.fill(47, 1, 48, 47, 3, 49, "bricks"); k.reserve(47, 48, 47, 49)
    # ---- low cover everywhere (vents, crates, pipes) inside the roofs
    inner = roofs & ~_grow(~roofs, 2)

    def prop(x, z):
        c = r.random()
        if c < 0.35:
            k.fill(x, 1, z, x + 1, 1, z, "barrel")
        elif c < 0.6:
            k.set(x, 1, z, "iron_block"); k.set(x, 2, z, "smooth_stone_slab")
        elif c < 0.8:
            k.fill(x, 1, z, x + 1, 1, z + 1, "spruce_planks")
        else:
            k.set(x, 1, z, "light_gray_concrete"); k.set(x + 1, 1, z, "iron_bars")
    _mscatter(k, inner, 22, prop, 2, 2, 1)
    return {}


# ============================================================================================== 4. treehouse
TREES = [  # x, z (trunk corner), trunk size, trunk top, leaves
    (10, 9, 3, 20), (33, 8, 2, 18), (52, 14, 3, 20), (9, 50, 2, 18), (30, 52, 3, 20), (52, 50, 2, 18), (31, 29, 3, 23)]
DECK_Y = 8


def _deck_box(t):
    x, z, s, _ = t
    p = 3 if s == 2 else 4
    return x - p, z - p, x + s - 1 + p, z + s - 1 + p


def _tree_bridge(k, axis, c, a1, a2):
    """Rope bridge: 2-wide plank deck at DECK_Y, chain ropes on fence posts at both sides."""
    y = DECK_Y
    slab = k.b("spruce_slab", type="top")
    ch = _chain(k, axis)
    for a in range(a1, a2 + 1):
        for b in (c, c + 1):
            x, z = (a, b) if axis == "x" else (b, a)
            k.set(x, y, z, slab if (a % 4) else "spruce_planks")
        for b in (c - 1, c + 2):
            x, z = (a, b) if axis == "x" else (b, a)
            k.set(x, y, z, slab)
            k.set(x, y + 1, z, "spruce_fence" if (a - a1) % 4 == 0 else ch)
    for a in (a1 - 1, a2 + 1):                     # openings in the deck rails where the bridge arrives
        for b in (c, c + 1):
            x, z = (a, b) if axis == "x" else (b, a)
            k.air(x, y + 1, z, x, y + 2, z)


@design("treehouse")
def treehouse(k):
    """Treetop village: seven giant jungle trees with plank decks around their trunks at y 8, rope bridges between them,
    ladders and a spiral stair up the trunks, huts and a lookout on the decks; a jungle floor with undergrowth and a
    stream with stepping stones underneath."""
    n, r = k.n, k.r
    rng = _rng(k)
    full = np.ones((n, n), bool)
    k.ground("grass_block", ["podzol", "moss_block", "coarse_dirt"], patches=45, rmin=1, rmax=4)
    # ---- the stream with stepping stones and a log bridge
    pts = [(3, 41), (12, 37), (22, 42), (32, 39), (42, 36), (52, 41), (60, 38)]
    k.curve(pts, 3, 0, "water")
    sl = k.a[:, 0, :] == k.b("water")
    bank = _grow(sl, 1) & ~sl
    _speckle(k, rng, bank, 0, ["mud", "moss_block", "coarse_dirt"], 0.6)
    for x0 in (8, 19, 37, 48):
        for z in range(30, 50):
            if sl[x0, z]:
                k.set(x0, 0, z, r.choice(["mossy_cobblestone", "stone", "cobblestone"]))
    zl = [z for z in range(30, 50) if sl[26, z] or sl[27, z]]                # log bridge
    if zl:
        k.fill(26, 1, min(zl) - 1, 27, 1, max(zl) + 1, k.b("jungle_log", axis="z"))
    k.reserve(0, 33, n - 1, 46)
    # ---- giant trees, decks, ladders
    log = "jungle_log"
    for t in TREES:
        x, z, s, top = t
        k.fill(x, 1, z, x + s - 1, top, z + s - 1, log)
        for xx in range(x - 1, x + s + 1):                                   # root flare
            for zz in range(z - 1, z + s + 1):
                if not (x <= xx < x + s and z <= zz < z + s) and r.random() < 0.45:
                    k.set(xx, 1, zz, "jungle_wood")
        x1, z1, x2, z2 = _deck_box(t)
        k.fill(x1, DECK_Y, z1, x2, DECK_Y, z2, "jungle_planks")
        k.fill(x, DECK_Y, z, x + s - 1, DECK_Y, z + s - 1, log)
        k.fill(x1, DECK_Y + 1, z1, x2, DECK_Y + 1, z2, "jungle_fence")
        k.air(x1 + 1, DECK_Y + 1, z1 + 1, x2 - 1, DECK_Y + 1, z2 - 1)
        k.fill(x, DECK_Y + 1, z, x + s - 1, DECK_Y + 1, z + s - 1, log)
        for px, pz in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):               # corner struts
            k.set(px, DECK_Y - 1, pz, "jungle_fence")
        k.reserve(x - 1, z - 1, x + s, z + s)
        # canopy
        cx, cz = x + (s - 1) / 2, z + (s - 1) / 2
        big = 7 if s == 3 else 6
        for y, rad in ((top - 3, big - 1), (top - 2, big), (top - 1, big), (top, big - 1), (top + 1, big - 3), (top + 2, 2)):
            k.disc(cx, cz, rad, y, "jungle_leaves")
        for _ in range(10):
            a = r.random() * 6.283
            rad = big - 1 + r.random() * 1.5
            k.set(int(round(cx + rad * math.cos(a))), top - 4, int(round(cz + rad * math.sin(a))), "jungle_leaves")
        k.fill(x, top - 3, z, x + s - 1, top, z + s - 1, log)
        # vines on the trunk
        for side, (dx, dz, face) in enumerate(((-1, 0, "east"), (s, 0, "west"), (0, -1, "south"), (0, s, "north"))):
            if r.random() < 0.6:
                vx, vz = x + dx + (0 if dx in (-1, s) else r.randrange(s)), z + dz + (0 if dz in (-1, s) else r.randrange(s))
                for y in range(DECK_Y + 2, top - 3):
                    if not k.a[vx, y, vz]:
                        k.set(vx, y, vz, k.b("vine", **{"north": "false", "south": "false", "east": "false", "west": "false",
                                                         "up": "false", face: "true"}))
        # ladder on the south face (from the floor through the deck)
        lx, lz = x + s // 2, z + s
        if t is not TREES[4]:
            k.ladder(lx, lz, 1, DECK_Y, "s")
            k.air(lx, DECK_Y + 1, lz, lx, DECK_Y + 3, lz)
    # ---- rope bridges (deck edges)
    _tree_bridge(k, "x", 9, 17, 29)      # T1 - T2
    _tree_bridge(k, "x", 10, 38, 47)     # T2 - T3
    _tree_bridge(k, "z", 9, 16, 46)      # T1 - T4
    _tree_bridge(k, "x", 50, 14, 25)     # T4 - T5
    _tree_bridge(k, "x", 50, 37, 48)     # T5 - T6
    _tree_bridge(k, "z", 55, 21, 46)     # T3 - T6
    _tree_bridge(k, "z", 35, 13, 24)     # T2 - T7
    _tree_bridge(k, "z", 28, 36, 47)     # T7 - T5
    # ---- spiral stair around T5 (3x3 trunk 30..32 x 52..54)
    tx, tz = 30, 52
    ring = [(tx - 1, tz + 3 - i) for i in range(5)] + [(tx + i, tz - 1) for i in range(4)] + \
           [(tx + 3, tz + i) for i in range(4)] + [(tx + 2 - i, tz + 3) for i in range(3)]
    for i in range(DECK_Y):
        x, z = ring[i]
        nx, nz = ring[i + 1]
        face = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}[(nx - x, nz - z)]
        k.set(x, 1 + i, z, _st(k, "jungle_stairs", face))
        k.air(x, 2 + i, z, x, 4 + i, z)
    # ---- huts on decks (T1, T6) and the great tree's upper deck with a hut (T7) and T3's lookout
    def hut(x1, z1, x2, z2, y, door):
        k.box(x1, y + 1, z1, x2, y + 3, z2, "jungle_planks")
        for px, pz in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
            k.fill(px, y + 1, pz, px, y + 3, pz, "stripped_jungle_log")
        k.door(x1, z1, x2, z2, door, y=y + 1, w=1, h=2)
        k.windows(x1, z1, x2, z2, y + 2, 1, 2)
        k.fill(x1 - 1, y + 4, z1 - 1, x2 + 1, y + 4, z2 + 1, "spruce_slab")
        k.fill(x1, y + 4, z1, x2, y + 4, z2, "spruce_planks")
        k.set((x1 + x2) // 2, y + 5, (z1 + z2) // 2, "spruce_slab")
    hut(13, 5, 16, 8, DECK_Y, "w")
    hut(49, 47, 52, 49, DECK_Y, "w")
    t7 = TREES[6]
    uy = 14
    k.fill(28, uy, 26, 36, uy, 34, "jungle_planks")
    k.fill(31, uy, 29, 33, uy, 31, log)
    k.fill(28, uy + 1, 26, 36, uy + 1, 34, "jungle_fence"); k.air(29, uy + 1, 27, 35, uy + 1, 33)
    k.ladder(34, 30, DECK_Y + 1, uy, "e")
    k.air(34, uy + 1, 30, 34, uy + 2, 30)
    hut(29, 26, 32, 28, uy, "s")
    k.fill(51, 13, 12, 55, 13, 17, "jungle_planks"); k.fill(52, 13, 14, 54, 13, 16, log)
    k.fill(51, 14, 12, 55, 14, 17, "jungle_fence"); k.air(52, 14, 13, 54, 14, 16)
    k.fill(52, 14, 14, 54, 14, 16, log)
    k.ladder(51, 15, DECK_Y + 1, 13, "w")
    k.air(51, 14, 15, 51, 15, 15)
    del t7
    # ---- undergrowth
    floor_ok = full & ~k.occ

    def bush(x, z):
        lf = r.choice(["jungle_leaves", "azalea_leaves", "flowering_azalea_leaves", "oak_leaves"])
        k.bush(x, z, lf, r.choice([1, 1, 2]))
        k.disc(x, z, 0.8, 2, lf)
    _mscatter(k, floor_ok, 30, bush, 1, 1, 2)
    _mscatter(k, floor_ok, 6, lambda x, z: k.tree(x, z, r.choice(["jungle", "oak"]), r.randint(5, 6)), 1, 1, 3)

    def flog(x, z):
        if r.random() < 0.5:
            k.fill(x, 1, z, x + 3, 1, z, k.b("jungle_log", axis="x"))
        else:
            k.fill(x, 1, z, x, 1, z + 3, k.b("jungle_log", axis="z"))
        k.set(x, 2, z, "moss_carpet")
    _mscatter(k, floor_ok, 6, flog, 4, 4, 1)

    def rock(x, z):
        k.fill(x, 1, z, x + 1, 1, z, "mossy_cobblestone"); k.set(x, 2, z, "moss_carpet")
    _mscatter(k, floor_ok, 6, rock, 2, 1, 1)
    gm = (k.a[:, 0, :] == k.b("grass_block")) & ~k.a[:, 1, :].astype(bool)
    sel = gm & (rng.random((n, n)) < 0.18)
    _put(k, sel & (rng.random((n, n)) < 0.6), 1, "fern")
    _put(k, sel & ~(k.a[:, 1, :].astype(bool)), 1, "short_grass")
    return {}


# ============================================================================================== 5. funpark
def _stall(k, x, z, face, c1, c2, w=4, d=3):
    """Food stall facing `face` (n s e w): counter in front, back wall, fence posts, striped wool awning at y 4."""
    if face in ("n", "s"):
        fz, bz = (z, z + d - 1) if face == "n" else (z + d - 1, z)
        k.fill(x, 1, fz, x + w - 1, 1, fz, "oak_planks")
        k.fill(x, 1, bz, x + w - 1, 3, bz, "white_terracotta")
        k.fill(x, 1, fz, x, 3, fz, "oak_fence"); k.fill(x + w - 1, 1, fz, x + w - 1, 3, fz, "oak_fence")
        ov = -1 if face == "n" else 1
        for i in range(w):
            col = c1 if i % 2 == 0 else c2
            k.fill(x + i, 4, min(fz + ov, bz), x + i, 4, max(fz + ov, bz), col)
        k.set(x + 1, 2, fz, "lantern")
        k.reserve(x, min(z, z + ov), x + w - 1, max(z + d - 1, z + d - 1 + ov))
    else:
        fx, bx = (x, x + d - 1) if face == "w" else (x + d - 1, x)
        k.fill(fx, 1, z, fx, 1, z + w - 1, "oak_planks")
        k.fill(bx, 1, z, bx, 3, z + w - 1, "white_terracotta")
        k.fill(fx, 1, z, fx, 3, z, "oak_fence"); k.fill(fx, 1, z + w - 1, fx, 3, z + w - 1, "oak_fence")
        ov = -1 if face == "w" else 1
        for i in range(w):
            col = c1 if i % 2 == 0 else c2
            k.fill(min(fx + ov, bx), 4, z + i, max(fx + ov, bx), 4, z + i, col)
        k.set(fx, 2, z + 1, "lantern")
        k.reserve(min(x, x + ov), z, max(x + d - 1, x + d - 1 + ov), z + w - 1)


def _coaster(k, x1, z1, x2, z2, edges):
    """Roller coaster loop on the rectangle; edges = height lists (track bed y) for the N, E, S, W edges (corner first)."""
    cells = [(x, z1) for x in range(x1, x2)] + [(x2, z) for z in range(z1, z2)] + \
            [(x, z2) for x in range(x2, x1, -1)] + [(x1, z) for z in range(z2, z1, -1)]
    hs = [h for e in edges for h in e]
    assert len(hs) == len(cells), (len(hs), len(cells))
    L = len(cells)
    dname = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}
    for i, (x, z) in enumerate(cells):
        h = hs[i]
        px, pz = cells[i - 1]; qx, qz = cells[(i + 1) % L]
        dp, dq = dname[(px - x, pz - z)], dname[(qx - x, qz - z)]
        if {dp, dq} in ({"east", "west"}, {"north", "south"}):
            if hs[(i + 1) % L] == h + 1:
                shape = "ascending_" + dq
            elif hs[i - 1] == h + 1:
                shape = "ascending_" + dp
            else:
                shape = "east_west" if dp in ("east", "west") else "north_south"
        else:
            ns = dp if dp in ("north", "south") else dq
            ew = dp if dp in ("east", "west") else dq
            shape = f"{ns}_{ew}"
        k.set(x, h, z, "red_concrete")
        k.set(x, h + 1, z, k.b("rail", shape=shape, waterlogged="false"))
        k.air(x, h + 2, z, x, h + 3, z)
        if i % 3 == 0:
            k.fill(x, 1, z, x, h - 1, z, "white_concrete")
    k.reserve(x1, z1, x2, z1); k.reserve(x1, z2, x2, z2); k.reserve(x1, z1, x1, z2); k.reserve(x2, z1, x2, z2)


@design("funpark")
def funpark(k):
    """Fun park: a carousel with a striped canopy on the central plaza, a giant Ferris wheel in the north, a roller
    coaster loop with its station in the south-west, a fun house, bumper cars under a striped roof, food stalls, ticket
    booths, balloon carts, a fountain and the entrance arch in the south."""
    n, r = k.n, k.r
    rng = _rng(k)
    k.ground("grass_block")
    k.border(2, "oak_leaves")
    k.air(29, 1, n - 1, 34, 2, n - 1)
    # ---- paths: avenue from the gate, ring plaza, branches
    path = ["white_concrete", "yellow_concrete", "white_concrete", "pink_concrete"]
    k.paint(28, 44, 35, n - 2, "white_concrete")
    for z in range(44, n - 1):
        if z % 2 == 0:
            k.paint(28, z, 28, z, "pink_concrete"); k.paint(35, z, 35, z, "pink_concrete")
    k.disc(32, 32, 13, 0, "light_gray_concrete")
    for rad, blk in ((12, "white_concrete"), (10.5, "yellow_concrete"), (9.5, "white_concrete")):
        k.ring(32, 32, rad - 0.6, rad + 0.4, 0, 0, blk)
    k.paint(2, 30, 20, 34, "light_gray_concrete"); k.paint(44, 30, 61, 34, "light_gray_concrete")
    k.paint(30, 12, 34, 20, "light_gray_concrete")
    k.paint(4, 14, 60, 15, "light_gray_concrete")
    del path
    # ---- carousel
    cx, cz = 32, 32
    k.disc(cx, cz, 6, 1, "white_concrete")
    k.ring(cx, cz, 5.5, 6.6, 1, 1, "yellow_concrete")
    k.fill(cx - 1, 1, cz - 1, cx + 1, 6, cz + 1, "quartz_pillar")
    k.set(cx, 1, cz, "quartz_pillar")
    horses = ["white_wool", "brown_wool", "black_wool", "pink_wool"]
    for i in range(12):
        a = i * math.pi / 6
        px, pz = int(round(cx + 4 * math.cos(a))), int(round(cz + 4 * math.sin(a)))
        k.fill(px, 2, pz, px, 5, pz, "iron_bars")
        k.set(px, 3, pz, horses[i % 4])
    for y, rad in ((6, 7), (7, 5.5), (8, 4), (9, 2.5)):
        for x in range(int(cx - rad - 1), int(cx + rad + 2)):
            for z in range(int(cz - rad - 1), int(cz + rad + 2)):
                if (x - cx) ** 2 + (z - cz) ** 2 <= rad * rad + rad * 0.8:
                    sec = int(((math.atan2(z - cz, x - cx) + math.pi) / (2 * math.pi)) * 16) % 2
                    k.set(x, y, z, "red_wool" if sec else "white_wool")
    k.set(cx, 10, cz, "gold_block"); k.fill(cx, 11, cz, cx, 12, cz, "end_rod")
    k.reserve(cx - 7, cz - 7, cx + 7, cz + 7)
    # ---- Ferris wheel (north): ring in the x-y plane at z 7, A-frame legs, cabins
    wx, wy, wz, R = 32, 16, 7, 12
    k.paint(18, 2, 46, 12, "smooth_stone")
    cab = ["red_concrete", "yellow_concrete", "blue_concrete", "lime_wool", "orange_concrete", "purple_concrete",
           "cyan_concrete", "pink_concrete"]
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        px, py = int(round(wx + R * math.cos(a))), int(round(wy + R * math.sin(a)))
        k.fill(px - 1, py - 3, wz - 1, px + 1, py - 1, wz + 1, cab[i])
        k.fill(px - 1, py - 2, wz - 1, px + 1, py - 2, wz + 1, "glass_pane")
        k.fill(px, py - 2, wz - 1, px, py - 2, wz + 1, cab[i])
    for x in range(wx - R - 1, wx + R + 2):
        for y in range(wy - R - 1, wy + R + 2):
            d = math.hypot(x - wx, y - wy)
            if R - 0.5 <= d <= R + 0.5:
                k.set(x, y, wz, "white_concrete")
            elif R - 3.5 <= d <= R - 2.5:
                k.set(x, y, wz, "red_concrete")
    for i in range(8):
        a = i * math.pi / 4
        _line3(k, (wx, wy, wz), (wx + (R - 1) * math.cos(a), wy + (R - 1) * math.sin(a), wz), "iron_bars")
    k.fill(wx, wy, wz - 2, wx, wy, wz + 2, "iron_block")
    for lz in (wz - 2, wz + 2):
        _line3(k, (wx - 7, 1, lz), (wx, wy - 1, lz), "light_gray_concrete")
        _line3(k, (wx + 7, 1, lz), (wx, wy - 1, lz), "light_gray_concrete")
    k.reserve(18, 2, 46, 11)
    # ---- roller coaster (south-west) with its station
    north = [5, 5, 6, 7, 8, 9, 10, 11, 12, 12, 12, 11, 10, 9, 8, 7, 6, 5, 5, 5]
    east = [5, 5, 5, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 5, 5, 5]
    south = [5, 5, 6, 7, 8, 9, 9, 9, 8, 7, 6, 6, 6, 7, 8, 8, 7, 6, 5, 5]
    west = [5, 5, 5, 6, 7, 8, 8, 8, 8, 7, 6, 5, 5, 5, 5, 5, 5, 5]
    _coaster(k, 3, 39, 23, 57, (north, east, south, west))
    k.fill(24, 3, 45, 26, 3, 51, "smooth_quartz")
    for px, pz in ((24, 45), (26, 45), (24, 51), (26, 51)):
        k.fill(px, 1, pz, px, 2, pz, "white_concrete"); k.fill(px, 4, pz, px, 6, pz, "white_concrete")
    for z in range(44, 53):
        k.fill(24, 7, z, 26, 7, z, "red_wool" if z % 2 else "white_wool")
    k.stairs_run(29, 1, 48, "w", 3, "quartz_stairs", fill="smooth_quartz")
    k.reserve(24, 44, 29, 52)
    # fun house inside the coaster loop
    fx1, fz1, fx2, fz2 = 8, 44, 17, 52
    k.box(fx1, 1, fz1, fx2, 4, fz2, "pink_concrete", roof="yellow_concrete")
    for x in range(fx1, fx2 + 1, 2):
        k.fill(x, 1, fz1, x, 4, fz1, "yellow_concrete"); k.fill(x, 1, fz2, x, 4, fz2, "yellow_concrete")
    k.door(fx1, fz1, fx2, fz2, "n", w=2); k.door(fx1, fz1, fx2, fz2, "s", w=2); k.door(fx1, fz1, fx2, fz2, "e", w=2)
    k.windows(fx1, fz1, fx2, fz2, 2, 1, 3, "orange_stained_glass")
    k.fill(fx1 + 3, 1, fz1 + 2, fx1 + 3, 3, fz2 - 2, "light_blue_concrete")    # maze walls inside
    k.fill(fx1 + 6, 1, fz1 + 1, fx1 + 6, 3, fz2 - 3, "light_blue_concrete")
    k.air(fx1 + 3, 1, fz1 + 4, fx1 + 3, 2, fz1 + 4)
    k.fill(fx1 - 1, 5, fz1 - 1, fx2 + 1, 5, fz2 + 1, "magenta_concrete")
    k.set((fx1 + fx2) // 2, 6, (fz1 + fz2) // 2, "gold_block")
    k.reserve(fx1, fz1, fx2, fz2, 1)
    # ---- bumper cars (south-east) under a striped roof
    bx1, bz1, bx2, bz2 = 40, 42, 58, 56
    k.paint(bx1, bz1, bx2, bz2, "gray_concrete")
    k.fill(bx1, 1, bz1, bx2, 1, bz2, "yellow_concrete"); k.air(bx1 + 1, 1, bz1 + 1, bx2 - 1, 1, bz2 - 1)
    k.air(bx1, 1, bz1 + 6, bx1, 1, bz1 + 8); k.air(bx1 + 8, 1, bz1, bx1 + 10, 1, bz1)
    for px in (bx1, bx1 + 9, bx2):
        for pz in (bz1, bz2):
            k.fill(px, 1, pz, px, 5, pz, "white_concrete")
    for x in range(bx1, bx2 + 1):
        k.fill(x, 6, bz1, x, 6, bz2, "blue_wool" if (x // 2) % 2 else "white_wool")
    cars = ["red_concrete", "lime_wool", "orange_concrete", "cyan_concrete", "purple_concrete"]
    for i, (x, z) in enumerate(((43, 45), (49, 44), (54, 47), (45, 51), (51, 52), (55, 53))):
        c = cars[i % len(cars)]
        k.fill(x, 1, z, x + 1, 1, z + 1, c); k.set(x, 2, z + 1, "black_concrete")
    k.reserve(bx1, bz1, bx2, bz2)
    # ---- fountain (north-west)
    fx, fz = 12, 23
    k.disc(fx, fz, 6, 0, "smooth_stone")
    k.ring(fx, fz, 3.6, 4.6, 1, 1, "quartz_bricks")
    k.disc(fx, fz, 3.5, 1, "water")
    k.fill(fx, 1, fz, fx, 3, fz, "quartz_pillar"); k.set(fx, 4, fz, "sea_lantern")
    k.disc(fx, fz, 1, 1, "quartz_bricks"); k.set(fx, 1, fz, "quartz_pillar")
    k.reserve(fx - 5, fz - 5, fx + 5, fz + 5)
    for x, z, f in ((fx - 6, fz, "east"), (fx + 6, fz, "west")):
        k.set(x, 1, z, _st(k, "oak_stairs", f))
    # ---- food stalls around the plaza and along the avenue
    stripes = [("red_wool", "white_wool"), ("yellow_wool", "white_wool"), ("blue_wool", "white_wool"),
               ("lime_wool", "white_wool"), ("orange_wool", "white_wool"), ("pink_wool", "white_wool")]
    _stall(k, 36, 46, "w", *stripes[1])
    _stall(k, 15, 35, "n", *stripes[3]); _stall(k, 45, 24, "s", *stripes[4])
    _stall(k, 44, 37, "n", *stripes[5]); _stall(k, 19, 23, "s", *stripes[2])
    # ---- ticket booths and the entrance arch
    for x in (22, 39):
        k.box(x, 1, 57, x + 3, 3, 60, "white_concrete")
        k.fill(x + 1, 2, 57, x + 2, 2, 57, "glass"); k.door(x, 57, x + 3, 60, "w" if x > 30 else "e", w=1, h=2)
        for i in range(4):
            k.fill(x + i, 4, 56, x + i, 4, 61, "red_wool" if i % 2 else "yellow_wool")
        k.reserve(x, 56, x + 3, 61)
    for x in (26, 37):
        k.fill(x, 1, 60, x, 8, 61, "red_concrete")
        k.set(x, 9, 60, "gold_block"); k.set(x, 9, 61, "gold_block")
    k.fill(26, 9, 60, 37, 10, 61, "white_concrete")
    for x in range(27, 37):
        k.set(x, 10, 60, ["red_concrete", "yellow_concrete", "blue_concrete", "lime_wool"][x % 4])
    k.fill(30, 11, 60, 33, 11, 61, "yellow_concrete"); k.fill(31, 12, 60, 32, 12, 61, "red_concrete")
    k.reserve(26, 59, 37, 62)
    # ---- balloon carts and game booths (north-east)
    bal = ["red_wool", "yellow_wool", "blue_wool", "lime_wool", "pink_wool", "orange_wool", "purple_wool"]

    def balloons(x, z):
        k.fill(x, 1, z, x + 1, 1, z, "spruce_planks")
        k.fill(x, 2, z, x, 3, z, _chain(k, "y")); k.fill(x + 1, 2, z, x + 1, 4, z, _chain(k, "y"))
        for i in range(r.randint(5, 8)):
            bx, bz = x + r.randint(-1, 2), z + r.randint(-1, 1)
            top = r.randint(4, 6)
            if not k.a[bx, top, bz]:
                k.set(bx, top, bz, r.choice(bal))
    for p in ((50, 19), (40, 39), (24, 19), (12, 33)):
        if k.free(p[0] - 1, p[1] - 1, p[0] + 2, p[1] + 1):
            balloons(*p); k.reserve(p[0] - 1, p[1] - 1, p[0] + 2, p[1] + 1)
    # ring-toss booths (north-east corner)
    for x, z in ((49, 4), (54, 4), (59, 4)):
        k.fill(x, 1, z, x + 3, 1, z, "spruce_planks"); k.fill(x, 1, z + 2, x + 3, 3, z + 2, "spruce_planks")
        for i in range(4):
            k.fill(x + i, 4, z, x + i, 4, z + 2, "purple_wool" if i % 2 else "yellow_wool")
        k.set(x + 1, 2, z, "flower_pot"); k.set(x + 2, 2, z, "white_carpet")
        k.reserve(x, z, x + 3, z + 2)
    # ---- teacups ride (east)
    tx, tz = 54, 22
    k.disc(tx, tz, 5, 0, "light_blue_concrete")
    k.ring(tx, tz, 4.6, 5.6, 0, 0, "white_concrete")
    k.fill(tx, 1, tz, tx, 2, tz, "quartz_pillar"); k.set(tx, 3, tz, "chiseled_quartz_block"); k.set(tx, 4, tz, "lantern")
    cups = ["pink_terracotta", "yellow_terracotta", "lime_terracotta", "orange_terracotta", "purple_terracotta"]
    for i in range(5):
        a = i * 2 * math.pi / 5 + 0.3
        px, pz = int(round(tx + 3 * math.cos(a))), int(round(tz + 3 * math.sin(a)))
        k.fill(px, 1, pz, px + 1, 1, pz + 1, cups[i]); k.fill(px, 2, pz, px + 1, 2, pz + 1, cups[i])
        k.set(px, 2, pz, "white_concrete")
    k.reserve(tx - 5, tz - 5, tx + 5, tz + 5)
    # ---- ghost house (north-west): black walls, purple turrets, a dark maze inside
    gx1, gz1, gx2, gz2 = 3, 2, 15, 11
    k.box(gx1, 1, gz1, gx2, 5, gz2, "black_concrete", roof="deepslate_tiles")
    k.fill(gx1, 5, gz1, gx2, 5, gz2, "purple_terracotta"); k.air(gx1 + 1, 5, gz1 + 1, gx2 - 1, 5, gz2 - 1)
    for px, pz in ((gx1, gz1), (gx2 - 1, gz1), (gx1, gz2 - 1), (gx2 - 1, gz2 - 1)):
        k.fill(px, 1, pz, px + 1, 8, pz + 1, "purple_concrete")
        k.fill(px, 9, pz, px + 1, 9, pz + 1, "deepslate_tile_slab")
        k.set(px, 7, pz, "purple_stained_glass")
    k.door(gx1, gz1, gx2, gz2, "s", w=2); k.door(gx1, gz1, gx2, gz2, "e", w=2)
    k.windows(gx1, gz1, gx2, gz2, 3, 1, 3, "purple_stained_glass")
    k.fill(gx1 + 4, 1, gz1 + 1, gx1 + 4, 4, gz2 - 3, "obsidian")
    k.fill(gx1 + 8, 1, gz1 + 3, gx1 + 8, 4, gz2 - 1, "obsidian")
    k.reserve(gx1, gz1, gx2, gz2, 1)
    # ---- hedges and planters for cover on the lawns
    def hedge(x, z):
        if r.random() < 0.5:
            k.fill(x, 1, z, x + 3, 2, z, "oak_leaves")
        else:
            k.fill(x, 1, z, x, 2, z + 3, "oak_leaves")
    grass = (k.a[:, 0, :] == k.b("grass_block")) & _rect(n, 3, 3, n - 4, n - 4)
    _mscatter(k, grass, 10, hedge, 4, 4, 1)
    # ---- park props on the paths and lawns: vending machines, popcorn carts, planters, photo boards
    def prop(x, z):
        c = r.random()
        if c < 0.25:
            col = r.choice(["red_concrete", "blue_concrete", "yellow_concrete"])
            k.set(x, 1, z, col); k.set(x, 2, z, "glass"); k.set(x + 1, 1, z, col); k.set(x + 1, 2, z, col)
        elif c < 0.5:
            k.fill(x, 1, z, x + 1, 1, z, "red_concrete"); k.fill(x, 2, z, x + 1, 2, z, "glass")
            k.fill(x, 3, z, x + 1, 3, z, "white_concrete")
        elif c < 0.75:
            k.fill(x, 1, z, x + 1, 1, z + 1, "spruce_planks"); k.fill(x, 2, z, x + 1, 2, z + 1, "flowering_azalea_leaves")
        else:
            col = r.choice(["pink_wool", "cyan_wool", "orange_wool"])
            k.fill(x, 1, z, x + 2, 3, z, col); k.set(x + 1, 2, z, "air"); k.set(x + 1, 3, z, "yellow_wool")
    _mscatter(k, ~k.occ & _rect(n, 3, 3, n - 4, n - 4), 20, prop, 3, 2, 1)
    # ---- trees, flowers, lamps, benches
    lawn = (k.a[:, 0, :] == k.b("grass_block")) & ~k.occ
    _mscatter(k, lawn, 7, lambda x, z: k.tree(x, z, r.choice(["cherry", "birch", "oak"]), 5), 1, 1, 2)
    k.flowers(2, 2, n - 3, n - 3, 0.04, ("poppy", "dandelion", "cornflower", "allium", "pink_tulip", "orange_tulip"))
    for x, z in ((27, 21), (37, 21), (20, 36), (44, 30), (27, 42), (37, 42), (27, 55), (36, 55)):
        if k.empty(x, z, x, z):
            k.lamp(x, z, 4, "iron_bars", "sea_lantern")
    lawn = (k.a[:, 0, :] != k.b("grass_block")) & ~k.occ & ~_grow(k.occ, 1)
    _mscatter(k, lawn & _rect(n, 3, 3, n - 4, n - 4), 6, lambda x, z: k.bench(x, z, True, "oak_stairs"), 3, 1, 1)
    return {}


# ============================================================================================== 6. library
@design("library")
def library(k):
    """Grand library: one great hall under a dark oak ceiling; bookshelf aisles in the west (rows east-west) and east
    (rows north-south) wings, a reading room with tables and lecterns in the north, the librarian's desk in the
    entrance hall in the south, and the central atrium with a globe under a glass dome, ringed by a gallery at y 5
    (stairs and ladders up). Tall stained-glass windows in every outer wall."""
    n, r = k.n, k.r
    C = 10
    k.ground("dark_oak_planks")
    # ---- shell: walls, windows, ceiling, roof, dome
    k.border(C - 1, "stone_bricks")
    for i in range(0, n, 7):
        for x1, z1 in ((i, 0), (i, n - 1), (0, i), (n - 1, i)):
            k.fill(x1, 1, z1, x1, C - 1, z1, "stripped_dark_oak_log")
    glass = ["red_stained_glass", "orange_stained_glass", "yellow_stained_glass", "blue_stained_glass", "purple_stained_glass"]
    for i in range(3, n - 4, 7):
        for side in range(4):
            for j in (0, 1):
                for y in range(2, C - 1):
                    g = glass[(y + i // 7) % len(glass)] if y not in (2, C - 2) else "light_blue_stained_glass"
                    p = i + 1 + j
                    if p >= n - 1:
                        continue
                    x, z = ((p, 0), (p, n - 1), (0, p), (n - 1, p))[side]
                    k.set(x, y, z, g)
    k.fill(0, C, 0, n - 1, C, n - 1, "dark_oak_planks")
    k.fill(0, C + 1, 0, n - 1, C + 1, n - 1, "deepslate_tiles")
    for i in range(0, n, 8):
        k.fill(1, C - 1, i, n - 2, C - 1, i, k.b("stripped_dark_oak_log", axis="x"))      # ceiling beams
    for z in range(4, n - 4, 6):                                                          # roof lights over the aisles
        k.fill(3, C, z + 3, 14, C + 1, z + 4, "glass")
    for x in (52, 57):
        k.fill(x, C, 3, x + 1, C + 1, n - 4, "glass")
    k.fill(0, C + 2, 0, n - 1, C + 2, 0, "stone_brick_wall"); k.fill(0, C + 2, n - 1, n - 1, C + 2, n - 1, "stone_brick_wall")
    k.fill(0, C + 2, 0, 0, C + 2, n - 1, "stone_brick_wall"); k.fill(n - 1, C + 2, 0, n - 1, C + 2, n - 1, "stone_brick_wall")
    cx, cz = 32, 32
    RD = 10.5
    for x in range(cx - 11, cx + 12):
        for z in range(cz - 11, cz + 12):
            d = math.hypot(x - cx, z - cz)
            if d > RD:
                continue
            k.air(x, C, z, x, C + 1, z)
            h = int(round(math.sqrt(max(RD * RD - d * d, 0)) * 0.9))
            d2 = math.hypot(x - cx, z - cz) + 1
            h_out = int(round(math.sqrt(max(RD * RD - d2 * d2, 0)) * 0.9)) if d2 <= RD else 0
            ang = math.degrees(math.atan2(z - cz, x - cx)) % 45
            blk = "waxed_cut_copper" if (ang < 6 or ang > 39) else "glass"
            for y in range(C + h_out, C + h + 1):
                if y < 30:
                    k.set(x, y, z, blk)
    k.ring(cx, cz, RD - 0.4, RD + 0.9, C, C + 1, "waxed_cut_copper")
    # ---- atrium floor (compass rose) and the gallery ring at y 5
    A1, A2, G1, G2 = 22, 42, 18, 46
    k.paint(A1, A1, A2, A2, "polished_andesite")
    k.ring(cx, cz, 9, 10, 0, 0, "polished_diorite")
    k.ring(cx, cz, 5, 5.8, 0, 0, "polished_diorite")
    k.line(cx - 9, cz, cx + 9, cz, 1, 0, "chiseled_stone_bricks"); k.line(cx, cz - 9, cx, cz + 9, 1, 0, "chiseled_stone_bricks")
    gal = _rect(n, G1, G1, G2, G2) & ~_rect(n, A1, A1, A2, A2)
    _put(k, gal, 5, "dark_oak_planks")
    inner = gal & _grow(_rect(n, A1, A1, A2, A2), 1)
    _put(k, inner, 6, "dark_oak_fence")
    outer = gal & ~_rect(n, G1 + 1, G1 + 1, G2 - 1, G2 - 1)
    _put(k, outer, 6, "dark_oak_fence")
    for i in range(G1, G2 + 1, 6):                          # bookshelf screens on the outer edge of the gallery
        for x1, z1, x2, z2 in ((i, G1, i + 2, G1), (i, G2, i + 2, G2), (G1, i, G1, i + 2), (G2, i, G2, i + 2)):
            if (i // 6) % 2:
                k.fill(x1, 6, z1, min(x2, G2), 8, min(z2, G2), "bookshelf")
    for x in range(G1, G2 + 1, 4):                          # pillars under the gallery
        for z in (G1, A1 - 1, A2 + 1, G2):
            k.fill(x, 1, z, x, 4, z, "stripped_dark_oak_log")
            k.fill(z, 1, x, z, 4, x, "stripped_dark_oak_log")
    # stairs up from the atrium floor, ladders from the wings
    k.stairs_run(A1 + 4, 1, A2 - 1, "w", 5, "dark_oak_stairs")
    k.air(A1 - 1, 6, A2 - 1, A1 - 1, 7, A2 - 1)
    k.stairs_run(A2 - 4, 1, A1 + 1, "e", 5, "dark_oak_stairs")
    k.air(A2 + 1, 6, A1 + 1, A2 + 1, 7, A1 + 1)
    k.fill(G1, 1, cz, G1, 4, cz, "stripped_dark_oak_log"); k.fill(G2, 1, cz, G2, 4, cz, "stripped_dark_oak_log")
    k.ladder(G1 - 1, cz, 1, 5, "w"); k.air(G1, 6, cz, G1, 7, cz)
    k.ladder(G2 + 1, cz, 1, 5, "e"); k.air(G2, 6, cz, G2, 7, cz)
    # ---- the globe on its pedestal, hung from the dome by a chain
    k.fill(cx - 1, 1, cz - 1, cx + 1, 1, cz + 1, "chiseled_quartz_block")
    k.set(cx, 2, cz, "quartz_pillar")
    rng = _rng(k)
    for x in range(cx - 3, cx + 4):
        for y in range(3, 9):
            for z in range(cz - 3, cz + 4):
                if (x - cx) ** 2 + (y - 5.5) ** 2 + (z - cz) ** 2 <= 2.7 ** 2:
                    land = math.sin(x * 1.3 + z * 0.7) + math.cos(y * 1.1 - z * 0.9) > 0.6
                    k.set(x, y, z, "green_wool" if land else "blue_wool")
    for y in range(3, 9):
        k.set(cx + 3, y, cz, "gold_block") if 4 <= y <= 7 else None
    k.fill(cx, 9, cz, cx, 18, cz, _chain(k, "y"))
    for x, z in ((cx - 7, cz - 7), (cx + 7, cz - 7), (cx - 7, cz + 7), (cx + 7, cz + 7)):
        k.fill(x, 1, z, x, 1, z, "polished_andesite"); k.set(x, 2, z, "lantern")
    k.reserve(cx - 3, cz - 3, cx + 3, cz + 3)
    # ---- west wing: rows east-west
    for z in range(4, n - 4, 6):
        k.fill(3, 1, z, 14, 4, z + 1, "bookshelf")
        k.fill(3, 5, z, 14, 5, z + 1, "dark_oak_slab")
        k.fill(3, 1, z, 3, 4, z + 1, "stripped_dark_oak_log"); k.fill(14, 1, z, 14, 4, z + 1, "stripped_dark_oak_log")
        k.air(8, 1, z, 9, 5, z + 1)
    # ---- east wing: rows north-south
    for x in (50, 55, 60):
        for z1, z2 in ((3, 13), (17, 29), (34, 46), (50, 60)):
            k.fill(x, 1, z1, x + 1, 4, z2, "bookshelf")
            k.fill(x, 5, z1, x + 1, 5, z2, "dark_oak_slab")
            k.fill(x, 1, z1, x + 1, 4, z1, "stripped_dark_oak_log"); k.fill(x, 1, z2, x + 1, 4, z2, "stripped_dark_oak_log")
    k.reserve(1, 1, 16, n - 2); k.reserve(48, 1, n - 2, n - 2)
    # carpets down the wing aisles
    for z in range(4, n - 4, 6):
        for x in range(2, 16):
            if not k.a[x, 1, z + 2]:
                k.set(x, 1, z + 2, "red_carpet")
    for x in (53, 58):
        for z in range(2, n - 2):
            if not k.a[x, 1, z]:
                k.set(x, 1, z, "red_carpet")
    # ---- reading room (north middle)
    rx1, rz1, rx2, rz2 = 19, 1, 45, 15
    k.fill(rx1, 1, rz2, rx2, 3, rz2, "bookshelf")
    for x in range(rx1 + 3, rx2, 8):
        k.air(x, 1, rz2, x + 1, 3, rz2)
    k.fill(rx1, 4, rz2, rx2, 4, rz2, "dark_oak_slab")
    for tx in (22, 30, 38):
        for tz in (4, 10):
            k.fill(tx, 1, tz, tx + 4, 1, tz + 1, k.b("dark_oak_slab", type="top"))
            k.set(tx + 2, 2, tz, "lantern")
            k.set(tx + 1, 2, tz + 1, k.b("lectern", facing="north", has_book="true", powered="false"))
            for sx in (tx + 1, tx + 3):
                k.set(sx, 1, tz - 1, _st(k, "spruce_stairs", "north"))
                k.set(sx, 1, tz + 2, _st(k, "spruce_stairs", "south"))
            k.reserve(tx, tz - 1, tx + 4, tz + 2)
    k.fill(rx1, 1, 2, rx1, 1, 13, "bookshelf"); k.fill(rx2, 1, 2, rx2, 1, 13, "bookshelf")
    k.air(rx1, 1, 7, rx1, 1, 8); k.air(rx2, 1, 7, rx2, 1, 8)
    # ---- entrance hall (south middle): the librarian's desk, catalogue cabinets, plants
    dx1, dz1, dx2, dz2 = 27, 52, 37, 55
    k.fill(dx1, 1, dz1, dx2, 1, dz1, "polished_andesite"); k.fill(dx1, 1, dz1, dx1, 1, dz2, "polished_andesite")
    k.fill(dx2, 1, dz1, dx2, 1, dz2, "polished_andesite")
    k.fill(dx1, 2, dz1, dx2, 2, dz1, "dark_oak_slab"); k.fill(dx1, 2, dz1, dx1, 2, dz2, "dark_oak_slab")
    k.fill(dx2, 2, dz1, dx2, 2, dz2, "dark_oak_slab")
    k.set(dx1 + 3, 3, dz1, "lantern"); k.set(dx2 - 3, 3, dz1, k.b("lectern", facing="south", has_book="true", powered="false"))
    k.set(cx, 1, dz1 + 2, _st(k, "dark_oak_stairs", "north"))
    k.reserve(dx1, dz1, dx2, dz2)
    for x in range(20, 26, 2):
        for z in (58, 60):
            k.fill(x, 1, z, x + 1, 3, z, "barrel" if (x + z) % 4 else "chiseled_bookshelf")
    for x in range(39, 45, 2):
        for z in (58, 60):
            k.fill(x, 1, z, x + 1, 3, z, "barrel")
    k.reserve(20, 58, 25, 61); k.reserve(39, 58, 44, 61)
    for x, z in ((20, 48), (44, 48), (20, 56), (44, 56)):
        k.set(x, 1, z, "polished_andesite"); k.set(x, 2, z, "potted_fern")
    for x, z in ((22, 51), (41, 51), (22, 55), (41, 55)):                     # display cases
        k.fill(x, 1, z, x + 1, 1, z, "polished_andesite"); k.fill(x, 2, z, x + 1, 2, z, "glass")
        k.reserve(x, z, x + 1, z)
    for x, z in ((25, 25), (38, 25), (25, 38), (38, 38)):                     # low shelves in the atrium
        k.fill(x, 1, z, x + 1, 2, z + 1, "bookshelf"); k.fill(x, 3, z, x + 1, 3, z + 1, "dark_oak_slab")
    k.fill(30, 1, 61, 34, 1, 61, "red_carpet")
    # ---- chandeliers
    for x in range(8, n - 8, 12):
        for z in range(8, n - 8, 12):
            if A1 - 1 <= x <= A2 + 1 and A1 - 1 <= z <= A2 + 1:
                continue
            if not k.a[x, C - 1, z]:
                k.set(x, C - 1, z, _chain(k, "y"))
                k.set(x, C - 2, z, _hang(k))
    # ---- reading benches around the atrium and in the wings' cross aisles
    for x, z, f in ((A1 + 2, cz - 3, "east"), (A1 + 2, cz + 3, "east"), (A2 - 2, cz - 3, "west"), (A2 - 2, cz + 3, "west")):
        k.fill(x, 1, z - 1, x, 1, z + 1, _st(k, "dark_oak_stairs", f))
    return {}


# ============================================================================================== 7. bamboo
def _bamboo(k, x, z, h):
    for y in range(1, h + 1):
        leaves = "large" if y >= h - 1 else ("small" if y >= h - 3 else "none")
        k.set(x, y, z, k.b("bamboo", age="1" if h > 8 else "0", leaves=leaves, stage="1"))


def _torii(k, x1, x2, z):
    """Red torii gate across the path x1..x2 at z (posts at x1 and x2)."""
    for x in (x1, x2):
        k.fill(x, 1, z, x, 5, z, "red_concrete")
        k.set(x, 0, z, "stone_bricks")
    k.fill(x1 - 1, 4, z, x2 + 1, 4, z, "red_concrete")
    k.fill(x1 - 1, 6, z, x2 + 1, 6, z, "red_concrete")
    k.fill(x1 - 2, 7, z, x2 + 2, 7, z, "polished_blackstone_slab")
    k.set(x1 - 2, 7, z, _st(k, "polished_blackstone_stairs", "east", "top"))
    k.set(x2 + 2, 7, z, _st(k, "polished_blackstone_stairs", "west", "top"))
    k.set((x1 + x2) // 2, 5, z, "red_concrete")


def _toro(k, x, z):
    """Stone lantern."""
    k.set(x, 1, z, "stone_brick_wall")
    k.set(x, 2, z, "lantern")
    k.set(x, 3, z, "stone_brick_slab")


@design("bamboo")
def bamboo(k):
    """Bamboo garden: dense bamboo groves cut by dirt trails; a shrine on a stone terrace in the north reached through a
    row of red torii gates, a koi pond with an arched bridge and stepping stones in the south-west, a raked gravel garden
    with rocks in the south-east, a tea house with a veranda in the east, stone lanterns."""
    n, r = k.n, k.r
    rng = _rng(k)
    k.ground("grass_block", ["podzol", "rooted_dirt", "moss_block"], patches=35, rmin=1, rmax=3)
    # ---- trails through the groves
    trails = [[(32, 34), (28, 38), (22, 38), (16, 36), (6, 34)], [(32, 34), (36, 38), (44, 36), (50, 32), (51, 30)],
              [(32, 34), (32, 44), (30, 52), (32, 60)], [(42, 13), (50, 15), (56, 17)], [(22, 13), (14, 16), (8, 22), (4, 30)],
              [(28, 46), (36, 46), (40, 48)], [(58, 30), (60, 36), (58, 40)], [(6, 34), (4, 46), (6, 58), (14, 60)]]
    for pts in trails:
        k.curve(pts, 3, 0, "coarse_dirt")
    trail_mask = k.a[:, 0, :] == k.b("coarse_dirt")
    _speckle(k, rng, trail_mask, 0, ["packed_mud", "dirt"], 0.3)
    # ---- shrine terrace and hall (north)
    k.fill(23, 0, 2, 41, 1, 12, "stone_bricks")
    for x in range(23, 42):
        for z in range(2, 13):
            if r.random() < 0.12:
                k.set(x, 1, z, "mossy_stone_bricks")
    k.fill(29, 1, 13, 35, 1, 13, _st(k, "stone_brick_stairs", "north"))
    k.fill(29, 0, 13, 35, 0, 13, "stone_bricks")
    sx1, sz1, sx2, sz2 = 26, 3, 38, 9
    for x in range(sx1, sx2 + 1, 2):
        k.fill(x, 2, sz1, x, 4, sz1, "dark_oak_log"); k.fill(x, 2, sz2, x, 4, sz2, "dark_oak_log")
    for z in range(sz1, sz2 + 1, 2):
        k.fill(sx1, 2, z, sx1, 4, z, "dark_oak_log"); k.fill(sx2, 2, z, sx2, 4, z, "dark_oak_log")
    k.fill(sx1, 2, sz1, sx2, 4, sz1, "white_terracotta")
    k.fill(sx1, 2, sz1, sx1, 4, sz2, "white_terracotta"); k.fill(sx2, 2, sz1, sx2, 4, sz2, "white_terracotta")
    for x in range(sx1, sx2 + 1, 3):
        k.fill(x, 2, sz1, x, 4, sz1, "dark_oak_log")
    k.fill(sx1, 2, sz2, sx1, 4, sz2, "dark_oak_log"); k.fill(sx2, 2, sz2, sx2, 4, sz2, "dark_oak_log")
    for x in range(sx1 + 3, sx2, 3):
        k.fill(x, 2, sz2, x, 4, sz2, "dark_oak_log")                    # open front with posts
    k.fill(sx1, 5, sz1, sx2, 5, sz2, "dark_oak_planks")
    k.roof_pitched(sx1, sz1, sx2, sz2, 6, "deepslate_tile_stairs", "dark_oak_planks")
    k.fill(31, 2, sz1 + 1, 33, 2, sz1 + 2, "gold_block"); k.set(32, 3, sz1 + 1, "lantern")
    k.set(29, 2, sz1 + 2, "red_concrete"); k.set(35, 2, sz1 + 2, "red_concrete")
    k.set(32, 4, sz2, k.b("lantern", hanging="true"))
    k.reserve(22, 1, 42, 13)
    for x, z in ((24, 4), (40, 4), (24, 11), (40, 11)):
        k.set(x, 2, z, "stone_brick_wall"); k.set(x, 3, z, "lantern")
    # ---- sacred path with torii gates
    k.paint(30, 14, 34, 33, "gravel")
    k.paint(29, 14, 29, 33, "stone_bricks"); k.paint(35, 14, 35, 33, "stone_bricks")
    for z in (17, 24, 31):
        _torii(k, 29, 35, z)
    for z in (20, 28):
        _toro(k, 27, z); _toro(k, 37, z)
    k.reserve(26, 14, 38, 34)
    # ---- koi pond (south-west) with stepping stones and an arched bridge
    pond = _blob(k, 16, 45, 7.5, 0.2, margin=4)
    _put(k, pond, 0, "water")
    rim = _grow(pond, 1) & ~pond
    _speckle(k, rng, rim, 0, ["mossy_cobblestone", "stone", "moss_block", "gravel"], 0.8)
    for x, z in ((10, 41), (12, 40), (14, 41), (16, 40), (18, 41), (20, 40), (22, 41)):
        if pond[x, z]:
            k.set(x, 0, z, "stone"); k.set(x, 1, z, "smooth_stone_slab")
    zs = 48
    xs = [x for x in range(n) if pond[x, zs] or pond[x, zs + 1]]
    if xs:
        a, b = min(xs) - 1, max(xs) + 1
        for x in range(a, b + 1):
            for z in (zs, zs + 1):
                if x in (a, b):
                    k.set(x, 1, z, _st(k, "spruce_stairs", "east" if x == a else "west"))
                elif x in (a + 1, b - 1):
                    k.set(x, 1, z, "spruce_planks"); k.set(x, 2, z, _st(k, "spruce_stairs", "east" if x == a + 1 else "west"))
                else:
                    k.set(x, 2, z, "spruce_planks")
            if a + 1 < x < b - 1:
                k.set(x, 3, zs - 1, "red_concrete" if (x - a) % 3 == 0 else "spruce_fence")
                k.set(x, 3, zs + 2, "red_concrete" if (x - a) % 3 == 0 else "spruce_fence")
                k.set(x, 2, zs - 1, k.b("spruce_slab", type="top")); k.set(x, 2, zs + 2, k.b("spruce_slab", type="top"))
        k.reserve(a, zs - 1, b, zs + 2)
    wat = (k.a[:, 0, :] == k.b("water")) & ~k.a[:, 1, :].astype(bool)
    sel = wat & (rng.random((n, n)) < 0.12)
    _put(k, sel, 1, "lily_pad")
    k.occ |= _grow(pond, 2)
    for x, z in ((7, 37), (25, 52), (6, 53)):
        _toro(k, x, z)
    k.tree(24, 38, "cherry", 5)
    # ---- raked gravel garden (south-east)
    gx1, gz1, gx2, gz2 = 41, 40, 59, 58
    k.paint(gx1, gz1, gx2, gz2, "gravel")
    rocks = [(46, 45), (54, 50), (48, 54)]
    for x in range(gx1 + 1, gx2):
        for z in range(gz1 + 1, gz2):
            d = min(math.hypot(x - a, z - b) for a, b in rocks)
            k.set(x, 0, z, "light_gray_concrete_powder" if int(d) % 2 == 0 and d > 2 else "white_concrete_powder")
    for x, z in rocks:
        k.rock(x, z, 1, "andesite")
        k.set(x, 3, z, "moss_carpet") if k.a[x, 2, z] else None
    k.fill(gx1, 0, gz1, gx2, 0, gz1, "polished_andesite"); k.fill(gx1, 0, gz2, gx2, 0, gz2, "polished_andesite")
    k.fill(gx1, 0, gz1, gx1, 0, gz2, "polished_andesite"); k.fill(gx2, 0, gz1, gx2, 0, gz2, "polished_andesite")
    k.fill(gx2, 1, gz1, gx2, 2, gz2, "mud_bricks"); k.fill(gx1, 1, gz2, gx2, 2, gz2, "mud_bricks")
    k.fill(gx2, 3, gz1, gx2, 3, gz2, "dark_oak_slab"); k.fill(gx1, 3, gz2, gx2, 3, gz2, "dark_oak_slab")
    k.air(gx2, 1, 48, gx2, 3, 49); k.air(50, 1, gz2, 51, 3, gz2)
    k.reserve(gx1, gz1, gx2, gz2)
    _toro(k, 40, 39)
    # ---- tea house (east) with veranda
    tx1, tz1, tx2, tz2 = 45, 18, 57, 28
    k.fill(tx1, 1, tz1, tx2, 1, tz2, k.b("spruce_slab", type="top"))
    ix1, iz1, ix2, iz2 = tx1 + 2, tz1 + 2, tx2 - 2, tz2 - 2
    k.fill(ix1, 1, iz1, ix2, 1, iz2, "birch_planks")
    k.fill(ix1, 2, iz1, ix2, 4, iz2, "white_terracotta")
    k.air(ix1 + 1, 2, iz1 + 1, ix2 - 1, 4, iz2 - 1)
    for x in range(ix1, ix2 + 1, 2):
        k.fill(x, 2, iz1, x, 4, iz1, "stripped_spruce_log"); k.fill(x, 2, iz2, x, 4, iz2, "stripped_spruce_log")
    for z in range(iz1, iz2 + 1, 2):
        k.fill(ix1, 2, z, ix1, 4, z, "stripped_spruce_log"); k.fill(ix2, 2, z, ix2, 4, z, "stripped_spruce_log")
    k.air(ix1 + 3, 2, iz2, ix1 + 5, 3, iz2); k.air(ix1, 2, iz1 + 3, ix1, 3, iz1 + 4); k.air(ix2, 2, iz1 + 3, ix2, 3, iz1 + 4)
    for px, pz in ((tx1, tz1), (tx2, tz1), (tx1, tz2), (tx2, tz2), (tx1, (tz1 + tz2) // 2), (tx2, (tz1 + tz2) // 2)):
        k.fill(px, 2, pz, px, 4, pz, "stripped_spruce_log")
    k.fill(tx1, 5, tz1, tx2, 5, tz2, "spruce_planks")
    k.roof_pitched(tx1, tz1, tx2, tz2, 6, "dark_oak_stairs", "dark_oak_planks")
    k.fill(ix1 + 3, 2, iz1 + 2, ix1 + 5, 2, iz1 + 3, k.b("spruce_slab", type="bottom"))
    k.set(ix1 + 4, 3, iz1 + 2, "flower_pot")
    for x, z in ((ix1 + 2, iz1 + 2), (ix1 + 6, iz1 + 3), (ix1 + 4, iz1 + 5)):
        k.set(x, 2, z, "red_carpet")
    k.reserve(tx1 - 1, tz1 - 1, tx2 + 1, tz2 + 1)
    for x, z in ((44, 17), (44, 30)):
        _toro(k, x, z)
    keep = _grow(trail_mask, 1) | _grow(k.occ, 1)
    # ---- the bamboo groves
    grove = (_noise(k, rng, 9) > 0.33) & ~keep & _rect(n, 1, 1, n - 2, n - 2)
    soil = np.isin(k.a[:, 0, :], [k.b("grass_block"), k.b("podzol"), k.b("rooted_dirt"), k.b("moss_block")])
    stalks = grove & soil & (rng.random((n, n)) < 0.5) & ~k.a[:, 1, :].astype(bool)
    for x, z in zip(*np.nonzero(stalks)):
        _bamboo(k, int(x), int(z), r.randint(6, 13))
    # loose stalks along the edges and ferns
    edge = _grow(grove, 1) & ~grove & ~keep & soil & ~k.a[:, 1, :].astype(bool)
    for x, z in zip(*np.nonzero(edge & (rng.random((n, n)) < 0.12))):
        _bamboo(k, int(x), int(z), r.randint(3, 7))
    gm = np.isin(k.a[:, 0, :], [k.b("grass_block"), k.b("podzol"), k.b("moss_block")]) & ~k.a[:, 1, :].astype(bool)
    _put(k, gm & (rng.random((n, n)) < 0.08), 1, "fern")
    _put(k, gm & (rng.random((n, n)) < 0.06) & ~k.a[:, 1, :].astype(bool), 1, "short_grass")
    # stone lanterns at trail crossings
    for x, z in ((20, 41), (44, 33), (12, 20), (52, 14), (38, 49)):
        if k.empty(x, z, x, z) and k.name(x, 0, z) != "water":
            _toro(k, x, z)
    return {}


# ============================================================================================== 8. market
MK_LINES = [(5, 7), (17, 19), (30, 33), (44, 46), (56, 58)]
MK_BLOCKS = [(8, 16), (20, 29), (34, 43), (47, 55)]
MK_AWN = [("red_wool", "white_wool"), ("yellow_wool", "red_wool"), ("blue_wool", "white_wool"), ("lime_wool", "yellow_wool"),
          ("orange_wool", "white_wool"), ("purple_wool", "pink_wool"), ("cyan_wool", "white_wool"), ("pink_wool", "white_wool"),
          ("green_wool", "white_wool"), ("red_wool", "yellow_wool"), ("magenta_wool", "white_wool"), ("light_blue_wool", "blue_wool")]
MK_GOODS = ["melon", "pumpkin", "hay_block", "barrel", "smoker", "cauldron", "composter", "spruce_planks"]


def _mk_block(k, x1, z1, x2, z2, i):
    """A block of stalls: counters on its edge facing the alleys, vendor space behind, store room in the core, striped
    awning (y 4, overhanging the alley by one), lanterns under the awning edge."""
    r = k.r
    c1, c2 = MK_AWN[i % len(MK_AWN)]
    k.paint(x1, z1, x2, z2, "spruce_planks")
    # counters around the edge with posts every 3 and an opening per side
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                along = x - x1 if z in (z1, z2) else z - z1
                if along % 4 == 0 or (x in (x1, x2) and z in (z1, z2)):
                    k.fill(x, 1, z, x, 3, z, "dark_oak_fence")
                else:
                    g = r.choice(MK_GOODS)
                    if g == "smoker":
                        face = "north" if z == z1 else "south" if z == z2 else "west" if x == x1 else "east"
                        k.set(x, 1, z, k.b("smoker", facing=face, lit="true"))
                    else:
                        k.set(x, 1, z, g if g != "spruce_planks" else k.b("spruce_slab", type="top"))
                    c = r.random()
                    if c < 0.15:
                        k.set(x, 2, z, "lantern")
                    elif c < 0.3:
                        k.set(x, 2, z, r.choice(["flower_pot", "potted_poppy", "potted_cactus", "decorated_pot"]))
    for x, z in (((x1 + x2) // 2, z1), ((x1 + x2) // 2 + 1, z2), (x1, (z1 + z2) // 2 + 1), (x2, (z1 + z2) // 2)):
        if k.name(x, 1, z) != "dark_oak_fence":
            k.air(x, 1, z, x, 2, z)
    # store room in the core
    if x2 - x1 >= 7 and z2 - z1 >= 7:
        k.fill(x1 + 2, 1, z1 + 2, x2 - 2, 3, z2 - 2, "spruce_planks")
        k.fill(x1 + 2, 2, z1 + 2, x2 - 2, 2, z2 - 2, "stripped_spruce_wood")
        for x in range(x1 + 3, x2 - 2, 2):
            k.set(x, 2, z1 + 2, "barrel"); k.set(x, 2, z2 - 2, "barrel")
    # awning: striped outer ring at y 4 (overhang), raised middle at y 5
    for x in range(x1 - 1, x2 + 2):
        col = c1 if (x // 2) % 2 == 0 else c2
        k.fill(x, 4, z1 - 1, x, 4, z2 + 1, col)
        if x1 + 1 <= x <= x2 - 1:
            k.fill(x, 5, z1 + 1, x, 5, z2 - 1, col)
    for x in range(x1 - 1, x2 + 2, 3):
        for z in (z1 - 1, z2 + 1):
            k.set(x, 3, z, _hang(k))
    for z in range(z1 + 2, z2, 3):
        for x in (x1 - 1, x2 + 1):
            k.set(x, 3, z, _hang(k))
    k.reserve(x1, z1, x2, z2)


@design("market")
def market(k):
    """Night market: twelve stall blocks with striped awnings in a grid of narrow alleys strung with lights and paper
    lanterns, shophouses with lit windows and neon signs around the edge, a central square with a stage, food carts
    and tables, and a gate at the west and east ends of the main street."""
    n, r = k.n, k.r
    rng = _rng(k)
    k.ground("stone_bricks")
    allm = np.ones((n, n), bool)
    _speckle(k, rng, allm, 0, ["cracked_stone_bricks", "andesite", "polished_andesite", "cobblestone"], 0.3)
    for a, b in MK_LINES[2:3]:
        k.paint(0, a, n - 1, b, "polished_andesite"); k.paint(a, 0, b, n - 1, "polished_andesite")
    # ---- shophouses around the edge
    fac = ["bricks", "red_terracotta", "white_terracotta", "orange_terracotta", "yellow_terracotta", "light_gray_terracotta",
           "pink_terracotta", "brown_terracotta"]
    lit = ["ochre_froglight", "pearlescent_froglight", "glowstone", "yellow_stained_glass", "orange_stained_glass"]
    neon = ["red_stained_glass", "magenta_stained_glass", "cyan_stained_glass", "lime_stained_glass", "pink_stained_glass"]
    seg = 0
    for side in range(4):
        for a in range(0, n, 8):
            seg += 1
            blk = fac[(seg * 3) % len(fac)]
            h = r.choice([5, 6, 6, 7])
            if side == 0:
                box = (a, 0, a + 7, 4)
            elif side == 1:
                box = (a, n - 5, a + 7, n - 1)
            elif side == 2:
                box = (0, a, 4, a + 7)
            else:
                box = (n - 5, a, n - 1, a + 7)
            bx1, bz1, bx2, bz2 = box
            k.fill(bx1, 1, bz1, bx2, h, bz2, blk)
            k.fill(bx1, h + 1, bz1, bx2, h + 1, bz2, "dark_oak_slab")
            # windows on the inner face
            for t in range(1, 7, 2):
                for y in (2, 4) if h < 6 else (2, 4, 6):
                    if y == 2 and t == 3:
                        continue
                    w = lit[(seg + t + y) % len(lit)] if r.random() < 0.6 else "black_stained_glass"
                    if side == 0:
                        k.set(a + t, y, 4, w)
                    elif side == 1:
                        k.set(a + t, y, n - 5, w)
                    elif side == 2:
                        k.set(4, y, a + t, w)
                    else:
                        k.set(n - 5, y, a + t, w)
            # vertical neon sign
            if r.random() < 0.6:
                c = neon[seg % len(neon)]
                t = r.choice([2, 5])
                if side == 0:
                    k.fill(a + t, 3, 5, a + t, h - 1, 5, c)
                elif side == 1:
                    k.fill(a + t, 3, n - 6, a + t, h - 1, n - 6, c)
                elif side == 2:
                    k.fill(5, 3, a + t, 5, h - 1, a + t, c)
                else:
                    k.fill(n - 6, 3, a + t, n - 6, h - 1, a + t, c)
    k.reserve(0, 0, n - 1, 4); k.reserve(0, n - 5, n - 1, n - 1); k.reserve(0, 0, 4, n - 1); k.reserve(n - 5, 0, n - 1, n - 1)
    # ---- gates (west and east ends of the main street)
    for gx in (2, n - 3):
        x1, x2 = (0, 4) if gx == 2 else (n - 5, n - 1)
        k.air(x1, 1, 30, x2, 8, 33)
        k.paint(x1, 30, x2, 33, "polished_andesite")
        for z in (29, 34):
            k.fill(gx, 1, z, gx, 7, z, "red_concrete")
        k.fill(gx, 6, 29, gx, 7, 34, "red_concrete")
        k.fill(gx, 8, 28, gx, 8, 35, "dark_prismarine")
        k.set(gx, 8, 28, _st(k, "dark_prismarine_stairs", "south")); k.set(gx, 8, 35, _st(k, "dark_prismarine_stairs", "north"))
        k.fill(gx, 9, 30, gx, 9, 33, "dark_prismarine_slab")
        k.set(gx, 7, 31, "gold_block"); k.set(gx, 7, 32, "gold_block")
        for z in (30, 33):
            k.set(gx, 5, z, _hang(k))
    # ---- stall blocks
    i = 0
    for bi, (x1, x2) in enumerate(MK_BLOCKS):
        for bj, (z1, z2) in enumerate(MK_BLOCKS):
            if bi in (1, 2) and bj in (1, 2):
                continue
            _mk_block(k, x1, z1, x2, z2, i)
            i += 1
    # ---- string lights over the alleys
    lights = ["lantern", "ochre_froglight", "pearlescent_froglight", "verdant_froglight", "shroomlight"]
    for a, b in MK_LINES:
        for t in range(9, n - 9, 5):
            if 20 <= t <= 43 and (a, b) == MK_LINES[2]:
                continue
            # across alleys running along z (x = a..b) and along x (z = a..b)
            for (xa, za, xb, zb, axis) in ((a - 1, t, b + 1, t, "x"), (t, a - 1, t, b + 1, "z")):
                if 20 <= t <= 43 and 20 <= a <= 43:
                    continue
                k.fill(xa, 5, za, xb, 5, zb, _chain(k, axis))
                mx, mz = ((a + b) // 2, t) if axis == "x" else (t, (a + b) // 2)
                lt = lights[(t + a) % len(lights)]
                k.set(mx, 4, mz, _hang(k) if lt == "lantern" else k.b(lt, axis="y") if "froglight" in lt else lt)
    # ---- central square: paving, stage, food carts, tables
    S1, S2 = 20, 43
    k.paint(S1, S1, S2, S2, "polished_andesite")
    k.ring(31.5, 31.5, 9, 10, 0, 0, "red_terracotta")
    k.ring(31.5, 31.5, 5, 5.8, 0, 0, "red_terracotta")
    k.disc(31.5, 31.5, 2, 0, "chiseled_stone_bricks")
    k.fill(31, 1, 31, 32, 5, 32, "red_concrete"); k.fill(31, 6, 31, 32, 6, 32, "gold_block")
    k.fill(31, 7, 31, 32, 7, 32, k.b("ochre_froglight", axis="y"))
    k.fill(30, 8, 30, 33, 8, 33, "dark_prismarine_slab")
    for x, z in ((30, 30), (33, 30), (30, 33), (33, 33)):
        k.set(x, 7, z, _hang(k))
    k.reserve(30, 30, 33, 33)
    sx1, sz1, sx2, sz2 = 25, 21, 38, 25
    k.fill(sx1, 1, sz1, sx2, 1, sz2, "dark_oak_planks")
    k.fill(sx1 + 4, 1, sz2 + 1, sx2 - 4, 1, sz2 + 1, _st(k, "dark_oak_stairs", "north"))
    k.fill(sx1 - 1, 1, S1, sx2 + 1, 7, S1, "red_wool")
    k.fill(sx1 - 1, 2, S1, sx2 + 1, 2, S1, "yellow_wool"); k.fill(sx1 - 1, 7, S1, sx2 + 1, 7, S1, "yellow_wool")
    for x in range(sx1 + 1, sx2, 3):
        k.set(x, 5, S1, "gold_block")
    for x in (sx1 - 1, sx2 + 1):
        k.fill(x, 1, sz2, x, 7, sz2, "dark_oak_log")
        k.fill(x, 1, S1, x, 7, S1, "dark_oak_log")
    for x in range(sx1 - 1, sx2 + 2):
        k.fill(x, 8, S1, x, 8, sz2, "red_wool" if x % 2 else "black_wool")
    for x in range(sx1 + 1, sx2, 4):
        k.set(x, 7, sz2, _hang(k))
    for x in (sx1, sx2):
        k.fill(x, 2, sz1 + 1, x, 3, sz1 + 1, "note_block")
    k.reserve(sx1 - 1, S1, sx2 + 1, sz2 + 1)

    def cart(x, z, c):
        k.fill(x, 1, z, x + 2, 1, z + 1, "spruce_planks")
        k.set(x + 1, 1, z, k.b("smoker", facing="north", lit="true"))
        k.fill(x, 2, z, x, 3, z, "spruce_fence"); k.fill(x + 2, 2, z + 1, x + 2, 3, z + 1, "spruce_fence")
        k.fill(x, 4, z, x + 2, 4, z + 1, c)
        k.set(x + 1, 2, z + 1, "lantern")
    for (x, z), c in zip(((22, 30), (39, 33), (24, 39), (36, 39)), ("red_wool", "yellow_wool", "lime_wool", "orange_wool")):
        cart(x, z, c); k.reserve(x - 1, z - 1, x + 3, z + 2)

    def table(x, z):
        k.set(x, 1, z, "spruce_fence"); k.set(x, 2, z, "spruce_pressure_plate")
        k.set(x - 1, 1, z, _st(k, "spruce_stairs", "east")); k.set(x + 1, 1, z, _st(k, "spruce_stairs", "west"))
    for x, z in ((27, 31), (36, 30), (30, 35), (33, 41), (27, 42), (40, 42)):
        if k.empty(x - 1, z, x + 1, z):
            table(x, z); k.reserve(x - 1, z, x + 1, z)
    # strings across the square
    for z in (29, 36):
        k.fill(S1, 1, z, S1, 5, z, "dark_oak_fence"); k.fill(S2, 1, z, S2, 5, z, "dark_oak_fence")
        k.fill(S1, 6, z, S2, 6, z, _chain(k, "x"))
        for x in range(S1 + 2, S2 - 1, 3):
            k.set(x, 5, z, _hang(k) if x % 2 else k.b(lights[(x // 3) % 3 + 1], axis="y"))
    # ---- crates and barrels at the alley corners
    def pile(x, z):
        k.set(x, 1, z, r.choice(["barrel", "spruce_planks", "barrel", "hay_block"]))
        if r.random() < 0.5:
            k.set(x, 2, z, "barrel")
    alleys = ~k.occ & ~_rect(n, S1, S1, S2, S2)
    _mscatter(k, alleys, 18, pile, 1, 1, 1)
    return {}
