"""python gen/bombcheck.py - the 돌파전 layout on the finished maps (gimmicks included): both bases standable, on one walk with
both sites, sites open. Exit 1 on a problem."""
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def one(k):
    import bomb_layout as BL
    import build
    gen, i, th = list(build.map_sources())[k - 1]
    if gen.__name__ in ("gen_small", "gen_br"):
        return None
    g, m = gen(i, th)
    W = BL.Walk(g)

    def c3(p):
        return (p[0], p[2] if len(p) > 2 else 1, p[1])
    bad = []
    for n in "ab":
        c = c3(m["site"][n])
        if c not in W.next or W.cover(c, m["sr"]) < 0.88:
            bad.append(f"site {n} {c} blocked")
            continue
        D = W.dist(c, back=True)
        for nm in ("bt", "bct"):
            bad += [f"{nm} {p}: no way to {n}" for p in m[nm] if c3(p) not in D]
    return k, m["key"], m["bomb"], bad


def main():
    import build
    n, bad = 0, 0
    with Pool(min(8, os.cpu_count() or 2)) as p:
        for r in p.imap(one, range(1, len(list(build.map_sources())) + 1)):
            if not r:
                continue
            n += 1
            if r[3] or "--list" in sys.argv:
                print(*r)
            bad += bool(r[3])
    print(f"bombcheck: {n} maps, {bad} with problems")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
