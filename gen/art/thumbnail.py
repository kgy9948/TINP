"""512x512 TINP thumbnail (2026-12-16 user request): the user's logo on a dark tactical background + title.
python gen/art/thumbnail.py -> gen/art/TINP_thumbnail.png and out/TINP_thumbnail.png"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
S = 512
F = "C:/Windows/Fonts/"


def font(name, size):
    return ImageFont.truetype(F + name, size)


# background: dark navy radial gradient
yy, xx = np.mgrid[0:S, 0:S]
d = np.hypot(xx - S * 0.5, yy - S * 0.42) / (S * 0.75)
d = np.clip(d, 0, 1)[..., None]
inner, outer = np.array([22, 34, 74]), np.array([4, 6, 14])
bg = (inner * (1 - d) + outer * d).astype(np.uint8)
im = Image.fromarray(bg, "RGB").convert("RGBA")
dr = ImageDraw.Draw(im)

# faint grid + crosshair rings behind the logo
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
for i in range(0, S, 32):
    gd.line([(i, 0), (i, S)], fill=(150, 190, 255, 14))
    gd.line([(0, i), (S, i)], fill=(150, 190, 255, 14))
cx, cy = 256, 205
for r, a in ((170, 70), (128, 45)):
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(120, 220, 210, a), width=3)
for ang in (0, 90, 180, 270):
    t = math.radians(ang)
    x1, y1 = cx + math.cos(t) * 150, cy + math.sin(t) * 150
    x2, y2 = cx + math.cos(t) * 192, cy + math.sin(t) * 192
    gd.line([(x1, y1), (x2, y2)], fill=(120, 220, 210, 110), width=4)
im = Image.alpha_composite(im, glow)

# the logo (dark version): black background -> transparent
logo = Image.open(os.path.join(HERE, "pack_datapack.png")).convert("RGB")
a = np.asarray(logo).astype(np.float32)
alpha = np.clip(a.max(axis=2) * 1.6, 0, 255).astype(np.uint8)
rgba = np.dstack([np.asarray(logo), alpha])
lg = Image.fromarray(rgba, "RGBA")
# brighten the navy R a little so it reads on the navy background
arr = np.asarray(lg).astype(np.int16)
navy = (arr[..., 2] > 60) & (arr[..., 0] < 60)
arr[navy, 0] = 40; arr[navy, 1] = 70; arr[navy, 2] = 200
lg = Image.fromarray(arr.astype(np.uint8), "RGBA").resize((300, 300), Image.LANCZOS)
shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
shadow.paste((0, 0, 0, 170), (106 + 6, 50 + 8), lg)
shadow = shadow.filter(ImageFilter.GaussianBlur(8))
im = Image.alpha_composite(im, shadow)
im.alpha_composite(lg, (106, 50))

# title band
dr = ImageDraw.Draw(im)
dr.rectangle([0, 372, S, 376], fill=(120, 220, 210, 255))
title = "THERE IS NO PLAYER"
ft = font("impact.ttf", 50)
w = dr.textlength(title, font=ft)
dr.text(((S - w) / 2 + 3, 386 + 3), title, font=ft, fill=(0, 0, 0, 200))
dr.text(((S - w) / 2, 386), title, font=ft, fill=(255, 255, 255, 255))
sub = "Re:START"
fs = font("bahnschrift.ttf", 34)
w = dr.textlength(sub, font=fs)
dr.text(((S - w) / 2, 442), sub, font=fs, fill=(120, 220, 210, 255))
# corner brackets
c, L = (255, 255, 255, 120), 26
for x, y, sx, sy in ((14, 14, 1, 1), (S - 15, 14, -1, 1), (14, S - 15, 1, -1), (S - 15, S - 15, -1, -1)):
    dr.line([(x, y), (x + sx * L, y)], fill=c, width=3)
    dr.line([(x, y), (x, y + sy * L)], fill=c, width=3)

out = im.convert("RGB")
out.save(os.path.join(HERE, "TINP_thumbnail.png"))
out.save(os.path.join(HERE, "..", "..", "out", "TINP_thumbnail.png"))
print("ok", out.size)
