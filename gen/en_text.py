"""English edition: Korean text -> English, applied to every written pack file (pack.english).

1. SUB: plain substring replacements (score holder names inside commands etc.), longest first.
2. Every remaining text segment that contains Hangul (a run between quotes / braces / brackets / backslashes) is
   replaced as a whole when it is in EXACT (en_strings.py, written for this edition) or in the automatic pairs (every
   registered translation key and the game data: skills, augments, weapons ...).
3. mcfunction comment lines with Hangul are dropped (not player visible).
Segments that are not found stay Korean; the scan after a build lists them.
"""
import re

SUB = {}
EXACT = {}
try:
    from en_strings import SUB as _S, EXACT as _E
    SUB.update(_S)
    EXACT.update(_E)
except ImportError:
    pass

_SEG = re.compile(r"[^\"'{}\[\]\\\n\x00]*[\uac00-\ud7a3][^\"'{}\[\]\\\n\x00]*")
_H = re.compile(r"[가-힣]")
_AUTO = None
_SUBK = None


def _clean(v):
    return v.replace('"', "“").replace("'", "’").replace("\\", "/")


def EXTRA_PAIRS():
    """(ko, en) pairs from the game data (skills, augments, weapon classes, tools ...)."""
    out = []
    try:
        import dp_skills
        for s in dp_skills.SKILLS:
            out += [(s[2], s[3]), (s[8], s[9]), ("✦ " + s[2], "✦ " + s[3])]
    except Exception:
        pass
    try:
        import dp_augs
        for i, (ko, en, sp) in dp_augs.SPEC.items():
            out.append((ko, en))
            out.append(dp_augs.describe(sp))
    except Exception:
        pass
    try:
        import weapons
        out += [(weapons.CLASS_KO[c], weapons.CLASS_EN[c]) for c in weapons.CLASS_KO]
        out += [(t[2], t[3]) for t in weapons.TOOLS]
    except Exception:
        pass
    return out


def _auto():
    global _AUTO
    if _AUTO is None:
        import pack
        _AUTO = {}
        for ko, en in list(pack.LANG.values()) + EXTRA_PAIRS():
            if ko and en and ko != en and _H.search(ko) and not _H.search(en):
                _AUTO.setdefault(ko.strip(), _clean(en))
        try:   # cache for checking the dictionary without a build
            import json, os
            json.dump(_AUTO, open(os.path.join(os.path.dirname(__file__), "..", "out", "_auto_pairs.json"), "w", encoding="utf-8"), ensure_ascii=False)
        except OSError:
            pass
    return _AUTO


UNITS = [(r"^(\d+)분$", r"\1 min"), (r"^(\d+)초$", r"\1 s"), (r"^(\d+)킬$", r"\1 kills"), (r"^(\d+)명$", r"\1 players"),
         (r"^(\d+)번$", r"\1 times"), (r"^(\d+)승$", r"\1 wins"), (r"^(\d+)연속$", r"\1 streak"), (r"^(\d+)칸$", r"\1 blocks"),
         (r"^(\d+)종$", r"\1 kinds"), (r"^(\d+)점$", r"\1 pts"), (r"^(\d+)마리$", r"\1"), (r"^(\d+)개$", r"\1"),
         (r"^(\d+)라운드$", r"round \1"), (r"^\+(\d+)초$", r"+\1 s"), (r"^(\d+)분 \((.+)\)$", None)]


def _seg_tr(t, depth=0):
    """English for one text segment, or None."""
    if not _H.search(t):
        return t
    k = t.strip()
    if k in EXACT:
        return EXACT[k]
    a = _auto().get(k)
    if a is not None:
        return a
    if depth > 4:
        return None
    for rx, rep in UNITS:
        m = re.match(rx, k)
        if m and rep:
            return m.expand(rep)
    for sep in (" · ", " / ", ", "):
        if sep in k:
            parts = [_seg_tr(x, depth + 1) for x in k.split(sep)]
            if all(p is not None for p in parts):
                return sep.join(parts)
    for rx in (r"^(\d+)\. (.+)$", r"^(\d+) (.+)$", r"^(.+) (\d+)$", r"^(.+) ×(\d+)$", r"^(.+) \(([^()]+)\)$",
               r"^(.+) \(([^()]+)\) ▸$", r"^([^\uac00-\ud7a3]+) (.+)$", r"^(.+) ([^\uac00-\ud7a3]+)$"):
        m = re.match(rx, k)
        if m:
            g = [_seg_tr(x, depth + 1) for x in m.groups()]
            if all(x is not None for x in g):
                if rx.startswith(r"^(\d+)\. "):
                    return f"{g[0]}. {g[1]}"
                if "×" in rx:
                    return f"{g[0]} ×{g[1]}"
                if rx.endswith(r"\) ▸$"):
                    return f"{g[0]} ({g[1]}) ▸"
                if r"\(" in rx:
                    return f"{g[0]} ({g[1]})"
                return f"{g[0]} {g[1]}"
    return None


def _one(m):
    seg = m.group(0)
    rep = _seg_tr(seg)
    if rep is None:
        return seg
    lead = seg[:len(seg) - len(seg.lstrip())]
    trail = seg[len(seg.rstrip()):]
    return lead + rep + trail


def tr(s):
    global _SUBK
    if not _H.search(s):
        return s
    if _SUBK is None:
        _SUBK = sorted(SUB, key=len, reverse=True)
    for k in _SUBK:
        if k in s:
            s = s.replace(k, SUB[k])
    if not _H.search(s):
        return s
    lines = s.split("\n")
    lines = [ln for ln in lines if not (ln.lstrip().startswith("#") and _H.search(ln))]
    s = "\n".join(lines)
    # an escaped line break (backslash n) is a segment boundary
    s = s.replace("\\n", "\x00")
    s = _SEG.sub(_one, s)
    return s.replace("\x00", "\\n")
