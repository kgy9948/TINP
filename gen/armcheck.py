"""First-person arm check (2026-12-25, after a visual audit: arms overlapping the weapons, crossing, floating ends).

For every armed weapon (idle first-person frame, the same functions the build uses) it samples points inside the arm
boxes (rotation-aware) and reports
  sleeve   forearm (sleeve) volume inside the weapon's elements          > SLEEVE_MAX
  cross    left-arm volume inside the right arm's elements                > CROSS_MAX
  endcap   a forearm's far end visible in the first-person view (floating pillar)
  2026-12-25 (second audit), also:
  noarms   the built item definition has no arms layer (out/resourcepack)
  glove    a glove outside the comfortable part of the view (right hand) or off the screen (left hand)
  edge     the weapon reaches past the screen edges
  body     glove inside the weapon (hand hidden in a launcher box) or the forearm near the hand through the body
  2026-12-25 (third audit), also:
  touch    a glove that touches no weapon element (floating under the grip)
  tall     a glove taller than a hand (a column down into the forearm)
python gen/armcheck.py [--list]    exit code 1 when anything is flagged
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arms  # noqa: E402
import arms_simple  # noqa: E402
import attach  # noqa: E402
import models  # noqa: E402
import reload_anim as R  # noqa: E402
import rp  # noqa: E402
from weapons import ALL_WEAPONS  # noqa: E402

SLEEVE_MAX = 0.06
NEAR_MAX = 0.10                    # forearm within NEAR px of the hand inside the weapon
NEAR = 7.0
GLOVE_IN_MAX = 0.40                # glove volume inside the weapon
GLOVE_VIEW = {"gun": (1.30, -0.72), "melee": (1.62, -0.80)}    # right glove: screen x at most, y at least
EDGE = (1.97, -1.0, 1.0)           # weapon on screen: x at most (stocks may leave a little on the right), y range
RP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "resourcepack")
CROSS_MAX = 0.04
ASPECT = 16 / 9


def _rot(e):
    r = e.get("rotation")
    if not r:
        return None, None
    o = r["origin"]
    if "axis" in r:
        return R.rotm(r["axis"], r["angle"]), o
    return R.mul(R.rotm("y", r.get("y", 0)), R.mul(R.rotm("x", r.get("x", 0)), R.rotm("z", r.get("z", 0)))), o


def _T(M):
    return [[M[j][i] for j in range(3)] for i in range(3)]


def to_world(e, p):
    M, o = _rot(e)
    if M is None:
        return p
    v = R.mv(M, [p[i] - o[i] for i in range(3)])
    return [v[i] + o[i] for i in range(3)]


def inside(e, q, eps=0.02):
    M, o = _rot(e)
    if M is not None:
        v = R.mv(_T(M), [q[i] - o[i] for i in range(3)])
        q = [v[i] + o[i] for i in range(3)]
    lo = [min(e["from"][i], e["to"][i]) for i in range(3)]
    hi = [max(e["from"][i], e["to"][i]) for i in range(3)]
    return all(lo[i] + eps < q[i] < hi[i] - eps for i in range(3))


def samples(e, n=4):
    lo = [min(e["from"][i], e["to"][i]) for i in range(3)]
    hi = [max(e["from"][i], e["to"][i]) for i in range(3)]
    out = []
    for a in range(n):
        for b in range(n):
            for c in range(n):
                p = [lo[0] + (hi[0] - lo[0]) * (a + 0.5) / n, lo[1] + (hi[1] - lo[1]) * (b + 0.5) / n,
                     lo[2] + (hi[2] - lo[2]) * (c + 0.5) / n]
                out.append(to_world(e, p))
    return out


def frac_inside(src, dst, skip=()):
    """share of src's volume inside dst (points also inside an element of skip do not count)"""
    pts = [q for e in src for q in samples(e)]
    if not pts:
        return 0.0
    return sum(1 for q in pts if any(inside(d, q) for d in dst) and not any(inside(s, q) for s in skip)) / len(pts)


def bodies(W, m=2.6):
    """the weapon's big elements (a launcher box, a chainsaw body), not handles and grips a hand wraps"""
    return [e for e in W if min(abs(e["to"][i] - e["from"][i]) for i in range(3)) >= m]


def project(p, disp):
    T = disp["firstperson_righthand"]
    rx, ry, rz = T["rotation"]
    Md = R.mul(R.rotm("x", rx), R.mul(R.rotm("y", ry), R.rotm("z", rz)))
    q = R.mv(Md, [(p[i] / 16 - 0.5) * T["scale"][i] for i in range(3)])
    v = [0.56 + T["translation"][0] / 16 + q[0], -0.52 + T["translation"][1] / 16 + q[1], -0.72 + T["translation"][2] / 16 + q[2]]
    if v[2] >= -0.05:
        return None
    f = 1 / math.tan(math.radians(35))
    return v[0] / -v[2] * f, v[1] / -v[2] * f


def endcap_visible(sleeve, disp):
    """the far end face centre of the sleeve box (local +z end) on screen"""
    lo = [min(sleeve["from"][i], sleeve["to"][i]) for i in range(3)]
    hi = [max(sleeve["from"][i], sleeve["to"][i]) for i in range(3)]
    c = to_world(sleeve, [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]])
    s = project(c, disp)
    return s is not None and abs(s[0]) < ASPECT and abs(s[1]) < 1.0


def melee_parts(w, disp, frame):
    """(right, left) [sleeve, cuff, wrist, hand ...] of a melee weapon (idle: hands and arms share one display)"""
    import melee_hands
    on, off = melee_hands.layers(w, disp, frame)
    k = len(melee_hands.grips(w))
    n = len(on) // k
    return off[:3] + on[:n], (off[3:] + on[n:] if k == 2 else [])


def melee_frames(w):
    """F motion: a floating forearm end, or the right hand off the screen for more than a third of the frames"""
    import melee_anim
    import melee_hands
    disp = arms_simple.wdisplay(w, rp.DISPLAY)
    ends, out_, n = [], 0, 0
    c = melee_hands.grips(w)["r"][0]
    for i, (_E, d) in enumerate(melee_anim.frames(w, disp), 1):
        n += 1
        _on, off = melee_hands.layers(w, disp, d)
        for e in off:
            if e["to"][2] - e["from"][2] > 5 and endcap_visible(e, disp):
                ends.append(i)
        s = project(c, d)
        if w.key not in melee_hands.TOSSED and (s is None or abs(s[0]) > 1.6 or abs(s[1]) > 0.93):
            out_ += 1
    r = []
    if ends:
        r.append(f"F motion: forearm end visible in frames {sorted(set(ends))}")
    if out_ > n / 3:
        r.append(f"F motion: right glove out of view in {out_} of {n} frames")
    return r


def arm_sets(w):
    """(weapon elements, right-arm elements, left-arm elements, display) of the idle first-person frame"""
    disp = arms_simple.wdisplay(w, rp.DISPLAY)
    if attach.armable(w):
        E, A = attach.anchor(w)
        delta = R.fit_delta(E)
        AP = arms.Pts(w, E, A)
        right, left = arms.targets(AP, None, None, 0, 0)
        ra = arms.arm(right, AP.r_elbow, delta, AP.gang, glove_box=AP.grip_box)
        la = arms.arm(left, AP.l_elbow, delta)
        return models.weapon_model(w), ra, la, disp
    if w.cls == "melee":                                # 2026-12-26: gen/melee_hands.py
        import melee_hands
        fp = melee_hands.fp_elements(w)
        ra, la = melee_parts(w, disp, disp)
        return (models.fit(fp) if fp else models.weapon_model(w)), ra, la, disp
    ph = arms_simple.pistol_hands(w)
    gang = gbox = None
    if ph:
        delta, right, left, gang, gbox = ph
    else:
        _E, delta, right, left = arms_simple.points(w)
    ra = arms_simple.frame_arms(right, None, delta, disp, disp, key=w.key, gang=gang, gbox=gbox)
    la = arms_simple.frame_arms(None, left, delta, disp, disp, key=w.key) if left else []
    return models.weapon_model(w), ra, la, disp


def near_part(sleeve, n=NEAR):
    """the sleeve box cut to its first n px from the hand (local z from its start)"""
    e = dict(sleeve)
    lo = min(e["from"][2], e["to"][2])
    e["from"] = list(e["from"])
    e["to"] = list(e["to"])
    e["from"][2], e["to"][2] = lo, min(max(e["from"][2], e["to"][2]), lo + n)
    return e


def screen_pts(els, disp):
    return [s for e in els for q in samples(e, 2) for s in [project(q, disp)] if s]


def has_arms_layer(w):
    f = os.path.join(RP_DIR, "assets", "tinp", "items", "w", f"{w.key}.json")
    if not os.path.exists(f):
        return None                                     # not built yet: not checked
    t = open(f, encoding="utf-8").read()
    return "item/wa/" in t or "item/wa2/" in t


TOUCH = 0.35                       # px: a glove this close to a weapon element holds it
GLOVE_TALL = 3.4                   # px: glove box height in its own frame


def touches(gloves, W):
    pts = [q for e in gloves for q in samples(e, 3)]
    return any(inside(d, q, eps=-TOUCH) for q in pts for d in W)


def check(w):
    W, ra, la, disp = arm_sets(w)
    probs = melee_frames(w) if w.cls == "melee" else []
    for nm, arm_ in (("right", ra), ("left", la)):
        if arm_ and not touches(arm_[2:], W + (ra[2:] if nm == "left" else [])):   # cupping the right hand counts
            probs.append(f"{nm} glove does not touch the weapon")
        for g in arm_[2:]:
            h = abs(g["to"][1] - g["from"][1])
            if h > GLOVE_TALL:
                probs.append(f"{nm} glove {h:.1f} px tall")
                break
    if has_arms_layer(w) is False:
        probs.append("no arms layer in the item definition")
    grp = "melee" if w.cls == "melee" else "gun"
    gl = screen_pts(ra[2:], disp)
    if gl:
        gx = sum(p[0] for p in gl) / len(gl)
        gy = sum(p[1] for p in gl) / len(gl)
        lx, ly = GLOVE_VIEW[grp]
        if gx > lx or gy < ly:
            probs.append(f"right glove out of view ({gx:.2f}, {gy:.2f})")
    else:
        probs.append("right glove out of view (behind the camera)")
    if la:
        gl2 = screen_pts(la[2:], disp)
        if not gl2 or any(abs(p[0]) > ASPECT or abs(p[1]) > 1.0 for p in gl2):
            probs.append("left glove out of view")
    sp = screen_pts(W, disp)
    if sp:
        if max(p[0] for p in sp) > EDGE[0] or min(p[1] for p in sp) < EDGE[1] or max(p[1] for p in sp) > EDGE[2] \
                or min(p[0] for p in sp) < -ASPECT:
            probs.append(f"weapon past the screen edge (x {min(p[0] for p in sp):.2f}..{max(p[0] for p in sp):.2f}, "
                         f"y {min(p[1] for p in sp):.2f}..{max(p[1] for p in sp):.2f})")
    for nm, arm_ in (("right", ra), ("left", la)):
        if not arm_:
            continue
        g = frac_inside(arm_[2:], bodies(W))
        if g > GLOVE_IN_MAX:
            probs.append(f"{nm} glove {g:.0%} inside the weapon body")
        n = frac_inside([near_part(arm_[0])], W, skip=arm_[2:])      # inside the glove = hidden by the hand
        if n > NEAR_MAX:
            probs.append(f"{nm} forearm {n:.0%} through the weapon body near the hand")
    sl = [ra[0]] + ([la[0]] if la else [])
    f = frac_inside(sl, W)
    if f > SLEEVE_MAX:
        probs.append(f"sleeve {f:.0%} inside the weapon")
    if la:
        c = frac_inside(la, ra)
        if c > CROSS_MAX:
            probs.append(f"left arm {c:.0%} inside the right arm")
    for nm, s in (("right", ra[0]), ("left", la[0] if la else None)):
        if s and endcap_visible(s, disp):
            probs.append(f"{nm} forearm end visible")
    return probs


def report(listing=False):
    """counts (and the flagged weapons with listing); returns the number flagged"""
    bad, n = 0, 0
    counts = {"sleeve": 0, "left arm": 0, "forearm end": 0, "no arms": 0, "glove out": 0, "screen edge": 0, "body": 0,
              "not touch": 0, "tall": 0}
    for w in ALL_WEAPONS:
        n += 1
        p = check(w)
        if p:
            bad += 1
            for k in counts:
                counts[k] += sum(1 for x in p if k in x)
            if listing:
                print(f"{w.id} {w.key}: " + "; ".join(p))
    print(f"armcheck: {n} weapons, {bad} flagged · sleeve-in-weapon {counts['sleeve']} · arms-overlap {counts['left arm']} · "
          f"visible forearm ends {counts['forearm end']} · no arms layer {counts['no arms']} · "
          f"glove out of view {counts['glove out']} · past screen edge {counts['screen edge']} · "
          f"hand / forearm in the body {counts['body']} · glove not touching {counts['not touch']} · "
          f"glove too tall {counts['tall']}")
    return bad


def main():
    sys.exit(1 if report("--list" in sys.argv) else 0)


if __name__ == "__main__":
    main()
