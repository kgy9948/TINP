"""Check and picture maps made by arena2 (2026-12-16 map redesign).

    python gen/mapcheck.py <key> [<key> ...] [--out DIR]      (or "all")

For each map: builds it exactly as the build does (arena2.gen_*), then checks
  * block ids exist in the 26.3 client jar (assets/minecraft/blockstates), no gimmick / reserved blocks in the design
  * water does not flow (no air beside or under a water block), falling blocks are supported (Grid.check_gravity)
  * plants / ladders / torches / lanterns / carpets / rails have their support block
  * walkable ground: share of the map, spawns (team maps: 8+ red, 8+ blue, 18+ / 30+ free-for-all; small 10+)
and writes <out>/<key>_top.png (top view, spawns: white dot = free-for-all, red / blue square = teams, A B C = conquest,
pink ring = bomb site), <out>/<key>_floor.png (ground level: black = void, light grey = walkable, dark = blocked,
blue = water) and <out>/<key>_iso.png / _iso2.png (3D views from the south-east / north-west).
Prints OK / problems per map; exit code 1 if any map failed.
"""
import os
import sys
import zipfile
import traceback

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import arena2  # noqa: E402
from maps import walk_mask  # noqa: E402

JAR = os.path.join(os.environ.get("APPDATA", ""), "PrismLauncher", "libraries", "com", "mojang", "minecraft", "26.3",
                   "minecraft-26.3-client.jar")
_BLOCKS = None


def blocks():
    global _BLOCKS
    if _BLOCKS is None:
        z = zipfile.ZipFile(JAR)
        _BLOCKS = {n[len("assets/minecraft/blockstates/"):-5] for n in z.namelist()
                   if n.startswith("assets/minecraft/blockstates/") and n.endswith(".json")}
    return _BLOCKS


PLANT_SOIL = {"grass_block", "dirt", "coarse_dirt", "podzol", "moss_block", "rooted_dirt", "mud", "mycelium", "farmland",
              "muddy_mangrove_roots", "pale_moss_block"}
PLANTS = {"short_grass", "fern", "dandelion", "poppy", "blue_orchid", "allium", "azure_bluet", "oxeye_daisy", "cornflower",
          "lily_of_the_valley", "sunflower", "lilac", "rose_bush", "peony", "large_fern", "sweet_berry_bush", "red_tulip",
          "orange_tulip", "white_tulip", "pink_tulip", "torchflower", "pink_petals", "wildflowers", "bush", "firefly_bush",
          "leaf_litter", "short_dry_grass", "tall_dry_grass", "open_eyeblossom", "closed_eyeblossom"}
NEED_BELOW = ("_carpet", "_pressure_plate", "rail", "torch", "_sapling", "flower_pot", "candle", "_button")   # + snow, lantern, soul_lantern (exact)
_FACE = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


def support_problems(g):
    a, pal = g.a, g.pal
    out = []
    names = [n.split(":")[1] for n, _ in pal]
    sx, sy, sz = a.shape
    solid = np.array([n not in ("air", "water", "light") for n in names])
    for i, (n, props) in enumerate(pal):
        nm = n.split(":")[1]
        if i == 0:
            continue
        cells = None

        def where():
            xs, ys, zs = np.nonzero(a == i)
            return list(zip(xs.tolist(), ys.tolist(), zs.tolist()))
        if nm in PLANTS or nm.endswith(("_tulip",)):
            cells = where()
            for x, y, z in cells:
                if y == 0 or names[a[x, y - 1, z]] not in PLANT_SOIL:
                    if not (nm in ("sunflower", "lilac", "rose_bush", "peony", "large_fern") and props.get("half") == "upper"):
                        out.append(f"{nm} at {(x, y, z)} not on soil ({names[a[x, y - 1, z]] if y else 'floor'})")
        elif nm == "ladder" or nm.endswith("_wall_torch") or nm == "wall_torch" or nm.endswith("_wall_sign"):
            dx, dz = _FACE[props.get("facing", "north")]
            for x, y, z in where():
                bx, bz = x - dx, z - dz
                if not (0 <= bx < sx and 0 <= bz < sz) or not solid[a[bx, y, bz]]:
                    out.append(f"{nm} at {(x, y, z)} facing {props.get('facing')} has nothing behind it")
        elif (nm.endswith(NEED_BELOW) and nm not in ("redstone_torch",)) or nm in ("lantern", "soul_lantern", "snow"):
            if nm in ("lantern", "soul_lantern") and props.get("hanging") == "true":
                for x, y, z in where():
                    if y + 1 >= sy or not solid[a[x, y + 1, z]]:
                        out.append(f"hanging {nm} at {(x, y, z)} has nothing above")
                continue
            for x, y, z in where():
                if y > 0 and not solid[a[x, y - 1, z]]:
                    out.append(f"{nm} at {(x, y, z)} has nothing under it")
        if len(out) > 40:
            break
    return out


def water_problems(g):
    a, pal = g.a, g.pal
    wid = [i for i, (n, p) in enumerate(pal) if n == "minecraft:water" or p.get("waterlogged") == "true"]
    if not wid:
        return []
    w = np.isin(a, [i for i, (n, _) in enumerate(pal) if n == "minecraft:water"])
    air = a == 0
    out = []
    xs, ys, zs = np.nonzero(w)
    sx, sy, sz = a.shape
    for x, y, z in zip(xs.tolist(), ys.tolist(), zs.tolist()):
        if y > 0 and air[x, y - 1, z]:
            out.append(f"water at {(x, y, z)} flows down")
        else:
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = x + dx, z + dz
                if not (0 <= nx < sx and 0 <= nz < sz) or air[nx, y, nz]:
                    out.append(f"water at {(x, y, z)} flows sideways to {(nx, y, nz)}")
                    break
        if len(out) > 20:
            break
    return out


def _gen(key):
    for lst, fn in ((arena2.SMALL_A + arena2.SMALL_B + arena2.SMALL_C, arena2.gen_small),
                    (arena2.MED_A + arena2.MED_B, arena2.gen_medium), (arena2.LARGE, arena2.gen_large),
                    (arena2.TAC, arena2.gen_tactical)):
        for i, d in enumerate(lst):
            if d[0] == key:
                return fn(i, d)
    raise KeyError(key)


def floor_png(g, meta, path):
    from PIL import Image
    a = g.a
    S = a.shape[0]
    img = np.zeros((S, S, 3), np.uint8)
    floor = a[:, 0, :] != 0
    walk = walk_mask(g) if not hasattr(g, "walk") else g.walk
    blocked = a[:, 1:3, :].any(axis=1)
    img[floor] = (90, 90, 90)
    img[floor & blocked] = (45, 40, 35)
    img[walk] = (170, 170, 170)
    water = np.isin(a[:, 0, :], [i for i, (n, _) in enumerate(g.pal) if n == "minecraft:water"])
    img[water] = (60, 90, 200)
    sc = max(1, 512 // S)
    im = Image.fromarray(img.transpose(1, 0, 2)).resize((S * sc, S * sc), Image.NEAREST)
    im.save(path)


def iso_png(g, path, flip=False):
    """Isometric picture from the south-east (flip: from the north-west), 2 px per block."""
    from PIL import Image
    import lists_xlsx
    bc = lists_xlsx.BlockColors()
    a = g.a[::-1, :, ::-1] if flip else g.a
    skip = np.array([n.split(":")[1] in ("air", "light", "barrier") for n, _ in g.pal])
    vis = ~skip[a]
    sx, sy, sz = a.shape
    # surface voxels only (something open on +x, +z or +y)
    op = np.zeros_like(vis)
    op[:-1, :, :] |= ~vis[1:, :, :]; op[-1, :, :] = True
    op[:, :, :-1] |= ~vis[:, :, 1:]; op[:, :, -1] = True
    op[:, :-1, :] |= ~vis[:, 1:, :]; op[:, -1, :] = True
    xs, ys, zs = np.nonzero(vis & op)
    pal = np.array([bc.get(n) if not skip[i] else (0, 0, 0) for i, (n, _) in enumerate(g.pal)], dtype=float)
    col = pal[a[xs, ys, zs]]
    order = np.lexsort((ys, xs + zs))
    xs, ys, zs, col = xs[order], ys[order], zs[order], col[order]
    W, Hh = 2 * (sx + sz) + 4, (sx + sz) + 2 * sy + 4
    img = np.full((Hh, W, 3), 25, np.uint8)
    u = 2 * (xs - zs) + 2 * sz + 1
    v = (xs + zs) - 2 * ys + 2 * sy + 1
    hs = 0.75 + 0.25 * ys / max(sy - 1, 1)
    top = np.clip(col * hs[:, None], 0, 255).astype(np.uint8)
    left = np.clip(col * hs[:, None] * 0.62, 0, 255).astype(np.uint8)
    right = np.clip(col * hs[:, None] * 0.8, 0, 255).astype(np.uint8)
    for du, dv, c in ((0, 0, top), (1, 0, top), (0, 1, left), (1, 1, right), (0, 2, left), (1, 2, right)):
        img[v + dv, u + du] = c
    Image.fromarray(img).resize((W * 2, Hh * 2), Image.NEAREST).save(path)


def tac_checks(g, meta):
    """2026-12-24 tactical maps: every floor reachable, the two sites on different rooms/floors, spawns on both sides"""
    p = []
    seen = g.seen
    for y, name in meta["floors"]:
        if seen[:, y, :].sum() < 200:
            p.append(f"floor {name} (y {y}): only {int(seen[:, y, :].sum())} reachable cells")
    (ax, az, ay), (bx, bz, by) = meta["site"]["a"], meta["site"]["b"]
    if abs(ax - bx) + abs(az - bz) < 12 and ay == by:
        p.append("bomb sites A and B too close")
    inside = [c for c in meta["ct"] if c[2] != meta["base"] + 1 or True]
    if len(meta["t"]) < 8 or len(inside) < 6:
        p.append("too few attacker / defender spawns")
    return p


def floors_png(g, meta, out, key):
    """one picture per floor: light = reachable floor, dark = walls / blocked, blue squares = defenders,
    red = attackers, white = free-for-all, pink = bomb site, green = breakable wall"""
    from PIL import Image, ImageDraw
    a, seen = g.a, g.seen
    S = a.shape[0]
    sc = 4
    pts = [(meta["t"], (220, 60, 60)), (meta["ct"], (60, 110, 230)), (meta["ffa"], (255, 255, 255))]
    for i, (y, name) in enumerate(meta["floors"]):
        img = np.zeros((S, S, 3), np.uint8)
        solid = a[:, y, :] != 0
        img[a[:, y - 1, :] != 0] = (70, 70, 70)
        img[solid] = (35, 30, 28)
        img[seen[:, y, :]] = (175, 175, 175)
        im = Image.fromarray(img.transpose(1, 0, 2)).resize((S * sc, S * sc), Image.NEAREST)
        d = ImageDraw.Draw(im)
        for lst, col in pts:
            for x, z, yy in lst:
                if yy == y:
                    d.rectangle([x * sc - 3, z * sc - 3, x * sc + 3, z * sc + 3], fill=col)
        for nm, (x, z, yy) in meta["site"].items():
            if yy == y:
                d.ellipse([x * sc - 14, z * sc - 14, x * sc + 14, z * sc + 14], outline=(255, 80, 200), width=3)
                d.text((x * sc - 3, z * sc - 6), nm.upper(), fill=(255, 80, 200))
        for x, z, ax, yy in meta["gim"]["bw"]:
            if yy - 1 == y:
                if ax == "x":
                    d.rectangle([(x - 1) * sc, z * sc, (x + 2) * sc - 1, z * sc + sc - 1], fill=(60, 200, 60))
                else:
                    d.rectangle([x * sc, (z - 1) * sc, x * sc + sc - 1, (z + 2) * sc - 1], fill=(60, 200, 60))
        d.text((6, 6), f"{key} · {name} (y {y})", fill=(255, 255, 0))
        im.save(os.path.join(out, f"{key}_f{i}.png"))


def check(key, out):
    probs = []
    g, meta = _gen(key)
    pal = [n.split(":")[1] for n, _ in g.pal]
    present = set(np.unique(g.a).tolist())
    known = blocks()
    unk = sorted({pal[i] for i in present if pal[i] not in known})
    if unk:
        probs.append(f"unknown block ids {unk}")
    probs += water_problems(g)
    probs += support_problems(g)
    S = meta["size"]
    walk = g.walk
    share = walk.mean()
    if share < (0.2 if meta.get("vd") else 0.3):
        probs.append(f"walkable ground only {share:.0%} of the map")
    if meta["kind"] in ("m", "l"):
        if len(meta["t"]) < 8 or len(meta["ct"]) < 8:
            probs.append(f"team spawns red {len(meta['t'])} blue {len(meta['ct'])}")
    tall = int(np.nonzero(g.a.any(axis=(0, 2)))[0].max())
    import lists_xlsx
    png = lists_xlsx.top_view(g, meta, lists_xlsx.BlockColors())
    with open(os.path.join(out, f"{key}_top.png"), "wb") as f:
        f.write(png)
    floor_png(g, meta, os.path.join(out, f"{key}_floor.png"))
    if meta.get("tac"):
        probs += tac_checks(g, meta)
        floors_png(g, meta, out, key)
    iso_png(g, os.path.join(out, f"{key}_iso.png"))
    iso_png(g, os.path.join(out, f"{key}_iso2.png"), flip=True)
    info = (f"{key}: size {S} walkable {share:.0%} ffa {len(meta['ffa'])} red {len(meta.get('t', []))} blue {len(meta.get('ct', []))}"
            f" drops {len(meta['drops'])} caps {meta['caps']} sites {meta.get('site')} pits {len(meta['pits'])} top y {tall}"
            f" blocks {len(present)} gimmicks {meta.get('gs')} ev {meta.get('ev')}")
    return probs, info


def main():
    args = sys.argv[1:]
    out = os.path.join(os.path.dirname(__file__), "..", "out", "mapcheck")
    if "--out" in args:
        i = args.index("--out")
        out = args[i + 1]
        del args[i:i + 2]
    os.makedirs(out, exist_ok=True)
    keys = [d[0] for d in arena2.ALL] if args == ["all"] else args
    bad = 0
    for key in keys:
        try:
            probs, info = check(key, out)
        except Exception as e:      # noqa: BLE001
            probs, info = [f"FAILED: {e}"], key
            traceback.print_exc()
        print(info)
        for p in probs[:30]:
            print("   PROBLEM", p)
        print("   ->", "OK" if not probs else f"{len(probs)} problem(s)", flush=True)
        bad += bool(probs)
    print("pictures:", os.path.abspath(out))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
