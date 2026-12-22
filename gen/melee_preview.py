"""python gen/melee_preview.py <out prefix> [idle|frames] [key ...] - the melee weapons in the hands, whole first-person screen
(weapon + hands with the frame display, arms with the base display)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw  # noqa: E402

import anim_preview as AP  # noqa: E402
import arms_simple as S  # noqa: E402
import melee_anim  # noqa: E402
import melee_hands as H  # noqa: E402
import models  # noqa: E402
import reload_anim as R  # noqa: E402
import rp  # noqa: E402
from weapons import ALL_WEAPONS  # noqa: E402


def view(layers, W, H_, Z=2):
    BW, BH = W * Z, H_ * Z
    f = 1 / math.tan(math.radians(35))
    tris = []
    for E, disp in layers:
        T = disp["firstperson_righthand"]
        M = S._M(T)
        for quad, n, c, glow in AP.polys(E, models.textures(E)):
            V = []
            for p in quad:
                q = R.mv(M, [(p[i] / 16 - 0.5) * T["scale"][i] for i in range(3)])
                V.append([(0.56, -0.52, -0.72)[i] + T["translation"][i] / 16 + q[i] for i in range(3)])
            if any(v[2] > -0.05 for v in V):
                continue
            tris.append(([(BW / 2 + v[0] / -v[2] * f * BH / 2, BH / 2 - v[1] / -v[2] * f * BH / 2, -v[2]) for v in V],
                         AP.shade(c, R.mv(M, n), glow, (0.3, 0.8, 0.5))))
    return AP.raster(BW, BH, (70, 110, 150), tris).resize((W, H_), Image.LANCZOS)


def scene(w, i=0):
    base = S.wdisplay(w, rp.DISPLAY)
    E, disp = (models.weapon_model(w), base) if not i else melee_anim.frames(w, base)[i - 1]
    fp = H.fp_elements(w)
    if fp:
        E = models.fit(fp)
    on, off = H.layers(w, base, disp)
    return [(E + on, disp), (off, base)]


def main():
    out, mode, only = sys.argv[1], sys.argv[2], sys.argv[3:]
    ws = [w for w in ALL_WEAPONS if w.cls == "melee" and (not only or w.key in only)]
    if mode == "idle":
        cells, W, H_, N, per = [(w, 0) for w in ws], 640, 360, 3, 9
    else:
        cells, W, H_, N, per = [(w, i) for w in ws for i in range(2, 37, 4)], 272, 153, 9, 54
    for s in range(0, len(cells), per):
        part = cells[s:s + per]
        img = Image.new("RGB", (N * W, (len(part) + N - 1) // N * (H_ + 14)), (20, 20, 24))
        d = ImageDraw.Draw(img)
        for j, (w, i) in enumerate(part):
            x, y = j % N * W, j // N * (H_ + 14)
            img.paste(view(scene(w, i), W, H_), (x, y + 14))
            d.text((x + 4, y + 1), f"{w.id} {w.key}" + (f" {i}" if i else ""), fill=(230, 230, 230))
        img.save(f"{out}_{mode}_{s // per}.png")


if __name__ == "__main__":
    main()
