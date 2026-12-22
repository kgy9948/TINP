"""First-person arms on the guns (2026-12-24, attachment copy G:/TINP_PARTS; requested after the attachments).

The arms are one more layer of the gun's item model (attach.write_weapon), shown only in the first-person contexts
(select minecraft:display_context = firstperson_righthand / firstperson_lefthand; third person, GUI, ground and frames
show the plain gun). Per frame (minecraft:damage, the reload / per-shot frames of reload_anim) the hands go to points
computed from the gun's own geometry (models.ANCHOR: pistol grip, handguard, magazine, bolt, pump, cylinder ...) and
from the same pose that moves the parts, so the left hand takes the magazine out and puts the new one in, pushes rounds
into tubes / bolt actions / break actions, uses a speed loader on revolvers, racks pumps; the right hand works bolts.
The left hand holds the fore grip that is attached (custom_model_data strings[3]); the hand grabs magazines near their
top, which is the same for every magazine attachment. Melee weapons, launchers, specials and skill weapons get none.

Arm = forearm (sleeve) + cuff + glove + fingers, one box chain rotated (x / y euler) from the hand to a fixed elbow
point below and behind the gun. Movements between key points use smoothstep easing (reload_anim.seg / bump).
"""
import math

import models
import reload_anim as R
from models import X, BY, G

# 2026-12-24 (user report: the black gloves hid the black P9): coyote-tan gloves and a brown cuff, so a dark gun
# stands out against the hands
SLEEVE, CUFF, GLOVE = "olive", "bterra", "tan"
# 2026-12-25 (audit: forearms as vertical pillars with visible ends, crossing): elbows go down and out to the side, so
# both forearms leave the bottom of the screen at an angle (armcheck.py checks the ends are off-screen)
R_OFF = (6.0, -18.0, 6.0)          # right elbow from the right hand (lower right)
L_OFF = (-9.0, -18.0, 2.0)         # left elbow from the left hand (lower left)
R_OFF_P = (6.0, -15.0, 11.0)       # pistols: more to the back, clear of extended magazines (third audit)


# ------------------------------------------------------------------ points
def lerp(a, b, f):
    return [a[i] + (b[i] - a[i]) * f for i in range(3)]


def movept(p, sec, pt):
    """a point riding on a section of the gun in this frame (None if that section is hidden)"""
    if p is None:
        return list(pt)
    if sec in p["hide"]:
        return None
    if sec not in p["parts"]:
        return list(pt)
    tr, rot = p["parts"][sec]
    e = G().b([pt[0] - 0.01, pt[1] - 0.01, pt[2] - 0.01], [pt[0] + 0.01, pt[1] + 0.01, pt[2] + 0.01], "blk")
    e2 = R.move(e, tr, rot)
    P = models._corners(e2)
    return [sum(q[k] for q in P) / 8 for k in range(3)]


def _rx(v, ang):
    a = math.radians(ang)
    return [v[0], v[1] * math.cos(a) - v[2] * math.sin(a), v[1] * math.sin(a) + v[2] * math.cos(a)]


def _bbox(els):
    P = [q for e in els for q in models._corners(e)]
    return [min(q[k] for q in P) for k in range(3)], [max(q[k] for q in P) for k in range(3)]


class Pts:
    """the gun's hand points (model px, before fit) from its anchor and tagged elements"""

    def __init__(self, w, E, A):
        self.w, self.E, self.A = w, E, A
        kind = A.get("kind")
        self.kind = kind
        if kind == "long":
            D = R.geo(w)["D"]
            lay = A["lay"]
            gr = D.get("grip", "std")
            gy = 7.0 if lay in ("bull", "p90") else 8.05
            GZ = A["GZ"]
            ang = {"std": -18, "wood": -24, "vert": -4}.get(gr, -8 if lay == "uzi" else -18)
            o = _rx([0, -1.7, 0], ang)
            self.grip = [X, gy + o[1], GZ + o[2]]
            self.gang = ang
            HF, uy = A["HF"], A["uy"]
            self.hold_sec = "pump" if A.get("hg") == "pump" else "barrel"
            if A.get("hg") == "pump":
                base = [X, 7.6, HF + 2.2]
            elif A.get("und") in ("vgrip", "wgrip", "agrip"):
                base = [X, uy - 1.3, HF + 1.8]
            else:
                base = [X, uy - 0.55, HF + 2.1]
            hand = [X, uy - 0.75, HF + 2.1]                  # palm under the handguard (rail devices, bipod)
            # 2026-12-25 (audit: the support hand sat at the muzzle): the middle of the handguard, kept in front of the
            # magazine
            if A.get("hg") != "pump" and A.get("und") not in ("vgrip", "wgrip", "agrip"):
                mid = (A["RF"] + HF) / 2
                # 2026-12-25 (second audit: still near the muzzle): 28 % of the way back to the grip
                hz = min(mid + 0.28 * (self.grip[2] - mid), A["MZ"] - A.get("ml", 3.0) / 2 - 1.3)
                base = [X, uy - 0.55, hz]
                hand = [X, uy - 0.75, hz]
            self.holds = {0: base, 1: [X, uy - 1.0, HF + 1.85], 2: [X, uy - 1.3, HF + 1.85],
                          3: [X, uy - 1.7, HF + 1.85], 4: [X, uy - 0.55, HF + 2.0], 5: [X, uy - 0.9, HF + 2.4],
                          6: [X, uy - 0.65, HF + 1.85], 7: hand, 8: hand, 9: hand}
            D_ = [e for e in E if e.get("_a") == "mag"]
            if D_ and A["mg"] not in ("tube", "none"):
                lo, hi = _bbox(D_)
                self.mag = [X, max(lo[1], A["MT"] - 1.6) if A["mg"] not in ("top", "pan") else hi[1] - 0.6, (lo[2] + hi[2]) / 2]
                c = {}
                for e in D_:
                    c[e.get("_s", "body")] = c.get(e.get("_s", "body"), 0) + 1
                self.mag_sec = max(c, key=c.get)
            else:
                self.mag, self.mag_sec = None, "mag"
            self.pouch = [X - 2.0, A["MT"] - 9.0, A["MZ"] + 3.0]
            self.ch = [X + A["hw"] + 0.5, 10.1, A["RB"] - 2.35]
            self.ch_sec = "ch"
            bolt = [e for e in E if e.get("_s") == "bolt"]
            if bolt:
                lo, hi = _bbox(bolt)
                self.knob, self.knob_sec = [hi[0] + 0.2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2], "bolt"
            else:
                self.knob, self.knob_sec = self.ch, "ch"
            lev = [e for e in E if e.get("_s") == "lever"]
            self.lever = None
            if lev:
                lo, hi = _bbox(lev)
                self.lever = [X, lo[1] + 0.5, hi[2] - 0.6]
            self.port = [X, 7.0, A["RF"] + 2.3]
        else:
            if kind == "pistol":
                BZ, rake = A["BZ"], A["rake"]
                o = _rx([0, -2.0, 0], rake)
                self.grip = [X, 8.2 + o[1], BZ - 1.4 + o[2]]
                self.gang = rake
                ob = _rx([0, -4.0, 0], rake)
                self.mag = [X, 8.2 + ob[1], BZ - 1.4 + ob[2]]
            else:                                    # revolver
                o = _rx([0, -1.8, 0.05], -26)
                self.grip = [X, 8.6 + o[1], 9.6 + o[2]]
                self.gang = -26
                self.mag = None
            self.mag_sec = "pmag"
            self.hold_sec = "body"
            # two-hand grip: the left hand cups the right one from the left and below
            # 2026-12-24: lower (under the frame, not beside it) so the pistol stays in sight
            sup = [X - 1.95, self.grip[1] - 0.4, self.grip[2] - 0.1]     # 2026-12-25: beside the right hand
            self.holds = {o: sup for o in range(10)}
            self.pouch = [X - 3.0, 0.0, self.grip[2] + 3.0]
            self.knob = None
            # the left hand grips the rear of the slide to release it after the magazine (pistols)
            self.ch = [X, A["top"] + 0.4, A["BZ"] - 0.9] if kind == "pistol" else None
            self.ch_sec = "slide"
            self.lever = None
        # 2026-12-25: a fore grip right in front of the pistol grip (tiny guns) leaves no room for two hands -> the
        # support hand holds the front of the gun
        if kind == "long" and self.grip[2] - self.holds[0][2] < 2.5:
            fz = A["front"] + 1.2
            self.holds = {o: [X, A["uy"] - 0.55, fz] for o in self.holds}
        # 2026-12-25 (third audit: palms floating under a bare barrel): a palm with nothing right above it goes up to
        # the lowest part over it
        if kind == "long":
            for o in (0, 7, 8, 9):
                h = self.holds[o]
                above = []
                for e in E:
                    C = models._corners(e)
                    lo = [min(q[k] for q in C) for k in range(3)]
                    hi = [max(q[k] for q in C) for k in range(3)]
                    if lo[2] <= h[2] <= hi[2] and lo[0] - 0.5 <= h[0] <= hi[0] + 0.5 and lo[1] >= h[1] - 0.3:
                        above.append(lo[1])
                if above and min(above) - (h[1] + 0.6) > 0.25:
                    self.holds[o] = [h[0], min(above) - 0.6, h[2]]
        # fixed elbows below and behind the gun (the forearm turns as the hand moves)
        # 2026-12-24 (user report "팔이 작아 보여"): longer forearms that come in from the lower corners
        ro = R_OFF if kind == "long" else R_OFF_P
        self.r_elbow = [self.grip[i] + ro[i] for i in range(3)]
        h0 = self.holds[0]
        if kind == "long":
            lo_ = list(L_OFF)
            if self.grip[2] - h0[2] < 4.5:            # short guns (hands close together): the left arm further out
                lo_[0] -= 4.0
            if h0[1] > A["uy"] - 0.3:                 # palm raised to a bare barrel: the forearm comes further back
                lo_[2] += 6.0
            if h0[2] < -3.0:                          # hand far forward (long barrels): the forearm comes back more
                lo_[2] += min(8.0, (-3.0 - h0[2]) * 0.9)
            self.l_elbow = [h0[i] + lo_[i] for i in range(3)]
        else:
            self.l_elbow = [sup[0] - 8.0, sup[1] - 18.0, sup[2] + 4.0]
        self.grip_box = grip_box(E, self.grip, self.gang)
        if self.grip_box is None:
            # 2026-12-25 (third audit: gloves next to the grip on stocks with their own grip angle, condor sentinel ..):
            # the nearest grip element turned about x takes the hand, at its centre, with its angle
            best = None
            for e in E:
                r = e.get("rotation")
                if not r or r.get("axis") != "x" or e.get("_a") == "mag":
                    continue
                C = models._corners(e)
                c = [sum(q[k] for q in C) / 8 for k in range(3)]
                dd = sum((c[k] - self.grip[k]) ** 2 for k in range(3)) ** 0.5
                if dd < 3.5 and (best is None or dd < best[0]):
                    best = (dd, c, r["angle"])
            if best:
                self.grip, self.gang = best[1], best[2]
                self.r_elbow = [self.grip[i] + (R_OFF if kind == "long" else R_OFF_P)[i] for i in range(3)]
                self.grip_box = grip_box(E, self.grip, self.gang)


def _rx_about(p, o, ang):
    v = _rx([p[i] - o[i] for i in range(3)], ang)
    return [v[i] + o[i] for i in range(3)]


def grip_box(E, hand, ang):
    """2026-12-25 (second audit: the bottom of the grip poked out under the glove): the pistol grip's elements (turned
    by the grip angle, near the hand) as a box in the glove's own frame (relative to the hand, grip angle undone), so the
    glove covers the whole grip; None if there is no such grip"""
    pts = []
    for e in E:
        r = e.get("rotation")
        if not r or r.get("axis") != "x" or abs(r.get("angle", 0) - ang) > 0.01:
            continue
        if e.get("_a") == "mag" or e.get("_s") == "pmag":     # the magazine / its base plate stay outside the hand
            continue
        C = models._corners(e)
        c = [sum(q[k] for q in C) / 8 for k in range(3)]
        if max(abs(c[k] - hand[k]) for k in range(3)) > 4.5:
            continue
        pts += [[v - hand[k] for k, v in enumerate(_rx_about(q, hand, -ang))] for q in C]
    if not pts:
        return None
    lo = [min(q[k] for q in pts) for k in range(3)]
    hi = [max(q[k] for q in pts) for k in range(3)]
    # 2026-12-25 (third audit: a column down into the forearm on long grips): a hand-sized fist, at most GLOVE_DOWN below
    # the hand point and GLOVE_DEPTH deep; a longer grip shows below it
    return ([lo[0] - 0.3, max(lo[1] - 0.2, -GLOVE_DOWN), max(lo[2] - 0.3, -GLOVE_DEPTH)],
            [hi[0] + 0.3, min(hi[1], 1.2), min(hi[2] + 0.3, GLOVE_DEPTH)])


GLOVE_DOWN, GLOVE_DEPTH = 1.9, 1.25


# ------------------------------------------------------------------ hand targets per frame
def targets(P, p, k, t, grip_opt):
    """(right hand, left hand) points for one frame; p None = the base (still) model"""
    hold = movept(p, P.hold_sec, P.holds[grip_opt])
    right = list(P.grip)
    left = hold
    if p is None:
        return right, left
    seg, bump = R.seg, R.bump
    if k in ("mag", "pistol") and P.mag is not None:
        # 2026-12-24: reach and press the release, the old magazine falls on its own while the hand goes down for a
        # new one, comes up with it, seats it with a push, then the charging handle / slide, then back (reload_anim
        # MAG_* time line)
        msec = P.mag_sec
        mpt = movept(p, msec, P.mag)
        d = R.DIRS["down"] if P.kind == "long" else [(P.mag[i] - P.grip[i]) / 2.0 for i in range(3)]
        o_new = (R.mag_offset(R.MAG_NEW + 0.001) or 0.0) * (1.0 if P.kind == "long" else 0.75)
        newpt = [P.mag[i] + d[i] * o_new for i in range(3)]
        if t < 0.02:
            left = hold
        elif t < R.MAG_REACH:
            left = lerp(hold, P.mag, seg(t, 0.02, R.MAG_REACH))
        elif t < R.MAG_REL + 0.02:
            left = list(P.mag)
        elif t < R.MAG_GONE:
            left = lerp(P.mag, P.pouch, seg(t, R.MAG_REL + 0.02, R.MAG_GONE))
        elif t < R.MAG_NEW - 0.07:
            left = list(P.pouch)
        elif t < R.MAG_NEW:
            left = lerp(P.pouch, newpt, seg(t, R.MAG_NEW - 0.07, R.MAG_NEW))
        elif t < R.MAG_SEAT + 0.02:
            left = mpt or newpt
        elif P.ch is not None:
            # 2026-12-24: after the seat the hand goes to the charging handle / slide (CH_REACH..CH_PULL), rides it
            # through the pull and the hold, lets go at CH_LET and goes back after the bolt closed
            ch = movept(p, P.ch_sec, P.ch) or P.ch
            if t < R.CH_PULL:
                left = lerp(P.mag, ch, seg(t, R.MAG_SEAT + 0.02, R.CH_PULL))
            elif t < R.CH_LET:
                left = ch
            else:
                left = lerp(P.ch, hold, seg(t, R.CH_LET, 0.97))
        else:
            left = lerp(P.mag, hold, seg(t, R.MAG_SEAT + 0.02, 0.9))
    elif k in ("revolver", "cyl"):
        cyl = [e for e in P.E if e.get("_s") == "cyl"]
        if cyl:
            lo, hi = _bbox(cyl)
            side = movept(p, "cyl", [lo[0] - 0.4, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2])
            if p["extra"] and 0.40 <= t < 0.74:
                elo, ehi = _bbox(p["extra"])
                left = [(elo[0] + ehi[0]) / 2, (elo[1] + ehi[1]) / 2, ehi[2] + 0.8]
            elif t < 0.06:
                left = hold
            elif t < 0.20:
                left = lerp(hold, side, seg(t, 0.06, 0.18))
            elif t < 0.86:
                left = side
            else:
                left = lerp(side, hold, seg(t, 0.86, 0.96))
    elif k in ("pump", "tube", "port", "lever"):
        if 0.14 <= t < 0.78 and p["extra"]:
            elo, ehi = _bbox(p["extra"])
            c = [(elo[i] + ehi[i]) / 2 for i in range(3)]
            left = [c[0] + (0.9 if k == "lever" else 0), c[1] - (0.2 if k == "lever" else 1.0), ehi[2] + 0.4]
        elif t < 0.14:
            left = lerp(hold, [X, P.port[1] - 1.0, P.port[2] + 0.4], seg(t, 0.02, 0.13))
        elif t < 0.86:
            left = lerp([X, P.port[1] - 1.0, P.port[2] + 0.4], hold, seg(t, 0.78, 0.84))
    elif k == "bolt":
        if p["extra"]:
            elo, ehi = _bbox(p["extra"])
            c = [(elo[i] + ehi[i]) / 2 for i in range(3)]
            left = [c[0] + 0.8, c[1] - 0.2, c[2] + 0.5]
        elif 0.12 <= t < 0.86:
            left = lerp(hold, [X + 3.0, BY - 0.5, P.ch[2] + 0.5] if P.ch else hold, seg(t, 0.12, 0.22) * (1 - seg(t, 0.8, 0.86)))
        if P.knob is not None:
            kn = movept(p, P.knob_sec, P.knob) or P.knob
            right = lerp(P.grip, [kn[0] + 0.3, kn[1], kn[2] + 0.4], bump(t, 0.0, 0.06, 0.88, 0.97))
    elif k == "break":
        if p["extra"] and t >= 0.40:
            elo, ehi = _bbox(p["extra"])
            c = [(elo[i] + ehi[i]) / 2 for i in range(3)]
            left = [c[0] - 0.4, c[1] - 0.6, c[2] + 1.2]
    elif k == "boltcyc" and P.knob is not None:
        kn = movept(p, P.knob_sec, P.knob) or P.knob
        right = lerp(P.grip, [kn[0] + 0.3, kn[1], kn[2] + 0.4], bump(t, 0.0, 0.12, 0.8, 0.95))
    elif k == "levercyc" and P.lever is not None:
        right = movept(p, "lever", P.lever) or P.grip
    return right, left


# ------------------------------------------------------------------ geometry
def _box(c, half_lo, half_hi, m, rot=None):
    el = G().b([c[i] + half_lo[i] for i in range(3)], [c[i] + half_hi[i] for i in range(3)], m)
    if rot:
        el["rotation"] = rot
    return el


def arm(hand, elbow, delta, grip_ang=None, gs=1.0, glove_box=None):
    """2026-12-24: forearm 3.4 x 3.4 px (was 2.1) + cuff from the hand to the elbow, a glove that wraps what the hand
    holds (turned with the pistol grip when grip_ang is given) and the fingers in front"""
    h = [hand[i] + delta[i] for i in range(3)]
    e = [elbow[i] + delta[i] for i in range(3)]
    d = [e[i] - h[i] for i in range(3)]
    L = math.sqrt(sum(v * v for v in d)) or 1.0
    d = [v / L for v in d]
    a = math.degrees(math.asin(max(-1.0, min(1.0, -d[1]))))
    b = math.degrees(math.atan2(d[0], d[2]))
    L = max(3.0, min(L, 31.9 - h[2], 20.0))          # the unrotated box must stay inside -16..32
    rot = {"x": round(a, 2), "y": round(b, 2), "z": 0, "origin": [round(v, 3) for v in h]}
    # 2026-12-25 (audit: gloves larger than the grips): forearm 2.7 px, gloves sized to a grip / handle
    out = [_box(h, [-1.35, -1.35, 1.0], [1.35, 1.35, L], SLEEVE, dict(rot)),
           _box(h, [-1.5, -1.5, 0.7], [1.5, 1.5, 1.2], CUFF, dict(rot))]
    if glove_box is not None:                         # a fist around the whole grip / handle (2026-12-25)
        lo, hi = glove_box
        grot = ({"angle": round(grip_ang, 2), "axis": "x", "origin": [round(v, 3) for v in h]}
                if grip_ang is not None else None)
        out.append(_box(h, lo, hi, GLOVE, grot))
    elif grip_ang is not None:                        # around a pistol grip, turned with it
        grot = {"angle": round(grip_ang, 2), "axis": "x", "origin": [round(v, 3) for v in h]}
        out += [_box(h, [-0.95, -0.95, -0.85], [0.95, 0.95, 0.85], GLOVE, grot),
                _box(h, [-1.0, -0.9, -1.2], [1.0, 0.7, -0.85], GLOVE, grot)]
    else:                                             # palm under / around a handguard or a magazine (gs: melee handles)
        out += [_box(h, [-1.1 * gs, -1.0 * gs, -1.1], [1.1 * gs, 0.6 * gs, 1.1], GLOVE),
                _box(h, [-1.15 * gs, 0.5 * gs, -0.9], [-0.75 * gs, 1.3 * gs, 0.9], GLOVE)]
    for el in out:
        for key in ("from", "to"):
            el[key] = [round(max(-16.0, min(32.0, v)), 3) for v in el[key]]
    return out


def frame_arms(P, p, k, t, grip_opt, delta):
    right, left = targets(P, p, k, t, grip_opt)
    # the right hand keeps the grip angle while it is on the grip (not when it works a bolt or a lever)
    on_grip = all(abs(right[i] - P.grip[i]) < 0.05 for i in range(3))
    return (arm(right, P.r_elbow, delta, P.gang if on_grip else None, glove_box=P.grip_box if on_grip else None)
            + arm(left, P.l_elbow, delta))
