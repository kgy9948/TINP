"""Tiny pack writer used by every generator module."""
import json
import os
import re
import shutil

NS = "tinp"
TITLE = "There Is No Player"
SUBTITLE = "Re:START"
VERSION = "1.1.0"   # 2026-12-25 user request "버전을 1.1.0으로"
DP_FORMAT = 121   # Java 26.3
RP_FORMAT = 97

# English edition (out/en, 2026-12-15): every translatable text registers here; gen/variants.py makes the English
# zips from the built ones with english(): each {"translate": key, "fallback": <Korean>} gets the English text, and
# any Korean left is replaced through en_text.tr (en_strings.py). Ported from the G:/TINP_EN copy.
LANG = {}
_HANGUL = re.compile(r"[\uac00-\ud7a3]")
_STAT_OBJ = re.compile(r"^scoreboard objectives add (\S+) (\S+:\S+)$")


def en_text(s):
    import en_text as _e
    return _e.tr(s)


def _en_of(key):
    v = LANG.get(key)
    if not v:
        return None
    e = en_text(v[1])
    return e.replace('"', "\u201c").replace("\\", "/")


_FB = [re.compile(r'("translate"\s*:\s*"(tinp\.[^"]+)"\s*,\s*"fallback"\s*:\s*")((?:[^"\\]|\\.)*)(")'),
       re.compile(r'(translate\s*:\s*"(tinp\.[^"]+)"\s*,\s*fallback\s*:\s*")((?:[^"\\]|\\.)*)(")')]


def english(data):
    if not _HANGUL.search(data):
        return data

    def rep(m):
        e = _en_of(m.group(2))
        return m.group(1) + (e if e is not None else m.group(3)) + m.group(4)
    for rx in _FB:
        data = rx.sub(rep, data)
    return en_text(data)


class Pack:
    def __init__(self, root):
        self.root = root
        self.files = {}          # rel path -> str | bytes
        self.lang = {}           # key -> (ko, en)

    # ---------- generic ----------
    def raw(self, rel, data):
        if rel in self.files:
            raise ValueError("duplicate file " + rel)
        self.files[rel] = data

    def json(self, rel, obj):
        self.raw(rel, json.dumps(obj, ensure_ascii=False, indent=1))

    # ---------- datapack helpers ----------
    def fn(self, name, body):
        """name like 'gun/tick' -> data/tinp/function/gun/tick.mcfunction"""
        if ":" in name:
            ns, name = name.split(":", 1)
        else:
            ns = NS
        lines = []
        for ln in body.strip("\n").split("\n"):
            s = ln.strip()
            if not s:
                continue
            lines.append(s)
        self.raw(f"data/{ns}/function/{name}.mcfunction", "\n".join(lines) + "\n")

    def has_fn(self, name):
        return f"data/{NS}/function/{name}.mcfunction" in self.files

    # ---------- translation ----------
    def t(self, key, ko, en=None):
        key = f"{NS}.{key}"
        en = en if en is not None else ko
        if key in self.lang and self.lang[key] != (ko, en):
            raise ValueError("lang clash " + key)
        self.lang[key] = (ko, en)
        LANG[key] = (ko, en)
        return key

    def _stat_objectives(self):
        """2026-12-16: never let a stat criterion (minecraft.used:..., minecraft.custom:...) be parsed while functions
        load. The game compiles .mcfunction files in parallel, and ObjectiveCriteriaArgument resolves the stat at
        parse time; when two functions name the same new stat at once (tinp/mode/bomb load all had
        minecraft.used:minecraft.carrot_on_a_stick), two Stat objects get made - the stat table keeps one, the
        criteria cache the other - and the objective never counts again until the game restarts (seen in the user's
        game: right-click recorded in stats, t.use and even a new objective stayed empty; fine after a restart).
        A macro line is compiled only when it runs, on the server thread, so these objectives go through
        <ns>:sys/obj_add."""
        need = set()
        for rel, data in list(self.files.items()):
            if not rel.endswith(".mcfunction") or not isinstance(data, str) or rel.endswith("/sys/obj_add.mcfunction"):
                continue
            ns = rel.split("/")[1]
            out, changed = [], False
            for ln in data.split("\n"):
                m = _STAT_OBJ.match(ln)
                if m:
                    out.append(f'function {ns}:sys/obj_add {{n:"{m.group(1)}",c:"{m.group(2)}"}}')
                    need.add(ns)
                    changed = True
                else:
                    out.append(ln)
            if changed:
                self.files[rel] = "\n".join(out)
        for ns in need:
            rel = f"data/{ns}/function/sys/obj_add.mcfunction"
            helper = "$scoreboard objectives add $(n) $(c)\n"
            if self.files.get(rel, helper) != helper:
                raise ValueError("clash " + rel)
            self.files[rel] = helper

    def write(self):
        self._stat_objectives()
        if os.path.exists(self.root):
            shutil.rmtree(self.root)
        for rel, data in self.files.items():
            p = os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            mode = "wb" if isinstance(data, (bytes, bytearray)) else "w"
            with open(p, mode, **({} if mode == "wb" else {"encoding": "utf-8"})) as f:
                f.write(data)


def comp(obj):
    """Compact JSON for text components inside commands."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def T(pack, key, ko, en=None, **style):
    """Translatable text component (dict) with Korean fallback."""
    k = pack.t(key, ko, en)
    d = {"translate": k, "fallback": ko}
    d.update(style)
    return d
