"""Draw guns with attachments from the BUILT resource pack (2026-12-24, attachment copy).

    python gen/parts_preview.py            -> out/parts_preview/*.png

The item definition (assets/tinp/items/w/<key>.json) is resolved like the client does for a given custom_model_data
strings list, minecraft:damage and display context (select / range_dispatch / composite / model, parents followed),
so the pictures show exactly the models the game will pick. Every frame also checks that all layers of the composite
carry the same display transform (body and parts move together). Uses anim_preview's renderer.
"""
import json
import os
import sys
import zipfile

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_preview as AP  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RPZ = os.path.join(ROOT, "out", "final", "26.3", "ko", "TINP_resourcepack.zip")
OUT = os.path.join(ROOT, "out", "parts_preview")


class Pack:
    def __init__(self, path):
        self.z = zipfile.ZipFile(path)
        self.names = set(self.z.namelist())

    def j(self, f):
        return json.loads(self.z.read(f))

    def model(self, mid):
        ns, p = mid.split(":")
        d = self.j(f"assets/{ns}/models/{p}.json")
        disp = d.get("display")
        tex = d.get("textures")
        while "elements" not in d:
            ns, p = d["parent"].split(":")
            d = self.j(f"assets/{ns}/models/{p}.json")
            disp = disp or d.get("display")
            tex = tex or d.get("textures")
        return d["elements"], disp, tex

    def resolve(self, node, cmd, dmg, ctx):
        t = node["type"]
        if t == "minecraft:model":
            return [self.model(node["model"])]
        if t == "minecraft:empty":
            return []
        if t == "minecraft:composite":
            return [x for m in node["models"] for x in self.resolve(m, cmd, dmg, ctx)]
        if t == "minecraft:select":
            if node["property"] == "minecraft:display_context":
                v = ctx
            else:
                i = node.get("index", 0)
                v = cmd[i] if cmd and i < len(cmd) else None
            for c in node["cases"]:
                w = c["when"] if isinstance(c["when"], list) else [c["when"]]
                if v in w:
                    return self.resolve(c["model"], cmd, dmg, ctx)
            return self.resolve(node["fallback"], cmd, dmg, ctx)
        if t == "minecraft:range_dispatch":
            best = None
            for e in node["entries"]:
                if dmg >= e["threshold"]:
                    best = e
            return self.resolve(best["model"] if best else node["fallback"], cmd, dmg, ctx)
        raise ValueError(t)

    def item(self, key, cmd=None, dmg=0, ctx="firstperson_righthand"):
        layers = self.resolve(self.j(f"assets/tinp/items/w/{key}.json")["model"], cmd, dmg, ctx)
        disp = layers[0][1]
        for E, d, t in layers:
            assert d == disp, (key, cmd, dmg, "layers with different display")
        E = [e for L in layers for e in L[0]]
        tex = {}
        for L in layers:
            tex.update({k: v for k, v in L[2].items()})
        return E, disp, tex


def sheet(P, name, key, cmd, frames, label):
    cols = len(frames)
    img = Image.new("RGB", (cols * 262, 320), (20, 20, 24))
    d = ImageDraw.Draw(img)
    for j, f in enumerate(frames):
        E, disp, tex = P.item(key, cmd, f)
        t = {k[0]: v for k, v in []}
        t = {m: tex[m] for m in tex}
        img.paste(AP.side_view(E, t), (j * 262, 18))
        img.paste(AP.fp_view(E, t, disp), (j * 262, 170))
        d.text((j * 262 + 4, 2), f"{key} {label} {'base' if f == 0 else f'damage {f}'}", fill=(230, 230, 230))
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name + ".png")
    img.save(p)
    print(p)


def main():
    P = Pack(RPZ)
    # strings: stock, muzzle, optic, grip, mag (attach.SLOTS); "0" = default
    sheet(P, "rifle_default", "falcon", None, [0, 4, 8, 12, 17, 20], "default")
    sheet(P, "rifle_all", "falcon", ["2", "1", "4", "3", "1"], [0, 4, 8, 12, 17, 20], "stock M · supp · 2x · grip L · heavy")
    sheet(P, "rifle_all2", "falcon", ["1", "4", "1", "4", "2"], [0, 8], "stock L · ext barrel · holo · grip light · quick")
    sheet(P, "pistol", "saber", ["0", "3", "1", "0", "1"], [0, 4, 8, 12, 17, 20], "comp · holo · heavy")
    sheet(P, "pistol_rev", "bulldog", ["0", "1", "2", "0", "1"], [0, 6, 10, 17], "supp · 1.25x · heavy")
    sheet(P, "shotgun", "breacher", ["1", "2", "2", "2", "1"], [0, 2, 6, 10, 14, 17, 20], "stock L · flash · 1.25x · grip M · heavy")
    sheet(P, "sniper_holo", "longbow", ["2", "1", "1", "0", "1"], [0, 6, 10, 17, 20], "stock M · supp · holo · heavy")
    sheet(P, "heavy_reload_mid", "falcon", ["0", "0", "0", "0", "1"], [5, 6, 7, 8, 9, 10, 11, 12], "heavy mag reload")
    sheet(P, "lmg", "mamba" if "assets/tinp/items/w/mamba.json" in P.names else "atlas", ["2", "4", "3", "3", "1"], [0, 8], "all")


if __name__ == "__main__":
    main()
