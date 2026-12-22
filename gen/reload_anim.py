"""Reload animations (2026-12-17 in the G:/TINP_RELOAD copy, merged into G:/TINP on 2026-12-24).

User request: "각 무기별로 장전 (산탄총 삽탄, 저격소총 삽탄, 탄창 뺐다가 끼우기 등) 모션을 추가해 줘."

How it works
- Every weapon that reloads gets K frame models (assets/tinp/models/item/wr/<key>/<1..K>.json). Each frame is the
  weapon model with its parts moved (magazine, slide, bolt, pump, cylinder, barrel...), extra elements (shells,
  rounds, a new magazine) and a tilted display transform for the hands.
- The item model definition (assets/tinp/items/w/<key>.json) picks the frame with range_dispatch on the item's
  minecraft:damage value, only in the hand display contexts; GUI / ground / item frames always show the normal model.
- Why damage and not custom_model_data: in 26.3 the held item plays the "swap" animation (the gun dips out of view
  and comes back) whenever any component changes, except minecraft:damage (DataComponents: damage is the only
  component built with ignoreSwapAnimation, FirstPersonHandsAndItems.shouldInstantlyReplaceVisibleItem). So the
  datapack can change the frame every few ticks without the gun bobbing. Weapons get minecraft:unbreakable so the
  durability bar never shows (ItemStack.isDamageableItem is false with unbreakable).
- The datapack (dp_core gun/reload_*) sets damage = frame 1..K from the reload progress and 0 when the reload ends,
  is cancelled, on death and on every weapon switch.

The parts are tagged by models.py when models.TAG is on (e["_s"]); with TAG off the normal models are unchanged.
Element rotation math is the 26.3 one: single axis = Matrix4f.rotation(angle, +axis) (right hand), the x/y/z form =
Matrix4f.rotationZYX(z, y, x) = Rz * Ry * Rx, applied around "origin".
"""
import copy
import hashlib
import json
import math

import melee_anim
import models
from models import X, BY, CLASS_DEF, SPEC, G
from weapons import ALL_WEAPONS

MAXD = 96             # max_damage of TINP weapons (2026-12-17: room for 2 x K reload frames + the per-shot cycle; carrot_on_a_stick default 25)
K = 36                # 2026-12-24: 16 -> 24 ("더 부드럽게") -> 36 ("장전 모션이 어색해", one frame per tick up to 36-tick reloads) (damage 1..K; carrot_on_a_stick max_damage is 25)
# 2026-12-17 (user request): weapons loaded one round at a time (tube / pump / port / lever / bolt / break) reload
# only the missing rounds: frames 1..FI = opening (tilt in, bolt back, barrels open), FI+1..FI+FL = ONE round going
# in (the datapack plays this loop once per missing round), the rest = closing (pump / bolt / barrels, tilt out).
# PHASE = (end of opening, end of the round loop) on the pose time line 0..1.
FI, FL = 9, 18                       # 2026-12-24: 4, 8 -> 9, 18 (K 36)
PHASE = {"pump": (0.14, 0.78), "tube": (0.14, 0.78), "port": (0.14, 0.78), "lever": (0.14, 0.78),
         "bolt": (0.22, 0.80), "break": (0.36, 0.78)}
HAND_CTX = ["firstperson_righthand", "firstperson_lefthand", "thirdperson_righthand", "thirdperson_lefthand"]
LAUNCHER_OWN = ("jupiter", "thunder", "swarm", "hornet", "locust", "sticky", "meteor", "titanic",
                "comet", "rumbler", "novarl", "mortar", "drummer", "lancet")   # 2026-12-17: own launcher models
SPECIAL_OWN = ("inferno", "blizzard", "cryo", "frostray", "nightbolt", "raptor", "taser", "stunner", "arclight", "pulsar", "tesla",
               "harpoon", "nailstorm")
ARCLIGHT = dict(sch="arc", hg="none", hgl=0.5, bl=8.0, bar="coil", mag="cell", ml=2.8, stock="pad", opt="holo",
                muz="glow", ex=("coil3", "battery"))


# ------------------------------------------------------------------ small math
def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def seg(t, a, b):
    return ease((t - a) / (b - a))


def bump(t, a, b, c, d):
    """0 before a, up to 1 at b, 1 until c, back to 0 at d"""
    return seg(t, a, b) * (1 - seg(t, c, d))


def rotm(ax, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if ax == "x":
        return [[1, 0, 0], [0, c, -s], [0, s, c]]
    if ax == "y":
        return [[c, 0, s], [0, 1, 0], [-s, 0, c]]
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]


def mul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def mv(A, v):
    return [sum(A[i][k] * v[k] for k in range(3)) for i in range(3)]


I3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]


def elem_rot(e):
    """(matrix, origin, single axis or None) of an element's own rotation"""
    r = e.get("rotation")
    if not r:
        return I3, None, None
    if "axis" in r:
        return rotm(r["axis"], r["angle"]), list(r["origin"]), r["axis"]
    M = mul(rotm("z", r.get("z", 0)), mul(rotm("y", r.get("y", 0)), rotm("x", r.get("x", 0))))
    return M, list(r["origin"]), "euler"


def euler_zyx(M):
    """M = Rz(c) Ry(b) Rx(a) -> (a, b, c) degrees"""
    b = math.asin(max(-1.0, min(1.0, -M[2][0])))
    a = math.atan2(M[2][1], M[2][2])
    c = math.atan2(M[1][0], M[0][0])
    return math.degrees(a), math.degrees(b), math.degrees(c)


def move(e, t=(0, 0, 0), rot=None):
    """Move one element: first rot = (axis, degrees, origin) around origin, then translate by t."""
    e = copy.deepcopy(e)
    if rot is None:
        for k in ("from", "to"):
            e[k] = [round(e[k][i] + t[i], 3) for i in range(3)]
        if "rotation" in e:
            e["rotation"]["origin"] = [round(e["rotation"]["origin"][i] + t[i], 3) for i in range(3)]
        return e
    ax2, ang2, o2 = rot
    R2 = rotm(ax2, ang2)
    R1, o1, ax1 = elem_rot(e)
    if o1 is None:
        o1 = list(o2)
    # p' = R2 (R1 (p - o1) + o1 - o2) + o2 + t  ==  (R2 R1)(p - o1) + o1 + tv
    q = mv(R2, [o1[i] - o2[i] for i in range(3)])
    tv = [q[i] + o2[i] - o1[i] + t[i] for i in range(3)]
    for k in ("from", "to"):
        e[k] = [round(e[k][i] + tv[i], 3) for i in range(3)]
    org = [round(o1[i] + tv[i], 3) for i in range(3)]
    if ax1 is None or ax1 == ax2:
        ang = (e["rotation"]["angle"] if ax1 else 0) + ang2
        e["rotation"] = {"angle": round(ang, 2), "axis": ax2, "origin": org}
    else:
        a, b, c = euler_zyx(mul(R2, R1))
        e["rotation"] = {"x": round(a, 2), "y": round(b, 2), "z": round(c, 2), "origin": org}
    return e


def center(e):
    return [(e["from"][i] + e["to"][i]) / 2 for i in range(3)]


# ------------------------------------------------------------------ extra elements (shells, rounds, magazines)
def box(f, t, m, rot=None, glow=False):
    g = G()
    return g.b(f, t, m, rot=rot, glow=glow)


def shell(x, y, z, m="red", base="gold", ln=1.4, w=0.66, along="z"):
    """a shotgun shell / cartridge centred at x,y with its base at z (pointing to -z)"""
    h = w / 2
    if along == "z":
        return [box([x - h, y - h, z - ln], [x + h, y + h, z - 0.3], m),
                box([x - h - 0.04, y - h - 0.04, z - 0.3], [x + h + 0.04, y + h + 0.04, z], base)]
    # pointing down (-y), base on top at y
    return [box([x - h, y - ln, z - h], [x + h, y - 0.3, z + h], m),
            box([x - h - 0.04, y - 0.3, z - h - 0.04], [x + h + 0.04, y, z + h + 0.04], base)]


def cartridge(x, y, z, ln=1.5):
    """rifle round lying along z: brass case + copper tip, base at z"""
    return [box([x - 0.26, y - 0.26, z - ln * 0.7], [x + 0.26, y + 0.26, z], "gold"),
            box([x - 0.17, y - 0.17, z - ln], [x + 0.17, y + 0.17, z - ln * 0.7], "copper")]


# ------------------------------------------------------------------ weapon geometry
def spec_of(w):
    """the spec long_gun() would use for this weapon (None when it has its own model function)"""
    if w.cls == "melee" or w.cls == "pistol":
        return None
    if w.cls == "launcher":
        return None if w.key in LAUNCHER_OWN else SPEC.get(w.key, dict(sch="od"))
    if w.cls == "special":
        if w.key == "arclight":
            return ARCLIGHT
        return None if w.key in SPECIAL_OWN else SPEC.get(w.key, dict(sch="blk"))
    return SPEC.get(w.key, {})


def geo(w):
    """long-gun layout numbers (same formulas as models.long_gun)"""
    S = spec_of(w)
    D = dict(CLASS_DEF[S.get("cls", w.cls if w.cls in CLASS_DEF else "rifle")])
    D.update(S)
    lay = D.get("lay", "std")
    RB = 9.5
    RF = RB - D["rl"]
    GZ = RB - 0.8
    if lay in ("bull", "p90"):
        RF = -0.5
        GZ = RF + 3.3
        RB = RF + D.get("blen", 14.5)
    HF = RF - D["hgl"]
    return dict(D=D, lay=lay, RB=RB, RF=RF, GZ=GZ, HF=HF, front=HF - D["bl"], hw=D["w"] / 2, rh=D.get("rh", 11.0),
                ex=set(D.get("ex", ())))


def raw_model(w):
    """tagged elements before fit()"""
    models.TAG = True
    try:
        if w.cls == "launcher":
            E = models.launcher(w)
        elif w.cls == "special":
            E = models.special(w)
        elif w.cls == "pistol":
            E = models.pistol(w, SPEC.get(w.key, {}))
        else:
            E = models.long_gun(w, SPEC.get(w.key, {}))
    finally:
        models.TAG = False
    return models.attach(E)                     # same as models.weapon_model (loose parts slid on)


def kind(w):
    """animation kind and its parameters"""
    if w.cls == "melee" or not w.mag:
        return None, {}
    k = w.key
    if w.cls == "pistol":
        sk = SPEC.get(k, {}).get("kind", "auto")
        return {"auto": "pistol", "revolver": "revolver", "flare": "break"}[sk], {}
    own = {"inferno": ("mag", "down"), "blizzard": ("mag", "down"), "cryo": ("mag", "down"),
           "nightbolt": ("ammo", "back"), "raptor": ("ammo", "nock"), "taser": ("mag", "fwd"),
           "stunner": ("mag", "fwd"), "pulsar": ("mag", "up"), "tesla": ("mag", "up"), "harpoon": ("ammo", "fwd"),
           "frostray": ("mag", "down"), "nailstorm": ("mag", "down"), "jupiter": ("ammo", "fwd"), "thunder": ("cyl", None),
           "swarm": ("ammo", "fwd"), "hornet": ("ammo", "fwd"), "locust": ("ammo", "fwd"),
           "sticky": ("mag", "down"), "meteor": ("muzzle", None), "titanic": ("muzzle", None),
           "comet": ("ammo", "fwd"), "rumbler": ("mag", "down"), "novarl": ("muzzle", None), "mortar": ("mag", "up"),
           "drummer": ("cyl", None), "lancet": ("muzzle", None)}
    if (w.cls == "launcher" and k in LAUNCHER_OWN) or (w.cls == "special" and k in SPECIAL_OWN and k != "arclight"):
        a, d = own[k]
        return a, {"dir": d}
    G_ = geo(w)
    D, ex = G_["D"], G_["ex"]
    mg = D["mag"]
    if mg == "tube":
        if "lever" in ex:
            return "lever", {}
        return ("pump" if D["hg"] == "pump" else "tube"), {}
    if mg == "none":
        if "drumside" in ex:
            return "mag", {"dir": "left"}
        if w.cls == "shotgun":
            return ("break" if w.mag <= 2 else "port"), {}
        if w.cls == "launcher":
            return "muzzle", {}
        return "bolt", {}
    if w.cls == "sniper" and G_["lay"] not in ("bull", "p90") and ("bolt" in ex or (w.mode == "S" and w.cd >= 20)):
        return "bolt", {}
    d = {"top": "up", "pan": "up", "side": "left", "helix": "fwd"}.get(mg, "down")
    return "mag", {"dir": d}


def dual(w):
    """2026-12-17 (user request): a sniper / shotgun with a box magazine that can also be topped up one round at a
    time: empty -> the whole magazine is changed (frames 1..K), rounds left -> the missing rounds go in one at a time
    through the open action (frames K+1..2K, the bolt timeline). Drums and energy cells only change the magazine."""
    k = kind(w)[0]
    if w.cls not in ("sniper", "shotgun") or k not in ("bolt", "mag"):
        return False
    return geo(w)["D"]["mag"] in ("stick", "pmag")


def twin_break(w):
    """a break-action gun with two barrels (2026-12-17 user report: the reload pushed one shell into the upper barrel
    per missing round, the lower barrel never got one): both barrels are loaded together in one pass"""
    return kind(w)[0] == "break" and w.cls != "pistol" and geo(w)["D"].get("bar") == "twin"


def shell_by_shell(w):
    """loaded one round at a time: reload time and the round loop follow the number of missing rounds"""
    return kind(w)[0] in PHASE and not dual(w) and not twin_break(w)


CYC = 16               # 2026-12-24: 8 -> 16 (smoother); lever cycle frames after each shot (frames K+1..K+CYC, 2026-12-17 user request)


# bolt-action snipers (2026-12-17 user request: the bolt is worked after every shot); semi-autos and railguns are not
BOLT_ACTION = {"longbow", "behemoth", "halo", "ghost", "specter", "seraph", "whisper", "eclipse", "stormbow",
               "kingfisher", "heron", "peregrine"}


def cycles(w):
    """1 = lever, 2 = pump, 3 = bolt: worked after every shot (gun/lc_start)"""
    if w.key in BOLT_ACTION:
        return 3
    if kind(w)[0] == "revolver":                             # 5: recoil kick + the thumb cocks the hammer
        return 5
    c = {"lever": 1, "pump": 2}.get(kind(w)[0], 0)
    if c:
        return c
    # 2026-12-17 (user requests "쏠 때마다 슬라이드 움직이는 모션", then "모든 총기에"): every gun moves on every shot —
    # pistols' slide (6), flare / break-action kick (4), revolver launcher kick (5), everything else the bolt carrier
    # blows back (7). Full-auto fire does not restart a running cycle (gun/fire), so the bolt keeps cycling.
    k = kind(w)[0]
    if k is None:
        return 0
    if k == "pistol":
        return 6
    if k == "break":
        return 4
    if k == "cyl":
        return 5
    return 7


def cyc_base(w):
    """frames before the cycle frames (the reload frames)"""
    return 2 * K if dual(w) else K


def nframes(w):
    return cyc_base(w) + (CYC if cycles(w) else 0)


def frame_times(w, k=None):
    """pose time of each frame 1..K"""
    k = k or kind(w)[0]
    if k not in PHASE:
        return [(i - 0.5) / K for i in range(1, K + 1)]
    a, b = PHASE[k]
    fo = K - FI - FL
    return ([a * (i - 0.5) / FI for i in range(1, FI + 1)] + [a + (b - a) * (i - 0.5) / FL for i in range(1, FL + 1)]
            + [b + (1 - b) * (i - 0.5) / fo for i in range(1, fo + 1)])


def frames_needed(w):
    return kind(w)[0] is not None or melee_anim.has_motion(w)


# ------------------------------------------------------------------ poses
# A pose: parts {tag: (translation, rotation or None)}, hide {tags}, extra [elements], disp (rx, ry, rz, tx, ty, tz)
DIRS = {"down": (0, -1, 0), "up": (0, 1, 0), "left": (-1, 0, 0), "fwd": (0, 0, -1), "back": (0, 0, 1)}
TILT_MAG = (-10, 0, -30, 0.5, -1.2, 0)     # show the magazine well: cant the gun, bottom toward the eye
TILT_UNDER = (-6, 0, -48, -0.5, -0.8, 0)   # show the underside loading port (shotgun tubes)
TILT_RIGHT = (-10, 0, 50, 0, -0.6, 0)      # roll the right side (bolt, side gate) up into view
TILT_LEFT = (-6, 10, 24, 0, -0.8, 0)       # show the left side (revolver cylinder)
TILT_UP = (24, 0, 0, 0, -1.6, 0)           # muzzle up (loading from the front)
TILT_BREAK = (16, 0, 12, 0, -1.4, 0)


def sc(v, k):
    return tuple(a * k for a in v)


def add(*vs):
    return tuple(sum(x) for x in zip(*vs))


def mag_offset(t, far=8.0, near=2.2):
    """2026-12-24 (user report "장전 모션이 어색해"): the old magazine is released (a short slide out), then falls with
    gravity (accelerating) until it is gone; the new one comes up from below (ease-out), stops just short and is
    seated with a firm push. None = not drawn."""
    if t < MAG_GONE:
        f = max(0.0, (t - MAG_REL) / (MAG_GONE - MAG_REL))
        return seg(t, MAG_REL - 0.04, MAG_REL + 0.02) * near + f * f * far
    if t < MAG_NEW:
        return None
    up = 1 - seg(t, MAG_NEW, MAG_SEAT - 0.05)                # rises fast, slows down
    return up * far * 0.9 + (1 - seg(t, MAG_SEAT - 0.05, MAG_SEAT)) * near


def mag_tumble(t):
    """the falling old magazine turns over a little (degrees about x)"""
    if t < MAG_REL or t >= MAG_GONE:
        return 0.0
    f = (t - MAG_REL) / (MAG_GONE - MAG_REL)
    return 35.0 * f * f


# magazine reload time line (shared with gen/arms.py): the hand reaches the magazine, release, old one gone,
# new one appears from below (in the hand), seated, then the bolt / slide is closed
MAG_REACH, MAG_REL, MAG_GONE, MAG_NEW, MAG_SEAT = 0.10, 0.20, 0.36, 0.50, 0.62


def polish(t, disp, kind):
    """2026-12-24: anticipation (the gun dips back a little before it turns), a jolt when the magazine is seated, and an
    eased settle with a small overshoot at the end - added to every reload pose"""
    rx, ry, rz, tx, ty, tz = disp
    antic = bump(t, 0.0, 0.04, 0.05, 0.11)
    rx, ty, tz = rx + 4 * antic, ty - 0.35 * antic, tz + 0.5 * antic
    if kind in ("mag", "pistol"):
        seat = bump(t, MAG_SEAT - 0.01, MAG_SEAT + 0.01, MAG_SEAT + 0.02, MAG_SEAT + 0.08)
        rx, ty = rx + 5 * seat, ty + 0.45 * seat
    over = bump(t, 0.93, 0.965, 0.975, 1.0)
    rx, rz, ty = rx - 2.5 * over, rz + 3 * over, ty - 0.2 * over
    return (rx, ry, rz, tx, ty, tz)


# MP5-style "HK slap" (2026-12-17 user request): the charging handle is locked back first, the magazine changed, then
# the handle slapped down and the bolt slams home
SLAP = {"wasp", "tango", "trio", "ranger", "kodiak", "swarmer", "gadfly", "rook"}
# 2026-12-24 (user report "탄창 교체 후 장전 손잡이를 너무 빨리 당겨"): magazine seated at MAG_SEAT 0.62, the hand
# travels to the handle (0.64..0.72), pulls it back over 0.72..0.82, holds 0.82..0.86, lets go, the bolt slams home
BOLT_CLOSE_T = 0.89          # when the bolt closes in a magazine reload (gun/rl_anim plays the click at this frame)
CH_REACH, CH_PULL, CH_HOLD, CH_LET = 0.64, 0.72, 0.82, 0.86


def pose_mag(w, t, prm, E):
    d = DIRS[prm.get("dir", "down")]
    tilt = bump(t, 0.0, 0.14, 0.62, 0.70)                        # magwell toward the eye until the seat
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc(TILT_MAG, tilt)}
    o = mag_offset(t)
    if o is None:
        p["hide"].add("mag")
    else:
        rot = None
        tb = mag_tumble(t)
        if tb:
            mE = [e for e in E if e.get("_s") == "mag"]
            if mE:
                zs = [c for e in mE for c in (e["from"][2], e["to"][2])]
                ys = [c for e in mE for c in (e["from"][1], e["to"][1])]
                rot = ("x", tb, (X, max(ys), (min(zs) + max(zs)) / 2))
        p["parts"]["mag"] = (sc(add(d, (0.0, 0.0, -0.1)), o), rot)
    if w.key in SLAP:
        # handle pulled back and up into its notch at the start, held open, slapped down at the end
        # 2026-12-24: the hand reaches the handle after the seat (CH_REACH..CH_PULL), lifts it out of the notch, the
        # slap knocks it down and the bolt runs home at BOLT_CLOSE_T
        back = seg(t, 0.03, 0.09) * (1 - seg(t, CH_LET, BOLT_CLOSE_T))
        notch = seg(t, 0.08, 0.11) * (1 - seg(t, CH_HOLD, CH_LET))
        p["parts"]["ch"] = ((0, 0.35 * notch, 2.6 * back), None)
        p["parts"]["bolt"] = ((0, 0, 2.6 * back), None)
        show = bump(t, CH_REACH, CH_PULL, 0.92, 0.98)
        slap = bump(t, CH_HOLD, CH_LET, CH_LET + 0.01, BOLT_CLOSE_T)   # the hand comes down on it
        jolt = bump(t, BOLT_CLOSE_T - 0.01, BOLT_CLOSE_T + 0.01, 0.92, 0.98)
        rx, ry, rz, tx, ty, tz = p["disp"]
        p["disp"] = (rx, ry, rz + 18 * show, tx, ty - 0.25 * show, tz)
        rx, ry, rz, tx, ty, tz = p["disp"]
        p["disp"] = (rx - 6 * slap + 5 * jolt, ry, rz - 14 * slap - 6 * jolt, tx, ty - 0.8 * slap - 0.3 * jolt, tz + 0.5 * jolt)
        return p
    # bolt closed after the new magazine (2026-12-17 user request: "장전후 노리쇠까지 닫히는 모션"): the gun rolls its
    # right side up, the charging handle is pulled all the way back, then let go and the bolt slams forward
    show = bump(t, CH_REACH, CH_PULL, 0.92, 0.98)                # roll the right side up while the hand gets there
    ch = seg(t, CH_PULL, CH_HOLD) * (1 - seg(t, CH_LET, BOLT_CLOSE_T)) * 2.4   # visible pull, hold, let go
    jolt = bump(t, BOLT_CLOSE_T - 0.01, BOLT_CLOSE_T + 0.01, 0.92, 0.98)
    rx, ry, rz, tx, ty, tz = p["disp"]
    p["disp"] = (rx + 4 * jolt, ry, rz + 22 * show, tx, ty - 0.3 * show, tz + 0.5 * jolt)
    p["parts"]["ch"] = ((0, 0, ch), None)
    p["parts"]["bolt"] = ((0, 0, ch), None)
    return p


def pose_pistol(w, t, prm, E):
    tilt = bump(t, 0.0, 0.12, 0.90, 0.99)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc(TILT_MAG, tilt)}
    # locked back during the magazine change; after the seat the hand grips it, pulls it a little further back,
    # holds, lets go and it slams forward at BOLT_CLOSE_T (2026-12-24, it used to snap at once)
    slide = (seg(t, 0.02, 0.08) * 1.4 + seg(t, CH_PULL, CH_HOLD) * 0.3) * (1 - seg(t, CH_LET, BOLT_CLOSE_T))
    p["parts"]["slide"] = ((0, 0, slide), None)
    jolt = bump(t, BOLT_CLOSE_T - 0.01, BOLT_CLOSE_T + 0.01, 0.92, 0.98)
    rx, ry, rz, tx, ty, tz = p["disp"]
    p["disp"] = (rx + 6 * jolt, ry, rz, tx, ty + 0.2 * jolt, tz + 0.4 * jolt)
    base = [e for e in E if e.get("_s") == "pmag"][0]
    R, _, _ = elem_rot(base)
    down = mv(R, [0, -1, 0])                         # along the raked grip
    o = mag_offset(t, far=6.0, near=1.8)
    if o is None:
        p["hide"] |= {"mag", "pmag"}
    else:
        v = tuple(a * o for a in down)
        p["parts"]["mag"] = (v, None)
        p["parts"]["pmag"] = (v, None)
        # the magazine body (hidden inside the grip when seated)
        f, to = base["from"], base["to"]
        body = box([f[0] + 0.12, to[1], f[2] + 0.3], [to[0] - 0.12, to[1] + 3.4, to[2] - 0.45], "blk",
                   rot=("x", base["rotation"]["angle"], tuple(base["rotation"]["origin"])) if "rotation" in base else None)
        body["_s"] = "mag"
        p["extra"].append(move(body, v))
        rnd = box([7.82, to[1] + 3.4, f[2] + 0.6], [8.18, to[1] + 3.75, to[2] - 0.9], "gold",
                  rot=("x", base["rotation"]["angle"], tuple(base["rotation"]["origin"])) if "rotation" in base else None)
        p["extra"].append(move(rnd, v))
    return p


def pose_revolver(w, t, prm, E):
    tilt = bump(t, 0.0, 0.10, 0.86, 0.98)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc(TILT_LEFT, tilt)}
    cyl = [e for e in E if e.get("_s") == "cyl"]
    zs = [c for e in cyl for c in (e["from"][2], e["to"][2])]
    z0, z1 = min(zs), max(zs)
    cy = (min(e["from"][1] for e in cyl) + max(e["to"][1] for e in cyl)) / 2
    r = (max(e["to"][1] for e in cyl) - min(e["from"][1] for e in cyl)) / 2
    swing = seg(t, 0.06, 0.18) * (1 - seg(t, 0.80, 0.90))
    off = (-(r * 2 + 0.3) * swing, -0.4 * swing, 0)
    p["parts"]["cyl"] = (off, None)
    cx = X + off[0]
    holes = [(cx + r * 0.6 * math.cos(a), cy + off[1] + r * 0.6 * math.sin(a)) for a in
             [k * math.pi / 3 + math.pi / 6 for k in range(6)]]
    n = max(1, min(6, w.mag))
    if 0.20 <= t < 0.38:                                         # empty cases fall out the back
        f = seg(t, 0.20, 0.36)
        for x, y in holes[:n]:
            p["extra"] += shell(x, y - 3.0 * f * f, z1 + 0.2 + 2.5 * f, m="gold", base="gold", ln=1.2, w=0.34 if r < 1.5 else 0.7)
    if 0.42 <= t < 0.74:                                         # speed loader
        f = seg(t, 0.42, 0.64)
        zb = z1 + 0.35 + (1 - f) * 5.0
        for x, y in holes[:n]:
            p["extra"] += shell(x, y, zb, m="copper", base="gold", ln=1.2, w=0.34 if r < 1.5 else 0.7)
        if t < 0.68:
            p["extra"].append(box([cx - r * 0.85, cy + off[1] - r * 0.85, zb], [cx + r * 0.85, cy + off[1] + r * 0.85, zb + 0.4], "blk"))
    return p


def pose_cyl(w, t, prm, E):
    """revolver grenade launcher: cylinder swings out, three grenades go in from the back"""
    p = pose_revolver(w, t, prm, E)
    return p


def _rounds_cycle(t, a, b, n):
    """n insertion cycles between a and b -> (cycle index, progress 0..1) or None"""
    if not a <= t < b:
        return None
    x = (t - a) / (b - a) * n
    return int(x), x - int(x)


def pose_tube(w, t, prm, E, kind_="pump"):
    G_ = geo(w)
    RF, hw = G_["RF"], G_["hw"]
    side = kind_ == "lever"
    tilt = bump(t, 0.0, 0.12, 0.84, 0.98)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc(TILT_RIGHT if side else TILT_UNDER, tilt)}
    cyc = _rounds_cycle(t, 0.14, 0.78, 1)
    if cyc:
        i, f = cyc
        z = RF + 2.3
        if side:                                                 # loading gate on the right side
            x = X + hw + 2.6 - seg(f, 0.15, 0.75) * (hw + 2.4)
            if f < 0.85:
                p["extra"] += shell(x, BY - 1.0, z, ln=1.5, w=0.62)
        else:                                                    # loading port under the receiver
            y = 8.0 - 3.2 + seg(f, 0.1, 0.6) * 3.0
            zz = z - seg(f, 0.6, 0.9) * 1.2
            if f < 0.9:
                p["extra"] += shell(X, y, zz, ln=1.5, w=0.62)
    act = bump(t, 0.82, 0.87, 0.89, 0.95)
    if kind_ == "pump":
        p["parts"]["pump"] = ((0, 0, act * 1.8), None)
    elif kind_ == "lever":
        lv = [e for e in E if e.get("_s") == "lever"]
        if lv:
            zf = min(e["from"][2] for e in lv)
            yt = max(e["to"][1] for e in lv)
            p["parts"]["lever"] = ((0, 0, 0), ("x", 48 * act, (X, yt, zf + 0.15)))
    p["parts"]["ch"] = ((0, 0, act * 1.5), None)
    return p


def pose_bolt(w, t, prm, E):
    G_ = geo(w)
    RB, hw, rh = G_["RB"], G_["hw"], G_["rh"]
    tilt = bump(t, 0.0, 0.12, 0.86, 0.98)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc(TILT_RIGHT, tilt)}
    lift = seg(t, 0.06, 0.11) * (1 - seg(t, 0.88, 0.93))
    pull = seg(t, 0.11, 0.18) * (1 - seg(t, 0.82, 0.88))
    has_bolt = any(e.get("_s") == "bolt" for e in E)
    tag = "bolt" if has_bolt else "ch"
    p["parts"][tag] = ((0, 0.45 * lift, 2.2 * pull), None)
    cyc = _rounds_cycle(t, 0.22, 0.80, 1)
    if cyc:
        i, f = cyc
        z = RB - 1.4
        x = X + hw + 3.0 - seg(f, 0.1, 0.7) * 3.0             # pressed in through the open action on the right
        y = BY + 1.2 - seg(f, 0.1, 0.7) * 0.9
        if f < 0.85:
            p["extra"] += (shell(x, y, z, ln=1.5, w=0.62) if w.cls == "shotgun" else cartridge(x, y, z, ln=2.3))
    return p


def pose_break(w, t, prm, E):
    tilt = bump(t, 0.0, 0.10, 0.86, 0.98)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc(TILT_BREAK, tilt)}
    twin = False
    if w.cls == "pistol":                                        # flare gun
        hinge, chambers, zb, ang_max = (X, 8.75, 8.3), [(X, 9.8)], 8.4, -40
    else:
        G_ = geo(w)
        RF = G_["RF"]
        twin = G_["D"].get("bar") == "twin"
        chambers = [(X, BY), (X, BY - 0.88)] if twin else [(X, BY)]
        hinge, zb, ang_max = (X, 8.0, RF), RF, -38
    ang = ang_max * seg(t, 0.06, 0.18) * (1 - seg(t, 0.80, 0.88))
    p["parts"]["barrel"] = ((0, 0, 0), ("x", ang, hinge))
    R = rotm("x", ang)

    def at(x, y, z):
        q = mv(R, [x - hinge[0], y - hinge[1], z - hinge[2]])
        return [q[0] + hinge[0], q[1] + hinge[1], q[2] + hinge[2]]
    axis = mv(R, [0, 0, -1])
    n = max(1, min(2, w.mag))
    if len(chambers) < n:
        chambers = chambers * n
    if 0.20 <= t < 0.34:                                         # spent shells fly out
        f = seg(t, 0.20, 0.33)
        for i, (x, y) in enumerate(chambers[:n]):
            b = at(x, y, zb)
            sh = shell(b[0], b[1] + 2.0 * f, b[2] + 2.8 * f, m="gold" if w.cls == "pistol" else "red", ln=1.3, w=0.62)
            p["extra"] += sh
    if 0.40 <= t < 0.76:                                         # one new shell slides in (once per missing round);
        for i, (x, y) in enumerate(chambers[:2] if twin else chambers[:1]):   # two barrels: both at once
            f = seg(t, 0.40, 0.72)
            if f >= 0.999:
                continue
            b = at(x, y, zb)
            d = 3.2 * (1 - f) - 1.0                              # distance behind the breech along the bore
            c = [b[k] - axis[k] * d for k in range(3)]
            for el in shell(c[0], c[1], c[2], ln=1.3, w=0.62):
                p["extra"].append(move(el, (0, 0, 0), ("x", ang, tuple(c))))
    return p


def pose_port(w, t, prm, E):
    return pose_tube(w, t, prm, E, kind_="tube")


def pose_muzzle(w, t, prm, E):
    tilt = bump(t, 0.0, 0.16, 0.80, 0.98)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc(TILT_UP, tilt)}
    bore = [e for e in E if e["from"][1] <= BY <= e["to"][1] and e["from"][0] <= X <= e["to"][0]]
    fz = min(e["from"][2] for e in bore)
    rr = 0.7 if w.key not in ("meteor", "titanic", "novarl") else 1.0
    n = max(1, min(2, w.mag))
    for i in range(n):
        a0 = 0.22 + i * 0.26
        if a0 <= t < a0 + 0.24:
            f = seg(t, a0, a0 + 0.22)
            z = fz - 6.0 * (1 - f) + 2.0 * f                     # rear of the round
            p["extra"] += [box([X - rr * 0.6, BY - rr * 0.6, z - 1.0], [X + rr * 0.6, BY + rr * 0.6, z], "gold"),
                           box([X - rr, BY - rr, z - 3.2], [X + rr, BY + rr, z - 1.0], "olive"),
                           box([X - rr * 0.5, BY - rr * 0.5, z - 4.0], [X + rr * 0.5, BY + rr * 0.5, z - 3.2], "red")]
    return p


def pose_ammo(w, t, prm, E):
    """single shot launchers / crossbow / bow / harpoon: the shown round is gone, a new one goes in"""
    d = {"fwd": (0, 2.5, -7), "back": (0, 1.5, 7), "nock": (0, 2.0, 6)}[prm["dir"]]
    tilt = bump(t, 0.0, 0.14, 0.82, 0.98)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc(TILT_UP if prm["dir"] == "fwd" else TILT_RIGHT, tilt * 0.7)}
    if t < 0.34:
        p["hide"].add("ammo")
    else:
        f = 1 - seg(t, 0.34, 0.72)
        p["parts"]["ammo"] = (sc(d, f), None)
    return p


def pose_levercyc(w, t, prm, E):
    """the lever thrown down and back up after a shot: the action opens, the gun dips and cants a little"""
    act = bump(t, 0.04, 0.4, 0.5, 0.92)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc((-7, 0, 12, 0, -0.5, 0.4), act)}
    lv = [e for e in E if e.get("_s") == "lever"]
    if lv:
        zf = min(e["from"][2] for e in lv)
        yt = max(e["to"][1] for e in lv)
        p["parts"]["lever"] = ((0, 0, 0), ("x", 52 * act, (X, yt, zf + 0.15)))
    p["parts"]["ch"] = ((0, 0, act * 1.5), None)
    return p


def pose_pumpcyc(w, t, prm, E):
    """the fore-end racked back and forward after a shot: the gun kicks up a little as it is pulled"""
    act = bump(t, 0.04, 0.38, 0.5, 0.9)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc((8, 0, -6, 0, 0.3, 0.8), act)}
    p["parts"]["pump"] = ((0, 0, act * 3.2), None)
    p["parts"]["ch"] = ((0, 0, act * 1.5), None)
    return p


def pose_boltcyc(w, t, prm, E):
    """the bolt lifted, pulled back (a spent case flies out to the right), pushed home and turned down"""
    G_ = geo(w)
    RB, hw = G_["RB"], G_["hw"]
    tilt = bump(t, 0.0, 0.18, 0.78, 0.98)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc((-5, 0, 16, 0, -0.3, 0.6), tilt)}
    lift = seg(t, 0.08, 0.22) * (1 - seg(t, 0.74, 0.86))
    pull = seg(t, 0.22, 0.42) * (1 - seg(t, 0.56, 0.74))
    has_bolt = any(e.get("_s") == "bolt" for e in E)
    p["parts"]["bolt" if has_bolt else "ch"] = ((0, 0.45 * lift, 2.4 * pull), None)
    if 0.36 < t < 0.7:                                       # the empty case thrown out of the open action
        f = seg(t, 0.36, 0.7)
        p["extra"] += cartridge(X + hw + 0.6 + 3.0 * f, BY + 0.6 + 2.2 * f - 3.0 * f * f, RB - 1.4 + 0.8 * f)
    return p


def pose_breakcyc(w, t, prm, E):
    """break-action shotgun after a shot: the muzzle kicks up, settles, and the thumb pulls the hammer back"""
    kick = bump(t, 0.0, 0.1, 0.18, 0.7)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc((12, 0, -4, 0, 0.5, 1.4), kick)}
    p["parts"]["ch"] = ((0, 0.2 * bump(t, 0.5, 0.65, 0.72, 0.9), 0.9 * bump(t, 0.5, 0.65, 0.72, 0.9)), None)
    return p


def pose_revcyc(w, t, prm, E):
    """revolver after a shot: the muzzle flips up, the hammer has fallen; the thumb pulls it back while the gun
    cants a little to the left"""
    kick = bump(t, 0.0, 0.08, 0.16, 0.62)
    cant = bump(t, 0.42, 0.58, 0.8, 0.96)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc((16, 0, 0, 0, 0.7, 1.2), kick)}
    rx, ry, rz, tx, ty, tz = p["disp"]
    p["disp"] = (rx, ry + 6 * cant, rz + 10 * cant, tx, ty, tz)
    fall = seg(t, 0.0, 0.06) * (1 - seg(t, 0.5, 0.72))           # hammer down on the shot, back up by the thumb
    over = bump(t, 0.6, 0.7, 0.74, 0.86)                           # a little past the cocked spot, then it catches
    p["parts"]["hammer"] = ((0, -0.25 * fall, -0.55 * fall + 0.25 * over), None)
    return p


def pose_slidecyc(w, t, prm, E):
    """pistol shot: the slide snaps back (a case flies out to the right) and returns, the muzzle flips up"""
    kick = bump(t, 0.0, 0.06, 0.14, 0.7)
    p = {"parts": {}, "hide": set(), "extra": [], "disp": sc((11, 0, 0, 0, 0.5, 1.0), kick)}
    back = 1 - seg(t, 0.2, 0.62)
    p["parts"]["slide"] = ((0, 0, 1.5 * back), None)
    if t < 0.55:
        f = seg(t, 0.0, 0.55)
        p["extra"] += cartridge(X + 0.8 + 2.6 * f, 11.0 + 1.8 * f - 2.6 * f * f, 7.6 + 0.6 * f, ln=0.9)
    return p


def pose_blowcyc(w, t, prm, E):
    """semi-auto long gun shot: the bolt carrier / charging handle runs back and forward, a case flies out"""
    k = kind(w)[0]
    own = (w.cls == "launcher" and w.key in LAUNCHER_OWN) or (w.cls == "special" and w.key in SPECIAL_OWN
                                                              and w.key != "arclight")
    big = k in ("ammo", "muzzle") or w.cls == "launcher"
    kick = bump(t, 0.0, 0.06, 0.14, 0.72)
    p = {"parts": {}, "hide": set(), "extra": [],
         "disp": sc((14, 0, 0, 0, 0.6, 1.8) if big else (6, 0, 0, 0, 0.3, 1.1), kick)}
    back = 1 - seg(t, 0.18, 0.6)
    p["parts"]["ch"] = ((0, 0, 1.4 * back), None)
    p["parts"]["bolt"] = ((0, 0, 1.4 * back), None)
    if own or big or spec_of(w) is None:                         # no brass from launchers / own-model specials
        return p
    G_ = geo(w)
    RB, hw = G_["RB"], G_["hw"]
    if t < 0.6:
        f = seg(t, 0.0, 0.6)
        p["extra"] += cartridge(X + hw + 0.6 + 3.0 * f, BY + 0.6 + 2.0 * f - 2.8 * f * f, RB - 1.4 + 0.8 * f)
    return p


POSE = {"slidecyc": pose_slidecyc, "blowcyc": pose_blowcyc, "revcyc": pose_revcyc, "breakcyc": pose_breakcyc, "levercyc": pose_levercyc, "pumpcyc": pose_pumpcyc, "boltcyc": pose_boltcyc, "mag": pose_mag, "pistol": pose_pistol, "revolver": pose_revolver, "cyl": pose_cyl, "pump": pose_tube,
        "tube": pose_port, "port": pose_port, "lever": lambda w, t, prm, E: pose_tube(w, t, prm, E, "lever"),
        "bolt": pose_bolt, "break": pose_break, "muzzle": pose_muzzle, "ammo": pose_ammo}


def _polished(k, f):
    def g(w, t, prm, E):
        p = f(w, t, prm, E)
        p["disp"] = polish(t, p["disp"], k)
        return p
    return g


# 2026-12-24: every reload pose (not the per-shot cycles) gets polish() on top
for _k in [k for k in POSE if not k.endswith("cyc")]:
    POSE[_k] = _polished(_k, POSE[_k])


# ------------------------------------------------------------------ frames
def fit_delta(E):
    F = models.fit(copy.deepcopy(E))
    return [F[0]["from"][i] - E[0]["from"][i] for i in range(3)]


def frame_elements(w, E, delta, t, kp=None):
    k, prm = kp or kind(w)
    p = POSE[k](w, t, prm, E)
    groups = {}                                  # group -> elements (body, each moving part, the extras)
    for e in E:
        s = e.get("_s", "body")
        if s in p["hide"]:
            continue
        if s in p["parts"]:
            tr, rot = p["parts"][s]
            e = move(e, tr, rot)
        else:
            s = "body"
        groups.setdefault(s, []).append(move(e, delta))
    groups["+extra"] = [move(e, delta) for e in p["extra"]]
    res = []
    for s, G_ in groups.items():
        if not G_:
            continue
        # 26.3 refuses coordinates outside -16..32: a moving part or new round that would leave the box is pushed
        # back inside as a whole (it just travels a little less far); the gun itself is already inside (fit)
        for ax in range(3):
            mn = min(min(e["from"][ax], e["to"][ax]) for e in G_)
            mx = max(max(e["from"][ax], e["to"][ax]) for e in G_)
            d = (-16 - mn) if mn < -16 else (32 - mx) if mx > 32 else 0
            assert not (d and s == "body"), (w.key, "body outside the model box")
            if d:
                v = [0, 0, 0]
                v[ax] = d
                G_ = [move(e, v) for e in G_]
        for e in G_:
            e.pop("_s", None)
            e.pop("_a", None)                   # 2026-12-24: attachment slot tag (gen/attach.py)
            res.append(e)
    return res, p["disp"]


def frame_display(base, disp):
    rx, ry, rz, tx, ty, tz = disp
    D = copy.deepcopy(base)
    # the game mirrors the left hand itself (ItemTransform.apply negates translation x, rotation y and z), so both
    # hands get the same offsets
    for ctx, k, mir in (("firstperson_righthand", 1.0, 1), ("firstperson_lefthand", 1.0, 1),
                        ("thirdperson_righthand", 0.5, 1), ("thirdperson_lefthand", 0.5, 1)):
        d = D[ctx]
        d["rotation"] = [round(d["rotation"][0] + rx * k, 2), round(d["rotation"][1] + ry * k * mir, 2),
                         round(d["rotation"][2] + rz * k * mir, 2)]
        d["translation"] = [round(d["translation"][0] + tx * k * mir, 2), round(d["translation"][1] + ty * k, 2),
                            round(d["translation"][2] + tz * k, 2)]
    return D


def frames(w, display):
    """[(elements, display)] for frames 1..nframes(w)"""
    if melee_anim.has_motion(w):                 # melee: F plays the weapon's own motion (melee_anim)
        return melee_anim.frames(w, display)
    E = raw_model(w)
    delta = fit_delta(E)
    out = []
    if dual(w):                                  # magazine change, then the one-at-a-time set (bolt timeline)
        for t in frame_times(w, "mag"):
            els, disp = frame_elements(w, E, delta, t, ("mag", {"dir": "down"}))
            out.append((els, frame_display(display, disp)))
        for t in frame_times(w, "bolt"):
            els, disp = frame_elements(w, E, delta, t, ("bolt", {}))
            out.append((els, frame_display(display, disp)))
    else:
        for t in frame_times(w):
            els, disp = frame_elements(w, E, delta, t)
            out.append((els, frame_display(display, disp)))
    c = cycles(w)
    if c:                                        # worked after a shot (gun/lc_start)
        pk = {1: "levercyc", 2: "pumpcyc", 3: "boltcyc", 4: "breakcyc", 5: "revcyc", 6: "slidecyc", 7: "blowcyc"}[c]
        for i in range(1, CYC + 1):
            els, disp = frame_elements(w, E, delta, (i - 0.5) / CYC, (pk, {}))
            out.append((els, frame_display(display, disp)))
    assert len(out) == nframes(w) and nframes(w) < MAXD, w.key
    return out


def item_definition(key, animated, n=K):
    base = {"type": "minecraft:model", "model": f"tinp:item/w/{key}"}
    if not animated:
        return {"model": base}
    rd = {"type": "minecraft:range_dispatch", "property": "minecraft:damage", "normalize": False,
          "entries": [{"threshold": i, "model": {"type": "minecraft:model", "model": f"tinp:item/wr/{key}/{i}"}}
                      for i in range(1, n + 1)],
          "fallback": base}
    return {"model": {"type": "minecraft:select", "property": "minecraft:display_context",
                      "cases": [{"when": HAND_CTX, "model": rd}], "fallback": base}}


def write_rp(rp, display0):
    """frame models + item definitions for every weapon (rp.build calls this instead of the plain definition)"""
    import attach                                # 2026-12-24: guns with attachment slots (gen/attach.py)
    n = 0
    import arms_simple
    for w in ALL_WEAPONS:
        display = arms_simple.wdisplay(w, display0)      # 2026-12-25: first person moved for oversized weapons
        if attach.armable(w):                    # 2026-12-25: also the non-attachment guns with a gun anchor
            n += attach.write_weapon(rp, w, display)
            continue
        anim = frames_needed(w)
        fr = frames(w, display) if anim else []
        for i, (E, disp) in enumerate(fr, 1):
            rp.raw(f"assets/tinp/models/item/wr/{w.key}/{i}.json",
                   json.dumps({"textures": models.textures(E), "elements": E, "display": disp},
                              ensure_ascii=False, separators=(",", ":")))
            n += 1
        if w.cls == "melee":                     # 2026-12-26: hands with fingers that turn with the handle
            n += _write_melee(rp, w, display, fr)
            continue
        gang = gbox = None
        ph = arms_simple.pistol_hands(w)
        if ph:
            # 2026-12-25 (second audit: twinfang had no arms, verdict's grip outside the glove): the grip in a glove
            # that covers it; twinfang one arm only - the left-hand look-alike (tph) uses the same item model and the
            # game mirrors it, so it shows the left arm on its own grip
            delta, right, left, gang, gbox = ph
        else:
            # 2026-12-25 (user request "특수 무기 및 근접 무기들에도 손 모델"): first person = the weapon frame + an arms model
            # in the normal display whose hand sits where the handle is in that frame (gen/arms_simple.py); third
            # person / GUI unchanged
            _E0, delta, right, left = arms_simple.points(w)
        files = {}

        def _arm_model(frame_disp):
            E = arms_simple.frame_arms(right, left, delta, display, frame_disp, toss=w.key in arms_simple.TOSSED, key=w.key,
                                       gang=gang, gbox=gbox)
            js = json.dumps({"textures": models.textures(E), "elements": E, "display": display},
                            ensure_ascii=False, separators=(",", ":"))
            h = hashlib.md5(js.encode()).hexdigest()
            if h not in files:
                files[h] = f"tinp:item/wa2/{w.key}/{len(files)}"
                rp.raw(f"assets/tinp/models/item/wa2/{w.key}/{len(files) - 1}.json", js)
            return files[h]
        arm_base = _arm_model(display)
        arm_fr = [_arm_model(disp) for _E, disp in fr]
        n += len(files)
        rp.json(f"assets/tinp/items/w/{w.key}.json", item_definition_arms(w.key, arm_base, arm_fr))
    return n


def _write_melee(rp, w, display, fr):
    """hands (wh/, the frame's display), arms (wa2/, the base display) and the twin daggers' own first-person model (wf/)"""
    import melee_hands
    files = {}

    def put(folder, E, disp):
        if not E:
            return None
        js = json.dumps({"textures": models.textures(E), "elements": E, "display": disp}, ensure_ascii=False,
                        separators=(",", ":"))
        if (folder, js) not in files:
            i = sum(1 for k in files if k[0] == folder)
            files[(folder, js)] = f"tinp:item/{folder}/{w.key}/{i}"
            rp.raw(f"assets/tinp/models/item/{folder}/{w.key}/{i}.json", js)
        return files[(folder, js)]
    hands, sleeves = [], []
    for disp in [display] + [d for _E, d in fr]:
        on, off = melee_hands.layers(w, display, disp)
        hands.append(put("wh", on, disp))
        sleeves.append(put("wa2", off, display))
    own = melee_hands.fp_elements(w)
    if own:
        own = models.fit(own)
        for i, disp in enumerate([display] + [d for _E, d in fr]):
            rp.raw(f"assets/tinp/models/item/wf/{w.key}/{i}.json",
                   json.dumps({"textures": models.textures(own), "elements": own, "display": disp}, ensure_ascii=False,
                              separators=(",", ":")))
    rp.json(f"assets/tinp/items/w/{w.key}.json",
            item_definition_arms(w.key, sleeves[0], sleeves[1:], hands[0], hands[1:], fpw=bool(own)))
    return len(files) + (len(fr) + 1 if own else 0)


FP_CTX = ["firstperson_righthand", "firstperson_lefthand"]


def item_definition_arms(key, arm_base, arm_fr, hand_base=None, hand_fr=(), fpw=False):
    """first person: the weapon (frame) + its arms model; third person: the frames without arms; elsewhere the base.
    hand_*: melee hands shown with the weapon's frame display; fpw: a first-person weapon model of its own (wf/)"""
    base = {"type": "minecraft:model", "model": f"tinp:item/w/{key}"}

    def comp(weapon, *layers):
        return {"type": "minecraft:composite",
                "models": [weapon] + [{"type": "minecraft:model", "model": m} for m in layers if m]}

    def fpm(i):
        return {"type": "minecraft:model", "model": f"tinp:item/wf/{key}/{i}"}
    fpb = comp(fpm(0) if fpw else base, hand_base, arm_base)
    n = len(arm_fr)
    if n:
        fp = {"type": "minecraft:range_dispatch", "property": "minecraft:damage", "normalize": False,
              "entries": [{"threshold": i, "model": comp(fpm(i) if fpw else {"type": "minecraft:model", "model": f"tinp:item/wr/{key}/{i}"},
                                                         hand_fr[i - 1] if hand_fr else None, arm_fr[i - 1])}
                          for i in range(1, n + 1)], "fallback": fpb}
        tp = {"type": "minecraft:range_dispatch", "property": "minecraft:damage", "normalize": False,
              "entries": [{"threshold": i, "model": {"type": "minecraft:model", "model": f"tinp:item/wr/{key}/{i}"}}
                          for i in range(1, n + 1)], "fallback": base}
    else:
        fp, tp = fpb, base
    return {"model": {"type": "minecraft:select", "property": "minecraft:display_context",
                      "cases": [{"when": FP_CTX, "model": fp},
                                {"when": ["thirdperson_righthand", "thirdperson_lefthand"], "model": tp}],
                      "fallback": base}}


NMAX = max(nframes(w) for w in ALL_WEAPONS if frames_needed(w))   # highest frame any weapon uses (item modifiers rl/f0..)
assert NMAX < MAXD
assert melee_anim.K == K, "melee inspect frames use reload_anim.K (gun/ins_tick)"
