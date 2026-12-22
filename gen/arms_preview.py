"""Arms preview (2026-12-24): generates the item models of a few guns in memory (attach.write_weapon) and draws
first-person frames with the arms -> out/arms_preview/<name>.png.   python gen/arms_preview.py [--zip]
With --zip the built resource pack is read instead (out/final/26.3/ko)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_preview as PP  # noqa: E402

OUT = os.path.join(PP.ROOT, "out", "arms_preview")


class MemPack(PP.Pack):
    def __init__(self, keys):
        import attach
        import rp as RPM
        self.files = {}
        for w in attach.ALL_WEAPONS:
            if w.key in keys:
                attach.write_weapon(self, w, RPM.DISPLAY)
        self.names = set(self.files)

    def raw(self, p, d):
        self.files[p] = d

    def json(self, p, o):
        self.files[p] = json.dumps(o)

    def j(self, f):
        return json.loads(self.files[f])


SHEETS = [("rifle_reload_mid", "falcon", None, [0, 4, 7, 10, 13, 16, 19, 22]),
          ("rifle_fire_kick", "falcon", ["0", "0", "1", "2", "0"], [0, 25, 26, 27, 29, 32, 35]),
          ("pistol", "saber", None, [0, 4, 8, 12, 16, 20, 25, 28]),
          ("shotgun_pump", "breacher", None, [0, 3, 7, 11, 15, 19, 22, 27, 30]),
          ("sniper_bolt", "longbow", None, [0, 3, 7, 11, 15, 19, 26, 29, 32]),
          ("revolver", "bulldog", None, [0, 3, 8, 11, 14, 19, 26]),
          ("double_barrel", "twin12", None, [0, 5, 10, 14, 18, 22, 26])]


def main():
    keys = {s[1] for s in SHEETS}
    P = PP.Pack(PP.RPZ) if "--zip" in sys.argv else MemPack(keys)
    PP.OUT = OUT
    for name, key, cmd, frames in SHEETS:
        PP.sheet(P, name, key, cmd, frames, "arms")


if __name__ == "__main__":
    main()
