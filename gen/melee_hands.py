"""First-person hands of the melee weapons (2026-12-26, user: "근접 무기 쥐는(잡는) 모델을 전부 확인해봐. 하나씩 이상한게 있어").

A hand = back of the hand, heel, four fingers that go under the handle and up the other side, and a thumb over the top.
The hands are models of their own (wh/<key>/..) shown with the WEAPON's frame display, so they turn with the handle in
the F motions; wrist + cuff + sleeve stay in the base display (wa2/<key>/..) and aim at the hand (arms_simple.disp_map).
The F motions turn the weapon about the right hand (melee_anim.frame_display pivot), not about the model's middle.
When the handle turns far away the left hand lets go and drops out of the view; a thrown knife leaves the hand behind.
"""
import math

import arms
import models
import reload_anim as R
from models import X

HALF = 1.2                                          # half the width of a hand along the handle
# hand places along the handle (model z, before fit): r right hand, l left hand
GRIP = {
    "knife": dict(r=13.5), "katana": dict(r=13.0), "machete": dict(r=13.0), "eblade": dict(r=13.4),
    "rapier": dict(r=13.0), "skillet": dict(r=11.0), "crowbar": dict(r=15.4),
    "warhammer": dict(r=14.8, l=8.6), "reaper": dict(r=13.0, l=6.0), "slugbat": dict(r=14.6, l=11.9),
    "baxe": dict(r=14.4, l=8.4), "halfmoon": dict(r=17.6, l=11.4), "crusher": dict(r=18.4, l=12.0),
    "spear": dict(r=18.6, l=12.0),
    "ripper": dict(r=13.4, l=8.5, ry=9.4, ly=12.8), "briefcase": dict(r=12.25, ry=8.8),
    "talon": dict(r=13.0, l=13.0, lx=-4.0),
}
R_DIR, L_DIR = (7.0, -15.0, 9.0), (-9.0, -16.0, 5.0)
DIR = {("briefcase", "r"): (9.0, -6.5, 11.0), ("ripper", "l"): (-14.0, -13.0, 6.0)}
TOSSED = {"knife"}
TOSS = 4.0
GLOVE = "tan"


def dagger(g, x):
    """one dagger of the twin daggers, handle at x"""
    d = x - X
    g.b([6.9 + d, 7.3, 10.5], [9.1 + d, 8.9, 11.0], "red")
    g.b([7.5 + d, 7.55, 11.0], [8.5 + d, 8.65, 15.0], "blk")
    g.b([7.35 + d, 7.4, 15.0], [8.65 + d, 8.8, 15.5], "red")
    g.b([7.86 + d, 7.6, 4.0], [8.14 + d, 8.7, 10.5], "steel")
    g.b([7.88 + d, 7.8, 2.8], [8.12 + d, 8.4, 4.0], "white")


def fp_elements(w):
    """the first-person weapon where it differs from the item model (twin daggers: one in each hand), or None"""
    if w.key != "talon":
        return None
    g = models.G()
    dagger(g, X)
    dagger(g, GRIP["talon"]["lx"])
    return g.E


def raw(w):
    return fp_elements(w) or models.attach(models.melee(w))


def _sec(E, x, y, z):
    """half width / height and centre of the handle at z"""
    s = []
    for e in E:
        if e.get("rotation"):
            continue
        lo = [min(e["from"][i], e["to"][i]) for i in range(3)]
        hi = [max(e["from"][i], e["to"][i]) for i in range(3)]
        if lo[0] <= x <= hi[0] and lo[1] <= y <= hi[1] and hi[2] > z - HALF and lo[2] < z + HALF \
                and hi[0] - lo[0] <= 1.7 and hi[1] - lo[1] <= 1.7:
            s.append((lo, hi))
    assert s, ("no handle", x, y, z)
    lo = [min(b[0][k] for b in s) for k in range(2)]
    hi = [max(b[1][k] for b in s) for k in range(2)]
    return [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, z], (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2


def grips(w):
    """{side: (centre, half width, half height)} in fitted model px"""
    E = raw(w)
    d = R.fit_delta(E)
    q = GRIP[w.key]
    out = {}
    for s in ("r", "l"):
        if s in q:
            c, hx, hy = _sec(E, q.get(s + "x", X), q.get(s + "y", 8.05), q[s])
            out[s] = ([c[i] + d[i] for i in range(3)], hx, hy)
    return out


def hand(side, c, hx, hy):
    """glove elements around a handle that runs along z (right hand; the left one is its mirror image)"""
    g = models.G()
    T = 0.5

    def b(lo, hi):
        if side == "l":
            lo, hi = [-hi[0], lo[1], lo[2]], [-lo[0], hi[1], hi[2]]
        g.b([c[i] + lo[i] for i in range(3)], [c[i] + hi[i] for i in range(3)], GLOVE)
    b([hx, -hy - T, -HALF], [hx + 0.62, hy + 0.28, HALF])                      # back of the hand
    b([hx + 0.1, -hy - 0.35, HALF - 0.05], [hx + 0.55, hy + 0.05, HALF + 0.35])  # heel
    w = 2 * HALF / 4
    for i in range(4):                                                         # fingers: index in front
        z0 = -HALF + i * w
        z1 = z0 + w - 0.09
        o = (0.0, 0.07, 0.04, -0.05)[i]
        b([-hx - T - o, -hy - T - o, z0], [hx + 0.02, -hy, z1])                 # under the handle
        b([-hx - T - o, -hy - T - o, z0], [-hx, hy + 0.3 + o, z1])              # up the other side
        b([-hx - 0.3, hy, z0], [hx * (0.1, 0.35, 0.3, 0.15)[i], hy + 0.42 + o, z1])   # finger tips over the top
    b([hx * 0.45, hy - 0.05, -HALF - 0.25], [hx + 0.66, hy + 0.55, 0.35])       # thumb along the top, its tip
    b([-hx * 0.5, hy + 0.05, -HALF - 0.45], [hx * 0.5, hy + 0.62, -HALF + 0.2])  # bent over the index finger
    return g.E


def forearm(side, wrist, d):
    """wrist, cuff and sleeve from the wrist point towards d (sleeve first: armcheck)"""
    n = math.sqrt(sum(v * v for v in d))
    d = [v / n for v in d]
    a = math.degrees(math.asin(max(-1.0, min(1.0, -d[1]))))
    b = math.degrees(math.atan2(d[0], d[2]))
    rot = {"x": round(a, 2), "y": round(b, 2), "z": 0, "origin": [round(v, 3) for v in wrist]}
    L = min(24.0, 31.9 - wrist[2])
    out = [arms._box(wrist, [-1.12, -1.12, 1.9], [1.12, 1.12, L], arms.SLEEVE, dict(rot)),
           arms._box(wrist, [-1.0, -1.0, 1.3], [1.0, 1.0, 2.0], arms.CUFF, dict(rot)),
           arms._box(wrist, [-0.66, -0.6, -0.1], [0.66, 0.6, 1.4], GLOVE, dict(rot))]
    for el in out:
        for k in ("from", "to"):
            el[k] = [round(max(-16.0, min(32.0, v)), 3) for v in el[k]]
    return out


def _smooth(v):
    v = max(0.0, min(1.0, v))
    return v * v * (3 - 2 * v)


def layers(w, base_disp, frame_disp):
    """(elements shown with frame_disp, elements shown with base_disp) of the hands and arms in one frame"""
    from arms_simple import disp_map
    on, off = [], []
    for s, (c, hx, hy) in grips(w).items():
        m = 1 if s == "r" else -1
        wr = [c[0] + m * (hx + 0.3), c[1] - 0.25, c[2] + 0.35]
        el = [wr[i] + (DIR.get((w.key, s)) or (R_DIR if s == "r" else L_DIR))[i] for i in range(3)]
        cf = disp_map(c, frame_disp, base_disp)
        wf = disp_map(wr, frame_disp, base_disp)
        z1 = disp_map([c[0], c[1], c[2] + 1], frame_disp, base_disp)
        dist = math.dist(cf, c)
        if s == "r":
            free = 1.0 if w.key in TOSSED and dist > TOSS else 0.0
        else:
            ang = math.degrees(math.acos(max(-1.0, min(1.0, (z1[2] - cf[2]) / math.dist(z1, cf)))))
            free = _smooth((ang - 26) / 9)
            if w.key == "talon":                      # each hand has its own dagger
                free = 0.0
        if free > 0:
            drop = [0.0, 0.0, 0.0] if s == "r" else [-6.0 * free, -17.0 * free, 3.0 * free]
            at = c if s == "r" else cf                # the left hand lets go where it is and drops
            c2 = [at[i] + drop[i] for i in range(3)]
            wf = [c2[i] + wr[i] - c[i] for i in range(3)]
            el = [el[i] + drop[i] for i in range(3)]
            if s == "l" and free >= 0.98:
                continue                              # out of the view
            off += forearm(s, wf, [el[i] - wf[i] for i in range(3)]) + hand(s, c2, hx, hy)
        else:
            off += forearm(s, wf, [el[i] - wf[i] for i in range(3)])
            on += hand(s, c, hx, hy)
    return on, off
