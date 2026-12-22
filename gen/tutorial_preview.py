"""Top view of the three tutorial courses from the real build commands (gen/tutorial.py build_cmds):
fill / setblock are replayed into a column map (highest non-air, non-light block), entities drawn as dots.
python gen/tutorial_preview.py -> out/tutorial_preview/courses.png"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tutorial as T  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

COL = {"smooth_quartz": (235, 230, 222), "quartz_bricks": (225, 220, 210), "smooth_stone": (160, 160, 160),
       "gold_block": (250, 205, 50), "polished_andesite": (120, 125, 125), "stone_bricks": (110, 110, 110),
       "light_blue_glazed_terracotta": (90, 170, 230), "lime_glazed_terracotta": (110, 210, 60), "chest": (160, 110, 40),
       "target": (210, 80, 80), "orange_concrete": (240, 120, 20), "white_concrete": (245, 245, 245),
       "barrier": None, "air": None, "light": None}


def color(b):
    b = b.split("[")[0].replace("minecraft:", "")
    if b in COL:
        return COL[b]
    for k, c in (("lime", (120, 200, 60)), ("yellow", (240, 210, 60)), ("orange", (220, 130, 50)), ("light_blue", (120, 180, 230)),
                 ("light_gray", (180, 180, 180)), ("pink", (240, 160, 180)), ("purple", (140, 70, 180)), ("magenta", (190, 80, 190)),
                 ("cyan", (40, 150, 160)), ("blue", (60, 70, 170)), ("red", (170, 40, 40)), ("green", (80, 110, 40)),
                 ("black", (30, 30, 30)), ("gray", (90, 90, 90))):
        if k in b:
            return c
    return (200, 0, 200)


def main():
    cmds = T.build_cmds(T.tut_idx()).split("\n")
    top = {}                                         # (x, z) -> (y, block)
    dots = []

    def put(x, y, z, b):
        if y >= T.TY + 9:                             # the roof: look inside
            return
        if b in ("air", "light", "barrier") or b.startswith("light["):
            if (x, z) in top and top[(x, z)][0] == y:
                del top[(x, z)]
            return
        if (x, z) not in top or top[(x, z)][0] <= y:
            top[(x, z)] = (y, b)
    for c in cmds:
        m = re.match(r"fill (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+) minecraft:(\S+)( hollow| replace .*)?$", c)
        if m:
            x0, y0, z0, x1, y1, z1 = map(int, m.groups()[:6])
            b, mode = m.group(7), (m.group(8) or "").strip()
            if mode.startswith("replace"):
                continue                              # light layers only
            for x in range(min(x0, x1), max(x0, x1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    for y in range(min(y0, y1), max(y0, y1) + 1):
                        if mode == "hollow" and min(x0, x1) < x < max(x0, x1) and min(z0, z1) < z < max(z0, z1) and min(y0, y1) < y < max(y0, y1):
                            put(x, y, z, "air")
                        else:
                            put(x, y, z, b)
            continue
        m = re.match(r"setblock (-?\d+) (-?\d+) (-?\d+) minecraft:(\S+)", c)
        if m:
            x, y, z = map(int, m.groups()[:3])
            put(x, y, z, m.group(4))
            continue
        m = re.match(r"summon minecraft:(mannequin|interaction|text_display) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+)", c)
        if m:
            dots.append((m.group(1), float(m.group(2)), float(m.group(4))))
    xs = [k[0] for k in top]
    zs = [k[1] for k in top]
    X0, X1, Z0, Z1 = min(xs) - 2, max(xs) + 2, min(zs) - 2, max(zs) + 2
    S = 6
    img = Image.new("RGB", ((X1 - X0 + 1) * S, (Z1 - Z0 + 1) * S + 40), (25, 27, 32))
    d = ImageDraw.Draw(img)
    for (x, z), (y, b) in top.items():
        c = color(b)
        if c is None:
            continue
        sh = 1.0 if y <= T.TY else min(1.0, 0.75 + (y - T.TY) * 0.05)
        c = tuple(int(v * sh) for v in c)
        d.rectangle([(x - X0) * S, (z - Z0) * S, (x - X0) * S + S - 1, (z - Z0) * S + S - 1], fill=c)
    for kind, x, z in dots:
        px, pz = (x - X0) * S, (z - Z0) * S
        col = {"mannequin": (255, 60, 60), "interaction": (40, 40, 40), "text_display": (60, 120, 255)}[kind]
        d.ellipse([px - 3, pz - 3, px + 3, pz + 3], fill=col)
    for c, z0z1 in T.ZB.items():
        d.text((4, (z0z1[0] - Z0) * S - 12), T.EN[T.COURSES[c][0]] + "  (start: east, rooms go west · north = up)", fill=(230, 230, 230))
    d.text((4, (Z1 - Z0 + 1) * S + 8), "red = targets · black = exit pedestal · blue = text panels · gold = finish pad", fill=(200, 200, 200))
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "tutorial_preview")
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, "courses.png")
    img.save(p)
    print(p, img.size)


if __name__ == "__main__":
    main()
