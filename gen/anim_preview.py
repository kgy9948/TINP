"""Draw reload frames to PNG (2026-12-17, reload animation copy) so they can be checked without the game.

    python gen/anim_preview.py <weapon key ...>      -> out/anim_preview/<key>.png

Each row: one weapon; per frame a side view (orthographic, from the left, muzzle to the left) above an approximate
first-person view (the 26.3 hand transform: arm offset 0.56/-0.52/-0.72, display translation, rotation XYZ, scale,
model centred, 70 degree vertical field of view). Faces use the average colour of their block texture.
"""
import io
import math
import os
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import models  # noqa: E402
import reload_anim as R  # noqa: E402
import rp  # noqa: E402
from weapons import ALL_WEAPONS  # noqa: E402

JAR = os.path.expandvars(r"%APPDATA%\PrismLauncher\libraries\com\mojang\minecraft\26.3\minecraft-26.3-client.jar")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "anim_preview")
_COL = {}


def colour(tex):
    if tex not in _COL:
        name = tex.split("/")[-1]
        with zipfile.ZipFile(JAR) as z:
            im = Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{name}.png"))).convert("RGBA")
        im = im.crop((0, 0, im.width, im.width)).resize((1, 1), Image.BOX)
        _COL[tex] = im.getpixel((0, 0))[:3]
    return _COL[tex]


def rot_of(e):
    M, o, _ = R.elem_rot(e)
    return M, o


def corners(e):
    f, t = e["from"], e["to"]
    M, o = rot_of(e)
    pts = []
    for i in range(8):
        p = [t[0] if i & 1 else f[0], t[1] if i & 2 else f[1], t[2] if i & 4 else f[2]]
        if o is not None:
            q = R.mv(M, [p[k] - o[k] for k in range(3)])
            p = [q[k] + o[k] for k in range(3)]
        pts.append(p)
    return pts


FACES = [((0, 2, 6, 4), (-1, 0, 0)), ((1, 3, 7, 5), (1, 0, 0)), ((0, 1, 5, 4), (0, -1, 0)), ((2, 3, 7, 6), (0, 1, 0)),
         ((0, 1, 3, 2), (0, 0, -1)), ((4, 5, 7, 6), (0, 0, 1))]


def polys(E, tex):
    """world-space quads with colour and normal"""
    out = []
    for e in E:
        P = corners(e)
        M, o = rot_of(e)
        m = list(e["faces"].values())[0]["texture"][1:]
        c = colour(tex[m])
        glow = e.get("light_emission", 0) > 0
        for idx, n in FACES:
            nn = R.mv(M, list(n)) if o is not None else list(n)
            out.append(([P[i] for i in idx], nn, c, glow))
    return out


def shade(c, n, glow, light=(-0.4, 0.8, -0.45)):
    if glow:
        return c
    L = math.sqrt(sum(x * x for x in light))
    k = 0.45 + 0.55 * max(0.0, sum(n[i] * light[i] for i in range(3)) / L)
    return tuple(int(min(255, v * k)) for v in c)


def raster(W, H, bg, tris):
    """tris: [(screen pts [(x, y, depth)] x4, rgb)]; smaller depth = nearer"""
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = bg
    zb = np.full((H, W), np.inf)
    for P, c in tris:
        for tri in ((P[0], P[1], P[2]), (P[0], P[2], P[3])):
            (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = tri
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-9:
                continue
            xa, xb = max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1)
            ya, yb = max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1)
            if xa > xb or ya > yb:
                continue
            X_, Y_ = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
            l0 = ((y1 - y2) * (X_ - x2) + (x2 - x1) * (Y_ - y2)) / den
            l1 = ((y2 - y0) * (X_ - x2) + (x0 - x2) * (Y_ - y2)) / den
            l2 = 1 - l0 - l1
            m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
            z = l0 * z0 + l1 * z1 + l2 * z2
            sub = zb[ya:yb + 1, xa:xb + 1]
            m &= z < sub
            sub[m] = z[m]
            img[ya:yb + 1, xa:xb + 1][m] = c
    return Image.fromarray(img)


def side_view(E, tex, W=260, H=150, s=5.4):
    tris = []
    for quad, n, c, glow in polys(E, tex):
        pts = [(W / 2 + (p[2] - 8) * s, H / 2 - (p[1] - 8) * s - 5, p[0]) for p in quad]
        tris.append((pts, shade(c, n, glow, (-0.8, 0.6, -0.2))))
    return raster(W, H, (40, 44, 52), tris)


def fp_view(E, tex, disp, W=260, H=150, Z=3):
    """first-person view rendered at Z times the size, cropped to the part of the screen around the weapon"""
    BW, BH = W * Z, H * Z
    T = disp["firstperson_righthand"]
    rx, ry, rz = T["rotation"]
    Md = R.mul(R.rotm("x", rx), R.mul(R.rotm("y", ry), R.rotm("z", rz)))
    tr = [v / 16 for v in T["translation"]]
    scl = T["scale"]
    f = 1 / math.tan(math.radians(35))

    def view(p):
        q = [(p[i] / 16 - 0.5) * scl[i] for i in range(3)]
        q = R.mv(Md, q)
        return [0.56 + tr[0] + q[0], -0.52 + tr[1] + q[1], -0.72 + tr[2] + q[2]]
    x0, y0 = int(BW * 0.40), int(BH * 0.40)
    cw, ch = int(BW * 0.60), int(BH * 0.60)
    tris = []
    for quad, n, c, glow in polys(E, tex):
        V = [view(p) for p in quad]
        if any(v[2] > -0.05 for v in V):
            continue
        nn = R.mv(Md, n)
        pts = [(BW / 2 + v[0] / -v[2] * f * BH / 2 - x0, BH / 2 - v[1] / -v[2] * f * BH / 2 - y0, -v[2]) for v in V]
        tris.append((pts, shade(c, nn, glow, (0.3, 0.8, 0.5))))
    return raster(cw, ch, (70, 110, 150), tris).resize((W, H), Image.LANCZOS)


def _ph(w, i):
    if i > R.cyc_base(w) and R.cycles(w):
        return " shot: " + {1: "lever", 2: "pump", 3: "bolt", 4: "break", 5: "revolver", 6: "slide", 7: "blowback"}[R.cycles(w)]
    if i and R.dual(w):
        if i <= R.K:
            return " empty: mag"
        j = i - R.K
        return " left: open" if j <= R.FI else " left: round x N" if j <= R.FI + R.FL else " left: close"
    if not i or not R.shell_by_shell(w):
        return ""
    return " open" if i <= R.FI else " round x N" if i <= R.FI + R.FL else " close"


def sheet(keys, step=2):
    os.makedirs(OUT, exist_ok=True)
    by = {w.key: w for w in ALL_WEAPONS}
    for key in keys:
        if key.startswith("sk:"):                     # skill weapon F animation (skill_anim)
            import skill_anim as SA
            k = key[3:]
            base = SA.SW.model(k)
            tex = models.textures(base)
            fr = SA.frames(k, rp.DISPLAY)
            shown = [(0, base, rp.DISPLAY)] + [(i, E, D) for i, (E, D) in enumerate(fr, 1) if (i - 1) % step == 0 or i == len(fr)]
            img = Image.new("RGB", (len(shown) * 262, 320), (20, 20, 24))
            d = ImageDraw.Draw(img)
            for j, (i, E, D) in enumerate(shown):
                img.paste(side_view(E, tex), (j * 262, 18))
                img.paste(fp_view(E, tex, D), (j * 262, 170))
                d.text((j * 262 + 4, 2), f"{k} {'base' if i == 0 else f'frame {i}/{SA.K}'} [{SA.PLAN[k][0]}]", fill=(230, 230, 230))
            pth = os.path.join(OUT, f"sk_{k}.png")
            img.save(pth)
            print(pth)
            continue
        w = by[key]
        if not R.frames_needed(w):
            print(key, "no reload")
            continue
        base = models.weapon_model(w)
        tex = models.textures(base)
        fr = R.frames(w, rp.DISPLAY)
        shown = [(0, base, rp.DISPLAY)] + [(i, E, D) for i, (E, D) in enumerate(fr, 1) if (i - 1) % step == 0 or i == len(fr)]
        cols = len(shown)
        img = Image.new("RGB", (cols * 262, 320), (20, 20, 24))
        d = ImageDraw.Draw(img)
        for j, (i, E, D) in enumerate(shown):
            t = dict(tex)
            t.update(models.textures(E))
            img.paste(side_view(E, t), (j * 262, 18))
            img.paste(fp_view(E, t, D), (j * 262, 170))
            d.text((j * 262 + 4, 2), f"{key} {'base' if i == 0 else f'frame {i}/{R.K}'}  [{R.kind(w)[0]}{_ph(w, i)}]", fill=(230, 230, 230))
        p = os.path.join(OUT, f"{key}.png")
        img.save(p)
        print(p)


if __name__ == "__main__":
    sheet(sys.argv[1:])
