"""돌파전 layout of a map (2026-12-22, user: "폭파 구역의 위치가 이상하고, 스폰도 다 다른곳에서 해").

The team spawn lists (t / ct) are spread over the whole width of a map, so a team started up to 100 (medium) / 200 (large)
blocks apart; the bomb sites reached into walls, and on the tactical maps A and B lay almost over each other.
layout(g, ...) gives
  site  A / B on open floor: the disc (radius sr) is walkable from its middle, no walls through it; tactical maps: both
        in the building, SEP_TAC or more apart
  bt    the attackers' base: spawn points close together, about the same walk to A and to B
  bct   the defenders' base, the same, nearer to the sites than the attackers
Distances are walking distances (steps, stairs, ladders, drops), towards the site. No random numbers: same map, same layout.
"""
from collections import deque

import numpy as np

SEP_TAC = 30
UNREACH = 10 ** 6


class Walk:
    def __init__(self, g):
        import maps_tactical as MT
        self.g = g
        self.st, self.P, self.LD = MT.walk3d(g)
        self.cells = [tuple(c) for c in np.argwhere(self.st).tolist()]
        self.next = {c: self._next(*c) for c in self.cells}
        self.prev = {c: [] for c in self.cells}
        for c, L in self.next.items():
            for d in L:
                self.prev[d].append(c)

    def _next(self, x, y, z):
        st, P, LD = self.st, self.P, self.LD
        sx, sy, sz = st.shape
        out = []
        for nx, nz in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if not (0 <= nx < sx and 0 <= nz < sz):
                continue
            if y + 1 < sy - 1 and st[nx, y + 1, nz] and P[x, y + 2, z]:
                out.append((nx, y + 1, nz))
            if st[nx, y, nz]:
                out.append((nx, y, nz))
            elif P[nx, y, nz] and P[nx, y + 1, nz]:
                yy = y - 1
                while yy >= 1 and not st[nx, yy, nz] and P[nx, yy, nz]:
                    yy -= 1
                if yy >= 1 and st[nx, yy, nz]:
                    out.append((nx, yy, nz))
        if LD[x, y, z] or LD[x, y - 1, z]:
            for ny in (y + 1, y - 1):
                if 1 <= ny < sy - 1 and st[x, ny, z]:
                    out.append((x, ny, z))
        return out

    def dist(self, c, back=False, limit=UNREACH):
        """steps from c (back: steps TO c)"""
        E = self.prev if back else self.next
        D = {c: 0}
        q = deque([c])
        while q:
            a = q.popleft()
            if D[a] >= limit:
                continue
            for b in E[a]:
                if b not in D:
                    D[b] = D[a] + 1
                    q.append(b)
        return D

    def cover(self, c, r):
        """share of the disc round c that is flat floor walkable from c without leaving its surroundings"""
        x, y, z = c
        D = self.dist(c, limit=int(r * 1.5) + 1)
        disc = [(x + i, z + j) for i in range(-r, r + 1) for j in range(-r, r + 1) if i * i + j * j <= r * r]
        return sum(1 for a, b in disc if (a, y, b) in D) / len(disc)

    def flat(self, c, h=1):
        x, y, z = c
        return all((x + i, y, z + j) in self.next for i in range(-h, h + 1) for j in range(-h, h + 1))


def _site_near(W, c, r, span):
    """the closest place to c whose disc is open"""
    best = None
    for dd in range(0, span + 1):
        ring = [(i, j) for i in range(-dd, dd + 1) for j in range(-dd, dd + 1) if max(abs(i), abs(j)) == dd]
        for i, j in sorted(ring, key=lambda p: p[0] ** 2 + p[1] ** 2):
            q = (c[0] + i, c[1], c[2] + j)
            if q not in W.next or not W.flat(q):
                continue
            v = W.cover(q, r)
            s = min(v, 0.985) - 0.014 * dd              # stay near the place the map was designed for
            if v < 0.92:
                s -= 0.5
            if best is None or s > best[0]:
                best = (s, q, v)
        if best and best[0] >= 0.985 - 0.014 * (dd + 1):
            break
    return best[1], best[2]


def _base(W, cand, DA, DB, n, want=None, clear=()):
    """(centre, points): n open spots close together; about the same walk to A and B"""
    best = None
    order = []
    for c in cand:
        if c not in DA or c not in DB or not W.flat(c):
            continue
        a, b = DA[c], DB[c]
        s = abs(a - b) + (0 if want is None else 0.5 * max(0, want[0] - min(a, b)) + 0.5 * max(0, max(a, b) - want[1]))
        order.append((s, abs(c[0] - W.st.shape[0] // 2) * 0.05, c))
    order.sort(key=lambda t: (t[0] + t[1], t[2]))
    tried = []
    for s, _x, c in order:
        if any(max(abs(c[0] - t[0]), abs(c[2] - t[2])) < 3 and c[1] == t[1] for t in tried):
            continue
        tried.append(c)
        D = W.dist(c, limit=13)
        pts = []
        for p in sorted((p for p in D if p[1] == c[1]), key=lambda p: (D[p], p)):
            if W.flat(p) and all(max(abs(p[0] - q[0]), abs(p[2] - q[2])) >= 3 for q in pts):
                pts.append(p)
                if len(pts) >= n:
                    break
        # few points or a base that is stretched out: worse
        v = s + 6 * (n - len(pts)) + max((D[p] for p in pts), default=99)
        if best is None or v < best[0]:
            best = (v, c, pts)
        if len(tried) >= 60:
            break
    return best[1], best[2]


def _p2(c, tac):
    return (c[0], c[2], c[1]) if tac else (c[0], c[2])


def layout(g, S, site, t, tac=False, floors=(), base=0):
    W = Walk(g)
    r = 5 if tac else 7
    big = S >= 200
    n = 12 if big else 10

    def c3(p):
        return (p[0], p[2] if len(p) > 2 else 1, p[1])
    ground = base + 1
    dep = max(12, int(S * 0.12))
    south = [c for c in W.cells if c[1] == ground and c[2] >= S - 1 - dep and 4 <= c[0] < S - 4 and c[2] < S - 3]
    if not tac:
        A, va = _site_near(W, c3(site["a"]), r, 14)
        B, vb = _site_near(W, c3(site["b"]), r, 14)
        north = [c for c in W.cells if c[1] == ground and c[2] <= dep and c[2] > 2 and 4 <= c[0] < S - 4]
        want = None
    else:
        A, va, B, vb = _tac_sites(W, site, r, floors, south, S)
        ys = {y for y, _ in floors}
        north = [c for c in W.cells if c[1] in ys and _inside(g, c)]
        want = (22, 60)
    DA, DB = W.dist(A, back=True), W.dist(B, back=True)
    ct_c, ct = _base(W, north, DA, DB, n, want)
    t_c, tt = _base(W, south, DA, DB, n)
    return dict(site={"a": _p2(A, tac), "b": _p2(B, tac)}, sr=r, bt=[_p2(p, tac) for p in tt], bct=[_p2(p, tac) for p in ct],
                info=dict(cover=(round(va, 2), round(vb, 2)), t=(DA[t_c], DB[t_c]), ct=(DA[ct_c], DB[ct_c]),
                          ab=round(((A[0] - B[0]) ** 2 + (A[2] - B[2]) ** 2) ** 0.5)))


def _inside(g, c):
    """something solid over the head"""
    import maps
    col = g.a[c[0], c[1] + 2:, c[2]]
    return any(v and not maps._passable(g.pal[v][0]) for v in set(col.tolist()))


def _tac_sites(W, site, r, floors, south, S):
    """two rooms of the building, on different floors when possible, far apart, as fair as possible for the attackers"""
    good = []
    for y, _name in floors:
        cells = [c for c in W.cells if c[1] == y and _inside(W.g, c) and W.flat(c, 3)]
        for c in cells:
            if c[0] % 2 or c[2] % 2:
                continue
            v = W.cover(c, r)
            if v >= 0.93:
                good.append((v, c))
    old = [(p[0], p[2], p[1]) for p in (site["a"], site["b"])]
    mid = min(south, key=lambda c: (abs(c[0] - S // 2), abs(c[2] - (S - 12))))
    D0 = W.dist(mid)
    best = None
    for i, (va, a) in enumerate(good):
        for vb, b in good[i + 1:]:
            d = ((a[0] - b[0]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5
            if d < SEP_TAC or a not in D0 or b not in D0:
                continue
            keep = min(min(abs(p[0] - o[0]) + abs(p[2] - o[2]) + 12 * (p[1] != o[1]) for o in old) for p in (a, b))
            s = min(d, 44) + (10 if a[1] != b[1] else 0) + 30 * (va + vb) - 0.35 * abs(D0[a] - D0[b]) - 0.3 * keep - 0.1 * (D0[a] + D0[b])
            if best is None or s > best[0]:
                best = (s, a, va, b, vb)
    if best is None:
        raise ValueError(f"no two bomb sites {SEP_TAC} apart ({len(good)} open rooms)")
    _s, a, va, b, vb = best
    if a[0] + a[2] > b[0] + b[2]:                     # A on the west / north side
        a, va, b, vb = b, vb, a, va
    return a, va, b, vb


def problems(key, meta):
    """what a bad layout looks like (build stops on these)"""
    out = []
    i = meta["bomb"]
    tac, big = bool(meta.get("tac")), meta["size"] >= 200
    if min(i["cover"]) < 0.9:
        out.append(f"site floor {i['cover']}")
    if i["ab"] < (SEP_TAC if tac else 45):
        out.append(f"sites only {i['ab']} apart")
    for nm in ("bt", "bct"):
        L = meta[nm]
        sp = max(max(abs(a[0] - b[0]), abs(a[1] - b[1])) for a in L for b in L)
        if len(L) < 8 or sp > 22:
            out.append(f"{nm}: {len(L)} points, {sp} apart")
    if abs(i["t"][0] - i["t"][1]) > (40 if big else 25):
        out.append(f"attackers' walk {i['t']}")
    if abs(i["ct"][0] - i["ct"][1]) > (40 if big else 25):
        out.append(f"defenders' walk {i['ct']}")
    for a, b in zip(i["ct"], i["t"]):
        if a > 0.85 * b:
            out.append(f"defenders {i['ct']} not nearer than attackers {i['t']}")
            break
    return out
