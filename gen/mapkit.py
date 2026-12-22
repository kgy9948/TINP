"""Map building kit (2026-12-16 map redesign, user request: "맵을 완전히 새로 짜고, 전부 다른 디자인+구성+기믹").

Every map (small 64, medium 128, large 256) is drawn by its own compose function (maps_small / maps_medium /
maps_large) on a Kit: a Grid (maps.Grid, x · y · z, y 0 = the floor layer, the loader puts a barrier layer under it)
plus a random generator, an "occupied" mask and many structure helpers. The scaffold (arena2.py) does the rest:
spawns, bomb sites, conquest points, gimmicks, lights.

Rules every compose function follows (arena2 / mapcheck check them):
  * y 0 is the floor almost everywhere (spawns, points, gimmicks need floor at y 0 with 2 free blocks above).
    Water at y 0 is 1 deep (shallow, walkable through). Holes to the void: k.void(...) only (they kill).
  * Sand / gravel / concrete powder must rest on something (Grid.check_gravity).
  * Height: y < k.h - 1 (medium / small 32, large 32).
  * Do not use the gimmick blocks: light_blue_glazed_terracotta, crying_obsidian, magenta_glazed_terracotta,
    polished_blackstone_pressure_plate, lime_concrete, soul_sand, honey_block, slime_block, magma_block, powder_snow,
    cobweb, blue_ice, tall_grass (gimmicks place them; mapcheck refuses them in a design).
  * Leave the spawn strips open (k.spawn_strips(): medium / large top = defenders, bottom = attackers).
"""
import math
import random

import numpy as np

from maps import Grid

GIMMICK_BLOCKS = {"light_blue_glazed_terracotta", "crying_obsidian", "magenta_glazed_terracotta",
                  "polished_blackstone_pressure_plate", "lime_concrete", "soul_sand", "honey_block", "slime_block",
                  "magma_block", "powder_snow", "cobweb", "blue_ice", "tall_grass"}

# blocks a design must not use: destructible-wall blocks (#tinp:breakable), blocks that flow / burn / explode
RESERVED = {"bamboo_mosaic", "bamboo_planks", "stripped_bamboo_block", "lava", "fire", "soul_fire", "tnt", "barrier",
            "structure_void", "command_block", "spawner", "trial_spawner", "vault", "sculk_shrieker", "sculk_sensor",
            "calibrated_sculk_sensor", "bubble_column", "end_portal", "nether_portal", "end_gateway", "piston", "sticky_piston",
            "observer", "dispenser", "dropper", "hopper", "redstone_wire", "repeater", "comparator", "bed", "respawn_anchor"}

# blocks that need properties so they look right
_LEAVES = ("_leaves",)
_DIRS = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}
_FACE = {"n": "north", "s": "south", "e": "east", "w": "west"}
_OPP = {"n": "s", "s": "n", "e": "w", "w": "e"}


class Kit:
    def __init__(self, size, height, seed):
        self.n = size
        self.h = height
        self.g = Grid(size, height, size)
        self.a = self.g.a
        self.r = random.Random(seed)
        self.occ = np.zeros((size, size), dtype=bool)
        self.voids = []                     # (x1, z1, x2, z2) holes to the void (meta["pits"])
        self.notes = {}                     # free-form info for the scaffold (site / dom / house / hostage / rescue)

    # ------------------------------------------------------------------ blocks
    def b(self, name, **props):
        """Block id. Leaves are persistent; stairs / slabs / walls get sane defaults."""
        nm = name.split(":")[-1]
        if nm.endswith(_LEAVES):
            props.setdefault("persistent", "true")
            props.setdefault("distance", "1")
            props.setdefault("waterlogged", "false")
        elif nm.endswith("_stairs"):
            props.setdefault("facing", "north")
            props.setdefault("half", "bottom")
            props.setdefault("shape", "straight")
            props.setdefault("waterlogged", "false")
        elif nm.endswith("_slab"):
            props.setdefault("type", "bottom")
            props.setdefault("waterlogged", "false")
        elif nm.endswith(("_log", "_wood", "_pillar", "_stem", "_hyphae")) or nm in ("hay_block", "bone_block", "basalt", "polished_basalt",
                                                                               "bamboo_block", "stripped_bamboo_block", "quartz_pillar",
                                                                               "purpur_pillar", "deepslate", "muddy_mangrove_roots"):
            props.setdefault("axis", "y")
        elif nm in ("ladder",) or nm.endswith(("_wall_torch", "_wall_sign")):
            props.setdefault("facing", "north")
            props.setdefault("waterlogged", "false")
        elif nm in ("lantern", "soul_lantern"):
            props.setdefault("hanging", "false")
            props.setdefault("waterlogged", "false")
        elif nm.endswith(("_fence", "iron_bars")) or nm.endswith("_pane"):
            pass
        return self.g.b(name, **props)

    def _id(self, blk):
        return blk if isinstance(blk, int) else self.b(blk)

    def fill(self, x1, y1, z1, x2, y2, z2, blk):
        self.g.fill(x1, y1, z1, x2, y2, z2, self._id(blk) if blk != 0 else 0)

    def set(self, x, y, z, blk):
        self.g.set(x, y, z, self._id(blk) if blk != 0 else 0)

    def get(self, x, y, z):
        return self.g.get(x, y, z)

    def name(self, x, y, z):
        return self.g.pal[self.g.get(x, y, z)][0].split(":")[1]

    def air(self, x1, y1, z1, x2, y2, z2):
        self.g.fill(x1, y1, z1, x2, y2, z2, 0)

    def inside(self, x, z, m=0):
        return m <= x < self.n - m and m <= z < self.n - m

    # ------------------------------------------------------------------ bookkeeping
    def reserve(self, x1, z1, x2, z2, pad=0):
        xa, xb = sorted((x1, x2)); za, zb = sorted((z1, z2))
        self.occ[max(xa - pad, 0):min(xb + pad, self.n - 1) + 1, max(za - pad, 0):min(zb + pad, self.n - 1) + 1] = True

    def free(self, x1, z1, x2, z2, pad=0):
        xa, xb = sorted((x1, x2)); za, zb = sorted((z1, z2))
        xa, za, xb, zb = xa - pad, za - pad, xb + pad, zb + pad
        if xa < 2 or za < 2 or xb > self.n - 3 or zb > self.n - 3:
            return False
        return not self.occ[xa:xb + 1, za:zb + 1].any()

    def empty(self, x1, z1, x2, z2, y1=1, y2=3):
        """No blocks in the box (default: the 3 layers above the floor)."""
        xa, xb = sorted((x1, x2)); za, zb = sorted((z1, z2))
        if xa < 1 or za < 1 or xb > self.n - 2 or zb > self.n - 2:
            return False
        return not self.a[xa:xb + 1, y1:y2 + 1, za:zb + 1].any()

    def spot(self, x1, z1, x2, z2, w=1, d=1, pad=1, tries=400, check_blocks=True):
        """A random free (x, z) so that the w x d box at it is free (occ) and empty; None if none found."""
        for _ in range(tries):
            x = self.r.randint(min(x1, x2), max(x1, x2))
            z = self.r.randint(min(z1, z2), max(z1, z2))
            if self.free(x, z, x + w - 1, z + d - 1, pad) and (not check_blocks or self.empty(x - pad, z - pad, x + w - 1 + pad, z + d - 1 + pad)):
                return x, z
        return None

    def scatter(self, n, fn, x1, z1, x2, z2, w=1, d=1, pad=1, tries=3000):
        """Call fn(x, z) at up to n free spots (w x d footprint); reserves the footprint. Returns the spots."""
        out = []
        for _ in range(tries):
            if len(out) >= n:
                break
            p = self.spot(x1, z1, x2, z2, w, d, pad, tries=1)
            if p is None:
                continue
            fn(*p)
            self.reserve(p[0], p[1], p[0] + w - 1, p[1] + d - 1)
            out.append(p)
        return out

    def spawn_strips(self, depth=None):
        """(top, bottom) z ranges kept for the team spawns of medium / large maps."""
        d = depth or max(8, int(self.n * 0.1))
        return (2, d), (self.n - 1 - d, self.n - 3)

    # ------------------------------------------------------------------ ground
    def ground(self, blk, mix=None, patches=0, rmin=2, rmax=5):
        """Floor layer y 0; optional random patches of `mix` (block or list of blocks)."""
        self.fill(0, 0, 0, self.n - 1, 0, self.n - 1, blk)
        if mix:
            mixes = mix if isinstance(mix, (list, tuple)) else [mix]
            for _ in range(patches):
                x, z, rad = self.r.randrange(self.n), self.r.randrange(self.n), self.r.randint(rmin, rmax)
                self.disc(x, z, rad, 0, self.r.choice(mixes))

    def paint(self, x1, z1, x2, z2, blk):
        """Floor rectangle (y 0)."""
        self.fill(x1, 0, z1, x2, 0, z2, blk)

    def noise_paint(self, x1, z1, x2, z2, blocks, chance=0.5):
        """Speckle the floor with random blocks."""
        for x in range(max(x1, 0), min(x2, self.n - 1) + 1):
            for z in range(max(z1, 0), min(z2, self.n - 1) + 1):
                if self.r.random() < chance:
                    self.set(x, 0, z, self.r.choice(blocks))

    def border(self, h, wall, top=None, gaps=()):
        """Map border wall (height h) + optional cap; gaps: [(x1, z1, x2, z2)] cut through it."""
        n = self.n
        for x1, z1, x2, z2 in ((0, 0, n - 1, 0), (0, n - 1, n - 1, n - 1), (0, 0, 0, n - 1), (n - 1, 0, n - 1, n - 1)):
            self.fill(x1, 1, z1, x2, h, z2, wall)
            if top:
                self.fill(x1, h + 1, z1, x2, h + 1, z2, top)

    def void(self, x1, z1, x2, z2, rim=None):
        """A hole to the void (falling in kills). rim: block for the 1-wide edge around it (None = keep the floor)."""
        xa, xb = sorted((x1, x2)); za, zb = sorted((z1, z2))
        if rim:
            self.fill(xa - 1, 0, za - 1, xb + 1, 0, zb + 1, rim)
        self.air(xa, 0, za, xb, self.h - 1, zb)
        self.voids.append((xa, za, xb, zb))
        self.reserve(xa, za, xb, zb, 1)

    def water(self, x1, z1, x2, z2, bed=None):
        """Shallow water (1 deep) in the floor layer."""
        self.fill(x1, 0, z1, x2, 0, z2, "water")

    # ------------------------------------------------------------------ shapes
    def disc(self, cx, cz, r, y, blk, y2=None):
        r2 = r * r + r * 0.8
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            for z in range(int(cz - r - 1), int(cz + r + 2)):
                if (x - cx) ** 2 + (z - cz) ** 2 <= r2 and 0 <= x < self.n and 0 <= z < self.n:
                    self.fill(x, y, z, x, y if y2 is None else y2, z, blk)

    def ring(self, cx, cz, r1, r2, y1, y2, blk, gaps=0, gap_w=2.5):
        """Annulus r1..r2 from y1 to y2; gaps: number of evenly spaced openings (width gap_w blocks)."""
        for x in range(int(cx - r2 - 1), int(cx + r2 + 2)):
            for z in range(int(cz - r2 - 1), int(cz + r2 + 2)):
                d = math.hypot(x - cx, z - cz)
                if r1 <= d <= r2 and 0 <= x < self.n and 0 <= z < self.n:
                    if gaps:
                        ang = math.atan2(z - cz, x - cx) % (2 * math.pi)
                        step = 2 * math.pi / gaps
                        off = (ang + step / 2) % step - step / 2
                        if abs(off) * d < gap_w / 2 + 0.5:
                            continue
                    self.fill(x, y1, z, x, y2, z, blk)

    def line(self, x1, z1, x2, z2, w, y1, blk, y2=None):
        """Thick straight line (any angle) of width w from y1 to y2."""
        n = int(max(abs(x2 - x1), abs(z2 - z1)) * 2) + 1
        hw = (w - 1) / 2
        for i in range(n + 1):
            t = i / n
            x, z = x1 + (x2 - x1) * t, z1 + (z2 - z1) * t
            self.fill(int(round(x - hw)), y1, int(round(z - hw)), int(round(x + hw)), y1 if y2 is None else y2, int(round(z + hw)), blk)

    def path(self, pts, w, y1, blk, y2=None):
        """Polyline through pts [(x, z), ...]."""
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            self.line(xa, za, xb, zb, w, y1, blk, y2)

    def curve(self, pts, w, y1, blk, y2=None, steps=12):
        """Smooth curve (Catmull-Rom) through pts."""
        if len(pts) < 3:
            return self.path(pts, w, y1, blk, y2)
        P = [pts[0]] + list(pts) + [pts[-1]]
        out = []
        for i in range(1, len(P) - 2):
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            for s in range(steps):
                t = s / steps
                t2, t3 = t * t, t * t * t
                out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                        + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
        out.append(pts[-1])
        self.path(out, w, y1, blk, y2)
        return out

    def mound(self, cx, cz, r, h, top, side=None, steep=1.0):
        """Hill: stepped cone, terraces 1 block high (walkable: every step is 1 block), top block `top`, body `side`."""
        side = side or top
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            for z in range(int(cz - r - 1), int(cz + r + 2)):
                if not (0 <= x < self.n and 0 <= z < self.n):
                    continue
                d = math.hypot(x - cx, z - cz)
                if d > r:
                    continue
                hh = int(round(h * (1 - (d / r) ** steep)))
                if hh <= 0:
                    continue
                if self.a[x, 1:hh + 1, z].any():
                    continue
                self.fill(x, 1, z, x, hh - 1, z, side) if hh > 1 else None
                self.set(x, hh, z, top)

    # ------------------------------------------------------------------ building pieces
    def box(self, x1, y1, z1, x2, y2, z2, wall, floor=None, roof=None, hollow=True):
        """Walls (and optional floor / roof slab) of a box; inside cleared."""
        self.fill(x1, y1, z1, x2, y2, z2, wall)
        if hollow:
            self.air(x1 + 1, y1, z1 + 1, x2 - 1, y2, z2 - 1)
        if floor:
            self.fill(x1, y1 - 1, z1, x2, y1 - 1, z2, floor)
        if roof:
            self.fill(x1, y2 + 1, z1, x2, y2 + 1, z2, roof)

    def door(self, x1, z1, x2, z2, side, y=1, w=2, h=3, at=None):
        """Cut a doorway in the wall `side` (n s e w) of the box x1..x2 · z1..z2 (centred, or at=offset)."""
        if side in ("n", "s"):
            z = z1 if side == "n" else z2
            m = at if at is not None else (x1 + x2) // 2 - w // 2
            self.air(m, y, z, m + w - 1, y + h - 1, z)
        else:
            x = x1 if side == "w" else x2
            m = at if at is not None else (z1 + z2) // 2 - w // 2
            self.air(x, y, m, x, y + h - 1, m + w - 1)

    def windows(self, x1, z1, x2, z2, y, h=2, every=3, glass=None):
        """Window holes (or glass) along the 4 walls at height y."""
        for x in range(x1 + 2, x2 - 1, every):
            for z in (z1, z2):
                self.fill(x, y, z, x, y + h - 1, z, glass or 0)
        for z in range(z1 + 2, z2 - 1, every):
            for x in (x1, x2):
                self.fill(x, y, z, x, y + h - 1, z, glass or 0)

    def stairs_run(self, x, y, z, d, steps, blk, fill=None):
        """A straight stair going up `steps` blocks toward d (n s e w) from (x, y, z), 1 wide; fill under it."""
        dx, dz = _DIRS[d]
        st = self.b(blk, facing=_FACE[d])
        for i in range(steps):
            px, pz = x + dx * i, z + dz * i
            if fill and i:
                self.fill(px, y, pz, px, y + i - 1, pz, fill)
            self.set(px, y + i, pz, st)
            self.air(px, y + i + 1, pz, px, y + i + 3, pz)

    def ladder(self, x, z, y1, y2, facing):
        """Ladder column at (x, z) from y1 to y2. facing (n s e w) = the way the ladder faces, away from its wall:
        facing "s" needs a solid block on its north side (x, z - 1)."""
        lad = self.b("ladder", facing=_FACE[facing])
        self.fill(x, y1, z, x, y2, z, lad)

    def house(self, x1, z1, x2, z2, floors, wall, roof, floor_blk=None, band=None, glass=None, doors=("s",),
              pitched=None, stair="oak_stairs", fh=5, crate=None):
        """Walk-in building: floors x fh high, windows, doors, inside stairs (1 wide, along the west wall going north)
        to every upper floor, flat roof with parapet or pitched roof (pitched = stairs block name)."""
        h = fh * floors
        self.box(x1, 1, z1, x2, h, z2, wall)
        self.fill(x1, h + 1, z1, x2, h + 1, z2, roof)
        for f in range(1, floors):
            y = fh * f
            self.fill(x1 + 1, y, z1 + 1, x2 - 1, y, z2 - 1, floor_blk or roof)
            if band:
                self.fill(x1, y, z1, x2, y, z2, band)
                self.fill(x1 + 1, y, z1 + 1, x2 - 1, y, z2 - 1, floor_blk or roof)
            # stair from the floor below, along the west wall going north, ending at this floor
            sx, sz = x1 + 1, z2 - 1 - fh
            if sz - z1 >= 1 and x2 - x1 >= 5:
                self.stairs_run(sx, y - fh + 1, sz + fh - 1, "n", fh, stair, fill=wall)
                self.air(sx, y, sz + 1, sx, y, sz + fh - 1)          # stairwell: the top step is part of the floor
        for f in range(floors):
            self.windows(x1, z1, x2, z2, fh * f + 2, 2, 3, glass)
        for d in doors:
            self.door(x1, z1, x2, z2, d)
        if pitched:
            self.roof_pitched(x1, z1, x2, z2, h + 1, pitched, wall)
        elif floors >= 1:
            self.fill(x1, h + 2, z1, x2, h + 2, z2, band or wall)
            self.air(x1 + 1, h + 2, z1 + 1, x2 - 1, h + 2, z2 - 1)
        if crate:
            for _ in range(max(1, (x2 - x1) * (z2 - z1) // 45)):
                cx, cz = self.r.randint(x1 + 2, x2 - 2), self.r.randint(z1 + 2, z2 - 3)
                if not self.a[cx, 1, cz]:
                    self.set(cx, 1, cz, crate)
        self.reserve(x1, z1, x2, z2, 1)

    def roof_pitched(self, x1, z1, x2, z2, y, stair, gable):
        """Gable roof of stairs along x (ridge along x), gable ends filled with `gable`."""
        w = z2 - z1
        for i in range((w + 2) // 2):
            yy = y + i
            if yy >= self.h - 1:
                break
            za, zb = z1 - 1 + i, z2 + 1 - i
            if za > zb:
                break
            self.fill(x1 - 1, yy, za, x2 + 1, yy, za, self.b(stair, facing="south"))
            self.fill(x1 - 1, yy, zb, x2 + 1, yy, zb, self.b(stair, facing="north"))
            if za + 1 <= zb - 1:
                self.fill(x1, yy, za + 1, x1, yy, zb - 1, gable)
                self.fill(x2, yy, za + 1, x2, yy, zb - 1, gable)
            if za == zb or za + 1 == zb:
                self.fill(x1 - 1, yy, za, x2 + 1, yy, zb, self.b(stair.replace("_stairs", "_slab")) if stair.endswith("_stairs") else stair)

    def tower(self, x, z, w, h, wall, deck, facing="s", roof=None, open_top=True):
        """Watch tower: w x w hollow shaft with a ladder inside, a deck at h with a 1-high parapet."""
        self.box(x, 1, z, x + w - 1, h - 1, z + w - 1, wall)
        self.door(x, z, x + w - 1, z + w - 1, facing, h=2)
        lx, lz = x + 1, z + 1
        self.ladder(lx, lz, 1, h, "s")
        self.fill(x - 1, h, z - 1, x + w, h, z + w, deck)
        self.set(lx, h, lz, self.b("ladder", facing="south"))
        self.fill(x - 1, h + 1, z - 1, x + w, h + 1, z + w, wall)
        self.air(x, h + 1, z, x + w - 1, h + 1, z + w - 1)
        if roof:
            for px, pz in ((x - 1, z - 1), (x + w, z - 1), (x - 1, z + w), (x + w, z + w)):
                self.fill(px, h + 1, pz, px, h + 3, pz, wall)
            self.fill(x - 1, h + 4, z - 1, x + w, h + 4, z + w, roof)
        self.reserve(x - 1, z - 1, x + w, z + w)

    def platform(self, x1, z1, x2, z2, y, deck, rail=None, posts=None):
        """Raised deck on posts with an optional rail."""
        self.fill(x1, y, z1, x2, y, z2, deck)
        if posts:
            for px, pz in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
                self.fill(px, 1, pz, px, y - 1, pz, posts)
        if rail:
            self.fill(x1, y + 1, z1, x2, y + 1, z1, rail)
            self.fill(x1, y + 1, z2, x2, y + 1, z2, rail)
            self.fill(x1, y + 1, z1, x1, y + 1, z2, rail)
            self.fill(x2, y + 1, z1, x2, y + 1, z2, rail)

    def bridge(self, x1, z1, x2, z2, y, deck, rail=None, w=3):
        """Straight bridge (along x if |dx| > |dz| else along z) of width w at height y."""
        if abs(x2 - x1) >= abs(z2 - z1):
            za = (z1 + z2) // 2 - w // 2
            self.fill(x1, y, za, x2, y, za + w - 1, deck)
            if rail:
                self.fill(x1, y + 1, za - 1, x2, y + 1, za - 1, rail)
                self.fill(x1, y + 1, za + w, x2, y + 1, za + w, rail)
        else:
            xa = (x1 + x2) // 2 - w // 2
            self.fill(xa, y, z1, xa + w - 1, y, z2, deck)
            if rail:
                self.fill(xa - 1, y + 1, z1, xa - 1, y + 1, z2, rail)
                self.fill(xa + w, y + 1, z1, xa + w, y + 1, z2, rail)

    def wall_line(self, x1, z1, x2, z2, h, blk, gaps=(), y=1, w=1):
        """Straight wall (along x or z) of height h; gaps = list of offsets along it with a 2-wide opening."""
        self.line(x1, z1, x2, z2, w, y, blk, y + h - 1)
        for g in gaps:
            if abs(x2 - x1) >= abs(z2 - z1):
                gx = min(x1, x2) + g
                self.air(gx, y, min(z1, z2) - w, gx + 1, y + 2, max(z1, z2) + w)
            else:
                gz = min(z1, z2) + g
                self.air(min(x1, x2) - w, y, gz, max(x1, x2) + w, y + 2, gz + 1)

    def pillar(self, x, z, w, h, blk, cap=None):
        self.fill(x, 1, z, x + w - 1, h, z + w - 1, blk)
        if cap:
            self.fill(x - 1, h + 1, z - 1, x + w, h + 1, z + w, cap)

    def arch(self, x1, z1, x2, z2, h, blk):
        """Free-standing arch: two posts and a lintel (along x or z)."""
        self.fill(x1, 1, z1, x1, h, z1, blk)
        self.fill(x2, 1, z2, x2, h, z2, blk)
        self.line(x1, z1, x2, z2, 1, h + 1, blk)

    # ------------------------------------------------------------------ props (all sit on the floor, y 1..)
    def tree(self, x, z, kind="oak", h=None):
        """oak birch spruce jungle acacia cherry dark_oak mangrove palm dead pale_oak; big jungle / dark oak are 2x2."""
        r = self.r
        if kind == "dead":
            log = self.b("stripped_dark_oak_log")
            hh = h or r.randint(3, 5)
            self.fill(x, 1, z, x, hh, z, log)
            self.set(x + 1, hh - 1, z, self.b("stripped_dark_oak_log", axis="x"))
            self.set(x, hh - 1, z - 1, self.b("stripped_dark_oak_log", axis="z"))
            return
        if kind == "palm":
            hh = h or r.randint(5, 7)
            log, leaf = self.b("jungle_log"), self.b("jungle_leaves")
            self.fill(x, 1, z, x, hh, z, log)
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self.set(x + dx, hh, z + dz, leaf)
                self.set(x + 2 * dx, hh, z + 2 * dz, leaf)
                self.set(x + 3 * dx, hh - 1, z + 3 * dz, leaf)
            self.set(x, hh + 1, z, leaf)
            return
        names = {"oak": ("oak_log", "oak_leaves"), "birch": ("birch_log", "birch_leaves"), "spruce": ("spruce_log", "spruce_leaves"),
                 "jungle": ("jungle_log", "jungle_leaves"), "acacia": ("acacia_log", "acacia_leaves"),
                 "cherry": ("cherry_log", "cherry_leaves"), "dark_oak": ("dark_oak_log", "dark_oak_leaves"),
                 "mangrove": ("mangrove_log", "mangrove_leaves"), "pale_oak": ("pale_oak_log", "pale_oak_leaves"),
                 "azalea": ("oak_log", "flowering_azalea_leaves")}
        lg, lv = names[kind]
        log, leaf = self.b(lg), self.b(lv)
        if kind == "spruce":
            hh = h or r.randint(7, 9)
            self.fill(x, 1, z, x, hh, z, log)
            rad = 2
            for y in range(3, hh + 1):
                rr = max(0, rad - (y - 3) // 2)
                self.fill(x - rr, y, z - rr, x + rr, y, z + rr, leaf)
                self.set(x, y, z, log)
            self.set(x, hh + 1, z, leaf)
            return
        if kind == "acacia":
            hh = h or r.randint(4, 5)
            self.fill(x, 1, z, x, hh, z, log)
            self.fill(x - 2, hh + 1, z - 2, x + 2, hh + 1, z + 2, leaf)
            self.fill(x - 1, hh + 2, z - 1, x + 1, hh + 2, z + 1, leaf)
            return
        if kind in ("jungle", "dark_oak") and (h or 0) >= 9:
            # 2x2 giant
            self.fill(x, 1, z, x + 1, h, z + 1, log)
            for y, rad in ((h - 2, 4), (h - 1, 4), (h, 3), (h + 1, 2)):
                self.disc(x + 0.5, z + 0.5, rad, y, leaf)
            self.fill(x, 1, z, x + 1, h, z + 1, log)
            return
        hh = h or r.randint(4, 6)
        self.fill(x, 1, z, x, hh, z, log)
        self.fill(x - 2, hh - 1, z - 2, x + 2, hh, z + 2, leaf)
        self.fill(x - 1, hh + 1, z - 1, x + 1, hh + 1, z + 1, leaf)
        self.set(x, hh + 2, z, leaf)
        self.fill(x, 1, z, x, hh, z, log)

    def bush(self, x, z, leaf="oak_leaves", r=1):
        self.disc(x, z, r, 1, leaf)

    def rock(self, x, z, r=1, blk="stone", top=None):
        self.disc(x, z, r, 1, blk, 1 + r)
        if top:
            self.disc(x, z, max(0, r - 1), 2 + r, top)

    def crates(self, x, z, blk="barrel", n=None):
        """Small stack of crates / barrels: 2x2 base, random second layer."""
        self.fill(x, 1, z, x + 1, 1, z + 1, blk)
        for dx in (0, 1):
            for dz in (0, 1):
                if self.r.random() < 0.4:
                    self.set(x + dx, 2, z + dz, blk)

    def sandbags(self, x1, z1, x2, z2, blk="mud_bricks", h=2):
        self.line(x1, z1, x2, z2, 1, 1, blk, h)

    def car(self, x, z, along_x=True, color="red_concrete", glass="black_stained_glass"):
        """4 x 2 car (2 high)."""
        if along_x:
            self.fill(x, 1, z, x + 3, 1, z + 1, color)
            self.fill(x + 1, 2, z, x + 2, 2, z + 1, glass)
        else:
            self.fill(x, 1, z, x + 1, 1, z + 3, color)
            self.fill(x, 2, z + 1, x + 1, 2, z + 2, glass)

    def truck(self, x, z, along_x=True, cab="white_concrete", box="light_gray_concrete"):
        """7 x 3 truck: cab 2 long + box 5 long, 3 high."""
        if along_x:
            self.fill(x, 1, z, x + 1, 2, z + 2, cab)
            self.fill(x, 2, z, x, 2, z + 2, "black_stained_glass")
            self.fill(x + 2, 1, z, x + 6, 3, z + 2, box)
        else:
            self.fill(x, 1, z, x + 2, 2, z + 1, cab)
            self.fill(x, 2, z, x + 2, 2, z, "black_stained_glass")
            self.fill(x, 1, z + 2, x + 2, 3, z + 6, box)

    def container(self, x, z, along_x=True, color=None, stack=0):
        """Shipping container 7 x 3 x 3 (+ stacked ones)."""
        cols = ["orange_concrete", "blue_concrete", "red_concrete", "green_concrete", "cyan_concrete", "white_concrete",
                "brown_concrete", "gray_concrete"]
        for s in range(stack + 1):
            c = color if (color and s == 0) else self.r.choice(cols)
            y = 1 + 3 * s
            if along_x:
                self.fill(x, y, z, x + 6, y + 2, z + 2, c)
            else:
                self.fill(x, y, z, x + 2, y + 2, z + 6, c)

    def tent(self, x, z, w, d, cloth="white_wool", pole="oak_fence"):
        """A-frame tent along x (w long, d wide, open ends)."""
        half = d // 2
        for i in range(half + 1):
            self.fill(x, 1 + i, z + i, x + w - 1, 1 + i, z + i, cloth)
            self.fill(x, 1 + i, z + d - 1 - i, x + w - 1, 1 + i, z + d - 1 - i, cloth)
        self.fill(x, 1, z + half, x, half + 1, z + half, pole)
        self.fill(x + w - 1, 1, z + half, x + w - 1, half + 1, z + half, pole)

    def lamp(self, x, z, h=4, post="iron_bars", light="lantern"):
        self.fill(x, 1, z, x, h - 1, z, post)
        self.set(x, h, z, light if light != "lantern" else self.b("lantern"))

    def bench(self, x, z, along_x=True, blk="oak_stairs"):
        if along_x:
            self.fill(x, 1, z, x + 2, 1, z, self.b(blk, facing="north"))
        else:
            self.fill(x, 1, z, x, 1, z + 2, self.b(blk, facing="west"))

    def fence(self, x1, z1, x2, z2, blk="oak_fence", gaps=()):
        self.wall_line(x1, z1, x2, z2, 1, blk, gaps)

    def flowers(self, x1, z1, x2, z2, chance=0.3, kinds=("poppy", "dandelion", "cornflower", "oxeye_daisy", "allium")):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if self.inside(x, z, 1) and self.r.random() < chance and not self.a[x, 1, z] and self.name(x, 0, z) in ("grass_block", "moss_block", "dirt"):
                    self.set(x, 1, z, self.r.choice(kinds))

    def cover(self, x, z, blk="barrel", wall=None):
        """One random small cover piece at (x, z)."""
        k = self.r.random()
        if k < 0.4:
            self.crates(x, z, blk)
        elif k < 0.65:
            self.set(x, 1, z, blk)
        else:
            wb = wall or blk
            if self.r.random() < 0.5:
                self.fill(x, 1, z, x + 2, 2, z, wb)
            else:
                self.fill(x, 1, z, x, 2, z + 2, wb)

    def cover_field(self, n, x1, z1, x2, z2, blk="barrel", wall=None, pad=2):
        """Scatter n cover pieces in a region (only where the floor and 3 layers above are empty)."""
        return self.scatter(n, lambda x, z: self.cover(x, z, blk, wall), x1, z1, x2, z2, 3, 3, pad)


# ---------------------------------------------------------------------- connections (fences, walls, panes, bars)
_PARTIAL = ("_stairs", "_slab", "_fence", "_fence_gate", "_wall", "_pane", "_carpet", "_pressure_plate", "_button", "_sign",
            "_banner", "_torch", "_sapling", "_trapdoor", "_door", "_leaves", "_candle", "_head", "_skull", "lantern", "ladder",
            "iron_bars", "iron_chain", "rail", "scaffolding", "flower_pot", "_bed", "_bars")
_NONSOLID = {"air", "water", "light", "cobweb", "snow", "short_grass", "fern", "vine", "glass_pane", "lily_pad", "bell",
             "chest", "barrel_never", "lectern", "grindstone", "anvil", "cauldron", "campfire", "soul_campfire",
             "end_rod", "lightning_rod", "brewing_stand", "enchanting_table", "stonecutter", "conduit", "hay_block_never"}


def _family(nm):
    if nm.endswith("_fence") and not nm.endswith("_fence_gate"):
        return "fence"
    if nm.endswith("_wall") and not nm.endswith(("_wall_torch", "_wall_sign", "_wall_banner", "_wall_head", "_wall_skull")):
        return "wall"
    if nm.endswith("_pane") or nm in ("glass_pane", "iron_bars") or nm.endswith("_bars"):
        return "pane"
    return None


def _solid(nm):
    if nm in _NONSOLID or nm.endswith(_PARTIAL):
        return False
    return True


def connect(g):
    """Give fences, stone walls, glass panes and iron bars the connections they would get in the game (a structure keeps
    the stored state, so unconnected ones stay single posts)."""
    a = g.a
    names = [n.split(":")[1] for n, _ in g.pal]
    fam = [_family(n) for n in names]
    solid = [_solid(n) for n in names]
    ids = [i for i, f in enumerate(fam) if f]
    if not ids:
        return
    sx, sy, sz = a.shape
    xs, ys, zs = np.nonzero(np.isin(a, ids))
    changes = []
    for x, y, z in zip(xs.tolist(), ys.tolist(), zs.tolist()):
        i = int(a[x, y, z])
        f, nm = fam[i], names[i]
        con = {}
        for d, (dx, dz) in (("north", (0, -1)), ("south", (0, 1)), ("east", (1, 0)), ("west", (-1, 0))):
            nx, nz = x + dx, z + dz
            ok = False
            if 0 <= nx < sx and 0 <= nz < sz:
                j = int(a[nx, y, nz])
                fj = fam[j]
                if fj == f or (f == "wall" and fj == "fence" and False):
                    ok = True
                elif fj is None and solid[j]:
                    ok = True
                elif f == "fence" and names[j].endswith("_fence_gate"):
                    ok = True
                elif f == "wall" and fj == "pane" and False:
                    ok = True
            con[d] = ok
        if f == "wall":
            above = y + 1 < sy and a[x, y + 1, z] != 0
            straight = (con["north"] and con["south"] and not con["east"] and not con["west"]) or \
                       (con["east"] and con["west"] and not con["north"] and not con["south"])
            props = {d: ("low" if v else "none") for d, v in con.items()}
            props["up"] = "false" if straight and not above else "true"
            props["waterlogged"] = "false"
        else:
            props = {d: ("true" if v else "false") for d, v in con.items()}
            props["waterlogged"] = "false"
        changes.append((x, y, z, g.pal[i][0], props))
    for x, y, z, name, props in changes:
        a[x, y, z] = g.b(name, **props)
