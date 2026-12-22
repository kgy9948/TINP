"""2026-12-25 previews of the new arms: melee / launcher / special (arms_simple) and the special guns (attach pipeline).
python gen/arms_preview2.py -> out/arms_preview/new_<key>.png (top: side view, bottom: first-person approximation)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw  # noqa: E402
import anim_preview as AP  # noqa: E402
import arms_simple  # noqa: E402
import models  # noqa: E402
import reload_anim as R  # noqa: E402
import rp  # noqa: E402
from weapons import BY_KEY  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "arms_preview")


def sheet_simple(key, picks):
    w = BY_KEY[key]
    import arms
    _E, delta, right, left = arms_simple.points(w)
    fr = R.frames(w, rp.DISPLAY) if R.frames_needed(w) else []
    shown = [(0, models.weapon_model(w), rp.DISPLAY)] + [(i, fr[i - 1][0], fr[i - 1][1]) for i in picks if i <= len(fr)]
    img = Image.new("RGB", (len(shown) * 262, 320), (20, 20, 24))
    d = ImageDraw.Draw(img)
    for j, (i, E, disp) in enumerate(shown):
        # the game draws the arms with the base display; seen in this frame's model space for the picture
        armE = []
        for hand, off in ((right, arms_simple.R_OFF_KEY.get(key, arms.R_OFF)), (left, arms.L_OFF)):
            if not hand:
                continue
            hb = [hand[k] + delta[k] for k in range(3)]
            hf = arms_simple.disp_map(hb, disp, rp.DISPLAY)
            tossed = key in arms_simple.TOSSED and sum((hf[k] - hb[k]) ** 2 for k in range(3)) > arms_simple.TOSS ** 2
            h_here = arms_simple.disp_map(hb, rp.DISPLAY, disp) if tossed else hb
            el = arms_simple.disp_map([hb[k] + off[k] for k in range(3)], rp.DISPLAY, disp)
            armE += arms.arm(h_here, el, [0.0, 0.0, 0.0], gs=arms_simple.MELEE_GLOVE if w.cls == "melee" else 1.0)
        E2 = E + armE
        tex = models.textures(E2)
        img.paste(AP.side_view(E2, tex), (j * 262, 18))
        img.paste(AP.fp_view(E2, tex, disp), (j * 262, 170))
        d.text((j * 262 + 4, 2), f"{key} {'idle' if i == 0 else f'frame {i}'}", fill=(230, 230, 230))
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"new_{key}.png")
    img.save(p)
    print(p)


def sheet_gun(key, picks):
    import arms_preview as AR
    import parts_preview as PP
    P = AR.MemPack({key})
    PP.OUT = OUT
    PP.sheet(P, f"new_{key}", key, None, [0] + picks, "arms")


if __name__ == "__main__":
    for k, f in (("knife", [9, 18, 27]), ("warhammer", [12, 24]), ("briefcase", [12, 24]), ("skillet", [12, 24]),
                 ("jupiter", [10, 20]), ("inferno", [10])):
        sheet_simple(k, f)
    for k, f in (("railcannon", [8, 18]), ("goldie", [8, 20])):
        sheet_gun(k, f)
