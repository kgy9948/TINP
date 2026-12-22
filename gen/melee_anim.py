"""Melee inspect motions (2026-12-17, user request: "근접 무기는 F를 눌렀을 때 독특한 모션(무기별로 다르게)").

F with a melee weapon in the hand plays its own motion: the same damage-frame mechanism as the gun reload
(reload_anim: minecraft:damage 1..K picks a frame model in the hand, 0 = normal). Each frame is the normal model with
a different hand display transform (and the energy blade switches its blade off and on).

A motion is a function t (0..1) -> (rotations, translation): rotations are (axis, degrees) in the hand / camera frame
(x right, y up, z toward the eye; +x raises the tip, +y swings the tip left, +z rolls counter-clockwise), applied
after the normal display rotation; translation in 1/16 block in the same frame. The game turns it into one
rotationXYZ, so the matrix is decomposed back into x, y, z Euler angles.
"""
import copy
import math

import models
from weapons import ALL_WEAPONS

K = 36                # 2026-12-24: = reload_anim.K (gun/ins_tick maps the inspect motion onto reload_anim.K frames)


# ------------------------------------------------------------------ math
def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def seg(t, a, b):
    return ease((t - a) / (b - a))


def bump(t, a, b, c, d):
    return seg(t, a, b) * (1 - seg(t, c, d))


def rot(ax, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return {"x": [[1, 0, 0], [0, c, -s], [0, s, c]],
            "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
            "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax]


def mul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def xyz(rx, ry, rz):
    """the game's Quaternionf.rotationXYZ = Rx Ry Rz"""
    return mul(mul(rot("x", rx), rot("y", ry)), rot("z", rz))


def to_xyz(M):
    """M = Rx(a) Ry(b) Rz(c) -> (a, b, c) degrees"""
    b = math.asin(max(-1.0, min(1.0, M[0][2])))
    if abs(M[0][2]) < 0.99999:
        a = math.atan2(-M[1][2], M[2][2])
        c = math.atan2(-M[0][1], M[0][0])
    else:                                   # gimbal lock: put everything in a
        a = math.atan2(M[2][1], M[1][1])
        c = 0.0
    return math.degrees(a), math.degrees(b), math.degrees(c)


def jitter(t, a, b, n, amp):
    """quick shake between a and b (n back-and-forths)"""
    if not a <= t <= b:
        return 0.0
    return amp * math.sin((t - a) / (b - a) * n * 2 * math.pi) * (1 - abs(2 * (t - a) / (b - a) - 1)) ** 0.3


# ------------------------------------------------------------------ motions (t -> rotations, translation)
def m_knife(t):
    """toss: the knife goes up turning end over end once and is caught"""
    up = math.sin(math.pi * seg(t, 0.12, 0.86)) if 0.12 < t < 0.86 else 0.0
    spin = -360 * seg(t, 0.14, 0.84)
    dip = -0.8 * bump(t, 0.84, 0.88, 0.9, 0.98)
    return [("x", spin)], (-1.5 * up, 5.0 * up + dip, -1.0 * up)


def m_katana(t):
    """blade check: tip up in front of the face, turn the blade to look at both sides, lower"""
    r = bump(t, 0.0, 0.2, 0.8, 1.0)
    turn = 170 * bump(t, 0.25, 0.45, 0.55, 0.75)
    return [("y", turn), ("x", 72 * r)], (-4.0 * r, 1.0 * r, 2.0 * r)


def m_warhammer(t):
    """onto the shoulder, two bounces, back"""
    r = bump(t, 0.0, 0.25, 0.78, 1.0)
    b = 0.9 * (bump(t, 0.32, 0.38, 0.38, 0.46) + bump(t, 0.5, 0.56, 0.56, 0.64))
    return [("z", -14 * r), ("x", 34 * r)], (-2.5 * r, 2.6 * r + b, -1.0 * r)   # 2026-12-26: the hand stays in view


def m_reaper(t):
    """twirl the scythe once in front of the body"""
    c = bump(t, 0.0, 0.15, 0.85, 1.0)                      # turned across the view first, then spun in its plane
    return [("z", 360 * seg(t, 0.15, 0.85)), ("y", 75 * c)], (-4.0 * c, 1.5 * c, -2.0 * c)


def m_ripper(t):
    """rev the chainsaw: lift and shake"""
    r = bump(t, 0.0, 0.18, 0.8, 1.0)
    j = jitter(t, 0.22, 0.78, 9, 4.0)
    return [("z", j), ("x", 15 * r + 0.5 * j)], (0.4 * j, 0.8 * r + 0.15 * j, 0.0)


def m_slugbat(t):
    """spin the bat in the hand, then rest it on the shoulder"""
    up = bump(t, 0.0, 0.15, 0.55, 0.62)
    spin = 360 * seg(t, 0.15, 0.55)
    sh = bump(t, 0.6, 0.7, 0.8, 0.95)
    tap = -0.7 * bump(t, 0.7, 0.74, 0.74, 0.8)
    return [("y", spin), ("x", 50 * up + 42 * sh)], (-2.5 * sh, 1.0 * up + 2.4 * sh + tap, -1.0 * sh)


def m_machete(t):
    """wipe the blade: flat side to the eye, slide across twice"""
    r = bump(t, 0.0, 0.18, 0.82, 1.0)
    w = 3.0 * math.sin((seg(t, 0.22, 0.78)) * 2 * math.pi) if 0.22 < t < 0.78 else 0.0
    # 2026-12-26: the blade turns to the left, across the view (it left the screen on the right)
    return [("y", 58 * r), ("x", 10 * r)], (-1.0 * r + 0.6 * w, 0.8 * r, -1.0 * r)


def m_eblade(t):
    """power cycle: the blade goes out, flickers back on, a fast twirl"""
    r = bump(t, 0.0, 0.15, 0.85, 1.0)
    j = jitter(t, 0.5, 0.6, 3, 5.0)
    spin = 360 * seg(t, 0.62, 0.84)
    tw = bump(t, 0.56, 0.62, 0.84, 0.9)                     # across the view while it spins
    return [("z", spin + j), ("y", 65 * tw), ("x", 30 * r)], (-2.0 * r, 1.0 * r, 0.0)


def eblade_off(t):
    return 0.25 <= t < 0.5 or 0.53 <= t < 0.56


def m_baxe(t):
    """edge check: head up to the face, turn it to the edge, thumb tap"""
    r = bump(t, 0.0, 0.2, 0.8, 1.0)
    turn = 85 * bump(t, 0.28, 0.4, 0.66, 0.76)
    tap = -0.6 * (bump(t, 0.45, 0.48, 0.48, 0.52) + bump(t, 0.55, 0.58, 0.58, 0.62))
    return [("y", turn), ("x", 36 * r)], (-3.0 * r, 2.0 * r + tap, -0.5 * r)


def m_rapier(t):
    """salute: blade up before the face, then a sweep down to the side"""
    up = bump(t, 0.0, 0.2, 0.52, 0.62)
    sw = bump(t, 0.6, 0.7, 0.8, 0.98)
    return [("y", -42 * sw), ("x", 85 * up - 22 * sw)], (-4.0 * up - 1.0 * sw, 1.5 * up + 0.5 * sw, 0.5 * up)


def m_halfmoon(t):
    """the glaive turns a full circle around the hand, flat"""
    c = bump(t, 0.0, 0.15, 0.85, 1.0)
    return [("y", 360 * seg(t, 0.15, 0.85)), ("x", 10 * c)], (-1.0 * c, 1.5 * c, 0.0)


def m_talon(t):
    """twin daggers: flip to reverse grip, hold, flip back"""
    f = 180 * seg(t, 0.12, 0.32) + 180 * seg(t, 0.62, 0.82)
    c = bump(t, 0.0, 0.12, 0.82, 0.95)
    sh = jitter(t, 0.38, 0.56, 2, 3.0)
    return [("z", sh), ("x", f)], (-1.0 * c, 1.0 * c, 0.0)


def m_crusher(t):
    """ground slam: raise high, slam down, shake, back up"""
    up = seg(t, 0.05, 0.4) * (1 - seg(t, 0.44, 0.5))
    down = seg(t, 0.44, 0.5) * (1 - seg(t, 0.72, 0.95))
    j = jitter(t, 0.5, 0.68, 4, 3.0)
    return [("z", j), ("x", 72 * up - 18 * down)], (0.0, 3.0 * up - 3.0 * down + 0.2 * j, 1.0 * up - 1.5 * down)


def m_spear(t):
    """twirl the spear twice like a baton, then a thrust"""
    c = bump(t, 0.0, 0.1, 0.58, 0.66)
    th = bump(t, 0.68, 0.74, 0.76, 0.9)
    return [("z", 720 * seg(t, 0.1, 0.6)), ("y", 80 * c)], (-4.0 * c, 1.0 * c, -2.0 * c - 7.0 * th)


# key -> (ticks, motion, description for the report)
MOTIONS = {
    "knife": (30, m_knife, "공중으로 던져 한 바퀴 돌려 받기"),
    "briefcase": (36, m_machete, "옆면을 보이며 두 번 닦기"),
    "skillet": (36, m_machete, "옆면을 보이며 두 번 닦기"),
    "crowbar": (36, m_machete, "옆면을 보이며 두 번 닦기"),
    "katana": (44, m_katana, "칼끝을 세워 얼굴 앞에서 칼날 앞뒤 살피기"),
    "warhammer": (44, m_warhammer, "어깨에 걸치고 두 번 튕기기"),
    "reaper": (40, m_reaper, "몸 앞에서 낫을 한 바퀴 돌리기"),
    "ripper": (36, m_ripper, "들어 올려 시동 걸고 부르르 떨기"),
    "slugbat": (40, m_slugbat, "손 안에서 한 바퀴 돌리고 어깨에 툭 얹기"),
    "machete": (36, m_machete, "날 옆면을 보이며 두 번 닦기"),
    "eblade": (40, m_eblade, "칼날이 꺼졌다 깜빡이며 다시 켜지고 빠르게 돌리기"),
    "baxe": (40, m_baxe, "도끼날을 얼굴 앞으로, 날을 돌려 엄지로 두 번 툭"),
    "rapier": (40, m_rapier, "칼을 세워 경례, 옆으로 내려 긋기"),
    "halfmoon": (40, m_halfmoon, "자루를 수평으로 한 바퀴 돌리기"),
    "talon": (34, m_talon, "두 단검을 역수로 뒤집었다가 다시 바로 잡기"),
    "crusher": (48, m_crusher, "높이 들었다 바닥을 내려찍고 진동"),
    "spear": (40, m_spear, "바통처럼 두 바퀴 돌리고 앞으로 찌르기"),
}
HAND_CTX = ["firstperson_righthand", "firstperson_lefthand", "thirdperson_righthand", "thirdperson_lefthand"]


def has_motion(w):
    return w.cls == "melee" and w.key in MOTIONS


def ticks(w):
    return MOTIONS[w.key][0]


def frame_display(display, t, motion, pivot=None):
    """pivot (fitted model px): the first-person turn goes about this point - the right hand - not the model's middle"""
    rots, tr = motion(t)
    M = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for ax, deg in rots:                     # listed outermost first: M = R1 R2 ...
        M = mul(M, rot(ax, deg))
    D = copy.deepcopy(display)
    for ctx, k in (("firstperson_righthand", 1.0), ("firstperson_lefthand", 1.0),
                   ("thirdperson_righthand", 0.6), ("thirdperson_lefthand", 0.6)):
        d = D[ctx]
        a, b, c = to_xyz(mul(M, xyz(*d["rotation"])))      # the game mirrors the left hand itself
        if pivot and ctx.startswith("firstperson"):
            q = [(pivot[i] / 16 - 0.5) * d["scale"][i] * 16 for i in range(3)]
            M0 = xyz(*d["rotation"])
            M1 = mul(M, M0)
            d["translation"] = [d["translation"][i] + sum((M0[i][j] - M1[i][j]) * q[j] for j in range(3)) for i in range(3)]
        d["rotation"] = [round(a, 2), round(b, 2), round(c, 2)]
        d["translation"] = [round(d["translation"][i] + tr[i] * k, 2) for i in range(3)]
    return D


def blade_idx(w):
    """energy blade: the glowing elements in front of the hilt (z <= 10.3 in the unfitted model)"""
    E = models.attach(models.melee(w))
    return {i for i, e in enumerate(E) if e.get("light_emission") and max(e["from"][2], e["to"][2]) <= 10.31}


def frames(w, display):
    """[(elements, display)] for frames 1..K"""
    E = models.weapon_model(w)
    _, motion, _ = MOTIONS[w.key]
    off = blade_idx(w) if w.key == "eblade" else set()
    out = []
    import melee_hands                           # 2026-12-26: turn about the right hand (the thrown knife: as before)
    pivot = None if w.key in melee_hands.TOSSED else melee_hands.grips(w)["r"][0]
    for i in range(1, K + 1):
        t = (i - 0.5) / K
        els = [e for j, e in enumerate(E) if not (j in off and eblade_off(t))]
        out.append((els, frame_display(display, t, motion, pivot)))
    return out
