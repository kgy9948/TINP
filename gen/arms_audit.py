import sys, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "gen"))
import parts_preview as PP, anim_preview as AP, weapons
from PIL import Image, ImageDraw
P = PP.Pack(os.path.join(ROOT, "out", "final", "26.3", "ko", "TINP_resourcepack.zip"))
OUT = os.path.join(ROOT, "out", "arms_audit")
os.makedirs(OUT, exist_ok=True)
keys = [w for w in weapons.ALL_WEAPONS if f"assets/tinp/items/w/{w.key}.json" in P.names]
W, H, C = 400, 230, 4
for s in range(0, len(keys), 16):
    ws = keys[s:s+16]; rows = (len(ws)+C-1)//C
    img = Image.new("RGB", (C*W, rows*(H+14)), (20,20,24)); d = ImageDraw.Draw(img)
    for i, w in enumerate(ws):
        x = (i % C)*W; y = (i//C)*(H+14)
        try:
            E, disp, tex = P.item(w.key, None, 0)
            img.paste(AP.fp_view(E, dict(tex), disp, W=W, H=H), (x, y+14))
        except Exception as e:
            d.text((x+4, y+40), "ERR "+str(e)[:50], fill=(255,80,80))
        d.text((x+4, y+1), f"{w.id} {w.key} ({w.cls})", fill=(230,230,230))
    img.save(os.path.join(OUT, f"fp_{s//16:02d}.png"))
print("ok", len(keys))
