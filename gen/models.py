"""Weapon models (2026-12-14 rewrite).

Vanilla block textures are the materials (as in IRONSIGHT): every face samples its block texture at 1 px per model
unit, which gives the metal / wood / polymer surfaces their grain. 26.3 accepts any element rotation angle (used for
raked grips, banana magazines, stock drop, octagonal drums) and per-element light_emission (sights, coils, lenses).

Frame: x is centred on 8, the bore runs along z at y = BY with the muzzle toward -z, the grip sits around z 8-10 and
the receiver ends near z 9.5, as the DISPLAY transforms in rp.py expect. fit() keeps everything inside -16..32.

Every firearm gets a hand-written spec in SPEC (layout, receiver, barrel, handguard, magazine, stock, grip, optic,
muzzle, underbarrel, extras, colour scheme), so each weapon has its own silhouette; specials, launchers and melee
weapons are built by their own functions.
"""
import math

MAT = {
    "blk": "black_concrete", "gun": "polished_blackstone", "gray": "gray_concrete", "lgray": "light_gray_concrete",
    "white": "white_concrete", "quartz": "quartz_block_top", "steel": "iron_block", "dsteel": "netherite_block",
    "wood": "dark_oak_planks", "lwood": "spruce_planks", "rwood": "mangrove_planks", "owood": "acacia_planks",
    "bwood": "birch_planks", "tan": "sandstone_top", "mud": "packed_mud", "olive": "green_terracotta",
    "moss": "moss_block", "terra": "terracotta", "bterra": "brown_terracotta", "red": "red_concrete",
    "orange": "orange_concrete", "yellow": "yellow_concrete", "lime": "lime_concrete", "green": "green_concrete",
    "cyan": "cyan_concrete", "lblue": "light_blue_concrete", "blue": "blue_concrete", "purple": "purple_concrete",
    "magenta": "magenta_concrete", "pink": "pink_concrete", "brown": "brown_concrete", "gold": "gold_block",
    "copper": "cut_copper", "oxcop": "oxidized_cut_copper", "ice": "packed_ice", "bice": "blue_ice",
    "lantern": "sea_lantern", "amethyst": "amethyst_block", "redstone": "redstone_block", "diamond": "diamond_block",
    "obsid": "obsidian", "cobs": "crying_obsidian", "leather": "brown_wool", "bwool": "black_wool",
    "magma": "magma", "glowstone": "glowstone", "shroom": "shroomlight", "prism": "prismarine",
    "lapis": "lapis_block", "emerald": "emerald_block",
}
X = 8.0      # centre line

# 2026-12-16 (user request: "조준경이 달린 총기들에 조준 기능"): the model code records every optic it draws in _OPT, and
# optic_scope(build) turns them into the t.scope level the gun gets when its table value is 0 (dp_core db/weapons,
# skill_weapons for drawn skill weapons): 2 = 3.5x sniper scope, 1 = 1.8x round scope, 3 = 1.35x red-dot sight
# (tinp:scope3, no black mask). Iron sights / carry handles give nothing.
_OPT = set()
OPT_LEVEL = {"long": 2, "big": 2, "scope": 1, "fwd": 1, "hscope": 1, "acog": 1, "thermal": 1, "pscope": 1,
             "rscope": 1, "dot": 3, "holo": 3, "pdot": 3, "side": 3}


def optic_scope(build):
    """Build a model (build() -> elements) and return its scope level from the optics drawn (0 = none)."""
    _OPT.clear()
    build()
    lv = {OPT_LEVEL[o] for o in _OPT if o in OPT_LEVEL}
    for v in (2, 1, 3):
        if v in lv:
            return v
    return 0
BY = 9.7     # bore height

# 2026-12-17 (reload animation copy): when TAG is on (gen/reload_anim.py only), every element remembers the part it
# belongs to in e["_s"] (G.sec, set with `with g.S("mag"):`), so the reload frames can move the magazine, bolt, slide...
# With TAG off (the normal build) the elements are exactly as before.
TAG = False
# 2026-12-24 (attachment copy G:/TINP_PARTS): with TAG on, elements drawn as a removable attachment slot's default part
# (stock, muzzle device, optic, underbarrel, magazine) also get e["_a"] = slot, and the builder records where the
# attachments go in ANCHOR (gen/attach.py). With TAG off nothing changes.
ANCHOR = {}


class G:
    """Element list for one model."""

    def __init__(self):
        self.E = []
        self.rot = None
        self.sec = "body"
        self.att = None

    def b(self, f, t, m, rot=None, glow=False):
        f = [round(min(a, c), 3) for a, c in zip(f, t)]
        t2 = [round(max(a, c), 3) for a, c in zip(f, t)]
        t = [max(t2[k], f[k] + 0.02) for k in range(3)]
        dx, dy, dz = (t[k] - f[k] for k in range(3))
        i = len(self.E)

        def uv(a, c):
            a, c = min(a, 16), min(c, 16)
            ou = round((i * 3.7) % (16 - a), 2) if a < 15.9 else 0
            ov = round((i * 5.3) % (16 - c), 2) if c < 15.9 else 0
            return [ou, ov, round(ou + a, 3), round(ov + c, 3)]

        tex = "#" + m
        faces = {"north": {"uv": uv(dx, dy), "texture": tex}, "south": {"uv": uv(dx, dy), "texture": tex},
                 "east": {"uv": uv(dz, dy), "texture": tex}, "west": {"uv": uv(dz, dy), "texture": tex},
                 "up": {"uv": uv(dx, dz), "texture": tex}, "down": {"uv": uv(dx, dz), "texture": tex}}
        e = {"from": f, "to": t, "faces": faces}
        r = rot or self.rot
        if r:
            ax, ang, o = r
            if ang:
                e["rotation"] = {"angle": round(ang, 2), "axis": ax, "origin": [round(v, 3) for v in o]}
        if glow:
            e["light_emission"] = 15
        if TAG:
            e["_s"] = self.sec
            if self.att:
                e["_a"] = self.att
        self.E.append(e)
        return e

    class _Sec:
        def __init__(self, g, s):
            self.g, self.s = g, s

        def __enter__(self):
            self.old, self.g.sec = self.g.sec, self.s

        def __exit__(self, *a):
            self.g.sec = self.old

    def S(self, sec):
        """`with g.S("mag"):` tags the elements drawn inside (reload animation parts)"""
        return G._Sec(self, sec)

    def mirror(self, f, t, m, **kw):
        """the box and its mirror across x = 8"""
        self.b(f, t, m, **kw)
        self.b([16 - t[0], f[1], f[2]], [16 - f[0], t[1], t[2]], m, **kw)

    class _R:
        def __init__(self, g, r):
            self.g, self.r = g, r

        def __enter__(self):
            self.old, self.g.rot = self.g.rot, self.r

        def __exit__(self, *a):
            self.g.rot = self.old

    def R(self, ax, ang, o):
        return G._R(self, (ax, ang, o))

    def octo(self, c, r, z0, z1, m, ax="z", glow=False):
        """octagonal prism around an axis line: ax z -> centre c=(x,y); ax y -> c=(x,z); ax x -> c=(y,z)"""
        k = r * 0.42
        if ax == "z":
            x, y = c
            self.b([x - r, y - k, z0], [x + r, y + k, z1], m, glow=glow)
            self.b([x - k, y - r, z0], [x + k, y + r, z1], m, glow=glow)
            self.b([x - r * 0.72, y - r * 0.72, z0], [x + r * 0.72, y + r * 0.72, z1], m, rot=("z", 45, (x, y, z0)), glow=glow)
        elif ax == "x":
            y, z = c
            self.b([z0, y - r, z - k], [z1, y + r, z + k], m, glow=glow)
            self.b([z0, y - k, z - r], [z1, y + k, z + r], m, glow=glow)
            self.b([z0, y - r * 0.72, z - r * 0.72], [z1, y + r * 0.72, z + r * 0.72], m, rot=("x", 45, (z0, y, z)), glow=glow)
        else:
            x, z = c
            self.b([x - r, z0, z - k], [x + r, z1, z + k], m, glow=glow)
            self.b([x - k, z0, z - r], [x + k, z1, z + r], m, glow=glow)
            self.b([x - r * 0.72, z0, z - r * 0.72], [x + r * 0.72, z1, z + r * 0.72], m, rot=("y", 45, (x, z0, z)), glow=glow)


def fit(E, lo=-16.0, hi=32.0):
    """26.3 rejects element coordinates outside -16..32: shift the model (and rotation origins) back inside."""
    for ax in range(3):
        mn = min(min(e["from"][ax], e["to"][ax]) for e in E)
        mx = max(max(e["from"][ax], e["to"][ax]) for e in E)
        d = (lo - mn) if mn < lo else (hi - mx) if mx > hi else 0
        if d:
            for e in E:
                e["from"][ax] = round(e["from"][ax] + d, 3)
                e["to"][ax] = round(e["to"][ax] + d, 3)
                if "rotation" in e:
                    e["rotation"]["origin"][ax] = round(e["rotation"]["origin"][ax] + d, 3)
    return E


def _corners(e):
    f, t = e["from"], e["to"]
    pts = [[t[0] if i & 1 else f[0], t[1] if i & 2 else f[1], t[2] if i & 4 else f[2]] for i in range(8)]
    r = e.get("rotation")
    if r:
        o = r["origin"]
        steps = [(r["axis"], r["angle"])] if "axis" in r else [(k, r.get(k, 0)) for k in ("x", "y", "z")]
        for axn, ang in steps:                      # same convention as reload_anim.rotm (Rz Ry Rx for euler)
            if not ang:
                continue
            a = math.radians(ang)
            c, s = math.cos(a), math.sin(a)
            i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axn]
            for p in pts:
                u, v = p[i] - o[i], p[j] - o[j]
                p[i], p[j] = o[i] + u * c - v * s, o[j] + u * s + v * c
    return pts


def attach(E, tol=0.06, reach=0.85):
    """2026-12-17 (user report "모델이 깨져 있음"): parts that hang a little off the gun (fore grips and bipods under the
    handguard, sights over the slide, side optics, tanks) are slid onto it. A part (group of touching elements) that
    does not touch the biggest group and is at most `reach` px away along one axis moves by that gap. Run on the model
    as built, before the reload / swing frames move parts on purpose."""
    for _ in range(12):
        B = []
        for e in E:
            P = _corners(e)
            B.append(([min(p[k] for p in P) for k in range(3)], [max(p[k] for p in P) for k in range(3)]))
        n = len(E)
        par = list(range(n))

        def root(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i
        for a in range(n):
            for b in range(a + 1, n):
                if all(B[a][0][k] <= B[b][1][k] + tol and B[b][0][k] <= B[a][1][k] + tol for k in range(3)):
                    par[root(a)] = root(b)
        groups = {}
        for i in range(n):
            groups.setdefault(root(i), []).append(i)
        gs = sorted(groups.values(), key=len, reverse=True)
        if len(gs) < 2:
            return E
        main, moved = gs[0], False
        for grp in gs[1:]:
            best = None
            for a in grp:
                for b in main:
                    g = [max(0.0, B[a][0][k] - B[b][1][k], B[b][0][k] - B[a][1][k]) for k in range(3)]
                    if sum(1 for v in g if v > tol) != 1:
                        continue
                    ax = max(range(3), key=lambda k: g[k])
                    sign = -1 if B[a][0][ax] > B[b][1][ax] else 1
                    if best is None or g[ax] < best[0]:
                        best = (g[ax], ax, sign)
            if best is None or best[0] > reach:
                continue
            d = round(best[2] * best[0], 3)
            for a in grp:
                e = E[a]
                e["from"][best[1]] = round(e["from"][best[1]] + d, 3)
                e["to"][best[1]] = round(e["to"][best[1]] + d, 3)
                if "rotation" in e:
                    e["rotation"]["origin"][best[1]] = round(e["rotation"]["origin"][best[1]] + d, 3)
            moved = True
            break                                   # groups changed: measure again
        if not moved:
            return E
    return E


def textures(E):
    used = sorted({f["texture"][1:] for e in E for f in e["faces"].values()})
    t = {m: "minecraft:block/" + MAT[m] for m in used}
    t["particle"] = t[used[0]]
    return t


# ------------------------------------------------------------------ colour schemes
# body (upper receiver), low (lower receiver / frame), metal (barrel, small steel), dark (small dark parts),
# grip, stock, hg (handguard), mag, acc (accent), glow (glowing accent), lens (scope lens)
BASE = dict(body="gun", low="blk", metal="dsteel", dark="blk", grip="blk", stock="blk", hg="gun", mag="blk",
            acc="red", glow="red", lens="lblue")
SCH = {
    "blk": {},
    "blk2": dict(body="blk", low="gun", hg="blk", stock="gun", acc="gray", glow="lime"),
    "gray": dict(body="gray", hg="gray", stock="gray", mag="gun", acc="orange", glow="orange"),
    "lgray": dict(body="lgray", low="gray", hg="lgray", stock="gray", mag="gray", grip="gray", acc="blue"),
    "tan": dict(body="tan", hg="tan", stock="tan", mag="mud", grip="tan", acc="mud", glow="lime"),
    "fde": dict(body="mud", hg="mud", stock="mud", mag="blk", grip="mud", acc="tan", glow="orange"),
    "two": dict(body="gun", hg="tan", stock="tan", mag="tan", grip="tan", acc="tan"),
    "od": dict(body="olive", hg="olive", stock="olive", mag="olive", grip="blk", acc="moss", glow="lime"),
    "od2": dict(body="gun", hg="olive", stock="olive", mag="gun", grip="olive", acc="olive", glow="lime"),
    "ak": dict(body="dsteel", low="dsteel", metal="steel", grip="rwood", stock="wood", hg="wood", mag="terra", acc="gold"),
    "wood": dict(body="dsteel", low="dsteel", metal="steel", grip="wood", stock="wood", hg="wood", mag="dsteel", acc="gold"),
    "lwood": dict(body="steel", low="dsteel", grip="lwood", stock="lwood", hg="lwood", mag="dsteel", acc="gold"),
    "owood": dict(body="dsteel", low="blk", grip="owood", stock="owood", hg="owood", mag="dsteel", acc="copper"),
    "rwood": dict(body="gun", low="dsteel", grip="rwood", stock="rwood", hg="rwood", mag="gun", acc="gold"),
    "steel": dict(body="steel", low="gray", metal="lgray", grip="blk", stock="lgray", hg="lgray", mag="steel", acc="blue", glow="lblue"),
    "white": dict(body="white", low="lgray", metal="gray", dark="gray", grip="lgray", stock="white", hg="white", mag="lgray", acc="cyan", glow="lblue"),
    "snow": dict(body="quartz", low="lgray", metal="steel", grip="gray", stock="quartz", hg="ice", mag="bice", acc="lblue", glow="lblue", lens="bice"),
    "red": dict(body="blk", hg="red", stock="red", mag="gun", acc="red", glow="red"),
    "hornet": dict(body="yellow", low="blk", hg="blk", stock="yellow", mag="blk", grip="blk", acc="blk", glow="yellow"),
    "ember": dict(body="blk", low="dsteel", hg="dsteel", stock="gun", mag="dsteel", acc="orange", glow="orange"),
    "volt": dict(body="yellow", low="gun", hg="gun", stock="gun", mag="yellow", acc="blk", glow="lblue"),
    "arc": dict(body="gray", low="blk", hg="blue", stock="gray", mag="lapis", acc="lblue", glow="lblue"),
    "purple": dict(body="gun", low="blk", hg="purple", stock="gun", mag="amethyst", acc="magenta", glow="magenta"),
    "copper": dict(body="copper", low="dsteel", hg="oxcop", stock="dsteel", mag="copper", grip="blk", acc="gold", glow="orange"),
    "gold": dict(body="blk", low="gun", metal="gold", hg="blk", stock="blk", mag="gold", acc="gold", glow="yellow"),
    "dragon": dict(body="red", low="blk", hg="gun", stock="rwood", grip="rwood", mag="red", acc="gold", glow="orange"),
    "phoenix": dict(body="gold", low="blk", hg="orange", stock="blk", mag="orange", acc="red", glow="orange"),
    "green": dict(body="green", low="blk", hg="green", stock="blk", mag="blk", acc="lime", glow="lime"),
    "blue": dict(body="blue", low="blk", hg="gun", stock="blue", mag="blk", acc="lblue", glow="lblue"),
    "pink": dict(body="pink", low="white", hg="white", stock="pink", mag="white", grip="white", acc="magenta", glow="magenta"),
    "titan": dict(body="white", low="gray", metal="dsteel", hg="red", stock="white", mag="gray", acc="red", glow="orange"),
}

# ------------------------------------------------------------------ long guns
CLASS_DEF = {
    "smg": dict(rl=6.5, hgl=3.6, bl=2.0, ml=3.4, md=1.6, sl=4.5, w=1.6, stock="wire", hg="slim", mag="stick", opt="iron"),
    "rifle": dict(rl=8.0, hgl=6.0, bl=4.0, ml=4.0, md=1.8, sl=6.0, w=1.8, stock="tube", hg="rail", mag="pmag", opt="dot"),
    "dmr": dict(rl=8.5, hgl=7.0, bl=6.0, ml=3.0, md=1.8, sl=6.5, w=1.8, stock="solid", hg="mlok", mag="stick", opt="scope"),
    "sniper": dict(rl=9.0, hgl=7.0, bl=9.0, ml=2.2, md=1.8, sl=7.0, w=1.9, stock="thumb", hg="slim", mag="stick", opt="long",
                   bar="heavy", ex=("bolt",)),
    "shotgun": dict(rl=7.5, hgl=6.0, bl=5.0, ml=2.6, md=1.8, sl=6.5, w=1.9, stock="solid", hg="pump", mag="tube", opt="iron",
                    bar="sg"),
    "lmg": dict(rl=9.0, hgl=6.0, bl=6.0, ml=3.0, md=2.0, sl=6.0, w=2.1, stock="heavy", hg="heavy", mag="box", opt="iron",
                bar="heavy", und="bipod"),
}


def long_gun(w, S):
    D = dict(CLASS_DEF[S.get("cls", w.cls if w.cls in CLASS_DEF else "rifle")])
    D.update(S)
    S = D
    M = dict(BASE)
    M.update(SCH[S.get("sch", "blk")])
    M.update(S.get("m", {}))
    g = G()
    ex = set(S.get("ex", ()))
    hw = S["w"] / 2
    rh = S.get("rh", 11.0)
    lay = S.get("lay", "std")
    RB = 9.5
    RF = RB - S["rl"]
    GZ = RB - 0.8
    md, ml = S["md"], S["ml"]
    MT = 7.6
    if lay in ("bull", "p90"):
        RF = -0.5
        GZ = RF + 3.3
        RB = RF + S.get("blen", 14.5)
        MZ = GZ + 1.6
    elif lay == "uzi":
        GZ = (RF + RB) / 2 + 0.6
        MZ = GZ - md / 2
    else:
        MZ = max(GZ - 3.1 - md, RF + 0.4)
    HF = RF - S["hgl"]
    front = HF - S["bl"]
    if S["hg"] == "none":
        HF = RF
    if S.get("hg") == "full":
        HF = RF - S["hgl"]
    # ---- receiver
    if lay in ("bull", "p90"):
        g.b([X - hw, 9.35, RF], [X + hw, rh, RB], M["body"])
        g.b([X - hw, 8.0, RF], [X + hw, 9.35, GZ + 0.9], M["low"])
        g.b([X - hw, 7.0, GZ + 0.9], [X + hw, 9.35, RB], M["stock"] if lay == "bull" else M["body"])
        g.b([X - hw - 0.05, 6.8, RB], [X + hw + 0.05, rh + 0.15, RB + 0.5], M["dark"])               # butt pad
        g.b([X + hw, 9.8, RB - 4.2], [X + hw + 0.04, 10.5, RB - 2.6], "blk")                           # port
        if lay == "p90":                                                                                # thumbhole
            g.b([X - hw - 0.02, 7.5, GZ + 1.2], [X + hw + 0.02, 8.6, GZ + 3.2], "blk")
        g.b([7.8, 5.6, GZ - 2.4], [8.2, 5.9, GZ + 0.6], M["low"])                                      # full guard
        g.b([7.8, 5.9, GZ - 2.4], [8.2, 8.0, GZ - 2.1], M["low"])
        g.b([7.92, 7.2, GZ - 1.6], [8.08, 8.0, GZ - 1.3], M["metal"])
    else:
        g.b([X - hw, 8.0, RF], [X + hw, 9.35, RB], M["low"])
        g.b([X - hw, 9.35, RF], [X + hw, rh, RB], M["body"])
        if lay == "vector":                                                                             # slanted lower
            g.b([X - hw, 6.6, RF + 0.3], [X + hw, 8.1, RF + 3.6], M["low"], rot=("x", -28, (X, 8.1, RF + 3.6)))
        g.b([X + hw, 9.75, RF + 1.2], [X + hw + 0.04, 10.45, RF + 3.0], "blk")                         # ejection port
        if "noch" not in ex:
            with g.S("ch"):
                g.b([X + hw, 9.95, RB - 2.6], [X + hw + 0.55, 10.3, RB - 2.1], M["metal"])             # charging handle
        g.b([X - hw + 0.1, 8.2, RB], [X + hw - 0.1, rh - 0.2, RB + 0.3], M["dark"])                    # end plate
        tgf = MZ + md + 0.15 if S["mag"] not in ("none", "tube", "top", "side", "pan", "helix", "grip") else GZ - 3.0
        if lay != "uzi":
            g.b([7.8, 6.95, tgf], [8.2, 7.25, GZ - 0.6], M["low"])                                   # trigger guard
            g.b([7.8, 7.25, tgf], [8.2, 8.0, tgf + 0.3], M["low"])
            g.b([7.92, 7.3, GZ - 1.9], [8.08, 8.0, GZ - 1.6], M["metal"])                             # trigger
        if S["mag"] in ("stick", "pmag", "curve", "drum", "cell", "box", "belt"):
            g.b([X - hw - 0.08, 7.5, MZ - 0.25], [X + hw + 0.08, 8.02, MZ + md + 0.25], M["low"])     # magwell
    # ---- grip
    gr = S.get("grip", "std")
    if lay == "uzi":
        with g.R("x", -8, (X, 8.0, GZ)):
            g.b([7.35, 4.4, GZ - 0.8], [8.65, 8.05, GZ + 0.8], M["grip"])
            with g.S("mag"):
                g.b([7.45, 2.6, GZ - 0.6], [8.55, 4.4, GZ + 0.6], M["mag"])
                g.b([7.35, 2.3, GZ - 0.7], [8.65, 2.6, GZ + 0.7], M["dark"])
        g.b([7.8, 7.0, GZ - 2.6], [8.2, 7.3, GZ - 0.7], M["low"])
        g.b([7.8, 7.3, GZ - 2.6], [8.2, 8.0, GZ - 2.3], M["low"])
        g.b([7.92, 7.3, GZ - 1.7], [8.08, 8.0, GZ - 1.4], M["metal"])
    elif gr in ("std", "wood", "vert"):
        ang = {"std": -18, "wood": -24, "vert": -4}[gr]
        gm = M["stock"] if gr == "wood" else M["grip"]
        gy = 7.0 if lay in ("bull", "p90") else 8.05
        with g.R("x", ang, (X, gy, GZ)):
            g.b([7.35, gy - 3.4, GZ - 0.75], [8.65, gy, GZ + 0.75], gm)
            g.b([7.3, gy - 3.65, GZ - 0.85], [8.7, gy - 3.35, GZ + 0.85], M["dark"])
            g.b([8.65, gy - 2.9, GZ - 0.4], [8.69, gy - 0.6, GZ + 0.4], M["dark"])                    # texture panel
    # ---- barrel
    g.sec = "barrel"
    bar = S.get("bar", "std")
    r = {"std": 0.35, "heavy": 0.5, "sg": 0.48, "fluted": 0.45, "thin": 0.28}.get(bar, 0.35)
    if bar == "twin":
        g.b([X - 0.42, BY - 0.42, front], [X + 0.42, BY + 0.42, RF], M["metal"])
        g.b([X - 0.42, BY - 1.3, front], [X + 0.42, BY - 0.46, RF], M["metal"])
        g.b([X - 0.15, BY - 0.15, front - 0.02], [X + 0.15, BY + 0.15, front], "blk")
    elif bar == "rotary":
        for k in range(6):
            a = k * math.pi / 3
            cx, cy = X + 0.68 * math.cos(a), BY + 0.68 * math.sin(a)
            g.b([cx - 0.24, cy - 0.24, front], [cx + 0.24, cy + 0.24, RF - 0.5], M["metal"])
        g.b([X - 0.25, BY - 0.25, front + 0.4], [X + 0.25, BY + 0.25, RF], M["dark"])
        for z in (front + 0.6, (front + RF) / 2):
            g.octo((X, BY), 1.05, z, z + 0.6, M["dark"])
    elif bar == "bigrotary":
        for k in range(3):
            a = k * 2 * math.pi / 3 + math.pi / 2
            cx, cy = X + 0.75 * math.cos(a), BY + 0.75 * math.sin(a)
            g.b([cx - 0.42, cy - 0.42, front], [cx + 0.42, cy + 0.42, RF - 0.5], M["metal"])
        for z in (front + 0.5, (front + RF) / 2):
            g.octo((X, BY), 1.45, z, z + 0.8, M["dark"])
    elif bar == "rails":
        g.b([X - 0.55, BY + 0.4, front], [X + 0.55, BY + 0.85, RF], M["metal"])
        g.b([X - 0.55, BY - 0.85, front], [X + 0.55, BY - 0.4, RF], M["metal"])
        g.b([X - 0.22, BY - 0.2, front + 0.3], [X + 0.22, BY + 0.2, RF], M["glow"], glow=True)
        for z in [front + 1 + k * 2.2 for k in range(int((RF - front - 1) / 2.2))]:
            g.b([X - 0.7, BY - 1.0, z], [X + 0.7, BY + 1.0, z + 0.35], M["dark"])
    else:
        g.b([X - r, BY - r, front], [X + r, BY + r, RF], M["metal"])
        if bar == "fluted":
            g.mirror([X + r, BY - 0.08, front + 0.4], [X + r + 0.03, BY + 0.08, HF], "blk")
        if bar == "coil":
            for k in range(int((HF - front) / 1.4)):
                z = front + 0.6 + k * 1.4
                g.b([X - 0.7, BY - 0.7, z], [X + 0.7, BY + 0.7, z + 0.45], M["glow"], glow=True)
    # ---- front sight / gas block on iron-sighted guns
    if S["opt"] in ("iron", "fwd") and S["hg"] not in ("shroud",) and lay not in ("bull", "p90"):
        g.b([7.6, BY + 0.25, HF - 1.0], [8.4, BY + 0.9, HF - 0.3], M["metal"])
        g.b([7.92, BY + 0.9, HF - 0.85], [8.08, BY + 1.8, HF - 0.55], M["metal"])
        g.mirror([7.55, BY + 0.9, HF - 0.95], [7.68, BY + 1.75, HF - 0.45], M["metal"])
    # ---- handguard
    hg, hm = S["hg"], M["hg"]
    g.sec = "pump" if hg == "pump" else "barrel"
    if hg == "wood":
        g.b([X - hw + 0.08, 8.25, HF], [X + hw - 0.08, BY + 0.15, RF], hm)
        g.b([X - hw + 0.25, BY + 0.45, HF + 1.6], [X + hw - 0.25, BY + 1.1, RF], hm)
        g.b([X - hw + 0.1, 8.4, HF - 0.3], [X + hw - 0.1, BY + 0.3, HF], M["metal"])
    elif hg == "full":
        g.b([X - hw - 0.05, 7.9, HF], [X + hw + 0.05, 9.4, RB], hm)
        g.b([X - hw + 0.15, 9.4, HF + 0.4], [X + hw - 0.15, 10.4, RF], hm)
        g.b([X - hw, 8.2, HF - 0.35], [X + hw, 9.9, HF], M["metal"])
    elif hg == "rail":
        g.b([X - hw, 8.35, HF], [X + hw, 10.85, RF], hm)
        g.mirror([X + hw, 9.2, HF + 0.3], [X + hw + 0.18, 9.9, RF - 0.3], "blk")
        g.b([7.55, 8.17, HF + 0.3], [8.45, 8.35, RF - 0.3], "blk")
        rail(g, HF + 0.2, RF, 10.85)
    elif hg == "mlok":
        g.b([X - hw + 0.1, 8.5, HF], [X + hw - 0.1, 10.9, RF], hm)
        for i in range(int(S["hgl"] / 1.6)):
            z = HF + 0.5 + i * 1.6
            g.mirror([X + hw - 0.1, 9.4, z], [X + hw - 0.06, 9.95, z + 0.9], "blk")
        rail(g, HF + 0.2, RF, 10.9)
    elif hg == "slim":
        g.b([X - 0.68, 8.75, HF], [X + 0.68, 10.65, RF], hm)
        g.b([X - 0.75, 8.65, HF - 0.3], [X + 0.75, 10.75, HF], M["dark"])
    elif hg == "heavy":
        g.b([X - hw - 0.2, 8.0, HF], [X + hw + 0.2, 11.0, RF], hm)
        for i in range(int(S["hgl"] / 1.5)):
            z = HF + 0.5 + i * 1.5
            g.mirror([X + hw + 0.2, 9.6, z], [X + hw + 0.24, 10.4, z + 0.8], "blk")
    elif hg == "shroud":
        g.b([X - 0.8, BY - 0.8, HF], [X + 0.8, BY + 0.8, RF], M["metal"])
        for i in range(int(S["hgl"] / 1.2)):
            z = HF + 0.4 + i * 1.2
            g.mirror([X + 0.8, BY - 0.3, z], [X + 0.84, BY + 0.3, z + 0.6], "blk")
            g.b([X - 0.3, BY + 0.8, z], [X + 0.3, BY + 0.84, z + 0.6], "blk")
    elif hg == "tri":
        g.b([X - hw + 0.2, 8.6, HF], [X + hw - 0.2, 10.6, RF], hm)
        g.b([X - hw + 0.05, 9.0, HF + 0.5], [X + hw - 0.05, 10.25, RF - 0.5], hm)
        g.b([X - hw - 0.05, 8.5, RF - 0.5], [X + hw + 0.05, 10.8, RF], M["dark"])
        g.b([X - hw + 0.15, 8.7, HF - 0.3], [X + hw - 0.15, 10.4, HF], M["metal"])
    elif hg == "pump":
        g.b([X - 0.9, 8.05, HF + 0.4], [X + 0.9, 9.35, HF + 4.0], hm)
        for i in range(4):
            z = HF + 0.8 + i * 0.8
            g.mirror([X + 0.9, 8.2, z], [X + 0.94, 9.2, z + 0.3], "blk")
    # ---- magazine
    mg, mm = S["mag"], M["mag"]
    g.sec = "tube" if mg == "tube" else "mag"
    g.att = "mag"
    if TAG:
        ANCHOR.clear()
        ANCHOR.update(kind="long", lay=lay, hw=hw, rh=rh, RB=RB, RF=RF, GZ=GZ, HF=HF, front=front, MZ=MZ, MT=MT, md=md,
                      ml=ml, mg=mg, hg=hg, bar=bar, opt=S["opt"], sl=S["sl"], muz=S.get("muz", "none"),
                      und=S.get("und", "none"), stock=S["stock"], M=dict(M))
    if mg in ("stick", "pmag"):
        g.b([7.42, MT - ml, MZ], [8.58, MT, MZ + md], mm)
        g.b([7.32, MT - ml - 0.3, MZ - 0.1], [8.68, MT - ml, MZ + md + 0.1], M["dark"])
        if mg == "pmag":
            for y in (MT - ml + 0.5, MT - ml + 1.1):
                g.mirror([8.58, y, MZ + 0.3], [8.62, y + 0.3, MZ + md - 0.3], "blk")
    elif mg == "curve":
        segs = S.get("curve", [(0.36, 6), (0.34, 18), (0.30, 30)])
        py, pz = MT, MZ + md / 2
        for k, (fr, ang) in enumerate(segs):
            ln = ml * fr
            g.b([7.42, py - ln - 0.15, pz - md / 2], [8.58, py, pz + md / 2], mm, rot=("x", ang, (X, py, pz)))
            if k == len(segs) - 1:
                g.b([7.34, py - ln - 0.4, pz - md / 2 - 0.08], [8.66, py - ln - 0.1, pz + md / 2 + 0.08], M["dark"],
                    rot=("x", ang, (X, py, pz)))
            a = math.radians(ang)
            py, pz = py - ln * math.cos(a), pz - ln * math.sin(a)
    elif mg == "drum":
        cy, cz = MT - 2.2, MZ + md / 2
        g.b([7.42, cy + 1.2, MZ + 0.2], [8.58, MT, MZ + md - 0.2], mm)
        g.octo((cy, cz), 1.9, 6.7, 9.3, mm, ax="x")
        g.b([9.3, cy - 0.5, cz - 0.5], [9.45, cy + 0.5, cz + 0.5], M["metal"])
        g.b([6.55, cy - 0.5, cz - 0.5], [6.7, cy + 0.5, cz + 0.5], M["metal"])
    elif mg in ("box", "belt"):
        g.b([6.5, 4.6, MZ - 0.8], [9.4, MT, MZ + md + 1.0], mm)
        g.b([6.45, 6.9, MZ - 0.85], [9.45, 7.15, MZ + md + 1.05], M["dark"])
        if mg == "belt":
            for k in range(5):
                g.b([9.4 + 0.12 * (k % 2), 7.1 + k * 0.38, MZ + 0.3], [9.7 + 0.12 * (k % 2), 7.45 + k * 0.38, MZ + md - 0.3], "gold")
    elif mg == "top":
        g.b([7.25, rh, RF + 0.4], [8.75, rh + 0.85, RB - 1.0], mm)
        g.b([7.3, rh + 0.1, RF + 0.6], [8.7, rh + 0.75, RB - 1.2], "blk")  # (darker core shows at the edges)
        g.b([7.2, rh + 0.85, RF + 0.3], [8.8, rh + 1.0, RB - 0.9], mm)
    elif mg == "side":
        g.b([X - hw - 3.6, BY - 0.55, MZ], [X - hw, BY + 0.55, MZ + md], mm)
        g.b([X - hw - 3.9, BY - 0.65, MZ - 0.1], [X - hw - 3.6, BY + 0.65, MZ + md + 0.1], M["dark"])
    elif mg == "pan":
        pz = (RF + RB) / 2
        g.octo((X, pz), 2.0, rh + 0.35, rh + 0.95, mm, ax="y")
        g.b([7.6, rh, pz - 0.4], [8.4, rh + 0.35, pz + 0.4], M["metal"])
        g.b([7.75, rh + 0.95, pz - 0.25], [8.25, rh + 1.15, pz + 0.25], M["metal"])
    elif mg == "tube":
        g.b([7.6, 8.35, front + 1.2], [8.4, 9.15, RF], M["metal"])
        g.b([7.5, 8.25, front + 0.9], [8.5, 9.25, front + 1.2], M["dark"])
    elif mg == "cell":
        g.b([7.3, MT - ml, MZ], [8.7, MT, MZ + md], mm)
        g.mirror([8.7, MT - ml + 0.4, MZ + 0.4], [8.74, MT - 0.4, MZ + md - 0.4], M["glow"], glow=True)
        g.b([7.25, MT - ml - 0.3, MZ - 0.05], [8.75, MT - ml, MZ + md + 0.05], M["dark"])
    elif mg == "helix":
        g.octo((X, 7.4), 0.95, HF + 0.2, RF + 2.4, mm)
        g.b([X - 0.95, 6.9, HF + 0.6], [X + 0.95, 7.0, RF + 2.0], "blk")
    # ---- stock
    g.sec = "body"
    g.att = "stock"
    st, sm, sl = S["stock"], M["stock"], S["sl"]
    SZ = RB + 0.3
    if lay in ("bull", "p90"):
        pass
    elif st == "solid":
        with g.R("x", 7, (X, 10.6, SZ)):
            g.b([7.35, 8.4, SZ - 0.1], [8.65, 10.6, SZ + 1.4], sm)
            g.b([7.25, 7.4, SZ + 1.3], [8.75, 10.6, SZ + sl], sm)
            g.b([7.15, 7.2, SZ + sl], [8.85, 10.8, SZ + sl + 0.55], "blk")
    elif st == "wood":
        with g.R("x", 9, (X, 10.4, SZ)):
            g.b([7.38, 8.5, SZ - 0.1], [8.62, 10.3, SZ + 1.8], sm)
            g.b([7.22, 7.0, SZ + 1.6], [8.78, 10.5, SZ + sl], sm)
            g.b([7.15, 6.9, SZ + sl], [8.85, 10.6, SZ + sl + 0.4], M["dark"])
    elif st == "skel":
        with g.R("x", 5, (X, 10.5, SZ)):
            g.b([7.6, 9.9, SZ], [8.4, 10.5, SZ + sl], sm)
            g.b([7.6, 7.5, SZ + 1.0], [8.4, 8.1, SZ + sl], sm)
            g.b([7.6, 8.1, SZ], [8.4, 9.9, SZ + 0.7], sm)
            g.b([7.2, 7.2, SZ + sl], [8.8, 10.7, SZ + sl + 0.7], M["dark"])
    elif st == "wire":
        with g.R("x", 3, (X, 10.2, SZ)):
            g.mirror([7.25, 9.85, SZ], [7.5, 10.15, SZ + sl], M["metal"])
            g.b([7.25, 8.0, SZ + sl - 0.3], [8.75, 10.4, SZ + sl], M["metal"])
    elif st == "tube":
        g.b([7.5, 9.35, SZ], [8.5, 10.35, SZ + sl], "blk")
        g.b([7.3, 7.7, SZ + sl - 3.5], [8.7, 10.75, SZ + sl], sm)
        g.b([7.45, 10.75, SZ + sl - 3.0], [8.55, 11.1, SZ + sl - 0.4], sm)
        g.b([7.25, 7.5, SZ + sl], [8.75, 10.9, SZ + sl + 0.4], "blk")
        g.b([7.85, 7.3, SZ + sl - 3.0], [8.15, 7.7, SZ + sl - 2.0], M["dark"])
    elif st == "thumb":
        g.b([7.25, 6.6, SZ + 1.4], [8.75, 8.0, SZ + sl], sm)
        g.b([7.25, 9.3, SZ], [8.75, 10.8, SZ + sl], sm)
        with g.R("x", -10, (X, 9.3, SZ + 0.6)):
            g.b([7.3, 5.2, SZ], [8.7, 9.3, SZ + 1.3], sm)
        g.b([7.4, 10.8, SZ + 2.0], [8.6, 11.4, SZ + sl - 0.8], M["dark"])
        g.b([7.15, 6.4, SZ + sl], [8.85, 11.2, SZ + sl + 0.6], "blk")
        g.b([7.8, 5.6, SZ + sl - 1.6], [8.2, 6.6, SZ + sl - 1.2], M["metal"])                      # monopod
    elif st == "pad":
        g.b([7.35, 8.2, SZ], [8.65, 10.4, SZ + 2.2], sm)
        g.b([7.25, 7.8, SZ + 2.2], [8.75, 10.6, SZ + 2.7], "blk")
    elif st == "fold":
        g.b([X + hw, 8.7, RB - 5.0], [X + hw + 0.35, 9.9, SZ + 0.2], sm)
        g.b([X + hw, 8.5, RB - 5.4], [X + hw + 0.45, 10.1, RB - 5.0], "blk")
    elif st == "heavy":
        with g.R("x", 4, (X, 10.6, SZ)):
            g.b([7.2, 7.4, SZ], [8.8, 10.6, SZ + sl], sm)
            g.b([7.1, 7.2, SZ + sl], [8.9, 10.8, SZ + sl + 0.5], "blk")
            g.b([7.6, 6.3, SZ + 1.0], [8.4, 7.4, SZ + 1.6], M["dark"])
    # ---- optic
    g.att = None
    opt = S["opt"]
    _OPT.add(opt)
    OT = rh + 0.45
    OZ = (RF + RB) / 2 + 0.3 if lay not in ("bull", "p90") else GZ + 1.0
    if TAG:
        ANCHOR.update(OT=OT, OZ=OZ, SZ=RB + 0.3, rail=opt in ("dot", "holo", "acog", "scope", "long", "big", "thermal"))
    if opt in ("dot", "holo", "acog", "scope", "long", "big", "thermal"):
        rail(g, (RF if lay not in ("bull", "p90") else RF + 1) + 0.3, RB - 0.4 if lay not in ("bull", "p90") else GZ + 4, rh)
    g.att = "optic"
    if opt == "fwd":
        OZ = HF + 2.6
        OT = 10.9
        g.b([7.6, BY + 0.6, OZ - 1.6], [8.4, OT, OZ - 1.0], M["dark"])
        g.b([7.6, BY + 0.6, OZ + 1.0], [8.4, OT, OZ + 1.6], M["dark"])
        scope(g, M, OT - 0.45, OZ, 5.5, 1.0)
    elif opt == "iron" and lay not in ("bull", "p90"):
        g.b([7.6, rh, RB - 1.6], [8.4, rh + 0.9, RB - 0.8], M["dark"])
        g.mirror([7.6, rh + 0.9, RB - 1.5], [7.75, rh + 1.3, RB - 0.9], M["dark"])
    elif opt == "dot":
        g.b([7.55, OT, OZ - 1.0], [8.45, OT + 0.35, OZ + 1.0], "blk")
        g.b([7.45, OT + 0.35, OZ - 0.9], [8.55, OT + 1.35, OZ + 0.9], "blk")
        g.b([7.6, OT + 0.5, OZ - 0.95], [8.4, OT + 1.2, OZ - 0.9], M["glow"], glow=True)
        g.b([8.55, OT + 0.6, OZ - 0.2], [8.75, OT + 1.0, OZ + 0.2], M["dark"])
    elif opt == "holo":
        g.b([7.4, OT, OZ - 1.3], [8.6, OT + 0.5, OZ + 1.3], "blk")
        g.mirror([7.4, OT + 0.5, OZ - 1.3], [7.6, OT + 1.6, OZ + 0.2], "blk")
        g.b([7.4, OT + 1.45, OZ - 1.3], [8.6, OT + 1.65, OZ + 0.2], "blk")
        g.b([7.6, OT + 0.6, OZ - 0.6], [8.4, OT + 1.4, OZ - 0.55], M["glow"], glow=True)
    elif opt == "acog":
        g.b([7.6, OT, OZ - 0.8], [8.4, OT + 0.3, OZ + 0.8], "blk")
        g.b([7.4, OT + 0.3, OZ - 1.4], [8.6, OT + 1.4, OZ + 1.4], M.get("optm", "gun"))
        g.b([7.25, OT + 0.15, OZ - 2.1], [8.75, OT + 1.55, OZ - 1.4], M.get("optm", "gun"))
        g.b([7.9, OT + 1.4, OZ - 0.8], [8.1, OT + 1.6, OZ + 1.0], "lime", glow=True)
        g.b([7.4, OT + 0.3, OZ - 2.15], [8.6, OT + 1.4, OZ - 2.1], M["lens"], glow=True)
    elif opt in ("scope", "long", "big"):
        ln = {"scope": 6.5, "long": 8.5, "big": 8.0}[opt]
        scope(g, M, OT, OZ, ln, 1.5 if opt == "big" else 1.0)
    elif opt == "handle":
        hb = RB if lay not in ("bull", "p90") else GZ + 4.5
        g.b([7.7, rh, RF + 0.5], [8.3, rh + 1.6, RF + 1.2], M["body"])
        g.b([7.7, rh, hb - 1.8], [8.3, rh + 1.6, hb - 1.1], M["body"])
        g.b([7.6, rh + 1.3, RF + 0.5], [8.4, rh + 1.75, hb - 1.1], M["body"])
        g.b([7.7, rh + 1.75, hb - 1.9], [8.3, rh + 2.2, hb - 1.3], M["dark"])
    elif opt == "hscope":
        z0, z1 = (RF + 0.5, RB - 0.8) if lay not in ("bull", "p90") else (RF + 1.0, GZ + 3.5)
        g.b([7.45, rh, z0], [8.55, rh + 1.3, z1], M["body"])
        g.b([7.55, rh + 1.3, z0 + 0.4], [8.45, rh + 2.2, z1 - 0.6], "blk")
        g.b([7.4, rh + 1.2, z0], [8.6, rh + 2.35, z0 + 0.7], "blk")
        g.b([7.55, rh + 1.35, z0 - 0.05], [8.45, rh + 2.2, z0], M["lens"], glow=True)
    elif opt == "thermal":
        g.b([7.3, OT, OZ - 1.6], [8.7, OT + 1.8, OZ + 1.4], "gray")
        g.b([7.45, OT + 0.2, OZ + 1.4], [8.55, OT + 1.6, OZ + 1.45], "lime", glow=True)
        g.octo((X, OT + 0.9), 0.6, OZ - 2.2, OZ - 1.6, "blk")
        g.b([7.6, OT + 0.6, OZ - 2.25], [8.4, OT + 1.2, OZ - 2.2], "red", glow=True)
    # ---- muzzle
    g.sec = "barrel"
    g.att = "muzzle"
    F = front
    mz = S.get("muz", "none")
    if mz == "brake":
        g.b([7.4, BY - 0.6, F - 1.6], [8.6, BY + 0.6, F], M["dark"])
        for z in (F - 1.3, F - 0.7):
            g.mirror([8.6, BY - 0.35, z], [8.64, BY + 0.35, z + 0.4], "blk")
    elif mz == "bigbrake":
        g.b([7.2, BY - 0.8, F - 2.4], [8.8, BY + 0.8, F], M["dark"])
        for z in (F - 2.1, F - 1.4, F - 0.7):
            g.mirror([8.8, BY - 0.5, z], [8.84, BY + 0.5, z + 0.45], "blk")
    elif mz == "flash":
        g.b([7.55, BY - 0.45, F - 1.4], [8.45, BY + 0.45, F], "blk")
        g.b([7.9, BY + 0.45, F - 1.2], [8.1, BY + 0.49, F - 0.2], M["dark"])
    elif mz == "comp":
        g.b([7.45, BY - 0.5, F - 1.0], [8.55, BY + 0.5, F], M["metal"])
        g.b([7.75, BY + 0.5, F - 0.8], [8.25, BY + 0.54, F - 0.2], "blk")
    elif mz == "supp":
        g.octo((X, BY), 0.72, F - S.get("supl", 4.0), F, M.get("supm", "blk"))
        g.b([7.6, BY - 0.4, F - S.get("supl", 4.0) - 0.05], [8.4, BY + 0.4, F - S.get("supl", 4.0)], "gray")
    elif mz == "choke":
        g.b([7.45, BY - 0.55, F - 0.7], [8.55, BY + 0.55, F], M["metal"])
    elif mz == "bell":
        g.octo((X, BY), 0.85, F - 0.9, F, M["metal"])
    elif mz == "glow":
        g.octo((X, BY), 0.6, F - 0.6, F, M["glow"], glow=True)
    elif mz == "slant":
        g.b([7.5, BY - 0.45, F - 1.2], [8.5, BY + 0.45, F], M["metal"])
        g.b([7.5, BY + 0.45, F - 1.2], [8.5, BY + 0.6, F - 0.5], M["metal"])
    # ---- underbarrel
    g.att = "grip"
    u = S.get("und", "none")
    uy = 8.3 if hg not in ("slim",) else 8.7
    if TAG:
        ANCHOR.update(uy=uy)
    if u == "vgrip":
        g.b([7.5, uy - 2.4, HF + 1.3], [8.5, uy, HF + 2.3], "blk")
        g.b([7.45, uy - 2.6, HF + 1.25], [8.55, uy - 2.35, HF + 2.35], M["dark"])
    elif u == "wgrip":
        g.b([7.45, uy - 2.5, HF + 1.1], [8.55, uy, HF + 2.4], M["stock"])
    elif u == "agrip":
        g.b([7.5, uy - 1.1, HF + 0.8], [8.5, uy, HF + 3.2], "blk", rot=("x", -22, (X, uy, HF + 3.2)))
    elif u == "bipod":
        g.mirror([7.15, uy - 0.35, HF - 3.0], [7.45, uy, HF + 0.3], M["dark"])
        g.b([7.4, uy - 0.4, HF], [8.6, uy + 0.05, HF + 0.7], M["metal"])
    elif u == "gl":
        g.b([7.25, uy - 1.45, HF + 0.3], [8.75, uy, RF - 0.6], "gun")
        g.b([7.15, uy - 1.55, HF], [8.85, uy + 0.05, HF + 0.4], "blk")
        g.b([7.9, uy - 2.1, RF - 1.6], [8.1, uy - 1.45, RF - 1.3], M["metal"])
    elif u == "laser":
        g.b([7.5, uy - 0.75, HF + 0.4], [8.5, uy, HF + 2.2], "blk")
        g.b([7.6, uy - 0.6, HF + 0.35], [7.95, uy - 0.25, HF + 0.4], "red", glow=True)
        g.b([8.05, uy - 0.6, HF + 0.35], [8.4, uy - 0.25, HF + 0.4], "lime", glow=True)
    elif u == "light":
        g.b([X + hw, 9.2, HF + 0.3], [X + hw + 0.8, 10.0, HF + 2.2], "blk")
        g.b([X + hw + 0.05, 9.3, HF + 0.25], [X + hw + 0.75, 9.9, HF + 0.3], "white", glow=True)
    # ---- extras
    g.sec = "body"
    g.att = None
    if "bolt" in ex:
        with g.S("bolt"):
            g.b([X + hw, 9.9, RB - 2.9], [X + hw + 1.0, 10.2, RB - 2.6], M["metal"])
            g.b([X + hw + 0.9, 9.55, RB - 3.1], [X + hw + 1.45, 10.1, RB - 2.45], M["metal"])
    if "lever" in ex:
        with g.S("lever"):
            g.b([7.85, 6.1, GZ - 2.2], [8.15, 6.4, GZ + 1.8], M["metal"])
            g.b([7.85, 6.1, GZ + 1.5], [8.15, 7.5, GZ + 1.8], M["metal"])
            g.b([7.85, 6.4, GZ - 2.2], [8.15, 8.0, GZ - 1.9], M["metal"])
    if "shells" in ex:
        g.b([X - hw - 0.35, 8.6, RF + 0.6], [X - hw, 9.9, RF + 4.2], "blk")
        for i in range(4):
            g.b([X - hw - 0.55, 8.8, RF + 0.85 + i * 0.85], [X - hw - 0.35, 9.7, RF + 1.35 + i * 0.85], M.get("shell", "red"))
    if "fins" in ex:
        for i in range(int(S["hgl"] / 0.8) - 1):
            z = HF + 0.4 + i * 0.8
            g.b([X - hw - 0.2, 10.3, z], [X + hw + 0.2, 11.3, z + 0.35], M["metal"])
    if "glowline" in ex:
        g.mirror([X + hw, 9.45, RF + 0.4], [X + hw + 0.04, 9.7, RB - 0.4], M["glow"], glow=True)
    if "hgglow" in ex:
        g.mirror([X + hw + 0.2, 9.0, HF + 0.4], [X + hw + 0.24, 9.3, RF - 0.4], M["glow"], glow=True)
    if "carry" in ex:
        with g.S("barrel"):
            g.b([7.85, BY + 0.6, RF - 2.6], [8.15, BY + 2.2, RF - 2.3], M["dark"])
            g.b([7.85, BY + 0.6, RF - 1.0], [8.15, BY + 2.2, RF - 0.7], M["dark"])
            g.b([7.75, BY + 2.0, RF - 2.8], [8.25, BY + 2.4, RF - 0.5], "blk")
    if "motor" in ex:
        g.b([7.0, 8.2, RF - 1.2], [9.0, 11.4, RF + 0.2], "gun")
        g.b([9.0, 8.8, RF - 0.9], [9.6, 10.6, RF - 0.1], M["acc"])
    if "battery" in ex:
        g.b([X - hw - 0.8, 8.4, RB - 3.2], [X - hw, 10.4, RB - 0.4], "gray")
        g.b([X - hw - 0.84, 9.2, RB - 2.8], [X - hw - 0.8, 9.6, RB - 0.8], M["glow"], glow=True)
    if "tank" in ex:
        g.octo((X, 6.9), 1.0, HF + 0.6, RF + 1.0, M["acc"])
    if "stripes" in ex:
        for i in range(int((RB - RF) / 1.4)):
            z = RF + 0.4 + i * 1.4
            g.mirror([X + hw, 9.4, z], [X + hw + 0.04, rh - 0.05, z + 0.6], M["acc"])
    if "cheek" in ex and lay not in ("bull", "p90"):
        g.b([7.4, 10.4, SZ + 1.6], [8.6, 11.1, SZ + sl - 1.0], M["dark"])
    if "coil3" in ex:
        for k in range(3):
            z = HF + 0.6 + k * (S["hgl"] - 1.2) / 2.5
            g.octo((X, BY), 1.15, z, z + 0.55, "copper")
            g.octo((X, BY), 1.2, z + 0.15, z + 0.4, M["glow"], glow=True)
    if "accring" in ex:
        g.b([X - hw - 0.05, 8.3, RF + 0.3], [X + hw + 0.05, rh + 0.05, RF + 0.8], M["acc"])
    if "bayonet" in ex:
        g.b([7.9, BY - 1.3, F - 3.2], [8.1, BY - 0.6, F + 0.8], "steel")
        g.b([7.8, BY - 1.0, F + 0.8], [8.2, BY - 0.45, F + 1.2], M["dark"])
    if "crank" in ex:
        g.b([X + hw, 9.4, RB - 4.0], [X + hw + 1.2, 9.8, RB - 3.6], M["metal"])
        g.b([X + hw + 1.0, 8.4, RB - 4.0], [X + hw + 1.3, 9.8, RB - 3.7], "wood")
    if "drumside" in ex:
        with g.S("mag"):
            g.octo((BY + 0.2, (RF + RB) / 2), 2.0, X - hw - 1.6, X - hw, M["mag"], ax="x")
    return g.E


def rail(g, z0, z1, y, m="blk"):
    g.b([7.55, y, z0], [8.45, y + 0.2, z1], m)
    n = min(9, int((z1 - z0) / 0.9))
    for i in range(n):
        z = z0 + 0.25 + i * 0.9
        g.b([7.45, y + 0.2, z], [8.55, y + 0.45, z + 0.45], m)


def scope(g, M, OT, OZ, ln, big):
    _OPT.add("scope")
    g.b([7.55, OT, OZ - 2.0], [8.45, OT + 1.2, OZ - 1.4], "blk")
    g.b([7.55, OT, OZ + 1.4], [8.45, OT + 1.2, OZ + 2.0], "blk")
    g.b([7.55, OT + 0.9, OZ - ln / 2], [8.45, OT + 1.8, OZ + ln / 2], M.get("scopem", "blk"))
    bw = 0.7 * big
    g.b([X - bw, OT + 1.35 - bw, OZ - ln / 2 - 1.6], [X + bw, OT + 1.35 + bw, OZ - ln / 2], M.get("scopem", "blk"))
    g.b([7.4, OT + 0.75, OZ + ln / 2], [8.6, OT + 1.95, OZ + ln / 2 + 1.1], "blk")
    g.b([7.75, OT + 1.8, OZ - 0.4], [8.25, OT + 2.3, OZ + 0.4], M["dark"] if M["dark"] != "blk" else "gun")
    g.b([8.45, OT + 1.1, OZ - 0.4], [8.9, OT + 1.6, OZ + 0.4], M["dark"] if M["dark"] != "blk" else "gun")
    g.b([X - bw + 0.1, OT + 1.45 - bw, OZ - ln / 2 - 1.65], [X + bw - 0.1, OT + 1.25 + bw, OZ - ln / 2 - 1.6], M["lens"], glow=True)
    if M.get("scopeacc"):
        g.b([7.5, OT + 0.85, OZ - ln / 2 + 0.2], [8.5, OT + 1.85, OZ - ln / 2 + 0.5], M["scopeacc"])


# ------------------------------------------------------------------ pistols
def pistol(w, S):
    M = dict(BASE)
    M.update(dict(slide="gun", frame="blk", panel="gun"))
    M.update(SCH.get(S.get("sch", "blk"), {}))
    M.update(S.get("m", {}))
    if "slide" not in S.get("m", {}) and S.get("sch") not in (None, "blk"):
        M["slide"] = M["body"]
    g = G()
    ex = set(S.get("ex", ()))
    kind = S.get("kind", "auto")
    if kind == "revolver":
        return revolver(g, M, S)
    if kind == "flare":
        return flare(g, M, S)
    BZ = 10.5
    sl = S.get("sl", 7.5)
    sh = S.get("sh", 1.6)
    FZ = BZ - sl
    top = 9.0 + sh
    sw = S.get("sw", 1.3) / 2
    g.sec = "slide"
    g.b([X - sw, 9.0, FZ], [X + sw, top, BZ], M["slide"])
    for i in range(4):
        z = BZ - 0.45 - i * 0.45
        g.mirror([X + sw, 9.3, z - 0.2], [X + sw + 0.04, top - 0.2, z], "blk")
    g.b([7.7, top, FZ + sl * 0.45], [8.3, top + 0.04, FZ + sl * 0.45 + 1.6], "blk")
    if "twin" in ex:                                    # second slide on top (2026-12-25: lower, was a tall slab)
        g.b([X - sw + 0.12, top, FZ + 0.5], [X + sw - 0.12, top + 0.8, BZ - 0.3], M["acc"])
        g.b([7.7, top + 0.2, FZ + 0.2], [8.3, top + 0.65, FZ + 0.5], M["metal"])
        top += 0.8
    g.sec = "body"
    g.b([7.65, 9.35, FZ - 0.3], [8.35, 10.05, FZ], M["metal"])
    if S.get("bl", 0):
        g.b([7.6, 9.3, FZ - S["bl"]], [8.4, 10.1, FZ], M["metal"])
        g.b([7.75, 10.1, FZ - S["bl"]], [8.25, 10.35, FZ], M["dark"])
        FZ -= S["bl"]
    g.b([7.4, 8.2, FZ + 0.6 + S.get("bl", 0)], [8.6, 9.0, BZ - 0.3], M["frame"])
    g.b([7.5, 8.0, BZ - 0.4], [8.5, 8.6, BZ + 0.4], M["frame"])
    ga = S.get("rake", -15)
    with g.R("x", ga, (X, 8.2, BZ - 1.4)):
        g.b([7.38, 4.3, BZ - 2.5], [8.62, 8.2, BZ - 0.3], M["grip"])
        # 2026-12-25 (user: "일부 권총 모델이 이상해"): a dark panel inside a light grip read as a hollow outline ->
        # light grips keep their colour with three dark serration lines
        if M["grip"] not in ("blk", "gun", "dark", "dsteel") and M["panel"] in ("blk", "gun", "dark", "dsteel"):
            for yy in (5.4, 6.3, 7.2):
                g.mirror([8.62, yy, BZ - 2.2], [8.67, yy + 0.25, BZ - 0.6], "blk")
        else:
            g.mirror([8.62, 4.8, BZ - 2.2], [8.67, 7.6, BZ - 0.6], M["panel"])
        g.att = "mag"
        with g.S("pmag"):
            g.b([7.33, 4.0, BZ - 2.6], [8.67, 4.35, BZ - 0.2], M["dark"])
        with g.S("mag"):
            if S.get("ext"):
                g.b([7.45, 4.0 - S["ext"], BZ - 2.3], [8.55, 4.1, BZ - 0.6], M["mag"])
                g.b([7.38, 3.75 - S["ext"], BZ - 2.4], [8.62, 4.05 - S["ext"], BZ - 0.5], M["dark"])
        g.att = None
    if TAG:
        ANCHOR.clear()
        ANCHOR.update(kind="pistol", BZ=BZ, FZ=FZ, top=top, sw=sw, rake=ga, M=dict(M), ext=S.get("ext", 0))
    tz = BZ - 6.0 + 0.6
    g.b([7.8, 7.25, tz], [8.2, 7.5, BZ - 2.4], M["frame"])
    g.b([7.8, 7.5, tz], [8.2, 8.2, tz + 0.3], M["frame"])
    g.b([7.93, 7.5, BZ - 3.5], [8.07, 8.2, BZ - 3.2], M["metal"])
    with g.S("slide"):
        g.b([7.9, top, FZ + 0.3 + S.get("bl", 0) * 0], [8.1, top + 0.35, FZ + 0.7], M["dark"])
        g.b([7.6, top, BZ - 1.0], [8.4, top + 0.4, BZ - 0.6], M["dark"])
        if "dots" in ex:
            g.b([7.95, top + 0.2, FZ + 0.25], [8.05, top + 0.3, FZ + 0.3], "lime", glow=True)
    if "hammer" in ex:
        g.b([7.85, 9.3, BZ], [8.15, 10.2, BZ + 0.45], M["metal"])
    g.att = "muzzle"
    if TAG:
        ANCHOR.update(MFZ=FZ)
    if "comp" in ex:
        g.b([X - sw, 9.0, FZ - 1.4], [X + sw, top - 0.05, FZ], M.get("compm", M["slide"]))
        g.b([7.75, top - 0.05, FZ - 1.1], [8.25, top - 0.01, FZ - 0.3], "blk")
        FZ -= 1.4
    if "supp" in ex:
        g.octo((X, 9.7), 0.62, FZ - 4.5, FZ, "blk")
    g.att = None
    if "laser" in ex:
        g.b([7.5, 7.6, FZ + 0.6], [8.5, 8.2, FZ + 2.4], "blk")
        g.b([7.6, 7.7, FZ + 0.55], [7.95, 8.05, FZ + 0.6], "red", glow=True)
    if "light" in ex:
        g.b([7.45, 7.5, FZ + 0.5], [8.55, 8.2, FZ + 2.6], "gray")
        g.b([7.55, 7.6, FZ + 0.45], [8.45, 8.1, FZ + 0.5], "white", glow=True)
    g.sec = "slide"
    g.att = "optic"
    if "dot" in ex:
        _OPT.add("pdot")
        g.b([7.5, top, BZ - 3.3], [8.5, top + 1.1, BZ - 1.6], "blk")
        g.b([7.6, top + 0.2, BZ - 3.35], [8.4, top + 0.95, BZ - 3.3], M["glow"], glow=True)
    if "scope" in ex:
        _OPT.add("pscope")
        g.b([7.6, top, FZ + 2.0], [8.4, top + 0.6, FZ + 2.6], "blk")
        g.b([7.6, top, BZ - 2.6], [8.4, top + 0.6, BZ - 2.0], "blk")
        g.octo((X, top + 1.0), 0.45, FZ + 1.0, BZ - 1.0, "blk")
        g.b([7.65, top + 0.65, FZ + 0.95], [8.35, top + 1.35, FZ + 1.0], M["lens"], glow=True)
    g.att = None
    g.sec = "body"
    if "stock" in ex:                                   # 2026-12-25: folded forward along the frame (was a rod sticking back)
        g.mirror([7.18, 8.25, FZ + 0.2], [7.38, 8.55, BZ + 0.5], M["metal"])
        g.b([7.18, 6.9, FZ - 0.25], [8.82, 8.55, FZ + 0.2], M["metal"])
    if "fgrip" in ex:
        g.b([7.55, 5.6, FZ + 1.0 + S.get("bl", 0)], [8.45, 8.2, FZ + 1.9 + S.get("bl", 0)], "blk")
    g.sec = "slide"
    if "stripe" in ex:
        g.mirror([X + sw, 9.9, FZ + 0.6], [X + sw + 0.04, 10.2, BZ - 2.4], M["acc"])
    if "glowline" in ex:
        g.mirror([X + sw, 9.15, FZ + 0.4], [X + sw + 0.04, 9.4, BZ - 2.6], M["glow"], glow=True)
    g.sec = "body"
    if "prongs" in ex:
        g.mirror([7.45, 9.0, FZ - 1.2], [7.7, 9.35, FZ], M["metal"])
        g.mirror([7.45, 10.0, FZ - 1.2], [7.7, 10.35, FZ], M["metal"])
        g.b([7.5, 9.35, FZ - 0.4], [8.5, 10.0, FZ - 0.3], M["glow"], glow=True)
    g.sec = "slide"
    if "cell" in ex:
        g.b([7.2, 10.6, BZ - 4.5], [8.8, 11.6, BZ - 1.5], M["acc"])
        g.mirror([8.8, 10.8, BZ - 4.2], [8.84, 11.4, BZ - 1.8], M["glow"], glow=True)
    if "ported" in ex:
        for z in (FZ + 0.4, FZ + 1.1, FZ + 1.8):
            g.b([7.75, top - 0.05, z], [8.25, top + 0.01, z + 0.4], "blk")
    return g.E


def revolver(g, M, S):
    bl = S.get("bl", 5)
    if TAG:
        ANCHOR.clear()
        ANCHOR.update(kind="revolver", MFZ=5.5 - bl - (1.0 if S.get("ported") else 0), M=dict(M))
    g.b([7.4, 8.4, 5.0], [8.6, 10.3, 9.8], M["frame"])
    g.b([7.5, 10.3, 5.0], [8.5, 10.6, 9.6], M["frame"])
    with g.S("cyl"):
        g.octo((X, 9.4), 1.05, 5.5, 8.3, M["metal"])
        for z in (5.8, 6.9):
            g.mirror([9.04, 9.1, z], [9.08, 9.7, z + 0.6], "blk")
    g.b([7.6, 9.6, 5.5 - bl], [8.4, 10.4, 5.5], M["metal"])
    g.b([7.75, 10.4, 5.5 - bl], [8.25, 10.8, 5.5], M["dark"])
    g.b([7.75, 8.9, 5.5 - bl * 0.75], [8.25, 9.5, 5.5], M["metal"])
    g.b([7.9, 10.8, 5.5 - bl + 0.2], [8.1, 11.3, 5.5 - bl + 0.7], M["dark"])
    if S.get("ported"):
        g.att = "muzzle"
        g.b([7.4, 9.5, 5.5 - bl - 1.0], [8.6, 10.6, 5.5 - bl], M["dark"])
        g.att = None
    with g.S("hammer"):                         # 2026-12-17: cocked again after each shot (reload_anim.pose_revcyc)
        g.b([7.8, 10.2, 9.5], [8.2, 11.0, 10.2], M["metal"], rot=("x", -20, (X, 10.2, 9.8)))
    with g.R("x", -26, (X, 8.6, 9.6)):
        g.b([7.4, 5.0, 8.9], [8.6, 8.6, 10.4], M["grip"])
        g.b([7.35, 4.8, 8.85], [8.65, 5.1, 10.45], M["dark"])
    g.b([7.8, 7.2, 7.2], [8.2, 7.5, 9.0], M["frame"])
    g.b([7.8, 7.5, 7.2], [8.2, 8.4, 7.5], M["frame"])
    g.b([7.93, 7.5, 8.2], [8.07, 8.4, 8.5], M["metal"])
    if S.get("scope"):
        _OPT.add("rscope")
        g.att = "optic"
        g.octo((X, 11.8), 0.45, 5.5 - bl + 0.5, 8.5, "blk")
        g.b([7.6, 10.6, 4.0], [8.4, 11.4, 4.5], "blk")
        g.b([7.6, 10.6, 7.6], [8.4, 11.4, 8.1], "blk")
        g.att = None
    return g.E


def flare(g, M, S):
    with g.S("barrel"):
        g.octo((X, 9.8), 1.0, 2.0, 8.4, "orange")
        g.octo((X, 9.8), 1.15, 1.6, 2.2, M["dark"])
        g.b([7.6, 9.4, 1.55], [8.4, 10.2, 1.6], "red", glow=True)
    g.b([7.4, 8.3, 7.6], [8.6, 10.4, 10.2], M["frame"])
    g.b([7.8, 10.4, 9.4], [8.2, 11.2, 10.0], M["metal"])
    with g.R("x", -18, (X, 8.3, 9.2)):
        g.b([7.35, 4.6, 8.3], [8.65, 8.3, 10.1], "orange")
        g.b([7.3, 4.4, 8.2], [8.7, 4.7, 10.2], M["dark"])
    g.b([7.8, 7.0, 6.4], [8.2, 7.3, 8.3], M["frame"])
    g.b([7.8, 7.3, 6.4], [8.2, 8.3, 6.7], M["frame"])
    g.b([7.93, 7.3, 7.3], [8.07, 8.3, 7.6], M["metal"])
    return g.E


# ------------------------------------------------------------------ per-weapon specs
# 2026-12-17 (user report "일부 무기 모델이 다른 총기인데 같은 모델"): look-alike guns redesigned so no two share a
# silhouette (side-view similarity check): pistols vesper emberline duelist quillon sparrow stingray brigand, hydra ocelot
# kestrel gadfly corsair basalt osprey longwatch cinder sparkler thumper tempestc zephyrx citadel rampart drummer; mauler / salvo /
# drover are real pump shotguns now (hg pump + tube = pump cycle), monsoon / avalanche / tremor got rotary barrels, whisper
# a suppressor (its description says so).
SPEC = {
    # pistols
    "saber": dict(sl=7.5, ex=("dots",)),
    "raven45": dict(sch="steel", sl=8.2, sh=1.7, ex=("hammer", "stripe"), m=dict(grip="rwood", panel="rwood", acc="gold")),
    "cougar": dict(sch="gray", sl=7.0, ext=2.0, ex=("stock", "fgrip"), m=dict(mag="blk")),
    "phantom": dict(sl=7.2, ex=("supp", "dots"), m=dict(slide="blk")),
    "bulldog": dict(kind="revolver", bl=3.5, m=dict(metal="steel", grip="wood", frame="steel")),
    "onyx": dict(sl=9.5, sh=2.0, sw=1.5, ex=("comp", "ported", "hammer"), m=dict(slide="dsteel", frame="dsteel", grip="blk", compm="gold")),
    "twinfang": dict(sl=7.8, ex=("stripe",), m=dict(acc="red", slide="blk")),   # 2026-12-17: one pistol per hand (off hand: dp_core gun/twin)
    "stinger": dict(sch="tan", sl=7.6, ext=1.2, ex=("laser",)),
    "jolt": dict(sch="volt", sl=7.0, ex=("prongs", "cell"), m=dict(slide="yellow", frame="blk", acc="yellow")),
    "flare": dict(kind="flare"),
    "wraith": dict(sch="purple", sl=7.4, ext=1.6, ex=("glowline", "dot"), m=dict(slide="gun", frame="blk")),
    "tyrant": dict(kind="revolver", bl=7.5, ported=True, m=dict(metal="steel", grip="blk", frame="dsteel", dark="gold")),
    "viper": dict(sch="green", sl=7.0, ext=2.4, ex=("light", "stripe"), m=dict(slide="blk", acc="green")),
    "hawkeye": dict(sl=7.0, bl=4.0, ex=("scope",), rake=-22, m=dict(grip="owood", panel="owood", slide="steel")),
    # smg
    "wasp": dict(sch="blk", hg="slim", mag="curve", ml=3.4, stock="wire", opt="iron", muz="none", curve=[(0.5, 8), (0.5, 22)]),
    "viper9": dict(sch="gray", lay="uzi", rl=6.0, hgl=0.8, hg="none", bl=1.6, mag="grip", stock="fold", opt="iron", rh=10.8,
                   ex=("noch",)),
    "hound": dict(sch="fde", lay="p90", blen=11.5, mag="top", opt="dot", hgl=1.6, hg="none", bl=2.2, muz="flash",
                  m=dict(mag="tan")),
    "trio": dict(sch="od", hg="rail", mag="stick", stock="tube", sl=5, opt="holo", und="agrip", hgl=4.0),
    "tango": dict(sch="blk2", hg="slim", mag="curve", ml=3.4, stock="skel", opt="iron", bl=0.5, muz="supp", supl=5.0,
                  curve=[(0.5, 8), (0.5, 22)]),
    "vector": dict(sch="white", lay="vector", hg="rail", hgl=3.0, mag="stick", ml=3.8, stock="fold", opt="dot", muz="flash",
                   m=dict(hg="blk", stock="blk", mag="blk")),
    "typhoon": dict(sch="wood", hg="shroud", hgl=5.0, bl=1.0, mag="drum", stock="wood", sl=5.5, opt="iron", grip="wood"),
    "pico": dict(sch="steel", lay="uzi", rl=4.5, hgl=0.6, hg="none", bl=1.0, mag="grip", stock="none", opt="iron",
                 und="vgrip", rh=10.6, ex=("noch",)),
    "helix": dict(sch="ak", hg="wood", hgl=4.0, mag="helix", stock="fold", opt="iron", muz="slant", m=dict(mag="dsteel")),
    "ranger": dict(sch="lwood", rl=7.0, hgl=5.5, bl=3.0, hg="wood", mag="stick", ml=3.0, stock="wood", sl=5.5, opt="iron"),
    "razorback": dict(sch="red", hg="mlok", hgl=4.0, mag="pmag", ml=3.6, stock="pad", opt="holo", muz="brake", ex=("accring",)),
    "lynx": dict(sch="lgray", rl=7.0, hg="rail", hgl=4.0, mag="stick", ml=3.4, stock="skel", sl=5.0, opt="holo", und="vgrip",
                 rh=11.3),
    "yjacket": dict(sch="hornet", hg="slim", mag="stick", ml=3.2, stock="pad", opt="dot", muz="comp", ex=("stripes",)),
    "kodiak": dict(sch="rwood", rl=7.0, hg="none", hgl=0.5, bl=3.5, bar="fluted", mag="stick", ml=4.0, stock="wood",
                   sl=5.5, opt="iron", und="wgrip", grip="wood", muz="comp"),
    # rifles
    "caracal": dict(sch="blk", hg="mlok", mag="curve", ml=4.2, curve=[(0.5, 4), (0.5, 14)], stock="tube", opt="holo",
                    muz="flash", und="vgrip"),
    "falcon": dict(sch="gray", hg="tri", hgl=5.5, mag="pmag", stock="tube", opt="handle", muz="flash", m=dict(hg="blk", body="blk")),
    "grizzly": dict(sch="tan", rl=8.5, hg="heavy", mag="stick", ml=3.4, md=2.2, stock="solid", opt="acog", muz="brake",
                    bar="heavy"),
    "trident": dict(sch="od", lay="bull", hg="none", hgl=1.0, bl=5.0, mag="stick", ml=3.4, opt="handle", muz="flash",
                    ex=("bayonet",)),
    "spartan": dict(sch="od2", lay="bull", hg="none", hgl=1.0, bl=5.0, mag="stick", ml=3.4, opt="hscope", und="vgrip",
                    m=dict(body="olive", stock="olive", mag="lgray")),
    "aurora": dict(sch="white", hg="slim", hgl=6.0, bar="coil", mag="cell", ml=3.2, stock="pad", opt="holo", muz="glow",
                   ex=("glowline",)),
    "atlas": dict(sch="fde", rl=8.5, hg="heavy", bar="heavy", mag="pmag", stock="solid", opt="acog", und="bipod",
                  muz="bigbrake", ex=("cheek",)),
    "cobra": dict(sch="blk", hg="slim", mag="curve", ml=4.0, stock="skel", opt="dot", bl=1.0, muz="supp", supl=5.0,
                  m=dict(supm="gun")),
    "nova": dict(sch="lgray", hg="mlok", hgl=5.0, mag="curve", ml=3.8, stock="skel", opt="hscope", muz="flash",
                 curve=[(0.5, 4), (0.5, 12)], m=dict(body="gray", mag="lgray")),
    "titan": dict(sch="two", rl=7.5, hg="rail", hgl=4.5, bl=2.5, mag="pmag", stock="tube", sl=5.0, opt="dot", und="light",
                  muz="comp"),
    "fenrir": dict(sch="ak", hg="wood", mag="curve", ml=4.4, stock="wood", opt="iron", muz="slant", rh=10.8),
    "zephyr": dict(sch="lgray", hg="mlok", hgl=6.5, mag="stick", ml=3.0, stock="skel", opt="holo", muz="comp",
                   m=dict(body="white", hg="lgray")),
    "vanguard": dict(sch="tan", hg="rail", mag="pmag", stock="fold", opt="acog", muz="flash", und="gl"),
    "tempest": dict(sch="arc", hg="heavy", bar="coil", mag="cell", ml=3.2, stock="pad", opt="holo", muz="glow",
                    ex=("fins", "hgglow")),
    "warden": dict(sch="od", hg="slim", hgl=5.5, mag="stick", ml=3.8, stock="solid", opt="iron", muz="flash", bar="thin",
                   m=dict(hg="blk", stock="blk")),
    "ember": dict(sch="ember", hg="heavy", mag="drum", stock="tube", opt="dot", muz="glow", ex=("fins", "glowline")),
    # dmr
    "marksman": dict(sch="wood", hg="full", hgl=7.0, mag="stick", ml=2.8, stock="wood", sl=7.0, opt="scope", muz="flash",
                     m=dict(metal="dsteel")),
    "hawk": dict(sch="lwood", hg="wood", hgl=6.5, bl=4.0, mag="tube", stock="wood", sl=6.5, opt="iron", grip="wood",
                 ex=("lever",), m=dict(body="gold", low="dsteel")),
    "sentinel": dict(sch="tan", hg="mlok", mag="pmag", ml=3.0, stock="thumb", grip="none", opt="scope", und="bipod",
                     muz="brake"),
    "scout": dict(sch="od", rl=8.0, hg="slim", bar="thin", mag="stick", ml=2.2, stock="skel", opt="fwd", muz="none",
                  ex=("bolt",)),
    "requiem": dict(sch="blk", hg="rail", hgl=7.5, mag="pmag", stock="tube", opt="scope", muz="comp", und="vgrip"),
    "glaive": dict(sch="gray", lay="bull", hg="none", hgl=1.0, bl=6.0, mag="stick", ml=3.0, opt="scope", muz="brake",
                   m=dict(body="gray", stock="blk")),
    "harrier": dict(sch="ak", hg="wood", hgl=7.0, mag="stick", ml=3.2, stock="thumb", grip="none", opt="scope", muz="slant",
                    m=dict(stock="wood")),
    "judge": dict(sch="fde", hg="heavy", bar="heavy", mag="stick", ml=3.2, md=2.2, stock="solid", opt="scope",
                  muz="bigbrake", ex=("cheek",)),
    "pathfinder": dict(sch="od2", hg="wood", hgl=6.0, mag="stick", ml=2.4, stock="wood", opt="fwd", grip="wood",
                       ex=("bolt",), m=dict(hg="olive", stock="olive")),
    "glacier": dict(sch="snow", hg="heavy", bar="coil", mag="cell", ml=2.8, stock="solid", opt="scope", muz="glow",
                    ex=("fins",)),
    # sniper
    "longbow": dict(sch="wood", hg="full", hgl=7.5, mag="none", stock="wood", sl=7.5, opt="long", muz="none",
                    m=dict(metal="dsteel")),
    "behemoth": dict(sch="blk", rl=10.0, hg="heavy", bar="heavy", mag="stick", ml=3.0, md=2.6, stock="heavy", opt="big",
                     muz="bigbrake", und="bipod", ex=("bolt", "cheek")),
    "railspear": dict(sch="white", hg="none", hgl=0.5, bl=13.0, bar="rails", mag="cell", ml=2.4, stock="thumb", grip="none",
                      opt="long", ex=("battery",)),
    "condor": dict(sch="tan", hg="rail", hgl=7.5, mag="pmag", ml=3.0, stock="thumb", grip="none", opt="long", muz="brake",
                   ex=()),
    "halo": dict(sch="od", hg="slim", bar="fluted", bl=11.0, mag="stick", stock="thumb", grip="none", opt="big", muz="comp",
                 und="bipod"),
    "ghost": dict(sch="gray", hg="mlok", bl=5.0, mag="stick", stock="thumb", grip="none", opt="long", muz="supp", supl=6.0,
                  m=dict(supm="gray")),
    "valkyrie": dict(sch="two", hg="mlok", mag="pmag", ml=2.8, stock="tube", opt="long", muz="brake", und="bipod",
                     ex=()),
    "leviathan": dict(sch="fde", lay="bull", blen=16.0, hg="none", hgl=1.0, bl=12.0, bar="heavy", mag="stick", ml=3.2,
                      md=2.4, opt="big", muz="bigbrake", und="bipod", ex=("carry",)),
    "specter": dict(sch="blk2", hg="slim", bl=3.0, mag="stick", stock="skel", opt="long", muz="supp", supl=7.0,
                    ex=("bolt",)),
    "zeus": dict(sch="blue", hg="none", hgl=0.5, bl=12.0, bar="rails", mag="cell", ml=2.6, stock="solid", opt="long",
                 ex=("battery", "glowline"), m=dict(body="white", stock="white", lens="lblue")),
    # 2026-12-15 (user request: more guns) 286..309
    "emberline": dict(sl=6.6, ext=2.2, ex=("stripe", "comp", "fgrip"), m=dict(acc="orange", slide="blk", compm="orange")),
    "duelist": dict(sl=8.8, sw=1.2, bl=1.2, rake=-10, ex=("dots", "hammer", "ported"), m=dict(acc="lblue", slide="steel", frame="dsteel", grip="owood")),
    "stingray": dict(sl=7.8, sh=1.9, ex=("ported", "light", "glowline"), m=dict(slide="blk", glow="lime", frame="olive")),
    "mako": dict(sch="gray", hg="mlok", hgl=3.0, mag="stick", ml=3.4, stock="tube", opt="dot", muz="comp"),
    "zephyrx": dict(sch="lgray", rl=6.0, hg="slim", hgl=2.4, bl=1.6, mag="drum", stock="fold", opt="holo", muz="comp"),
    "ratchet": dict(sch="tan", lay="vector", hg="none", hgl=1.0, mag="stick", ml=4.0, opt="dot", muz="comp"),
    "striker": dict(sch="blk", hg="mlok", hgl=5.0, mag="pmag", ml=3.4, stock="tube", opt="holo", muz="brake", und="vgrip"),
    "ironclad": dict(sch="od", rl=9.4, hg="heavy", hgl=5.8, mag="stick", ml=3.0, stock="solid", opt="big", muz="bigbrake"),
    "tempestc": dict(sch="fde", rl=7.2, hg="slim", hgl=3.4, bl=2.6, mag="pmag", ml=3.0, stock="wire", opt="dot", muz="comp", und="agrip"),
    "harbinger": dict(sch="two", lay="bull", blen=11.0, hg="mlok", hgl=4.0, mag="pmag", ml=3.2, opt="holo", muz="brake"),
    "vigil": dict(sch="blk2", rl=9.8, hg="mlok", hgl=6.0, mag="stick", ml=2.6, stock="pad", opt="big", muz="brake", und="bipod"),
    "pathfindr": dict(sch="tan", rl=9.2, hg="heavy", hgl=5.2, mag="pmag", ml=3.0, stock="solid", opt="big", muz="comp"),
    "eclipse": dict(sch="blk", rl=11.0, hg="none", hgl=1.0, bl=12.5, bar="heavy", mag="stick", ml=2.4, stock="pad", opt="big", muz="brake", und="bipod", ex=("cheek",)),
    "nocturne": dict(sch="gray", rl=10.5, hg="mlok", hgl=6.2, bar="heavy", mag="stick", ml=2.4, stock="tube", opt="big", muz="glow", ex=("cheek",)),
    "stormbow": dict(sch="od2", rl=11.5, hg="heavy", hgl=6.4, bar="heavy", mag="stick", ml=3.0, stock="pad", opt="big", muz="bigbrake", und="bipod", ex=("carry",)),
    "breakline": dict(sch="blk2", rl=8.5, hg="mlok", hgl=4.6, bar="sg", mag="drum", stock="tube", opt="holo", muz="choke", und="vgrip"),
    "salvo": dict(sch="blk2", rl=8.0, hg="pump", bar="sg", mag="tube", stock="skel", opt="iron", muz="choke", und="light"),
    "thumper": dict(sch="owood", rl=7.6, hg="rail", hgl=5.0, bar="sg", mag="stick", ml=2.2, stock="skel", opt="dot", muz="choke", und="light"),
    "rampart": dict(sch="rwood", rl=10.0, hg="wood", hgl=6.4, bar="fluted", mag="box", stock="wood", opt="holo", muz="flash", und="bipod"),
    "avalanche": dict(sch="lgray", rl=7.4, hg="none", hgl=0.5, bl=10.0, bar="rotary", mag="box", stock="heavy", opt="dot", und="none", ex=("carry",)),
    "novarl": dict(sch="od2", rl=11.0, hg="none", hgl=1.0, bl=13.0, bar="heavy", mag="none", stock="pad", opt="big", muz="bigbrake", und="vgrip"),
    "mortar": dict(sch="gray", rl=8.4, hg="heavy", hgl=4.2, bar="sg", mag="drum", stock="tube", opt="holo", muz="choke", und="vgrip"),
    "blitz": dict(sch="volt", lay="p90", blen=9.5, mag="cell", opt="holo", hgl=1.4, hg="none", bl=2.4, muz="glow", m=dict(acc="lblue")),
    "hailfire": dict(sch="ember", rl=8.0, hg="shroud", hgl=4.6, bar="sg", mag="cell", ml=2.4, stock="solid", opt="holo", muz="bell", und="light", m=dict(acc="orange", glow="orange")),   # 2026-12-17: incendiary shotgun, looked like dazer
    # 2026-12-17 (user request: more guns) 311..334
    "quillon": dict(sl=7.0, sh=1.8, sw=1.5, ex=("dots", "laser"), m=dict(acc="red", slide="dsteel", frame="dsteel", panel="red")),
    "brigand": dict(kind="revolver", bl=3.6, ported=True, m=dict(metal="steel", grip="owood", frame="dsteel")),
    "sparrow": dict(sl=5.8, sh=1.4, ext=2.6, ex=("glowline", "stock"), m=dict(glow="lime", slide="gray")),
    "gadfly": dict(sch="blue", rl=5.8, hg="rail", hgl=2.4, bl=1.2, mag="stick", ml=4.2, stock="wire", opt="dot", muz="comp", und="agrip"),
    "cinder": dict(sch="ember", rl=6.0, hg="slim", hgl=2.8, bl=1.0, mag="curve", ml=3.6, stock="fold", opt="holo", muz="comp", und="vgrip"),
    "rook": dict(sch="blk2", hg="rail", hgl=2.8, mag="stick", ml=3.8, stock="skel", opt="dot", muz="supp", supl=4.0),
    "corsair": dict(sch="od", rl=8.4, hg="rail", hgl=6.4, mag="curve", ml=4.2, stock="skel", opt="holo", muz="flash", und="gl"),
    "basalt": dict(sch="wood", rl=10.0, hg="wood", hgl=6.2, bar="fluted", mag="stick", ml=3.4, stock="wood", opt="big", muz="flash", und="bipod"),
    "hydra": dict(sch="od2", lay="bull", blen=13.5, hg="shroud", hgl=5.0, mag="stick", ml=3.6, opt="holo", muz="supp", supl=4.0, und="vgrip"),
    "ocelot": dict(sch="blk2", m=dict(hg="mud", stock="mud"), rl=6.8, hg="slim", hgl=2.6, bl=1.6, mag="curve", ml=3.4, stock="fold", opt="dot", muz="flash", und="vgrip"),
    "longwatch": dict(sch="lwood", rl=11.0, hg="slim", hgl=7.0, bar="fluted", mag="stick", ml=2.4, stock="thumb", opt="big", muz="supp", und="bipod"),
    "osprey": dict(sch="lgray", rl=8.8, hg="tri", hgl=5.8, mag="stick", ml=3.0, stock="skel", opt="big", muz="supp", und="light"),
    "kingfisher": dict(sch="wood", hg="full", hgl=7.0, mag="none", stock="wood", sl=7.0, opt="long", muz="brake", ex=("bolt",),
                       m=dict(metal="steel")),
    "solace": dict(sch="blk", rl=10.8, hg="mlok", hgl=6.0, bar="heavy", mag="stick", ml=2.6, stock="pad", opt="big", muz="brake", ex=("cheek",)),
    "heron": dict(sch="blk2", rl=11.0, hg="slim", bl=3.0, mag="stick", ml=2.4, stock="skel", opt="long", muz="brake", ex=("bolt",)),
    "harrow": dict(sch="two", rl=8.4, hg="rail", hgl=4.4, bar="sg", mag="stick", ml=2.8, md=2.4, stock="tube", opt="holo", muz="choke"),
    "drover": dict(sch="lwood", rl=7.0, bl=6.5, hg="pump", mag="tube", stock="thumb", opt="iron", muz="none"),
    "coachgun": dict(sch="rwood", hg="wood", hgl=4.4, bl=5.0, bar="twin", mag="none", stock="wood", opt="none", grip="wood", ex=("hammer2",)),
    "citadel": dict(sch="tan", rl=9.0, hg="shroud", hgl=6.4, bar="heavy", mag="belt", stock="skel", opt="iron", muz="flash", und="bipod"),
    "tremor": dict(sch="copper", rl=8.0, hg="none", hgl=0.5, bl=9.0, bar="bigrotary", mag="belt", stock="none", opt="dot", und="none", ex=("motor",)),
    "drummer": dict(sch="od2", rl=7.0, hg="shroud", hgl=3.0, bl=3.0, bar="heavy", mag="drum", stock="skel", opt="holo", muz="bell", und="vgrip"),
    "lancet": dict(sch="od", rl=11.5, hg="none", hgl=1.0, bl=12.0, bar="heavy", mag="none", stock="pad", opt="big", muz="bigbrake"),
    "frostbyte": dict(sch="snow", lay="vector", hg="none", hgl=1.0, mag="cell", opt="holo", muz="glow", m=dict(acc="lblue")),
    # 2026-12-17 (game motifs) 335..337
    "quadline": dict(sch="green", lay="bull", blen=13.0, hg="shroud", hgl=5.2, mag="stick", ml=3.4, opt="acog", muz="comp", und="none"),
    "lawgiver": dict(kind="revolver", bl=4.4, ported=True, m=dict(metal="dsteel", grip="rwood", frame="gold")),
    "ionrep": dict(sch="purple", rl=9.0, hg="shroud", hgl=5.0, bar="coil", mag="cell", ml=2.6, stock="solid", opt="holo", muz="glow", und="vgrip", ex=("coil3",)),
    # 2026-12-18 338..349
    "hushline": dict(sch="blk2", rl=6.0, hg="slim", hgl=2.4, bl=0.6, mag="stick", ml=3.8, stock="wire", opt="dot", muz="supp", supl=5.5, und="agrip"),
    "magpie": dict(sch="tan", lay="p90", opt="holo", muz="flash"),
    "sabre": dict(sch="snow", lay="bull", blen=12.0, hg="rail", hgl=4.0, mag="curve", ml=3.6, opt="holo", muz="comp", und="vgrip"),
    "warhorse": dict(sch="owood", rl=9.0, hg="wood", hgl=5.4, mag="curve", ml=4.0, stock="wood", opt="iron", muz="brake", und="none"),
    "merlin": dict(sch="fde", rl=10.0, hg="mlok", hgl=6.2, bar="fluted", mag="stick", ml=2.8, stock="thumb", opt="acog", muz="flash", und="light"),
    "peregrine": dict(sch="green", rl=11.5, hg="full", hgl=7.2, bar="fluted", mag="stick", ml=2.2, stock="pad", opt="long", muz="supp", supl=4.0, und="bipod", ex=("bolt",)),
    "doorkick": dict(sch="blk2", rl=6.5, bl=4.0, hg="pump", mag="tube", stock="fold", opt="dot", muz="choke", und="light"),
    "kraken": dict(sch="steel", rl=8.0, bl=6.0, hg="pump", mag="tube", stock="solid", opt="dot", muz="brake"),
    "ironhide": dict(sch="od2", rl=9.0, hg="shroud", hgl=5.6, bar="heavy", mag="drum", stock="skel", opt="holo", muz="flash", und="bipod"),
    "sunder": dict(sch="ember", lay="vector", hg="none", hgl=1.0, mag="cell", opt="dot", muz="glow"),
    "voltaic": dict(sch="volt", rl=9.0, hg="mlok", hgl=5.0, bar="coil", mag="cell", ml=2.2, stock="skel", opt="holo", muz="glow"),
    "phantomp": dict(sl=6.6, sh=1.7, sw=1.6, ext=1.4, ex=("dots",), m=dict(slide="gray", frame="blk", acc="aqua")),
    "arcbolt": dict(sch="arc", rl=9.6, hg="mlok", hgl=5.0, bar="coil", mag="cell", ml=2.4, stock="pad", opt="big", muz="glow", ex=("coil3",)),
    # 2026-12-16 묵직한 한방
    "verdict": dict(kind="revolver", bl=6.0, m=dict(metal="gold", grip="bwood", frame="blk")),
    # 2026-12-24 night special weapons
    "railcannon": dict(sch="arc", rl=10.5, hg="shroud", hgl=9.0, bl=3.0, bar="coil", mag="cell", ml=2.4, stock="solid", opt="long", muz="glow", und="bipod", ex=("coil3",)),
    "goldie": dict(m=dict(metal="gold", grip="wood", frame="gold")),
    "raygun": dict(m=dict(metal="lblue", grip="white", frame="white")),
    "plasmacan": dict(sch="purple", rl=9.5, hg="shroud", hgl=6.5, bar="coil", mag="cell", ml=3.0, stock="solid", opt="dot", muz="glow", und="vgrip", ex=("coil3",)),
    "needler": dict(sch="volt", lay="vector", hg="none", hgl=1.0, mag="cell", opt="holo", muz="glow"),
    "sawrifle": dict(sch="copper", rl=8.5, hg="shroud", hgl=5.5, mag="pmag", ml=4.2, stock="solid", opt="dot", muz="brake", und="vgrip"),
    "antimat": dict(sch="tan", rl=12.0, hg="full", hgl=8.0, bl=11.0, bar="fluted", mag="stick", ml=2.8, stock="pad", opt="long", muz="brake", und="bipod", ex=("bolt",)),
    "tether": dict(m=dict(metal="purple", grip="blk", frame="amethyst")),
    # 2026-12-15 more weapons (256..285)
    "vesper": dict(sl=7.4, sh=1.9, ext=1.4, ex=("stripe", "light"), m=dict(acc="lblue", slide="gray")),
    "brute": dict(kind="revolver", bl=4.5, m=dict(metal="dsteel", grip="rwood", frame="blk")),
    "flick": dict(sl=7.0, ex=("dots", "twin"), m=dict(acc="orange", slide="blk")),
    "riptide": dict(sch="blk2", lay="p90", blen=9.5, mag="top", opt="dot", hgl=1.2, hg="none", bl=2.4, muz="comp"),
    "kestrel": dict(sch="tan", rl=6.6, hg="slim", hgl=3.0, bl=1.4, mag="curve", ml=3.8, stock="skel", opt="holo", muz="flash", und="vgrip"),
    "swarmer": dict(sch="gray", hg="none", hgl=1.2, bl=2.0, mag="stick", ml=4.6, stock="none", opt="dot", muz="comp"),
    "outrider": dict(sch="fde", hg="mlok", hgl=5.2, mag="pmag", ml=3.4, stock="tube", opt="holo", muz="brake", und="agrip"),
    "halberd": dict(sch="wood", rl=9.0, hg="heavy", hgl=5.6, mag="stick", ml=3.0, stock="solid", opt="dot", muz="brake"),
    "lancer": dict(sch="two", lay="bull", blen=12.0, hg="mlok", hgl=4.4, mag="pmag", ml=3.2, opt="big", muz="comp"),
    "sentry9": dict(sch="od2", rl=9.5, hg="mlok", hgl=5.8, mag="stick", ml=2.8, stock="pad", opt="big", muz="brake", und="bipod"),
    "piercer": dict(sch="blk", rl=10.0, hg="heavy", hgl=6.0, bar="heavy", mag="stick", ml=2.4, stock="pad", opt="big", muz="bigbrake"),
    "seraph": dict(sch="lgray", rl=11.0, hg="none", hgl=1.0, bl=12.0, bar="heavy", mag="stick", ml=2.6, stock="pad", opt="big", muz="brake", und="bipod", ex=("cheek",)),
    "whisper": dict(sch="blk2", rl=10.5, hg="mlok", hgl=6.0, bar="heavy", mag="stick", ml=2.4, stock="tube", opt="big", muz="supp", supl=5.0, ex=("cheek",)),
    "gale": dict(sch="tan", rl=10.0, hg="heavy", hgl=5.4, mag="pmag", ml=3.2, stock="solid", opt="big", muz="bigbrake"),
    "mauler": dict(sch="rwood", rl=8.5, hg="pump", bar="sg", mag="tube", stock="wood", opt="iron", muz="choke"),
    "scatter": dict(sch="blk", rl=8.0, hg="mlok", hgl=4.8, bar="sg", mag="stick", ml=2.6, stock="tube", opt="holo", muz="choke"),
    "boomstick": dict(sch="owood", rl=7.0, hg="none", hgl=1.0, bl=8.0, bar="sg", mag="none", stock="solid", opt="none", muz="choke", ex=("carry",)),
    "anvil": dict(sch="od", rl=9.5, hg="heavy", hgl=6.0, bar="heavy", mag="drum", stock="solid", opt="dot", muz="brake", und="bipod"),
    "bulwark": dict(sch="blk2", rl=10.5, hg="heavy", hgl=6.4, bar="heavy", mag="drum", stock="solid", opt="big", muz="bigbrake", und="bipod", ex=("carry",)),
    "monsoon": dict(sch="gray", rl=7.6, hg="none", hgl=0.5, bl=9.5, bar="rotary", mag="drum", stock="none", opt="holo", und="none", ex=("motor",)),
    "sparkler": dict(sch="ember", rl=8.6, hg="shroud", hgl=5.4, mag="cell", ml=2.6, stock="skel", opt="holo", muz="bell", m=dict(acc="orange", glow="orange")),
    "rimefrost": dict(sch="lgray", hg="heavy", hgl=5.0, bar="coil", mag="cell", ml=2.6, stock="tube", opt="dot", muz="glow", ex=("coil3",)),
    "lumen": dict(sch="lgray", rl=10.0, hg="none", hgl=1.0, bl=11.0, bar="coil", mag="cell", ml=2.4, stock="pad", opt="big", muz="glow", ex=("glowline",)),
    "dazer": dict(sch="volt", hg="mlok", hgl=3.2, bar="coil", mag="cell", ml=2.2, stock="tube", opt="holo", muz="glow"),
    "comet": dict(sch="od", rl=11.0, hg="none", hgl=1.0, bl=14.0, bar="heavy", mag="none", stock="pad", opt="big", muz="bigbrake", und="vgrip"),
    "rumbler": dict(sch="blk2", rl=8.0, hg="heavy", hgl=4.0, bar="sg", mag="drum", stock="tube", opt="holo", muz="choke", und="vgrip"),
    # 2026-12-15 additions
    "arcwave": dict(sch="volt", hg="heavy", hgl=5.0, bar="coil", mag="cell", ml=2.6, stock="pad", opt="holo", muz="glow",
                    ex=("coil3", "glowline")),
    "skimmer": dict(sch="lgray", lay="p90", blen=10.5, mag="top", opt="holo", hgl=1.4, hg="none", bl=2.6, muz="comp",
                    m=dict(mag="blk")),
    "quadra": dict(sch="tan", hg="mlok", hgl=5.0, mag="pmag", ml=3.6, stock="tube", opt="dot", muz="brake", und="agrip"),
    "dragoon": dict(sch="blk2", rl=8.0, hg="heavy", hgl=5.0, bar="sg", mag="drum", stock="solid", opt="holo", muz="choke",
                    und="vgrip"),
    "colossus": dict(sch="od", rl=10.5, lay="bull", blen=17.0, hg="none", hgl=1.0, bl=13.5, bar="heavy", mag="stick", ml=3.4,
                     md=2.8, opt="big", muz="bigbrake", und="bipod", ex=("carry", "cheek")),
    # shotguns
    "breacher": dict(sch="blk", hg="pump", mag="tube", stock="solid", opt="iron", muz="choke", ex=("shells",)),
    "twin12": dict(sch="wood", hg="wood", hgl=5.0, bl=6.0, bar="twin", mag="none", stock="wood", opt="none", grip="wood",
                   ex=("hammer2",)),
    "storm8": dict(sch="od", hg="rail", hgl=5.0, bar="sg", mag="stick", ml=2.6, md=2.4, stock="tube", opt="holo",
                   und="vgrip", muz="brake"),
    "slugger": dict(sch="lwood", hg="pump", mag="tube", stock="wood", opt="scope", bar="sg", muz="none",
                    m=dict(hg="lwood")),
    "dragon": dict(sch="dragon", hg="pump", mag="tube", stock="wood", opt="iron", muz="glow", ex=("shells", "glowline"),
                   m=dict(shell="orange")),
    "stubby": dict(sch="steel", rl=6.0, hg="pump", hgl=4.0, bl=1.0, mag="tube", stock="none", opt="none", grip="vert"),
    "wrecker": dict(sch="od", rl=8.5, hg="heavy", hgl=5.0, bar="sg", mag="drum", stock="heavy", opt="dot", muz="brake",
                    ex=("carry",)),
    "frostbite": dict(sch="snow", hg="pump", mag="tube", stock="solid", opt="holo", muz="glow", ex=("shells", "glowline"),
                      m=dict(shell="lblue")),
    "outlaw": dict(sch="lwood", hg="wood", hgl=5.0, mag="tube", stock="wood", opt="iron", grip="wood", ex=("lever",),
                   m=dict(body="dsteel")),
    "reaver": dict(sch="blk2", hg="slim", mag="tube", stock="thumb", grip="none", opt="dot", muz="choke", ex=("shells",)),
    "volt12": dict(sch="volt", hg="heavy", hgl=5.0, mag="cell", ml=2.4, stock="pad", opt="holo", ex=("coil3",)),
    "phoenix": dict(sch="phoenix", hg="mlok", mag="stick", ml=2.6, md=2.4, stock="tube", opt="dot", muz="glow",
                    ex=("glowline",)),
    "breaker": dict(sch="gray", hg="wood", hgl=5.5, bar="heavy", mag="none", stock="solid", opt="iron", muz="bell",
                    m=dict(hg="gun", stock="gun")),
    # lmg
    "mamba": dict(sch="od", hg="rail", mag="box", stock="tube", opt="holo", und="bipod", ex=("carry",)),
    "hailstorm": dict(sch="blk", rl=7.0, hg="none", hgl=0.5, bl=10.0, bar="rotary", mag="box", stock="none", opt="iron",
                      und="none", ex=("motor", "carry")),
    "goliath": dict(sch="lgray", m=dict(body="dsteel", low="dsteel", hg="dsteel"), rl=10.0, hg="shroud", hgl=8.0, bar="heavy",
                    mag="belt", stock="none", opt="iron", muz="bell", und="none", grip="vert", ex=("carry",)),
    "rampage": dict(sch="od2", hg="heavy", mag="belt", stock="solid", opt="iron", und="bipod", muz="flash", ex=("carry",)),
    "chaincannon": dict(sch="copper", rl=9.0, hg="heavy", hgl=5.0, bar="heavy", bl=4.0, mag="belt", stock="heavy",
                        opt="dot", muz="bigbrake", und="none", ex=("crank",)),
    "eraser": dict(sch="purple", hg="heavy", bar="coil", mag="cell", ml=3.0, stock="heavy", opt="thermal", muz="glow",
                   ex=("fins", "glowline")),
    "berserker": dict(sch="tan", hg="mlok", mag="drum", stock="skel", opt="holo", und="bipod", muz="comp"),
    "juggernaut": dict(sch="gray", hg="shroud", hgl=7.0, bar="heavy", mag="box", stock="solid", opt="iron", und="bipod",
                       muz="bell"),
    "cyclone": dict(sch="owood", rl=8.0, hg="none", hgl=0.5, bl=9.0, bar="rotary", mag="none", stock="wood", opt="iron",
                    und="none", ex=("drumside", "crank"), m=dict(mag="gold", metal="steel")),
    "bastion": dict(sch="fde", hg="rail", mag="box", stock="heavy", opt="acog", und="bipod", muz="flash", ex=("carry",)),
    "titanfall": dict(sch="titan", rl=8.0, hg="none", hgl=0.5, bl=9.0, bar="bigrotary", mag="box", stock="none",
                      opt="thermal", und="none", ex=("motor",)),
}


# ------------------------------------------------------------------ specials, launchers, melee
def special(w):
    g = G()
    k = w.key
    if k in ("inferno", "blizzard", "cryo", "frostray"):
        fire = k == "inferno"
        body, tank, glow = ("gun", "red", "orange") if fire else (("white", "bice", "lblue") if k == "cryo" else
                                                                (("blue", "lapis", "lblue") if k == "frostray" else ("lgray", "ice", "cyan")))
        g.b([7.2, 8.4, 0.0], [8.8, 10.8, 9.5], body)                         # body
        g.octo((X, 9.7), 0.55, -9.0, 0.0, "dsteel")                           # wand
        g.octo((X, 9.7), 0.9, -10.2, -8.6, "gun")                             # nozzle
        g.b([7.7, 9.2, -10.25], [8.3, 9.8, -10.2], glow, glow=True)           # pilot light
        g.b([7.6, 10.6, -9.6], [8.4, 11.0, -8.8], glow, glow=True)
        if k == "blizzard":
            for z in (-7.0, -5.0, -3.0):
                g.octo((X, 9.7), 0.85, z, z + 0.4, "ice")
        else:
            g.b([7.4, 8.0, -7.5], [8.6, 8.6, -1.0], "dsteel")                 # fuel line
        with g.S("mag"):
            g.octo((X, 6.4), 1.3, 0.5, 7.5, tank)                             # tank under the body
            g.b([6.6, 6.0, 0.2], [9.4, 6.8, 0.6], "dsteel")
            g.b([6.6, 6.0, 7.4], [9.4, 6.8, 7.8], "dsteel")
        if k == "cryo":
            g.octo((X, 12.0), 0.9, 1.0, 8.0, tank)
            g.b([7.6, 10.8, 2.0], [8.4, 11.2, 7.0], "gray")
        with g.R("x", -15, (X, 8.4, 9.0)):
            g.b([7.4, 5.0, 8.3], [8.6, 8.4, 9.8], "blk")
        g.b([7.5, 6.6, -4.0], [8.5, 8.4, -3.0], "blk")                       # front handle
        g.b([7.6, 10.8, 6.0], [8.4, 12.2, 6.6], "dsteel")
        g.b([7.6, 11.8, 1.5], [8.4, 12.2, 6.6], "dsteel")                    # carry handle
        g.mirror([8.8, 9.4, 1.0], [8.84, 9.8, 8.5], glow, glow=True)
        return g.E
    if k in ("nightbolt",):                                                   # crossbow
        g.b([7.4, 8.6, -6.0], [8.6, 9.8, 6.0], "wood")
        g.b([7.6, 9.8, -6.0], [8.4, 10.1, 2.0], "dsteel")                    # rail
        g.b([2.0, 9.2, -6.0], [14.0, 9.8, -5.2], "dsteel", rot=None)
        g.b([1.2, 9.1, -5.6], [2.2, 9.9, -4.4], "blk")
        g.b([13.8, 9.1, -5.6], [14.8, 9.9, -4.4], "blk")
        sl_ = math.hypot(6.4, 5.7)
        sa = math.degrees(math.atan2(5.7, 6.4))
        g.b([1.6, 9.45, -5.25], [1.6 + sl_, 9.55, -5.15], "white", rot=("y", -sa, (1.6, 9.5, -5.2)))
        g.b([14.4 - sl_, 9.45, -5.25], [14.4, 9.55, -5.15], "white", rot=("y", sa, (14.4, 9.5, -5.2)))
        with g.S("ammo"):
            g.b([7.85, 10.1, -8.0], [8.15, 10.35, 1.0], "steel")             # bolt
            g.b([7.7, 9.95, -8.8], [8.3, 10.5, -8.0], "gray")
            g.mirror([7.84, 10.35, 0.2], [7.9, 10.75, 1.0], "white")
        scope(g, dict(BASE), 10.1, 2.5, 4.5, 0.9)
        with g.R("x", -18, (X, 8.6, 7.0)):
            g.b([7.4, 5.2, 6.3], [8.6, 8.6, 7.8], "wood")
        g.b([7.3, 7.6, 6.0], [8.7, 9.9, 12.5], "wood", rot=("x", 6, (X, 9.9, 6.0)))
        g.b([7.8, 7.6, 3.6], [8.2, 7.9, 6.1], "dsteel")
        return g.E
    if k == "raptor":                                                         # combat bow (vertical)
        z = 7.0
        g.b([7.4, 7.2, z - 0.6], [8.6, 10.8, z + 0.8], "blk")                # riser grip
        g.b([7.5, 10.8, z - 1.0], [8.5, 12.4, z + 0.4], "olive")
        g.b([7.5, 5.6, z - 1.0], [8.5, 7.2, z + 0.4], "olive")
        g.b([7.6, 12.4, z - 0.6], [8.4, 17.2, z], "olive", rot=("x", 20, (X, 12.4, z - 0.3)))
        g.b([7.6, 0.8, z - 0.6], [8.4, 5.6, z], "olive", rot=("x", -20, (X, 5.6, z - 0.3)))
        g.b([7.55, 16.0, z + 1.2], [8.45, 16.8, z + 2.0], "blk")
        g.b([7.55, 1.2, z + 1.2], [8.45, 2.0, z + 2.0], "blk")
        g.b([7.95, 1.6, z + 1.6], [8.05, 16.4, z + 1.7], "white")           # string
        with g.S("ammo"):
            g.b([7.85, 9.3, z - 8.0], [8.15, 9.6, z + 1.7], "lwood")         # arrow
            g.b([7.75, 9.2, z - 9.0], [8.25, 9.7, z - 8.0], "steel")
            g.mirror([7.7, 9.6, z + 0.7], [7.85, 10.2, z + 1.6], "red")
        g.b([7.2, 9.0, z + 0.8], [8.8, 9.3, z + 1.1], "gun")                  # rest
        g.b([7.0, 9.4, z - 1.0], [7.4, 10.6, z + 0.6], "gun")                 # sight pin box
        g.b([6.9, 9.9, z - 0.9], [7.0, 10.1, z - 0.7], "lime", glow=True)
        return g.E
    if k in ("taser", "stunner"):
        big = k == "stunner"
        body = "yellow" if not big else "gun"
        g.b([7.3, 8.6, 1.0 if not big else -1.5], [8.7, 10.8, 10.4], body)
        with g.S("mag"):
            g.b([7.2, 8.4, 0.4 if not big else -2.2], [8.8, 11.0, 1.0 if not big else -1.5], "blk")
            for y in (9.0, 10.1):
                g.b([7.5, y, 0.3 if not big else -2.3], [8.5, y + 0.5, 0.4 if not big else -2.2], "lblue", glow=True)
        if big:
            g.mirror([8.7, 9.0, -1.0], [8.74, 10.4, 9.0], "yellow")
            g.b([7.4, 10.8, 1.0], [8.6, 12.0, 6.0], "yellow")
            g.mirror([7.6, 11.0, 1.4], [7.9, 11.8, 5.6], "blk")
            for z in (1.6, 3.0, 4.4):
                g.b([7.35, 10.85, z], [8.65, 11.95, z + 0.4], "lblue", glow=True)
        else:
            g.mirror([8.7, 9.0, 2.0], [8.74, 10.4, 3.0], "blk")
        g.b([7.5, 11.0, 7.0], [8.5, 11.4, 9.0], "blk")
        g.b([7.6, 11.4, 7.4], [8.4, 11.6, 8.6], "red", glow=True)
        with g.R("x", -16, (X, 8.6, 9.2)):
            g.b([7.35, 4.6, 8.4], [8.65, 8.6, 10.1], "blk")
            g.mirror([8.65, 5.0, 8.7], [8.69, 8.0, 9.8], "yellow")
        g.b([7.8, 7.3, 6.0], [8.2, 7.6, 8.3], "blk")
        g.b([7.8, 7.6, 6.0], [8.2, 8.6, 6.3], "blk")
        g.b([7.92, 7.6, 7.0], [8.08, 8.6, 7.3], "yellow")
        return g.E
    if k == "arclight":
        E = long_gun(w, dict(sch="arc", hg="none", hgl=0.5, bl=8.0, bar="coil", mag="cell", ml=2.8, stock="pad", opt="holo",
                             muz="glow", ex=("coil3", "battery")))
        return E
    if k == "pulsar":
        g.b([7.1, 8.2, -1.0], [8.9, 11.4, 9.5], "white")
        g.b([7.2, 8.6, -6.0], [8.8, 10.9, -1.0], "lgray")
        g.octo((X, 9.7), 1.0, -6.5, -5.8, "gray")
        g.b([7.4, 9.2, -6.6], [8.6, 10.2, -6.5], "orange", glow=True)
        g.b([7.05, 9.0, 0.5], [7.1, 10.8, 5.0], "orange", glow=True)
        g.b([8.9, 9.0, 0.5], [8.95, 10.8, 5.0], "orange", glow=True)
        with g.S("mag"):
            g.octo((X, 12.0), 0.7, 1.0, 6.0, "orange", glow=True)             # plasma chamber on top
        g.b([7.6, 11.4, 0.6], [8.4, 12.8, 1.0], "gray")
        g.b([7.6, 11.4, 6.0], [8.4, 12.8, 6.4], "gray")
        with g.R("x", -18, (X, 8.2, 8.7)):
            g.b([7.35, 4.8, 7.9], [8.65, 8.2, 9.5], "lgray")
        g.b([7.3, 7.6, 9.5], [8.7, 10.8, 14.5], "white", rot=("x", 5, (X, 10.8, 9.5)))
        g.b([7.2, 7.4, 14.4], [8.8, 11.0, 14.9], "gray", rot=("x", 5, (X, 10.8, 9.5)))
        g.b([7.8, 7.0, 5.5], [8.2, 7.3, 7.9], "gray")
        g.b([7.8, 7.3, 5.5], [8.2, 8.2, 5.8], "gray")
        g.b([7.5, 6.2, -4.0], [8.5, 8.6, -3.0], "gray")
        return g.E
    if k == "tesla":
        g.b([7.0, 8.2, -1.0], [9.0, 11.2, 9.5], "dsteel")
        g.octo((X, 9.7), 0.45, -9.0, -1.0, "copper")
        for z in (-8.5, -6.8, -5.1, -3.4):
            g.octo((X, 9.7), 1.3, z, z + 0.7, "copper")
            g.octo((X, 9.7), 1.35, z + 0.25, z + 0.45, "lblue", glow=True)
        g.octo((X, 9.7), 0.7, -10.0, -9.0, "lblue", glow=True)
        with g.S("mag"):
            g.octo((X, 12.2), 0.8, 1.5, 7.5, "lapis")
        g.mirror([7.2, 11.0, 2.0], [7.6, 11.6, 7.0], "copper")
        with g.R("x", -15, (X, 8.2, 8.7)):
            g.b([7.35, 4.8, 7.9], [8.65, 8.2, 9.5], "blk")
        g.b([7.4, 7.6, 9.5], [8.6, 10.6, 13.0], "dsteel")
        g.b([7.3, 7.4, 13.0], [8.7, 10.8, 13.5], "blk")
        g.b([7.5, 6.0, -1.0], [8.5, 8.2, 0.2], "blk")
        g.b([7.8, 7.0, 5.5], [8.2, 7.3, 7.9], "blk")
        return g.E
    if k == "harpoon":
        g.b([7.2, 8.4, 0.0], [8.8, 10.8, 9.0], "olive")
        g.octo((X, 9.7), 0.7, -7.0, 0.0, "dsteel")
        g.octo((X, 9.7), 0.85, -7.4, -6.6, "blk")
        with g.S("ammo"):
            g.b([7.85, 9.55, -10.5], [8.15, 9.85, -7.0], "steel")            # shaft
            g.b([7.6, 9.3, -11.6], [8.4, 10.1, -10.5], "steel", rot=("x", 45, (X, 9.7, -11.05)))
            g.mirror([7.3, 9.6, -10.6], [7.85, 9.8, -9.7], "steel", rot=None)
        g.b([7.95, 8.5, -7.0], [8.05, 8.6, 2.0], "white")                    # rope
        g.b([7.5, 7.0, 2.0], [8.5, 8.4, 5.0], "leather")                     # reel
        scope(g, dict(BASE), 10.8, 4.5, 4.0, 0.9)
        with g.R("x", -18, (X, 8.4, 8.4)):
            g.b([7.35, 5.0, 7.6], [8.65, 8.4, 9.2], "blk")
        g.b([7.3, 7.8, 9.0], [8.7, 10.6, 14.0], "olive", rot=("x", 5, (X, 10.6, 9.0)))
        g.b([7.8, 7.2, 5.4], [8.2, 7.5, 7.6], "blk")
        return g.E
    if k == "nailstorm":
        g.b([7.2, 8.4, -1.0], [8.8, 11.0, 9.0], "yellow")
        g.b([7.0, 8.2, -1.6], [9.0, 11.2, -1.0], "blk")
        g.b([7.55, 9.3, -4.0], [8.45, 10.1, -1.6], "steel")
        g.b([7.3, 9.0, -4.6], [8.7, 10.4, -4.0], "blk")
        g.mirror([7.4, 9.1, -4.7], [7.6, 10.3, -4.6], "red")
        with g.S("mag"):
            g.octo((7.0, 4.0), 1.7, 6.3, 9.7, "blk", ax="x")                  # nail drum
        g.b([7.45, 8.4, 3.2], [8.55, 8.6, 4.8], "blk")
        with g.S("mag"):
            g.b([9.7, 6.5, 3.5], [9.8, 7.5, 4.5], "steel")
        g.mirror([8.8, 10.0, 0.0], [8.84, 10.6, 8.0], "blk")
        with g.R("x", -18, (X, 8.4, 8.0)):
            g.b([7.35, 4.8, 7.2], [8.65, 8.4, 8.8], "blk")
        g.b([7.5, 7.4, 8.4], [8.5, 8.4, 12.0], "yellow")
        g.b([7.5, 10.2, 8.4], [8.5, 11.0, 12.0], "yellow")
        g.b([7.4, 7.4, 12.0], [8.6, 11.0, 12.5], "blk")
        return g.E
    return long_gun(w, SPEC.get(w.key, dict(sch="blk")))


def launcher(w):
    g = G()
    k = w.key
    if k == "jupiter":                                                        # RPG
        g.octo((X, 9.7), 1.0, -6.0, 12.0, "olive")
        g.octo((X, 9.7), 1.15, -6.4, -5.4, "dsteel")
        g.octo((X, 9.7), 1.25, 11.6, 13.0, "dsteel")
        with g.S("ammo"):
            g.octo((X, 9.7), 1.3, -10.0, -6.4, "gun")                         # warhead
            g.octo((X, 9.7), 0.8, -11.4, -10.0, "gun")
            g.octo((X, 9.7), 0.45, -12.0, -11.4, "gold")
            g.b([7.85, 9.55, -12.6], [8.15, 9.85, -12.0], "red")
        g.b([7.4, 6.3, 2.0], [8.6, 8.7, 3.2], "blk", rot=("x", -15, (X, 8.7, 2.6)))
        g.b([7.4, 6.3, -2.0], [8.6, 8.7, -0.8], "wood")
        g.b([7.8, 7.6, 0.6], [8.2, 7.9, 2.2], "blk")
        _OPT.add("side")
        g.b([6.0, 9.6, 1.0], [6.8, 11.2, 4.0], "blk")                        # side optic
        g.b([6.1, 10.0, 0.95], [6.7, 10.8, 1.0], "lblue", glow=True)
        g.b([7.6, 10.7, -2.0], [8.4, 11.3, 6.0], "wood")
        return g.E
    if k == "thunder":                                                        # revolver grenade launcher
        with g.S("cyl"):
            g.octo((X, 9.4), 2.0, 0.5, 5.5, "olive")
            for z in (1.0, 2.6, 4.2):
                g.mirror([10.0, 8.9, z], [10.05, 9.9, z + 0.9], "blk")
        g.octo((X, 9.7), 0.85, -6.0, 0.5, "dsteel")
        g.octo((X, 9.7), 1.0, -6.4, -5.6, "blk")
        g.b([7.5, 11.4, -4.0], [8.5, 11.8, 5.5], "blk")
        g.b([7.4, 11.8, 1.0], [8.6, 12.8, 3.0], "blk")
        g.b([7.6, 12.0, 0.95], [8.4, 12.6, 1.0], "red", glow=True)
        with g.R("x", -18, (X, 8.0, 7.2)):
            g.b([7.35, 4.6, 6.4], [8.65, 8.0, 8.0], "blk")
        g.b([7.4, 8.0, 5.5], [8.6, 10.6, 7.5], "dsteel")
        g.b([7.3, 7.6, 7.5], [8.7, 10.4, 13.5], "olive", rot=("x", 6, (X, 10.4, 7.5)))
        g.b([7.5, 6.0, -4.0], [8.5, 8.6, -3.0], "blk")
        return g.E
    if k in ("swarm", "hornet", "locust"):
        n = {"swarm": 2, "hornet": 3, "locust": 1}[k]
        body = {"swarm": "olive", "hornet": "yellow", "locust": "tan"}[k]
        if k == "swarm":
            g.b([6.0, 7.8, -4.0], [10.0, 11.8, 8.0], body)
            for x in (7.0, 9.0):
                for y in (8.8, 10.8):
                    g.b([x - 0.7, y - 0.7, -4.05], [x + 0.7, y + 0.7, -4.0], "blk")
                    with g.S("ammo"):
                        g.b([x - 0.3, y - 0.3, -4.1], [x + 0.3, y + 0.3, -4.05], "red")
            g.b([5.9, 7.7, 7.6], [10.1, 11.9, 8.3], "blk")
        elif k == "hornet":
            for i, (x, y) in enumerate(((7.0, 9.2), (9.0, 9.2), (8.0, 10.9))):
                g.octo((x, y), 0.85, -5.0, 8.0, body if i != 2 else "blk")
                with g.S("ammo"):
                    g.b([x - 0.4, y - 0.4, -5.05], [x + 0.4, y + 0.4, -5.0], "orange", glow=True)
            g.octo((X, 9.8), 1.9, 2.0, 3.0, "blk")
            g.octo((X, 9.8), 1.9, -3.0, -2.0, "blk")
        else:
            g.octo((X, 9.7), 0.8, -5.0, 10.0, body)
            for z in (-2.0, 1.0, 4.0):
                g.octo((X, 9.7), 0.9, z, z + 0.4, "blk")
            g.b([7.5, 8.0, -3.0], [8.5, 9.0, 3.6], "blk")                   # rail under the tube (grips hung in air)
            g.b([7.8, 10.4, 0.4], [8.2, 11.7, 2.6], "gray")                 # sight mount
            g.mirror([8.8, 9.0, 2.0], [9.8, 10.4, 6.0], "blk")              # side pods
            with g.S("ammo"):
                for zz in (2.4, 3.6, 4.8):
                    g.b([9.8, 9.2, zz], [9.9, 10.2, zz + 0.8], "red")
                    g.b([6.1, 9.2, zz], [6.2, 10.2, zz + 0.8], "red")
        g.b([7.5, 6.0, 2.0], [8.5, 8.0, 3.2], "blk", rot=("x", -15, (X, 8.0, 2.6)))
        g.b([7.5, 6.2, -2.5], [8.5, 8.0, -1.5], "blk")
        g.b([7.6, 11.8 if k == "swarm" else 11.6, 0.0], [8.4, 12.8 if k == "swarm" else 12.4, 3.0], "gray")
        g.b([7.7, 12.0 if k == "swarm" else 11.8, -0.05], [8.3, 12.6 if k == "swarm" else 12.2, 0.0], "lime", glow=True)
        return g.E
    if k == "sticky":
        g.octo((X, 9.7), 1.1, -6.0, 4.0, "green")
        g.octo((X, 9.7), 1.25, -6.4, -5.6, "blk")
        g.b([7.6, 9.3, -6.45], [8.4, 10.1, -6.4], "lime", glow=True)
        with g.S("mag"):
            g.octo((7.0, 3.0), 1.6, 6.4, 9.6, "lime", ax="x")                 # sticky drum
        g.b([7.4, 8.4, 2.4], [8.6, 8.8, 3.6], "blk")
        g.b([7.4, 8.6, 4.0], [8.6, 11.0, 9.0], "blk")
        with g.R("x", -18, (X, 8.6, 8.2)):
            g.b([7.35, 5.0, 7.4], [8.65, 8.6, 9.0], "blk")
        g.b([7.4, 7.6, 9.0], [8.6, 10.4, 14.0], "green", rot=("x", 6, (X, 10.4, 9.0)))
        g.b([7.6, 11.0, 1.0], [8.4, 11.8, 4.0], "gray")
        return g.E
    if k == "meteor":                                                         # mortar
        g.octo((X, 9.7), 1.3, -8.0, 9.0, "dsteel")
        g.octo((X, 9.7), 1.45, -8.5, -7.5, "blk")
        g.b([6.0, 6.8, 9.0], [10.0, 12.6, 10.0], "gun")                       # base plate
        g.b([5.6, 6.4, 10.0], [10.4, 13.0, 10.4], "dsteel")
        g.mirror([6.4, 7.0, 1.0], [6.8, 8.4, 3.0], "gun")
        g.b([7.4, 6.2, 1.0], [8.6, 8.4, 2.2], "blk")
        g.b([7.6, 11.0, 2.0], [8.4, 12.2, 5.0], "blk")
        g.b([8.4, 11.2, 2.0], [9.2, 12.0, 2.6], "red", glow=True)
        g.mirror([8.9, 10.0, -6.0], [9.0, 10.4, 8.0], "yellow")
        return g.E
    if k == "titanic":                                                        # thermobaric cannon
        g.octo((X, 9.7), 1.6, -7.0, 10.0, "red")
        g.octo((X, 9.7), 1.75, -7.5, -6.6, "blk")
        g.octo((X, 9.7), 1.75, 9.6, 11.0, "blk")
        for z in (-3.0, 2.0, 6.0):
            g.octo((X, 9.7), 1.7, z, z + 0.5, "yellow")
        g.b([7.6, 9.2, -7.55], [8.4, 10.2, -7.5], "orange", glow=True)
        g.b([7.4, 5.6, 2.0], [8.6, 8.4, 3.4], "blk", rot=("x", -15, (X, 8.4, 2.7)))
        g.b([7.4, 5.8, -2.5], [8.6, 8.4, -1.3], "blk")
        g.b([6.0, 10.0, 0.0], [6.5, 12.0, 4.0], "gray")
        g.b([7.6, 11.3, -4.0], [8.4, 12.2, 7.0], "dsteel")
        return g.E
    # 2026-12-17 (user report: these launchers looked like sniper / assault rifles — they fell through to long_gun)
    if k == "comet":                                                          # twin-tube rocket launcher, 2 rockets
        for x in (7.0, 9.0):
            g.octo((x, 9.7), 0.95, -7.0, 10.0, "lgray")
            g.octo((x, 9.7), 1.1, -7.4, -6.6, "blk")
            g.octo((x, 9.7), 1.1, 9.6, 10.6, "blk")
            g.octo((x, 9.7), 1.0, 4.0, 4.6, "yellow")
            with g.S("ammo"):
                g.octo((x, 9.7), 0.7, -9.4, -7.4, "white")
                g.octo((x, 9.7), 0.4, -10.2, -9.4, "red")
        g.b([7.3, 8.3, -3.0], [8.7, 8.9, 7.0], "dsteel")                      # spine under the tubes
        g.b([7.4, 5.9, 2.0], [8.6, 8.4, 3.2], "blk", rot=("x", -15, (X, 8.4, 2.6)))
        g.b([7.5, 6.2, -2.5], [8.5, 8.3, -1.4], "blk")
        g.b([7.8, 7.4, 0.4], [8.2, 7.7, 2.0], "blk")
        _OPT.add("big")       # same zoom as before (3.5x)
        g.b([5.2, 9.9, 0.5], [6.1, 11.4, 3.5], "blk")                         # side optic
        g.b([5.3, 10.2, 0.45], [6.0, 11.1, 0.5], "lblue", glow=True)
        return g.E
    if k == "rumbler":                                                        # box-fed grenade launcher, 6 rounds
        g.octo((X, 9.7), 1.25, -6.0, 1.0, "dsteel")
        g.octo((X, 9.7), 1.4, -6.4, -5.6, "blk")
        g.octo((X, 9.7), 1.35, -2.0, -1.4, "blk")
        g.b([7.2, 8.0, 1.0], [8.8, 11.2, 9.0], "mud")                         # receiver
        g.b([7.4, 11.2, 1.6], [8.6, 11.5, 8.4], "blk")                        # top rail
        _OPT.add("dot")
        g.b([7.5, 11.5, 3.0], [8.5, 12.6, 5.2], "blk")                        # sight
        g.b([7.6, 11.8, 2.95], [8.4, 12.4, 3.0], "red", glow=True)
        with g.S("mag"):
            g.b([7.0, 4.2, 1.6], [9.0, 8.0, 4.4], "olive")
            g.b([6.95, 4.0, 1.5], [9.05, 4.3, 4.5], "blk")
            g.mirror([9.0, 5.0, 2.0], [9.05, 7.4, 4.0], "yellow")
        with g.R("x", -18, (X, 8.0, 6.6)):
            g.b([7.35, 4.6, 5.8], [8.65, 8.0, 7.4], "blk")
        g.b([7.8, 7.0, 4.6], [8.2, 7.3, 5.9], "blk")
        g.b([7.4, 7.4, 9.0], [8.6, 10.8, 13.0], "mud")                        # stock
        g.b([7.3, 7.2, 13.0], [8.7, 11.0, 13.5], "blk")
        g.b([7.5, 6.4, -3.8], [8.5, 8.5, -2.8], "blk")                        # fore grip
        return g.E
    if k == "novarl":                                                         # bazooka: fat tube, flared rear, 1 rocket
        g.octo((X, 9.7), 1.2, -8.0, 11.0, "olive")
        g.octo((X, 9.7), 1.35, -8.4, -7.6, "dsteel")
        g.octo((X, 9.7), 1.6, 11.0, 13.0, "dsteel")                           # flared rear
        g.octo((X, 9.7), 1.25, -1.0, -0.4, "yellow")
        g.octo((X, 9.7), 1.25, 6.0, 6.6, "yellow")
        g.b([7.4, 5.8, 1.0], [8.6, 8.6, 2.2], "wood", rot=("x", -12, (X, 8.6, 1.6)))
        g.b([7.4, 5.8, -4.6], [8.6, 8.6, -3.4], "wood")
        g.b([7.8, 7.4, -0.6], [8.2, 7.7, 1.0], "blk")
        g.b([7.2, 7.4, 5.0], [8.8, 8.6, 9.0], "leather")                      # shoulder rest
        _OPT.add("big")
        g.b([7.85, 10.9, -6.5], [8.15, 12.4, -6.1], "dsteel")                 # folding frame sight
        g.b([7.6, 12.0, -6.5], [8.4, 12.4, -6.1], "dsteel")
        g.b([7.85, 10.9, 2.0], [8.15, 12.0, 2.4], "dsteel")
        return g.E
    if k == "mortar":                                                         # stubby launcher, top hopper, 4 rounds
        g.octo((X, 9.7), 1.5, -5.0, 2.0, "gun")
        g.octo((X, 9.7), 1.65, -5.4, -4.6, "orange")
        g.b([7.2, 8.0, 2.0], [8.8, 11.0, 8.0], "dsteel")                      # receiver
        with g.S("mag"):
            g.b([7.0, 11.0, -1.0], [9.0, 13.8, 3.4], "orange")               # top hopper
            g.b([6.95, 13.8, -1.1], [9.05, 14.1, 3.5], "blk")
        with g.R("x", -18, (X, 8.0, 5.0)):
            g.b([7.35, 4.6, 4.2], [8.65, 8.0, 5.8], "blk")
        g.b([7.8, 7.0, 3.0], [8.2, 7.3, 4.4], "blk")
        g.mirror([7.2, 8.2, 8.0], [7.4, 8.5, 13.0], "dsteel")                 # wire stock
        g.b([7.2, 7.0, 12.7], [8.8, 9.6, 13.1], "dsteel")
        _OPT.add("dot")
        g.b([7.6, 11.0, 4.0], [8.4, 11.9, 7.0], "blk")                        # sight
        g.b([7.7, 11.2, 3.95], [8.3, 11.7, 4.0], "lime", glow=True)
        g.b([7.5, 6.6, -3.0], [8.5, 8.3, -2.0], "blk")
        return g.E
    if k == "drummer":                                                        # revolving drum grenade launcher, 6 rounds
        with g.S("cyl"):
            g.octo((X, 9.2), 2.4, 0.5, 5.5, "tan")
            for z in (1.0, 2.6, 4.2):
                g.mirror([10.4, 8.7, z], [10.45, 9.7, z + 0.9], "blk")
        g.octo((X, 9.7), 1.1, -5.0, 0.5, "dsteel")
        g.octo((X, 9.7), 1.25, -5.4, -4.6, "blk")
        g.b([7.4, 11.6, -4.5], [8.6, 12.0, 6.0], "blk")                       # top strap + rail
        _OPT.add("dot")
        g.b([7.5, 12.0, 1.0], [8.5, 13.0, 3.2], "blk")
        g.b([7.6, 12.2, 0.95], [8.4, 12.8, 1.0], "lime", glow=True)
        g.b([7.4, 7.6, 5.5], [8.6, 11.6, 7.2], "dsteel")                      # frame
        with g.R("x", -18, (X, 7.6, 7.0)):
            g.b([7.35, 4.2, 6.2], [8.65, 7.6, 7.8], "blk")
        g.mirror([7.3, 9.6, 7.2], [7.5, 10.0, 12.6], "dsteel")                # skeleton stock
        g.b([7.3, 7.0, 12.4], [8.7, 10.4, 13.0], "blk")
        g.b([7.5, 6.2, -3.6], [8.5, 8.6, -2.6], "blk")                        # vertical fore grip
        return g.E
    if k == "lancet":                                                         # slim muzzle-loaded rocket tube, 1 rocket
        g.octo((X, 9.7), 0.9, -9.0, 11.0, "white")
        g.octo((X, 9.7), 1.05, -9.4, -8.6, "red")
        g.octo((X, 9.7), 1.05, 10.6, 11.6, "lgray")
        g.octo((X, 9.7), 0.95, 2.0, 2.4, "red")
        g.b([7.5, 6.0, 2.6], [8.5, 8.8, 3.6], "gray", rot=("x", -15, (X, 8.8, 3.1)))
        g.b([7.5, 6.4, -3.0], [8.5, 8.8, -2.0], "gray")
        g.b([7.8, 7.6, 1.2], [8.2, 7.9, 2.6], "gray")
        _OPT.add("big")       # same zoom as before (3.5x)
        g.b([6.0, 10.0, -1.0], [7.1, 11.6, 2.0], "gray")                      # side optic
        g.b([6.1, 10.3, -1.05], [7.0, 11.3, -1.0], "lblue", glow=True)
        g.b([7.6, 10.6, 5.0], [8.4, 11.0, 8.0], "blk")                        # carry strap mount
        return g.E
    return long_gun(w, SPEC.get(w.key, dict(sch="od")))


def melee(w):
    g = G()
    k = w.key
    if k == "knife":
        g.b([7.45, 7.45, 11.0], [8.55, 8.75, 16.5], "blk")
        for z in (12.0, 13.4, 14.8):
            g.mirror([8.55, 7.6, z], [8.6, 8.6, z + 0.5], "gun")
        g.b([7.2, 7.1, 10.4], [8.8, 9.1, 11.0], "dsteel")
        g.b([7.85, 7.6, 3.5], [8.15, 9.4, 10.4], "steel")
        g.b([7.85, 7.6, 2.0], [8.15, 8.9, 3.6], "steel", rot=("x", 28, (X, 7.6, 3.5)))
        g.b([7.8, 9.0, 5.5], [8.2, 9.4, 10.4], "gun")
        g.b([7.45, 7.45, 16.5], [8.55, 8.75, 17.0], "dsteel")
        return g.E
    if k == "katana":
        g.b([7.45, 7.5, 11.0], [8.55, 8.7, 18.0], "blk")
        for z in [11.4 + i * 1.1 for i in range(6)]:
            g.b([7.4, 7.45, z], [8.6, 8.75, z + 0.45], "white")
        g.octo((X, 8.1), 1.3, 10.4, 10.9, "gold")
        g.b([7.6, 7.65, 9.8], [8.4, 8.55, 10.4], "gold")
        with g.R("x", 3, (X, 8.0, 9.8)):
            g.b([7.88, 7.55, 1.0], [8.12, 8.7, 9.8], "steel")
            g.b([7.88, 8.5, 1.0], [8.13, 8.7, 9.8], "white")
        with g.R("x", 10, (X, 8.0, 1.2)):
            g.b([7.88, 7.6, -3.8], [8.12, 8.65, 1.2], "steel")
            g.b([7.88, 7.65, -4.6], [8.12, 8.3, -3.7], "steel")
        return g.E
    if k == "warhammer":
        g.b([7.5, 7.5, -2.0], [8.5, 8.5, 18.0], "wood")
        for z in (12.0, 13.5, 15.0, 16.5):
            g.b([7.4, 7.4, z], [8.6, 8.6, z + 0.8], "leather")
        g.b([5.6, 5.6, -6.5], [10.4, 10.4, -1.5], "dsteel")
        g.b([5.4, 5.4, -6.8], [10.6, 10.6, -6.4], "steel")
        g.b([5.4, 5.4, -1.6], [10.6, 10.6, -1.2], "steel")
        g.b([7.2, 10.4, -5.2], [8.8, 13.5, -2.8], "dsteel")
        g.b([7.6, 13.5, -4.6], [8.4, 14.5, -3.4], "steel")
        g.b([7.3, 7.3, 18.0], [8.7, 8.7, 18.6], "dsteel")
        return g.E
    if k == "reaper":
        g.b([7.6, 7.6, -8.0], [8.4, 8.4, 18.0], "wood")
        g.b([7.5, 7.5, 6.0], [8.5, 8.5, 7.0], "dsteel")
        g.b([7.5, 7.5, 13.0], [8.5, 8.5, 14.0], "dsteel")
        g.b([7.3, 7.3, -8.8], [8.7, 9.0, -7.0], "dsteel")
        g.b([7.7, 9.0, -8.6], [8.3, 11.6, -7.4], "dsteel", rot=("x", 15, (X, 9.0, -8.0)))
        with g.R("x", 10, (X, 12.2, -8.6)):
            g.b([7.85, 11.0, -8.6], [8.15, 12.6, 2.0], "steel")
            g.b([7.86, 10.7, -6.0], [8.14, 11.05, 2.6], "white")
            g.b([7.85, 11.5, 2.0], [8.15, 12.3, 3.6], "steel")
        g.b([7.8, 7.2, -8.4], [8.2, 7.6, -7.4], "red", glow=True)
        return g.E
    if k == "ripper":                                                         # chainsaw
        g.b([6.6, 6.6, 4.0], [9.4, 11.0, 11.5], "orange")
        g.b([6.5, 7.6, 5.0], [9.5, 10.0, 10.0], "blk")
        g.mirror([9.5, 8.0, 5.5], [9.55, 9.6, 9.5], "gray")
        g.b([7.7, 7.6, -9.0], [8.3, 10.6, 4.0], "steel")
        g.b([7.6, 7.4, -9.0], [8.4, 7.65, 4.0], "blk")
        g.b([7.6, 10.55, -9.0], [8.4, 10.8, 4.0], "blk")
        g.b([7.6, 7.4, -9.6], [8.4, 10.8, -9.0], "blk")
        g.b([7.4, 11.0, 6.0], [8.6, 11.4, 11.0], "blk")                      # top handle
        g.b([7.4, 11.0, 6.0], [8.6, 13.0, 6.5], "blk")
        g.b([7.4, 12.6, 6.0], [8.6, 13.0, 11.0], "blk")
        g.b([7.4, 11.4, 10.5], [8.6, 12.6, 11.0], "blk")                     # 2026-12-26: closed loop
        g.b([7.6, 9.0, 11.5], [8.4, 9.8, 15.4], "blk")
        return g.E
    if k == "slugbat":
        g.b([7.4, 7.4, -8.0], [8.6, 8.6, 10.0], "lwood", rot=None)
        g.b([7.1, 7.1, -8.0], [8.9, 8.9, 2.0], "lwood")
        g.b([7.6, 7.6, 10.0], [8.4, 8.4, 17.0], "lwood")
        for z in (11.0, 12.0, 13.0, 14.0, 15.0):
            g.b([7.5, 7.5, z], [8.5, 8.5, z + 0.5], "blk")
        g.b([7.3, 7.3, 17.0], [8.7, 8.7, 17.6], "lwood")
        for z in (-6.5, -4.0, -1.5):
            g.b([6.6, 7.9, z], [9.4, 8.1, z + 0.2], "steel")
            g.b([7.9, 6.6, z + 0.8], [8.1, 9.4, z + 1.0], "steel")
        return g.E
    if k == "machete":
        g.b([7.45, 7.45, 11.0], [8.55, 8.75, 16.5], "olive")
        g.b([7.4, 7.0, 10.6], [8.6, 9.2, 11.0], "blk")
        g.b([7.87, 7.4, -1.5], [8.13, 9.8, 10.6], "steel")
        g.b([7.87, 7.4, -3.0], [8.13, 9.0, -1.4], "steel", rot=("x", 20, (X, 7.4, -1.5)))
        g.b([7.86, 9.6, 0.0], [8.14, 9.85, 10.6], "gun")
        return g.E
    if k == "eblade":
        g.b([7.35, 7.35, 11.0], [8.65, 8.85, 17.0], "white")
        g.mirror([8.65, 7.6, 12.0], [8.7, 8.6, 16.0], "cyan", glow=True)
        g.b([7.1, 7.1, 10.3], [8.9, 9.1, 11.0], "lgray")
        g.b([7.7, 7.5, -4.0], [8.3, 9.0, 10.3], "lblue", glow=True)
        g.b([7.8, 7.6, -5.0], [8.2, 8.8, -4.0], "lblue", glow=True)
        g.b([7.6, 7.4, 0.0], [8.4, 9.1, 10.3], "cyan", glow=True)
        return g.E
    if k == "baxe":
        g.b([7.5, 7.5, -4.0], [8.5, 8.5, 17.0], "wood")
        for z in (13.0, 14.2, 15.4):
            g.b([7.4, 7.4, z], [8.6, 8.6, z + 0.6], "blk")
        g.b([7.3, 7.3, -4.8], [8.7, 8.7, -3.0], "dsteel")
        g.b([7.7, 8.5, -5.5], [8.3, 12.0, -1.0], "steel")
        g.b([7.75, 12.0, -6.5], [8.25, 14.0, 0.0], "steel")
        g.b([7.76, 13.6, -6.6], [8.24, 14.2, 0.1], "white")
        g.b([7.7, 5.0, -4.0], [8.3, 7.5, -2.0], "steel", rot=("x", -15, (X, 7.5, -3.0)))
        return g.E
    if k == "rapier":
        g.b([7.5, 7.5, 11.0], [8.5, 8.7, 16.5], "rwood")
        g.b([7.4, 7.4, 16.5], [8.6, 8.8, 17.1], "gold")
        g.b([6.6, 6.6, 10.6], [9.4, 9.6, 11.0], "gold")
        g.b([6.0, 7.9, 10.6], [10.0, 8.3, 11.0], "gold")
        # 2026-12-26: knuckle bow on the finger side (it went through the forearm below the handle)
        g.b([5.9, 7.9, 11.0], [6.2, 8.3, 16.9], "gold")
        g.b([5.9, 7.9, 16.6], [7.4, 8.3, 16.9], "gold")
        g.b([7.9, 7.85, -8.0], [8.1, 8.35, 10.6], "steel")
        g.b([7.92, 7.95, -9.0], [8.08, 8.25, -8.0], "white")
        return g.E
    if k == "halfmoon":                                                     # glaive: long pole, curved blade
        g.b([7.6, 7.6, 2.0], [8.4, 8.4, 22.0], "rwood")
        g.b([7.5, 7.5, 21.6], [8.5, 8.5, 22.4], "gold")
        g.b([7.85, 7.2, -6.0], [8.15, 9.6, 2.0], "steel")
        g.b([7.85, 9.4, -6.5], [8.15, 10.6, -1.0], "steel", rot=("x", 22, (X, 9.6, -3.0)))
        g.b([7.9, 6.9, -5.0], [8.1, 7.3, 1.5], "white")
        g.b([7.4, 7.4, 1.6], [8.6, 8.6, 2.4], "gold")
        return g.E
    if k == "talon":                                                        # twin daggers: two short blades
        g.b([6.0, 7.2, 10.5], [10.0, 9.0, 11.0], "red")                     # shared guard (2026-12-17: one blade floated)
        g.b([7.45, 7.5, 11.0], [8.55, 8.7, 15.0], "blk")                     # one handle between the blades
        g.b([7.35, 7.4, 15.0], [8.65, 8.8, 15.5], "red")
        for dx in (-1.25, 1.25):
            g.b([7.88 + dx, 7.7, 4.0], [8.12 + dx, 8.8, 10.5], "steel")
            g.b([7.88 + dx, 7.9, 3.2], [8.12 + dx, 8.5, 4.0], "white")
        return g.E
    if k == "crusher":                                                      # great hammer: big block head
        g.b([7.55, 7.55, 4.0], [8.45, 8.45, 20.0], "dsteel")
        g.b([7.4, 7.4, 17.0], [8.6, 8.6, 20.5], "blk")
        g.b([5.4, 5.6, -2.0], [10.6, 10.4, 4.0], "gun")
        g.b([5.2, 5.4, -2.4], [10.8, 10.6, -1.8], "steel")
        g.b([5.2, 5.4, 3.6], [10.8, 10.6, 4.2], "steel")
        g.b([7.5, 10.4, -1.0], [8.5, 11.2, 3.0], "orange", glow=True)
        return g.E
    if k == "spear":                                                        # spear: long shaft, leaf tip
        g.b([7.65, 7.65, -2.0], [8.35, 8.35, 24.0], "owood")
        g.b([7.5, 7.5, 23.5], [8.5, 8.5, 24.3], "dsteel")
        g.b([7.4, 7.4, -2.6], [8.6, 8.6, -1.8], "dsteel")
        g.b([7.85, 7.2, -8.0], [8.15, 8.8, -2.6], "steel")
        g.b([7.88, 7.6, -9.4], [8.12, 8.4, -8.0], "white")
        g.b([7.6, 7.6, 9.0], [8.4, 8.4, 11.0], "red")
        return g.E
    # 2026-12-24 night special weapons (weapons SPEC_RANGE)
    if k == "briefcase":                              # a hard briefcase held by its handle
        # 2026-12-26: the handle wide and high enough for a hand
        g.b([7.6, 8.4, 10.3], [8.4, 9.2, 14.2], "blk")                       # grip
        g.b([7.65, 7.0, 10.3], [8.35, 8.4, 10.8], "dsteel")
        g.b([7.65, 7.0, 13.7], [8.35, 8.4, 14.2], "dsteel")
        g.b([6.6, 0.0, 6.0], [9.4, 7.0, 18.5], "leather")                     # case
        g.b([6.5, 3.3, 5.9], [9.5, 3.7, 18.6], "dsteel")                       # seam
        for z in (8.0, 16.0):
            g.b([6.45, 5.6, z], [9.55, 6.6, z + 1.0], "gold")                  # latches
        g.b([6.55, -0.1, 5.9], [9.45, 0.4, 18.6], "blk")
        return g.E
    if k == "skillet":                                # 2026-12-25: a round cast-iron pan facing the eye on a long handle
        # (axis-aligned rows only: a rotated octagon inside another rotation lost one of its rotations -> a cross)
        import math as _m
        cy, R5, R4 = 13.6, 5.0, 4.1
        for i in range(10):                           # stepped disc, 1 px rows
            y0 = cy - R5 + i
            dy = abs(y0 + 0.5 - cy)
            w5 = _m.sqrt(max(R5 * R5 - dy * dy, 0.0))
            g.b([X - w5, y0, -0.7], [X + w5, y0 + 1, 0.0], "gun")                       # base / bottom
            w4 = _m.sqrt(max(R4 * R4 - dy * dy, 0.0))
            if w4 > 0.3:
                g.b([X - w4, y0, 0.0], [X + w4, y0 + 1, 0.15], "gray")                   # cooking surface (lighter)
                g.b([X - w5, y0, 0.0], [X - w4, y0 + 1, 0.6], "blk")                     # rim, left / right
                g.b([X + w4, y0, 0.0], [X + w5, y0 + 1, 0.6], "blk")
            else:
                g.b([X - w5, y0, 0.0], [X + w5, y0 + 1, 0.6], "blk")                     # rim, top / bottom rows
        g.b([X - 0.55, cy - R5 - 0.9, 0.2], [X + 0.55, cy - R5 + 0.3, 14.0], "blk")       # handle
        g.b([X - 0.65, cy - R5 - 1.0, 0.2], [X + 0.65, cy - R5 + 0.4, 1.6], "dsteel")     # rivet plate
        g.b([X - 0.65, cy - R5 - 1.0, 12.6], [X + 0.65, cy - R5 + 0.4, 14.6], "dsteel")   # hanging-loop end
        g.b([X - 0.66, cy - R5 - 0.5, 13.3], [X + 0.66, cy - R5 - 0.1, 13.9], "blk")
        return g.E
    if k == "crowbar":                                # a red pry bar with a hooked end
        g.b([7.6, 7.6, -1.0], [8.4, 8.4, 18.0], "red")
        g.b([7.55, 7.55, 13.0], [8.45, 8.45, 18.0], "blk")                    # grip tape
        g.b([7.6, 7.6, -3.6], [8.4, 10.6, -1.0], "red", rot=("x", -25, (X, 8.0, -1.0)))
        g.b([7.65, 10.0, -4.4], [8.35, 10.6, -3.0], "steel", rot=("x", -25, (X, 8.0, -1.0)))
        g.b([7.65, 7.3, 18.0], [8.35, 8.0, 19.2], "steel")
        return g.E
    g.b([7.4, 7.4, 11.0], [8.6, 8.8, 18.0], "blk")
    g.b([7.8, 7.6, 2.0], [8.2, 9.2, 10.2], "steel")
    return g.E


def weapon_model(w):
    if w.cls == "melee":
        E = melee(w)
    elif w.cls == "launcher":
        E = launcher(w)
    elif w.cls == "special":
        E = special(w)
    elif w.cls == "pistol":
        E = pistol(w, SPEC.get(w.key, {}))
    else:
        E = long_gun(w, SPEC.get(w.key, {}))
    return fit(attach(E))
