"""Contact sheet of every pistol-class gun (2026-12-25): side view + first-person approximation.
python gen/pistol_sheet.py <name> -> out/pistol_sheet/<name>.png"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw  # noqa: E402
import anim_preview as AP  # noqa: E402
import models  # noqa: E402
import rp  # noqa: E402
from weapons import ALL_WEAPONS  # noqa: E402

name = sys.argv[1] if len(sys.argv) > 1 else "pistols"
ws = [w for w in ALL_WEAPONS if w.cls == "pistol"]
cols = 6
rows = (len(ws) + cols - 1) // cols
img = Image.new("RGB", (cols * 262, rows * 320), (20, 20, 24))
d = ImageDraw.Draw(img)
for i, w in enumerate(ws):
    E = models.weapon_model(w)
    tex = models.textures(E)
    x, y = (i % cols) * 262, (i // cols) * 320
    img.paste(AP.side_view(E, tex), (x, y + 18))
    img.paste(AP.fp_view(E, tex, rp.DISPLAY), (x, y + 170))
    d.text((x + 4, y + 2), f"{w.id} {w.key} ({models.SPEC.get(w.key, {}).get('kind', 'auto')})", fill=(230, 230, 230))
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "pistol_sheet")
os.makedirs(out, exist_ok=True)
img.save(os.path.join(out, name + ".png"))
print(os.path.join(out, name + ".png"), len(ws))
