"""First-person arms for the weapons whose models have no gun anchor (2026-12-25, user request "특수 무기 및 근접
무기들에도 손 모델을 넣어줘"): melee weapons, launchers and the self-drawn special weapons (flamethrowers, cryo, ...).

Hand points come from the weapon's own shape (bounding boxes of its elements, model px before fit):
  melee     right hand on the handle at the butt end (+z), left hand further up the handle for two-handed weapons;
            the briefcase is carried by its handle
  launcher  right hand under the rear of the body, left hand under the front (shoulder-fired)
The arms (arms.arm: sleeve, cuff, glove) are baked into first-person frame models (wf/<key>/<i>); every frame uses the
same display as the weapon frame, so the hands stay on the weapon through the melee inspect motions and the reload
frames (parts that move during a reload are not followed: launcher / special reloads keep the hands where they hold).
Third person, GUI, ground and item frames show the weapon without arms (wr/<key>/<i> and the base model).
"""
import models
import reload_anim as R
import arms
from models import X

def _boxes(E):
    out = []
    for e in E:
        lo = [min(e["from"][i], e["to"][i]) for i in range(3)]
        hi = [max(e["from"][i], e["to"][i]) for i in range(3)]
        out.append((lo, hi))
    return out


# per weapon: glove boxes (relative to the hand, in the glove's frame) and grip angles, filled by points()
INFO = {}


SIDE_HOLD = {"swarm", "hornet", "titanic"}           # box launchers: left hand on the box side


def shape_points(w):
    """launchers / self-drawn specials: under the rear and the front of the body"""
    E = R.raw_model(w)
    delta = R.fit_delta(E)
    B = _boxes(E)
    zmin, zmax = min(lo[2] for lo, hi in B), max(hi[2] for lo, hi in B)
    L = zmax - zmin

    def under(z):
        ys = [lo[1] for lo, hi in B if lo[2] <= z <= hi[2] and abs((lo[0] + hi[0]) / 2 - X) < 3.5]
        return (min(ys) if ys else min(lo[1] for lo, hi in B)) - 0.3
    zr, zf = zmin + 0.72 * L, zmin + 0.36 * L
    right, left = [X, under(zr), zr], [X, under(zf), zf]
    info = {}
    # 2026-12-25 (second audit: swarm's hands inside the box): grips that hang under the body (narrow, at least 1.5 px
    # tall, top at the body's bottom) take the hands, the rear one the right hand
    # the body: wide or long elements (pulsar is narrow but long)
    big = [(lo, hi) for lo, hi in B if (hi[0] - lo[0]) > 3.0 or ((hi[2] - lo[2]) > 6.0 and (hi[1] - lo[1]) > 1.5)]
    body_lo = min(lo[1] for lo, hi in big) if big else None
    grips = []
    # 2026-12-25 (third audit: nightbolt / pulsar gloves floated under their grips): every shape weapon; specials take
    # only the right hand there
    if body_lo is not None:
        for e in E:
            C = models._corners(e)
            lo = [min(q[k] for q in C) for k in range(3)]
            hi = [max(q[k] for q in C) for k in range(3)]
            if hi[1] <= body_lo + 0.8 and hi[0] - lo[0] <= 1.6 and hi[1] - lo[1] >= 1.5 and abs((lo[0] + hi[0]) / 2 - X) < 1.0:
                r = e.get("rotation")
                ang = r["angle"] if r and r.get("axis") == "x" else 0.0
                grips.append(((lo[2] + hi[2]) / 2, lo, hi, ang))
    grips.sort(key=lambda g: -g[0])
    if len(grips) > 1 and grips[0][0] - grips[1][0] < 4.0:     # two grips side by side (a trigger group): one hand
        grips = grips[:1]
    if w.cls != "launcher":
        grips = grips[:1]
    for nm, g in zip(("r", "l"), grips[:2]):
        _z, lo, hi, ang = g
        p = [X, (lo[1] + hi[1]) / 2 + 0.3, (lo[2] + hi[2]) / 2]
        hh = min((hi[1] - lo[1]) / 2, 1.6)
        info[nm + "box"] = ([lo[0] - X - 0.3, -hh - 0.2, -0.95], [hi[0] - X + 0.3, hh - 0.2, 0.95])
        info[nm + "ang"] = ang
        if nm == "r":
            right = p
        else:
            left = p
    if w.key in SIDE_HOLD and body_lo is not None:
        # 2026-12-25 (second audit: the hands were hidden under the box): the left hand flat on the box's left side,
        # which faces the eye; the right hand stays on the rear grip
        wide = [(lo, hi) for lo, hi in B if (hi[0] - lo[0]) > 3.0]
        xlo = min(lo[0] for lo, hi in wide)
        ylo, yhi = min(lo[1] for lo, hi in wide), max(hi[1] for lo, hi in wide)
        left = [xlo - 0.42, (ylo + yhi) / 2 - 0.4, left[2] if left else zf]
        info["lbox"] = ([-0.55, -1.2, -1.05], [0.45, 1.2, 1.05])
        info.pop("lang", None)
    INFO[w.key] = info
    return E, delta, right, left


# bow: from the right, clear of the lower limb
R_OFF_KEY = {"raptor": (12.0, -13.0, 5.0)}


def arm_elements(right, left, delta, key=None):
    from rp import DISPLAY
    return frame_arms(right, left, delta, DISPLAY, DISPLAY, key=key)


def points(w):
    if w.cls == "melee":                            # 2026-12-26: gen/melee_hands.py
        import melee_hands
        E = melee_hands.raw(w)
        delta = R.fit_delta(E)
        g = melee_hands.grips(w)
        return E, delta, [g["r"][0][i] - delta[i] for i in range(3)], None
    return shape_points(w)


# ---- 2026-12-25 (second audit: long snipers / long melee / the case ran off the screen, huge glove near the camera):
# the first-person position of each weapon is moved so its right hand sits where it sits on a normal gun / knife
_FP_REF = {}
GUN_REF, MELEE_REF = "falcon", "katana"


def _view(p, D):
    T = D["firstperson_righthand"]
    rx, ry, rz = T["rotation"]
    M = R.mul(R.rotm("x", rx), R.mul(R.rotm("y", ry), R.rotm("z", rz)))
    q = R.mv(M, [(p[i] / 16 - 0.5) * T["scale"][i] for i in range(3)])
    return [T["translation"][i] / 16 + q[i] for i in range(3)]


def _screen(v):
    z = -0.72 + v[2]
    f = 1.0 / 0.7002075382097097                   # 1 / tan(35 deg)
    return (0.56 + v[0]) / -z * f, (-0.52 + v[1]) / -z * f


def pistol_hands(w):
    """2026-12-25 (second audit: twinfang without arms, verdict's grip outside the glove): non-attachment pistols and
    revolvers drawn by the gun code hold the grip like the other pistols -> (delta, right, left, grip angle, glove box)
    or None. Twinfang has no support hand (its look-alike in the left hand mirrors the right arm)."""
    import attach
    import arms
    if w.cls == "melee" or attach.armable(w):
        return None
    E, A = attach.anchor(w)
    if A.get("kind") not in ("pistol", "revolver"):
        return None
    P = arms.Pts(w, E, A)
    return R.fit_delta(E), list(P.grip), (None if w.id == 7 else list(P.holds[0])), P.gang, P.grip_box


def right_hand(w):
    """the right hand point (fitted model px) of the still model"""
    import attach
    import arms
    if attach.armable(w) or pistol_hands(w):
        E, A = attach.anchor(w)
        return [arms.Pts(w, E, A).grip[i] + R.fit_delta(E)[i] for i in range(3)]
    _E, delta, right, _l = points(w)
    return [right[i] + delta[i] for i in range(3)]


FP_LIMIT = {"gun": (1.10, -0.60), "melee": (1.35, -0.62)}
# (screen x, screen y, depth change): the case hangs from the hand at the side, a little further away
FP_AT = {"briefcase": (1.0, -0.36, -0.10)}
FP_SCALE = {"briefcase": 0.72}


def fp_shift(w, display):
    """translation (display units) added to the first-person transforms, or None"""
    import weapons
    from rp import DISPLAY
    grp = "melee" if w.cls == "melee" else "gun"
    if grp not in _FP_REF:                         # the reference weapons in the shared display
        _FP_REF[grp] = _view(right_hand(weapons.BY_KEY[GUN_REF if grp == "gun" else MELEE_REF]), DISPLAY)
    v = _view(right_hand(w), display)
    sx, sy = _screen(v)
    if w.key in FP_AT:
        tx, ty, dz = FP_AT[w.key]
        ref = [0.0, 0.0, v[2] + dz]
        z = -0.72 + ref[2]
        f = 0.7002075382097097
        ref = [tx * -z * f - 0.56, ty * -z * f + 0.52, ref[2]]
    else:
        lx, ly = FP_LIMIT[grp]
        if sx <= lx and sy >= ly:
            return None
        ref = _FP_REF[grp]
    return [round((ref[i] - v[i]) * 16, 2) for i in range(3)]


def wdisplay(w, display):
    """the weapon's display: the shared one, first person moved by fp_shift"""
    import copy
    if w.key in FP_SCALE:
        display = copy.deepcopy(display)
        for ctx in ("firstperson_righthand", "firstperson_lefthand"):
            display[ctx]["scale"] = [round(v * FP_SCALE[w.key], 3) for v in display[ctx]["scale"]]
    d = fp_shift(w, display)
    if not d:
        return display
    D = copy.deepcopy(display)
    for ctx in ("firstperson_righthand", "firstperson_lefthand"):
        # the game mirrors the left hand itself (reload_anim.frame_display): the same offsets for both
        D[ctx]["translation"] = [round(D[ctx]["translation"][i] + d[i], 2) for i in range(3)]
    return D


# ---- frames: the arms keep the normal (base) display; the hand goes to where the handle is in this frame
def _M(T):
    rx, ry, rz = T["rotation"]
    return R.mul(R.rotm("x", rx), R.mul(R.rotm("y", ry), R.rotm("z", rz)))


def disp_map(p, src, dst):
    """a point of a model shown with display src, as model coordinates under display dst (first person)"""
    S, D = src["firstperson_righthand"], dst["firstperson_righthand"]
    q = [(p[i] / 16 - 0.5) * S["scale"][i] for i in range(3)]
    wv = R.mv(_M(S), q)
    wv = [wv[i] + (S["translation"][i] - D["translation"][i]) / 16 for i in range(3)]
    Md = _M(D)
    MdT = [[Md[j][i] for j in range(3)] for i in range(3)]
    q2 = R.mv(MdT, wv)
    return [(q2[i] / D["scale"][i] + 0.5) * 16 for i in range(3)]


TOSS = 7.0                                         # px: a handle further than this from the hand = thrown, hand stays
TOSSED = {"knife"}                                 # motions that throw the weapon (melee_anim: "공중으로 던져 ... 받기")


GLOVE_SCALE = {}                                   # per key; melee default MELEE_GLOVE
MELEE_GLOVE = 0.62                                 # 2026-12-25 (audit: gloves twice the handle) - a fist around a handle


def frame_arms(right, left, delta, base_disp, frame_disp, toss=False, key=None, gang=None, gbox=None):
    """arm elements (shown with base_disp) for a weapon frame shown with frame_disp"""
    from weapons import BY_KEY
    melee = key in BY_KEY and BY_KEY[key].cls == "melee"
    GLOVE_SCALE.setdefault(key, MELEE_GLOVE)
    info = INFO.get(key, {})
    out = []
    for nm, hand, off in (("r", right, R_OFF_KEY.get(key, arms.R_OFF)), ("l", left, arms.L_OFF)):
        if not hand:
            continue
        hb = [hand[i] + delta[i] for i in range(3)]                 # the hand in the base frame (fitted coords)
        hf = disp_map(hb, frame_disp, base_disp)                    # where the handle is now, seen in base coords
        if toss and sum((hf[i] - hb[i]) ** 2 for i in range(3)) > TOSS * TOSS:
            hf = hb
        elbow = [hb[i] + off[i] for i in range(3)]
        box = info.get(nm + "box")
        ang = info.get(nm + "ang")
        if nm == "r" and gbox is not None:
            box, ang = gbox, gang
        out += arms.arm(hf, elbow, [0.0, 0.0, 0.0], ang if box is not None else None,
                        gs=GLOVE_SCALE.get(key, 1.0) if melee else 1.0, glove_box=box)
    return out
