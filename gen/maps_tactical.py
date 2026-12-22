"""Tactical medium maps (2026-12-24, user request: "돌파전(폭파전) / 섬멸전 전용 2~3층 맵 ... 전략용 중형 맵 이라고 표기").

Close-quarters building complexes with vertical play: 2-3 floors (+ a basement on some), several staircases, ladders /
a scaffold to the roof, many entry points (doors, open windows, a roof hatch), breakable walls (the existing wl/* bamboo
wall markers: the design leaves the panel open, the marker fills it every round), cover and furniture, glass sight
lines. Original names and layouts only. Only in 돌파전 · 스킬 돌파전 · 섬멸전 (arena2.TAC, map kind "m" + meta tac).

Coordinates: the template's layer 0 is the bottom. With a basement the outdoor ground is raised to layer BASE (4): the
basement rooms are layers 1..3 under it. Floor L (0 = ground floor) walks on layer BASE + 1 + L * FH.
Every compose function returns notes with 3D points (x, z, y = the feet layer): t (attackers, outside), ct (defenders,
inside), site {a, b}, ffa, drops, bw (breakable walls: x, z, axis, y of the panel's middle block) and floors (for the
pictures). arena2.gen_tactical checks every point is standable and reachable (3D walk check below).
"""
from collections import deque

import numpy as np

import maps
from mapreg import design

FH = 5                                    # floor height (slab to slab)


class Building:
    """One building complex on a Kit: shell, floors, room split, stairs, doors, windows, breakable walls."""

    def __init__(self, k, box, floors, basement, pal, seed_rooms, corridor="x"):
        self.k = k
        self.x1, self.z1, self.x2, self.z2 = box
        self.n = floors
        self.bsm = basement
        self.BASE = 4 if basement else 0
        self.p = pal
        self.cor = corridor
        self.r = k.r
        self.walls = []                      # breakable panels (x, z, axis, y_mid)
        self.rooms = {}                      # level -> list of (x1, z1, x2, z2) inner room rectangles
        self.seed_rooms = seed_rooms

    # ------------------------------------------------------------------ levels
    def walk(self, L):
        """feet layer of level L (-1 = basement)"""
        if L < 0:
            return 1
        return self.BASE + 1 + L * FH

    def slab(self, L):
        return self.walk(L) - 1

    def levels(self):
        return ([-1] if self.bsm else []) + list(range(self.n))

    def top(self):
        return self.BASE + self.n * FH         # roof slab layer

    # ------------------------------------------------------------------ build
    def ground(self, surface, under="dirt"):
        k = self.k
        if self.BASE:
            k.fill(0, 0, 0, k.n - 1, self.BASE - 1, k.n - 1, k.b(under))
        k.fill(0, self.BASE, 0, k.n - 1, self.BASE, k.n - 1, k.b(surface))

    def shell(self):
        k, p = self.k, self.p
        x1, z1, x2, z2 = self.x1, self.z1, self.x2, self.z2
        wall, floor = k.b(p["wall"]), k.b(p["floor"])
        y0 = 0 if self.bsm else self.BASE
        k.fill(x1, y0, z1, x2, self.top(), z2, wall)
        k.air(x1 + 1, y0 + 1, z1 + 1, x2 - 1, self.top() - 1, z2 - 1)
        k.fill(x1 + 1, y0, z1 + 1, x2 - 1, y0, z2 - 1, floor)
        for L in self.levels():
            if L > (-1 if self.bsm else 0):
                k.fill(x1 + 1, self.slab(L), z1 + 1, x2 - 1, self.slab(L), z2 - 1, floor)
        if self.bsm:
            k.fill(x1 + 1, self.slab(0), z1 + 1, x2 - 1, self.slab(0), z2 - 1, floor)
        # roof with parapet
        k.fill(x1, self.top(), z1, x2, self.top(), z2, k.b(p.get("roof", p["floor"])))
        k.fill(x1, self.top() + 1, z1, x2, self.top() + 1, z2, k.b(p.get("trim", p["wall"])))
        k.air(x1 + 1, self.top() + 1, z1 + 1, x2 - 1, self.top() + 1, z2 - 1)
        # floor bands outside
        if p.get("trim"):
            for L in range(1, self.n):
                y = self.slab(L)
                k.fill(x1, y, z1, x2, y, z1, k.b(p["trim"]))
                k.fill(x1, y, z2, x2, y, z2, k.b(p["trim"]))
                k.fill(x1, y, z1, x1, y, z2, k.b(p["trim"]))
                k.fill(x2, y, z1, x2, y, z2, k.b(p["trim"]))
        k.reserve(x1, z1, x2, z2, 2)

    def split(self, L, cuts_a, cuts_b, cw=3):
        """Rooms of level L: a corridor (cw wide) through the middle along self.cor; cuts_a / cuts_b = partition
        positions (offsets from the building start along the corridor) on the two sides. Doorways into the corridor."""
        k, p = self.k, self.p
        y = self.walk(L)
        h = (3 if L < 0 else FH - 1)
        wall = k.b(p["inner"])
        x1, z1, x2, z2 = self.x1 + 1, self.z1 + 1, self.x2 - 1, self.z2 - 1
        rooms = []
        if self.cor == "x":
            cz = (z1 + z2) // 2
            ca, cb = cz - cw // 2, cz - cw // 2 + cw - 1      # corridor z range
            k.fill(x1, y, ca - 1, x2, y + h - 1, ca - 1, wall)
            k.fill(x1, y, cb + 1, x2, y + h - 1, cb + 1, wall)
            for side, cuts, za, zb, zw in (("a", cuts_a, z1, ca - 2, ca - 1), ("b", cuts_b, cb + 2, z2, cb + 1)):
                xs = [x1 - 1] + [x1 + c for c in cuts] + [x2 + 1]
                for c in cuts:
                    k.fill(x1 + c, y, za, x1 + c, y + h - 1, zb, wall)
                for i in range(len(xs) - 1):
                    rx1, rx2 = xs[i] + 1, xs[i + 1] - 1
                    if rx2 - rx1 < 2:
                        continue
                    rooms.append((rx1, za, rx2, zb))
                    d = (rx1 + rx2) // 2
                    k.air(d, y, zw, d + 1, y + 2, zw)          # doorway to the corridor
        else:
            cx = (x1 + x2) // 2
            ca, cb = cx - cw // 2, cx - cw // 2 + cw - 1
            k.fill(ca - 1, y, z1, ca - 1, y + h - 1, z2, wall)
            k.fill(cb + 1, y, z1, cb + 1, y + h - 1, z2, wall)
            for side, cuts, xa, xb, xw in (("a", cuts_a, x1, ca - 2, ca - 1), ("b", cuts_b, cb + 2, x2, cb + 1)):
                zs = [z1 - 1] + [z1 + c for c in cuts] + [z2 + 1]
                for c in cuts:
                    k.fill(xa, y, z1 + c, xb, y + h - 1, z1 + c, wall)
                for i in range(len(zs) - 1):
                    rz1, rz2 = zs[i] + 1, zs[i + 1] - 1
                    if rz2 - rz1 < 2:
                        continue
                    rooms.append((xa, rz1, xb, rz2))
                    d = (rz1 + rz2) // 2
                    k.air(xw, y, d, xw, y + 2, d + 1)
        self.rooms[L] = rooms
        return rooms

    def corridor_rect(self, L, cw=3):
        x1, z1, x2, z2 = self.x1 + 1, self.z1 + 1, self.x2 - 1, self.z2 - 1
        if self.cor == "x":
            cz = (z1 + z2) // 2
            return (x1, cz - cw // 2, x2, cz - cw // 2 + cw - 1)
        cx = (x1 + x2) // 2
        return (cx - cw // 2, z1, cx - cw // 2 + cw - 1, z2)

    def breach(self, L, x, z, axis):
        """A breakable panel (3 wide, 3 high) in a wall at (x, z): the design leaves it open, the wall marker fills it."""
        y = self.walk(L)
        if axis == "x":
            self.k.air(x - 1, y, z, x + 1, y + 2, z)
        else:
            self.k.air(x, y, z - 1, x, y + 2, z + 1)
        self.walls.append((x, z, axis, y + 1))

    def breach_room_walls(self, L, n):
        """n breakable panels in partition walls between neighbouring rooms of level L (picked from the room list)."""
        rooms = self.rooms.get(L, [])
        cands = []
        for a in rooms:
            for b in rooms:
                if a is b:
                    continue
                # rooms side by side along the corridor share the wall x = a.x2 + 1 (corridor x) / z = a.z2 + 1
                if self.cor == "x" and b[0] == a[2] + 2 and a[1] == b[1] and a[3] - a[1] >= 4:
                    cands.append((a[2] + 1, (a[1] + a[3]) // 2, "z"))
                if self.cor == "z" and b[1] == a[3] + 2 and a[0] == b[0] and a[2] - a[0] >= 4:
                    cands.append(((a[0] + a[2]) // 2, a[3] + 1, "x"))
        self.r.shuffle(cands)
        for x, z, ax in cands[:n]:
            self.breach(L, x, z, ax)

    def stairs(self, L, x, z, d, w=2):
        """Stairs from level L up to L + 1 (or from the basement to the ground floor), w wide, starting at (x, z)
        going toward d (n s e w). Also clears the stairwell in the slab above."""
        k = self.k
        y = self.walk(L)
        steps = self.walk(L + 1 if L >= 0 else 0) - y
        for i in range(w):
            ox, oz = ((i, 0) if d in ("n", "s") else (0, i))
            k.stairs_run(x + ox, y, z + oz, d, steps, self.p.get("stair", "stone_brick_stairs"), fill=k.b(self.p["inner"]))
        return steps

    def ladder_up(self, x, z, y1, y2, facing, backing=None):
        """Ladder from y1 to y2 at (x, z) with a backing block behind it if needed."""
        k = self.k
        dx, dz = {"n": (0, 1), "s": (0, -1), "e": (-1, 0), "w": (1, 0)}[facing]
        if backing:
            k.fill(x + dx, y1, z + dz, x + dx, y2, z + dz, k.b(backing))
        k.ladder(x, z, y1, y2, facing)

    def entries(self, doors, open_windows, glass_every=3):
        """Doors (side, offset) on the ground floor, glass windows on the upper floors, some open windows (entries)."""
        k, p = self.k, self.p
        x1, z1, x2, z2 = self.x1, self.z1, self.x2, self.z2
        glass = k.b(p.get("glass", "glass_pane"))
        for L in range(self.n):
            y = self.walk(L) + 1
            for x in range(x1 + 3, x2 - 2, glass_every):
                for z in (z1, z2):
                    if k.a[x, y, z]:
                        k.fill(x, y, z, x, y + 1, z, glass)
            for z in range(z1 + 3, z2 - 2, glass_every):
                for x in (x1, x2):
                    if k.a[x, y, z]:
                        k.fill(x, y, z, x, y + 1, z, glass)
        y0 = self.walk(0)
        for side, off in doors:
            if side in ("n", "s"):
                z = z1 if side == "n" else z2
                k.air(x1 + off, y0, z, x1 + off + 1, y0 + 2, z)
            else:
                x = x1 if side == "w" else x2
                k.air(x, y0, z1 + off, x, y0 + 2, z1 + off + 1)
        for side, off, L in open_windows:                   # open (vaultable) windows: 2 wide, 2 high, 1 up
            y = self.walk(L) + 1
            if side in ("n", "s"):
                z = z1 if side == "n" else z2
                k.air(x1 + off, y, z, x1 + off + 1, y + 1, z)
            else:
                x = x1 if side == "w" else x2
                k.air(x, y, z1 + off, x, y + 1, z1 + off + 1)

    def furnish(self, L, rect, items, keep=()):
        """Furniture / cover along the walls of a room (1 block in), the middle stays open; keep = (x, z) spots kept clear."""
        k = self.k
        x1, z1, x2, z2 = rect
        y = self.walk(L)
        spots = [(x, z1) for x in range(x1 + 1, x2)] + [(x, z2) for x in range(x1 + 1, x2)] + \
                [(x1, z) for z in range(z1 + 1, z2)] + [(x2, z) for z in range(z1 + 1, z2)]
        self.r.shuffle(spots)
        n = 0
        for x, z in spots:
            if n >= len(items):
                break
            if any(abs(x - a) <= 2 and abs(z - b) <= 2 for a, b in keep):
                continue
            # never in front of a doorway / open panel: all 4 neighbours outside the room must not be air at y
            near_gap = False
            for nx, nz in ((x - 1, z), (x + 1, z), (x, z - 1), (x, z + 1)):
                if not (x1 <= nx <= x2 and z1 <= nz <= z2) and not k.a[nx, y, nz] and not k.a[nx, y + 1, nz]:
                    near_gap = True
            if near_gap or k.a[x, y, z]:
                continue
            blk, tall = items[n]
            k.fill(x, y, z, x, y + tall - 1, z, k.b(blk) if isinstance(blk, str) else blk)
            n += 1

    def center(self, rect, L):
        x1, z1, x2, z2 = rect
        return ((x1 + x2) // 2, (z1 + z2) // 2, self.walk(L))


# ---------------------------------------------------------------------- 3D walk check
def walk3d(g):
    """Standable cells (x, y, z): feet and head passable, solid (or ladder) under the feet / ladder at the feet."""
    pas = np.array([maps._passable(nm) for nm, _ in g.pal], dtype=bool)
    lad = np.array([nm.split(":")[1] == "ladder" for nm, _ in g.pal], dtype=bool)
    P = pas[g.a]
    LD = lad[g.a]
    st = np.zeros_like(P)
    st[:, 1:-1, :] = P[:, 1:-1, :] & P[:, 2:, :] & (~P[:, :-2, :] | LD[:, 1:-1, :] | LD[:, :-2, :])
    return st, P, LD


def reachable(g, start):
    """All standable cells reachable from start (x, z, y): walk, step up 1, drop any height, climb ladders."""
    st, P, LD = walk3d(g)
    sx, sy, sz = g.a.shape
    seen = np.zeros_like(st)
    x0, z0, y0 = start
    if not st[x0, y0, z0]:
        raise ValueError(f"start {start} is not standable")
    q = deque([(x0, y0, z0)])
    seen[x0, y0, z0] = True
    while q:
        x, y, z = q.popleft()
        nxt = []
        for nx, nz in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if not (0 <= nx < sx and 0 <= nz < sz):
                continue
            if y + 1 < sy - 1 and st[nx, y + 1, nz] and P[x, y + 2, z]:
                nxt.append((nx, y + 1, nz))
            if st[nx, y, nz]:
                nxt.append((nx, y, nz))
            elif P[nx, y, nz] and P[nx, y + 1, nz]:          # walk off an edge: fall to the first standable cell
                yy = y - 1
                while yy >= 1 and not st[nx, yy, nz] and P[nx, yy, nz]:
                    yy -= 1
                if yy >= 1 and st[nx, yy, nz]:
                    nxt.append((nx, yy, nz))
        if LD[x, y, z] or LD[x, y - 1, z]:                    # ladders: up and down
            for ny in (y + 1, y - 1):
                if 1 <= ny < sy - 1 and st[x, ny, z]:
                    nxt.append((x, ny, z))
        for c in nxt:
            if not seen[c]:
                seen[c] = True
                q.append(c)
    return seen


# ---------------------------------------------------------------------- shared helpers
def open_spots(k, y, rect, n, r, keep=(), dmin=3):
    """n spots (x, z, y) in rect at feet layer y with a clear 3 x 3 x 2 around them."""
    x1, z1, x2, z2 = rect
    out = []
    for _ in range(4000):
        if len(out) >= n:
            break
        x, z = r.randint(x1 + 1, x2 - 1), r.randint(z1 + 1, z2 - 1)
        if not k.a[x, y - 1, z]:
            continue
        if k.a[x - 1:x + 2, y:y + 2, z - 1:z + 2].any():
            continue
        if any((x - a) ** 2 + (z - b) ** 2 < dmin * dmin for a, b, _ in out + list(keep)):
            continue
        out.append((x, z, y))
    return out


def clear_site(k, x, z, y, r=2):
    """make the bomb site 5 x 5 open (furniture moved out)"""
    k.air(x - r, y, z - r, x + r, y + 2, z + r)


def perimeter(k, y, wall, h=2, gaps=()):
    """outer fence of the map at walk layer y"""
    n = k.n
    for x1, z1, x2, z2 in ((0, 0, n - 1, 0), (0, n - 1, n - 1, n - 1), (0, 0, 0, n - 1), (n - 1, 0, n - 1, n - 1)):
        k.fill(x1, y, z1, x2, y + h - 1, z2, k.b(wall))


def scatter_cover(k, y, rect, n, blocks, r, keep=()):
    x1, z1, x2, z2 = rect
    placed = 0
    for _ in range(n * 40):
        if placed >= n:
            break
        x, z = r.randint(x1, x2), r.randint(z1, z2)
        if k.occ[x, z] or k.a[x - 1:x + 3, y:y + 2, z - 1:z + 3].any():
            continue
        if any(abs(x - a) <= 3 and abs(z - b) <= 3 for a, b, *_ in keep):
            continue
        blk, w, d, h = r.choice(blocks)
        k.fill(x, y, z, x + w - 1, y + h - 1, z + d - 1, k.b(blk))
        placed += 1


def dress(k, b, yard, roof, n_yard=36, n_roof=8):
    """outdoor cover around the building (the occupied area is skipped) and cover on the roof"""
    y = b.BASE + 1
    scatter_cover(k, y, (6, 6, k.n - 10, k.n - 10), n_yard, yard, k.r)
    rx1, rz1, rx2, rz2 = b.x1 + 2, b.z1 + 2, b.x2 - 4, b.z2 - 4
    ry = b.top() + 1
    placed = 0
    for _ in range(n_roof * 40):
        if placed >= n_roof:
            break
        x, z = k.r.randint(rx1, rx2), k.r.randint(rz1, rz2)
        if k.a[x - 1:x + 3, ry:ry + 2, z - 1:z + 3].any() or not k.a[x, ry - 1, z]:
            continue
        blk, w, d, h = k.r.choice(roof)
        k.fill(x, ry, z, x + w - 1, ry + h - 1, z + d - 1, k.b(blk))
        placed += 1


def notes_from(bld, t, ct, sites, extra_ffa, k, floors):
    """common note dict: ffa = defenders + attackers + extra, drops = a few indoor spots"""
    ffa = list(ct) + list(t[::2]) + list(extra_ffa)
    drops = list(extra_ffa[:8]) or list(ct[:6])
    return dict(t=t, ct=ct, site=sites, ffa=ffa, drops=drops, bw=bld.walls, floors=floors, base=bld.BASE)


def _floors(bld, names):
    return [(bld.walk(L), names[L]) for L in bld.levels()]


# ====================================================================== maps
@design("cityannex")
def city_annex(k):
    """시청 별관: limestone civic building, 3 floors + archive basement, plaza with fountain and parked cars.
    A = 2F council chamber, B = basement archive."""
    pal = dict(wall="smooth_sandstone", floor="polished_andesite", inner="stone_bricks", trim="cut_sandstone",
               roof="smooth_stone", glass="glass_pane", stair="stone_brick_stairs")
    b = Building(k, (34, 40, 94, 84), 3, True, pal, None, corridor="x")
    b.ground("grass_block")
    perimeter(k, b.BASE + 1, "stone_brick_wall", 1)
    # plaza in front (south) with a fountain
    k.fill(40, b.BASE, 88, 88, b.BASE, 118, k.b("polished_andesite"))
    k.fill(60, b.BASE + 1, 100, 68, b.BASE + 1, 108, k.b("stone_brick_wall"))
    k.air(61, b.BASE + 1, 101, 67, b.BASE + 1, 107)
    k.fill(61, b.BASE, 101, 67, b.BASE, 107, k.b("water"))
    b.shell()
    rooms = {}
    for L, (ca, cb) in {-1: ([14, 30, 44], [20, 40]), 0: ([12, 26, 40], [16, 30, 44]), 1: ([20, 38], [14, 28, 44]),
                        2: ([16, 32, 46], [24, 40])}.items():
        rooms[L] = b.split(L, ca, cb)
    # stairs: west core (all floors), east core (ground up), basement stair in the middle
    for L in range(b.n - 1):
        b.stairs(L, 36, 46, "e")
        b.stairs(L, 86, 76, "w")
    b.stairs(-1, 60, 46, "e")
    b.stairs(-1, 70, 76, "w")
    # roof hatch + ladder from the top floor; outside ladder on the north wall to the roof
    tx, tz = 64, 62
    b.ladder_up(tx, tz, b.walk(2), b.top() + 1, "s", backing=pal["inner"])
    k.air(tx, b.top(), tz, tx, b.top(), tz)
    b.ladder_up(50, 39, b.walk(0), b.top() + 1, "n")
    for L in (0, 1, 2):
        b.breach_room_walls(L, 3)
    b.breach_room_walls(-1, 2)
    b.entries([("s", 28), ("s", 14), ("n", 40), ("w", 20), ("e", 22)],
              [("s", 6, 0), ("s", 50, 0), ("n", 10, 0), ("e", 34, 1), ("w", 10, 1), ("n", 26, 2)])
    keep = []
    a_room, b_room = rooms[1][1], rooms[-1][2]
    A, B = b.center(a_room, 1), b.center(b_room, -1)
    keep = [(A[0], A[1]), (B[0], B[1])]
    for L, rs in rooms.items():
        for rr in rs:
            b.furnish(L, rr, [("bookshelf", 2), ("barrel", 1), ("crafting_table", 1), ("oak_planks", 1), ("bookshelf", 1)], keep)
    clear_site(k, *A)
    clear_site(k, *B)
    dress(k, b, [("oak_leaves", 2, 1, 2), ("stone_brick_wall", 3, 1, 1), ("stone_bricks", 1, 3, 1), ("spruce_leaves", 1, 2, 2)], [("iron_block", 2, 2, 1), ("light_gray_concrete", 1, 3, 1), ("smooth_stone", 2, 1, 1)])
    # outside: cars and planters
    y = b.BASE + 1
    for x, z in ((20, 96), (26, 100), (100, 96), (106, 102), (14, 60), (112, 64)):
        k.car(x, z, along_x=(x % 2 == 0), color=k.r.choice(["red_concrete", "blue_concrete", "white_concrete", "black_concrete"]))
    t = open_spots(k, y, (8, 104, 120, 122), 5, k.r) + open_spots(k, y, (4, 20, 22, 100), 4, k.r) + open_spots(k, y, (106, 20, 124, 100), 4, k.r)
    ct = []
    for L in (0, 1):
        for rr in rooms[L][:6]:
            ct += open_spots(k, b.walk(L), rr, 1, k.r)
    ffa = []
    for L, rs in rooms.items():
        for rr in rs[::2]:
            ffa += open_spots(k, b.walk(L), rr, 1, k.r)
    k.notes = notes_from(b, t, ct, {"a": A, "b": B}, ffa, k, _floors(b, {-1: "B1 기록 보관실", 0: "1F", 1: "2F 의회실", 2: "3F"}))
    return k.notes


@design("broadcast")
def broadcast(k):
    """방송국: white tower block with blue glass, 3 floors, rooftop antenna mast and dishes, vans outside.
    A = 3F studio, B = 1F server room."""
    pal = dict(wall="white_concrete", floor="light_gray_concrete", inner="light_gray_concrete", trim="blue_concrete",
               roof="gray_concrete", glass="light_blue_stained_glass_pane", stair="quartz_stairs")
    b = Building(k, (38, 34, 90, 92), 3, False, pal, None, corridor="z")
    b.ground("gray_concrete_powder" if False else "stone")
    perimeter(k, 1, "iron_bars", 2)
    k.fill(30, 0, 96, 98, 0, 124, k.b("black_concrete"))           # parking lot
    for x in range(34, 96, 6):
        k.fill(x, 0, 100, x, 0, 108, k.b("white_concrete"))
    b.shell()
    rooms = {}
    for L, (ca, cb) in {0: ([12, 24, 38, 48], [16, 32, 44]), 1: ([14, 30, 44], [10, 22, 36, 48]), 2: ([18, 36], [12, 28, 42])}.items():
        rooms[L] = b.split(L, ca, cb)
    for L in range(b.n - 1):
        b.stairs(L, 44, 38, "s")
        b.stairs(L, 82, 86, "n")
    if True:                                   # extra stair 1F -> 2F in the middle of the east wing
        b.stairs(0, 78, 58, "s", w=1)
    # mast on the roof + dishes, scaffold climb on the east side
    mx, mz = 64, 60
    k.fill(mx, b.top() + 1, mz, mx, min(k.h - 2, b.top() + 10), mz, k.b("iron_bars"))
    for dx, dz in ((-6, -10), (6, 14)):
        k.fill(mx + dx - 1, b.top() + 1, mz + dz - 1, mx + dx + 1, b.top() + 1, mz + dz + 1, k.b("white_concrete"))
        k.set(mx + dx, b.top() + 2, mz + dz, k.b("smooth_quartz"))
    for y in range(1, b.top() + 2):
        k.set(92, y, 62, k.b("scaffolding"))
        k.set(92, y, 63, k.b("scaffolding"))
    k.air(90, b.top() + 1, 62, 90, b.top() + 2, 63)
    b.ladder_up(64, 40, b.walk(2), b.top() + 1, "s", backing=pal["inner"])
    k.air(64, b.top(), 40, 64, b.top(), 40)
    for L in (0, 1, 2):
        b.breach_room_walls(L, 3)
    b.entries([("s", 24), ("s", 40), ("w", 26), ("e", 30), ("n", 20)],
              [("s", 10, 0), ("w", 44, 0), ("e", 12, 0), ("n", 36, 1), ("w", 16, 2)], glass_every=2)
    A, B = b.center(rooms[2][1], 2), b.center(rooms[0][3], 0)
    keep = [(A[0], A[1]), (B[0], B[1])]
    for L, rs in rooms.items():
        for rr in rs:
            b.furnish(L, rr, [("black_concrete", 1), ("iron_block", 2), ("light_gray_wool", 1), ("smooth_stone_slab", 1)], keep)
    clear_site(k, *A)
    clear_site(k, *B)
    dress(k, b, [("gray_concrete", 3, 1, 1), ("gray_concrete", 1, 3, 1), ("barrel", 1, 1, 1), ("iron_block", 1, 1, 2)], [("iron_block", 2, 2, 1), ("light_gray_concrete", 1, 3, 1), ("smooth_stone", 2, 1, 1)])
    for x, z in ((40, 112), (58, 114), (76, 110), (18, 60), (108, 70)):
        k.truck(x, z, along_x=True, cab="white_concrete", box="light_blue_concrete")
    t = open_spots(k, 1, (28, 98, 100, 122), 5, k.r) + open_spots(k, 1, (4, 6, 30, 60), 4, k.r) + open_spots(k, 1, (98, 6, 124, 60), 4, k.r)
    ct, ffa = [], []
    for L in (0, 1):
        for rr in rooms[L][:6]:
            ct += open_spots(k, b.walk(L), rr, 1, k.r)
    for L, rs in rooms.items():
        for rr in rs[1::2]:
            ffa += open_spots(k, b.walk(L), rr, 1, k.r)
    k.notes = notes_from(b, t, ct, {"a": A, "b": B}, ffa, k, _floors(b, {0: "1F 서버실", 1: "2F", 2: "3F 스튜디오"}))
    return k.notes


@design("museum")
def museum(k):
    """미술관: sandstone galleries, 2 floors + storage basement, an open atrium through the ground and first floor
    with a balcony, sculpture garden. A = 1F east gallery, B = basement storage vault."""
    pal = dict(wall="smooth_quartz", floor="polished_diorite", inner="quartz_bricks", trim="chiseled_quartz_block",
               roof="smooth_quartz", glass="white_stained_glass_pane", stair="quartz_stairs")
    b = Building(k, (30, 38, 98, 88), 2, True, pal, None, corridor="x")
    b.ground("grass_block")
    perimeter(k, b.BASE + 1, "quartz_pillar", 1)
    b.shell()
    rooms = {}
    for L, (ca, cb) in {-1: ([16, 34, 50], [22, 44]), 0: ([14, 26, 42, 54], [18, 36, 50]), 1: ([22, 44], [16, 30, 48])}.items():
        rooms[L] = b.split(L, ca, cb, cw=5)
    # atrium: hole through the first-floor slab around the middle of the corridor, with a glass rail
    ax1, ax2, az1, az2 = 56, 72, 61, 65
    k.air(ax1, b.slab(1), az1, ax2, b.slab(1), az2)
    k.fill(ax1 - 1, b.walk(1), az1 - 1, ax2 + 1, b.walk(1), az1 - 1, k.b("glass_pane"))
    k.fill(ax1 - 1, b.walk(1), az2 + 1, ax2 + 1, b.walk(1), az2 + 1, k.b("glass_pane"))
    for L in (0,):
        b.stairs(L, 32, 44, "e")
        b.stairs(L, 96, 82, "w")
    b.stairs(-1, 48, 44, "e")
    b.stairs(-1, 80, 82, "w")
    b.ladder_up(64, 44, b.walk(1), b.top() + 1, "s", backing=pal["inner"])
    k.air(64, b.top(), 44, 64, b.top(), 44)
    b.ladder_up(98 + 1, 70, b.walk(0), b.top() + 1, "e")
    for L in (-1, 0, 1):
        b.breach_room_walls(L, 3)
    b.entries([("s", 32), ("s", 12), ("n", 30), ("w", 22), ("e", 20)],
              [("s", 48, 0), ("n", 8, 0), ("n", 52, 1), ("e", 34, 1)])
    A, B = b.center(rooms[0][4], 0), b.center(rooms[-1][1], -1)
    keep = [(A[0], A[1]), (B[0], B[1])]
    for L, rs in rooms.items():
        for rr in rs:
            b.furnish(L, rr, [("chiseled_quartz_block", 2), ("armor_stand" if False else "polished_blackstone", 2), ("quartz_pillar", 2), ("barrel", 1)], keep)
    clear_site(k, *A)
    clear_site(k, *B)
    dress(k, b, [("oak_leaves", 3, 1, 2), ("oak_leaves", 1, 3, 2), ("quartz_pillar", 1, 1, 2), ("smooth_quartz", 2, 1, 1)], [("iron_block", 2, 2, 1), ("light_gray_concrete", 1, 3, 1), ("smooth_stone", 2, 1, 1)])
    y = b.BASE + 1
    for x, z in ((14, 104), (24, 112), (104, 104), (112, 112), (64, 110)):           # sculptures
        k.fill(x, y, z, x + 1, y + 2, z + 1, k.b("polished_andesite"))
        k.set(x, y + 3, z, k.b("chiseled_stone_bricks"))
    for x in range(10, 120, 9):
        k.tree(x, 14, kind="birch") if 4 < x < 124 else None
    t = open_spots(k, y, (8, 96, 120, 122), 5, k.r) + open_spots(k, y, (4, 22, 24, 92), 4, k.r) + open_spots(k, y, (104, 22, 124, 92), 4, k.r)
    ct, ffa = [], []
    for L in (0, 1):
        for rr in rooms[L][:6]:
            ct += open_spots(k, b.walk(L), rr, 1, k.r)
    for L, rs in rooms.items():
        for rr in rs[::2]:
            ffa += open_spots(k, b.walk(L), rr, 1, k.r)
    k.notes = notes_from(b, t, ct, {"a": A, "b": B}, ffa, k, _floors(b, {-1: "B1 수장고", 0: "1F 전시실", 1: "2F 회랑"}))
    return k.notes


@design("yachtclub")
def yacht_club(k):
    """요트 클럽: white and teak clubhouse on a marina, 2 floors with a wraparound deck, piers and boats to the north.
    A = 2F bar lounge, B = 1F boathouse."""
    pal = dict(wall="white_terracotta", floor="stripped_oak_wood", inner="birch_planks", trim="dark_oak_planks",
               roof="dark_oak_planks", glass="glass_pane", stair="dark_oak_stairs")
    b = Building(k, (36, 44, 92, 84), 2, False, pal, None, corridor="x")
    b.ground("sand")
    # marina: water to the north edge, piers
    k.fill(2, 0, 2, 125, 0, 30, k.b("water"))
    k.fill(2, 0, 2, 125, 0, 2, k.b("stone_bricks"))
    k.fill(2, 0, 2, 2, 0, 30, k.b("stone_bricks"))
    k.fill(125, 0, 2, 125, 0, 30, k.b("stone_bricks"))
    k.fill(3, 0, 31, 124, 0, 32, k.b("oak_planks"))                         # quay
    for x in (20, 44, 68, 92, 110):
        k.fill(x, 0, 6, x + 2, 0, 30, k.b("spruce_planks"))                  # piers
    for x, z in ((26, 14), (50, 10), (74, 18), (98, 12)):                    # boats
        k.fill(x, 0, z, x + 2, 0, z + 6, k.b("white_concrete"))
        k.fill(x, 1, z + 1, x + 2, 1, z + 5, k.b("white_concrete"))
        k.air(x + 1, 1, z + 2, x + 1, 1, z + 4)
        k.fill(x + 1, 2, z + 3, x + 1, 4, z + 3, k.b("oak_fence"))
    perimeter(k, 1, "spruce_fence", 1)
    k.air(3, 1, 0, 124, 1, 0)                                                   # no fence on the water side
    b.shell()
    rooms = {}
    for L, (ca, cb) in {0: ([14, 28, 42], [18, 34]), 1: ([20, 36], [12, 26, 42])}.items():
        rooms[L] = b.split(L, ca, cb)
    b.stairs(0, 38, 50, "e")
    b.stairs(0, 90, 78, "w")
    b.stairs(0, 64, 50, "e", w=1)
    # wraparound deck on the first floor (outside balcony) + outside stairs up to it
    y1 = b.slab(1)
    k.fill(32, y1, 40, 96, y1, 43, k.b("stripped_oak_wood"))
    k.fill(32, y1, 85, 96, y1, 88, k.b("stripped_oak_wood"))
    k.fill(32, y1 + 1, 40, 96, y1 + 1, 40, k.b("oak_fence"))
    k.fill(32, y1 + 1, 88, 96, y1 + 1, 88, k.b("oak_fence"))
    k.stairs_run(100, 1, 82, "n", FH, "oak_stairs", fill=k.b("oak_planks"))
    k.fill(97, y1, 74, 100, y1, 88, k.b("stripped_oak_wood"))
    b.ladder_up(64, 64, b.walk(1), b.top() + 1, "s", backing=pal["inner"])
    k.air(64, b.top(), 64, 64, b.top(), 64)
    for L in (0, 1):
        b.breach_room_walls(L, 3)
    b.entries([("n", 26), ("n", 10), ("s", 30), ("w", 18), ("e", 16)],
              [("n", 40, 0), ("s", 8, 0), ("n", 20, 1), ("s", 44, 1), ("n", 34, 1), ("s", 14, 1)], glass_every=2)
    A, B = b.center(rooms[1][1], 1), b.center(rooms[0][0], 0)
    keep = [(A[0], A[1]), (B[0], B[1])]
    for L, rs in rooms.items():
        for rr in rs:
            b.furnish(L, rr, [("barrel", 1), ("spruce_planks", 1), ("white_wool", 1), ("dark_oak_log", 1)], keep)
    clear_site(k, *A)
    clear_site(k, *B)
    dress(k, b, [("barrel", 1, 1, 1), ("oak_planks", 2, 1, 1), ("spruce_log", 1, 2, 1), ("white_wool", 2, 2, 1)], [("iron_block", 2, 2, 1), ("light_gray_concrete", 1, 3, 1), ("smooth_stone", 2, 1, 1)], n_yard=22)
    t = open_spots(k, 1, (8, 92, 120, 122), 5, k.r) + open_spots(k, 1, (4, 36, 28, 90), 4, k.r) + open_spots(k, 1, (100, 36, 124, 72), 4, k.r)
    ct, ffa = [], []
    for L in (0, 1):
        for rr in rooms[L][:6]:
            ct += open_spots(k, b.walk(L), rr, 1, k.r)
    for L, rs in rooms.items():
        for rr in rs[1::2]:
            ffa += open_spots(k, b.walk(L), rr, 1, k.r)
    scatter_cover(k, 1, (6, 92, 120, 120), 14, [("barrel", 1, 1, 1), ("oak_planks", 2, 1, 1), ("spruce_log", 1, 2, 1)], k.r, keep=t)
    k.notes = notes_from(b, t, ct, {"a": A, "b": B}, ffa, k, _floors(b, {0: "1F 보트 창고", 1: "2F 바 라운지"}))
    return k.notes


@design("winery")
def winery(k):
    """와이너리 저택: brick and spruce manor, 2 floors + wine cellar, vineyard rows and a press shed outside.
    A = basement wine cellar, B = 2F master bedroom."""
    pal = dict(wall="bricks", floor="spruce_planks", inner="spruce_planks", trim="stone_bricks", roof="dark_oak_planks",
               glass="glass_pane", stair="spruce_stairs")
    b = Building(k, (40, 30, 88, 80), 2, True, pal, None, corridor="z")
    b.ground("grass_block", under="coarse_dirt")
    perimeter(k, b.BASE + 1, "cobblestone_wall", 1)
    y = b.BASE + 1
    for z in range(88, 124, 4):                                   # vineyard rows (south)
        k.fill(10, y, z, 118, y, z, k.b("oak_fence"))
        for x in range(10, 118, 3):
            k.set(x, y + 1, z, k.b("oak_leaves"))
        k.air(60, y, z, 67, y + 1, z)                             # central lane
    k.box(100, y, 30, 116, y + 4, 48, k.b("spruce_planks"), roof=k.b("dark_oak_planks"))   # press shed
    k.air(100, y, 37, 100, y + 2, 40)
    k.air(116, y, 37, 116, y + 2, 40)
    b.shell()
    rooms = {}
    for L, (ca, cb) in {-1: ([12, 26, 38], [18, 32]), 0: ([10, 22, 34, 44], [14, 28, 40]), 1: ([16, 30], [12, 24, 38])}.items():
        rooms[L] = b.split(L, ca, cb)
    b.stairs(-1, 46, 36, "s")
    b.stairs(-1, 82, 74, "n")
    b.stairs(0, 46, 52, "s")
    b.stairs(0, 82, 58, "n")
    b.ladder_up(64, 32, b.walk(1), b.top() + 1, "s", backing=pal["inner"])
    k.air(64, b.top(), 32, 64, b.top(), 32)
    b.ladder_up(39, 56, y, b.top() + 1, "w")
    for L in (-1, 0, 1):
        b.breach_room_walls(L, 3)
    b.entries([("s", 22), ("n", 20), ("w", 30), ("e", 12), ("e", 36)],
              [("s", 8, 0), ("s", 38, 0), ("w", 10, 1), ("n", 34, 1)])
    A, B = b.center(rooms[-1][1], -1), b.center(rooms[1][3], 1)
    keep = [(A[0], A[1]), (B[0], B[1])]
    for L, rs in rooms.items():
        items = [("barrel", 1), ("barrel", 2), ("spruce_log", 1)] if L < 0 else [("bookshelf", 2), ("spruce_planks", 1), ("red_wool", 1)]
        for rr in rs:
            b.furnish(L, rr, items, keep)
    clear_site(k, *A)
    clear_site(k, *B)
    dress(k, b, [("hay_block", 2, 1, 1), ("hay_block", 1, 2, 2), ("barrel", 1, 1, 1), ("oak_log", 1, 3, 1)], [("iron_block", 2, 2, 1), ("light_gray_concrete", 1, 3, 1), ("smooth_stone", 2, 1, 1)], n_yard=24)
    t = open_spots(k, y, (8, 84, 120, 122), 5, k.r) + open_spots(k, y, (4, 6, 34, 80), 4, k.r) + open_spots(k, y, (94, 52, 124, 82), 4, k.r)
    ct, ffa = [], []
    for L in (0, 1):
        for rr in rooms[L][:6]:
            ct += open_spots(k, b.walk(L), rr, 1, k.r)
    for L, rs in rooms.items():
        for rr in rs[::2]:
            ffa += open_spots(k, b.walk(L), rr, 1, k.r)
    k.notes = notes_from(b, t, ct, {"a": A, "b": B}, ffa, k, _floors(b, {-1: "B1 와인 저장고", 0: "1F", 1: "2F 침실"}))
    return k.notes
